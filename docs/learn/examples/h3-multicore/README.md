# Lab H3 · Multicore · Mehrkern

**EN:** [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 as a dual-core processor
(`DUAL_CORE_EN`): two RV32IMAC cores share one bus, one program memory and one data
memory. With `CACHES=1` each core gets its own instruction and data cache, and the two
data caches are **not** kept coherent by hardware. Four programs measure what a second
core gives and what it costs: the speedup, a shared counter (plain, atomic, locked),
handing a value from one core to the other, and two counters in one cache block.
Tutorial: [en/tutorials/h3-multicore.md](../../en/tutorials/h3-multicore.md).

**DE:** [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 als Zweikernprozessor
(`DUAL_CORE_EN`): Zwei RV32IMAC-Kerne teilen sich einen Bus, einen Programmspeicher und
einen Datenspeicher. Mit `CACHES=1` bekommt jeder Kern einen eigenen Befehls- und
Datencache, und die Hardware hält die beiden Datencaches **nicht** kohärent. Vier
Programme messen, was ein zweiter Kern bringt und was er kostet: den Speedup, einen
gemeinsamen Zähler (einfach, atomar, mit Lock), die Übergabe eines Werts von einem Kern
zum anderen und zwei Zähler in einem Cache-Block.
Tutorial: [de/tutorials/h3-mehrkern.md](../../de/tutorials/h3-mehrkern.md).

```bash
make check && make fetch                        # NEORV32 v1.13.9
make run PROG=fw/speedup.c                      # speedup 1.49: both cores fetch over one bus
make run PROG=fw/speedup.c CACHES=1             # speedup 1.97
make run PROG=fw/speedup.c KERNEL=memory        # 1.66 (CACHES=1: 1.88)
make run PROG=fw/race.c                         # plain 1000 of 2000, amoadd 2000, lr/sc lock 2000
make run PROG=fw/flag.c                         # no caches: core 1 reads 42
make run PROG=fw/flag.c CACHES=1 MODE=0         # 9999: core 1 never sees the flag (MODE=1: the same)
make run PROG=fw/flag.c CACHES=1 MODE=2         # 42: fences on both sides
make run PROG=fw/flag.c CACHES=1 MODE=3         # 0: atomic flag, but old data
make run PROG=fw/share.c CACHES=1               # a = 1, b = 200: one block, lost updates
make run PROG=fw/share.c CACHES=1 PAD=1         # a = 200, b = 200
```

| File · Datei | |
|---|---|
| `tb_h3.vhdl` | testbench: dual-core NEORV32, `caches` generic, result check · Testbench |
| `fw/lab.h` | starting core 1, `lab_publish()` (`fence rw,rw`), atomic load/store/add · Kern 1 starten, atomare Helfer |
| `fw/speedup.c` | step 1: one job on one core, then on two · Schritt 1 |
| `fw/race.c` | step 2: one counter, two cores · ein Zähler, zwei Kerne |
| `fw/flag.c` | step 3: message passing, `MODE` 0..3 · Nachrichtenübergabe |
| `fw/share.c` | step 4: two counters in one cache block, `PAD=1` · zwei Zähler in einem Block |

`race.c` is meant for `CACHES=0`: with caches, the lock and the counter share one cache
block and the program does not finish (step 4 explains why). NEORV32 is a checkout in
`work/labs/h3`; `make clean` deletes it.

`race.c` ist für `CACHES=0` gedacht: Mit Caches liegen Lock und Zähler im selben
Cache-Block, und das Programm wird nicht fertig (Schritt 4 erklärt, warum). NEORV32 liegt
als Checkout in `work/labs/h3`; `make clean` löscht ihn.
