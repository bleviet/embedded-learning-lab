/* Lab H3, step 2: two cores, one counter. Each core adds 1, N times.
 *   a) plain:  counter++  (load, add, store: three instructions)
 *   b) atomic: amoadd     (one indivisible read-modify-write on memory)
 *   c) lock:   a spinlock (lr/sc) around counter++
 * Both cores start each phase together: core 0 sets `phase`, core 1 waits for it. */
#include "lab.h"

#define N 1000
static volatile uint32_t counter, phase, finished, lock;

static void spin_lock(void)
{
    while (!__sync_bool_compare_and_swap(&lock, 0, 1)) /* lr.w / sc.w loop */
        ;
}
static void spin_unlock(void) { atomic_store(&lock, 0); }

static void count(uint32_t how)
{
    for (int i = 0; i < N; i++) {
        if (how == 1) {
            counter++;
        } else if (how == 2) {
            atomic_add(&counter, 1);
        } else {
            spin_lock();
            counter++;
            spin_unlock();
        }
    }
    atomic_add(&finished, 1);
}

static int core1(void)
{
    for (uint32_t p = 1; p <= 3; p++) {
        while (atomic_load(&phase) != p)
            ;
        count(p);
    }
    return 0;
}

int main(void)
{
    static const char *name[] = {"", "plain counter++", "atomic amoadd  ", "spinlock (lr/sc)"};
    lab_uart_setup();
    neorv32_uart0_printf("2 cores, each adds 1 to one counter %u times\n", N);
    lab_publish();
    lab_start_core1(core1);

    uint32_t plain = 0;
    for (uint32_t p = 1; p <= 3; p++) {
        atomic_store(&counter, 0);
        atomic_store(&finished, 0);
        uint32_t t0 = lab_cycles();
        atomic_store(&phase, p); /* start: core 1 is waiting for this */
        count(p);
        while (atomic_load(&finished) != 2)
            ;
        uint32_t t1 = lab_cycles();
        uint32_t c = atomic_load(&counter);
        neorv32_uart0_printf("%s: counter = %u (expected %u), %u cycles\n", name[p], c, 2 * N, t1 - t0);
        if (p == 1)
            plain = c;
    }
    lab_done(plain);
}
