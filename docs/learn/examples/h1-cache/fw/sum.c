/* Lab H1, step 1: one loop, three times.
 * The same 128 words (512 bytes) in the slow external memory are summed
 *   1. through the uncached window (0xF0000000): every load goes to the memory,
 *   2. through the cached window (0x40000000), cache empty ("cold"),
 *   3. through the cached window again, the data is now in the cache ("warm"). */
#include "lab.h"

#define N 128

static uint32_t __attribute__((noinline)) sum(volatile uint32_t *a, int n)
{
    uint32_t s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

static void show(const char *what, meas_t m)
{
    neorv32_uart0_printf("%s %u cycles, %u instructions, %u misses, %u wait cycles, %u cycles/load\n",
                         what, m.cycles, m.instr, m.misses, m.wait, m.cycles / N);
}

int main(void)
{
    lab_uart_setup();
    lab_counters_setup();

    for (int i = 0; i < N; i++)   /* fill the memory around the cache */
        UNCACHED[i] = i;
    lab_cache_clear();

    meas_t unc, cold, warm;
    uint32_t s1, s2, s3;
    MEASURE(unc,  s1 = sum(UNCACHED, N));
    MEASURE(cold, s2 = sum(CACHED, N));
    MEASURE(warm, s3 = sum(CACHED, N));

    neorv32_uart0_printf("sum = %u %u %u\n", s1, s2, s3);
    show("uncached:", unc);
    show("cold:    ", cold);
    show("warm:    ", warm);
    lab_done(s1 == s2 && s2 == s3 ? s1 : 0);
}
