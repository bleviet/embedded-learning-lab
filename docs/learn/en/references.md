# References and how they were checked

Every external link in this learning path was checked on **2026-12-08**. Two methods
were used:

- **fetched**: the page was downloaded and its title and content were confirmed.
- **indexed**: the Arm documentation site renders its content with JavaScript and
  returns the same empty page shell for any document number, even a non-existent one.
  So these documents were confirmed through a web search instead: the search index
  lists each document under exactly this number and title, with its current version.
  The links open normally in a browser.

If a link stops working, the document title and number are enough to find it again.

## Documentation framework

| Reference | Used in | Check |
|---|---|---|
| **Diátaxis**, a systematic approach to technical documentation (tutorials, how-to guides, reference, explanation). <https://diataxis.fr/> | start page | fetched |

## Books and courses (free online)

| Reference | Used in | Check |
|---|---|---|
| **Nand to Tetris** / *The Elements of Computing Systems*. Builds a computer from gates to CPU to assembler. <https://www.nand2tetris.org/> | A1 | fetched |
| **Operating Systems: Three Easy Pieces (OSTEP)**, R. & A. Arpaci-Dusseau, v1.10. Chapters 4 Processes, 5 Process API, 6 Direct Execution, 13 Address Spaces, 15 Address Translation, 18 Introduction to Paging, 19 TLBs, 36 I/O Devices. <https://pages.cs.wisc.edu/~remzi/OSTEP/> | A1, A3, A4, A5, A6 | fetched (chapter list confirmed) |
| **Bootlin: Embedded Linux training**. Course page with free slides and labs. <https://bootlin.com/training/embedded-linux/> | A6 | fetched; slides link on the page: <https://bootlin.com/doc/training/embedded-linux/embedded-linux-slides.pdf> (link seen, PDF not downloaded) |

## Arm architecture

| Reference | Used in | Check |
|---|---|---|
| **Learn the architecture – A64 Instruction Set Architecture**, document 102374. <https://developer.arm.com/documentation/102374/latest/> | A1 | indexed (version 1.3) |
| **Learn the architecture – Arm Generic Interrupt Controller v3 and v4, Overview**, document 198123. <https://developer.arm.com/documentation/198123/latest/> | A3 | indexed (version 3.2) |
| **Learn the architecture – AArch64 Exception Model**, document 102412. <https://developer.arm.com/documentation/102412/latest/> | A4 | indexed (version 1.3) |
| **Learn the architecture – AArch64 Virtualization**, document 102142. <https://developer.arm.com/documentation/102142/latest/> | A4, A5 | indexed |
| **Learn the architecture – AArch64 memory management**, document 101811. <https://developer.arm.com/documentation/101811/latest/> | A5 | indexed (version 1.4) |
| **Arm PrimeCell UART (PL011) Technical Reference Manual**, DDI 0183. <https://developer.arm.com/documentation/ddi0183/latest/> | A2 | indexed |

## Linux, Xen, U-Boot, QEMU, device tree

| Reference | Used in | Check |
|---|---|---|
| **QEMU: 'virt' generic virtual platform** <https://www.qemu.org/docs/master/system/arm/virt.html> | A2 | fetched |
| **Linux and the Devicetree** <https://www.kernel.org/doc/html/latest/devicetree/usage-model.html> | A2 | fetched |
| **Devicetree Specification** (release index, v0.4) <https://www.devicetree.org/specifications/> | A2 | fetched |
| **The /proc Filesystem** (incl. `/proc/interrupts`, `iomem`) <https://www.kernel.org/doc/html/latest/filesystems/proc.html> | A2, A3 | fetched |
| **Linux generic IRQ handling** <https://www.kernel.org/doc/html/latest/core-api/genericirq.html> | A3 | fetched |
| **Booting AArch64 Linux** <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html> | A4, A6 | fetched |
| **The kernel's command-line parameters** <https://docs.kernel.org/admin-guide/kernel-parameters.html> | A6 | fetched |
| **Xen: dom0less** <https://xenbits.xen.org/docs/unstable/features/dom0less.html> | (part B) | fetched |
| **Xen Hypervisor Command Line Options** (incl. `dtuart`, `dom0_mem`, `vwfi`) <https://xenbits.xen.org/docs/unstable/misc/xen-command-line.html> | A4 | fetched |
| **The U-Boot Documentation** <https://docs.u-boot.org/en/latest/> | A6 | fetched |
| **GNU assembler manual** (`as`, AArch64 section) <https://sourceware.org/binutils/docs/as/> | A1 | fetched |

## AMD Versal

| Reference | Used in | Check |
|---|---|---|
| **AMD Adaptive Computing wiki: Xen Hypervisor** (Zynq UltraScale+ and Versal, dom0less, cache colouring) <https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842530/Xen+Hypervisor> | A5 | fetched (readable without login) |
| **Versal Adaptive SoC Technical Reference Manual (AM011)** <https://docs.amd.com/r/en-US/am011-versal-acap-trm> | A6 | fetched (revision 2.0) |

## Part H · How we got here (checked on 2026-12-09)

| Claim in H0 | Source | Check |
|---|---|---|
| EDVAC *First Draft*, 30 June 1945: one internal memory for instructions and data | Computer History Museum, This Day in History <https://www.computerhistory.org/tdih/june/30/> | fetched |
| Manchester Baby, first stored-program run on 21 June 1948 | University of Manchester <https://www.cs.manchester.ac.uk/about-us/history/baby/> | fetched ("made its first successful run of a program on 21 June 1948") |
| UNIVAC 1103 (1953) often named first with interrupts; first I/O interrupts: NBS DYSEAC (1954) | Mark Smotherman, Interrupts <https://mark.people.clemson.edu/interrupts.html> | fetched (both statements on the page) |
| GM-NAA I/O for the IBM 704, production 1956, "the first such system" | Robert L. Patrick, Operating Systems at Conception (CHM Software Preservation) <https://softwarepreservation.computerhistory.org/os/gm.html> | fetched |
| Unix born in 1969 at Bell Labs | Dennis Ritchie, The Evolution of the Unix Time-sharing System (mirror) <https://www.read.seas.harvard.edu/~kohler/class/aosref/ritchie84evolution.pdf> | fetched ("Unix was born in 1969") |
| Linux announced in August 1991 | Linus Torvalds, comp.os.minix <https://groups.google.com/g/comp.os.minix/c/dlNtH7RRrGA/m/SwRavCzVE7gJ> | fetched |
| Atlas (1957–1962) invented virtual memory | IEEE Milestone <https://ethw.org/Milestones:Atlas_Computer_and_the_Invention_of_Virtual_Memory,_1957-1962> | fetched |
| Wilkes 1965, first paper on cache ("slave memories") | Wilkes biography, Cambridge Computer Laboratory <https://www.cl.cam.ac.uk/archive/mvw1/short-biography.html>; IEEE Trans. EC-14(2), 1965, DOI 10.1109/PGEC.1965.264263 | fetched; citation via Crossref |
| System/360 Model 85 first in the System/360 series with cache; announced 1968 | University of Edinburgh <https://homepages.inf.ed.ac.uk/rni/comp-arch/Stores/cache.html>; "first commercial" and the year only on Wikipedia <https://en.wikipedia.org/wiki/IBM_System/360_Model_85>, hence "generally regarded" | fetched |
| Wulf & McKee, "Hitting the Memory Wall", 1995 | ACM SIGARCH CAN 23(1), DOI 10.1145/216585.216588; title confirmed at <https://www.complang.tuwien.ac.at/anton/memory-wall.html> | citation via Crossref; page fetched |
| Intel 4004, first commercially available microprocessor, 1971 | Computer History Museum <https://www.computerhistory.org/revolution/digital-logic/12/285> | fetched |
| TMS1000 MCU family announced 1974, based on the 1971 TMS1802 | Computer History Museum, Silicon Engine <https://www.computerhistory.org/siliconengine/general-purpose-microcontroller-family-is-announced/> | fetched |
| VRTX, "the first commercially available RTOS" (year: early 1980s, not dated on the page) | Siemens Embedded blog <https://blogs.sw.siemens.com/embedded-software/2018/01/04/james-f-ready-rip> | fetched |
| FreeRTOS started by Richard Barry around 2003 | FreeRTOS Kernel Book, ch. 1 <https://github.com/FreeRTOS/FreeRTOS-Kernel-Book/blob/main/ch01.md> | fetched |
| PPCBoot (2000) renamed "Das U-Boot" in 2002 | PPCBoot news on SourceForge <https://sourceforge.net/p/ppcboot/news> | fetched (2000-07-23 and 2002-10-31 entries) |
| Device tree from Open Firmware (IEEE 1275-1994); flattened device tree 2005 (PowerPC) | Linux kernel docs <https://docs.kernel.org/devicetree/usage-model.html>; Oracle OpenBoot <https://docs.oracle.com/cd/E19253-01/816-1177-10/overview.html> | fetched |
| Torvalds on "pointless platform code" (March 2011); ARM device tree support merged 2011 | LKML <https://lkml.iu.edu/hypermail/linux/kernel/1103.3/03692.html>; LWN <https://lwn.net/Articles/439314/>; LKML pull request <https://lkml.iu.edu/hypermail/linux/kernel/1105.3/01183.html> | fetched |
| IBM POWER4: two cores on one chip, "an industry first"; launched 2001 | IBM history <https://www.ibm.com/history/power> | fetched |
| Sutter, The Free Lunch Is Over (DDJ, March 2005): "turning en masse to hyperthreading and multicore" | <http://www.gotw.ca/publications/concurrency-ddj.htm> | fetched |
| End of rising clock rates: "the failure of Dennard scaling" | IEEE Spectrum (Hennessy) <https://spectrum.ieee.org/power-problems-might-drive-chip-specialization> | fetched (no year on the page; the chapter says "mid-2000s") |
| CP-40 in production January 1967; VM/370 announced 2 August 1972 | Melinda Varian, VM and the VM Community <https://www.leeandmelindavarian.com/Melinda/neuvm.pdf> | fetched |
| Popek & Goldberg, CACM 17(7), July 1974 | <https://course.ece.cmu.edu/~ece845/docs/p412-popek.pdf> | fetched |
| Xen and the Art of Virtualization, 2003 | <https://www.cl.cam.ac.uk/research/srg/netos/papers/2003-xensosp.pdf> | fetched |
| Intel VT-x, November 2005 | Intel press release <https://www.intel.com/pressroom/archive/releases/2005/20051114comp.htm> | fetched |
| Cortex-A15 announced September 2010 with hardware virtualization support; ARMv8 announced October 2011 | <https://phys.org/news/2010-09-arm-unveils-cortex-a15-mpcore-processor.html>; <https://www.computerworld.com/article/1536136/arm-goes-64-bit-with-new-armv8-chip-architecture.html>; EL2 for virtualization: <https://docs.kernel.org/arch/arm64/booting.html> | fetched |
| Nios introduced September 2000; MicroBlaze unveiled April 2001 | Design & Reuse <https://www.design-reuse.com/news/785/altera-taps-into-linux-ethernet-markets-niostm-embedded-processor-core.html>, <https://www.design-reuse.com/news/811/xilinx-kindles-microblaze-combat-altera-nios.html> | fetched |
| Zynq-7000 announced March 2011 (Cortex-A9 + programmable logic); Versal unveiled October 2018 | <https://www.design-reuse.com/news/25787/xilinx-extensible-processing-platform.html>; <https://www.edge-ai-vision.com/2018/10/xilinx-unveils-versal-the-first-in-a-new-category-of-platforms-delivering-rapid-innovation-with-software-programmability-and-scalable-ai-inference/> | fetched |
| Versal APU: two A72 cores (v8-A), own L1 per core, 1 MB L2; RPU dual R5F, lock-step option, TCM for deterministic behaviour; PMC RCU runs BootROM, then the PLM | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Application-Processing-Unit>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/APU-MPCore-Functional-Units>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Real-time-Processing-Unit>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/PMC-Subsystem> | fetched |
| Versal AI Engine tiles with VLIW vector (SIMD) processors; virtualization on the APU with EL2 | <https://docs.amd.com/r/en-US/am011-versal-acap-trm/AI-Engine>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Virtualization> | fetched |
| Hennessy & Patterson, 6th edition | <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1> | fetched |
| CHM Timeline of Computer History | <https://www.computerhistory.org/timeline/> | fetched |

### H1 · The cache (checked on 2026-12-10)

| Claim in H1 | Source | Check |
|---|---|---|
| NEORV32 d-cache: direct-mapped, write-back, write-allocate; `CACHE_UC_BASE` and up bypass the cache; `fence w` writes back dirty blocks, `fence r` invalidates clean blocks | NEORV32 data sheet, Data Cache <https://stnolting.github.io/neorv32/#_data_cache_dcache>; source `rtl/core/neorv32_cache.vhd`, `neorv32_core_complex.vhd` (v1.13.9) | fetched; source read |
| XBUS (external bus) and HPM events `DCMISS`, `WAIT_LSU` | <https://stnolting.github.io/neorv32/#_processor_external_bus_interface_xbus>, <https://stnolting.github.io/neorv32/#_zihpm_isa_extension>; `sw/lib/include/neorv32_csr.h` | fetched; source read |
| All cycle, miss and bus numbers | the lab itself, `docs/learn/examples/h1-cache` | run on 2026-12-10 |
| AMAT = hit time + miss rate × miss penalty | Hennessy & Patterson, appendix B; quoted in CSU CS270 slides <https://www.cs.colostate.edu/~cs270/.Fall15/slides/Lecture25(MemoryHierarchy).pdf> | fetched (secondary) |
| Three Cs from Mark Hill's 1987 thesis; Hill & Smith, IEEE TC 38(12), Dec 1989 | thesis record <https://www2.eecs.berkeley.edu/Pubs/TechRpts/1987/5701.html>; paper <https://doi.org/10.1109/12.40842> | records found; thesis text not fetched |
| Wilkes, "Slave Memories and Dynamic Storage Allocation", IEEE Trans. EC-14(2), April 1965 | <https://www.cl.cam.ac.uk/teaching/2324/P56/files/wilkes1965cache.pdf> | fetched |
| Cortex-A72: 48 KB L1 I (3-way), 32 KB L1 D (2-way), 64-byte lines; `DC CVAC`, `DC IVAC` | Cortex-A72 TRM (100095) <https://documentation-service.arm.com/static/5e7b6c287158f500bd5bfb61> | fetched (PDF) |
| Versal APU: 48 KB I, 32 KB D per core, 1 MB L2 (first-generation devices) | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/APU-MPCore-Functional-Units> | fetched |
| Versal RPU: 32 KB I + 32 KB D cache, 128 KB TCM per core, 256 KB in lock-step | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Tightly-Coupled-Memories> | fetched |
| Cortex-R5: TCM ports "for low-latency and deterministic accesses" | Cortex-R5 TRM <https://documentation-service.arm.com/static/5f04288cdbdee951c1cd8969> | fetched (PDF) |
| RISC-V Zicbom: `cbo.clean`, `cbo.inval`, `cbo.flush`; ratified 2022 | CMO spec <https://docs.riscv.org/reference/isa/extensions/cmo/_attachments/cmobase.pdf> | fetched |
| Linux streaming DMA: `dma_sync_single_for_cpu()` / `_for_device()` on non-coherent systems | <https://docs.kernel.org/core-api/dma-api-howto.html> | fetched |
| Caches make WCET depend on execution history | Wilhelm et al., ACM TECS 7(3), 2008 <https://doi.org/10.1145/1347375.1347389> | fetched (author PDF) |

### H2 · Bare metal vs. RTOS (checked on 2026-12-10)

| Claim in H2 | Source | Check |
|---|---|---|
| All cycle, latency, background and size numbers; the FreeRTOS wake-up path | the lab itself, `docs/learn/examples/h2-baremetal-rtos`, and NEORV32's instruction trace | run on 2026-12-10 |
| FreeRTOS: fixed-priority preemptive scheduling, the highest-priority ready task runs; time slicing between equal priorities on the tick | <https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/01-Tasks-and-co-routines/04-Task-scheduling> | fetched (website source) |
| `vTaskNotifyGiveFromISR` sets `pxHigherPriorityTaskWoken`; `portYIELD_FROM_ISR` returns directly to the woken task | <https://www.freertos.org/Documentation/02-Kernel/04-API-references/05-Direct-to-task-notifications/02-vTaskNotifyGiveFromISR> | fetched (website source) |
| FreeRTOS kernel under the MIT license (since V10, November 2017) | <https://aws.amazon.com/blogs/opensource/announcing-freertos-kernel-v10/> | fetched |
| RISC-V port: `portYIELD_FROM_ISR` calls `vTaskSwitchContext`; non-timer interrupts go to `freertos_risc_v_application_interrupt_handler` | FreeRTOS-Kernel `c47de1b`, `portable/GCC/RISC-V/portmacro.h`, `portASM.S` <https://github.com/FreeRTOS/FreeRTOS-Kernel> | source read |
| NEORV32's FreeRTOS example: kernel as git submodule, application interrupt/exception hooks | <https://github.com/stnolting/neorv32/blob/v1.13.9/sw/example/freeRTOS/README.md> | fetched |
| "Foreground/background systems or super-loops"; ISRs = foreground | Micrium µC/OS-III docs <https://micrium.atlassian.net/wiki/spaces/osiiidoc/pages/131320/Foreground-Background+Systems> | fetched |
| Liu & Layland, J. ACM 20(1):46–61, January 1973: rate-monotonic priorities (shorter period → higher priority), optimal among fixed-priority assignments; utilisation bound for n tasks n(2<sup>1/n</sup> − 1) | <https://doi.org/10.1145/321738.321743> | record fetched; theorem wording from course notes (secondary) |
| Mars Pathfinder 1997: resets from priority inversion, fixed by enabling priority inheritance | Jones <https://www.cs.cornell.edu/courses/cs614/1999sp/papers/pathfinder.html>; Reeves <https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html> | fetched |
| AMD: FreeRTOS BSP in Vitis for APU and RPU, standalone libraries; not supported on Versal Prime/AI Edge Gen 2 | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/FreeRTOS-Software-Stack-for-Versal-Devices> | fetched |

### H3 · Multicore (checked on 2026-12-10)

| Claim in H3 | Source | Check |
|---|---|---|
| All speedups, cycle counts, counter values and results; `counter++` as `lw`/`addi`/`sw`, the `lr.w.aqrl`/`sc.w.rl` loop; dirty blocks written back in index order; the dual-core register stage (`cc_reg_en_c`) | the lab itself, `docs/learn/examples/h3-multicore`; `make dis`; `rtl/core/neorv32_cache.vhd` and `neorv32_top.vhd` at v1.13.9 | run on 2026-12-10; source read |
| NEORV32: SMP dual-core via `DUAL_CORE_EN`; "no cache snooping"; "For a full synchronization, use fence rw,rw."; round-robin arbiter for both core complexes; atomics bypass the D-cache (a modified line is written back and invalidated first); `fence w` / `fence r` / `fence rw` behaviour | <https://stnolting.github.io/neorv32/> (Dual-Core Configuration, Memory Coherence, Data Cache) | fetched (sentences confirmed) |
| Core 1 sleeps in crt0; `neorv32_smp_launch` writes the launch configuration into core 1's CLINT `MTIMECMP` and triggers its software interrupt | <https://stnolting.github.io/neorv32/#_dual_core_boot> | fetched |
| RISC-V: A extension = Zaamo + Zalrsc; `FENCE` orders I, O, R, W; RVWMO memory model | <https://docs.riscv.org/reference/isa/v20260120/unpriv/a-st-ext.html>, <https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html#fence> | fetched |
| Amdahl 1967, AFIPS SJCC, Vol. 30, pp. 483–485; the paper argues in words, the formula came later | <https://doi.org/10.1145/1465482.1465560>; IEEE SSCS News reprint <https://ieeexplore.ieee.org/document/4785615> | records fetched; "no formula" from secondary sources |
| Armv8-A is weakly ordered; DMB, LDAR/STLR order accesses | Arm, *Learn the architecture: Memory Systems, Ordering, and Barriers* <https://documentation-service.arm.com/static/62a304f231ea212bb662321d> | fetched (PDF) |
| Linux `smp_store_release()`, `smp_load_acquire()`; `____cacheline_aligned_in_smp` | <https://www.kernel.org/doc/Documentation/memory-barriers.txt>, <https://github.com/torvalds/linux/blob/master/include/linux/cache.h> | fetched |
| C11 `atomic_store_explicit` / `atomic_load_explicit` with release / acquire | <https://en.cppreference.com/w/c/atomic/atomic_store> | fetched |
| GCC `__sync` builtins are legacy (use `__atomic` in new code); `__sync_bool_compare_and_swap` becomes an `lr`/`sc` loop with the A extension | <https://gcc.gnu.org/onlinedocs/gcc/_005f_005fsync-Builtins.html>; the lab's disassembly | fetched; compiled |
| Papamarcos & Patel, ISCA 1984, pp. 348–354: the "Illinois" protocol, now known as MESI | <https://www.csl.cornell.edu/courses/ece5750/papamarcos.isca84.pdf> | fetched (scan) |
| Hennessy & Patterson, 6th ed., Morgan Kaufmann 2017, ch. 5 "Multiprocessors and Thread-Level Parallelism" | <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1> | fetched (publisher page); chapter content via course slides |
| Versal: APU dual Cortex-A72 with 1 MB L2; RPU dual Cortex-R5F, split or lock-step; RPU can snoop APU caches through the coherent interconnect, the APU cannot snoop the RPU caches | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/Components-Available-in-Versal-Devices>; AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/On-Chip-Memory> | fetched |

### H4 · The hypervisor (checked on 2026-12-10)

| Claim in H4 | Source | Check |
|---|---|---|
| All cycle counts, exits, results; the split of a null hypercall (in / monitor / out); the monitor's line count | the lab itself, `docs/learn/examples/h4-hypervisor` | run on 2026-12-10 |
| NEORV32: `RISCV_ISA_U`, PMP with 0..16 regions, TOR and NAPOT modes; `mcounteren` constrains user-mode counter access; mtval = instruction on illegal instruction, = address on load/store access faults; no hypervisor mode | <https://stnolting.github.io/neorv32/> (#_smpmp_isa_extension, CSR list) | fetched (sentences confirmed) |
| RISC-V: `cycle` read with `mcounteren.CY` clear → illegal-instruction exception; mtval contents; "If no PMP entry matches an S-mode or U-mode memory operation, but at least one PMP entry is implemented, the operation fails"; TOR matching; interrupts for higher-privilege modes always globally enabled | <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html> | fetched |
| RISC-V H extension, version 1.0: HS, VS, VU modes, VS-stage and G-stage translation; ratified with privileged release 20211203 | <https://docs.riscv.org/reference/isa/v20260120/priv/hypervisor.html>, <https://docs.riscv.org/reference/isa/v20260120/priv/priv-preface.html> | fetched |
| Popek & Goldberg, CACM, July 1974, p. 412 ff.: efficiency, resource control, equivalence; sensitive ⊆ privileged | <https://dl.acm.org/doi/10.1145/361011.361073> (403 to robots); quoted in <https://blog.acolyer.org/2016/02/19/formal-requirements-for-virtualizable-third-generation-architectures/> | secondary source |
| Robin & Irvine, USENIX Security 2000: "seventeen instructions violate Requirement 3" on the Pentium | <https://www.usenix.org/legacy/events/sec00/full_papers/robin/robin_html/index.html> | fetched |
| Barham et al., SOSP 2003: paravirtualization, hypercalls, asynchronous I/O rings, events; Linux port 2995 lines | <https://www.cl.cam.ac.uk/research/srg/netos/papers/2003-xensosp.pdf> | fetched |
| Adams & Agesen, ASPLOS 2006: x86 not classically virtualizable; VMware used binary translation | <https://pdos.csail.mit.edu/6.1810/2019/readings/adams06vmware.pdf> | fetched |
| Intel VT-x systems available 14 Nov 2005 | <https://www.intel.com/pressroom/archive/releases/2005/20051114comp.htm> | fetched |
| Arm: ESR_EL2 data-abort syndrome (ISV, SAS, SRT for single-register loads/stores without writeback; WnR); CNTVCT_EL0 = physical count − CNTVOFF_EL2 | Arm register descriptions (mirror) <https://df.lth.se/~getz/ARM/SysReg/AArch64-esr_el2.html>, <https://df.lth.se/~getz/ARM/SysReg/AArch64-cntvct_el0.html>; canonical: Arm DDI0601, Arm 102142 | mirror fetched (Arm's site renders by JavaScript) |
| Xen on Arm: hypercalls by `hvc` (tag 0xEA1, number in x16); vGIC distributor as MMIO handler; PV block rings with grant references and event channels; dom0less | <https://xenbits.xen.org/docs/unstable/hypercall/arm/include,public,arch-arm.h.html>, `xen/arch/arm/vgic-v2.c`, <https://xenbits.xen.org/docs/unstable/hypercall/arm/include,public,io,blkif.h.html>, <https://xenbits.xen.org/docs/unstable/features/dom0less.html> | fetched |
| Xen schedulers: credit2 `--ratelimit_us`; `null` scheduler runs each unit on its own pCPU, no time slices, extra units wait | <https://xenbits.xen.org/docs/unstable/man/xl.1.html>, <https://github.com/xen-project/xen/blob/master/xen/common/sched/null.c> | fetched |
| Versal: A72, GIC-500 and SMMU with virtualization extensions; SMMU isolates guests | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/Virtualization-with-Hypervisor>; AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/System-Memory-Management-Unit> | fetched |

## Part C · Building a CPU (checked on 2026-12-09)

| Reference | Used in | Check |
|---|---|---|
| **arves**, "Another RISC-V Educational Softcore written in VHDL", MIT licence; archived (read-only) since 2025-06-18. Commit used by the lab: <https://github.com/ghaiklor/arves/tree/bc5c5b7> | C1 | fetched (tree at this commit resolves) |
| **RISC-V ISA manuals**, Volume I: Unprivileged Architecture, chapter 1 "RV32I Base Integer Instruction Set, Version 2.1". <https://docs.riscv.org/reference/isa/> | C1 | fetched (redirects to the current version, v20260120 at the time; Volume I and the RV32I chapter listed) |
| **GHDL: Invoking GHDL** (`--std`, `-fsynopsys`, `--workdir`) <https://ghdl.github.io/ghdl/using/InvokingGHDL.html> | C1 | fetched |
| **GHDL: Simulation (runtime)** (`--wave` writes GHW, `--read-wave-opt` filters signals) <https://ghdl.github.io/ghdl/using/Simulation.html> | C1 | fetched |
| **GTKWave documentation** (lists GHW among its formats) <https://gtkwave.github.io/gtkwave/> | C1 | fetched |
| **GCC: RISC-V Options** (`-march`, `-mabi=ilp32`) <https://gcc.gnu.org/onlinedocs/gcc/RISC-V-Options.html> | C1 | fetched |
| **GCC internals: Integer library routines** (`__mulsi3`) <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html> | C1 | fetched |
| **GNU ld: MEMORY command** <https://sourceware.org/binutils/docs/ld/MEMORY.html> and **Miscellaneous Commands** (`ASSERT`) <https://sourceware.org/binutils/docs/ld/Miscellaneous-Commands.html> | C1 | fetched |
| **Harris & Harris, *Digital Design and Computer Architecture, RISC-V Edition*** (single-cycle, multicycle and pipelined RISC-V in SystemVerilog and VHDL), companion page <https://pages.hmc.edu/harris/ddca/ddcarv.html> | C1 | fetched (companion page); VHDL content per the publisher's description |
| **NEORV32**, RISC-V microcontroller in VHDL, BSD-3-Clause <https://github.com/stnolting/neorv32>, data sheet <https://stnolting.github.io/neorv32/> | C1, C3 | fetched |
| **GCC 15 removes the Nios II port** (commit announcement) <https://gcc.gnu.org/pipermail/gcc-cvs/2024-November/413482.html> | C1 | found by web search (mailing-list archive) |
| **RISC-V ISA manuals, chapter "RV32/64G Instruction Set Listings"**: "Major opcodes marked as custom-0 through custom-3 will be avoided by future standard extensions and are recommended for use by custom instruction-set extensions". <https://docs.riscv.org/reference/isa/v20260120/unpriv/rv-32-64g.html> | C2 | fetched (sentence confirmed) |
| **RISC-V "B" extension for bit manipulation**, Zbb, instruction `cpop` ("Count set bits"). <https://docs.riscv.org/reference/isa/v20260120/unpriv/b-st-ext.html> | C2 | fetched |
| **RISC-V "C" extension**, "A 16-bit instruction with all bits zero is permanently reserved as an illegal instruction." <https://docs.riscv.org/reference/isa/v20260120/unpriv/c-st-ext.html> | C1 | fetched (sentence confirmed) |
| **GNU as: RISC-V instruction formats** (`.insn r opcode7, funct3, funct7, rd, rs1, rs2`, `CUSTOM_0`) <https://sourceware.org/binutils/docs/as/RISC_002dV_002dFormats.html> | C2 | fetched |
| **GCC: Extended Asm** <https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html> and **Simple Constraints** (`r`) <https://gcc.gnu.org/onlinedocs/gcc/Simple-Constraints.html> | C2 | fetched |
| **GCC: Bit Operation Builtins** (`__builtin_popcount`) <https://gcc.gnu.org/onlinedocs/gcc/Bit-Operation-Builtins.html> | C2 | fetched |
| **GCC internals: Integer library routines** also lists `__popcountsi2` (same page as above) | C2 | fetched |
| **NEORV32 release v1.13.9** (tag commit `f462f14`, 06 Dec 2026), the version the lab pins <https://github.com/stnolting/neorv32/releases/tag/v1.13.9> | C3 | fetched |
| **NEORV32 data sheet, Architecture / Performance**: "The CPU implements a pipelined multi-cycle architecture"; optimal CPI of 2 <https://stnolting.github.io/neorv32/#_architecture>, <https://stnolting.github.io/neorv32/#_cpu_back_end> | C3 | fetched (sentences confirmed) |
| **NEORV32 data sheet, CPU ALU, multi-cycle execution monitor**: illegal instruction exception if a multi-cycle unit does not complete in bounded time (512 cycles) <https://stnolting.github.io/neorv32/#_cpu_arithmetic_logic_unit>; matches `alu_cp_tmo_c := 9` in `rtl/core/neorv32_package.vhd` | C3 | fetched; source code at v1.13.9 |
| **NEORV32 data sheet, Custom Functions Unit**: custom-0 R-type / custom-1 I-type, default CFU implements XTEA; "not asserting the valid signal at all … will cause an execution timeout" <https://stnolting.github.io/neorv32/#_custom_functions_unit_cfu> | C3 | fetched (sentences confirmed) |
| **NEORV32 data sheet, CLINT**: `MTIME` "increments with every main processor clock tick"; "Whenever MTIME >= MTIMECMP the according hart's machine timer interrupt becomes pending." <https://stnolting.github.io/neorv32/#_core_local_interruptor_clint> | C3 | fetched (sentences confirmed) |
| **NEORV32 data sheet, UART0**: TX simulation mode, `UART_CTRL_TX_SIM_EN` <https://stnolting.github.io/neorv32/#_primary_universal_asynchronous_receiver_and_transmitter_uart0> | C3 | fetched (sentence confirmed) |
| **NEORV32 data sheet, Trace Logger** (`TRACE_SIMLOG_EN`, `neorv32_trace0.log`, simulation only) <https://stnolting.github.io/neorv32/#_trace_logger> | C3 | fetched (sentences confirmed) |
| **NEORV32 data sheet, Runtime Environment** (first-level trap handler in `mtvec`, complete context save, `neorv32_rte_handler_install`) <https://stnolting.github.io/neorv32/#_neorv32_runtime_environment> | C3 | section heading fetched; content read in the release's source `docs/datasheet/software_rte.adoc` |
| **NEORV32 user guide**: GHDL simulation, application program compilation, image generator → `neorv32_imem_image.vhd` <https://stnolting.github.io/neorv32/ug/#_ghdl_simulation>, <https://stnolting.github.io/neorv32/ug/#_application_program_compilation>, <https://stnolting.github.io/neorv32/ug/#_installing_an_executable_directly_into_memory> | C3 | fetched |
| **RISC-V ISA manuals, Volume II, "Machine-Level ISA, Version 1.13"**: `mcause` codes (exception 2 = illegal instruction, interrupt 7 = machine timer), `mepc`, `mtval` ("can optionally also be used to return the faulting instruction bits"; note: "reduces the overhead of instruction emulation"), timer ("pending whenever `mtime` contains a value greater than or equal to `mtimecmp`"), "xRET sets the `pc` to the value stored in the `xepc` register" <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html> | C3 | page fetched (v20260120); sentences confirmed verbatim in the manual's source `src/priv/machine.adoc` (github.com/riscv/riscv-isa-manual) |

## Source code in this repository

These are real files you can open after `make fetch`. They are the ground truth for
several statements in the chapters:

| File | What it shows | Used in |
|---|---|---|
| `work/src/linux-6.18.67/include/linux/amba/serial.h` | PL011 register offsets (`UART01x_DR 0x00`, `UART011_ICR 0x44`, …) | A2 |
| `work/src/linux-6.18.67/drivers/amba/bus.c` | `amba_read_periphid()`: reading the PrimeCell ID registers | A2 |
| `work/src/linux-6.18.67/drivers/tty/serial/amba-pl011.c` | `pl011_int()`, `request_irq(…, pl011_int, …)` | A3 |
| `work/src/linux-6.18.67/drivers/irqchip/irq-gic-v3.c` | `gic_handle_irq()` | A3 |
| `work/src/linux-6.18.67/drivers/tty/hvc/hvc_xen.c` | `dom0_write_console()` → `HYPERVISOR_console_io` | A4 |
| `work/src/xen/xen/include/public/arch-arm.h` | `XEN_HYPERCALL_TAG 0XEA1`, hypercall ABI (`x16`, `x0`–`x4`), `GUEST_RAM0_BASE 0x40000000`, `GUEST_GICV3_GICD_BASE 0x03001000` | A4, A5 |
| `work/src/xen/xen/arch/arm/include/asm/p2m.h` | `p2m_type_t`: value 5 = `p2m_mmio_direct_c` | A5 |

## Checked and *not* used

- `https://wiki.xenproject.org/wiki/Xen_ARM_with_Virtualization_Extensions`: the
  Xen wiki blocks automated access, so its content could not be confirmed. Not cited.
