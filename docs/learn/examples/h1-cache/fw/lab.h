/* Lab H1: what every lab program shares.
 *
 * CACHED / UNCACHED: the testbench's slow external memory, seen twice. Addresses
 *   below 0xF0000000 go through the data cache; 0xF0000000 and up never do.
 * lab_uart_setup(): UART0 with NEORV32's simulation mode (text appears at once).
 * lab_counters_setup(): hardware performance monitor 3 counts data-cache misses,
 *   monitor 4 counts the cycles the CPU waits for a load or store.
 * MEASURE(m, code): runs code and stores cycles, instructions, misses and wait
 *   cycles in m.
 * lab_dma(cmd): asks the testbench's DMA device to read (1) or write (2) the word
 *   at offset 0x100 of the external memory, and waits until it is done.
 * lab_done(result): GPIO bit 31 = done, bits 30..0 = result (checked against EXPECT). */
#ifndef LAB_H
#define LAB_H
#include <neorv32.h>

#define CACHED   ((volatile uint32_t *)0x40000000u)
#define UNCACHED ((volatile uint32_t *)0xF0000000u)

typedef struct { uint32_t cycles, instr, misses, wait; } meas_t;

static inline void lab_uart_setup(void)
{
    neorv32_uart0_setup(19200, 0, 0);
    NEORV32_UART0->CTRL |= 1u << UART_CTRL_TX_SIM_EN;
}

static inline void lab_counters_setup(void)
{
    neorv32_cpu_csr_write(CSR_MHPMEVENT3, 1u << HPMCNT_EVENT_DCMISS);
    neorv32_cpu_csr_write(CSR_MHPMEVENT4, 1u << HPMCNT_EVENT_WAIT_LSU);
    neorv32_cpu_csr_write(CSR_MCOUNTINHIBIT, 0);
}

#define MEASURE(m, code) do {                                           \
    uint32_t c0_ = neorv32_cpu_csr_read(CSR_MCYCLE);                    \
    uint32_t i0_ = neorv32_cpu_csr_read(CSR_MINSTRET);                  \
    uint32_t m0_ = neorv32_cpu_csr_read(CSR_MHPMCOUNTER3);              \
    uint32_t w0_ = neorv32_cpu_csr_read(CSR_MHPMCOUNTER4);              \
    code;                                                               \
    (m).cycles = neorv32_cpu_csr_read(CSR_MCYCLE) - c0_;                \
    (m).instr  = neorv32_cpu_csr_read(CSR_MINSTRET) - i0_;              \
    (m).misses = neorv32_cpu_csr_read(CSR_MHPMCOUNTER3) - m0_;          \
    (m).wait   = neorv32_cpu_csr_read(CSR_MHPMCOUNTER4) - w0_;          \
} while (0)

/* write back every dirty block and drop every block: the cache is empty afterwards */
static inline void lab_cache_clear(void) { asm volatile ("fence rw, rw" ::: "memory"); }
/* only write back dirty blocks (they stay in the cache, now clean) */
static inline void lab_cache_flush(void) { asm volatile ("fence w, w" ::: "memory"); }
/* only drop clean blocks */
static inline void lab_cache_invalidate(void) { asm volatile ("fence r, r" ::: "memory"); }

static inline void lab_dma(uint32_t cmd)
{
    neorv32_gpio_port_set(cmd);
    while ((neorv32_gpio_port_get() & 1u) == 0)
        ;
    neorv32_gpio_port_set(0);
    while ((neorv32_gpio_port_get() & 1u) != 0)
        ;
}

static inline void lab_done(uint32_t result)
{
    neorv32_gpio_port_set(0x80000000u | (result & 0x7fffffffu));
    while (1)
        ;
}
#endif
