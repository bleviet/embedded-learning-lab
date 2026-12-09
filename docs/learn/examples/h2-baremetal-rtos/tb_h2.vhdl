-- Lab H2: bare metal vs. RTOS on NEORV32. The testbench is the outside world.
--
-- It raises two kinds of events on GPIO inputs and measures, in clock cycles,
-- how long the firmware takes to answer them:
--
--   fast event (pin 0): about every 5000 cycles (pseudo-random, the same
--     sequence for every program). Its number is on in(15..8); the firmware
--     answers by copying it to out(7..0). Deadline: 2500 cycles (25 us).
--   slow event (pin 1): every 25000 cycles. Its number is on in(23..16); the
--     firmware must do about 3000 cycles of work, then copy it to out(15..8).
--
-- A request stays high until it is answered (or until it is lost after
-- 100000 cycles). out(31) = 1 says "firmware ready"; out(30..16) counts the
-- units of background work the firmware has finished. After n_fast fast
-- events the testbench reports the statistics and ends the simulation. The
-- result is the number of fast events that missed their deadline.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library neorv32;
use neorv32.neorv32_package.all;

entity tb_h2 is
  generic (
    expected   : natural  := 0;      -- expected number of missed deadlines
    n_fast     : positive := 40;     -- fast events to send
    deadline   : positive := 2500;   -- cycles a fast event may take (25 us)
    slow_every : positive := 25000;  -- cycles between slow events
    bg_unit    : positive := 500     -- cycles of one unit of background work (for the share)
  );
end entity;

architecture sim of tb_h2 is
  constant f_clk : natural := 100_000_000; -- 100 MHz
  constant t_clk : time    := 10 ns;
  constant lost  : natural := 100_000;     -- a request unanswered this long is lost

  signal clk      : std_ulogic := '0';
  signal rstn     : std_ulogic := '0';
  signal running  : boolean := true;
  signal gpio_out : std_ulogic_vector(31 downto 0);
  signal gpio_in  : std_ulogic_vector(31 downto 0) := (others => '0');
begin

  clk  <= not clk after t_clk / 2 when running;
  rstn <= '0', '1' after 10 * t_clk;

  dut: entity neorv32.neorv32_top
  generic map (
    CLOCK_FREQUENCY  => f_clk,
    BOOT_MODE_SELECT => 2,           -- start from the pre-initialized IMEM
    RISCV_ISA_Zicntr => true,
    IMEM_EN          => true,
    IMEM_SIZE        => 32*1024,
    DMEM_EN          => true,
    DMEM_SIZE        => 16*1024,
    IO_GPIO_NUM      => 32,          -- 32 inputs (interrupt-capable) and outputs
    IO_CLINT_EN      => true,        -- machine timer: the RTOS tick
    IO_UART0_EN      => true
  )
  port map (
    clk_i  => clk,
    rstn_i => rstn,
    gpio_o => gpio_out,
    gpio_i => gpio_in
  );

  world: process
    variable cycle : natural := 0;
    -- fast events
    variable lfsr       : unsigned(15 downto 0) := x"ACE1";
    variable next_fast  : natural;
    variable f_id       : natural := 0;
    variable f_pending  : boolean := false;
    variable f_start    : natural;
    variable f_sent, f_done, f_miss, f_lost : natural := 0;
    variable f_min      : natural := natural'high;
    variable f_max, f_sum : natural := 0;
    -- slow events
    variable next_slow  : natural;
    variable s_id       : natural := 0;
    variable s_pending  : boolean := false;
    variable s_start    : natural;
    variable s_done, s_max : natural := 0;
    -- background work
    variable bg0, bg1   : natural := 0;
    variable lat        : natural;

    impure function rnd return natural is -- 16-bit Fibonacci LFSR
    begin
      lfsr := lfsr(14 downto 0) & (lfsr(15) xor lfsr(13) xor lfsr(12) xor lfsr(10));
      return to_integer(lfsr(11 downto 0)); -- 0..4095
    end function;
  begin
    wait until rstn = '1';
    -- wait for "firmware ready"
    while gpio_out(31) /= '1' loop
      wait until rising_edge(clk);
      cycle := cycle + 1;
    end loop;
    report "firmware ready after " & natural'image(cycle) & " cycles";
    bg0       := to_integer(unsigned(gpio_out(30 downto 16)));
    cycle     := 0;
    next_fast := 3000 + rnd;
    next_slow := 7000;

    while f_done + f_lost < n_fast loop
      wait until rising_edge(clk);
      cycle := cycle + 1;

      -- fast event: raise, then wait for the answer
      if not f_pending and f_sent < n_fast and cycle >= next_fast then
        f_id := (f_id + 1) mod 256;
        gpio_in(15 downto 8) <= std_ulogic_vector(to_unsigned(f_id, 8));
        gpio_in(0) <= '1';
        f_pending := true;
        f_start   := cycle;
        f_sent    := f_sent + 1;
      elsif f_pending then
        lat := cycle - f_start;
        if to_integer(unsigned(gpio_out(7 downto 0))) = f_id then
          gpio_in(0) <= '0';
          f_pending := false;
          f_done := f_done + 1;
          f_sum  := f_sum + lat;
          if lat < f_min then f_min := lat; end if;
          if lat > f_max then f_max := lat; end if;
          if lat > deadline then f_miss := f_miss + 1; end if;
          next_fast := cycle + 3000 + rnd;
        elsif lat > lost then
          gpio_in(0) <= '0';
          f_pending := false;
          f_lost := f_lost + 1;
          next_fast := cycle + 3000 + rnd;
        end if;
      end if;

      -- slow event
      if not s_pending and cycle >= next_slow then
        s_id := (s_id + 1) mod 256;
        gpio_in(23 downto 16) <= std_ulogic_vector(to_unsigned(s_id, 8));
        gpio_in(1) <= '1';
        s_pending := true;
        s_start   := cycle;
        next_slow := next_slow + slow_every;
      elsif s_pending and to_integer(unsigned(gpio_out(15 downto 8))) = s_id then
        gpio_in(1) <= '0';
        s_pending := false;
        s_done := s_done + 1;
        if cycle - s_start > s_max then s_max := cycle - s_start; end if;
      end if;
    end loop;

    bg1 := to_integer(unsigned(gpio_out(30 downto 16)));
    report "fast events: " & natural'image(f_done) & " answered, latency min " &
           natural'image(f_min) & " / avg " & natural'image(f_sum / f_done) &
           " / max " & natural'image(f_max) & " cycles; " & natural'image(f_miss) &
           " missed the deadline of " & natural'image(deadline) & "; " &
           natural'image(f_lost) & " lost";
    report "slow events: " & natural'image(s_done) & " done, max " &
           natural'image(s_max) & " cycles from request to answer";
    report "background: " & natural'image((bg1 - bg0) mod 32768) & " units in " &
           natural'image(cycle) & " cycles = " &
           natural'image(((bg1 - bg0) mod 32768) * bg_unit * 100 / cycle) & " % of the CPU";
    assert f_miss = expected
      report "FAIL: expected " & natural'image(expected) & " missed deadlines" severity failure;
    report "PASS";
    running <= false;
    wait;
  end process;

end architecture;
