-- Lab H1: NEORV32 with a data cache in front of a slow external memory.
--
-- The processor (RV32I + Zicsr + Zicntr + Zihpm, IMEM, DMEM, UART0, GPIO,
-- optional d-cache) talks to this testbench over its external bus (XBUS,
-- a pipelined Wishbone bus). The testbench is three things at once:
--
--   1. A slow memory ("DRAM"), 64 KiB. The first word of an access takes
--      lat cycles; each further word of a burst (the cache fills and writes
--      back whole blocks as bursts) takes 1 cycle, as in a real DRAM.
--      Only address bits 15..0 are decoded, so the same memory appears at
--      0x4000_0000 (below CACHE_UC_BASE = 0xF000_0000: cached) and at
--      0xF000_0000 (uncached alias).
--   2. A DMA-like device that reads or writes that memory directly, behind
--      the cache's back. The firmware asks for it on GPIO out bits 1..0
--      ("01" = read the word at dev_word, "10" = write 222 there); the
--      testbench answers on GPIO in bit 0.
--   3. The result check: GPIO out bit 31 = done, bits 30..0 = result, as in
--      lab C3. At the end it also reports the bus traffic it served.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library neorv32;
use neorv32.neorv32_package.all;

entity tb_h1 is
  generic (
    expected   : natural  := 0;
    max_cycles : natural  := 3_000_000;
    dcache     : boolean  := true;   -- implement the data cache
    dc_blocks  : natural  := 32;     -- number of cache blocks
    dc_block   : natural  := 32;     -- block size in bytes
    lat        : positive := 40      -- cycles for the first word of an access
  );
end entity;

architecture sim of tb_h1 is
  constant f_clk : natural := 100_000_000; -- 100 MHz
  constant t_clk : time    := 10 ns;
  constant mem_words : natural := 16 * 1024;  -- 64 KiB
  constant dev_word  : natural := 16#100# / 4; -- the DMA device's word: offset 0x100

  signal clk     : std_ulogic := '0';
  signal rstn    : std_ulogic := '0';
  signal running : boolean := true;
  signal gpio_out, gpio_in : std_ulogic_vector(31 downto 0) := (others => '0');

  -- external bus
  signal xbus_adr, xbus_dat_o, xbus_dat_i : std_ulogic_vector(31 downto 0) := (others => '0');
  signal xbus_cti                         : std_ulogic_vector(2 downto 0);
  signal xbus_sel                         : std_ulogic_vector(3 downto 0);
  signal xbus_we, xbus_stb, xbus_cyc      : std_ulogic;
  signal xbus_ack                         : std_ulogic := '0';

  -- traffic counters, for the final report
  signal n_rd, n_wr, n_first : natural := 0;
begin

  clk  <= not clk after t_clk / 2 when running;
  rstn <= '0', '1' after 10 * t_clk;

  dut: entity neorv32.neorv32_top
  generic map (
    CLOCK_FREQUENCY   => f_clk,
    BOOT_MODE_SELECT  => 2,          -- start from the pre-initialized IMEM
    RISCV_ISA_Zicntr  => true,       -- cycle and instret counters
    RISCV_ISA_Zihpm   => true,       -- hardware performance monitors
    HPM_NUM_CNTS      => 2,          -- mhpmcounter3, mhpmcounter4
    HPM_CNT_WIDTH     => 32,
    DCACHE_EN         => dcache,
    DCACHE_NUM_BLOCKS => dc_blocks,
    CACHE_BLOCK_SIZE  => dc_block,
    CACHE_BURSTS_EN   => true,
    CACHE_UC_BASE     => x"F0000000", -- 0xF000_0000 and up is never cached
    IMEM_EN           => true,
    IMEM_SIZE         => 16*1024,
    DMEM_EN           => true,
    DMEM_SIZE         => 8*1024,
    XBUS_EN           => true,
    IO_GPIO_NUM       => 32,
    IO_UART0_EN       => true
  )
  port map (
    clk_i      => clk,
    rstn_i     => rstn,
    xbus_adr_o => xbus_adr,
    xbus_dat_o => xbus_dat_o,
    xbus_cti_o => xbus_cti,
    xbus_tag_o => open,
    xbus_we_o  => xbus_we,
    xbus_sel_o => xbus_sel,
    xbus_stb_o => xbus_stb,
    xbus_cyc_o => xbus_cyc,
    xbus_dat_i => xbus_dat_i,
    xbus_ack_i => xbus_ack,
    xbus_err_i => '0',
    gpio_o     => gpio_out,
    gpio_i     => gpio_in
  );

  -- Slow memory and DMA device. Requests (one per stb pulse) go into a queue
  -- and are answered in order: the first word after lat cycles, a word that
  -- continues a burst (next address, previous request flagged "burst") after 1.
  memory: process(clk)
    type mem_t is array (0 to mem_words-1) of std_ulogic_vector(31 downto 0);
    type req_t is record
      addr  : std_ulogic_vector(31 downto 0);
      data  : std_ulogic_vector(31 downto 0);
      sel   : std_ulogic_vector(3 downto 0);
      we    : std_ulogic;
      burst : boolean; -- cti = "010": another word of this burst follows
    end record;
    type queue_t is array (0 to 63) of req_t;
    variable mem   : mem_t := (others => (others => '0'));
    variable q     : queue_t;
    variable head, tail : natural range 0 to 63 := 0;
    variable count : natural := 0;
    variable waited, need : natural := 0;
    variable in_burst : boolean := false; -- the last answered word said "more follows"
    variable r     : req_t;
    variable idx   : natural;
  begin
    if rising_edge(clk) then
      xbus_ack <= '0';

      -- accept a new request
      if xbus_stb = '1' then
        q(tail) := (xbus_adr, xbus_dat_o, xbus_sel, xbus_we, xbus_cti = "010");
        tail  := (tail + 1) mod 64;
        count := count + 1;
      end if;

      -- answer the oldest request when its time has come
      if count > 0 then
        waited := waited + 1;
        need   := 1 when in_burst else lat;
        if waited >= need then
          r   := q(head);
          idx := to_integer(unsigned(r.addr(15 downto 2)));
          if r.we = '1' then
            for b in 0 to 3 loop
              if r.sel(b) = '1' then
                mem(idx)(8*b+7 downto 8*b) := r.data(8*b+7 downto 8*b);
              end if;
            end loop;
            n_wr <= n_wr + 1;
          else
            xbus_dat_i <= mem(idx);
            n_rd <= n_rd + 1;
          end if;
          if not in_burst then
            n_first <= n_first + 1;
          end if;
          xbus_ack <= '1';
          in_burst := r.burst;
          head     := (head + 1) mod 64;
          count    := count - 1;
          waited   := 0;
        end if;
      end if;

      -- DMA device: one command at a time, handshake on GPIO
      if gpio_out(31) = '0' and gpio_out(1 downto 0) /= "00" and gpio_in(0) = '0' then
        if gpio_out(1 downto 0) = "01" then
          report "DMA device reads  0x40000100 in memory: " &
                 natural'image(to_integer(unsigned(mem(dev_word))));
        elsif gpio_out(1 downto 0) = "10" then
          mem(dev_word) := std_ulogic_vector(to_unsigned(222, 32));
          report "DMA device writes 0x40000100 in memory: 222";
        end if;
        gpio_in(0) <= '1';
      elsif gpio_out(1 downto 0) = "00" then
        gpio_in(0) <= '0';
      end if;
    end if;
  end process;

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
    report "external bus: " & natural'image(n_rd) & " word reads, " &
           natural'image(n_wr) & " word writes, " &
           natural'image(n_first) & " accesses paid the full latency of " &
           natural'image(lat) & " cycles";
    report "result = " & natural'image(result) & " after " &
           natural'image(cycles) & " cycles";
    assert result = expected
      report "FAIL: expected " & natural'image(expected) severity failure;
    report "PASS";
    running <= false;
    wait;
  end process;

end architecture;
