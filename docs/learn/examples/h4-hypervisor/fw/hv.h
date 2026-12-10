/* Lab H4: a tiny hypervisor ("monitor") on NEORV32.
 *
 * The monitor runs in machine mode (M). Each guest runs in user mode (U) and owns
 * 8 KiB of DMEM; its stack starts at the top of that page. PMP lets user mode
 * execute and read the program memory (IMEM) and read/write its own page, nothing
 * else: every other access, every ecall, every timer tick traps into the monitor.
 * That trap is the "exit" of the guest to the hypervisor.
 *
 * Guests may use only local variables and their page: the program's global
 * variables are the monitor's (in its 16 KiB), out of the guests' reach. */
#ifndef HV_H
#define HV_H
#include <neorv32.h>

#define GUEST_SIZE   0x2000u                      /* 8 KiB per guest */
#define GUEST_A_BASE 0x80004000u                  /* after the monitor's 16 KiB */
#define GUEST_B_BASE (GUEST_A_BASE + GUEST_SIZE)

/* hypercall numbers, in a7; arguments in a0, a1; result in a0 */
enum { HC_PUTC = 1, HC_PUTS = 2, HC_EXIT = 3, HC_NOP = 4 };

/* ---------------------------------------------------------------- guest side */
static inline uint32_t hcall(uint32_t nr, uint32_t arg0, uint32_t arg1)
{
    register uint32_t a7 asm("a7") = nr;
    register uint32_t a0 asm("a0") = arg0;
    register uint32_t a1 asm("a1") = arg1;
    asm volatile ("ecall" : "+r"(a0) : "r"(a7), "r"(a1) : "memory");
    return a0;
}
static inline void hc_putc(char c) { hcall(HC_PUTC, (uint32_t)c, 0); }
static inline void hc_write(const char *s, uint32_t n) { hcall(HC_PUTS, (uint32_t)s, n); }
static inline void hc_puts(const char *s)
{
    uint32_t n = 0;
    while (s[n])
        n++;
    hc_write(s, n);
}
static inline void hc_putu(uint32_t v) /* guests have no printf */
{
    char b[11];
    int i = 10;
    b[i] = 0;
    do {
        b[--i] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    hc_puts(&b[i]);
}
static inline __attribute__((noreturn)) void hc_exit(uint32_t result)
{
    hcall(HC_EXIT, result, 0);
    while (1)
        ;
}
/* the user-mode cycle counter: real, or virtual if the monitor traps it (VTIME=1) */
static inline uint32_t guest_cycles(void)
{
    uint32_t c;
    asm volatile ("csrr %0, cycle" : "=r"(c) : : "memory"); /* "memory": stays in program order */
    return c;
}

/* -------------------------------------------------------------- monitor side */
enum { VM_RUNNABLE, VM_DONE, VM_STOPPED };
enum { EXIT_TIMER, EXIT_HCALL, EXIT_MMIO, EXIT_CSR, EXIT_FAULT, EXIT_KINDS };

struct vm {
    uint32_t x[32];          /* saved registers x0..x31 (x0 unused): offsets 0..124 */
    uint32_t pc;             /* saved program counter (mepc): offset 128 */
    const char *name;
    uint32_t base;           /* the guest's 8 KiB page */
    int state;
    uint32_t result;         /* from HC_EXIT */
    uint32_t run;            /* cycles this guest has run: its virtual time */
    uint32_t slice_start;
    uint32_t exits[EXIT_KINDS];
    char line[80];           /* console line buffer: the monitor prints whole lines */
    uint32_t len;
};

/* what each lab program provides */
struct guest_def {
    const char *name;
    void (*entry)(uint32_t *page);
};
extern const struct guest_def lab_guests[];
extern const int lab_num_guests;
uint32_t lab_result(struct vm *vms);   /* called by the monitor at the end */
void lab_native(void);                 /* optional: runs in M-mode before the guests */
void hv_put_col(uint32_t v, int width); /* print a number right-aligned in a column */

#endif
