# Tutorial C2 · Add your own instruction to a CPU

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 60 minutes.
> **You need:** [Tutorial C1](c1-a-cpu-in-vhdl.md) done (same tools: GHDL, a RISC-V GCC).
> **You'll edit:** three VHDL files of the arves CPU, about 20 lines in total.

Soft-core processors like MicroBlaze V and Nios V, and most RISC-V cores, let you add
instructions for your own application. This is where FPGA designers can gain the most: a
job that takes a loop in software can take one clock cycle in hardware. In this tutorial
you will:

1. measure a small task in software: counting the 1-bits in 64 words;
2. design a new instruction, `popc rd, rs1`, and pick its encoding;
3. call it from C **without changing GCC or the assembler**;
4. see what the unchanged CPU does with it (nothing good);
5. implement it in the VHDL of arves: decoder, ALU and core;
6. run it again: the same result in 14 times fewer clock cycles for the counting;
7. compare your instruction with the official RISC-V instruction for the same job.

At the end there's a second instruction to add on your own, with an automatic check.

![Hardware side and software side share only the encoding](../../img/en/c2-contract.drawio.svg)

---

## Step 0 · Get a fresh copy of the CPU

This lab has its own copy of arves, separate from C1's, because you'll change it:

```bash
cd docs/learn/examples/c2-custom-instruction
make fetch
make where
```

```text
  arves at bc5c5b7 2023-06-21 [registers]: treat x0 as non-writable (#1)
  ../../../../work/labs/c2/arves/rtl
```

The second line is the folder with the VHDL files you'll edit. It's a git checkout:
`make diff` shows your changes, `make reset` undoes them.

> **Careful:** `make clean` deletes `work/labs/c2` completely, including your edits.
> Use `make reset` if you only want to start over.

## Step 1 · Measure the software version

The program is [`fw/popcount.c`](../../examples/c2-custom-instruction/fw/popcount.c).
It fills 64 words in RAM with pseudo-random numbers (a *xorshift* generator, which only
needs shifts and xor, so RV32I can run it) and adds up how many bits are 1. The counting
function exists twice, chosen by the C macro `HW`. With `HW=0` it's a loop:

```c
/* clear the lowest 1-bit until none is left: one loop pass per 1-bit */
static int popcount(unsigned int x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}
```

`x & (x - 1)` clears the lowest 1-bit, so the loop runs once per 1-bit. A Python script
computed the expected total: 1002. Run it on the **unchanged** CPU:

```bash
make run HW=0
```

```text
HALT at pc=0x00000008 after 5043 cycles (50430 ns at 100 MHz). a0 = 1002
...
tb_c1.vhdl:123:11:@50461ns:(report note): PASS: a0 = 1002
```

5043 clock cycles. (This lab switches the per-cycle trace off by default; `TRACE=true`
switches it on.) The first 584 cycles fill the array; you'll see that in step 6. So the
counting takes about 4460 cycles: for 1002 one-bits, about 4.5 cycles per bit.

## Step 2 · Design the instruction

What should the hardware do? Count the 1-bits of one register and write the number into
another: `popc rd, rs1`. Now pick an **encoding**, the 32-bit pattern that means "popc".
This choice is the whole interface between hardware and software.

![The encoding of popc next to add and cpop](../../img/en/c2-encoding.drawio.svg)

- **Format:** reuse the R-type format of `add`. The decoder already knows how to cut it
  up: `rd`, `rs1`, `rs2`, `funct3`, `funct7`. `popc` only needs `rs1`, so `rs2` is x0.
- **Opcode:** the RISC-V specification sets aside four major opcodes, *custom-0* to
  *custom-3*, and says future standard extensions will avoid them. custom-0 is `0001011`.
- **funct3 and funct7:** 0 and 0. That leaves the other values free for more custom
  instructions (you'll use `funct3 = 001` in the challenge).

## Step 3 · Call it from C

The assembler doesn't know the name `popc`, but it can build any instruction from its
fields with the directive `.insn`. In C, one inline assembly line does it (the
`HW=1` half of `popcount.c`):

```c
/* popc rd, rs1: custom-0 opcode, R-type, funct3 = 0, funct7 = 0, rs2 unused (x0) */
static inline int popcount(unsigned int x)
{
    int n;
    __asm__ (".insn r CUSTOM_0, 0, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}
```

Read it from the inside out:

- `.insn r CUSTOM_0, 0, 0, %0, %1, x0`: an R-type instruction with opcode custom-0,
  funct3 = 0, funct7 = 0, rd = `%0`, rs1 = `%1`, rs2 = x0. The order is the one in the
  GNU assembler manual: `.insn r opcode7, funct3, funct7, rd, rs1, rs2`.
- `"=r"(n)`: `%0` is an output, in any general register (`r`); afterwards GCC copies it into `n`.
- `"r"(x)`: `%1` is an input; GCC puts `x` into a register first.

GCC doesn't look inside the string. It only picks the registers and passes the text on
to the assembler, which packs the fields into a 32-bit word. Neither tool needs to know
what the instruction *does*. Look at the result:

```bash
make dis HW=1
```

```text
  4c:	00062783          	lw	a5,0(a2)
  50:	0007878b          	.insn	4, 0x0007878b
  54:	00f50533          	add	a0,a0,a5
  58:	00460613          	addi	a2,a2,4
  5c:	feb618e3          	bne	a2,a1,4c <main+0x40>
```

The counting loop is now five instructions per word: load, `popc`, add, advance the
pointer, branch. The disassembler has no name for `0x0007878b`, so it prints it as a raw
4-byte `.insn`. GCC chose a5 for both `%0` and `%1`: `popc a5, a5`. Check the fields
against the encoding diagram above.

## Step 4 · Predict, then run it on the unchanged CPU

You haven't changed the VHDL yet. **Predict:** what happens when arves meets
`0x0007878b`? Remember C1, step 3.

```bash
make run HW=1
```

```text
HALT at pc=0x00000008 after 906 cycles (9060 ns at 100 MHz). a0 = 1412965409
...
tb_c1.vhdl:125:11:@9091ns:(report failure): FAIL: a0 = 1412965409, expected 1002
```

The CPU reports no error, only a wrong number. Where does 1412965409 (`0x54382421`) come
from? It's exactly the sum of the 64 data words. In the decoder, an unknown opcode falls
into `when others => null;`, so the decoder outputs keep the values of the previous
instruction, `lw a5,0(a2)`. Every `popc` ran as a second copy of that load, and the
program added up the words instead of their bit counts.

That's why real CPUs raise an *illegal instruction* exception for opcodes they don't
implement ([A4](../explanation/a4-privilege-levels-and-exceptions.md)). A silent wrong
result is the worst kind of failure.

## Step 5 · Implement it in VHDL

Three files, in the order an instruction passes through them. Open them in the folder
`make where` printed. If you get stuck, `make solution` applies the reference version
(after `make reset`).

### 5a · Decoder: recognise the opcode

`decoder.vhdl` lists the known opcodes as constants. Add custom-0 after `alu_r_type`:

```vhdl
  constant alu_r_type                  : std_logic_vector(6 downto 0) := "0110011";
  constant custom_0_type               : std_logic_vector(6 downto 0) := "0001011"; -- lab C2
```

The fields of custom-0 are cut out exactly like an R-type instruction, so it can share
that branch of the `case`. Change

```vhdl
      when alu_r_type =>
```

to

```vhdl
      when alu_r_type | custom_0_type =>
```

### 5b · ALU: the operation

`alu.vhdl` selects the operation from `funct7 & funct3 & opcode` (17 bits). Add a
constant for popc after `logical_and_r_type`:

```vhdl
  -- lab C2: custom-0 opcode, funct3 = 000, funct7 = 0000000
  constant population_count_custom_type  : std_logic_vector(16 downto 0) := "0000000" & "000" & "0001011";
```

The `compute` process needs a variable to count with. Add it below `compute_type`:

```vhdl
    variable compute_type : std_logic_vector(16 downto 0);
    variable ones         : natural range 0 to 32;
```

And the operation itself, as a new `when` after the AND case:

```vhdl
      -- POPC (lab C2) counts the 1-bits in a. The loop is unrolled into an adder tree.
      when population_count_custom_type =>

        ones := 0;
        for i in a'range loop
          if a(i) = '1' then
            ones := ones + 1;
          end if;
        end loop;
        result <= std_logic_vector(to_unsigned(ones, result'length));
```

This is ordinary combinational VHDL. The `for` loop is not executed step by step. It
describes 32 conditional additions, and synthesis turns it into an adder tree.

### 5c · Core: connect the result

`hart.vhdl` has its own copy of the opcode constants. Add the same line as in the decoder:

```vhdl
  constant custom_0_type               : std_logic_vector(6 downto 0) := "0001011"; -- lab C2
```

Then three multiplexers need to know about custom-0. Add one line to each, directly after
the `alu_r_type` line:

```vhdl
  alu_in_b <= register_file_out_data_b when decoder_out_opcode = alu_r_type else
              register_file_out_data_b when decoder_out_opcode = custom_0_type else
```

```vhdl
  register_file_in_data_write   <= alu_out_result when decoder_out_opcode = alu_i_type else
                                   alu_out_result when decoder_out_opcode = alu_r_type else
                                   alu_out_result when decoder_out_opcode = custom_0_type else
```

```vhdl
  register_file_in_write_enable <= '1' when decoder_out_opcode = alu_i_type else
                                   '1' when decoder_out_opcode = alu_r_type else
                                   '1' when decoder_out_opcode = custom_0_type else
```

The first sends `rs2` to the ALU's B input (`popc` doesn't use it, but other custom
instructions will). The second and third write the ALU result into `rd`. The ALU's
opcode input already comes straight from the decoder, so nothing else changes.

Check your work:

```bash
make diff
```

The first lines are a summary:

```text
 rtl/alu.vhdl     | 14 ++++++++++++++
 rtl/decoder.vhdl |  3 ++-
 rtl/hart.vhdl    |  4 ++++
 3 files changed, 20 insertions(+), 1 deletion(-)
```

## Step 6 · Run it again

```bash
make run HW=1
```

The VHDL changed, so the Makefile analyses it again first:

```text
  GHDL: arves + tb_c1 analysed and elaborated
HALT at pc=0x00000008 after 906 cycles (9060 ns at 100 MHz). a0 = 1002
...
tb_c1.vhdl:123:11:@9091ns:(report note): PASS: a0 = 1002
```

The same result as the software version. Now look at your instruction at work. The
counting loop starts at address `0x48`:

```bash
make run HW=1 TRACE=true | grep -E '^cycle  58[4-9]'
```

```text
cycle  584  pc=0x00000048  instr=0x00000513  x10 <= 0x00000000
cycle  585  pc=0x0000004C  instr=0x00062783  x15 <= 0x2B1F4D63
cycle  586  pc=0x00000050  instr=0x0007878B  x15 <= 0x00000011
cycle  587  pc=0x00000054  instr=0x00F50533  x10 <= 0x00000011
cycle  588  pc=0x00000058  instr=0x00460613  x12 <= 0x00008004
cycle  589  pc=0x0000005C  instr=0xFEB618E3
```

Cycle 585 loads the first word, `0x2B1F4D63`. Cycle 586 is `popc`: 17 one-bits (`0x11`),
in one clock cycle. Both programs reach `li a0,0` at address `0x48` in cycle 584, so
the counting part alone is:

| Version | Total cycles | Counting (from cycle 584) | Instructions per word |
|---|---|---|---|
| software loop (`HW=0`) | 5043 | 4459 | about 70, depends on the number of 1-bits |
| `popc` (`HW=1`) | 906 | 322 | 5, always |

The counting is about 14 times faster, and it always takes the same time, whatever the
data. For real-time work, the second property often matters more than the first.

## Step 7 · Check that nothing else broke

You changed shared parts of the CPU: the decoder's R-type branch and three multiplexers.
arves comes with unit testbenches for its blocks. Run the ones for ALU and decoder:

```bash
make unit
```

```text
../arves/rtl/alu_tb.vhdl:208:5:@12ns:(assertion note): test bench for ALU is done
../arves/rtl/decoder_tb.vhdl:191:5:@4ns:(assertion note): test bench for decoder is done
```

No assertion errors: the existing instructions behave as before. Running both programs
from step 6 (`HW=0` and `HW=1`) is the other half of this regression test.

## Step 8 · What it costs in hardware

The speed-up has a cost in three places:

- **Area:** a 32-input popcount is an adder tree of about five levels. You can see it
  yourself: synthesise `alu.vhdl` in Vivado before and after the change and compare the
  LUT count.
- **Speed:** arves executes every instruction in one clock cycle, so the slowest
  instruction sets the clock for all of them. If the adder tree is slower than the
  existing ALU operations, the whole CPU gets a lower maximum frequency. In a pipelined
  core you'd give popc an extra cycle instead.
- **Software:** your program now only runs on CPUs that have `popc`. On any other
  RISC-V CPU it fails like in step 4.

## Step 9 · The official twin: `cpop`

RISC-V has a standard instruction for exactly this job: `cpop` in the bit-manipulation
extension **Zbb**. Compare what GCC does with its portable built-in function
`__builtin_popcount` ([`fw/builtin.c`](../../examples/c2-custom-instruction/fw/builtin.c)),
first for plain RV32I:

```bash
riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -O1 -S -o - fw/builtin.c
```

```text
count_bits:
	addi	sp,sp,-16
	sw	ra,12(sp)
	call	__popcountsi2
	lw	ra,12(sp)
	addi	sp,sp,16
	jr	ra
```

A call to a library helper, like `__mulsi3` in C1. Now tell GCC the CPU has Zbb:

```bash
riscv64-unknown-elf-gcc -march=rv32i_zbb -mabi=ilp32 -O1 -S -o - fw/builtin.c
```

```text
count_bits:
	cpop	a0,a0
	ret
```

One instruction, chosen by the compiler itself, with no inline assembly. That is the
difference between a **custom** and a **standard** instruction:

| | custom (`popc`, custom-0) | standard (`cpop`, Zbb) |
|---|---|---|
| Encoding | yours to choose | fixed by the specification |
| Toolchain support | `.insn` in inline assembly, by hand | GCC uses it on its own with `-march=…_zbb` |
| Code portability | only your CPU | every RISC-V CPU with Zbb |
| Good for | operations nobody standardises: your algorithm, your accelerator | common operations |

Between the two extremes there are more steps of toolchain support. You can add a
mnemonic to binutils' RISC-V opcode table, so that you can write `popc a5, a5` and
objdump prints it by name. You can also teach GCC a built-in function or an instruction
pattern for it. Both mean building your own toolchain. Here `.insn` was enough.

If you implemented `cpop`'s encoding (opcode OP-IMM `0010011`, funct3 `001`, upper 12
bits `0x602`) instead of a custom one, you'd get GCC's support for free. Choosing a
standard encoding where one exists is usually the better deal.

## Challenge · A second instruction on your own

Add `bswap rd, rs1`: reverse the byte order of a word (the little-/big-endian swap from
C1, step 3). Encoding: custom-0, **funct3 = 001**, funct7 = 0. The test program
[`fw/bswap.c`](../../examples/c2-custom-instruction/fw/bswap.c) mixes the swapped words
into a checksum; the expected value is 1080588971.

**Predict first:** with your popc changes in place, but nothing for bswap yet, what will
this print? Then run it:

```bash
make run PROG=fw/bswap.c EXPECT=1080588971
```

When you've worked out why the result is what it is, implement bswap until it says PASS.
The software version (`HW=0`) shows the cycle count to beat: 1613.

<details>
<summary>Why the result is 0 before you add bswap</summary>

The decoder and the core now handle every custom-0 R-type instruction, so the word is
decoded properly and its ALU result is written to `rd`. But the ALU has no case for
funct3 = 001, so it takes `when others` and returns 0. Every bswap returns 0, and the
checksum stays 0. That's an improvement over step 4: wrong, but predictable.
</details>

<details>
<summary>Solution</summary>

Only the ALU changes, because decoding and write-back are already in place for all of
custom-0. A constant:

```vhdl
  constant byte_swap_custom_type         : std_logic_vector(16 downto 0) := "0000000" & "001" & "0001011";
```

and a case:

```vhdl
      -- BSWAP: reverse the byte order of a. Only wires, no logic.
      when byte_swap_custom_type =>

        result <= a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
```

Result: PASS, a0 = 1080588971, in 1098 cycles. In hardware, bswap needs no logic of its
own: it's only wires, plus one more input on the ALU's result multiplexer. In software
GCC needs nine instructions per word for it (shifts, ands and ors, `0x68`–`0x88` in
`make dis PROG=fw/bswap.c HW=0`).
</details>

## What you've achieved

- You designed an instruction encoding and saw that it's the only contract between
  hardware and software.
- You called a new instruction from C with `.insn`, without changing GCC or binutils.
- You saw an unchanged CPU execute an unknown instruction silently and wrongly.
- You implemented the instruction in decoder, ALU and core, ran a regression test and
  measured a 14× speed-up for the counting.
- You compared a custom instruction with a standard one and saw what compiler support is
  worth.

## Check your understanding

<details>
<summary>1. Why did you need to change three files, but only one for the challenge?</summary>

An instruction needs decoding (which fields mean what), execution (the operation) and
write-back (where the result goes). For popc all three were new for custom-0. bswap uses
the same opcode and format, so decoding and write-back were already there; only the
operation was new.
</details>

<details>
<summary>2. GCC picked a5 for both the input and the output of popc. Is that allowed?</summary>

Yes. The constraints `"=r"` and `"r"` say "any general register". GCC knows that `x` isn't
needed after the instruction, so it can reuse its register for the result. The hardware
reads `rs1` during the cycle and writes `rd` at the rising edge, so `rd = rs1` works,
as it does for `addi a5, a5, 4`.
</details>

<details>
<summary>3. What would you have to change to call popc from C without inline assembly?</summary>

GCC itself: a built-in function or a machine-description pattern that emits the
instruction, and the assembler needs to know its name. That's a custom toolchain build.
Or you implement the standard encoding `cpop`, and use the existing
`__builtin_popcount` with `-march=rv32i_zbb`.
</details>

<details>
<summary>4. Your FPGA design needs a CRC over a byte stream. Custom instruction or IP core on the bus?</summary>

It depends on the data rate and how the data arrives. A custom instruction is best when
the CPU already has the data in registers and the operation is short (a CRC step per
word). An IP core with its own data path (and DMA) is better when the data streams in
from elsewhere at high rate, because then the CPU doesn't have to touch every word.
</details>

**Next:** [Tutorial C3](c3-neorv32.md): a complete VHDL RISC-V microcontroller
(NEORV32), with exceptions and interrupts, compared with chapters A3 and A4. There,
`popc` raises an exception instead of failing silently.

## References

- RISC-V ISA manuals, Volume I, chapter "RV32/64G Instruction Set Listings": the opcode
  map with custom-0…3. <https://docs.riscv.org/reference/isa/>
- RISC-V "B" extension for bit manipulation, Zbb, instruction `cpop`:
  <https://docs.riscv.org/reference/isa/v20260120/unpriv/b-st-ext.html>
- GNU as, RISC-V instruction formats (`.insn r opcode7, funct3, funct7, rd, rs1, rs2`,
  `CUSTOM_0`): <https://sourceware.org/binutils/docs/as/RISC_002dV_002dFormats.html>
- GCC, Extended Asm (operands and constraints):
  <https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html>; simple constraints (`r`):
  <https://gcc.gnu.org/onlinedocs/gcc/Simple-Constraints.html>
- GCC, Bit Operation Builtins (`__builtin_popcount`):
  <https://gcc.gnu.org/onlinedocs/gcc/Bit-Operation-Builtins.html>
- GCC internals, integer library routines (`__popcountsi2`):
  <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html>
- arves, at the commit used here: <https://github.com/ghaiklor/arves/tree/bc5c5b7>

All checked online on 2026-12-09; see [references](../references.md).
