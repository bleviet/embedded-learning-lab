# Lab C2 · A custom instruction · Ein eigener Befehl

**EN:** adds `popc rd, rs1` (count the 1-bits) to [arves](https://github.com/ghaiklor/arves)
in the RISC-V custom-0 opcode space, calls it from C with the assembler directive `.insn`
(no change to GCC or binutils) and measures the speed-up against a software loop.
Tutorial: [en/tutorials/c2-a-custom-instruction.md](../../en/tutorials/c2-a-custom-instruction.md).

**DE:** fügt [arves](https://github.com/ghaiklor/arves) im RISC-V-Opcode-Bereich custom-0
den Befehl `popc rd, rs1` hinzu (zählt die 1-Bits), ruft ihn mit der Assembler-Direktive
`.insn` aus C auf (ohne Änderung an GCC oder binutils) und misst die Beschleunigung
gegenüber einer Software-Schleife.
Tutorial: [de/tutorials/c2-ein-eigener-befehl.md](../../de/tutorials/c2-ein-eigener-befehl.md).

```bash
make fetch && make where                    # the VHDL you edit · das VHDL, das du bearbeitest
make run HW=0                               # software loop: PASS, 5043 cycles · Software-Schleife
make run HW=1                               # popc: FAIL until you change the VHDL · FAIL bis zur VHDL-Änderung
make diff                                   # your changes · deine Änderungen
make unit                                   # arves' unit testbenches · Unit-Testbenches von arves
make reset                                  # undo your changes · Änderungen verwerfen
make solution                               # reference solution (after reset) · Referenzlösung (nach reset)
make run PROG=fw/bswap.c EXPECT=1080588971  # the challenge · die Herausforderung
```

| File · Datei | |
|---|---|
| `fw/popcount.c` | 64 pseudo-random words, count their 1-bits; `HW=0` loop, `HW=1` popc via `.insn` · 64 Pseudozufallswörter, 1-Bits zählen |
| `fw/bswap.c` | the challenge: a second custom instruction (funct3 = 001) · die Herausforderung: ein zweiter eigener Befehl |
| `fw/builtin.c` | `__builtin_popcount` for comparing `-march=rv32i` and `-march=rv32i_zbb` · zum Vergleich der beiden `-march` |
| `solution/popc.patch` | reference change to `decoder.vhdl`, `alu.vhdl`, `hart.vhdl` · Referenzänderung |

Start-up code, linker script and testbench come from [`../c1-arves/`](../c1-arves/); the
rules are in [`../arves.mk`](../arves.mk). The CPU you edit is a separate git checkout
in `work/labs/c2/arves`. **`make clean` deletes it, edits included.**

Start-Code, Linker-Skript und Testbench kommen aus [`../c1-arves/`](../c1-arves/); die
Regeln stehen in [`../arves.mk`](../arves.mk). Die CPU, die du bearbeitest, ist ein
eigener git-Checkout in `work/labs/c2/arves`. **`make clean` löscht ihn, samt Änderungen.**
