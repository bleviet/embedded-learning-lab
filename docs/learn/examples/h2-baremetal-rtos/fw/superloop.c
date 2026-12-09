/* Lab H2, step 1: bare metal, a super-loop. No interrupts: the loop looks at
 * both requests, answers what is there, then does one unit of background work,
 * and starts over. Simple, and every piece of work delays all the others. */
#include "lab.h"

int main(void)
{
    lab_uart_setup();
    neorv32_uart0_printf("super-loop\n");
    lab_calibrate();
    lab_ready();

    uint32_t last_fast = 0, last_slow = 0;
    while (1) {
        uint32_t in = lab_in();
        if ((in & (1u << FAST_PIN)) && fast_id() != last_fast) {
            last_fast = fast_id();
            fast_answer();
        }
        if ((in & (1u << SLOW_PIN)) && slow_id() != last_slow) {
            last_slow = slow_id();
            slow_answer();
        }
        bg_unit();
    }
}
