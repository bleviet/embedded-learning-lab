/* Lab C3: what every lab program shares.
 *
 * lab_uart_setup(): UART0 at 19200 baud, plus the NEORV32 "simulation mode": in a
 *   simulation, every character written to the UART is printed on the simulator
 *   console at once, instead of being shifted out bit by bit (about 52 µs per bit).
 * lab_done(result): the contract with tb_c3.vhdl. GPIO bit 31 = done,
 *   bits 30..0 = result; the testbench compares the result with EXPECT. */
#ifndef LAB_H
#define LAB_H
#include <neorv32.h>

static inline void lab_uart_setup(void)
{
    neorv32_uart0_setup(19200, 0, 0);
    NEORV32_UART0->CTRL |= 1u << UART_CTRL_TX_SIM_EN;
}

static inline void lab_done(uint32_t result)
{
    neorv32_gpio_port_set(0x80000000u | (result & 0x7fffffffu));
    while (1)
        ;
}
#endif
