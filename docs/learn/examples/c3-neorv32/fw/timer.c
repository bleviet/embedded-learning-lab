/* Lab C3, step 3: a timer interrupt. The CLINT counts clock cycles in mtime
 * and raises the machine timer interrupt when mtime >= mtimecmp. The handler
 * moves mtimecmp one period further, so the interrupt comes back regularly,
 * while main() counts bits as if nothing happened. */
#include "lab.h"

#define N      64
#ifndef PERIOD
#define PERIOD 2000                     /* clock cycles between two interrupts */
#endif
#define LOG    4                        /* remember the first LOG interrupts */

unsigned int data[N];
volatile int ticks;
uint32_t when[LOG], where[LOG];         /* mcycle and mepc of each interrupt */

static int popcount_sw(unsigned int x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}

/* called by the NEORV32 runtime environment (RTE) for mcause = 0x80000007 */
static void timer_interrupt(void)
{
    if (ticks < LOG) {
        when[ticks]  = neorv32_cpu_csr_read(CSR_MCYCLE);
        where[ticks] = neorv32_cpu_csr_read(CSR_MEPC);
    }
    neorv32_clint_mtimecmp_set(neorv32_clint_mtimecmp_get() + PERIOD);
    ticks++;
}

int main(void)
{
    neorv32_rte_setup();
    neorv32_rte_handler_install(TRAP_CODE_MTI, timer_interrupt);
    lab_uart_setup();

    unsigned int x = 2463534242u;
    for (int i = 0; i < N; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        data[i] = x;
    }

    neorv32_clint_mtimecmp_set(neorv32_clint_time_get() + PERIOD);
    neorv32_cpu_csr_set(CSR_MIE, 1 << CSR_MIE_MTIE);         /* enable the timer interrupt */
    neorv32_cpu_csr_set(CSR_MSTATUS, 1 << CSR_MSTATUS_MIE);  /* enable interrupts globally */

    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    int bits = 0;
    for (int i = 0; i < N; i++)
        bits += popcount_sw(data[i]);
    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);

    neorv32_cpu_csr_clr(CSR_MSTATUS, 1 << CSR_MSTATUS_MIE);  /* interrupts off again */

    neorv32_uart0_printf("bits = %d, loop took %u cycles, %d interrupts\n", bits, c1 - c0, ticks);
    for (int i = 0; i < LOG && i < ticks; i++)
        neorv32_uart0_printf("interrupt %d: mcycle=%u mepc=%x\n", i, when[i], where[i]);
    lab_done(ticks > 0 ? bits : 0);
}
