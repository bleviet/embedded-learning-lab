/* Lab H1, step 2: spatial locality.
 * Always 128 loads from the cached window, cache empty at the start, but the
 * distance between two loads (the stride) grows: 4, 8, 16, 32, 64 bytes.
 * A block of DC_BLOCK bytes is fetched whole, so small strides share blocks. */
#include "lab.h"

#define LOADS 128

static uint32_t __attribute__((noinline)) walk(volatile uint32_t *a, int stride_words)
{
    uint32_t s = 0;
    for (int i = 0; i < LOADS; i++)
        s += a[i * stride_words];
    return s;
}

int main(void)
{
    lab_uart_setup();
    lab_counters_setup();
    neorv32_uart0_printf("cache: %u blocks of %u bytes\n", DC_BLOCKS, DC_BLOCK);

    uint32_t misses_at_block = 0;
    for (int stride = 4; stride <= 64; stride *= 2) {
        meas_t m;
        lab_cache_clear();
        MEASURE(m, walk(CACHED, stride / 4));
        neorv32_uart0_printf("stride %u bytes: %u misses for %u loads, %u cycles/load\n",
                             stride, m.misses, LOADS, m.cycles / LOADS);
        if (stride == DC_BLOCK)
            misses_at_block = m.misses;
    }
    lab_done(misses_at_block);
}
