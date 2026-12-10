/* Lab H4, step 4: whose time?
 * Guest A times the same piece of work three times with the cycle counter.
 * Guest B is busy all the while, so the monitor switches between them.
 * VTIME=0: the guest reads the real cycle counter (mcounteren lets it).
 * VTIME=1: reading the counter traps; the monitor answers with the guest's
 *          virtual time, the cycles it has actually run.
 * -DSOLO: guest A alone, no time slices: the baseline. */
#include "hv.h"

static uint32_t __attribute__((noipa)) work(uint32_t n) /* noipa: really call it, every time */
{
    uint32_t s = 0;
    for (uint32_t i = 0; i < n; i++)
        s += i ^ (s >> 3);
    return s;
}

static void guest_a(uint32_t *page)
{
    uint32_t took = 0;
    for (int k = 0; k < 3; k++) {
        uint32_t t0 = guest_cycles();
        page[k + 1] = work(16000);
        uint32_t t1 = guest_cycles();
        took = t1 - t0;
        hc_puts("work took ");
        hc_putu(took);
        hc_puts(" cycles\n");
    }
    hc_exit(took);
}

static void guest_b(uint32_t *page)
{
    page[1] = work(60000);
    hc_puts("busy work done\n");
    hc_exit(0);
}

const struct guest_def lab_guests[] = {{"A", guest_a}, {"B", guest_b}};
#ifdef SOLO
const int lab_num_guests = 1;
#else
const int lab_num_guests = 2;
#endif

uint32_t lab_result(struct vm *vms)
{
    return vms[0].result;
}
