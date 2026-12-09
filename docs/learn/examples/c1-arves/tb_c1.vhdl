-- Self-checking testbench for the arves SoC (lab C1, docs/learn/en/tutorials/c1-a-cpu-in-vhdl.md).
-- It does not change arves. It looks inside the core with VHDL-2008 external names,
-- prints one trace line per clock cycle (an "instruction log"), and stops when the
-- program reaches its final "j ." instruction (encoding 0x0000006f, a jump to itself).
-- Then it compares register a0 (x10) with the expected result.

library ieee;
  use ieee.std_logic_1164.all;
  use ieee.numeric_std.all;

library std;
  use std.env.all;
  use std.textio.all;

entity tb_c1 is
  generic (
    max_cycles : natural := 2000;
    expected_a0 : integer := 0;
    trace : boolean := true
  );
end entity tb_c1;

architecture sim of tb_c1 is

  constant period : time := 10 ns;            -- 100 MHz, one instruction per cycle
  constant j_self : std_logic_vector(31 downto 0) := x"0000006f";

  signal clk   : std_logic := '0';
  signal reset : std_logic := '1';

  type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);

begin

  uut : entity work.soc
    port map (
      clk   => clk,
      reset => reset
    );

  clk <= not clk after period / 2;

  monitor : process is

    -- Probes into the design hierarchy (VHDL-2008 external names)
    alias pc    is <<signal .tb_c1.uut.hart0.program_counter_out_address : std_logic_vector(31 downto 0)>>;
    alias instr is <<signal .tb_c1.uut.hart0.instruction_bus_data : std_logic_vector(31 downto 0)>>;
    alias rd    is <<signal .tb_c1.uut.hart0.register_file_in_select_write : std_logic_vector(4 downto 0)>>;
    alias wdata is <<signal .tb_c1.uut.hart0.register_file_in_data_write : std_logic_vector(31 downto 0)>>;
    alias we    is <<signal .tb_c1.uut.hart0.register_file_in_write_enable : std_logic>>;
    alias mwe   is <<signal .tb_c1.uut.hart0.data_bus_write_enable : std_logic>>;
    alias maddr is <<signal .tb_c1.uut.hart0.data_bus_address : std_logic_vector(31 downto 0)>>;
    alias mdata is <<signal .tb_c1.uut.hart0.data_bus_data_out : std_logic_vector(31 downto 0)>>;

    variable l : line;
    variable a0 : integer;
    -- Shadow copy of the register file, updated from the write port we observe.
    -- (The real array's type is private to register_file's architecture.)
    variable regs : reg_array := (others => (others => '0'));

  begin

    -- Release reset on a falling edge, so the first rising edge after it executes
    -- the instruction at address 0 (and we see it in the trace).
    wait for 2 * period;
    wait until falling_edge(clk);
    reset <= '0';

    for cycle in 0 to max_cycles - 1 loop

      -- Sample 1 ns after the falling edge: the instruction is decoded and all
      -- combinational paths have settled, before the next rising edge commits it.
      if cycle > 0 then
        wait until falling_edge(clk);
      end if;
      wait for 1 ns;

      if trace then
        write(l, string'("cycle "));
        write(l, cycle, right, 4);
        write(l, string'("  pc=0x"));
        hwrite(l, pc);
        write(l, string'("  instr=0x"));
        hwrite(l, instr);
        if we = '1' and rd /= "00000" then
          write(l, string'("  x"));
          write(l, to_integer(unsigned(rd)));
          write(l, string'(" <= 0x"));
          hwrite(l, wdata);
        end if;
        if mwe = '1' then
          write(l, string'("  MEM[0x"));
          hwrite(l, maddr);
          write(l, string'("] <= 0x"));
          hwrite(l, mdata);
        end if;
        writeline(output, l);
      end if;

      if we = '1' and rd /= "00000" then
        regs(to_integer(unsigned(rd))) := wdata;   -- committed at the next rising edge
      end if;

      if instr = j_self then
        a0 := to_integer(signed(regs(10)));
        write(l, string'("HALT at pc=0x"));
        hwrite(l, pc);
        write(l, string'(" after "));
        write(l, cycle);
        write(l, string'(" cycles ("));
        write(l, cycle * 10);
        write(l, string'(" ns at 100 MHz). a0 = "));
        write(l, a0);
        writeline(output, l);
        for r in 1 to 31 loop
          if regs(r) /= x"00000000" then
            write(l, string'("  x")); write(l, r); write(l, string'(" = 0x")); hwrite(l, regs(r));
            write(l, string'(" (")); write(l, to_integer(signed(regs(r)))); write(l, string'(")"));
            writeline(output, l);
          end if;
        end loop;
        if a0 = expected_a0 then
          report "PASS: a0 = " & integer'image(a0) severity note;
        else
          report "FAIL: a0 = " & integer'image(a0) & ", expected " & integer'image(expected_a0)
            severity failure;
        end if;
        finish;
      end if;

    end loop;

    report "FAIL: no 'j .' reached within " & integer'image(max_cycles) & " cycles" severity failure;

  end process monitor;

end architecture sim;
