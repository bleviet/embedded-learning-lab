/* Lab H4: the monitor, a hypervisor in about 300 lines.
 *
 * It runs in machine mode and gives each guest a virtual machine:
 *   - CPU:     guests take turns, HV_SLICE cycles each (machine timer interrupt)
 *   - memory:  PMP lets a guest reach only the program and its own 8 KiB page
 *   - devices: a guest that writes the UART registers itself is trapped, and the
 *              monitor emulates the UART (trap-and-emulate); or the guest asks the
 *              monitor by ecall (a hypercall: paravirtualization)
 *   - time:    with HV_VTIME=1, reading the cycle counter traps, and the guest gets
 *              its own virtual time: the cycles it has run
 * Every way into the monitor is an "exit"; the monitor counts them per guest.
 *
 * Options, from the Makefile variables SLICE, ISOLATION, VTIME: HV_SLICE, HV_ISOLATION
 * (0: both guests share one region), HV_VTIME. */
#include "hv.h"

#ifndef HV_SLICE
#define HV_SLICE 20000
#endif
#ifndef HV_ISOLATION
#define HV_ISOLATION 1
#endif
#ifndef HV_VTIME
#define HV_VTIME 0
#endif

#define PMP_TOR_R_X ((PMP_TOR << PMPCFG_A0) | (1 << PMPCFG_R) | (1 << PMPCFG_X))
#define PMP_TOR_R_W ((PMP_TOR << PMPCFG_A0) | (1 << PMPCFG_R) | (1 << PMPCFG_W))
#define IMEM_END    0x00008000u   /* 32 KiB of program memory, from 0 */

uint8_t __attribute__((aligned(16))) hv_stack[2048];   /* the monitor's stack in a trap */
static struct vm vms[2];
static uint32_t switches;
static int nop_pending;   /* HC_NOP: report when the monitor is done (in a1) */

extern void hv_trap_entry(void);
extern void __attribute__((noreturn)) hv_enter(struct vm *v);
extern char __global_pointer$[];

void __attribute__((weak)) lab_native(void) {}

/* ------------------------------------------------------------------ memory */
/* PMP region 0: [0, IMEM_END) read + execute, for every guest.
 * PMP regions 1..2: [base, base + size) read + write: the running guest's page.
 * Everything else, including the monitor's memory and all devices, is closed to
 * user mode. Switching guests means rewriting regions 1..2. */
static void pmp_map(const struct vm *v)
{
    uint32_t lo = HV_ISOLATION ? v->base : GUEST_A_BASE;
    uint32_t hi = HV_ISOLATION ? v->base + GUEST_SIZE : GUEST_B_BASE + GUEST_SIZE;
    neorv32_cpu_pmp_configure_region(1, lo >> 2, 0);            /* bottom of the range */
    neorv32_cpu_pmp_configure_region(2, hi >> 2, PMP_TOR_R_W);  /* top of the range */
}

/* ----------------------------------------------------------------- console */
static void vm_putc(struct vm *v, char c)
{
    if (c != '\n')
        v->line[v->len++] = c;
    if (c == '\n' || v->len == sizeof(v->line) - 1) {
        v->line[v->len] = 0;
        neorv32_uart0_printf("[%s] %s\n", v->name, v->line);
        v->len = 0;
    }
}

static void stop(struct vm *v, const char *why, uint32_t addr)
{
    neorv32_uart0_printf("[monitor] guest %s stopped: %s 0x%x at pc 0x%x\n", v->name, why, addr, v->pc);
    v->state = VM_STOPPED;
}

/* a guest pointer must point into the program or the guest's own page */
static int guest_range_ok(const struct vm *v, uint32_t p, uint32_t n)
{
    return (p + n <= IMEM_END && p + n >= p) || (p >= v->base && p + n <= v->base + GUEST_SIZE);
}

/* -------------------------------------------------------------- hypercalls */
static void hypercall(struct vm *v)
{
    uint32_t nr = v->x[17], a0 = v->x[10], a1 = v->x[11];
    v->exits[EXIT_HCALL]++;
    v->pc += 4; /* past the ecall */
    switch (nr) {
    case HC_PUTC:
        vm_putc(v, (char)a0);
        break;
    case HC_PUTS:
        if (!guest_range_ok(v, a0, a1)) {
            stop(v, "hypercall with a pointer outside its memory:", a0);
            break;
        }
        for (uint32_t i = 0; i < a1; i++)
            vm_putc(v, ((const char *)a0)[i]);
        break;
    case HC_EXIT:
        v->result = a0;
        v->state = VM_DONE;
        break;
    case HC_NOP: /* a0 = the guest's cycle counter at the ecall; answer: a0 = entry cost */
        v->x[10] = neorv32_cpu_csr_read(CSR_MCYCLE) - a0;
        nop_pending = 1;
        break;
    default:
        stop(v, "unknown hypercall", nr);
    }
}

/* ------------------------------------------------- trap-and-emulate: devices */
/* The guest touched an address outside its memory. If it is the UART, decode
 * the instruction (lw or sw) and do what the UART would have done. */
static void emulate_mmio(struct vm *v, uint32_t addr, int is_store)
{
    uint32_t insn = *(const uint32_t *)v->pc;   /* the monitor can read the program */
    uint32_t ctrl = (uint32_t)&NEORV32_UART0->CTRL, data = (uint32_t)&NEORV32_UART0->DATA;
    if (addr != ctrl && addr != data) {
        v->exits[EXIT_FAULT]++;
        stop(v, is_store ? "store access fault at" : "load access fault at", addr);
        return;
    }
    v->exits[EXIT_MMIO]++;
    if (is_store && (insn & 0x707f) == 0x2023) {           /* sw rs2, imm(rs1) */
        uint32_t rs2 = (insn >> 20) & 31;
        if (addr == data)
            vm_putc(v, (char)v->x[rs2]);                     /* the virtual UART's output */
    } else if (!is_store && (insn & 0x707f) == 0x2003) {   /* lw rd, imm(rs1) */
        uint32_t rd = (insn >> 7) & 31;
        uint32_t val = (addr == ctrl) ? (1u << UART_CTRL_TX_EN) | (1u << UART_CTRL_TX_EMPTY) : 0;
        if (rd)
            v->x[rd] = val;                                  /* a UART that is never busy */
    } else {
        stop(v, "unsupported access at", addr);
        return;
    }
    v->pc += 4;
}

/* ------------------------------------------------------ trap-and-emulate: time */
static void emulate_csr(struct vm *v, uint32_t insn)
{
    if (HV_VTIME && (insn & 0xfffff07f) == 0xc0002073) {      /* csrrs rd, cycle, x0 */
        uint32_t rd = (insn >> 7) & 31;
        if (rd)
            v->x[rd] = v->run;                               /* the guest's own time */
        v->exits[EXIT_CSR]++;
        v->pc += 4;
    } else {
        v->exits[EXIT_FAULT]++;
        stop(v, "illegal instruction", insn);
    }
}

/* ----------------------------------------------------------------- the end */
void hv_put_col(uint32_t v, int width) /* NEORV32's printf has no field widths */
{
    int digits = 1;
    for (uint32_t t = v; t >= 10; t /= 10)
        digits++;
    while (width-- > digits)
        neorv32_uart0_putc(' ');
    neorv32_uart0_printf("%u", v);
}

static void __attribute__((noreturn)) finish(void)
{
    neorv32_uart0_printf("[monitor] all guests finished, %u world switches\n", switches);
    neorv32_uart0_printf("[monitor] exits    timer  hcall   mmio    csr  fault   cycles run\n");
    for (int i = 0; i < lab_num_guests; i++) {
        struct vm *v = &vms[i];
        neorv32_uart0_printf("[monitor] guest %s", v->name);
        for (int k = 0; k < EXIT_KINDS; k++)
            hv_put_col(v->exits[k], 7);
        hv_put_col(v->run, 13);
        neorv32_uart0_printf("\n");
    }
    uint32_t r = lab_result(vms);
    neorv32_gpio_port_set(0x80000000u | (r & 0x7fffffffu));
    while (1)
        ;
}

static struct vm *other_runnable(struct vm *v)
{
    for (int i = 1; i <= lab_num_guests; i++) {
        struct vm *o = &vms[(v - vms + i) % lab_num_guests];
        if (o->state == VM_RUNNABLE)
            return o;
    }
    return 0;
}

/* -------------------------------------------- the trap handler: every exit */
struct vm *hv_trap(struct vm *v)
{
    uint32_t now = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t cause = neorv32_cpu_csr_read(CSR_MCAUSE);
    uint32_t tval = neorv32_cpu_csr_read(CSR_MTVAL);
    v->run += now - v->slice_start;

    struct vm *next = v;
    switch (cause) {
    case TRAP_CODE_MTI:                                       /* the time slice is over */
        v->exits[EXIT_TIMER]++;
        neorv32_clint_mtimecmp_set(neorv32_clint_time_get() + HV_SLICE);
        next = other_runnable(v);
        break;
    case TRAP_CODE_UENV_CALL:
        hypercall(v);
        break;
    case TRAP_CODE_L_ACCESS:
        emulate_mmio(v, tval, 0);
        break;
    case TRAP_CODE_S_ACCESS:
        emulate_mmio(v, tval, 1);
        break;
    case TRAP_CODE_I_ILLEGAL:
        emulate_csr(v, tval);
        break;
    default:
        v->exits[EXIT_FAULT]++;
        stop(v, "trap", cause);
    }
    if (v->state != VM_RUNNABLE)
        next = other_runnable(v);
    if (!next)
        finish();
    if (next != v) {
        switches++;
        pmp_map(next);
    }
    next->slice_start = neorv32_cpu_csr_read(CSR_MCYCLE);
    if (nop_pending) {
        nop_pending = 0;
        v->x[11] = neorv32_cpu_csr_read(CSR_MCYCLE);       /* a1: the monitor is done */
    }
    return next;
}

static void guest_returned(void) { hc_exit(0); }

int main(void)
{
    neorv32_cpu_csr_clr(CSR_MSTATUS, 1u << CSR_MSTATUS_MIE); /* no interrupts in the monitor */
    neorv32_uart0_setup(19200, 0, 0);
    NEORV32_UART0->CTRL |= 1u << UART_CTRL_TX_SIM_EN;
    neorv32_uart0_printf("[monitor] %u guest(s), slice %u cycles, isolation %s, virtual time %s\n",
                         lab_num_guests, HV_SLICE, HV_ISOLATION ? "on" : "off", HV_VTIME ? "on" : "off");
    lab_native();

    neorv32_cpu_pmp_configure_region(0, IMEM_END >> 2, PMP_TOR_R_X);
    neorv32_cpu_csr_write(CSR_MCOUNTEREN, HV_VTIME ? 0 : 1);    /* cycle: readable or trapped */
    neorv32_cpu_csr_write(CSR_MTVEC, (uint32_t)&hv_trap_entry);

    for (int i = 0; i < lab_num_guests; i++) {
        struct vm *v = &vms[i];
        v->name = lab_guests[i].name;
        v->base = GUEST_A_BASE + i * GUEST_SIZE;
        for (uint32_t *p = (uint32_t *)v->base; p < (uint32_t *)(v->base + GUEST_SIZE); p++)
            *p = 0;
        v->pc = (uint32_t)lab_guests[i].entry;
        v->x[1] = (uint32_t)&guest_returned;                  /* ra */
        v->x[2] = v->base + GUEST_SIZE;                       /* sp: top of its page */
        v->x[3] = (uint32_t)__global_pointer$;                /* gp */
        v->x[10] = v->base;                                   /* a0: its page */
        v->state = VM_RUNNABLE;
    }
    if (lab_num_guests > 1) {
        neorv32_clint_mtimecmp_set(neorv32_clint_time_get() + HV_SLICE);
        neorv32_cpu_csr_set(CSR_MIE, 1u << CSR_MIE_MTIE);
    }
    pmp_map(&vms[0]);
    vms[0].slice_start = neorv32_cpu_csr_read(CSR_MCYCLE);
    hv_enter(&vms[0]);
}
