/* Lab H3, step 1: one job, one core, then two cores.
 * KERNEL=compute (default): integer arithmetic in registers, little data.
 * KERNEL=memory (-DKERNEL_MEMORY): sum a 8 KiB array in DMEM, one load per step.
 * First core 0 does the whole job alone (core 1 is still asleep). Then core 1 is
 * started, takes the second half, and core 0 does the first half. The time for
 * two cores includes starting core 1: the serial part of Amdahl's law. */
#include "lab.h"

#define N 2048
static volatile uint32_t data[N];
static volatile uint32_t result1, done1; /* written by core 1 with atomics */

static uint32_t __attribute__((noinline)) job(uint32_t from, uint32_t to)
{
    uint32_t s = 0;
#ifdef KERNEL_MEMORY
    for (uint32_t i = from; i < to; i++)
        s += data[i];
#else
    for (uint32_t i = from; i < to; i++) {  /* a small hash, all in registers */
        uint32_t x = i;
        for (int k = 0; k < 4; k++)
            x = (x ^ (x >> 3)) + (x << 2) + 0x9E37u;
        s += x;
    }
#endif
    return s;
}

static int core1(void)
{
    uint32_t s = job(N / 2, N);
    atomic_store(&result1, s);
    atomic_store(&done1, 1);
    return 0;
}

int main(void)
{
    lab_uart_setup();
#ifdef KERNEL_MEMORY
    const char *kernel = "memory";
#else
    const char *kernel = "compute";
#endif
    neorv32_uart0_printf("%u core(s), kernel: %s\n", neorv32_sysinfo_numcores(), kernel);
    for (uint32_t i = 0; i < N; i++)
        data[i] = i;
    lab_publish(); /* make the array visible to core 1 (matters with caches) */

    uint32_t t0 = lab_cycles();
    uint32_t one = job(0, N);
    uint32_t t1 = lab_cycles();

    uint32_t t2 = lab_cycles();
    lab_start_core1(core1);
    uint32_t s0 = job(0, N / 2);
    while (atomic_load(&done1) == 0)
        ;
    uint32_t two = s0 + atomic_load(&result1);
    uint32_t t3 = lab_cycles();

    uint32_t c1 = t1 - t0, c2 = t3 - t2;
    neorv32_uart0_printf("1 core:  %u cycles\n2 cores: %u cycles\nspeedup: %u.%u%u\n",
                         c1, c2, c1 / c2, (c1 * 10 / c2) % 10, (c1 * 100 / c2) % 10);
    lab_done(one == two);
}
