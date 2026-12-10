/* Lab H3, step 3: core 0 hands a value to core 1 through memory, with
 * non-coherent data caches (CACHES=1). The classic "message passing":
 *   producer (core 0): data = 42; flag = 1;
 *   consumer (core 1): wait until flag == 1; read data
 * FLAG_MODE=0: no fences at all
 * FLAG_MODE=1: fences on the producer only
 * FLAG_MODE=2: fences on both sides
 * FLAG_MODE=3: the flag with atomics (always in memory), but no fences for the data
 * Core 1 gives up after LIMIT tries and reports 9999. The result is the value
 * core 1 read from `data` (42 is right). data and flag are in different cache blocks. */
#include "lab.h"

#ifndef FLAG_MODE
#define FLAG_MODE 0
#endif
#define LIMIT 3000

static volatile uint32_t __attribute__((aligned(32))) data;
static volatile uint32_t __attribute__((aligned(32))) flag;
static volatile uint32_t __attribute__((aligned(32))) report, reported, spinning;

static int core1(void)
{
    uint32_t seen = 0;
    for (int i = 0; i < LIMIT && !seen; i++) {
#if FLAG_MODE == 2
        asm volatile ("fence r, r" ::: "memory"); /* drop my cached copies: acquire */
#endif
#if FLAG_MODE == 3
        seen = atomic_load(&flag);
#else
        seen = flag;
#endif
        if (i == 0)
            atomic_store(&spinning, 1); /* tell core 0: I have read the flag once */
    }
    atomic_store(&report, seen ? data : 9999);
    atomic_store(&reported, 1);
    return 0;
}

int main(void)
{
    lab_uart_setup();
    neorv32_uart0_printf("message passing, MODE=%u\n", FLAG_MODE);
    lab_publish();
    lab_start_core1(core1);
    while (atomic_load(&spinning) == 0) /* core 1 has the old flag (0) in its cache now */
        ;

    data = 42;
#if FLAG_MODE == 1 || FLAG_MODE == 2
    asm volatile ("fence w, w" ::: "memory"); /* write data back before the flag: release */
#endif
#if FLAG_MODE == 3
    atomic_store(&flag, 1);
#else
    flag = 1;
#endif
#if FLAG_MODE == 1 || FLAG_MODE == 2
    asm volatile ("fence w, w" ::: "memory"); /* write the flag back */
#endif

    while (atomic_load(&reported) == 0)
        ;
    uint32_t r = atomic_load(&report);
    neorv32_uart0_printf("core 1 read data = %u%s\n", r, r == 9999 ? " (gave up: never saw the flag)" : "");
    lab_done(r);
}
