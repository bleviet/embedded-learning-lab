# H0 · How we got here: the problems behind the concepts

> **Diátaxis type:** Explanation. This chapter is for reading, not for doing.
> **Reading time:** about 30 minutes.
> **Next:** [A1 · What a CPU is](a1-what-a-cpu-is.md), or any chapter the map below points you to.

Single core, interrupts, cache, bare metal, RTOS, U-Boot, multicore, hypervisor: in a
data sheet they look like a list of features. They are really a chain of **answers to
problems**, and almost every answer created the next problem.

You know this from hardware design. You add a pipeline register to meet timing, and now
you have one cycle of latency. You add forwarding to hide the latency, and now you have
a multiplexer in the critical path. Computing went through the same thing for 80 years.
If you know which problem a concept solves and what it costs, you know when to use it,
and when not.

After this chapter you will know, for each concept:

- the **problem** it was invented for;
- the **price** it costs, which is often the next problem;
- **where** you meet it on a Versal device and in this repository.

---

## 1. The chain at a glance

![Every solution creates the next problem](../../img/en/h0-chain.drawio.svg)

Read it row by row: a problem (red), the solution with its first examples (blue), and
what the solution costs (yellow). A red arrow means that price became the next problem.
A dashed problem came from outside: new technology, physics or a new market.

The years mark when an idea first appeared, not when it became common. Ideas often
waited decades: the hypervisor is from the 1960s, but it only reached embedded Arm
chips around 2010.

## 2. Stored program and the single core (1945–1948)

**Problem.** Early electronic computers were set up for a task by plugging cables and
setting switches. A new task meant rewiring the machine.

**Idea.** Keep the instructions in the same memory as the data. John von Neumann's
*First Draft of a Report on the EDVAC* (30 June 1945) describes one large internal
memory for both. On 21 June 1948, the Manchester "Baby" became the first machine to run
a program stored in its own electronic memory.

**Price.** One CPU, one instruction at a time. When the program waits for a slow device,
the whole machine waits.

**Today.** Every core on a Versal is still this machine. In IP-core terms
([A1](a1-what-a-cpu-is.md)) it's a state machine whose next action comes from a RAM.
You built one in [C1](../tutorials/c1-a-cpu-in-vhdl.md): `firmware.hex` is the stored
program.

## 3. Interrupts (1953–1954)

**Problem.** A program that waits for a device has to *poll*: read a status bit, again
and again. It's the busy-wait loop you'd never write in VHDL, because the hardware can
simply raise a signal.

**Idea.** Exactly that: the device raises a signal, the CPU stops what it's doing, runs
a handler and then continues. The UNIVAC 1103 (1953) is often named as the first
computer with interrupts; Mark Smotherman's history of interrupts gives the first I/O
interrupts to the NBS DYSEAC (1954).

**Price.** Now there is concurrency inside one CPU: the handler can run between any two
instructions of your program and must leave everything as it found it. And every program
had to bring its own device and interrupt code.

**Today.** Your IP's `irq` pin, the GIC, the driver's handler: chapter
[A3](a3-interrupts.md). In [C3](../tutorials/c3-neorv32.md), step 4, you watched a timer
interrupt hit a loop 9 times without the loop noticing, and then drove the CPU into an
interrupt storm.

## 4. The operating system (1956–1991)

**Problem.** Every program brought its own code to load programs, drive devices and
handle interrupts, and the expensive machine sat idle while the next job was set up by
hand.

**Idea.** One program that stays in memory and manages the machine for all others. The
GM-NAA I/O system for the IBM 704 at General Motors (1956), a batch monitor, is often
called the first operating system. Unix (Bell Labs, from 1969) and Linux (announced by
Linus Torvalds in August 1991) are its descendants on your board.

**Price.** Programs now share one machine. Without protection, one faulty program
overwrites the others, or the operating system itself.

**Today.** Linux in dom0 and in guests: chapter [A6](a6-what-an-operating-system-does.md).

## 5. Privilege levels and virtual memory (1962)

**Problem.** Sharing needs protection, and programs grow larger than the memory.

**Idea.** Two mechanisms, usually together. *Privilege levels*: only the OS may execute
certain instructions and touch certain registers. *Virtual memory*: every address a
program uses is translated by hardware, so each program sees its own address space, and
pages that don't fit can live on a slower store. The Atlas computer (University of
Manchester and Ferranti, 1962) introduced virtual memory; its designers called it the
"one-level store".

**Price.** Every memory access now needs a translation, which needs more memory accesses
(page tables), and memory is already slower than the CPU. Hardware adds a translation
cache, the TLB, to keep this affordable.

**Today.** EL0–EL3 on the Versal APU ([A4](a4-privilege-levels-and-exceptions.md)), the
MMU and page tables ([A5](a5-virtual-memory-and-the-mmu.md)). In
[C3](../tutorials/c3-neorv32.md) you met the RISC-V version of the trap into a higher
privilege level: `mcause`, `mepc`, `mtvec`.

## 6. Cache (1965–1969)

**Problem.** Logic got faster much more quickly than memory. A CPU that waits for main
memory on every access runs at the speed of the memory. (In 1995, Wulf and McKee gave
the problem its lasting name: the *memory wall*.)

**Idea.** Keep a small, fast copy of the memory you used recently, because programs
tend to use the same data and nearby addresses again. Maurice Wilkes described it in
1965 as a "slave memory". The IBM System/360 Model 85 (announced 1968) was the first
machine in the System/360 family to have one, and is generally regarded as the first
commercial computer with a cache. In your designs, it's the BRAM buffer you put in front
of DDR, plus the logic that decides what to keep.

**Price.** Two new problems. A copy can disagree with the original, for example when a
DMA engine or another core writes the memory: that's *coherency*. And the time an access
takes now depends on what happened before, which makes worst-case timing hard to
predict.

**Today.** Each Versal A72 core has its own L1 cache, and the two share a 1 MB L2. For
code that must meet hard deadlines, the R5F cores in the RPU have tightly coupled
memories (TCM) instead: no cache, so the timing doesn't depend on history.

## 7. Microcontroller and bare metal (1971–1974)

**Problem.** Integrated circuits made it possible to put a computer *inside* a product:
a calculator, a washing machine. A computer room doesn't fit there, and neither does an
operating system.

**Idea.** The whole CPU on one chip (Intel 4004, 1971, the first commercial
microprocessor), then CPU, memory and I/O on one chip: the microcontroller (TI TMS1000,
announced 1974, based on TI's 1971 TMS1802 calculator chip). The software runs **bare
metal**: no operating system, just your program, usually one endless loop:

```c
int main(void)
{
    init_hardware();
    while (1) {              /* the "super-loop" */
        read_sensors();
        control_motor();
        update_display();
    }
}
```

**Price.** Every job waits for every other job. If `update_display()` takes 5 ms, the
motor control waits 5 ms, every time. More jobs with their own deadlines don't fit into
one loop.

**Today.** All three labs C1–C3 are bare metal. On Versal, bare metal runs on the RPU,
or on a soft core in the PL.

## 8. The real-time operating system (1980s)

**Problem.** Several jobs with different deadlines on one small CPU: the motor every
100 µs, the display every 20 ms, the network whenever a packet arrives.

**Idea.** Split the program into *tasks* with priorities. A small kernel, driven by a
timer interrupt, always runs the most urgent task that is ready, and interrupts a less
urgent one when needed. Unlike a desktop OS, an RTOS is built so that you can calculate
the worst-case response time. VRTX by Hunter & Ready (early 1980s) was the first
commercially available RTOS; FreeRTOS, started by Richard Barry around 2003, is the one
you'll most likely meet today.

**Price.** More code, and new kinds of bugs: tasks that share data need locks, and a
low-priority task holding a lock can block a high-priority one.

**Today.** The RPU of a Versal typically runs an RTOS or bare-metal code. The heartbeat
of every RTOS is the timer interrupt you programmed in [C3](../tutorials/c3-neorv32.md).

## 9. Boot loader and device tree (1994–2011)

**Problem.** One operating-system kernel should run on thousands of different boards.
But the kernel needs to know what is on the board: how much memory, which UART at which
address, which interrupt number. For years, Linux on Arm had C code for every board in
the kernel; in March 2011 Linus Torvalds complained about the "endless amounts of new
pointless platform code".

**Idea.** Two pieces. A **boot loader** prepares the board and loads the kernel.
PPCBoot (2000) was renamed Das U-Boot, "the Universal Boot Loader", in 2002. And the
board is described as **data**, not code: a **device tree**, an idea from Open Firmware
(IEEE 1275-1994). Linux on PowerPC adopted the flattened form in 2005, and Linux on Arm
from 2011.

**Price.** The chain of boot stages grows: BootROM, platform firmware, TF-A, U-Boot,
hypervisor, kernel. Each stage must trust the one before it, so secure boot has to
protect every link.

**Today.** The boot chain in [A6](a6-what-an-operating-system-does.md) and in
[Tutorial 1](../tutorials/t1-first-boot.md); the device tree in
[A2](a2-how-software-reaches-hardware.md). Your PL design reaches Linux through a
device-tree node.

## 10. Multicore (2001–2005)

**Problem.** For decades, every new chip generation brought a higher clock frequency,
and software got faster without any change. In the mid-2000s this stopped: higher
frequencies made the chips too hot. Herb Sutter's article *The Free Lunch Is Over*
(2005) described the consequence: chip makers were "turning en masse to hyperthreading
and multicore architectures".

**Idea.** Use the extra transistors for more cores instead of faster ones. IBM's POWER4
(2001) put two processor cores on one chip, "an industry first" in IBM's words.

**Price.** Software only gets faster if it is written in parallel. Cores that share
memory must keep their caches coherent, and code that shares data needs locks, which
bring races and deadlocks. And often a system has more cores than one software stack
needs.

**Today.** The two A72 cores of the Versal APU run Linux in SMP mode (symmetric
multiprocessing: one OS on all cores). Hardware keeps their L1 caches coherent.

## 11. The hypervisor (1967, again 2003–2011)

**Problem.** Several complete systems should share one machine, each believing it has
the machine to itself: for consolidation, for isolation, or to run a Linux next to a
safety-critical RTOS.

**Idea.** One more privilege level, below the operating systems: the **hypervisor**. It
gives each guest OS a virtual machine. IBM did it first in the 1960s (CP-40, in
production from January 1967; VM/370 in 1972). In 1974, Popek and Goldberg wrote down
the formal requirements a CPU must meet to be virtualized efficiently. Decades later,
Xen (2003) brought virtualization to commodity hardware by having the guest operating
systems cooperate with the hypervisor. Then the CPUs gained hardware support: Intel
VT-x in 2005, and on Arm the Cortex-A15 (announced 2010) and the 64-bit Armv8-A
architecture (2011) with exception level EL2 for the hypervisor.

**Price.** Two-stage address translation, virtual devices, and overhead on every exit
to the hypervisor.

**Today.** This whole repository: Xen at EL2 on the Versal APU, dom0 and guests at EL1,
two-stage translation in [A5](a5-virtual-memory-and-the-mmu.md).

## 12. Soft cores and heterogeneous SoCs (2000–2018)

**Problem.** One kind of core can't do every job well: a big core is wasteful for a
control loop, a small one too slow for Linux, and no CPU matches fixed hardware for
streaming signal processing. But fixed hardware can't be changed after the chip is
made.

**Idea.** Combine them. Processors built from FPGA logic, *soft cores*, like Altera's
Nios (September 2000) and Xilinx's MicroBlaze (April 2001). Then hard processors next to
the FPGA fabric on one chip: Xilinx Zynq-7000 (announced 2011) with Arm Cortex-A9 cores.
Then many kinds of engines on one device: Xilinx unveiled Versal in October 2018 with
Arm cores, programmable logic and AI Engines.

**Price.** Partitioning: which job runs on which engine, how the parts share data and
interrupts, and which toolchain builds what.

**Today.** Versal itself. In [C1](../tutorials/c1-a-cpu-in-vhdl.md)–[C3](../tutorials/c3-neorv32.md)
you ran soft cores in simulation and gave one a custom instruction.

## 13. Three moves that keep coming back

Look at the solutions again: most of them are one of three moves, and each move has a
typical price.

| Move | Examples | Typical price |
|---|---|---|
| **Add a level of indirection**: don't use the thing directly, look it up | stored program, virtual memory, device tree, hypervisor, RTOS scheduler | time for the lookup; one more layer to understand and to trust |
| **Keep a copy close by** | cache, TLB, TCM, the register file itself | copies that can disagree (coherency); timing that depends on history |
| **Do more in parallel** | interrupts (two flows on one CPU), multicore, accelerators, AI Engines | coordination: locks, races, partitioning |

You use the same three moves in hardware design: an address decoder (indirection), a
FIFO or BRAM buffer (a copy close by), parallel processing paths (parallelism). The
prices are the same too.

## 14. All of it on one chip

![Where the concepts live on one Versal device](../../img/en/h0-versal-map.drawio.svg)

A Versal device contains most of the chain:

- The **PMC** runs the BootROM, which loads the platform loader and manager (PLM). The
  PLM loads the rest, including your PL bitstream. That's the stored program and the
  start of the boot chain.
- The **APU** (two Cortex-A72 cores) has caches, an MMU with two-stage translation and
  all four exception levels. It runs the stack this repository is about: TF-A at EL3, Xen
  at EL2, Linux at EL1.
- The **RPU** (two Cortex-R5F cores, separate or in lock-step) has TCM for deterministic
  timing. That's where bare-metal code and an RTOS belong.
- The **PL** holds your IP cores with their register banks and `irq` pins, and soft
  cores if you need them.
- The **AI Engines** are an array of VLIW vector processors: the heterogeneous end of
  the chain.

## 15. Where to go next

| Concept | Read | Try it |
|---|---|---|
| stored program, single core | [A1](a1-what-a-cpu-is.md) | [C1](../tutorials/c1-a-cpu-in-vhdl.md): a C program on a CPU in VHDL |
| memory-mapped I/O, device tree | [A2](a2-how-software-reaches-hardware.md) | [Tutorial 1](../tutorials/t1-first-boot.md): one store instruction prints a character |
| interrupts | [A3](a3-interrupts.md) | [C3](../tutorials/c3-neorv32.md), step 4: timer interrupt and interrupt storm |
| exceptions, privilege levels | [A4](a4-privilege-levels-and-exceptions.md) | [C3](../tutorials/c3-neorv32.md), step 3: an illegal instruction, emulated |
| virtual memory, MMU | [A5](a5-virtual-memory-and-the-mmu.md) | [Tutorial 1](../tutorials/t1-first-boot.md): what the hypervisor hides |
| operating system, boot chain | [A6](a6-what-an-operating-system-does.md) | [Tutorial 1](../tutorials/t1-first-boot.md): booting Xen and dom0 |
| soft cores, custom instructions | | [C2](../tutorials/c2-a-custom-instruction.md), [C3](../tutorials/c3-neorv32.md), step 6 |
| bare metal, RTOS, priorities | §7, §8 above | [H2](../tutorials/h2-baremetal-rtos.md): one job as super-loop, with interrupts and with FreeRTOS, measured in cycles |
| cache, locality, coherency | §6 above | [H1](../tutorials/h1-cache.md): a data cache in front of a slow memory, and stale data next to a DMA device |
| multicore, atomics, coherency between cores | §10 above | [H3](../tutorials/h3-multicore.md): two NEORV32 cores, a shared counter, and a value handed from one core to the other |
| hypervisor, trap-and-emulate, paravirtualization | §11 above | [H4](../tutorials/h4-hypervisor.md): a hypervisor of 300 lines on NEORV32, two guests, and what each exit costs |

## Check your understanding

<details>
<summary>1. A sensor IP raises its irq pin when new data is ready. Which two earlier solutions does the driver depend on, and what problem did each solve?</summary>

Interrupts (§3): without them, the CPU would have to poll the sensor's status bit and
waste its time. Memory-mapped I/O, with the address the device tree gives (§9): it lets
the same driver find the sensor's registers on any board, without board-specific code.
</details>

<details>
<summary>2. Why does the Versal RPU have TCM, when the APU has caches?</summary>

A cache makes the average access fast, but its timing depends on what happened before
(§6), so the worst case is hard to calculate. Real-time code (§8) needs a worst case it
can rely on. TCM is always fast, with no history, so the timing is deterministic.
</details>

<details>
<summary>3. Which of the three moves (§13) is a hypervisor, and what is its typical price on Versal?</summary>

A level of indirection: the guest's "physical" addresses and devices are looked up and
translated by Xen and the stage-2 MMU. The price is the time for the second translation
stage and for every exit to the hypervisor, plus one more layer to trust.
</details>

<details>
<summary>4. The super-loop in §7 misses its motor deadline when the display update is slow. Name two solutions from the chain.</summary>

Move the motor control into a timer interrupt handler (§3), so it runs on time and the
loop does the rest. Or use an RTOS (§8) with a high-priority motor task. A third, very
FPGA answer: move the motor control into the PL as a hardware block (§12).
</details>

## Further reading (checked online on 2026-12-09)

- **Hennessy & Patterson, *Computer Architecture: A Quantitative Approach***, 6th
  edition (Elsevier, 2017). Caches, multicore and the end of rising clock rates, with
  numbers: <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1>
- **Computer History Museum, Timeline of Computer History**:
  <https://www.computerhistory.org/timeline/>
- **Mark Smotherman, "Interrupts"**: an annotated history of interrupts and exceptions:
  <https://mark.people.clemson.edu/interrupts.html>
- **Herb Sutter, "The Free Lunch Is Over"** (Dr. Dobb's Journal, March 2005):
  <http://www.gotw.ca/publications/concurrency-ddj.htm>
- **Popek & Goldberg, "Formal Requirements for Virtualizable Third Generation
  Architectures"**, Communications of the ACM 17(7), July 1974:
  <https://course.ece.cmu.edu/~ece845/docs/p412-popek.pdf>
- **OSTEP**, *Operating Systems: Three Easy Pieces*, for the operating-system side of
  the chain: <https://pages.cs.wisc.edu/~remzi/OSTEP/>

Every date and "first" in this chapter is listed with its source in
[references.md](../references.md), section "Part H".
