# Tutorial H4 · The hypervisor: two guests on one CPU

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 90 minutes (each simulation takes up to two minutes).
> **You need:** [Tutorial C3](c3-neorv32.md) done (same tools: GHDL, a RISC-V GCC, `make`,
> a host `gcc`); C3's trap handling and [A4](../explanation/a4-privilege-levels-and-exceptions.md)
> (privilege levels) are the base of this lab. [H0 §11](../explanation/h0-how-we-got-here.md#11-the-hypervisor-1967-again-20032011)
> tells the story, and [Tutorial 1](t1-first-boot.md) boots the real thing: Xen.
> **You'll edit:** nothing. You read about 300 lines of hypervisor, run four programs,
> and switch options with `make` variables.

Tutorial 1 booted Xen, and dom0 and a guest ran side by side on one emulated board. H0
gave the history in one line: one more privilege level, below the operating systems, that
gives each guest a machine of its own. And it named the price: two-stage address
translation, virtual devices, and overhead on every exit to the hypervisor. Xen is far too
big to watch at work. This tutorial builds a hypervisor small enough to read in one
sitting, on NEORV32 in GHDL, and measures each part of that price in clock cycles.

The hypervisor is called the **monitor** here, the classic name (a "virtual machine
monitor"). It runs in RISC-V machine mode (M); the guests run in user mode (U). Physical
memory protection (**PMP**) decides what a guest may touch. Everything else, every
`ecall`, every forbidden access, every forbidden instruction, every timer tick, traps
into the monitor. Such a trap is an **exit**: the guest stops, the monitor runs, and the
monitor decides what the guest sees.

1. **Two guests, one CPU:** the monitor gives each guest time slices. What does one exit
   cost?
2. **Isolation:** guest B reads guest A's memory.
3. **A device for a guest:** an unmodified driver (trap-and-emulate) against hypercalls
   (paravirtualization).
4. **Whose time?** A guest measures its own work while the other guest runs.

![The lab: the monitor in machine mode, two guests in user mode, PMP between them](../../img/en/h4-lab-setup.drawio.svg)

---

## Step 0 · Get the lab

```bash
cd docs/learn/examples/h4-hypervisor
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

### The hardware

[`tb_h4.vhdl`](../../examples/h4-hypervisor/tb_h4.vhdl) builds a single NEORV32 core with
two features that C3 didn't need:

- `RISCV_ISA_U => true`: **user mode**. Code in user mode can't touch the control and
  status registers of machine mode (`mstatus`, `mtvec`, the PMP registers), and it can't
  run `mret`. Trying either is an illegal-instruction exception, taken in machine mode.
- `PMP_NUM_REGIONS => 4`, `PMP_TOR_MODE_EN => true`: **physical memory protection**. Each
  region is an address range with permissions (read, write, execute). For code in user
  mode, an access that no region allows is an access fault, again taken in machine mode.
  Machine mode itself isn't restricted by these regions.

DMEM is 32 KiB. The monitor uses the first 16 KiB for its data and stacks; each guest
gets a page of 8 KiB, at `0x8000_4000` (A) and `0x8000_6000` (B).

That's all the hardware a hypervisor needs on a CPU like this one: a level that the guests
can't reach, and a way to keep them inside their memory. The diagram above has the memory
map. Note the last column: what user mode may do. Nothing in the monitor's memory, nothing
in the IO region, and only its own page in DMEM.

### The monitor

The lab's firmware is two parts: the monitor ([`fw/monitor.c`](../../examples/h4-hypervisor/fw/monitor.c)
and [`fw/entry.S`](../../examples/h4-hypervisor/fw/entry.S)), the same for every step,
and one program per step that defines the guests. A guest is a C function that gets a
pointer to its page and may use only local variables and that page:

```c
const struct guest_def lab_guests[] = {{"A", guest_a}, {"B", guest_b}};
```

For each guest the monitor keeps a `struct vm` ([`fw/hv.h`](../../examples/h4-hypervisor/fw/hv.h)):
the 32 registers and the pc, the guest's page, its state, counters. That struct is the
guest's **virtual CPU**: while the guest isn't running, its registers live there. Starting
a guest means filling in its pc, its stack pointer (the top of its page) and `a0` (its
page), then jumping in with `mret`, as C3's trap handler did, but with `mstatus.MPP` set
to user mode.

The heart of the monitor is `entry.S`, the **world switch**. When a guest traps, the CPU
jumps to `hv_trap_entry` in machine mode. `mscratch` holds the address of the running
guest's `struct vm`:

```asm
hv_trap_entry:
    csrrw t6, mscratch, t6          /* t6 = &vm, mscratch = the guest's t6 */
    sw x1,   4(t6)                  /* ... all 31 registers ... */
    csrr t5, mepc
    sw t5, 128(t6)                  /* and the pc */
    la sp, hv_stack + 2048          /* the monitor's own stack */
    mv a0, t6
    call hv_trap                    /* a0 = the struct vm to run next */
hv_enter:
    ...                             /* restore 31 registers of THAT guest, mret */
```

`hv_trap()` in `monitor.c` looks at `mcause` and handles the exit. It returns the
`struct vm` to run next: the same guest, or the other one. If it's the other one, the
CPU now continues a different program, with different registers and a different view of
memory. That's how a hypervisor shares a CPU, and it's C3's trap handler with one change:
the registers are saved per guest instead of on one stack.

---

## Step 1 · Two guests, one CPU

[`fw/two.c`](../../examples/h4-hypervisor/fw/two.c): guest A counts primes, guest B counts
Collatz steps. They print through **hypercalls**, the guest's way of asking the
hypervisor for a service. In this lab a hypercall is an `ecall` with the service number
in `a7`, as system calls work in Linux on RISC-V. The monitor sets the machine timer to
interrupt every 20 000 cycles (`SLICE`) and switches guests when it does. Neither guest
contains any code for that.

Guest A first makes one **null hypercall**, a call that does nothing. Monitor and guest
read the same cycle counter, so the monitor can report when it got control and when it
was done.

```bash
make run PROG=fw/two.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] a null hypercall took 659 cycles: in 350, monitor 74, out 235
[B] 50 numbers done
[A] 50 primes so far
[B] 100 numbers done
[B] 150 numbers done
[A] 100 primes so far
[B] 200 numbers done
[B] 250 numbers done
[B] 300 numbers done
[A] 150 primes so far
[A] 200 primes so far
[monitor] all guests finished, 34 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     37     19      0      0      0       695176
[monitor] guest B     16     13      0      0      0       306978
[monitor] results: A = 239 primes, B = 14167 Collatz steps
tb_h4.vhdl:74:5:@12756905ns:(report note): result = 14406 after 1275681 cycles
tb_h4.vhdl:77:5:@12756905ns:(report note): PASS
```

The guests' lines are interleaved, though each guest runs one straight loop: the monitor
is switching between them. The table counts each guest's exits by kind; `cycles run` is
the time each guest actually had the CPU.

The null hypercall is the number to remember: **659 cycles to do nothing**. 350 to get in
(the trap, saving 31 registers, the monitor's stack, reading the cause), 74 for the
monitor's actual work, 235 to get out (restoring 31 registers, `mret`). 89 % of an exit is
the world switch itself: 64 words moved between registers and memory, before and after a
few instructions of real work.

![What an exit costs: one null hypercall split into in, work and out; and one character printed four ways](../../img/en/h4-exit-cost.drawio.svg)

Now predict. With time slices ten times shorter, how much longer does the same work
take?

```bash
make run PROG=fw/two.c SLICE=2000
```

<details>
<summary>Output (monitor lines only)</summary>

```text
[monitor] 2 guest(s), slice 2000 cycles, isolation on, virtual time off
[monitor] all guests finished, 582 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A    557     19      0      0      0       941158
[monitor] guest B    290     13      0      0      0       436474
[monitor] results: A = 239 primes, B = 14167 Collatz steps
tb_h4.vhdl:74:5:@22052745ns:(report note): result = 14406 after 2205265 cycles
tb_h4.vhdl:77:5:@22052745ns:(report note): PASS
```

The same work took 2 205 265 cycles instead of 1 275 681, 73 % longer. The guests had 847 timer exits instead of 53, and each extra one cost about 1170 cycles: the exit itself, switching the PMP regions, and setting the next timer.
</details>

That's a real trade-off in every hypervisor and every OS: short slices make each guest
respond sooner, long slices waste less on switching. Xen's schedulers have exactly such a
parameter (for credit2, `ratelimit_us`, the shortest time a vCPU runs before it can be
preempted).

---

## Step 2 · Isolation

[`fw/isolate.c`](../../examples/h4-hypervisor/fw/isolate.c): guest A stores a secret in its
page and keeps working. Guest B reads A's page:

```c
uint32_t v = *(volatile uint32_t *)GUEST_A_BASE;   /* 0x8000_4000 */
```

```bash
make run PROG=fw/isolate.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] my secret is in my page at 0x80004000
[B] reading guest A's page at 0x80004000
[monitor] guest B stopped: load access fault at 0x80004000 at pc 0x00000c88
[A] done, still running
[monitor] all guests finished, 2 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     20      3      0      0      0       371887
[monitor] guest B      0      1      0      0      1         1588
tb_h4.vhdl:74:5:@5833295ns:(report note): result = 1 after 583320 cycles
tb_h4.vhdl:77:5:@5833295ns:(report note): PASS
```

B's load didn't return anything. PMP had no region that allowed it, so the CPU raised a
**load access fault** with the address in `mtval`, the monitor stopped guest B, and guest A
went on. That's the hypervisor's job in one sentence: a guest can break itself, but not
its neighbour.

How does the monitor do it? It keeps one PMP region per running guest: on every switch
from A to B it rewrites regions 1 and 2 to cover B's page (`pmp_map()` in `monitor.c`).
Now run the same program with `ISOLATION=0`, where the monitor gives both guests one
region over both pages:

```bash
make run PROG=fw/isolate.c ISOLATION=0
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation off, virtual time off
[A] my secret is in my page at 0x80004000
[B] reading guest A's page at 0x80004000
[B] got 6210279
[A] done, still running
[monitor] all guests finished, 2 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     20      3      0      0      0       371891
[monitor] guest B      0      5      0      0      0         3941
tb_h4.vhdl:74:5:@5776085ns:(report note): result = 6210279 after 577599 cycles
tb_h4.vhdl:77:5:@5776085ns:(report note): PASS
```

6210279 is `0x5EC2E7`, A's secret. Without the memory protection, a "virtual machine" is
just a program in a shared address space, and the hypervisor's bookkeeping protects
nothing. The hardware check on every access is what makes the separation real.

On Arm, Xen does the same with **stage-2 translation** ([A5](../explanation/a5-virtual-memory-and-the-mmu.md)):
each guest has its own translation table from guest-physical to real addresses, and Xen
switches the table (`VTTBR_EL2`) when it switches guests. That's the first price in H0's
list, two-stage translation: more flexible than PMP's few regions, and paid for with
another table walk on every TLB miss.

---

## Step 3 · A device for a guest

[`fw/device.c`](../../examples/h4-hypervisor/fw/device.c), one guest. An operating system
expects to own its devices: its UART driver writes the UART's registers. The guest here
uses exactly the code a bare-metal driver would:

```c
static void driver_putc(char c)                 /* what an unmodified OS would do */
{
    while (NEORV32_UART0->CTRL & (1u << UART_CTRL_TX_FULL))
        ;
    NEORV32_UART0->DATA = (uint32_t)c;
}
```

But the UART is in the IO region, and PMP gives the guest no access to it. Each of the two
register accesses traps. The monitor sees that the address is the UART, reads the
instruction at the guest's pc (`lw` or `sw`, and which register), and does what a UART
would do: for the load it puts "not full" into the guest's register, for the store it
prints the character. Then it moves the guest's pc past the instruction. The guest can't
tell the difference. That's **trap-and-emulate**, and it's how hypervisors give unmodified
guests virtual devices.

The program prints the same 32-character line four ways and measures each:

```bash
make run PROG=fw/device.c
```

```text
[monitor] 1 guest(s), slice 20000 cycles, isolation on, virtual time off
the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[monitor] all guests finished, 0 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A      0     34     64      0      0        48696
[monitor] cycles per character:
[monitor]   native, monitor in M-mode     67
[monitor]   guest, emulated UART        1528
[monitor]   guest, hypercall per char    820
[monitor]   guest, one hypercall         224
tb_h4.vhdl:74:5:@2222035ns:(report note): result = 64 after 222194 cycles
tb_h4.vhdl:77:5:@2222035ns:(report note): PASS
```

| How the character gets out | Cycles per character | Against native |
|---|---|---|
| native: the monitor itself writes the UART | 67 | 1× |
| emulated: the guest's driver, 2 exits | 1528 | 23× |
| paravirtual: one hypercall per character | 820 | 12× |
| paravirtual, batched: one hypercall for the line | 224 | 3.3× |

The 64 MMIO exits (two per character) are the program's result. Emulation is
**23× slower** than native, because every register access becomes a full world switch
plus an instruction decode. And there are two of them per character: like a real UART
driver, the guest's driver first reads the status register and then writes the data
register, so the cost is paid twice.

The alternative is to change the guest. If the guest knows it runs on a hypervisor, it
doesn't pretend to drive a UART; it asks the monitor to print: one hypercall per character
(820 cycles), or one for the whole line (224 per character). That's
**paravirtualization**, the idea Xen started with in 2003: a modified guest kernel with
drivers that talk to the hypervisor directly, in batches, instead of touching emulated
hardware register by register. Linux has such drivers for Xen (`netfront`, `blkfront`):
they put requests into a ring in shared memory and notify the other side through an
**event channel**, so many requests share one exit.

---

## Step 4 · Whose time?

[`fw/vtime.c`](../../examples/h4-hypervisor/fw/vtime.c): guest A times the same piece of
work three times with the cycle counter (`csrr cycle`). Guest B just works. First guest A
alone, as a baseline:

```bash
make run PROG=fw/vtime.c SOLO=1
```

```text
[monitor] 1 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] work took 288036 cycles
[A] work took 288036 cycles
[A] work took 288036 cycles
[monitor] all guests finished, 0 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A      0     10      0      0      0       871856
tb_h4.vhdl:74:5:@9902205ns:(report note): result = 288036 after 990211 cycles
tb_h4.vhdl:77:5:@9902205ns:(report note): PASS
```

288 036 cycles. Now with guest B:

```bash
make run PROG=fw/vtime.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] work took 612237 cycles
[A] work took 612231 cycles
[A] work took 612233 cycles
[B] busy work done
[monitor] all guests finished, 93 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     46     10      0      0      0       893574
[monitor] guest B     57      2      0      0      0      1108179
tb_h4.vhdl:74:5:@22727635ns:(report note): result = 612233 after 2272754 cycles
tb_h4.vhdl:77:5:@22727635ns:(report note): PASS
```

**612 233 cycles for the same work.** The work didn't get slower. The cycle counter counts
real time, and between its two reads guest A was switched out for whole slices while B
ran. A program that measures its own timing (a benchmark, a timeout, a scheduler inside
the guest) sees time pass in which it didn't run.

A hypervisor can give each guest its own time. With `VTIME=1` the monitor clears the
`mcounteren` bit that lets user mode read `cycle`, so each read traps as an illegal
instruction. The monitor emulates the instruction and answers with the guest's
**virtual time**: the cycles that guest has actually run (`emulate_csr()` in
`monitor.c`).

```bash
make run PROG=fw/vtime.c VTIME=1
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time on
[A] work took 295586 cycles
[A] work took 295590 cycles
[A] work took 295592 cycles
[B] busy work done
[monitor] all guests finished, 93 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     46     10      0      6      0       896400
[monitor] guest B     57      2      0      0      0      1108179
tb_h4.vhdl:74:5:@22763855ns:(report note): result = 295592 after 2276376 cycles
tb_h4.vhdl:77:5:@22763855ns:(report note): PASS
```

295 592 cycles: within 2.6 % of the baseline, whatever guest B does. The difference is
the part of each timer exit that the monitor counts as the guest's time, about 520
cycles per time slice. That's the price, and a design decision: should a guest's clock
include time the hypervisor spent on its behalf? Real hypervisors give guests both kinds
of clock. Arm's generic timer has a **virtual counter**: the physical count minus an
offset in `CNTVOFF_EL2` that the hypervisor sets per guest. The guest reads it without
any exit.

---

## The price list

| What you measured | Number | The price of… |
|---|---|---|
| one null hypercall | 659 cycles (89 % world switch) | saving and restoring a whole CPU state |
| 10× shorter time slices | 73 % longer (847 instead of 53 timer exits) | switching guests more often |
| guest B reads guest A's page | stopped by a load access fault | a hardware check on every access (PMP; on Arm, stage 2) |
| one character by an unmodified driver | 1528 cycles, 23× native | trap-and-emulate: two exits and a decode |
| one character by hypercall, batched | 224 cycles | a modified guest (paravirtualization) |
| timing work while another guest runs | 612 233 instead of 288 036 | sharing the CPU |
| virtual time | 295 592, one exit per read | the hypervisor deciding what a guest's clock shows |

Every row is the same move from H0: one more level of indirection solves a problem (a
machine for each guest), and each indirection costs an exit. Hardware support for
virtualization doesn't remove that structure. It makes exits rarer and cheaper.

![The lab's monitor and Xen on Arm, row by row](../../img/en/h4-xen-map.drawio.svg)

---

## Where you meet this

- **Xen on the Versal APU** (and in [Tutorial 1](t1-first-boot.md)): Xen runs at EL2, the
  guests at EL1. Every row of the diagram above happens there: hypercalls with `hvc`
  ([A4](../explanation/a4-privilege-levels-and-exceptions.md)), stage-2 tables per guest
  ([A5](../explanation/a5-virtual-memory-and-the-mmu.md)), the guests' interrupt
  controller emulated by trap-and-emulate (the vGIC), PV drivers with rings and event
  channels, and the virtual counter.
- **Arm makes the decode unnecessary.** When a guest's simple load or store (one
  register, no writeback) hits an address without a stage-2 mapping, the exception
  syndrome (`ESR_EL2`) already says which register, how wide, read or write. The monitor here reads and decodes the instruction
  itself, because RISC-V without the hypervisor extension doesn't help.
- **RISC-V has a hypervisor extension too** (H): it adds the levels and the two-stage
  translation that NEORV32 doesn't have. The structure of this lab stays the same.
- **Your IP core in a virtualized system** has two choices: a guest gets the device
  directly (passthrough; the SMMU then protects memory from the device's DMA, as stage 2
  does for the CPU), or the hypervisor or dom0 owns the device and guests reach it through
  PV drivers. Step 3 is the reason why passthrough is popular for anything fast.

---

## What you've achieved

- You read a complete hypervisor: a world switch of 31 registers, a trap handler, a
  scheduler, memory protection per guest.
- You measured an exit: 659 cycles for a hypercall that does nothing, 89 % of it the
  switch itself.
- You saw isolation hold, and fail without the hardware check.
- You compared trap-and-emulate with paravirtualization and found a factor of about
  6.8 between them, and the reason Xen started with paravirtualization.
- You saw a guest's clock count time it didn't run, and a hypervisor fix it.

---

## Check your understanding

<details>
<summary>1. Why can't guest B simply change the PMP registers to give itself A's page?</summary>

The PMP registers are machine-mode CSRs. In user mode, `csrw pmpaddr0, …` is an illegal
instruction: it traps into the monitor, which stops the guest (the `fault` column). The
whole scheme rests on this: the only code that can change the protection runs at a level
the guests can't reach.
</details>

<details>
<summary>2. A guest's network driver touches 6 device registers per packet. At 750 cycles per exit, what does trap-and-emulate cost at 100 000 packets per second, on a 100 MHz CPU?</summary>

6 × 750 = 4500 cycles per packet, × 100 000 = 450 million cycles per second: 4.5 times
more than the CPU has. It can't work. A PV driver that puts 32 packets into a ring and
notifies once needs about 3 000 exits per second instead of 600 000. Or the device is
passed through to the guest, and the hypervisor isn't involved at all.
</details>

<details>
<summary>3. In step 1, guest A had more timer exits than guest B. Why, although both got the same slices?</summary>

Guest B finished first. After that, guest A was alone, but the timer still interrupted it
every 20 000 cycles; the monitor found no other guest and let A continue. Those exits did
nothing useful. A hypervisor can avoid them: Xen's `null` scheduler, meant for embedded
systems, runs each vCPU on a core of its own and sets no time slices at all (vCPUs beyond
the number of cores wait until a core is free).
</details>

<details>
<summary>4. The Popek and Goldberg condition says: a CPU can be virtualized by trap-and-emulate if every sensitive instruction is privileged. What would break in this lab if reading `cycle` in user mode were allowed with no way to trap it?</summary>

Step 4's fix: the monitor could no longer give guests virtual time, because the guest
would read the real counter directly and the monitor would never know. Reading the
counter is sensitive (its result depends on the real machine), so the CPU must let the
monitor intercept it. RISC-V does, through `mcounteren`. Original x86 had instructions
like that which didn't trap, which is why VMware used binary translation and Xen used
paravirtualization before Intel and AMD added VT-x and AMD-V.
</details>

**Next:** back to the [learning path](../../README.md), or re-read
[H0](../explanation/h0-how-we-got-here.md) §12: soft cores and heterogeneous SoCs, the
last concept in the chain.

## References

- G. J. Popek, R. P. Goldberg, "Formal requirements for virtualizable third generation
  architectures", Communications of the ACM 17(7), 1974
- J. S. Robin, C. E. Irvine, "Analysis of the Intel Pentium's ability to support a secure
  virtual machine monitor", USENIX Security Symposium 2000
- P. Barham et al., "Xen and the Art of Virtualization", SOSP 2003
- K. Adams, O. Agesen, "A Comparison of Software and Hardware Techniques for x86
  Virtualization", ASPLOS 2006
- The RISC-V Instruction Set Manual, Volume II: Privileged Architecture: machine and user
  mode, `mcounteren`, `mtval`, physical memory protection, the hypervisor extension
  <https://docs.riscv.org/reference/isa/>
- NEORV32 v1.13.9 datasheet <https://stnolting.github.io/neorv32/>: user mode, PMP
- Arm, *Learn the architecture: AArch64 virtualization*: EL2, stage 2, `ESR_EL2`
  syndromes, the virtual counter
- Xen Project documentation: Xen on Arm, PV drivers, event channels, schedulers
  <https://xenbits.xen.org/docs/>

All checked online; see [references](../references.md), Part H.
