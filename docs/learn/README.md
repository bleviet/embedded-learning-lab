# Learning path: from IP cores to Xen on Versal

**Deutsch:** [README.de.md](README.de.md)

The subject of this repository is the Xen hypervisor on Arm/Versal, with embedded Linux
as dom0 and guests. This learning path teaches it to someone who designs IP cores in
VHDL but hasn't worked on the processor side yet. It starts at "what does a CPU do?" and
builds up, one mechanism at a time, to the point where Xen makes sense as one more
program that uses those mechanisms.

It follows the [Diátaxis](https://diataxis.fr/) framework: four kinds of documents
for four different needs.

| | **Learning** (study) | **Working** (on the job) |
|---|---|---|
| **Doing** (practical) | **Tutorials**: guided lessons with a guaranteed result | **How-to guides**: recipes for a specific task *(batch 3)* |
| **Thinking** (theoretical) | **Explanation**: why things are the way they are | **Reference**: facts to look up *(batch 3)* |

## Suggested order

Read **one explanation chapter, then try what it describes in the lab**. Tutorial 1
works best after A1–A3, but you can do it first if you'd rather see the system running
before you study it.

### Part H · How we got here (explanation and labs)

Start here if you want the big picture first: which problem each concept solved, and
what it cost.

| # | Chapter | You will understand | Diagrams |
|---|---|---|---|
| H0 | [How we got here: the problems behind the concepts](en/explanation/h0-how-we-got-here.md) | stored program, interrupts, OS, virtual memory, cache, bare metal, RTOS, boot loader and device tree, multicore, hypervisor, heterogeneous SoCs: each as problem → solution → price, from 1945 to Versal | the chain of problems and solutions (animated), the concepts on one Versal device |
| H1 | [The cache: a copy close by](en/tutorials/h1-cache.md) (tutorial, lab) | NEORV32's data cache in front of a slow memory you write in VHDL: uncached, cold and warm (56 → 21 → 15 cycles per load), spatial locality and when the cache loses, the working-set cliff and conflict misses, stale data next to a DMA device and how clean/invalidate fix it | the lab testbench, an address lookup (tag, index, offset) |
| H2 | [Bare metal vs. RTOS: who decides what runs next](en/tutorials/h2-baremetal-rtos.md) (tutorial, lab) | one job (a fast event with a deadline, a slow event, background work) in four designs: super-loop, interrupts, foreground/background, FreeRTOS; measured by the testbench in cycles. The RTOS's price (about 1300 cycles per wake-up, traced), the handler/task split, preemption with a background job you can't split, rate-monotonic priorities | the same events in four designs (timeline), one event's path through FreeRTOS |
| H3 | [Multicore: two cores, one memory](en/tutorials/h3-multicore.md) (tutorial, lab) | NEORV32 with two cores in GHDL: the speedup and why a shared bus caps it (Amdahl), a shared counter that loses half its updates, atomics and an lr/sc spinlock, handing a value between cores whose caches are not coherent (fences on both sides: release and acquire), two counters in one cache block (false sharing) | the dual-core lab setup, message passing in four variants, one block written back by two cores |
| H4 | [The hypervisor: two guests on one CPU](en/tutorials/h4-hypervisor.md) (tutorial, lab) | a hypervisor of about 300 lines on NEORV32 (machine mode, user mode, PMP) in GHDL: the world switch and what one exit costs (659 cycles for a null hypercall), time slices, isolation with and without the hardware check, a device by trap-and-emulate or by hypercall (paravirtualization), real and virtual time; each part mapped onto Xen on Arm | the lab (privilege levels, PMP, exits), the cost of an exit and of a character four ways, the monitor next to Xen on Arm |

### Part A · Processor fundamentals (explanation)

| # | Chapter | You will understand | Diagrams |
|---|---|---|---|
| A1 | [What a CPU is](en/explanation/a1-what-a-cpu-is.md) | the CPU as a generic state machine; instructions, registers, PC; the software "synthesis flow" | block diagram, **fetch-decode-execute animation** |
| A2 | [How software reaches hardware](en/explanation/a2-how-software-reaches-hardware.md) | the address map, memory-mapped I/O, your register bank from the software side, the device tree | address map, store path (software ↔ VHDL) |
| A3 | [Interrupts](en/explanation/a3-interrupts.md) | from your IP's `irq` pin through the GIC to the driver's handler | interrupt path, **timing-diagram animation** |
| A4 | [Privilege levels and exceptions](en/explanation/a4-privilege-levels-and-exceptions.md) | EL0–EL3, the exception mechanism, system calls and hypercalls | exception levels, **trap-path animation** |
| A5 | [Virtual memory and the MMU](en/explanation/a5-virtual-memory-and-the-mmu.md) | pages, page tables, TLB, and **two-stage translation**, the core of Xen's isolation | one- and two-stage translation |
| A6 | [What an operating system does](en/explanation/a6-what-an-operating-system-does.md) | kernel, drivers, processes, root filesystem; the boot chain | software stack, boot chain (lab vs. Versal) |

### Tutorials

| # | Tutorial | Result |
|---|---|---|
| T1 | [Your first boot](en/tutorials/t1-first-boot.md) | a bare-metal program prints via one store instruction; you boot Xen + dom0 and find what the hypervisor hides |

### Part C · Building a CPU (tutorials)

How a processor like a soft core is made in VHDL, simulated, and fed by a standard compiler.
Needs GHDL, a RISC-V GCC and GTKWave, not the Xen lab. Best after A1.

| # | Tutorial | Result | Diagrams |
|---|---|---|---|
| C1 | [Run C code on a CPU written in VHDL](en/tutorials/c1-a-cpu-in-vhdl.md) | a C program, compiled with an ordinary RISC-V GCC, runs on **arves** (RV32I in VHDL) in GHDL; you follow it cycle by cycle in a trace and a waveform, and hit the CPU's limits | data path of the core, the flow from C to `firmware.hex` |
| C2 | [Add your own instruction to a CPU](en/tutorials/c2-a-custom-instruction.md) | you design `popc` in the custom-0 opcode space, call it from C with `.insn` (no GCC change), implement it in the VHDL and count bits 14× faster; then compare it with the standard `cpop` | the hardware/software contract, instruction encodings |
| C3 | [A real RISC-V microcontroller in VHDL: NEORV32](en/tutorials/c3-neorv32.md) | **NEORV32** in your own testbench: UART output, CPI from its counters, C2's `popc` as an illegal-instruction exception emulated in a trap handler, a timer interrupt up to an interrupt storm, then `popc` in its Custom Functions Unit (71× faster than emulation) | the SoC in the testbench, the trap path with cycle numbers |

### Coming next

- **Part B · Xen** (explanation): what a hypervisor does on Arm · the boot chain with
  ImageBuilder · device trees under Xen · dom0, domU, dom0less · PV drivers, xenstore,
  event channels, grant tables · the lab's build system · QEMU vs. real Versal.
- **Tutorials 2–4**: start and stop a guest · dom0less boot · make your first change.
- **How-to guides** and **reference** pages.

All external sources are listed, with how each was checked, in
[en/references.md](en/references.md).

## Glossary in IP-core language

| Term | Meaning | Closest thing in your world |
|---|---|---|
| **CPU core** | executes instructions read from memory, one after the other | an FSM whose next action comes from a RAM |
| **instruction** | one 32-bit word that encodes an operation | a command word your IP decodes |
| **register** (CPU) | tiny storage inside the core (`x0`–`x30`) | a multi-port register file |
| **program counter (PC)** | address of the next instruction | a read pointer into the instruction RAM |
| **address map** | which address range belongs to which memory or device | the address decoder, one level above your register decode |
| **MMIO** | controlling a device with ordinary loads and stores | software writing your register bank |
| **device tree** | a text description of the board's devices, read by software at boot | a machine-readable address/IRQ map of your block design |
| **driver** | the kernel code that knows one kind of device | the software half of your IP |
| **interrupt** | a wire that forces the CPU to run a handler | your IP's `irq` output, taken all the way to software |
| **GIC** | Arm's interrupt controller | a big configurable interrupt aggregator IP |
| **exception** | the CPU's hardware jump to a handler (interrupt, fault, system call) | a fixed "save state and jump" FSM inside the core |
| **exception level (EL0–EL3)** | the CPU's privilege level | a "privileged" bit (like AXI `AxPROT[0]`), with four values |
| **MMU** | translates virtual to physical addresses, page by page | a lookup table in RAM, with a CAM (the TLB) as its cache |
| **stage 2** | the second translation, controlled by the hypervisor | an address filter that the guest can't see or bypass |
| **kernel** | the operating system's core, at EL1 | — |
| **user space** | programs at EL0 | — |
| **bootloader** (U-Boot) | loads the next program into RAM and starts it | the PLM loading your PDI, one level up |
| **cross-compiler** | runs on x86, produces Arm code | Vivado on your PC producing an FPGA bitstream |
| **image** (`Image`, `xen`) | a binary ready to be loaded into RAM and executed | a bitstream |
| **QEMU** | a program that emulates a whole board | a testbench with behavioural models |
| **hypervisor** (Xen) | software at EL2 that runs several operating systems side by side | — |
| **domain** (dom0, domU) | one virtual machine under Xen | — |

## How the material is made

- **Diagrams** are draw.io SVGs with the diagram embedded. Open any `*.drawio.svg` in
  draw.io to edit it. They are generated in both languages by
  [`tools/diagrams.py`](tools/diagrams.py) (needs draw.io Desktop).
- **Animations** (`anim-*.svg`) are plain SVG with SMIL animation. They play in any
  browser, in VS Code's Markdown preview and on GitHub. Made by
  [`tools/animations.py`](tools/animations.py).
- The **website** is built from these Markdown files by [`tools/site.py`](tools/site.py):
  `make site` writes it to `work/site/`, `make site-serve` also serves it and rebuilds
  when a file changes. The Markdown stays the only source. The site adds progress
  tracking, step checklists, self-check cards (from the "Check your understanding"
  questions), glossary pop-ups and flashcards (from the table above), a player for the
  animations, a zoomable diagram viewer and search.
- **Console output** in the chapters is real output from this lab, captured on
  2026-12-08.
- The **bare-metal example** is in [`examples/bare-metal-uart/`](examples/bare-metal-uart/).
- **Lab C1** (testbench, firmware, Makefile) is in [`examples/c1-arves/`](examples/c1-arves/);
  `make lab-c1` in the repository folder runs it. **Lab C2** is in
  [`examples/c2-custom-instruction/`](examples/c2-custom-instruction/). Both share
  [`examples/arves.mk`](examples/arves.mk).
