/* Lab C3, step 1: the C1 program (Fibonacci sum) on NEORV32, with text output
 * over UART0 and a measurement from the CPU's own counters. */
#include "lab.h"

#define N 11

int fib[N];

static int __attribute__((noinline)) sum(const int *a, int n)
{
    int s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

int main(void)
{
    lab_uart_setup();
    neorv32_uart0_printf("Hello from NEORV32!\n");

    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i0 = neorv32_cpu_csr_read(CSR_MINSTRET);

    fib[0] = 0;
    fib[1] = 1;
    for (int i = 2; i < N; i++)
        fib[i] = fib[i - 1] + fib[i - 2];
    int s = sum(fib, N);

    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i1 = neorv32_cpu_csr_read(CSR_MINSTRET);

    neorv32_uart0_printf("sum = %d\n", s);
    neorv32_uart0_printf("%u instructions in %u cycles\n", i1 - i0, c1 - c0);
    lab_done(s);
}
