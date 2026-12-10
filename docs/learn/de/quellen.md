# Quellen und wie sie geprüft wurden

Jeder externe Link in diesem Lernpfad wurde am **08.12.2026** geprüft. Dabei kamen zwei
Methoden zum Einsatz:

- **abgerufen**: Die Seite wurde heruntergeladen, und ihr Titel und Inhalt wurden
  bestätigt.
- **über Suchindex bestätigt**: Die Arm-Dokumentationsseite rendert ihren Inhalt mit
  JavaScript und liefert für jede Dokumentnummer dieselbe leere Seitenhülle, sogar für
  eine nicht existierende. Deshalb wurden diese Dokumente stattdessen über eine
  Websuche bestätigt: Der Suchindex führt jedes Dokument unter genau dieser Nummer und
  diesem Titel, mit seiner aktuellen Version. Im Browser öffnen sich die Links ganz
  normal.

Falls ein Link nicht mehr funktioniert, genügen Titel und Nummer des Dokuments, um es
wiederzufinden.

## Dokumentations-Framework

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **Diátaxis**, ein systematischer Ansatz für technische Dokumentation (Tutorials, How-to-Anleitungen, Referenz, Erklärung). <https://diataxis.fr/> | Startseite | abgerufen |

## Bücher und Kurse (kostenlos online)

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **Nand to Tetris** / *The Elements of Computing Systems*. Baut einen Computer von Gattern über die CPU bis zum Assembler. <https://www.nand2tetris.org/> | A1 | abgerufen |
| **Operating Systems: Three Easy Pieces (OSTEP)**, R. & A. Arpaci-Dusseau, v1.10. Kapitel 4 Processes, 5 Process API, 6 Direct Execution, 13 Address Spaces, 15 Address Translation, 18 Introduction to Paging, 19 TLBs, 36 I/O Devices. <https://pages.cs.wisc.edu/~remzi/OSTEP/> | A1, A3, A4, A5, A6 | abgerufen (Kapitelliste bestätigt) |
| **Bootlin: Embedded Linux training**. Kursseite mit kostenlosen Folien und Übungen. <https://bootlin.com/training/embedded-linux/> | A6 | abgerufen; Folien-Link auf der Seite: <https://bootlin.com/doc/training/embedded-linux/embedded-linux-slides.pdf> (Link gesehen, PDF nicht heruntergeladen) |

## Arm-Architektur

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **Learn the architecture – A64 Instruction Set Architecture**, Dokument 102374. <https://developer.arm.com/documentation/102374/latest/> | A1 | über Suchindex bestätigt (Version 1.3) |
| **Learn the architecture – Arm Generic Interrupt Controller v3 and v4, Overview**, Dokument 198123. <https://developer.arm.com/documentation/198123/latest/> | A3 | über Suchindex bestätigt (Version 3.2) |
| **Learn the architecture – AArch64 Exception Model**, Dokument 102412. <https://developer.arm.com/documentation/102412/latest/> | A4 | über Suchindex bestätigt (Version 1.3) |
| **Learn the architecture – AArch64 Virtualization**, Dokument 102142. <https://developer.arm.com/documentation/102142/latest/> | A4, A5 | über Suchindex bestätigt |
| **Learn the architecture – AArch64 memory management**, Dokument 101811. <https://developer.arm.com/documentation/101811/latest/> | A5 | über Suchindex bestätigt (Version 1.4) |
| **Arm PrimeCell UART (PL011) Technical Reference Manual**, DDI 0183. <https://developer.arm.com/documentation/ddi0183/latest/> | A2 | über Suchindex bestätigt |

## Linux, Xen, U-Boot, QEMU, Device Tree

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **QEMU: 'virt' generic virtual platform** <https://www.qemu.org/docs/master/system/arm/virt.html> | A2 | abgerufen |
| **Linux and the Devicetree** <https://www.kernel.org/doc/html/latest/devicetree/usage-model.html> | A2 | abgerufen |
| **Devicetree Specification** (Release-Übersicht, v0.4) <https://www.devicetree.org/specifications/> | A2 | abgerufen |
| **The /proc Filesystem** (inkl. `/proc/interrupts`, `iomem`) <https://www.kernel.org/doc/html/latest/filesystems/proc.html> | A2, A3 | abgerufen |
| **Linux generic IRQ handling** <https://www.kernel.org/doc/html/latest/core-api/genericirq.html> | A3 | abgerufen |
| **Booting AArch64 Linux** <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html> | A4, A6 | abgerufen |
| **The kernel's command-line parameters** <https://docs.kernel.org/admin-guide/kernel-parameters.html> | A6 | abgerufen |
| **Xen: dom0less** <https://xenbits.xen.org/docs/unstable/features/dom0less.html> | (Teil B) | abgerufen |
| **Xen Hypervisor Command Line Options** (inkl. `dtuart`, `dom0_mem`, `vwfi`) <https://xenbits.xen.org/docs/unstable/misc/xen-command-line.html> | A4 | abgerufen |
| **The U-Boot Documentation** <https://docs.u-boot.org/en/latest/> | A6 | abgerufen |
| **GNU assembler manual** (`as`, Abschnitt AArch64) <https://sourceware.org/binutils/docs/as/> | A1 | abgerufen |

## AMD Versal

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **AMD Adaptive Computing wiki: Xen Hypervisor** (Zynq UltraScale+ und Versal, dom0less, Cache Coloring) <https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842530/Xen+Hypervisor> | A5 | abgerufen (ohne Login lesbar) |
| **Versal Adaptive SoC Technical Reference Manual (AM011)** <https://docs.amd.com/r/en-US/am011-versal-acap-trm> | A6 | abgerufen (Revision 2.0) |

## Teil H · Wie wir hierher kamen (geprüft am 2026-12-09)

| Aussage in H0 | Quelle | Prüfung |
|---|---|---|
| EDVAC *First Draft*, 30. Juni 1945: ein interner Speicher für Befehle und Daten | Computer History Museum, This Day in History <https://www.computerhistory.org/tdih/june/30/> | abgerufen |
| Manchester Baby, erster Lauf eines gespeicherten Programms am 21. Juni 1948 | University of Manchester <https://www.cs.manchester.ac.uk/about-us/history/baby/> | abgerufen ("made its first successful run of a program on 21 June 1948") |
| UNIVAC 1103 (1953) oft als erste mit Interrupts genannt; erste I/O-Interrupts: NBS DYSEAC (1954) | Mark Smotherman, Interrupts <https://mark.people.clemson.edu/interrupts.html> | abgerufen (beide Aussagen auf der Seite) |
| GM-NAA I/O für die IBM 704, Produktivbetrieb 1956, „the first such system“ | Robert L. Patrick, Operating Systems at Conception (CHM Software Preservation) <https://softwarepreservation.computerhistory.org/os/gm.html> | abgerufen |
| Unix entstand 1969 bei den Bell Labs | Dennis Ritchie, The Evolution of the Unix Time-sharing System (mirror) <https://www.read.seas.harvard.edu/~kohler/class/aosref/ritchie84evolution.pdf> | abgerufen ("Unix was born in 1969") |
| Linux im August 1991 angekündigt | Linus Torvalds, comp.os.minix <https://groups.google.com/g/comp.os.minix/c/dlNtH7RRrGA/m/SwRavCzVE7gJ> | abgerufen |
| Atlas (1957–1962) erfand den virtuellen Speicher | IEEE Milestone <https://ethw.org/Milestones:Atlas_Computer_and_the_Invention_of_Virtual_Memory,_1957-1962> | abgerufen |
| Wilkes 1965, erster Artikel über Caches („slave memories“) | Wilkes biography, Cambridge Computer Laboratory <https://www.cl.cam.ac.uk/archive/mvw1/short-biography.html>; IEEE Trans. EC-14(2), 1965, DOI 10.1109/PGEC.1965.264263 | abgerufen; Zitat über Crossref |
| System/360 Model 85 als erste der System/360-Reihe mit Cache; angekündigt 1968 | University of Edinburgh <https://homepages.inf.ed.ac.uk/rni/comp-arch/Stores/cache.html>; „first commercial“ und das Jahr nur auf Wikipedia <https://en.wikipedia.org/wiki/IBM_System/360_Model_85>, daher „gilt allgemein als“ | abgerufen |
| Wulf & McKee, „Hitting the Memory Wall“, 1995 | ACM SIGARCH CAN 23(1), DOI 10.1145/216585.216588; Titel bestätigt auf <https://www.complang.tuwien.ac.at/anton/memory-wall.html> | Zitat über Crossref; Seite abgerufen |
| Intel 4004, erster kommerziell erhältlicher Mikroprozessor, 1971 | Computer History Museum <https://www.computerhistory.org/revolution/digital-logic/12/285> | abgerufen |
| MCU-Familie TMS1000 1974 angekündigt, auf Basis des TMS1802 von 1971 | Computer History Museum, Silicon Engine <https://www.computerhistory.org/siliconengine/general-purpose-microcontroller-family-is-announced/> | abgerufen |
| VRTX, „the first commercially available RTOS“ (Jahr: Anfang der 1980er, auf der Seite nicht datiert) | Siemens Embedded blog <https://blogs.sw.siemens.com/embedded-software/2018/01/04/james-f-ready-rip> | abgerufen |
| FreeRTOS um 2003 von Richard Barry begonnen | FreeRTOS Kernel Book, ch. 1 <https://github.com/FreeRTOS/FreeRTOS-Kernel-Book/blob/main/ch01.md> | abgerufen |
| PPCBoot (2000) 2002 in „Das U-Boot“ umbenannt | PPCBoot-Neuigkeiten auf SourceForge <https://sourceforge.net/p/ppcboot/news> | abgerufen (Einträge vom 2000-07-23 und 2002-10-31) |
| Device Tree aus Open Firmware (IEEE 1275-1994); Flattened Device Tree 2005 (PowerPC) | Linux kernel docs <https://docs.kernel.org/devicetree/usage-model.html>; Oracle OpenBoot <https://docs.oracle.com/cd/E19253-01/816-1177-10/overview.html> | abgerufen |
| Torvalds über „pointless platform code“ (März 2011); Device-Tree-Unterstützung für ARM 2011 übernommen | LKML <https://lkml.iu.edu/hypermail/linux/kernel/1103.3/03692.html>; LWN <https://lwn.net/Articles/439314/>; LKML-Pull-Request <https://lkml.iu.edu/hypermail/linux/kernel/1105.3/01183.html> | abgerufen |
| IBM POWER4: zwei Kerne auf einem Chip, „an industry first“; 2001 eingeführt | IBM history <https://www.ibm.com/history/power> | abgerufen |
| Sutter, The Free Lunch Is Over (DDJ, März 2005): "turning en masse to hyperthreading and multicore" | <http://www.gotw.ca/publications/concurrency-ddj.htm> | abgerufen |
| Ende steigender Taktraten: „the failure of Dennard scaling“ | IEEE Spectrum (Hennessy) <https://spectrum.ieee.org/power-problems-might-drive-chip-specialization> | abgerufen (ohne Jahr auf der Seite; das Kapitel sagt „Mitte der 2000er“) |
| CP-40 ab Januar 1967 im Betrieb; VM/370 am 2. August 1972 angekündigt | Melinda Varian, VM and the VM Community <https://www.leeandmelindavarian.com/Melinda/neuvm.pdf> | abgerufen |
| Popek & Goldberg, CACM 17(7), Juli 1974 | <https://course.ece.cmu.edu/~ece845/docs/p412-popek.pdf> | abgerufen |
| Xen and the Art of Virtualization, 2003 | <https://www.cl.cam.ac.uk/research/srg/netos/papers/2003-xensosp.pdf> | abgerufen |
| Intel VT-x, November 2005 | Intel-Pressemitteilung <https://www.intel.com/pressroom/archive/releases/2005/20051114comp.htm> | abgerufen |
| Cortex-A15 im September 2010 mit Hardware-Virtualisierung angekündigt; ARMv8 im Oktober 2011 angekündigt | <https://phys.org/news/2010-09-arm-unveils-cortex-a15-mpcore-processor.html>; <https://www.computerworld.com/article/1536136/arm-goes-64-bit-with-new-armv8-chip-architecture.html>; EL2 für Virtualisierung: <https://docs.kernel.org/arch/arm64/booting.html> | abgerufen |
| Nios im September 2000 eingeführt; MicroBlaze im April 2001 vorgestellt | Design & Reuse <https://www.design-reuse.com/news/785/altera-taps-into-linux-ethernet-markets-niostm-embedded-processor-core.html>, <https://www.design-reuse.com/news/811/xilinx-kindles-microblaze-combat-altera-nios.html> | abgerufen |
| Zynq-7000 im März 2011 angekündigt (Cortex-A9 + programmierbare Logik); Versal im Oktober 2018 vorgestellt | <https://www.design-reuse.com/news/25787/xilinx-extensible-processing-platform.html>; <https://www.edge-ai-vision.com/2018/10/xilinx-unveils-versal-the-first-in-a-new-category-of-platforms-delivering-rapid-innovation-with-software-programmability-and-scalable-ai-inference/> | abgerufen |
| Versal-APU: zwei A72-Kerne (v8-A), eigener L1 pro Kern, 1 MB L2; RPU zwei R5F, Lock-Step möglich, TCM für deterministisches Verhalten; die RCU im PMC führt das BootROM aus, dann der PLM | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Application-Processing-Unit>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/APU-MPCore-Functional-Units>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Real-time-Processing-Unit>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/PMC-Subsystem> | abgerufen |
| Versal-AI-Engine-Kacheln mit VLIW-Vektor-(SIMD-)Prozessoren; Virtualisierung auf der APU mit EL2 | <https://docs.amd.com/r/en-US/am011-versal-acap-trm/AI-Engine>, <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Virtualization> | abgerufen |
| Hennessy & Patterson, 6. Auflage | <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1> | abgerufen |
| CHM Timeline of Computer History | <https://www.computerhistory.org/timeline/> | abgerufen |

### H1 · Der Cache (geprüft am 2026-12-10)

| Aussage in H1 | Quelle | Prüfung |
|---|---|---|
| NEORV32-D-Cache: direkt abgebildet, Write-back, Write-allocate; ab `CACHE_UC_BASE` am Cache vorbei; `fence w` schreibt dirty Blöcke zurück, `fence r` invalidiert saubere Blöcke | NEORV32-Datenblatt, Data Cache <https://stnolting.github.io/neorv32/#_data_cache_dcache>; Quellcode `rtl/core/neorv32_cache.vhd`, `neorv32_core_complex.vhd` (v1.13.9) | abgerufen; Quellcode gelesen |
| XBUS (externer Bus) und HPM-Ereignisse `DCMISS`, `WAIT_LSU` | <https://stnolting.github.io/neorv32/#_processor_external_bus_interface_xbus>, <https://stnolting.github.io/neorv32/#_zihpm_isa_extension>; `sw/lib/include/neorv32_csr.h` | abgerufen; Quellcode gelesen |
| Alle Takt-, Miss- und Buszahlen | das Lab selbst, `docs/learn/examples/h1-cache` | am 2026-12-10 ausgeführt |
| AMAT = hit time + miss rate × miss penalty | Hennessy & Patterson, Anhang B; zitiert in Folien CSU CS270 <https://www.cs.colostate.edu/~cs270/.Fall15/slides/Lecture25(MemoryHierarchy).pdf> | abgerufen (Sekundärquelle) |
| Drei Cs aus Mark Hills Dissertation von 1987; Hill & Smith, IEEE TC 38(12), Dez. 1989 | Eintrag der Dissertation <https://www2.eecs.berkeley.edu/Pubs/TechRpts/1987/5701.html>; Artikel <https://doi.org/10.1109/12.40842> | Einträge gefunden; Text der Dissertation nicht abgerufen |
| Wilkes, "Slave Memories and Dynamic Storage Allocation", IEEE Trans. EC-14(2), April 1965 | <https://www.cl.cam.ac.uk/teaching/2324/P56/files/wilkes1965cache.pdf> | abgerufen |
| Cortex-A72: 48 KB L1 I (3-way), 32 KB L1 D (2-way), 64-Byte-Zeilen; `DC CVAC`, `DC IVAC` | Cortex-A72 TRM (100095) <https://documentation-service.arm.com/static/5e7b6c287158f500bd5bfb61> | abgerufen (PDF) |
| Versal-APU: 48 KB I, 32 KB D pro Kern, 1 MB L2 (Bausteine der ersten Generation) | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/APU-MPCore-Functional-Units> | abgerufen |
| Versal-RPU: 32 KB I- + 32 KB D-Cache, 128 KB TCM pro Kern, 256 KB im Lock-Step | AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/Tightly-Coupled-Memories> | abgerufen |
| Cortex-R5: TCM-Ports "for low-latency and deterministic accesses" | Cortex-R5 TRM <https://documentation-service.arm.com/static/5f04288cdbdee951c1cd8969> | abgerufen (PDF) |
| RISC-V Zicbom: `cbo.clean`, `cbo.inval`, `cbo.flush`; 2022 ratifiziert | CMO-Spezifikation <https://docs.riscv.org/reference/isa/extensions/cmo/_attachments/cmobase.pdf> | abgerufen |
| Linux-Streaming-DMA: `dma_sync_single_for_cpu()` / `_for_device()` auf nicht kohärenten Systemen | <https://docs.kernel.org/core-api/dma-api-howto.html> | abgerufen |
| Caches machen die WCET von der Vorgeschichte abhängig | Wilhelm et al., ACM TECS 7(3), 2008 <https://doi.org/10.1145/1347375.1347389> | abgerufen (PDF der Autoren) |

### H2 · Bare Metal vs. RTOS (geprüft am 2026-12-10)

| Aussage in H2 | Quelle | Prüfung |
|---|---|---|
| Alle Takt-, Latenz-, Hintergrund- und Größenzahlen; der Aufweck-Pfad von FreeRTOS | das Lab selbst, `docs/learn/examples/h2-baremetal-rtos`, und der Befehls-Trace von NEORV32 | am 2026-12-10 ausgeführt |
| FreeRTOS: präemptives Scheduling mit festen Prioritäten, der bereite Task mit der höchsten Priorität läuft; Zeitscheiben zwischen gleichen Prioritäten am Tick | <https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/01-Tasks-and-co-routines/04-Task-scheduling> | abgerufen (Quelltext der Website) |
| `vTaskNotifyGiveFromISR` setzt `pxHigherPriorityTaskWoken`; `portYIELD_FROM_ISR` kehrt direkt zum geweckten Task zurück | <https://www.freertos.org/Documentation/02-Kernel/04-API-references/05-Direct-to-task-notifications/02-vTaskNotifyGiveFromISR> | abgerufen (Quelltext der Website) |
| FreeRTOS-Kernel unter MIT-Lizenz (seit V10, November 2017) | <https://aws.amazon.com/blogs/opensource/announcing-freertos-kernel-v10/> | abgerufen |
| RISC-V-Port: `portYIELD_FROM_ISR` ruft `vTaskSwitchContext`; Interrupts außer dem Timer gehen an `freertos_risc_v_application_interrupt_handler` | FreeRTOS-Kernel `c47de1b`, `portable/GCC/RISC-V/portmacro.h`, `portASM.S` <https://github.com/FreeRTOS/FreeRTOS-Kernel> | Quellcode gelesen |
| FreeRTOS-Beispiel von NEORV32: Kernel als git-Submodul, Hooks für Interrupts/Exceptions der Anwendung | <https://github.com/stnolting/neorv32/blob/v1.13.9/sw/example/freeRTOS/README.md> | abgerufen |
| „Foreground/background systems or super-loops“; ISRs = Vordergrund | Micrium-µC/OS-III-Dokumentation <https://micrium.atlassian.net/wiki/spaces/osiiidoc/pages/131320/Foreground-Background+Systems> | abgerufen |
| Liu & Layland, J. ACM 20(1):46–61, January 1973: Rate-monotone Prioritäten (kürzere Periode → höhere Priorität), optimal unter festen Prioritäten; Auslastungsschranke für n Tasks n(2<sup>1/n</sup> − 1) | <https://doi.org/10.1145/321738.321743> | Eintrag abgerufen; Wortlaut des Satzes aus Vorlesungsunterlagen (Sekundärquelle) |
| Mars Pathfinder 1997: Resets durch Prioritätsinversion, behoben durch Einschalten der Prioritätsvererbung | Jones <https://www.cs.cornell.edu/courses/cs614/1999sp/papers/pathfinder.html>; Reeves <https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html> | abgerufen |
| AMD: FreeRTOS-BSP in Vitis für APU und RPU, Standalone-Bibliotheken; nicht unterstützt auf Versal Prime/AI Edge Gen 2 | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/FreeRTOS-Software-Stack-for-Versal-Devices> | abgerufen |

### H3 · Mehrkern (geprüft am 2026-12-10)

| Aussage in H3 | Quelle | Prüfung |
|---|---|---|
| Alle Speedups, Taktzahlen, Zählerwerte und Ergebnisse; `counter++` als `lw`/`addi`/`sw`, die Schleife `lr.w.aqrl`/`sc.w.rl`; dirty Blöcke in Index-Reihenfolge zurückgeschrieben; die Registerstufe im Zweikern-Build (`cc_reg_en_c`) | das Lab selbst, `docs/learn/examples/h3-multicore`; `make dis`; `rtl/core/neorv32_cache.vhd` und `neorv32_top.vhd` in v1.13.9 | am 2026-12-10 ausgeführt; Quelltext gelesen |
| NEORV32: SMP-Zweikern über `DUAL_CORE_EN`; „no cache snooping“; „For a full synchronization, use fence rw,rw.“; Round-Robin-Arbiter für beide Kernkomplexe; atomare Befehle umgehen den D-Cache (eine geänderte Zeile wird vorher zurückgeschrieben und invalidiert); Verhalten von `fence w` / `fence r` / `fence rw` | <https://stnolting.github.io/neorv32/> (Dual-Core Configuration, Memory Coherence, Data Cache) | abgerufen (Sätze bestätigt) |
| Kern 1 schläft in crt0; `neorv32_smp_launch` schreibt die Startkonfiguration in das CLINT-`MTIMECMP` von Kern 1 und löst seinen Software-Interrupt aus | <https://stnolting.github.io/neorv32/#_dual_core_boot> | abgerufen |
| RISC-V: A-Erweiterung = Zaamo + Zalrsc; `FENCE` ordnet I, O, R, W; Speichermodell RVWMO | <https://docs.riscv.org/reference/isa/v20260120/unpriv/a-st-ext.html>, <https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html#fence> | abgerufen |
| Amdahl 1967, AFIPS SJCC, Bd. 30, S. 483–485; der Artikel argumentiert in Worten, die Formel kam später | <https://doi.org/10.1145/1465482.1465560>; Nachdruck in IEEE SSCS News <https://ieeexplore.ieee.org/document/4785615> | Einträge abgerufen; „keine Formel“ aus Sekundärquellen |
| Armv8-A ist schwach geordnet; DMB, LDAR/STLR ordnen Zugriffe | Arm, *Learn the architecture: Memory Systems, Ordering, and Barriers* <https://documentation-service.arm.com/static/62a304f231ea212bb662321d> | abgerufen (PDF) |
| Linux `smp_store_release()`, `smp_load_acquire()`; `____cacheline_aligned_in_smp` | <https://www.kernel.org/doc/Documentation/memory-barriers.txt>, <https://github.com/torvalds/linux/blob/master/include/linux/cache.h> | abgerufen |
| C11 `atomic_store_explicit` / `atomic_load_explicit` mit Release / Acquire | <https://en.cppreference.com/w/c/atomic/atomic_store> | abgerufen |
| GCC-`__sync`-Builtins sind veraltet (in neuem Code `__atomic`); `__sync_bool_compare_and_swap` wird mit der A-Erweiterung zu einer `lr`/`sc`-Schleife | <https://gcc.gnu.org/onlinedocs/gcc/_005f_005fsync-Builtins.html>; die Disassembly des Labs | abgerufen; übersetzt |
| Papamarcos & Patel, ISCA 1984, S. 348–354: das „Illinois“-Protokoll, heute als MESI bekannt | <https://www.csl.cornell.edu/courses/ece5750/papamarcos.isca84.pdf> | abgerufen (Scan) |
| Hennessy & Patterson, 6. Aufl., Morgan Kaufmann 2017, Kap. 5 „Multiprocessors and Thread-Level Parallelism“ | <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1> | abgerufen (Verlagsseite); Kapitelinhalt über Vorlesungsfolien |
| Versal: APU mit zwei Cortex-A72 und 1 MB L2; RPU mit zwei Cortex-R5F, getrennt oder im Lock-Step; die RPU kann über den kohärenten Interconnect die APU-Caches snoopen, die APU nicht die RPU-Caches | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/Components-Available-in-Versal-Devices>; AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/On-Chip-Memory> | abgerufen |

### H4 · Der Hypervisor (geprüft am 2026-12-10)

| Aussage in H4 | Quelle | Prüfung |
|---|---|---|
| Alle Taktzahlen, Exits, Ergebnisse; die Aufteilung eines leeren Hypercalls (rein / Monitor / raus); die Zeilenzahl des Monitors | das Lab selbst, `docs/learn/examples/h4-hypervisor` | am 2026-12-10 ausgeführt |
| NEORV32: `RISCV_ISA_U`, PMP mit 0..16 Regionen, Modi TOR und NAPOT; `mcounteren` beschränkt den Zählerzugriff im User-Mode; mtval = Befehl bei illegalem Befehl, = Adresse bei Lade-/Speicher-Access-Faults; kein Hypervisor-Modus | <https://stnolting.github.io/neorv32/> (#_smpmp_isa_extension, CSR-Liste) | abgerufen (Sätze bestätigt) |
| RISC-V: Lesen von `cycle` bei gelöschtem `mcounteren.CY` → Illegal-Instruction-Exception; Inhalt von mtval; „If no PMP entry matches an S-mode or U-mode memory operation, but at least one PMP entry is implemented, the operation fails“; TOR-Abgleich; Interrupts höherer Privilegstufen immer global freigegeben | <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html> | abgerufen |
| RISC-V-H-Erweiterung, Version 1.0: Modi HS, VS, VU, VS-Stage- und G-Stage-Übersetzung; ratifiziert mit dem Privileged-Release 20211203 | <https://docs.riscv.org/reference/isa/v20260120/priv/hypervisor.html>, <https://docs.riscv.org/reference/isa/v20260120/priv/priv-preface.html> | abgerufen |
| Popek & Goldberg, CACM, Juli 1974, S. 412 ff.: efficiency, resource control, equivalence; sensitiv ⊆ privilegiert | <https://dl.acm.org/doi/10.1145/361011.361073> (403 für Bots); zitiert in <https://blog.acolyer.org/2016/02/19/formal-requirements-for-virtualizable-third-generation-architectures/> | Sekundärquelle |
| Robin & Irvine, USENIX Security 2000: „seventeen instructions violate Requirement 3“ beim Pentium | <https://www.usenix.org/legacy/events/sec00/full_papers/robin/robin_html/index.html> | abgerufen |
| Barham u. a., SOSP 2003: Paravirtualisierung, Hypercalls, asynchrone I/O-Ringe, Events; Linux-Portierung 2995 Zeilen | <https://www.cl.cam.ac.uk/research/srg/netos/papers/2003-xensosp.pdf> | abgerufen |
| Adams & Agesen, ASPLOS 2006: x86 nicht klassisch virtualisierbar; VMware nutzte binäre Übersetzung | <https://pdos.csail.mit.edu/6.1810/2019/readings/adams06vmware.pdf> | abgerufen |
| Systeme mit Intel VT-x verfügbar am 14.11.2005 | <https://www.intel.com/pressroom/archive/releases/2005/20051114comp.htm> | abgerufen |
| Arm: Data-Abort-Syndrom in ESR_EL2 (ISV, SAS, SRT für Laden/Speichern eines Registers ohne Writeback; WnR); CNTVCT_EL0 = physischer Zählerstand − CNTVOFF_EL2 | Arm-Registerbeschreibungen (Spiegel) <https://df.lth.se/~getz/ARM/SysReg/AArch64-esr_el2.html>, <https://df.lth.se/~getz/ARM/SysReg/AArch64-cntvct_el0.html>; maßgeblich: Arm DDI0601, Arm 102142 | Spiegel abgerufen (Arms Seite rendert per JavaScript) |
| Xen auf Arm: Hypercalls per `hvc` (Tag 0xEA1, Nummer in x16); vGIC-Distributor als MMIO-Handler; PV-Block-Ringe mit Grant-Referenzen und Event Channels; dom0less | <https://xenbits.xen.org/docs/unstable/hypercall/arm/include,public,arch-arm.h.html>, `xen/arch/arm/vgic-v2.c`, <https://xenbits.xen.org/docs/unstable/hypercall/arm/include,public,io,blkif.h.html>, <https://xenbits.xen.org/docs/unstable/features/dom0less.html> | abgerufen |
| Xen-Scheduler: credit2 `--ratelimit_us`; der `null`-Scheduler lässt jede Unit auf einer eigenen pCPU laufen, ohne Zeitscheiben, überzählige warten | <https://xenbits.xen.org/docs/unstable/man/xl.1.html>, <https://github.com/xen-project/xen/blob/master/xen/common/sched/null.c> | abgerufen |
| Versal: A72, GIC-500 und SMMU mit Virtualisierungserweiterungen; die SMMU isoliert Gäste | UG1304 <https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/Virtualization-with-Hypervisor>; AM011 <https://docs.amd.com/r/en-US/am011-versal-acap-trm/System-Memory-Management-Unit> | abgerufen |

## Teil C · Eine CPU bauen (geprüft am 2026-12-09)

| Quelle | Verwendet in | Prüfung |
|---|---|---|
| **arves**, „Another RISC-V Educational Softcore written in VHDL“, MIT-Lizenz; seit 2025-06-18 archiviert (nur lesbar). Vom Lab verwendeter Commit: <https://github.com/ghaiklor/arves/tree/bc5c5b7> | C1 | abgerufen (Baum auf diesem Commit erreichbar) |
| **RISC-V ISA Manuals**, Volume I: Unprivileged Architecture, Kapitel 1 „RV32I Base Integer Instruction Set, Version 2.1“. <https://docs.riscv.org/reference/isa/> | C1 | abgerufen (leitet auf die aktuelle Version um, damals v20260120; Volume I und RV32I-Kapitel aufgeführt) |
| **GHDL: Invoking GHDL** (`--std`, `-fsynopsys`, `--workdir`) <https://ghdl.github.io/ghdl/using/InvokingGHDL.html> | C1 | abgerufen |
| **GHDL: Simulation (runtime)** (`--wave` schreibt GHW, `--read-wave-opt` filtert Signale) <https://ghdl.github.io/ghdl/using/Simulation.html> | C1 | abgerufen |
| **GTKWave-Dokumentation** (nennt GHW unter den Formaten) <https://gtkwave.github.io/gtkwave/> | C1 | abgerufen |
| **GCC: RISC-V Options** (`-march`, `-mabi=ilp32`) <https://gcc.gnu.org/onlinedocs/gcc/RISC-V-Options.html> | C1 | abgerufen |
| **GCC Internals: Integer library routines** (`__mulsi3`) <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html> | C1 | abgerufen |
| **GNU ld: MEMORY command** <https://sourceware.org/binutils/docs/ld/MEMORY.html> und **Miscellaneous Commands** (`ASSERT`) <https://sourceware.org/binutils/docs/ld/Miscellaneous-Commands.html> | C1 | abgerufen |
| **Harris & Harris, *Digital Design and Computer Architecture, RISC-V Edition*** (Eintakt-, Mehrtakt- und Pipeline-RISC-V in SystemVerilog und VHDL), Begleitseite <https://pages.hmc.edu/harris/ddca/ddcarv.html> | C1 | abgerufen (Begleitseite); VHDL-Inhalt laut Verlagsbeschreibung |
| **NEORV32**, RISC-V-Mikrocontroller in VHDL, BSD-3-Clause <https://github.com/stnolting/neorv32>, Datenblatt <https://stnolting.github.io/neorv32/> | C1, C3 | abgerufen |
| **GCC 15 entfernt die Nios-II-Portierung** (Commit-Ankündigung) <https://gcc.gnu.org/pipermail/gcc-cvs/2024-November/413482.html> | C1 | per Websuche gefunden (Mailinglisten-Archiv) |
| **RISC-V ISA Manuals, Kapitel „RV32/64G Instruction Set Listings“**: „Major opcodes marked as custom-0 through custom-3 will be avoided by future standard extensions and are recommended for use by custom instruction-set extensions“. <https://docs.riscv.org/reference/isa/v20260120/unpriv/rv-32-64g.html> | C2 | abgerufen (Satz bestätigt) |
| **RISC-V-Erweiterung „B“ für Bitmanipulation**, Zbb, Befehl `cpop` („Count set bits“). <https://docs.riscv.org/reference/isa/v20260120/unpriv/b-st-ext.html> | C2 | abgerufen |
| **RISC-V-Erweiterung „C“**, „A 16-bit instruction with all bits zero is permanently reserved as an illegal instruction.“ <https://docs.riscv.org/reference/isa/v20260120/unpriv/c-st-ext.html> | C1 | abgerufen (Satz bestätigt) |
| **GNU as: RISC-V-Befehlsformate** (`.insn r opcode7, funct3, funct7, rd, rs1, rs2`, `CUSTOM_0`) <https://sourceware.org/binutils/docs/as/RISC_002dV_002dFormats.html> | C2 | abgerufen |
| **GCC: Extended Asm** <https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html> und **Simple Constraints** (`r`) <https://gcc.gnu.org/onlinedocs/gcc/Simple-Constraints.html> | C2 | abgerufen |
| **GCC: Bit Operation Builtins** (`__builtin_popcount`) <https://gcc.gnu.org/onlinedocs/gcc/Bit-Operation-Builtins.html> | C2 | abgerufen |
| **GCC Internals: Integer library routines** führt auch `__popcountsi2` auf (dieselbe Seite wie oben) | C2 | abgerufen |
| **NEORV32 release v1.13.9** (tag commit `f462f14`, 06 Dec 2026), the version the lab pins <https://github.com/stnolting/neorv32/releases/tag/v1.13.9> | C3 | abgerufen |
| **NEORV32 data sheet, Architecture / Performance**: "The CPU implements a pipelined multi-cycle architecture"; optimal CPI of 2 <https://stnolting.github.io/neorv32/#_architecture>, <https://stnolting.github.io/neorv32/#_cpu_back_end> | C3 | abgerufen (Sätze bestätigt) |
| **NEORV32 data sheet, CPU ALU, multi-cycle execution monitor**: illegal instruction exception if a multi-cycle unit does not complete in bounded time (512 cycles) <https://stnolting.github.io/neorv32/#_cpu_arithmetic_logic_unit>; matches `alu_cp_tmo_c := 9` in `rtl/core/neorv32_package.vhd` | C3 | abgerufen; Quellcode in v1.13.9 |
| **NEORV32 data sheet, Custom Functions Unit**: custom-0 R-type / custom-1 I-type, default CFU implements XTEA; "not asserting the valid signal at all … will cause an execution timeout" <https://stnolting.github.io/neorv32/#_custom_functions_unit_cfu> | C3 | abgerufen (Sätze bestätigt) |
| **NEORV32 data sheet, CLINT**: `MTIME` "increments with every main processor clock tick"; "Whenever MTIME >= MTIMECMP the according hart's machine timer interrupt becomes pending." <https://stnolting.github.io/neorv32/#_core_local_interruptor_clint> | C3 | abgerufen (Sätze bestätigt) |
| **NEORV32 data sheet, UART0**: TX simulation mode, `UART_CTRL_TX_SIM_EN` <https://stnolting.github.io/neorv32/#_primary_universal_asynchronous_receiver_and_transmitter_uart0> | C3 | abgerufen (Satz bestätigt) |
| **NEORV32 data sheet, Trace Logger** (`TRACE_SIMLOG_EN`, `neorv32_trace0.log`, simulation only) <https://stnolting.github.io/neorv32/#_trace_logger> | C3 | abgerufen (Sätze bestätigt) |
| **NEORV32 data sheet, Runtime Environment** (first-level trap handler in `mtvec`, complete context save, `neorv32_rte_handler_install`) <https://stnolting.github.io/neorv32/#_neorv32_runtime_environment> | C3 | Abschnittsüberschrift abgerufen; Inhalt im Quelltext des Releases gelesen, `docs/datasheet/software_rte.adoc` |
| **NEORV32 user guide**: GHDL simulation, application program compilation, image generator → `neorv32_imem_image.vhd` <https://stnolting.github.io/neorv32/ug/#_ghdl_simulation>, <https://stnolting.github.io/neorv32/ug/#_application_program_compilation>, <https://stnolting.github.io/neorv32/ug/#_installing_an_executable_directly_into_memory> | C3 | abgerufen |
| **RISC-V ISA manuals, Volume II, "Machine-Level ISA, Version 1.13"**: `mcause` codes (exception 2 = illegal instruction, interrupt 7 = machine timer), `mepc`, `mtval` ("can optionally also be used to return the faulting instruction bits"; note: "reduces the overhead of instruction emulation"), timer ("pending whenever `mtime` contains a value greater than or equal to `mtimecmp`"), "xRET sets the `pc` to the value stored in the `xepc` register" <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html> | C3 | Seite abgerufen (v20260120); Sätze wörtlich bestätigt im Quelltext des Manuals, `src/priv/machine.adoc` (github.com/riscv/riscv-isa-manual) |

## Quellcode in diesem Repository

Das sind echte Dateien, die du nach `make fetch` öffnen kannst. Sie sind die maßgebliche
Grundlage für mehrere Aussagen in den Kapiteln:

| Datei | Was sie zeigt | Verwendet in |
|---|---|---|
| `work/src/linux-6.18.67/include/linux/amba/serial.h` | PL011-Registeroffsets (`UART01x_DR 0x00`, `UART011_ICR 0x44`, …) | A2 |
| `work/src/linux-6.18.67/drivers/amba/bus.c` | `amba_read_periphid()`: Lesen der PrimeCell-ID-Register | A2 |
| `work/src/linux-6.18.67/drivers/tty/serial/amba-pl011.c` | `pl011_int()`, `request_irq(…, pl011_int, …)` | A3 |
| `work/src/linux-6.18.67/drivers/irqchip/irq-gic-v3.c` | `gic_handle_irq()` | A3 |
| `work/src/linux-6.18.67/drivers/tty/hvc/hvc_xen.c` | `dom0_write_console()` → `HYPERVISOR_console_io` | A4 |
| `work/src/xen/xen/include/public/arch-arm.h` | `XEN_HYPERCALL_TAG 0XEA1`, Hypercall-ABI (`x16`, `x0`–`x4`), `GUEST_RAM0_BASE 0x40000000`, `GUEST_GICV3_GICD_BASE 0x03001000` | A4, A5 |
| `work/src/xen/xen/arch/arm/include/asm/p2m.h` | `p2m_type_t`: Wert 5 = `p2m_mmio_direct_c` | A5 |

## Geprüft und *nicht* verwendet

- `https://wiki.xenproject.org/wiki/Xen_ARM_with_Virtualization_Extensions`: Das
  Xen-Wiki blockiert automatisierte Zugriffe, daher ließ sich sein Inhalt nicht
  bestätigen. Nicht zitiert.
