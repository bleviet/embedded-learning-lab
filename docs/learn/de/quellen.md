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
