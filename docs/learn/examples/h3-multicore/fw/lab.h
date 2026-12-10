/* Lab H3: what every program shares.
 *
 * lab_start_core1(fn): starts core 1 at fn, with its own 2 KiB stack.
 * The shared variables live in DMEM (0x8000_0000). With CACHES=1 that is cached
 * memory, and each core has its own data cache: no snooping, so a core sees what
 * the other wrote only after a fence on both sides (see step 3).
 *
 * Synchronization helpers:
 *   lab_publish()  fence rw,rw: write back my dirty blocks and drop my cached copies
 *                  (NEORV32: "for a full synchronization, use fence rw,rw")
 *   amoadd/amoswap atomic read-modify-write on memory; NEORV32 executes them on
 *                  memory, past the cache, so both cores see the same value
 * lab_done(result): GPIO bit 31 = done, bits 30..0 = result (checked against EXPECT). */
#ifndef LAB_H
#define LAB_H
#include <neorv32.h>

static volatile uint8_t __attribute__((aligned(16))) lab_core1_stack[2048];

static inline void lab_uart_setup(void)
{
    neorv32_uart0_setup(19200, 0, 0);
    NEORV32_UART0->CTRL |= 1u << UART_CTRL_TX_SIM_EN;
}

static inline uint32_t lab_cycles(void) { return neorv32_cpu_csr_read(CSR_MCYCLE); }

static inline void lab_publish(void) { asm volatile ("fence rw, rw" ::: "memory"); }

static inline uint32_t atomic_load(volatile uint32_t *p) { return neorv32_cpu_amoadd((uint32_t)p, 0); }
static inline void atomic_store(volatile uint32_t *p, uint32_t v) { neorv32_cpu_amoswap((uint32_t)p, v); }
static inline uint32_t atomic_add(volatile uint32_t *p, uint32_t v) { return neorv32_cpu_amoadd((uint32_t)p, v); }

static inline int lab_start_core1(int (*fn)(void))
{
    return neorv32_smp_launch(fn, (uint8_t *)lab_core1_stack, sizeof(lab_core1_stack));
}

static inline void lab_done(uint32_t result)
{
    neorv32_gpio_port_set(0x80000000u | (result & 0x7fffffffu));
    while (1)
        ;
}
#endif
