# Lab C3 · NEORV32: UART, exceptions, interrupts, CFU · NEORV32: UART, Exceptions, Interrupts, CFU

**EN:** runs C programs on [NEORV32](https://github.com/stnolting/neorv32) v1.13.9, a
complete RISC-V microcontroller in VHDL, in GHDL with a small self-checking testbench:
UART output, CPU counters, an illegal-instruction exception that emulates C2's `popc`
in a trap handler, a timer interrupt (and an interrupt storm), and finally `popc` in
NEORV32's Custom Functions Unit.
Tutorial: [en/tutorials/c3-neorv32.md](../../en/tutorials/c3-neorv32.md).

**DE:** führt C-Programme auf [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 aus,
einem vollständigen RISC-V-Mikrocontroller in VHDL, in GHDL mit einer kleinen,
selbstprüfenden Testbench: UART-Ausgabe, CPU-Zähler, eine Illegal-Instruction-Exception,
die `popc` aus C2 in einem Trap-Handler emuliert, ein Timer-Interrupt (und ein
Interrupt-Sturm), und zuletzt `popc` in der Custom Functions Unit von NEORV32.
Tutorial: [de/tutorials/c3-neorv32.md](../../de/tutorials/c3-neorv32.md).

```bash
make check && make fetch                    # tools, NEORV32 v1.13.9 · Werkzeuge, NEORV32
make run                                    # fw/hello.c: UART, CPI · 118 instructions in 471 cycles
make run PROG=fw/trap.c                     # popc traps, emulated · 64 traps, 86854 cycles
make run PROG=fw/timer.c                    # timer interrupt every 2000 cycles · alle 2000 Takte
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=500 MAX_CYCLES=3000000   # interrupt storm: FAIL
make wave PROG=fw/timer.c                   # waveform · Waveform (wave.opt)
make where                                  # the CFU file you edit · die CFU-Datei, die du änderst
make run PROG=fw/trap.c CFU=1               # after your change: 0 traps, 1222 cycles · nach deiner Änderung
make diff / make reset / make solution      # your changes / undo / reference · Änderungen / verwerfen / Referenz
```

| File · Datei | |
|---|---|
| `tb_c3.vhdl` | testbench: `neorv32_top` with generics; checks GPIO bit 31 (done) and bits 30..0 (result) · Testbench |
| `fw/lab.h` | UART setup with simulation mode, `lab_done()` (the GPIO contract) · UART-Setup, GPIO-Vertrag |
| `fw/hello.c` | C1's Fibonacci program, measured with `mcycle`/`minstret` · gemessen mit `mcycle`/`minstret` |
| `fw/trap.c` | `popc` (custom-0, funct3 = 5) and its emulation in a trap handler · und seine Emulation |
| `fw/timer.c` | CLINT timer interrupt, `PERIOD` overridable · Timer-Interrupt, `PERIOD` änderbar |
| `wave.opt` | signals for `make wave` · Signale für `make wave` |
| `solution/popc-cfu.patch` | reference change to `rtl/core/neorv32_cpu_alu_cfu.vhd` · Referenzänderung |

The firmware is built by NEORV32's own `sw/common/common.mk` (start-up code, linker
script, drivers, `image_gen`), with the RISC-V GCC from `CROSS` (default
`riscv64-unknown-elf-`). NEORV32 is a shallow git checkout in `work/labs/c3/neorv32`.
**`make clean` deletes it, edits included.**

Die Firmware baut das NEORV32-eigene `sw/common/common.mk` (Start-Code, Linker-Skript,
Treiber, `image_gen`), mit dem RISC-V-GCC aus `CROSS` (Default `riscv64-unknown-elf-`).
NEORV32 ist ein flacher git-Checkout in `work/labs/c3/neorv32`. **`make clean` löscht ihn,
samt Änderungen.**
