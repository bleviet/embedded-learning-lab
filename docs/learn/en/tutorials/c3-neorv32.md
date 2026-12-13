# Tutorial C3 · A real RISC-V microcontroller in VHDL: NEORV32

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 75 minutes.
> **You need:** [Tutorial C1](c1-a-cpu-in-vhdl.md) and [C2](c2-a-custom-instruction.md)
> done (same tools: GHDL, a RISC-V GCC), plus `make` and a host C compiler (`gcc`).
> **You'll edit:** one VHDL file of NEORV32: 12 lines added, 1 changed.

arves (C1, C2) is a teaching core: one cycle per instruction, no exceptions, no
interrupts, no peripherals. **NEORV32** is a complete RISC-V microcontroller in VHDL:
CPU, memories, timer, UART, GPIO and much more, all selected with generics, plus a
software framework with start-up code, drivers and a trap-handling runtime. It's
BSD-licensed and well documented, and it runs in GHDL. That makes it the step from "how
a CPU works" to "how a soft-core system works". In this tutorial you will:

1. build a small NEORV32 in your own testbench and print "Hello" over its UART;
2. measure with the CPU's own counters why it needs about 4 cycles per instruction;
3. run the `popc` word from C2 on it: this time the CPU **notices**, raises an
   illegal-instruction exception, and a trap handler emulates the instruction;
4. take a timer interrupt every 2000 cycles, and find out how fast is too fast;
5. add `popc` to NEORV32's **Custom Functions Unit** (CFU): 0 traps, 71 times faster
   than the emulation.

Steps 3 and 4 are chapters [A4](../explanation/a4-privilege-levels-and-exceptions.md)
and [A3](../explanation/a3-interrupts.md) on a CPU whose every signal you can look at.

![NEORV32 in the lab testbench, and the path from C to the instruction memory](../../img/en/c3-soc.drawio.svg)

---

## Step 0 · Get NEORV32

```bash
cd docs/learn/examples/c3-neorv32
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

The Makefile clones only the tagged release v1.13.9 into `work/labs/c3/neorv32` and
checks that it is exactly the commit this tutorial was tested with. It's a git checkout,
like arves in C2: `make diff` shows your changes, `make reset` undoes them.

> **Careful:** `make clean` deletes `work/labs/c3` completely, including your edits.

## Step 1 · A testbench and a contract

NEORV32's own testbench (`sim/neorv32_tb.vhd`) switches on nearly everything: two cores,
caches, all peripherals, a JTAG test. It's a full regression test, but it takes minutes
to print one line. This lab uses a small testbench of its own,
[`tb_c3.vhdl`](../../examples/c3-neorv32/tb_c3.vhdl). It contains one instance of the
top entity, configured by generics, like any IP core you integrate:

```vhdl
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
```

Every generic not listed keeps its default, which is "off". The program reaches the
instruction memory (IMEM) as a VHDL package: NEORV32's makefile `sw/common/common.mk`
compiles the C file with start-up code, linker script and drivers, and its tool
`image_gen` turns the result into `neorv32_imem_image.vhd`, an array constant. GHDL
analyses it together with the processor. No file is read at run time, unlike arves'
`firmware.hex`.

How does the testbench know that the program has finished, and with which result?
In C1 it peeked into register a0. Here the program says it itself, through a peripheral:
[`fw/lab.h`](../../examples/c3-neorv32/fw/lab.h) writes `0x80000000 + result` to the
GPIO output port. Bit 31 means "done", bits 30..0 are the result. The testbench waits for
bit 31 and compares.

## Step 2 · Hello, and the cost of an instruction

[`fw/hello.c`](../../examples/c3-neorv32/fw/hello.c) is the Fibonacci program from C1,
plus text output and a measurement with two counters of the CPU: `mcycle` counts clock
cycles, `minstret` counts finished ("retired") instructions.

```c
    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i0 = neorv32_cpu_csr_read(CSR_MINSTRET);
    ... the C1 program ...
    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i1 = neorv32_cpu_csr_read(CSR_MINSTRET);
```

```bash
make run
```

```text
...
neorv32/rtl/core/neorv32_top.vhd:367:5:@0ms:(assertion note): [NEORV32] Processor Configuration: CPU (single-core) IMEM-ROM DMEM CLINT GPIO UART0 SYSINFO 
...
neorv32/rtl/core/neorv32_cpu.vhd:165:5:@0ms:(assertion note): [NEORV32] CPU ISA: rv32ix_zicntr_zicsr_zifencei
...
Hello from NEORV32!
sum = 143
118 instructions in 471 cycles
tb_c3.vhdl:73:5:@173995ns:(report note): result = 143 after 17390 cycles
tb_c3.vhdl:77:5:@173995ns:(report note): PASS
  instruction trace: ../../../../work/labs/c3/neorv32_trace0.log
```

The processor reports what the generics made of it. The text lines come from the UART.
A real UART at 19200 baud needs about 0.5 ms per character, that's 50 000 clock cycles.
`lab_uart_setup()` therefore sets the UART's *simulation mode* bit
(`UART_CTRL_TX_SIM_EN`): in a simulation, every character written to the UART goes
straight to the simulator console. In synthesised hardware the bit can't be set.

Now the measurement: **118 instructions in 471 cycles**, about 4 cycles per instruction.
The same program on arves needs one cycle per instruction. Is NEORV32 slow? The trace
shows where the cycles go. `TRACE_SIMLOG_EN` makes the CPU write one line per finished
instruction; the second column counts clock cycles. Here is one pass of the Fibonacci
loop, and the first instruction of the next pass:

```bash
grep -A7 ' 0x00000268 ' ../../../../work/labs/c3/neorv32_trace0.log | head -7 | cut -c1-80
```

```text
746          3505         0x00000268  0x0047a703  M  lw          x14, 4(x15)
747          3510         0x0000026c  0x0007a683  M  lw          x13, 0(x15)
748          3512         0x00000270  0x00d70733  M  add         x14, x14, x13
749          3517         0x00000274  0x00e7a423  M  sw          x14, 8(x15)
750          3519         0x00000278  0x00478793  M  addi        x15, x15, 4
751          3522         0x0000027c  0xfec796e3  M  bne         x15, x12, -20
752          3531         0x00000268  0x0047a703  M  lw          x14, 4(x15)
```

Six instructions in 26 cycles (3505 to 3531). Look at the gaps between two finished
instructions: 2 cycles for `add` and `addi`, that's the minimum. 5 for the load and the
store, which wait for the data memory. And 9 before the first instruction after the
taken branch `bne`: the CPU throws away the instructions it had already fetched and
starts fetching again at the branch target.

The NEORV32 data sheet describes this as a "pipelined multi-cycle architecture": a front
end fetches instructions into a small buffer, and the back end executes each one as a
sequence of micro-operations in a state machine (`dispatch`, then `execute`, then possibly
memory access or waiting). The best case is 2 cycles per instruction.

Why would anyone build it that way? Remember C2, step 8: in a single-cycle core the
slowest instruction sets the clock for all of them. A multi-cycle core does less per
cycle, so it can run at a much higher clock frequency on the same FPGA, and it needs
less logic. You'll see the states yourself in step 5.

## Step 3 · An illegal instruction, caught and emulated

[`fw/trap.c`](../../examples/c3-neorv32/fw/trap.c) counts the 1-bits of C2's 64 words
twice: with the software loop, and with `popc`. The encoding is the one from C2 with one
change, **funct3 = 5**. You'll see why in step 6.

```c
static inline int popc(unsigned int x)
{
    int n;
    __asm__ volatile (".insn r CUSTOM_0, 5, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}
```

```bash
make dis PROG=fw/trap.c | grep -B2 0007d78b
```

```text
    __asm__ volatile (".insn r CUSTOM_0, 5, 0, %0, %1, x0" : "=r"(n) : "r"(x));
     348:	0005a783          	lw	a5,0(a1)
     34c:	0007d78b          	.insn	4, 0x0007d78b
```

**Predict:** in C2, arves silently executed this word as a copy of the previous load.
What will NEORV32 do?

```bash
make run PROG=fw/trap.c
```

```text
software loop: 1002 bits, 14072 cycles
first trap: mcause=00000002 mepc=0000034c mtval=0007d78b
popc:          1002 bits, 86854 cycles, 64 traps
tb_c3.vhdl:73:5:@1524155ns:(report note): result = 1002 after 152406 cycles
tb_c3.vhdl:77:5:@1524155ns:(report note): PASS
```

The right result, 1002, both times. But `popc` caused 64 **traps**, one per call. Read
the three registers the CPU wrote when the first one happened. They are standard RISC-V
machine-mode CSRs, the same on every RISC-V CPU:

| CSR | Value | Meaning |
|---|---|---|
| `mcause` | `0x00000002` | bit 31 = 0: an exception (not an interrupt); code 2: *illegal instruction* |
| `mepc` | `0x0000034c` | the address of the instruction that caused it: `popc` in the listing above |
| `mtval` | `0x0007d78b` | the instruction word itself |

This is the exception mechanism from [A4](../explanation/a4-privilege-levels-and-exceptions.md),
in its RISC-V form: the CPU stops the program, saves where it was (`mepc`) and why
(`mcause`), and jumps to the address in `mtvec`. Arm calls the same thing an exception
to EL1 with `ESR_EL1` and `ELR_EL1`.

**How did the CPU notice?** NEORV32 has no table of "known" custom-0 instructions. It
passes every custom-0 instruction to its co-processors and waits for one of them to say
"done". Nobody answers, and a watchdog, the *multi-cycle execution monitor*, gives up
after 512 cycles and raises the illegal-instruction exception. You can see the wait in
the trace (the third column is the address):

```bash
grep -m1 -B2 TRAP_ENTRY ../../../../work/labs/c3/neorv32_trace0.log | cut -c1-80
```

```text
5943         22181        0x00000348  0x0005a783  M  lw          x15, 0(x11)
5944         22697        0x0000034c  0x0007d78b  M  custom0
5945         22707        0x0000050c  0x34011073  M  csrrw       x0, mscratch, x
```

The load finishes in cycle 22181, the `custom0` line appears 516 cycles later, and 10
cycles after that the CPU executes the first instruction of the trap handler at
`0x50c`. The trace marks it with `TRAP_ENTRY` at the end of the line (cut off here).

**Who handles the trap?** `neorv32_rte_setup()` at the start of `main()` installs
NEORV32's *runtime environment* (RTE): it writes the address of its first-level trap
handler into `mtvec`. That handler saves all registers on the stack, looks up a
function for the `mcause` value, and calls it. The lab installs one for code 2:

```c
    neorv32_rte_handler_install(TRAP_CODE_I_ILLEGAL, illegal_instruction);
```

```c
static void illegal_instruction(void)
{
    uint32_t inst = neorv32_cpu_csr_read(CSR_MTVAL);
    ...
    if ((inst & 0xfe00707fu) != 0x0000500bu) {   /* not popc: give up */
        neorv32_uart0_printf("unknown instruction %x\n", inst);
        lab_done(0);
    }
    uint32_t rd  = (inst >> 7) & 31;
    uint32_t rs1 = (inst >> 15) & 31;
    neorv32_rte_context_put(rd, popcount_sw(neorv32_rte_context_get(rs1)));
    traps++;
}
```

The handler is a decoder in software. The mask keeps opcode, funct3 and funct7; if they
say "popc", it cuts out `rd` and `rs1`, reads the saved value of `rs1` from the stack,
counts its bits in software and overwrites the saved `rd`. When the handler returns, the
RTE sets `mepc` to the next instruction, restores all registers (with the new `rd`)
and executes `mret`, which jumps to `mepc`. The program continues as if `popc` existed.
This is **instruction emulation**. The RISC-V specification names it as the reason why
`mtval` may hold the instruction word: the handler doesn't have to load it from memory.

![One popc word on two CPUs, with the cycle numbers from the trace](../../img/en/c3-trap-path.drawio.svg)

It's correct, but expensive: each `popc` now costs about 1390 cycles and 199
instructions in the trap handler. The counting loop takes 86854 cycles instead of 14072. Emulation is how a
CPU without an extension (no multiplier, no floating-point unit) can still run code
built for it, slowly. It's also exactly what arves couldn't do: without an exception,
no handler ever gets control.

## Step 4 · A timer interrupt

[`fw/timer.c`](../../examples/c3-neorv32/fw/timer.c) runs the software counting loop
again, while a timer interrupts it every 2000 cycles. The timer is NEORV32's **CLINT**:
a 64-bit counter `mtime` that counts clock cycles, and a compare register `mtimecmp`.
Whenever `mtime ≥ mtimecmp`, the interrupt line `mti` to the CPU is active. As with the
UART and the GIC in [A3](../explanation/a3-interrupts.md), there are several gates in a
row: the source must fire (`mtimecmp`), this interrupt must be enabled (`mie.MTIE`), and
interrupts must be enabled globally (`mstatus.MIE`):

```c
    neorv32_clint_mtimecmp_set(neorv32_clint_time_get() + PERIOD);   /* first interrupt */
    neorv32_cpu_csr_set(CSR_MIE, 1 << CSR_MIE_MTIE);         /* enable the timer interrupt */
    neorv32_cpu_csr_set(CSR_MSTATUS, 1 << CSR_MSTATUS_MIE);  /* enable interrupts globally */
```

The handler moves `mtimecmp` one period further (which also clears the interrupt), and
notes when and where the interrupt hit:

```c
static void timer_interrupt(void)
{
    if (ticks < LOG) {
        when[ticks]  = neorv32_cpu_csr_read(CSR_MCYCLE);
        where[ticks] = neorv32_cpu_csr_read(CSR_MEPC);
    }
    neorv32_clint_mtimecmp_set(neorv32_clint_mtimecmp_get() + PERIOD);
    ticks++;
}
```

```bash
make run PROG=fw/timer.c
```

```text
bits = 1002, loop took 19499 cycles, 9 interrupts
interrupt 0: mcycle=10473 mepc=00000318
interrupt 1: mcycle=12472 mepc=00000314
interrupt 2: mcycle=14472 mepc=00000338
interrupt 3: mcycle=16472 mepc=00000318
tb_c3.vhdl:73:5:@967145ns:(report note): result = 1002 after 96705 cycles
tb_c3.vhdl:77:5:@967145ns:(report note): PASS
```

Three observations:

- **The result is still 1002.** The loop was interrupted 9 times and didn't notice: the
  RTE saved and restored every register around the handler. That's the contract of an
  interrupt handler.
- **The interrupts are 2000 cycles apart**, from the second one on exactly
  (12472, 14472, 16472), because the handler adds `PERIOD` to `mtimecmp` and not to the
  current time.
- **`mepc` is different each time.** An interrupt, unlike the exception in step 3, has
  nothing to do with the instruction it hits. `mepc` is the next instruction to execute
  when the handler is done (`make dis PROG=fw/timer.c` shows `0x314`–`0x338` is the
  counting loop). And `mcause` is `0x80000007` (bit 31 = 1 for "interrupt", code 7 for
  "machine timer"): that's the value the handler was installed for, `TRAP_CODE_MTI`.

The trace shows the moment:

```bash
grep -m1 -B2 TRAP_ENTRY ../../../../work/labs/c3/neorv32_trace0.log | cut -c1-80
```

```text
2182         10203        0x00000338  0xfc079ee3  M  bne         x15, x0, -36
2183         10208        0x00000314  0xfff78613  M  addi        x12, x15, -1
2184         10219        0x00000570  0x34011073  M  csrrw       x0, mscratch, x
```

The CPU finishes `addi` at `0x314`, takes the interrupt instead of the next instruction
at `0x318`, and starts the handler at `0x570`. That's why `mepc` = `0x318`.

What does an interrupt cost? Without interrupts the loop took 14072 cycles (step 3), now
19499: about 600 cycles for each of the 9 interrupts, for saving and restoring 31
registers, finding the handler and the handler itself.

### Predict: how fast is too fast?

The period is a C macro you can override. **Predict** first: what happens to the loop
time with a period of 1000, 700, 600, 500 cycles, if every interrupt costs about 600?

```bash
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=1000
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=700
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=600 MAX_CYCLES=3000000
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=500 MAX_CYCLES=3000000
```

| `PERIOD` | Loop cycles | Interrupts | |
|---|---|---|---|
| (none, step 3) | 14072 | 0 | |
| 2000 | 19499 | 9 | |
| 1000 | 32780 | 32 | 2.3× slower |
| 700 | 81716 | 116 | 5.8× slower |
| 600 | 424700 | 708 | 30× slower, and the interrupts are now 630 cycles apart, not 600 |
| 500 | never finishes | | `FAIL: no result after 3000000 cycles` |

At 500 the trace shows the first `TRAP_ENTRY` in cycle 8720 and then nothing but handler
code: each handler takes longer than the period, so when `mret` returns, the next
interrupt is already pending and the CPU takes it before executing even one instruction
of `main()`. That's an **interrupt storm**, and it's the reason why real drivers keep
their handlers short and hand the work on (to a bottom half, a thread or DMA).

## Step 5 · Optional: watch it in the waveform

```bash
make wave PROG=fw/timer.c
gtkwave ../../../../work/labs/c3/wave.ghw
```

[`wave.opt`](../../examples/c3-neorv32/wave.opt) records a few signals of the CLINT and
of the CPU's control unit. Look for:

- `mti`, the timer interrupt line from the CLINT, and `mtime_lo`, the counter;
- `exec`, a record: expand it and add `state`. You'll see the state machine of step 2
  (`s_dispatch`, `s_execute`, `s_mem_req`, `s_mem_rsp`, `s_branch`, …);
- after `mti` rises and interrupts are enabled: `irq_fire`, then
  `state = s_trap_enter` with `env_enter = '1'`, and `exec.pc` jumping to `0x570`.

For step 3, record `PROG=fw/trap.c` instead and watch `monitor_cnt` count while the
state is `s_alu_wait`: that's the watchdog.

## Step 6 · popc in hardware: the Custom Functions Unit

NEORV32 has a prepared place for your own instructions: the **CFU**,
`rtl/core/neorv32_cpu_alu_cfu.vhd`. With `RISCV_ISA_Xcfu => true` the CPU hands every
custom-0 and custom-1 instruction to it, through a small interface:

| Port | Direction | Meaning |
|---|---|---|
| `start_i` | in | one-cycle pulse: an instruction for you |
| `inst_i` | in | the instruction word (`funct3` and `funct7` select your operation) |
| `rs1_i`, `rs2_i` | in | the source register values |
| `result_o` | out | your result, written to `rd` |
| `valid_o` | out | '1' = done. Never '1' = illegal instruction (the watchdog of step 3) |

The CFU comes with an example: an XTEA encryption accelerator that uses custom-0 with
**funct3 = 0 to 4**. That's why our `popc` uses funct3 = 5. Every other funct3 goes to
`when others`, which leaves `valid_o` at '0'.

**Predict:** what happens if you switch the CFU on, but don't change it yet?

```bash
make run PROG=fw/trap.c CFU=1
```

```text
software loop: 1002 bits, 14072 cycles
first trap: mcause=00000002 mepc=0000034c mtval=0007d78b
popc:          1002 bits, 86854 cycles, 64 traps
```

Exactly as without a CFU: the CFU gets the instruction, doesn't know funct3 = 5, never
says `valid`, and the watchdog raises the exception. Now add the operation. Open the file that
`make where` prints. Add a constant after `xtea_init_c`:

```vhdl
  constant popc_c        : std_ulogic_vector(2 downto 0) := "101"; -- lab C3: population count
```

The result multiplexer is the process `result_select`. It now also reads `rs1_i` (add it
to the sensitivity list) and needs a variable:

```vhdl
  result_select: process(itype, funct3, imm12, xtea, key_mem, rs1_i)
    variable ones : natural range 0 to 32;
```

And the operation, before `when others`:

```vhdl
        when popc_c => -- lab C3: popc rd, rs1 = number of 1-bits in rs1
          ones := 0;
          for i in 0 to 31 loop
            if rs1_i(i) = '1' then
              ones := ones + 1;
            end if;
          end loop;
          result_o <= std_ulogic_vector(to_unsigned(ones, 32));
          valid_o  <= '1'; -- pure-combinatorial, done in the same cycle
```

It's the adder tree from C2, with one difference: it also sets `valid_o <= '1'`, in
the same cycle. A multi-cycle operation (like XTEA) would set `valid_o` later from a register.

```bash
make diff
```

```text
 rtl/core/neorv32_cpu_alu_cfu.vhd | 13 ++++++++++++-
 1 file changed, 12 insertions(+), 1 deletion(-)
```

(If you get stuck: `make reset && make solution` applies the reference version.)

```bash
make run PROG=fw/trap.c CFU=1
```

```text
software loop: 1002 bits, 14072 cycles
popc:          1002 bits, 1222 cycles, 0 traps
tb_c3.vhdl:73:5:@485555ns:(report note): result = 1002 after 48546 cycles
tb_c3.vhdl:77:5:@485555ns:(report note): PASS
```

**The same program binary**, three CPUs:

| CPU | `popc` is … | Counting loop |
|---|---|---|
| NEORV32, software loop (no `popc`) | not used | 14072 cycles |
| NEORV32 without CFU, or CFU without your change | an illegal instruction, emulated by the trap handler | 86854 cycles, 64 traps |
| NEORV32 with your CFU change | executed by the CFU | **1222 cycles**, 0 traps |

71 times faster than the emulation, 11.5 times faster than the software loop. And
`make run PROG=fw/trap.c CFU=0` still works: the program doesn't care whether `popc` is
hardware or emulated, it only gets faster. That's how a trap handler can keep software
compatible across CPU variants.

Compare the work with C2: in arves you changed three files (decoder, ALU, core),
because nothing was prepared for new instructions. NEORV32 does the decoding, operand
fetch, write-back and the exception for unknown operations itself; you only supply
the operation.

## What you've achieved

- You built a NEORV32 from generics, compiled C for it with its software framework and
  checked the result through a GPIO contract.
- You measured CPI with `mcycle` and `minstret` and saw why a multi-cycle CPU needs
  about 4 cycles per instruction.
- You saw a CPU detect an unknown instruction, read `mcause`, `mepc` and `mtval`, and
  emulated the instruction in a trap handler.
- You took timer interrupts, saw that the interrupted code doesn't notice, and drove the
  CPU into an interrupt storm.
- You added an instruction to NEORV32's CFU in one file and made the same binary 71
  times faster.

## Check your understanding

<details>
<summary>1. The exception in step 3 has mepc = the popc instruction; the interrupt in step 4 has mepc = the next instruction. Why the difference?</summary>

An exception is caused by an instruction, which didn't complete. The handler must know
which one, to fix it (here: emulate it) and then skip it, which is why the RTE adds 4 to
`mepc` for exceptions. An interrupt comes from outside, between two instructions; the
interrupted instruction completed, so the CPU must continue with the next one and `mepc`
points there. The RTE leaves `mepc` unchanged for interrupts.
</details>

<details>
<summary>2. Why does the trap handler read rs1 with neorv32_rte_context_get() instead of using the register directly?</summary>

By the time the C handler runs, the RTE and the compiled handler code have used the
registers for their own work. The application's values are only in the stack frame the
RTE saved on entry. Likewise, the result must go into that frame, because the RTE
restores the registers from it before `mret`.
</details>

<details>
<summary>3. The watchdog waits 512 cycles. Why doesn't NEORV32 have a list of illegal custom-0 instructions?</summary>

Because the CPU doesn't know what's in the CFU: it's your module, and you can replace it
completely. Only the CFU knows which `funct3`/`funct7` combinations it implements, so it
decides, by answering or not. The timeout also protects against a co-processor that
hangs.
</details>

<details>
<summary>4. In your FPGA design, a sensor raises an interrupt every 5 µs, and the CPU runs at 100 MHz. What does step 4 tell you?</summary>

5 µs at 100 MHz is 500 cycles: the PERIOD that never finished in step 4. With a
handler of about 600 cycles this CPU can't keep up at all. Options: a shorter handler
(save fewer registers, do less), a faster CPU configuration, or hardware that collects
the data without the CPU (a FIFO or DMA) and interrupts once per block.
</details>

**Next:** back to the [learning path](../../README.md). Parts A3 and A4 explain the same
mechanisms on Arm, where Xen and Linux use them.

## References

- NEORV32 data sheet <https://stnolting.github.io/neorv32/>, sections:
  [architecture](https://stnolting.github.io/neorv32/#_architecture) ("pipelined
  multi-cycle architecture"),
  [CPU ALU](https://stnolting.github.io/neorv32/#_cpu_arithmetic_logic_unit)
  (multi-cycle execution monitor),
  [Custom Functions Unit](https://stnolting.github.io/neorv32/#_custom_functions_unit_cfu),
  [CLINT](https://stnolting.github.io/neorv32/#_core_local_interruptor_clint),
  [UART0](https://stnolting.github.io/neorv32/#_primary_universal_asynchronous_receiver_and_transmitter_uart0)
  (simulation mode), [trace logger](https://stnolting.github.io/neorv32/#_trace_logger),
  [runtime environment](https://stnolting.github.io/neorv32/#_neorv32_runtime_environment)
- NEORV32 user guide <https://stnolting.github.io/neorv32/ug/>: GHDL simulation,
  application program compilation
- NEORV32 release v1.13.9: <https://github.com/stnolting/neorv32/releases/tag/v1.13.9>
- RISC-V ISA manuals, Volume II (privileged), chapter "Machine-Level ISA": `mcause`,
  `mepc`, `mtval`, `mtime`/`mtimecmp`, `MRET`.
  <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html>

All checked online on 2026-12-09; see [references](../references.md).
