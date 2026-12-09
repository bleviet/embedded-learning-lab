/* Lab H2, step 3: bare metal, "foreground/background". The handler does only
 * what is urgent: it answers a fast event at once and, for a slow event, only
 * sets a flag. The main loop does the slow work when it gets to it. */
#include "lab.h"

static volatile int slow_flag;

static void gpio_isr(void)
{
    uint32_t pending = neorv32_gpio_irq_get();
    neorv32_gpio_irq_clr(pending);
    if (pending & (1u << FAST_PIN))
        fast_answer();
    if (pending & (1u << SLOW_PIN))
        slow_flag = 1; /* deferred: done in the main loop */
}

int main(void)
{
    neorv32_rte_setup();
    lab_uart_setup();
    neorv32_uart0_printf("interrupts, slow work deferred to the main loop\n");

    neorv32_rte_handler_install(GPIO_TRAP_CODE, gpio_isr);
    lab_gpio_irq_setup();
    neorv32_cpu_csr_set(CSR_MIE, 1u << GPIO_FIRQ_ENABLE);
    neorv32_cpu_csr_set(CSR_MSTATUS, 1u << CSR_MSTATUS_MIE);
    lab_ready();

    while (1) {
        if (slow_flag) {
            slow_flag = 0;
            slow_answer(); /* interrupts stay enabled: a fast event can interrupt this */
        }
        bg_unit();
    }
}
