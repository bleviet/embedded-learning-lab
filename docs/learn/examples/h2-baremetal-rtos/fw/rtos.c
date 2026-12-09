/* Lab H2, step 4: the same job with FreeRTOS. Three tasks, each written as a
 * plain loop that blocks while it has nothing to do:
 *
 *   fast  (priority 3): wait for a notification, answer the fast event
 *   slow  (priority 2): wait for a notification, do the slow work, answer
 *   bg    (priority 1): background work, forever; never waits
 *
 * The interrupt handler only notifies a task. If that task has a higher
 * priority than the one that was interrupted, the scheduler switches to it
 * before the handler returns (portYIELD_FROM_ISR): preemption.
 * -DANSWER_IN_ISR: the handler answers the fast event itself (no task switch on
 *   the urgent path); the fast task is then not needed.
 * -DSWAP_PRIO gives the slow task the higher priority instead. */
#include <FreeRTOS.h>
#include <task.h>
#include "lab.h"

#ifdef SWAP_PRIO
#define FAST_PRIO 2
#define SLOW_PRIO 3
#else
#define FAST_PRIO 3
#define SLOW_PRIO 2
#endif
#define BG_PRIO 1

extern void freertos_risc_v_trap_handler(void);
static TaskHandle_t fast_task, slow_task;

/* called by the FreeRTOS trap handler for every interrupt except the tick */
void freertos_risc_v_application_interrupt_handler(void)
{
    BaseType_t woken = pdFALSE;
    if (neorv32_cpu_csr_read(CSR_MCAUSE) == GPIO_TRAP_CODE) {
        uint32_t pending = neorv32_gpio_irq_get();
        neorv32_gpio_irq_clr(pending);
        if (pending & (1u << FAST_PIN)) {
#ifdef ANSWER_IN_ISR
            fast_answer();
#else
            vTaskNotifyGiveFromISR(fast_task, &woken);
#endif
        }
        if (pending & (1u << SLOW_PIN))
            vTaskNotifyGiveFromISR(slow_task, &woken);
    }
    portYIELD_FROM_ISR(woken);
}

static void fast(void *arg)
{
    (void)arg;
    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY); /* blocked until the handler notifies */
        fast_answer();
    }
}

static void slow(void *arg)
{
    (void)arg;
    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        slow_answer();
    }
}

static void bg(void *arg)
{
    (void)arg;
    lab_ready();
    while (1)
        bg_unit();
}

int main(void)
{
    lab_uart_setup();
    neorv32_uart0_printf("FreeRTOS %s: fast prio %u, slow prio %u, background prio %u%s\n",
                         tskKERNEL_VERSION_NUMBER, FAST_PRIO, SLOW_PRIO, BG_PRIO,
#ifdef ANSWER_IN_ISR
                         ", fast answered in the handler"
#else
                         ""
#endif
                         );

    neorv32_cpu_csr_write(CSR_MTVEC, (uint32_t)&freertos_risc_v_trap_handler);
    lab_gpio_irq_setup();
    neorv32_cpu_csr_set(CSR_MIE, 1u << GPIO_FIRQ_ENABLE);

    xTaskCreate(fast, "fast", configMINIMAL_STACK_SIZE, NULL, FAST_PRIO, &fast_task);
    xTaskCreate(slow, "slow", configMINIMAL_STACK_SIZE, NULL, SLOW_PRIO, &slow_task);
    xTaskCreate(bg,   "bg",   configMINIMAL_STACK_SIZE, NULL, BG_PRIO, NULL);
    vTaskStartScheduler(); /* starts the tick and the highest-priority ready task; never returns */
    while (1)
        ;
}
