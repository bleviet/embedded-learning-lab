/* Lab H3, step 4: two counters, one cache block (CACHES=1).
 * Core 0 increments a, core 1 increments b, 200 times each. They never touch each
 * other's counter, and both publish every increment with fence rw,rw. But the
 * cache writes back whole 32-byte blocks: without -DPAD, a and b share a block,
 * and each write-back puts the writer's old copy of the other counter back into
 * memory. With -DPAD they are 32 bytes apart, in different blocks. */
#include "lab.h"

#define N 200
struct counters {
    volatile uint32_t a;
#ifdef PAD
    uint32_t pad[7];         /* 28 bytes: b starts in the next 32-byte block */
#endif
    volatile uint32_t b;
};
static struct counters __attribute__((aligned(32))) c;
static volatile uint32_t __attribute__((aligned(32))) finished;

static int core1(void)
{
    for (int i = 0; i < N; i++) {
        c.b++;
        lab_publish();
    }
    atomic_add(&finished, 1);
    return 0;
}

int main(void)
{
    lab_uart_setup();
#ifdef PAD
    neorv32_uart0_printf("a at %x, b at %x: different blocks\n", (uint32_t)&c.a, (uint32_t)&c.b);
#else
    neorv32_uart0_printf("a at %x, b at %x: the same block\n", (uint32_t)&c.a, (uint32_t)&c.b);
#endif
    lab_publish();
    lab_start_core1(core1);
    for (int i = 0; i < N; i++) {
        c.a++;
        lab_publish();
    }
    while (atomic_load(&finished) == 0)
        ;
    lab_publish();
    neorv32_uart0_printf("a = %u, b = %u (expected %u each)\n", c.a, c.b, N);
    lab_done(c.a + c.b);
}
