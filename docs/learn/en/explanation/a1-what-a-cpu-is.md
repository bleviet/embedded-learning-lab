# A1 · What a CPU is

> **Diátaxis type:** Explanation. This chapter is for reading, not for doing.
> **Reading time:** about 25 minutes.
> **Next:** [A2 · How software reaches hardware](a2-how-software-reaches-hardware.md)

After this chapter you will understand:

- what a CPU does, in the language of state machines you already use;
- what an *instruction*, a *register* and the *program counter* are;
- why "software" is nothing more than the contents of a memory.

---

## 1. Start from what you know: your FSM

In your IP cores you write state machines. A typical one looks like this:

```vhdl
process (clk)
begin
  if rising_edge(clk) then
    case state is
      when IDLE  => if start = '1' then state <= LOAD; end if;
      when LOAD  => acc <= din;            state <= ADD;
      when ADD   => acc <= acc + din;      state <= STORE;
      when STORE => dout <= acc;           state <= IDLE;
    end case;
  end if;
end process;
```

Its behaviour is **fixed at synthesis time**. If you want it to subtract instead of
add, you change the VHDL, re-synthesise and load a new bitstream.

Now imagine a different design goal: **one** piece of hardware that can do *any*
sequence of operations, chosen *after* the chip is built. You would:

1. put a small **memory of operations** next to the FSM;
2. give the FSM a **counter** that points into that memory;
3. let the FSM read the word at the counter, **look at its bits** to decide which
   operation to do, do it, increment the counter, and repeat.

That is a CPU. The memory of operations is the **program**, each word is an
**instruction**, the counter is the **program counter (PC)**, and the logic that
looks at the bits is the **instruction decoder**.

![CPU block diagram](../../img/en/a1-cpu-block.drawio.svg)

*The parts of a CPU core and how they connect to memory and to an IP core (the UART).
Arrows with moving dashes show data travelling over the bus.*

## 2. The fetch – decode – execute loop

Every CPU, from an 8-bit microcontroller to the Cortex-A78AE in Versal Gen 2,
repeats the same loop forever:

| Step | What happens | In your FSM language |
|---|---|---|
| **Fetch** | Read the 32-bit instruction word at address PC from memory. | A bus read, like any master reading a register. |
| **Decode** | Look at the bits: which operation? which registers? which constant? | A big `case` on the instruction word. |
| **Execute** | Do it: compute in the ALU, or read/write memory, or change PC (a jump). | The actions in that `case` branch. |
| **Next** | PC = PC + 4, unless the instruction was a jump. | `state <= next_state`. |

Real cores overlap these steps. This overlap is called a *pipeline*: while one
instruction executes, the next is being decoded and the one after that fetched. Real
cores also run several instructions in parallel and guess the outcome of jumps in
advance. Those are speed tricks. The
**visible behaviour** is always exactly this simple loop, one instruction after the
other. That promise is called the *architecture* (for us: **Armv8-A, AArch64**). How a
particular core keeps it is the *micro-architecture* (Cortex-A76, Cortex-A78AE, …).
This is the same split as between an IP's interface specification and its RTL.

### Watch it run

The animation below runs the real program
[`examples/bare-metal-uart/hello.S`](../../examples/bare-metal-uart/hello.S), the same
one you can run yourself on the lab's emulated CPU. Watch three things: the yellow bar
(PC) moving through memory, the registers changing, and the text appearing in the
terminal. Each coloured dot is one transaction on the bus.

![Fetch-decode-execute animation](../../img/en/anim-a1-fetch-execute.svg)

*Loop of about 44 s. Blue = instruction fetch, green = data read, orange = data write
to the UART.*

## 3. Registers: the CPU's own small RAM

The ALU can't work directly on main memory. Everything it computes comes from, and
goes to, **registers**: a small, very fast storage inside the core. On AArch64 these
are:

| Register | Width | Purpose |
|---|---|---|
| `x0` … `x30` | 64 bit | General purpose. `w0` … `w30` are names for their lower 32 bits. |
| `sp` | 64 bit | Stack pointer: where the current function keeps its local data. |
| `pc` | 64 bit | Program counter. Not directly writable; changed by jumps. |
| `PSTATE` | flags | Condition flags (zero, negative, carry, overflow), interrupt masks, current *exception level* (chapter A4). |
| system registers | 64 bit | Hundreds of special registers to configure the core itself, for example `VBAR_EL1` (where the interrupt handlers are) or `TTBR0_EL1` (where the page tables are). Accessed with the special instructions `mrs` and `msr`. |

For you as a hardware designer: the general-purpose registers are a 31 × 64-bit
multi-port register file, with two or three read ports and one or two write ports per
instruction. The **system registers** are the CPU's own *configuration register
bank*, like the control registers of your IP, only accessed with special instructions
instead of a bus address.

## 4. Instructions are just bit patterns

Here is the `strb w3, [x1]` instruction from the program, as the assembler encodes it:

```text
40000010:  39000023   strb  w3, [x1]
```

`0x39000023` is the 32-bit word stored in RAM at address `0x40000010`. The decoder
reads fields from it, much like you decode a command word in an IP:

```text
0x39000023 = 00111001000000000000000000100011 (binary)

bit:      31 ........ 22   21 .......... 10   9 ... 5   4 ... 0
          0011100100       000000000000       00001     00011
          opcode:          imm12 = 0          Rn = 1    Rt = 3
          "store byte,     (offset added      base      data
           unsigned offset" to the address)   reg x1    reg w3
```

There is no magic in "software". A program is a list of such words, put into memory
by someone (a bootloader, an operating system, QEMU's `-kernel` option). The CPU
does not check whether a word was meant as an instruction or as data. If the PC points
at it, the CPU executes it.

> **Common misconception:** "the program runs *in* the CPU." The program sits in
> memory. The CPU only ever holds one (or a few) instruction words at a time, plus
> the registers. Everything else, including the instructions, has to come over the bus.

## 5. Assembler, compiler, linker: the software "synthesis flow"

Nobody writes `0x39000023` by hand. The tools map onto the flow you know:

| Software | Hardware equivalent | In this lab |
|---|---|---|
| C / Rust / … source | VHDL source | `work/src/linux-6.18.67/`, `work/src/xen/` |
| **Compiler** (`gcc`): C → assembly | Synthesis: RTL → netlist | `aarch64-linux-gnu-gcc` |
| **Assembler** (`as`): assembly → machine code | Technology mapping | `aarch64-linux-gnu-as` |
| **Linker** (`ld`): places code at addresses, resolves names | Place & route: gives everything a location | `aarch64-linux-gnu-ld -Ttext=0x40000000` |
| **Image** (`Image`, `xen`, `hello.elf`) | **Bitstream** | `work/out/Image`, `work/out/xen` |
| **Cross-compiling**: build on x86 for Arm | Building on your PC for an FPGA | the `aarch64-linux-gnu-` prefix (`CROSS_COMPILE` in `config/lab.env`) |

The prefix `aarch64-linux-gnu-` in front of every tool name says: *these tools run here
on x86, but they produce code for AArch64*. In the FPGA world you take this for
granted: nobody synthesises on the FPGA itself.

## 6. Many cores, one memory

The lab's emulated board has **4 cores** (`QEMU_SMP=4` in `config/lab.env`), and the
Versal Gen 2 APU has up to 8 Cortex-A78AE cores. Each core is a complete copy of
everything above, with its own PC and registers, running its own instruction stream.
They share the memory and the peripherals through the interconnect. You can see the
cores in dom0:

```text
[dom0] ~ # cat /proc/cpuinfo | head -8
processor       : 0
BogoMIPS        : 125.00
Features        : fp asimd evtstrm aes pmull sha1 sha2 crc32 atomics fphp asimdhp cpuid asimdrdm lrcpc dcpop asimddp
CPU implementer : 0x41          ← 0x41 = 'A' = Arm Ltd.
CPU architecture: 8             ← Armv8
CPU variant     : 0x4
CPU part        : 0xd0b         ← 0xd0b = Cortex-A76
CPU revision    : 1
```

dom0 lists only 2 processors, but the machine has 4. Why? Xen gave dom0 2 *virtual* CPUs
(`dom0_max_vcpus=2` in Xen's command line). That's the first sign of the hypervisor
at work, and the subject of part B.

## 7. Check your understanding

<details>
<summary>1. Your IP has an FSM with 5 states. A CPU core is "an FSM", too. What is the fundamental difference?</summary>

Your FSM's transitions and outputs are fixed in the netlist. A CPU's FSM is generic:
the operation it performs next is selected by an instruction word it reads from
memory. Changing the memory changes the behaviour, with no new bitstream.
</details>

<details>
<summary>2. In the animation, why is there a blue dot even for instructions that don't access memory (like <code>cbz</code>)?</summary>

Every instruction must first be **fetched** from memory: a bus read at address PC.
Only `ldrb` and `strb` additionally access *data* (green / orange dots).
</details>

<details>
<summary>3. What does <code>ldrb w3, [x2], #1</code> do, in words?</summary>

Read one byte from the memory address held in `x2` into register `w3` (zero-extended),
then add 1 to `x2` (post-increment), so `x2` points at the next byte.
</details>

<details>
<summary>4. Why can the same <code>Image</code> file of Linux run as dom0 and as a domU?</summary>

Because it's a sequence of Armv8-A instructions. Any core that implements the
architecture can execute it. The differences between dom0 and domU come from the
environment it finds (the device tree, the hypervisor interface), not from the
instructions themselves.
</details>

## Build one yourself

[Tutorial C1](../tutorials/c1-a-cpu-in-vhdl.md) shows the same blocks as VHDL: a small
RISC-V CPU, simulated in GHDL, running a C program compiled with an ordinary GCC. You
follow it one clock cycle at a time.

## Further reading (checked online on 2026-12-08)

- **Nand to Tetris**. Build a computer from logic gates up to a CPU and an assembler,
  in a hardware description language. The best bridge from hardware design to
  software: <https://www.nand2tetris.org/> (projects 1–6).
- **Arm: Learn the architecture – A64 Instruction Set Architecture** (document 102374).
  Registers, instruction classes, loads and stores:
  <https://developer.arm.com/documentation/102374/latest/>
- **GNU assembler manual** (`as`), section "AArch64 Dependent Features":
  <https://sourceware.org/binutils/docs/as/>
- **OSTEP, chapter 6 "Mechanism: Limited Direct Execution"**. How an OS lets
  programs run directly on the CPU and still keeps control:
  <https://pages.cs.wisc.edu/~remzi/OSTEP/>

See [references.md](../references.md) for how each link was checked.
