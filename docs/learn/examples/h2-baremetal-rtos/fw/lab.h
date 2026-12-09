/* Lab H2: what every program shares. The contract with tb_h2.vhdl:
 *
 *   in(0)  fast request   in(15..8)  its number   answer: out(7..0)  = number
 *   in(1)  slow request   in(23..16) its number   answer: out(15..8) = number,
 *                                                 after SLOW_WORK of work
 *   out(31) = firmware ready, out(30..16) = background units done
 *
 * The output port is shared by the background loop and the event handlers, so
 * every write goes through lab_out(), a read-modify-write of a shadow copy with
 * interrupts disabled: a critical section. */
#ifndef LAB_H
#define LAB_H
#include <neorv32.h>

#ifndef SLOW_WORK
#define SLOW_WORK 3000 /* cycles of work per slow event */
#endif
#ifndef BG_UNIT
#define BG_UNIT 500    /* cycles of one unit of background work */
#endif

#define FAST_PIN 0
#define SLOW_PIN 1

static volatile uint32_t lab_shadow;
static volatile uint32_t bg_units;

static inline void lab_uart_setup(void)
{
    neorv32_uart0_setup(19200, 0, 0);
    NEORV32_UART0->CTRL |= 1u << UART_CTRL_TX_SIM_EN;
}

static inline void lab_out(uint32_t mask, uint32_t value)
{
    uint32_t mstatus = neorv32_cpu_csr_read(CSR_MSTATUS);
    neorv32_cpu_csr_clr(CSR_MSTATUS, 1u << CSR_MSTATUS_MIE); /* enter critical section */
    lab_shadow = (lab_shadow & ~mask) | (value & mask);
    neorv32_gpio_port_set(lab_shadow);
    neorv32_cpu_csr_write(CSR_MSTATUS, mstatus);               /* leave: restore MIE */
}

static inline uint32_t lab_in(void) { return neorv32_gpio_port_get(); }
static inline uint32_t fast_id(void) { return (lab_in() >> 8) & 0xff; }
static inline uint32_t slow_id(void) { return (lab_in() >> 16) & 0xff; }

/* busy work: one pass of the loop is 5 instructions, about 24 cycles on this CPU
 * (the counter is volatile, so it lives in memory). WORK(c) takes about c cycles;
 * the division happens at compile time (RV32I has no divide instruction). */
static void __attribute__((noinline)) work(uint32_t passes)
{
    for (volatile uint32_t i = 0; i < passes; i++)
        ;
}
#define WORK(c) work((c) / 24)

/* print what the work really costs on this CPU, measured with mcycle */
static inline void lab_calibrate(void)
{
    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    WORK(SLOW_WORK);
    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    WORK(BG_UNIT);
    uint32_t c2 = neorv32_cpu_csr_read(CSR_MCYCLE);
    neorv32_uart0_printf("slow work: %u cycles, background unit: %u cycles\n", c1 - c0, c2 - c1);
}

static inline void fast_answer(void) { lab_out(0x000000ffu, fast_id()); }

static inline void slow_answer(void)
{
    uint32_t id = slow_id();
    WORK(SLOW_WORK);
    lab_out(0x0000ff00u, id << 8);
}

static inline void bg_unit(void)
{
    WORK(BG_UNIT);
    bg_units++;
    lab_out(0x7fff0000u, bg_units << 16);
}

static inline void lab_ready(void) { lab_out(0x80000000u, 0x80000000u); }

/* rising edge on the two event pins raises the GPIO interrupt (FIRQ 8) */
static inline void lab_gpio_irq_setup(void)
{
    neorv32_gpio_irq_setup(FAST_PIN, GPIO_TRIG_EDGE_RISING);
    neorv32_gpio_irq_setup(SLOW_PIN, GPIO_TRIG_EDGE_RISING);
    neorv32_gpio_irq_clr(-1);
    neorv32_gpio_irq_enable((1u << FAST_PIN) | (1u << SLOW_PIN));
}
#endif
