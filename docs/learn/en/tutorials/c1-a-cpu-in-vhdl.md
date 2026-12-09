# Tutorial C1 · Run C code on a CPU written in VHDL

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 45 minutes.
> **You need:** this repository on Linux or WSL2, plus GHDL, a RISC-V GCC and (for one
> step) GTKWave. No board, no Vivado, and you don't need the Xen lab to be built.
> **Read first:** [A1 · What a CPU is](../explanation/a1-what-a-cpu-is.md).

In chapter A1 the CPU was a block diagram. In this tutorial it is VHDL you can read, and
you'll watch it run a C program, one clock cycle at a time. You will:

1. get **arves**, a small RISC-V CPU written in VHDL, and find the blocks of the A1
   diagram in its source files;
2. run a five-instruction program on it in GHDL and read the instruction trace;
3. break the program on purpose (wrong byte order) and see how a CPU reacts to garbage;
4. compile a **C program with a standard GCC** and follow it through the trace: function
   call, loop, stores to RAM;
5. find one instruction in the **waveform**, like you would in your own testbench;
6. run into the two limits of this CPU, and see that the toolchain reports them.

arves is an educational core by the GitHub user *ghaiklor*, MIT licence. Its README says
it was written "for fun and education". It is deliberately simple: no pipeline, every
instruction takes exactly one clock cycle. That makes it the easiest kind of CPU to read.

> **Why RISC-V, and why no GCC work?** Nios II and the classic MicroBlaze have their
> own instruction sets, so Intel and AMD had to maintain their own GCC ports. GCC
> removed the Nios II port in version 15. Both vendors moved to RISC-V (Nios V,
> MicroBlaze V). A CPU that implements the RISC-V base instruction set **RV32I** can run
> code from the ordinary RISC-V GCC, unchanged. That's what you'll do here.

---

## Step 0 · Check the tools

In a terminal, in the repository folder:

```bash
cd docs/learn/examples/c1-arves
make check
```

Every line should start with `ok`. Output on the PC this was written on:

```text
  ok       ghdl
  ok       riscv64-unknown-elf-gcc
  ok       riscv64-unknown-elf-objcopy
  ok       riscv64-unknown-elf-objdump
  ok       git
  ok       od
  ok       gtkwave
  GHDL 6.0.0-dev (b6.0.0.r159.gdadb10f98) [Dunoon edition]
  riscv32-xilinx-elf-gcc.real (GCC) 13.3.0
```

If something is missing: `sudo apt install ghdl gcc-riscv64-unknown-elf gtkwave`.
(The GCC above is the RISC-V GCC that comes with AMD Vitis, the toolchain for MicroBlaze V.
Any `riscv64-unknown-elf-gcc` works; a "riscv64" GCC also builds 32-bit code.)

> All commands in this tutorial run in `docs/learn/examples/c1-arves`. Generated files go
> to `work/labs/c1/` in the repository, which git ignores. `make clean` removes them.

## Step 1 · Get the CPU and find the blocks you know

```bash
make fetch
```

```text
  arves at bc5c5b7 2023-06-21 [registers]: treat x0 as non-writable (#1)
```

This cloned arves into `work/labs/c1/arves`, at the exact commit this tutorial was tested
with. Look at the design files:

```bash
ls ../../../../work/labs/c1/arves/rtl/
```

Each block of the [A1 block diagram](../explanation/a1-what-a-cpu-is.md) is one file
(the `*_tb.vhdl` files are the author's unit testbenches):

| File | Block | Lines |
|---|---|---|
| `program_counter.vhdl` | the PC: a 32-bit register, `+4` on every clock, or loaded with a jump target | 45 |
| `rom.vhdl` | instruction memory, filled from the file `firmware.hex` when the simulation starts | 66 |
| `decoder.vhdl` | cuts the 32-bit instruction word into its fields | 181 |
| `register_file.vhdl` | 32 registers x0…x31; x0 always reads 0 | 66 |
| `alu.vhdl` | add, subtract, and, or, xor, shifts, compares | 150 |
| `ram.vhdl` | data memory, byte-addressed | 84 |
| `hart.vhdl` | the core: wires the blocks together and holds the multiplexers | 283 |
| `soc.vhdl` | top level: core + ROM + RAM | 173 |

![arves data path](../../img/en/c1-arves-datapath.drawio.svg)

Open `hart.vhdl` and find the line that decides what is written into the destination
register:

```vhdl
register_file_in_data_write   <= alu_out_result when decoder_out_opcode = alu_i_type else
                                 alu_out_result when decoder_out_opcode = alu_r_type else
                                 data_bus_data_in when decoder_out_opcode = load_type else
                                 ...
```

That is the **write-back multiplexer** from the diagram: a plain `when … else` chain, the
same thing you'd write for a register bank's read mux. Everything in `hart.vhdl` is
combinational. Only three things have a clock: the PC, the register file and the RAM
write. So one instruction goes all the way through in one clock period, and at the rising
edge all three take their new values together. That's what "single-cycle" means.

> **Harvard architecture.** ROM and RAM are separate memories with separate buses, and
> both start at address 0. The CPU fetches instructions from ROM, and its loads and
> stores only reach RAM. Keep this in mind; it comes back in step 6.

## Step 2 · Run the first program

`fw/addi.S` is the example program from the arves README, with two lines added at the end:

```asm
_start:
        addi    x1, x0,  1000       # x1 = 0    + 1000 = 1000
        addi    x2, x1,  2000       # x2 = 1000 + 2000 = 3000
        addi    x3, x2, -1000       # x3 = 3000 - 1000 = 2000
        addi    x4, x3, -2000       # x4 = 2000 - 2000 = 0
        addi    x5, x4,  1000       # x5 = 0    + 1000 = 1000
        addi    x10, x5, 0          # a0 (= x10) = x5: the testbench checks a0
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
```

**Predict:** how many clock cycles until the CPU reaches `j done`?

```bash
make run PROG=fw/addi.S EXPECT=1000
```

The first run also analyses the VHDL with GHDL. Then the testbench prints one line per
clock cycle:

```text
cycle    0  pc=0x00000000  instr=0x3E800093  x1 <= 0x000003E8
cycle    1  pc=0x00000004  instr=0x7D008113  x2 <= 0x00000BB8
cycle    2  pc=0x00000008  instr=0xC1810193  x3 <= 0x000007D0
cycle    3  pc=0x0000000C  instr=0x83018213  x4 <= 0x00000000
cycle    4  pc=0x00000010  instr=0x3E820293  x5 <= 0x000003E8
cycle    5  pc=0x00000014  instr=0x00028513  x10 <= 0x000003E8
cycle    6  pc=0x00000018  instr=0x0000006F
HALT at pc=0x00000018 after 6 cycles (60 ns at 100 MHz). a0 = 1000
  x1 = 0x000003E8 (1000)
  x2 = 0x00000BB8 (3000)
  x3 = 0x000007D0 (2000)
  x5 = 0x000003E8 (1000)
  x10 = 0x000003E8 (1000)
tb_c1.vhdl:123:11:@91ns:(report note): PASS: a0 = 1000
simulation finished @91ns
```

How to read a line: the cycle number · the PC · the instruction word the ROM delivers at
that address · what will be written at the next rising edge (`x1 <= …`). The PC grows by
4 per cycle because every instruction is 4 bytes. Six instructions, six cycles: one
instruction per clock.

Decode the first word by hand, the way the decoder does it. `0x3E800093` in binary,
split into the fields of an I-type instruction:

```text
 imm[11:0]      rs1    funct3  rd     opcode
 001111101000   00000  000     00001  0010011
 = 1000         = x0   = ADDI  = x1   = "ALU with immediate"
```

Compare it with the `alu_i_type` branch in `decoder.vhdl`: it does exactly this cut, with
`instruction(31 downto 20)`, `instruction(19 downto 15)` and so on.

The testbench, [`tb_c1.vhdl`](../../examples/c1-arves/tb_c1.vhdl), doesn't change arves.
It looks inside the design with **VHDL-2008 external names**, like a probe:

```vhdl
alias pc    is <<signal .tb_c1.uut.hart0.program_counter_out_address : std_logic_vector(31 downto 0)>>;
```

It stops when the instruction is `0x0000006F` (`j .`, a jump to itself, the usual way to
end a bare-metal program) and checks register a0 against `EXPECT`. If they differ, the
simulation ends with a failure and `make` fails, so the testbench is self-checking.

## Step 3 · Break it: the wrong byte order

RISC-V is **little-endian**: the lowest byte of a word sits at the lowest address. The
instruction `0x3E800093` is stored in memory as `93 00 80 3E`. `firmware.hex` contains
these bytes one per line, in memory order, and `rom.vhdl` puts four of them back together:

```vhdl
data <= memory(to_integer(unsigned(address) + 3)) &
        memory(to_integer(unsigned(address) + 2)) &
        memory(to_integer(unsigned(address) + 1)) &
        memory(to_integer(unsigned(address)));
```

The arves README shows its example `firmware.hex` in the other order (`3e 80 00 93`).
**Predict:** what does the CPU do if you load the program that way?

```bash
make run PROG=fw/addi.S EXPECT=1000 BYTE_ORDER=be MAX_CYCLES=10
```

```text
cycle    0  pc=0x00000000  instr=0x9300803E
cycle    1  pc=0x00000004  instr=0x1381007D
cycle    2  pc=0x00000008  instr=0x930181C1
cycle    3  pc=0x0000000C  instr=0x13820183  x3 <= 0x00000000
cycle    4  pc=0x00000010  instr=0x9302823E  x3 <= 0x00000000
cycle    5  pc=0x00000014  instr=0x13850200  x3 <= 0x00000000
cycle    6  pc=0x00000018  instr=0x6F000000  x3 <= 0x00000000
cycle    7  pc=0x0000001C  instr=0x00000000  x3 <= 0x00000000
cycle    8  pc=0x00000020  instr=0x00000000  x3 <= 0x00000000
cycle    9  pc=0x00000024  instr=0x00000000  x3 <= 0x00000000
tb_c1.vhdl:133:5:@121ns:(report failure): FAIL: no 'j .' reached within 10 cycles
ghdl:error: report failed
```

The CPU doesn't know the bytes are wrong. It fetches whatever is there and decodes it:

- `0x9300803E`: the low 7 bits (the opcode) are `0111110`. That isn't an RV32I opcode,
  so nothing happens.
- `0x13820183`: the opcode is `0000011`, which is a **load**. By accident this word is
  a valid instruction: "load from RAM into x3". The RAM is empty, so x3 gets 0.
- From cycle 4 on, every word has an unknown opcode again, but "x3 <= 0" keeps
  repeating. Look at the end of `decoder.vhdl`: for an unknown opcode it does
  `when others => null;`, so its outputs **keep their last value**, like a latch.
  The decoder still says "load into x3".
- The `j .` arrives byte-swapped (`0x6F000000`), so the program never stops. The PC runs
  on into empty ROM.

A real CPU would raise an *illegal instruction* exception here (chapter
[A4](../explanation/a4-privilege-levels-and-exceptions.md)). arves has no exceptions. And
RISC-V defines the all-zero word as illegal on purpose, so that running into empty
memory can be detected.

## Step 4 · Run a C program

Now the real thing: C, compiled with the ordinary RISC-V GCC. `fw/prog.c`:

```c
#define N 11

int fib[N];                         /* .bss: placed in the data RAM, zero after reset */

static int __attribute__((noinline)) sum(const int *a, int n)
{
    int s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

int main(void)
{
    fib[0] = 0;
    fib[1] = 1;
    for (int i = 2; i < N; i++)
        fib[i] = fib[i - 1] + fib[i - 2];
    return sum(fib, N);             /* 0+1+1+2+3+5+8+13+21+34+55 = 143 */
}
```

C needs two things before `main` can run: a stack, and someone to call `main`. That's
`fw/start.S`, three instructions at address 0, where the PC starts after reset:

```asm
_start:
        li      sp, 0xF000          # stack grows down from 0xF000 in the data RAM
        call    main                # result comes back in a0 (x10)
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
```

And the linker needs to know the memory map. That's `fw/arves.ld`: code into ROM from
address 0, variables and stack into RAM from `0x8000`.

![From C source to the simulation](../../img/en/c1-firmware-flow.drawio.svg)

Build it and look at what GCC made of it:

```bash
make dis
```

```text
00000000 <_start>:
   0:	0000f137          	lui	sp,0xf
   4:	038000ef          	jal	3c <main>

00000008 <done>:
   8:	0000006f          	j	8 <done>

0000000c <sum>:
   c:	02b05463          	blez	a1,34 <sum+0x28>
  ...
  20:	0007a703          	lw	a4,0(a5)
  24:	00e50533          	add	a0,a0,a4
  28:	00478793          	addi	a5,a5,4
  2c:	fed79ae3          	bne	a5,a3,20 <sum+0x14>
  30:	00008067          	ret

0000003c <main>:
  3c:	ff010113          	addi	sp,sp,-16 # eff0 <fib+0x6ff0>
  40:	00112623          	sw	ra,12(sp)
  ...
```

The compiler flags are in the Makefile: `-march=rv32i -mabi=ilp32` (only the base
instructions, 32-bit `int` and pointers), `-nostdlib` (no C library: there is no operating
system, and no output device). **Predict:** how many cycles will the program take?

```bash
make run
```

The trace is 122 lines long. The important parts:

```text
cycle    0  pc=0x00000000  instr=0x0000F137  x2 <= 0x0000F000
cycle    1  pc=0x00000004  instr=0x038000EF  x1 <= 0x00000008
cycle    2  pc=0x0000003C  instr=0xFF010113  x2 <= 0x0000EFF0
cycle    3  pc=0x00000040  instr=0x00112623  MEM[0x0000EFFC] <= 0x00000008
cycle    4  pc=0x00000044  instr=0x000087B7  x15 <= 0x00008000
cycle    5  pc=0x00000048  instr=0x00078713  x14 <= 0x00008000
cycle    6  pc=0x0000004C  instr=0x00072023  MEM[0x00008000] <= 0x00000000
cycle    7  pc=0x00000050  instr=0x00100693  x13 <= 0x00000001
cycle    8  pc=0x00000054  instr=0x00D72223  MEM[0x00008004] <= 0x00000001
...
cycle   14  pc=0x0000006C  instr=0x00E7A423  MEM[0x00008008] <= 0x00000001
cycle   15  pc=0x00000070  instr=0x00478793  x15 <= 0x00008004
cycle   16  pc=0x00000074  instr=0xFEC796E3
cycle   17  pc=0x00000060  instr=0x0047A703  x14 <= 0x00000001
...
cycle   62  pc=0x0000006C  instr=0x00E7A423  MEM[0x00008028] <= 0x00000037
...
cycle   68  pc=0x00000084  instr=0xF89FF0EF  x1 <= 0x00000088
cycle   69  pc=0x0000000C  instr=0x02B05463
...
cycle  115  pc=0x00000024  instr=0x00E50533  x10 <= 0x0000008F
...
cycle  118  pc=0x00000030  instr=0x00008067
cycle  119  pc=0x00000088  instr=0x00C12083  x1 <= 0x00000008
cycle  120  pc=0x0000008C  instr=0x01010113  x2 <= 0x0000F000
cycle  121  pc=0x00000090  instr=0x00008067
cycle  122  pc=0x00000008  instr=0x0000006F
HALT at pc=0x00000008 after 122 cycles (1220 ns at 100 MHz). a0 = 143
...
tb_c1.vhdl:123:11:@1251ns:(report note): PASS: a0 = 143
```

Follow the C program in the hardware:

| Cycle | What happens | In C |
|---|---|---|
| 0 | `sp` (x2) = `0xF000` | start-up code: the stack |
| 1 | `jal main`: PC jumps to `0x3C`, and the **return address** 8 goes into `ra` (x1) | `call main` |
| 2–3 | `sp` moves down 16 bytes, `ra` is **stored on the stack** in RAM at `0xEFFC` | `main`'s stack frame |
| 6, 8 | `fib[0]` and `fib[1]` are stored at `0x8000` and `0x8004` | `fib[0] = 0; fib[1] = 1;` |
| 16, 22, … | `bne` at `0x74`: the next line's PC is `0x60` instead of `0x78`. The branch was taken. | the `for` loop goes round again |
| 62 | `0x37` = 55 is stored at `0x8028` | `fib[10]` |
| 68 | `jal sum`, return address `0x88` in `ra` | `sum(fib, N)` |
| 115 | a0 = `0x8F` = 143 | the last `s += a[i]` |
| 118 | `ret` (= `jalr x0, 0(ra)`): back to `0x88` | `return s;` |
| 119 | `ra` is **loaded back from the stack**: 8 | `main` returns… |
| 121 | `ret` → PC = 8, into `j .` | …to the start-up code |

Notice that a C function call is nothing special in hardware. It's a jump that also
writes the old PC + 4 into a register (`jal`), and a return is a jump to the address in
that register (`jalr`). The stack is just RAM that the program manages with `sp`.

## Step 5 · Find an instruction in the waveform

```bash
make wave
gtkwave ../../../../work/labs/c1/wave.ghw
```

The file contains 18 signals, listed in [`wave.opt`](../../examples/c1-arves/wave.opt).
In GTKWave's tree on the left, open `tb_c1` → `uut` → `hart0`, select the signals and
click **Append**. Useful ones to start with: `program_counter_out_address`,
`instruction_bus_data`, `decoder_out_opcode`, `alu_out_result`, `data_bus_write_enable`,
`data_bus_address`, `data_bus_data_out`. Add `clk` and `reset` from `tb_c1`.

**Find:** the store `sw ra,12(sp)` from cycle 3.

- Reset goes low at 30 ns. Instruction *n* of the trace is on the buses from
  25 + 10·n ns until the rising clock edge at 35 + 10·n ns, where it takes effect.
- So look between **55 and 65 ns**: `program_counter_out_address` is `00000040`,
  `instruction_bus_data` is `00112623`, `data_bus_write_enable` is `1`,
  `data_bus_address` is `0000EFFC` (the ALU computed sp + 12) and `data_bus_data_out`
  is `00000008` (the value of `ra`).
- At 65 ns, the rising edge: the RAM takes the value, and the PC moves on.

Now you have seen a CPU the way you see your own designs: as signals over time.

## Step 6 · Hit the limits of this CPU

Two small programs that a normal C compiler accepts, but that don't fit arves.

**A constant table.** [`fw/limit-const.c`](../../examples/c1-arves/fw/limit-const.c)
takes the two start values from `const int seed[2] = {0, 1};`.

```bash
make firmware PROG=fw/limit-const.c
```

```text
…/riscv32-xilinx-elf-ld.real: constants in ROM: the core cannot load them
collect2.real: error: ld returned 1 exit status
```

The linker prints its own path first; on your PC that path will differ (with Ubuntu's
package it ends in `riscv64-unknown-elf-ld`). The message after it comes from the lab.

GCC puts constants into the section `.rodata`, and the linker script places it in ROM,
next to the code. But on arves loads only reach RAM, so the CPU could never read them.
The linker script checks for this (`ASSERT(SIZEOF(.rodata) == 0, …)` in
[`arves.ld`](../../examples/c1-arves/fw/arves.ld)), so the build fails here instead of
the program giving a wrong result later. A real system solves this with a unified memory
(von Neumann), or with start-up code that copies the constants into RAM.

**A multiplication.** [`fw/limit-mul.c`](../../examples/c1-arves/fw/limit-mul.c)
computes `a * b`.

```bash
make firmware PROG=fw/limit-mul.c
```

```text
limit-mul.c:(.text+0x20): undefined reference to `__mulsi3'
```

RV32I has no multiply instruction. That's the separate "M" extension. So GCC turns
`a * b` into a call to a helper function, `__mulsi3`, from its support library `libgcc`,
which multiplies with shifts and adds. We link without any library, so the linker can't
find it.

This is the hardware/software trade-off in its smallest form: **what the hardware leaves
out, the toolchain has to make up for in software.** If you add a multiplier to the ALU
and decoder, you can compile with `-march=rv32im` and GCC will use the `mul` instruction
directly. That's the idea behind the next tutorial.

## What you've achieved

- You read a complete CPU in about 1,000 lines of VHDL and found each block of the A1
  diagram in it.
- You ran machine code on it in GHDL and decoded an instruction word by hand.
- You saw what a CPU does with wrong input: it decodes it anyway.
- You compiled C with a standard GCC, followed a function call, a loop and the stack
  through the hardware, and checked the result with a self-checking testbench.
- You found one instruction as signals in a waveform.
- You saw how a missing hardware feature turns into a toolchain error.

## Check your understanding

<details>
<summary>1. The program took 122 cycles at 100 MHz. Why couldn't arves just run at 1 GHz?</summary>

In a single-cycle CPU the whole path, ROM read → decoder → register file → ALU → RAM →
write-back mux → register file input, must settle within one clock period. That long
combinational path sets the maximum clock frequency. Pipelined CPUs cut this path into
stages with registers in between: a higher clock, at the cost of more complex control
(the arves README rules this out on purpose).
</details>

<details>
<summary>2. In cycle 1, `jal main` writes 8 into x1. Where does the 8 come from?</summary>

`jal` is at address 4. It writes PC + 4 = 8, the address of the next instruction, into
`rd` (here x1 = `ra`). In `hart.vhdl` this is the line
`std_logic_vector(signed(program_counter_out_address) + 4) when decoder_out_opcode = jump_and_link_type`
in the write-back mux.
</details>

<details>
<summary>3. Why does `fw/start.S` set `sp` before calling `main`, and why to 0xF000?</summary>

C code uses the stack for return addresses (`sw ra,12(sp)` in cycle 3) and local
variables, and it expects `sp` to point to valid RAM. The stack grows downward. 0xF000 is
near the top of the RAM that the linker script declares (0x8000–0xFFFF) and far away
from `fib[]` at 0x8000.
</details>

<details>
<summary>4. You want arves to multiply in hardware. What do you change?</summary>

In VHDL: the decoder already passes `funct7`; the ALU needs a new case for
`funct7 = "0000001"` with opcode `0110011` (the M extension's `mul`), computing the
product. In the toolchain: compile with `-march=rv32im`. GCC then emits `mul` instead of
calling `__mulsi3`. No change to GCC itself is needed, because RV32IM is a standard
RISC-V variant.
</details>

## What arves leaves out

So you know where the simplifications are, when you compare it with a real core:

- Byte and half-word loads (`lb`, `lh`) aren't sign-extended.
- No `fence`, `ecall`, `ebreak`, no CSRs, no exceptions or interrupts. Unknown
  instructions are silently ignored (step 3).
- The ROM is addressed in bytes but read 32 bits at a time, from a simulation file. It
  isn't meant for synthesis as it is.
- The RAM uses the full 32-bit address as an array index. Between two instructions, for
  a few delta cycles, the address can briefly be a leftover ALU result, and GHDL stops
  with "overflow detected". The lab therefore uses a copy of `ram.vhdl` that decodes only
  the low 16 address bits, as real hardware for a 64 KiB memory would.

A complete, well-documented VHDL RISC-V core with all of this is **NEORV32** (see
references). It's the natural next step after arves.

**Next:** [Tutorial C2](c2-a-custom-instruction.md): add your own instruction to the CPU and use it from C.

## References

- arves, at the commit used here: <https://github.com/ghaiklor/arves/tree/bc5c5b7>
- RISC-V ISA manuals, Volume I: Unprivileged Architecture, chapter "RV32I Base Integer
  Instruction Set": <https://docs.riscv.org/reference/isa/>
- GHDL: invoking GHDL (`--std`, `-fsynopsys`, `--workdir`):
  <https://ghdl.github.io/ghdl/using/InvokingGHDL.html>; simulation options (`--wave`,
  `--read-wave-opt`): <https://ghdl.github.io/ghdl/using/Simulation.html>
- GTKWave documentation (reads GHW files): <https://gtkwave.github.io/gtkwave/>
- GCC RISC-V options (`-march`, `-mabi`): <https://gcc.gnu.org/onlinedocs/gcc/RISC-V-Options.html>
- GCC internals, integer library routines (`__mulsi3`):
  <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html>
- GNU ld: `MEMORY` <https://sourceware.org/binutils/docs/ld/MEMORY.html>, `ASSERT`
  <https://sourceware.org/binutils/docs/ld/Miscellaneous-Commands.html>
- Harris & Harris, *Digital Design and Computer Architecture, RISC-V Edition*: single-cycle,
  multicycle and pipelined RISC-V in SystemVerilog and VHDL.
  <https://pages.hmc.edu/harris/ddca/ddcarv.html>
- NEORV32, a full RISC-V microcontroller in VHDL: <https://github.com/stnolting/neorv32>

All checked online on 2026-12-09; see [references](../references.md).
