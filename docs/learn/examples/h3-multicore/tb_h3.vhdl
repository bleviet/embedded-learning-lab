-- Lab H3: NEORV32 as a dual-core processor (SMP), with or without caches.
--
-- Two identical RV32IA cores share IMEM, DMEM and the peripherals through one
-- round-robin bus arbiter. With caches = true, each core gets its own
-- instruction and data cache; NEORV32 has no cache snooping, so the data
-- caches are NOT coherent: software must use fence or atomic accesses.
--
-- As in lab C3: the firmware (core 0) ends by writing 0x80000000 + result to
-- the GPIO output port; the testbench compares the result with a generic.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library neorv32;
use neorv32.neorv32_package.all;

entity tb_h3 is
  generic (
    expected   : natural := 0;          -- result the firmware must report
    max_cycles : natural := 3_000_000;  -- give up after this many clock cycles
    dual       : boolean := true;       -- two cores (SMP)
    caches     : boolean := false       -- an i-cache and a d-cache per core
  );
end entity;

architecture sim of tb_h3 is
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
    DUAL_CORE_EN      => dual,
    BOOT_MODE_SELECT  => 2,          -- start from the pre-initialized IMEM
    RISCV_ISA_C       => true,       -- compressed instructions (the toolchain ships rv32imac libraries)
    RISCV_ISA_M       => true,       -- multiply/divide
    RISCV_ISA_Zaamo   => true,       -- atomic read-modify-write (amoadd, amoswap, ...)
    RISCV_ISA_Zalrsc  => true,       -- load-reserved / store-conditional
    RISCV_ISA_Zicntr  => true,
    ICACHE_EN         => caches,
    ICACHE_NUM_BLOCKS => 32,
    DCACHE_EN         => caches,
    DCACHE_NUM_BLOCKS => 32,
    CACHE_BLOCK_SIZE  => 32,
    IMEM_EN           => true,
    IMEM_SIZE         => 32*1024,
    DMEM_EN           => true,
    DMEM_SIZE         => 16*1024,
    IO_GPIO_NUM       => 32,
    IO_CLINT_EN       => true,       -- needed to start core 1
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
