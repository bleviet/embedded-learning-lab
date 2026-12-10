/* Lab H4, step 3: a device for a guest.
 * The same 32-character line, printed four ways:
 *   native:    the monitor itself, in machine mode, with NEORV32's UART driver
 *   emulated:  the guest runs the same driver code; each UART register access
 *              traps, and the monitor emulates the UART (trap-and-emulate)
 *   hypercall: the guest asks the monitor for each character (paravirtual)
 *   batched:   the guest asks once for the whole line (paravirtual, batched)
 * Each is measured in cycles per character. One guest only: no time slices. */
#include "hv.h"

#define LINE "the quick brown fox jumps over.\n"   /* 32 characters */
#define LEN  32u

static uint32_t native_cpc;

void lab_native(void)
{
    uint32_t t0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    for (uint32_t i = 0; i < LEN; i++)
        neorv32_uart0_putc(LINE[i]);
    uint32_t t1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    native_cpc = (t1 - t0) / LEN;
}

static void driver_putc(char c)                 /* what an unmodified OS would do */
{
    while (NEORV32_UART0->CTRL & (1u << UART_CTRL_TX_FULL))
        ;
    NEORV32_UART0->DATA = (uint32_t)c;
}

static void guest_a(uint32_t *page)
{
    const char *s = LINE;
    uint32_t t0 = guest_cycles();
    for (uint32_t i = 0; i < LEN; i++)
        driver_putc(s[i]);
    uint32_t t1 = guest_cycles();
    for (uint32_t i = 0; i < LEN; i++)
        hc_putc(s[i]);
    uint32_t t2 = guest_cycles();
    hc_write(s, LEN);
    uint32_t t3 = guest_cycles();
    page[0] = (t1 - t0) / LEN;
    page[1] = (t2 - t1) / LEN;
    page[2] = (t3 - t2) / LEN;
    hc_exit(0);
}

const struct guest_def lab_guests[] = {{"A", guest_a}};
const int lab_num_guests = 1;

uint32_t lab_result(struct vm *vms)
{
    const uint32_t *page = (const uint32_t *)vms[0].base;
    static const char *what[] = {"native, monitor in M-mode", "guest, emulated UART     ",
                                 "guest, hypercall per char", "guest, one hypercall     "};
    const uint32_t cpc[] = {native_cpc, page[0], page[1], page[2]};
    neorv32_uart0_printf("[monitor] cycles per character:\n");
    for (int i = 0; i < 4; i++) {
        neorv32_uart0_printf("[monitor]   %s", what[i]);
        hv_put_col(cpc[i], 7);
        neorv32_uart0_printf("\n");
    }
    return vms[0].exits[EXIT_MMIO];
}
