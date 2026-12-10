/* Lab H4, step 1: two guests, one CPU.
 * Guest A counts primes, guest B counts Collatz steps. Neither knows about the
 * other; the monitor gives each SLICE cycles in turn. Both print through
 * hypercalls. Guest A first measures what one hypercall costs (a "null" call). */
#include "hv.h"

static void guest_a(uint32_t *page)
{
    (void)page;
    /* a null hypercall: in, nothing, out. The monitor reads the same cycle
     * counter: it answers with the cycles to get in (a0), and when it was done (a1). */
    register uint32_t a7 asm("a7") = HC_NOP;
    register uint32_t a0 asm("a0");
    register uint32_t a1 asm("a1");
    uint32_t t0 = guest_cycles();
    a0 = t0;
    asm volatile ("ecall" : "+r"(a0), "=r"(a1) : "r"(a7) : "memory");
    uint32_t t1 = guest_cycles();
    uint32_t in = a0, handler = a1 - t0 - in, out = t1 - a1;
    hc_puts("a null hypercall took ");
    hc_putu(t1 - t0);
    hc_puts(" cycles: in ");
    hc_putu(in);
    hc_puts(", monitor ");
    hc_putu(handler);
    hc_puts(", out ");
    hc_putu(out);
    hc_puts("\n");

    uint32_t primes = 0;
    for (uint32_t n = 2; n < 1500; n++) {
        uint32_t d = 2;
        while (d * d <= n && n % d)
            d++;
        if (d * d > n && ++primes % 50 == 0) {
            hc_putu(primes);
            hc_puts(" primes so far\n");
        }
    }
    hc_exit(primes);
}

static void guest_b(uint32_t *page)
{
    (void)page;
    uint32_t total = 0;
    for (uint32_t n = 1; n <= 300; n++) {
        uint32_t x = n;
        while (x != 1) {
            x = (x & 1) ? 3 * x + 1 : x / 2;
            total++;
        }
        if (n % 50 == 0) {
            hc_putu(n);
            hc_puts(" numbers done\n");
        }
    }
    hc_exit(total);
}

const struct guest_def lab_guests[] = {{"A", guest_a}, {"B", guest_b}};
const int lab_num_guests = 2;

uint32_t lab_result(struct vm *vms)
{
    neorv32_uart0_printf("[monitor] results: A = %u primes, B = %u Collatz steps\n", vms[0].result, vms[1].result);
    return vms[0].result + vms[1].result;
}
