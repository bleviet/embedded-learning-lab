/* Lab H4, step 2: isolation.
 * Guest A keeps a secret in its own page and goes on working. Guest B reads A's
 * page. With ISOLATION=1 (default) PMP lets B reach only its own page: the load
 * traps, and the monitor stops B. With ISOLATION=0 both guests share one PMP
 * region, as if the hypervisor had mapped all guest memory into every guest. */
#include "hv.h"

#define SECRET 0x5EC2E7u

static void guest_a(uint32_t *page)
{
    page[0] = SECRET;
    hc_puts("my secret is in my page at 0x80004000\n");
    uint32_t sum = 0;
    for (uint32_t i = 0; i < 20000; i++)
        sum += i ^ (sum >> 3);
    hc_puts("done, still running\n");
    hc_exit(sum);
}

static void guest_b(uint32_t *page)
{
    (void)page;
    hc_puts("reading guest A's page at 0x80004000\n");
    uint32_t v = *(volatile uint32_t *)GUEST_A_BASE;
    hc_puts("got ");
    hc_putu(v);
    hc_puts("\n");
    hc_exit(v);
}

const struct guest_def lab_guests[] = {{"A", guest_a}, {"B", guest_b}};
const int lab_num_guests = 2;

/* 1 if B was stopped, otherwise what B read */
uint32_t lab_result(struct vm *vms)
{
    return vms[1].state == VM_STOPPED ? 1 : vms[1].result;
}
