# Lab C1 · C code on a CPU written in VHDL · C-Code auf einer CPU in VHDL

**EN:** runs a C program, compiled with a standard RISC-V GCC, on
[arves](https://github.com/ghaiklor/arves) (an educational RV32I core in VHDL) in GHDL.
A self-checking testbench prints one line per clock cycle and checks the result.
Tutorial: [en/tutorials/c1-a-cpu-in-vhdl.md](../../en/tutorials/c1-a-cpu-in-vhdl.md).

**DE:** führt ein C-Programm, übersetzt mit einem normalen RISC-V-GCC, auf
[arves](https://github.com/ghaiklor/arves) (ein RV32I-Lern-Core in VHDL) in GHDL aus.
Eine selbstprüfende Testbench gibt eine Zeile pro Taktzyklus aus und prüft das Ergebnis.
Tutorial: [de/tutorials/c1-eine-cpu-in-vhdl.md](../../de/tutorials/c1-eine-cpu-in-vhdl.md).

```bash
make check                                  # tools · Werkzeuge
make run                                    # fw/prog.c, expects a0 = 143 · erwartet a0 = 143
make run PROG=fw/addi.S EXPECT=1000         # the arves README example · das Beispiel aus dem README
make wave                                   # + waveform · + Waveform: work/labs/c1/wave.ghw
make dis                                    # disassembly · Disassembly
make help                                   # all targets and variables · alle Targets und Variablen
```

| File · Datei | |
|---|---|
| `tb_c1.vhdl` | testbench: probes the core with VHDL-2008 external names, trace, PASS/FAIL · Testbench: Sonden per External Names, Trace, PASS/FAIL |
| `wave.opt` | the signals written to the waveform · die Signale in der Waveform |
| `fw/start.S` | reset code: stack pointer, `call main`, `j .` · Reset-Code |
| `fw/prog.c` | the C program (Fibonacci) · das C-Programm |
| `fw/arves.ld` | linker script = memory map, with checks · Linker-Skript = Adresskarte, mit Prüfungen |
| `fw/addi.S` | five `addi` instructions · fünf `addi`-Befehle |
| `fw/limit-const.c`, `fw/limit-mul.c` | two programs that don't fit this CPU (step 6) · zwei Programme, die nicht zu dieser CPU passen (Schritt 6) |

arves is downloaded at a fixed commit into `work/labs/c1/arves` (not part of this
repository). Its `rom.vhdl` uses the identifier `line` for a variable of type `line`,
which VHDL-2008 rejects; the Makefile uses a copy with that one name changed.

arves wird auf einem festen Commit nach `work/labs/c1/arves` heruntergeladen (nicht Teil
dieses Repositorys). Seine `rom.vhdl` benennt eine Variable vom Typ `line` ebenfalls
`line`, was VHDL-2008 ablehnt; das Makefile nimmt eine Kopie, in der nur dieser Name
geändert ist.
