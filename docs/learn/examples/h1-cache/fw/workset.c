/* Lab H1, step 3: the working set and the cache's shape.
 * Part A: an array is summed 4 times in a row; only the passes 2..4 are measured.
 *   As long as the array fits into the cache, those passes hit. Once it is
 *   larger than the cache, the blocks evict each other and every pass misses.
 * Part B: two words that are exactly one cache size apart, read in turns.
 *   Only 8 bytes of data, but in a direct-mapped cache both need the same
 *   block: every load evicts the other one (a conflict miss). */
#include "lab.h"

#define CACHE_BYTES (DC_BLOCKS * DC_BLOCK)

static uint32_t __attribute__((noinline)) sum(volatile uint32_t *a, int n)
{
    uint32_t s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

static uint32_t __attribute__((noinline)) pingpong(volatile uint32_t *a, volatile uint32_t *b, int n)
{
    uint32_t s = 0;
    for (int i = 0; i < n; i++)
        s += *a + *b;
    return s;
}

int main(void)
{
    lab_uart_setup();
    lab_counters_setup();
    neorv32_uart0_printf("cache: %u bytes (%u blocks of %u bytes)\n", CACHE_BYTES, DC_BLOCKS, DC_BLOCK);

    uint32_t fits = 0;
    neorv32_uart0_printf("A: array size -> misses in passes 2..4, cycles/load\n");
    for (int bytes = CACHE_BYTES / 4; bytes <= CACHE_BYTES * 2; bytes *= 2) {
        int n = bytes / 4;
        meas_t m;
        lab_cache_clear();
        sum(CACHED, n);                          /* pass 1: warm up (not measured) */
        MEASURE(m, for (int p = 0; p < 3; p++) sum(CACHED, n));
        neorv32_uart0_printf("  %u bytes: %u misses, %u cycles/load\n",
                             bytes, m.misses, m.cycles / (3 * n));
        if (m.misses == 0)
            fits++;
    }

    neorv32_uart0_printf("B: two words, 100 rounds -> misses\n");
    meas_t near, far;
    lab_cache_clear();
    MEASURE(near, pingpong(&CACHED[0], &CACHED[DC_BLOCK / 4], 100));
    lab_cache_clear();
    MEASURE(far, pingpong(&CACHED[0], &CACHED[CACHE_BYTES / 4], 100));
    neorv32_uart0_printf("  %u bytes apart: %u misses, %u cycles/round\n", DC_BLOCK, near.misses, near.cycles / 100);
    neorv32_uart0_printf("  %u bytes apart: %u misses, %u cycles/round\n", CACHE_BYTES, far.misses, far.cycles / 100);

    /* result: how many array sizes fitted (3: 1/4, 1/2 and 1x the cache) plus 4 if the
     * conflict case missed on (nearly) every load */
    lab_done(fits + (far.misses >= 190 ? 4 : 0));
}
