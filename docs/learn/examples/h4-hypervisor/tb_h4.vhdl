-- Lab H4: NEORV32 with user mode and physical memory protection (PMP),
-- the hardware a small hypervisor ("monitor") needs.
--
-- One RV32IM core. The monitor runs in machine mode (M), the two guests run in
-- user mode (U). PMP decides which addresses user mode may touch: everything
-- else traps into the monitor. DMEM is 32 KiB: the monitor uses the first
-- 16 KiB, each guest gets 8 KiB of its own.
--
-- As in lab C3: the firmware ends by writing 0x80000000 + result to the GPIO
-- output port; the testbench compares the result with a generic.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library neorv32;
use neorv32.neorv32_package.all;

entity tb_h4 is
  generic (
    expected   : natural := 0;          -- result the firmware must report
    max_cycles : natural := 3_000_000   -- give up after this many clock cycles
  );
end entity;

architecture sim of tb_h4 is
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
    CLOCK_FREQUENCY   => f_clk,
    BOOT_MODE_SELECT  => 2,          -- start from the pre-initialized IMEM
    RISCV_ISA_M       => true,       -- multiply/divide
    RISCV_ISA_U       => true,       -- user mode: where the guests run
    RISCV_ISA_Zicntr  => true,       -- cycle counter (mcycle, and cycle for user mode)
    PMP_NUM_REGIONS   => 4,          -- physical memory protection: 4 regions
    PMP_MIN_GRANULARITY => 4,
    PMP_TOR_MODE_EN   => true,       -- "top of range" regions: [previous address, this address)
    IMEM_EN           => true,
    IMEM_SIZE         => 32*1024,
    DMEM_EN           => true,
    DMEM_SIZE         => 32*1024,
    IO_GPIO_NUM       => 32,
    IO_CLINT_EN       => true,       -- machine timer: the monitor's time slices
    IO_UART0_EN       => true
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
      report "FAIL: no result after " & natural'image(max_cycles) & " cycles" severity failure;
    end if;
    result := to_integer(unsigned(gpio_out(30 downto 0)));
    report "result = " & natural'image(result) & " after " & natural'image(cycles) & " cycles";
    assert result = expected
      report "FAIL: expected " & natural'image(expected) severity failure;
    report "PASS";
    running <= false;
    wait;
  end process;

end architecture;
