# Lab H2 · Bare metal vs. RTOS · Bare Metal vs. RTOS

**EN:** one job on [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 in four
designs: a super-loop, interrupts, foreground/background, and
[FreeRTOS](https://github.com/FreeRTOS/FreeRTOS-Kernel) with three tasks. The testbench is
the outside world. It raises fast events (deadline 2500 cycles) and slow events (3000
cycles of work) on GPIO inputs, in the same order for every program, and measures each
answer in clock cycles. It also reports the share of the CPU left for background work.
Tutorial: [en/tutorials/h2-baremetal-rtos.md](../../en/tutorials/h2-baremetal-rtos.md).

**DE:** eine Aufgabe auf [NEORV32](https://github.com/stnolting/neorv32) v1.13.9 in vier
Entwürfen: Super-Loop, Interrupts, Foreground/Background und
[FreeRTOS](https://github.com/FreeRTOS/FreeRTOS-Kernel) mit drei Tasks. Die Testbench ist
die Außenwelt. Sie löst schnelle Ereignisse (Deadline 2500 Takte) und langsame Ereignisse
(3000 Takte Arbeit) an GPIO-Eingängen aus, für jedes Programm in derselben Reihenfolge,
und misst jede Antwort in Taktzyklen. Außerdem meldet sie den Anteil der CPU, der für die
Hintergrundarbeit bleibt.
Tutorial: [de/tutorials/h2-bare-metal-und-rtos.md](../../de/tutorials/h2-bare-metal-und-rtos.md).

```bash
make check && make fetch                        # NEORV32 v1.13.9, FreeRTOS-Kernel c47de1b
make run PROG=fw/superloop.c                    # 1 missed deadline, 64 % background
make run PROG=fw/irq.c                          # 2 missed: long handler blocks the fast event
make run PROG=fw/defer.c                        # 0 missed, fast 320..529 cycles
make run PROG=fw/rtos.c                         # 0 missed, fast 1333..2294 cycles, 28 % background
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DANSWER_IN_ISR   # fast 462..1112, 50 % background
make run PROG=fw/defer.c BG_UNIT=20000          # slow event waits up to 27615 cycles
make run PROG=fw/rtos.c BG_UNIT=20000           # slow event: 9793, preemption
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DSWAP_PRIO       # 12 missed: wrong priorities
make size PROG=fw/rtos.c                        # code and RAM · Code und RAM
```

| File · Datei | |
|---|---|
| `tb_h2.vhdl` | testbench: event generator, latency statistics, background share · Testbench |
| `fw/lab.h` | the GPIO contract, `lab_out()` (a critical section), calibrated busy work · GPIO-Vertrag, kritischer Abschnitt |
| `fw/superloop.c` | step 1 · Schritt 1 |
| `fw/irq.c` | step 2: all work in the interrupt handler · alles im Interrupt-Handler |
| `fw/defer.c` | step 3: foreground/background |
| `fw/rtos.c` | steps 4 to 7: FreeRTOS, `-DANSWER_IN_ISR`, `-DSWAP_PRIO` · Schritte 4 bis 7 |
| `fw/rtos/FreeRTOSConfig.h` | FreeRTOS configuration, derived from NEORV32's `sw/example/freeRTOS` · abgeleitet aus NEORV32 |
| `fw/rtos/freertos_risc_v_chip_specific_extensions.h` | from NEORV32's FreeRTOS example (MIT) · aus dem FreeRTOS-Beispiel von NEORV32 |

`BG_UNIT` (default 500) sets the cycles of one background unit, `DEADLINE` (2500) and
`N_FAST` (40) the testbench's deadline and number of fast events. NEORV32 and the
FreeRTOS kernel are checkouts in `work/labs/h2`; `make clean` deletes them.

`BG_UNIT` (Standard 500) legt die Takte einer Hintergrund-Einheit fest, `DEADLINE` (2500)
und `N_FAST` (40) die Deadline und die Zahl der schnellen Ereignisse der Testbench.
NEORV32 und der FreeRTOS-Kernel liegen als Checkouts in `work/labs/h2`; `make clean`
löscht sie.
