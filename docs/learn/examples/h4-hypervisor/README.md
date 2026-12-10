# Lab H4 · The hypervisor · Der Hypervisor

**EN:** a hypervisor of about 300 lines on [NEORV32](https://github.com/stnolting/neorv32)
v1.13.9 in GHDL. The monitor runs in machine mode, the guests in user mode, and PMP
(physical memory protection) lets each guest reach only the program and its own 8 KiB
page. Every way out of a guest (`ecall`, an access fault, an illegal instruction, the
timer) is an exit into the monitor. Four programs measure what that gives and what it
costs: time slices, isolation, a device by trap-and-emulate or by hypercall, and virtual
time. Tutorial: [en/tutorials/h4-hypervisor.md](../../en/tutorials/h4-hypervisor.md).

**DE:** ein Hypervisor aus etwa 300 Zeilen auf [NEORV32](https://github.com/stnolting/neorv32)
v1.13.9 in GHDL. Der Monitor läuft im Machine-Mode, die Gäste im User-Mode, und PMP
(Physical Memory Protection) lässt jeden Gast nur das Programm und seine eigene 8-KiB-Seite
erreichen. Jeder Weg aus einem Gast heraus (`ecall`, ein Zugriffsfehler, ein illegaler
Befehl, der Timer) ist ein Exit in den Monitor. Vier Programme messen, was das bringt und
was es kostet: Zeitscheiben, Isolation, ein Gerät per Trap-and-Emulate oder per Hypercall,
und virtuelle Zeit. Tutorial: [de/tutorials/h4-der-hypervisor.md](../../de/tutorials/h4-der-hypervisor.md).

```bash
make check && make fetch                        # NEORV32 v1.13.9
make run PROG=fw/two.c                          # two guests take turns; a null hypercall: 659 cycles
make run PROG=fw/two.c SLICE=2000               # 10x shorter slices: 847 timer exits instead of 53, 73 % longer
make run PROG=fw/isolate.c                      # guest B reads A's page: stopped by PMP
make run PROG=fw/isolate.c ISOLATION=0          # ... and without isolation: B gets the secret
make run PROG=fw/device.c                       # per character: native 67, emulated 1528, hypercall 820, batched 224
make run PROG=fw/vtime.c SOLO=1                 # guest A alone: its work takes 288036 cycles
make run PROG=fw/vtime.c                        # with guest B busy: A measures 612233
make run PROG=fw/vtime.c VTIME=1                # virtual time: A measures 295592
```

| File · Datei | |
|---|---|
| `tb_h4.vhdl` | testbench: NEORV32 with user mode, 4 PMP regions, CLINT, result check · Testbench |
| `fw/hv.h` | memory layout, hypercall numbers, the guest API, `struct vm` · Speicheraufteilung, Hypercalls, Gast-API |
| `fw/entry.S` | the world switch: save 31 registers, call `hv_trap`, restore, `mret` · der Weltwechsel |
| `fw/monitor.c` | the monitor: hypercalls, UART emulation, virtual time, scheduling, PMP · der Monitor |
| `fw/two.c` | step 1: two guests on one CPU · zwei Gäste auf einer CPU |
| `fw/isolate.c` | step 2: guest B reads guest A's memory · Gast B liest den Speicher von Gast A |
| `fw/device.c` | step 3: a UART for a guest, four ways · ein UART für einen Gast, auf vier Arten |
| `fw/vtime.c` | step 4: real and virtual time · echte und virtuelle Zeit |

`SLICE` (default 20000) sets the time slice in cycles. The expected results assume the
default; step 4's numbers change with it. NEORV32 is a checkout in `work/labs/h4`;
`make clean` deletes it.

`SLICE` (Standard 20000) legt die Zeitscheibe in Takten fest. Die erwarteten Ergebnisse
gelten für den Standardwert; die Zahlen aus Schritt 4 ändern sich mit ihm. NEORV32 liegt
als Checkout in `work/labs/h4`; `make clean` löscht ihn.
