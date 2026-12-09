/* Lab H2, step 2: bare metal with interrupts, all work in the handler.
 * The main loop only does background work. A rising edge on an event pin
 * interrupts it, and the handler answers the event right there, including
 * the 3000 cycles of work for a slow event. */
#include "lab.h"

static void gpio_isr(void)
{
    uint32_t pending = neorv32_gpio_irq_get();
    neorv32_gpio_irq_clr(pending);
    if (pending & (1u << FAST_PIN))
        fast_answer();
    if (pending & (1u << SLOW_PIN))
        slow_answer(); /* 3000 cycles with interrupts disabled */
}

int main(void)
{
    neorv32_rte_setup();
    lab_uart_setup();
    neorv32_uart0_printf("interrupts, all work in the handler\n");

    neorv32_rte_handler_install(GPIO_TRAP_CODE, gpio_isr);
    lab_gpio_irq_setup();
    neorv32_cpu_csr_set(CSR_MIE, 1u << GPIO_FIRQ_ENABLE);
    neorv32_cpu_csr_set(CSR_MSTATUS, 1u << CSR_MSTATUS_MIE);
    lab_ready();

    while (1)
        bg_unit();
}
