-- Lab C3: self-checking testbench for the NEORV32 processor.
--
-- One small NEORV32 (single core, RV32I + Zicsr + Zicntr, IMEM, DMEM,
-- UART0, CLINT, GPIO) runs the firmware image that "make" installed
-- into neorv32_imem_image.vhd.
--
-- The firmware ends by writing 0x80000000 + result to the GPIO output
-- port: bit 31 is the "done" flag, bits 30..0 are the result. The
-- testbench waits for bit 31, compares the result with a generic and
-- ends the simulation. A wrong result or a timeout ends it with an error.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library neorv32;
use neorv32.neorv32_package.all;

entity tb_c3 is
  generic (
    expected   : natural := 143;     -- result the firmware must report
    max_cycles : natural := 200_000; -- give up after this many clock cycles
    cfu        : boolean := false    -- implement the custom functions unit
  );
end entity;

architecture sim of tb_c3 is
  constant f_clk  : natural := 100_000_000; -- 100 MHz
  constant t_clk  : time    := 10 ns;
  signal clk      : std_ulogic := '0';
  signal rstn     : std_ulogic := '0';
  signal gpio_out : std_ulogic_vector(31 downto 0);
  signal running  : boolean := true;
begin

  clk  <= not clk after t_clk / 2 when running;
  rstn <= '0', '1' after 10 * t_clk;

  dut: entity neorv32.neorv32_top
  generic map (
    CLOCK_FREQUENCY  => f_clk,
    TRACE_SIMLOG_EN  => true,      -- write neorv32_trace0.log
    BOOT_MODE_SELECT => 2,         -- start from the pre-initialized IMEM
    RISCV_ISA_Zicntr => true,      -- cycle, instret and time counters
    RISCV_ISA_Xcfu   => cfu,       -- custom functions unit (custom-0/1)
    IMEM_EN          => true,
    IMEM_SIZE        => 16*1024,
    DMEM_EN          => true,
    DMEM_SIZE        => 8*1024,
    IO_GPIO_NUM      => 32,
    IO_CLINT_EN      => true,      -- machine timer
    IO_UART0_EN      => true
  )
  port map (
    clk_i  => clk,
    rstn_i => rstn,
    gpio_o => gpio_out
  );

  check: process
    variable cycles : natural := 0;
    variable result : natural;
  begin
    wait until rstn = '1';
    while gpio_out(31) /= '1' and cycles < max_cycles loop
      wait until rising_edge(clk);
      cycles := cycles + 1;
    end loop;
    if gpio_out(31) /= '1' then
      report "FAIL: no result after " & natural'image(max_cycles) & " cycles"
        severity failure;
    end if;
    result := to_integer(unsigned(gpio_out(30 downto 0)));
    report "result = " & natural'image(result) & " after " &
           natural'image(cycles) & " cycles";
    assert result = expected
      report "FAIL: expected " & natural'image(expected) severity failure;
    report "PASS";
    running <= false;
    wait;
  end process;

end architecture;
