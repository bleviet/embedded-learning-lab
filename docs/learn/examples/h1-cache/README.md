# Lab H1 · The cache · Der Cache

**EN:** runs C programs on [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 with
its data cache in front of a slow external memory that the testbench models (40 cycles
for the first word of an access, 1 for each further word of a burst). The memory is
visible twice: at `0x4000_0000` through the cache and at `0xF000_0000` around it. The
testbench can also act as a DMA device on that memory.
Tutorial: [en/tutorials/h1-cache.md](../../en/tutorials/h1-cache.md).

**DE:** führt C-Programme auf [NEORV32](https://github.com/stnolting/neorv32) v1.13.9
aus, mit dessen Datencache vor einem langsamen externen Speicher, den die Testbench
nachbildet (40 Takte für das erste Wort eines Zugriffs, 1 für jedes weitere Wort eines
Bursts). Der Speicher ist zweimal sichtbar: bei `0x4000_0000` durch den Cache und bei
`0xF000_0000` an ihm vorbei. Die Testbench spielt außerdem ein DMA-Gerät auf diesem
Speicher.
Tutorial: [de/tutorials/h1-der-cache.md](../../de/tutorials/h1-der-cache.md).

```bash
make check && make fetch                 # tools, NEORV32 v1.13.9 · Werkzeuge, NEORV32
make run PROG=fw/sum.c                   # uncached / cold / warm: 56 / 21 / 15 cycles per load
make run PROG=fw/stride.c                # 16 to 128 misses for 128 loads · Misses für 128 Ladebefehle
make run PROG=fw/workset.c               # the cliff above 1 KiB, conflict misses · Kante über 1 KiB
make run PROG=fw/stale.c                 # stale data next to a DMA device · veraltete Daten
make run PROG=fw/sum.c DCACHE=0          # without a data cache · ohne Datencache
make run PROG=fw/stride.c DC_BLOCKS=16 DC_BLOCK=64 EXPECT=128   # another cache shape · andere Form
```

| Variable | Default | |
|---|---|---|
| `DCACHE` | 1 | 0 = processor without data cache · Prozessor ohne Datencache |
| `DC_BLOCKS`, `DC_BLOCK` | 32, 32 | cache blocks and bytes per block · Cache-Blöcke und Byte pro Block |
| `LAT` | 40 | cycles for the first word of an access · Takte für das erste Wort eines Zugriffs |

| File · Datei | |
|---|---|
| `tb_h1.vhdl` | testbench: `neorv32_top` with d-cache and XBUS; slow memory, DMA device, result check · Testbench |
| `fw/lab.h` | `CACHED`/`UNCACHED`, `MEASURE()` (cycles, instructions, misses, wait cycles), clean/invalidate with `fence`, `lab_dma()` |
| `fw/sum.c` | step 1: one loop uncached, cold, warm · Schritt 1 |
| `fw/stride.c` | step 2: spatial locality · Schritt 2: räumliche Lokalität |
| `fw/workset.c` | step 3: working set, conflict misses · Schritt 3: Working Set, Konflikt-Misses |
| `fw/stale.c` | step 4: coherency with a DMA device · Schritt 4: Kohärenz mit einem DMA-Gerät |

The firmware is built by NEORV32's own `sw/common/common.mk`, as in lab C3. NEORV32 is a
shallow git checkout in `work/labs/h1/neorv32`; `make clean` deletes it.

Die Firmware baut das NEORV32-eigene `sw/common/common.mk`, wie in Lab C3. NEORV32 ist
ein flacher git-Checkout in `work/labs/h1/neorv32`; `make clean` löscht ihn.
