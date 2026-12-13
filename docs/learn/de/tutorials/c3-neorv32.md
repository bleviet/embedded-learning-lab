# Tutorial C3 · Ein echter RISC-V-Mikrocontroller in VHDL: NEORV32

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 75 Minuten.
> **Du brauchst:** [Tutorial C1](c1-eine-cpu-in-vhdl.md) und [C2](c2-ein-eigener-befehl.md)
> abgeschlossen (dieselben Werkzeuge: GHDL, ein RISC-V-GCC), dazu `make` und einen
> C-Compiler für den Host (`gcc`).
> **Du änderst:** eine VHDL-Datei von NEORV32: 12 Zeilen neu, 1 geändert.

arves (C1, C2) ist ein Lehr-Kern: ein Takt pro Befehl, keine Exceptions, keine
Interrupts, keine Peripherie. **NEORV32** ist ein vollständiger RISC-V-Mikrocontroller in
VHDL: CPU, Speicher, Timer, UART, GPIO und vieles mehr, alles per Generics ausgewählt,
dazu ein Software-Framework mit Start-Code, Treibern und einer Laufzeitumgebung für Traps.
Er steht unter BSD-Lizenz, ist gut dokumentiert und läuft in GHDL. Damit ist er der
Schritt von „wie eine CPU funktioniert“ zu „wie ein Soft-Core-System funktioniert“. In
diesem Tutorial wirst du

1. einen kleinen NEORV32 in deiner eigenen Testbench aufbauen und über seinen UART
   „Hello“ ausgeben;
2. mit den eigenen Zählern der CPU messen, warum sie etwa 4 Takte pro Befehl braucht;
3. das `popc`-Wort aus C2 darauf ausführen: Diesmal **merkt** die CPU es, löst eine
   Illegal-Instruction-Exception aus, und ein Trap-Handler emuliert den Befehl;
4. alle 2000 Takte einen Timer-Interrupt nehmen und herausfinden, wie schnell zu schnell ist;
5. `popc` in die **Custom Functions Unit** (CFU) von NEORV32 einbauen: 0 Traps, 71-mal
   schneller als die Emulation.

Die Schritte 3 und 4 sind die Kapitel
[A4](../erklaerung/a4-privilegstufen-und-exceptions.md) und
[A3](../erklaerung/a3-interrupts.md) auf einer CPU, in die du bis zum letzten Signal
hineinschauen kannst.

![NEORV32 in der Testbench des Labs, und der Weg von C in den Befehlsspeicher](../../img/de/c3-soc.drawio.svg)

---

## Schritt 0 · NEORV32 holen

```bash
cd docs/learn/examples/c3-neorv32
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

Das Makefile klont nur das Release v1.13.9 nach `work/labs/c3/neorv32` und prüft, dass es
genau der Commit ist, mit dem dieses Tutorial getestet wurde. Es ist ein git-Checkout,
wie arves in C2: `make diff` zeigt deine Änderungen, `make reset` verwirft sie.

> **Vorsicht:** `make clean` löscht `work/labs/c3` komplett, samt deiner Änderungen.

## Schritt 1 · Eine Testbench und ein Vertrag

Die Testbench von NEORV32 selbst (`sim/neorv32_tb.vhd`) schaltet fast alles ein: zwei
Kerne, Caches, alle Peripherie, einen JTAG-Test. Das ist ein vollständiger
Regressionstest, braucht aber Minuten für eine Zeile Ausgabe. Dieses Lab hat eine eigene,
kleine Testbench, [`tb_c3.vhdl`](../../examples/c3-neorv32/tb_c3.vhdl). Sie enthält eine
Instanz der Top-Entity, per Generics konfiguriert, wie jeder IP-Core, den du einbindest:

```vhdl
  dut: entity neorv32.neorv32_top
  generic map (
    CLOCK_FREQUENCY  => f_clk,
    TRACE_SIMLOG_EN  => true,      -- write neorv32_trace0.log
    BOOT_MODE_SELECT => 2,         -- start from the pre-initialized IMEM
    RISCV_ISA_Zicntr => true,      -- cycle, instret and time counters
    RISCV_ISA_Xcfu   => cfu,       -- custom functions unit (custom-0/1)
    IMEM_EN          => true,
    IMEM_SIZE        => 16*1024,
    DMEM_EN          => true,
    DMEM_SIZE        => 8*1024,
    IO_GPIO_NUM      => 32,
    IO_CLINT_EN      => true,      -- machine timer
    IO_UART0_EN      => true
  )
```

Jedes nicht aufgeführte Generic behält seinen Default, und der ist „aus“. Das Programm
kommt als VHDL-Package in den Befehlsspeicher (IMEM): Das Makefile von NEORV32,
`sw/common/common.mk`, übersetzt die C-Datei mit Start-Code, Linker-Skript und Treibern,
und sein Werkzeug `image_gen` macht aus dem Ergebnis `neorv32_imem_image.vhd`, eine
Array-Konstante. GHDL analysiert sie zusammen mit dem Prozessor. Zur Laufzeit wird keine
Datei gelesen, anders als bei `firmware.hex` von arves.

Woher weiß die Testbench, dass das Programm fertig ist, und mit welchem Ergebnis? In C1
hat sie in Register a0 geschaut. Hier sagt es das Programm selbst, über ein
Peripheriegerät: [`fw/lab.h`](../../examples/c3-neorv32/fw/lab.h) schreibt
`0x80000000 + Ergebnis` auf den GPIO-Ausgangsport. Bit 31 heißt „fertig“, die Bits 30..0
sind das Ergebnis. Die Testbench wartet auf Bit 31 und vergleicht.

## Schritt 2 · Hello, und was ein Befehl kostet

[`fw/hello.c`](../../examples/c3-neorv32/fw/hello.c) ist das Fibonacci-Programm aus C1,
dazu Textausgabe und eine Messung mit zwei Zählern der CPU: `mcycle` zählt Takte,
`minstret` zählt fertige („retired“) Befehle.

```c
    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i0 = neorv32_cpu_csr_read(CSR_MINSTRET);
    ... das Programm aus C1 ...
    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    uint32_t i1 = neorv32_cpu_csr_read(CSR_MINSTRET);
```

```bash
make run
```

```text
...
neorv32/rtl/core/neorv32_top.vhd:367:5:@0ms:(assertion note): [NEORV32] Processor Configuration: CPU (single-core) IMEM-ROM DMEM CLINT GPIO UART0 SYSINFO 
...
neorv32/rtl/core/neorv32_cpu.vhd:165:5:@0ms:(assertion note): [NEORV32] CPU ISA: rv32ix_zicntr_zicsr_zifencei
...
Hello from NEORV32!
sum = 143
118 instructions in 471 cycles
tb_c3.vhdl:73:5:@173995ns:(report note): result = 143 after 17390 cycles
tb_c3.vhdl:77:5:@173995ns:(report note): PASS
  instruction trace: ../../../../work/labs/c3/neorv32_trace0.log
```

Der Prozessor meldet, was die Generics aus ihm gemacht haben. Die Textzeilen kommen vom
UART. Ein echter UART mit 19200 Baud braucht etwa 0,5 ms pro Zeichen, das sind 50 000
Takte. `lab_uart_setup()` setzt deshalb das Bit für den *Simulationsmodus* des UART
(`UART_CTRL_TX_SIM_EN`): In einer Simulation geht jedes Zeichen, das in den UART
geschrieben wird, direkt auf die Simulator-Konsole. In synthetisierter Hardware lässt sich
das Bit nicht setzen.

Jetzt die Messung: **118 Befehle in 471 Takten**, etwa 4 Takte pro Befehl. Dasselbe
Programm braucht auf arves einen Takt pro Befehl. Ist NEORV32 langsam? Der Trace zeigt,
wo die Takte bleiben. Mit `TRACE_SIMLOG_EN` schreibt die CPU eine Zeile pro fertigem
Befehl; die zweite Spalte zählt Takte. Hier ein Durchlauf der Fibonacci-Schleife und der
erste Befehl des nächsten:

```bash
grep -A7 ' 0x00000268 ' ../../../../work/labs/c3/neorv32_trace0.log | head -7 | cut -c1-80
```

```text
746          3505         0x00000268  0x0047a703  M  lw          x14, 4(x15)
747          3510         0x0000026c  0x0007a683  M  lw          x13, 0(x15)
748          3512         0x00000270  0x00d70733  M  add         x14, x14, x13
749          3517         0x00000274  0x00e7a423  M  sw          x14, 8(x15)
750          3519         0x00000278  0x00478793  M  addi        x15, x15, 4
751          3522         0x0000027c  0xfec796e3  M  bne         x15, x12, -20
752          3531         0x00000268  0x0047a703  M  lw          x14, 4(x15)
```

Sechs Befehle in 26 Takten (3505 bis 3531). Schau auf die Abstände zwischen zwei fertigen
Befehlen: 2 Takte für `add` und `addi`, das ist das Minimum. 5 für Load und Store, die auf
den Datenspeicher warten. Und 9 vor dem ersten Befehl nach dem genommenen Sprung `bne`:
Die CPU verwirft die Befehle, die sie schon geholt hatte, und holt ab dem Sprungziel neu.

Das Datenblatt von NEORV32 nennt das eine „pipelined multi-cycle architecture“: Ein
Front-End holt Befehle in einen kleinen Puffer, und das Back-End führt jeden als Folge von
Mikro-Operationen in einer Zustandsmaschine aus (`dispatch`, dann `execute`, dann eventuell
Speicherzugriff oder Warten). Im besten Fall sind es 2 Takte pro Befehl.

Warum baut man das so? Denk an C2, Schritt 8: In einem Ein-Takt-Kern bestimmt der
langsamste Befehl den Takt für alle. Ein Mehrtakt-Kern tut pro Takt weniger, kann also auf
demselben FPGA mit viel höherer Taktfrequenz laufen, und er braucht weniger Logik. Die
Zustände siehst du in Schritt 5 selbst.

## Schritt 3 · Ein illegaler Befehl, abgefangen und emuliert

[`fw/trap.c`](../../examples/c3-neorv32/fw/trap.c) zählt die 1-Bits der 64 Wörter aus C2
zweimal: mit der Software-Schleife und mit `popc`. Die Kodierung ist die aus C2 mit einer
Änderung, **funct3 = 5**. Warum, siehst du in Schritt 6.

```c
static inline int popc(unsigned int x)
{
    int n;
    __asm__ volatile (".insn r CUSTOM_0, 5, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}
```

```bash
make dis PROG=fw/trap.c | grep -B2 0007d78b
```

```text
    __asm__ volatile (".insn r CUSTOM_0, 5, 0, %0, %1, x0" : "=r"(n) : "r"(x));
     348:	0005a783          	lw	a5,0(a1)
     34c:	0007d78b          	.insn	4, 0x0007d78b
```

**Vorhersage:** In C2 hat arves dieses Wort still als Kopie des vorigen Loads ausgeführt.
Was macht NEORV32?

```bash
make run PROG=fw/trap.c
```

```text
software loop: 1002 bits, 14072 cycles
first trap: mcause=00000002 mepc=0000034c mtval=0007d78b
popc:          1002 bits, 86854 cycles, 64 traps
tb_c3.vhdl:73:5:@1524155ns:(report note): result = 1002 after 152406 cycles
tb_c3.vhdl:77:5:@1524155ns:(report note): PASS
```

Beide Male das richtige Ergebnis, 1002. Aber `popc` hat 64 **Traps** ausgelöst, einen pro
Aufruf. Lies die drei Register, die die CPU beim ersten geschrieben hat. Es sind
Standard-CSRs des RISC-V-Machine-Mode, auf jeder RISC-V-CPU dieselben:

| CSR | Wert | Bedeutung |
|---|---|---|
| `mcause` | `0x00000002` | Bit 31 = 0: eine Exception (kein Interrupt); Code 2: *illegal instruction* |
| `mepc` | `0x0000034c` | die Adresse des auslösenden Befehls: `popc` im Listing oben |
| `mtval` | `0x0007d78b` | das Befehlswort selbst |

Das ist der Exception-Mechanismus aus
[A4](../erklaerung/a4-privilegstufen-und-exceptions.md) in seiner RISC-V-Form: Die CPU
hält das Programm an, sichert, wo es war (`mepc`) und warum (`mcause`), und springt zur
Adresse in `mtvec`. Arm nennt dasselbe eine Exception nach EL1, mit `ESR_EL1` und
`ELR_EL1`.

**Wie hat die CPU es gemerkt?** NEORV32 hat keine Tabelle „bekannter“ custom-0-Befehle. Sie
gibt jeden custom-0-Befehl an ihre Koprozessoren weiter und wartet, dass einer „fertig“
sagt. Niemand antwortet, und ein Watchdog, der *multi-cycle execution monitor*, gibt nach
512 Takten auf und löst die Illegal-Instruction-Exception aus. Das Warten siehst du im
Trace (die dritte Spalte ist die Adresse):

```bash
grep -m1 -B2 TRAP_ENTRY ../../../../work/labs/c3/neorv32_trace0.log | cut -c1-80
```

```text
5943         22181        0x00000348  0x0005a783  M  lw          x15, 0(x11)
5944         22697        0x0000034c  0x0007d78b  M  custom0
5945         22707        0x0000050c  0x34011073  M  csrrw       x0, mscratch, x
```

Der Load ist in Takt 22181 fertig, die Zeile `custom0` erscheint 516 Takte später, und 10
Takte danach führt die CPU den ersten Befehl des Trap-Handlers bei `0x50c` aus. Der Trace
markiert ihn mit `TRAP_ENTRY` am Zeilenende (hier abgeschnitten).

**Wer behandelt den Trap?** `neorv32_rte_setup()` am Anfang von `main()` installiert die
*Laufzeitumgebung* (runtime environment, RTE) von NEORV32: Sie schreibt die Adresse ihres
First-Level-Trap-Handlers nach `mtvec`. Dieser Handler sichert alle Register auf dem
Stack, sucht eine Funktion für den Wert von `mcause` und ruft sie auf. Das Lab installiert
eine für Code 2:

```c
    neorv32_rte_handler_install(TRAP_CODE_I_ILLEGAL, illegal_instruction);
```

```c
static void illegal_instruction(void)
{
    uint32_t inst = neorv32_cpu_csr_read(CSR_MTVAL);
    ...
    if ((inst & 0xfe00707fu) != 0x0000500bu) {   /* not popc: give up */
        neorv32_uart0_printf("unknown instruction %x\n", inst);
        lab_done(0);
    }
    uint32_t rd  = (inst >> 7) & 31;
    uint32_t rs1 = (inst >> 15) & 31;
    neorv32_rte_context_put(rd, popcount_sw(neorv32_rte_context_get(rs1)));
    traps++;
}
```

Der Handler ist ein Decoder in Software. Die Maske behält Opcode, funct3 und funct7;
heißen sie „popc“, schneidet er `rd` und `rs1` heraus, liest den gesicherten Wert von
`rs1` vom Stack, zählt dessen Bits in Software und überschreibt das gesicherte `rd`. Wenn
der Handler zurückkehrt, setzt die RTE `mepc` auf den nächsten Befehl, stellt alle Register
wieder her (mit dem neuen `rd`) und führt `mret` aus, das nach `mepc` springt. Das Programm
läuft weiter, als gäbe es `popc`. Das ist **Befehlsemulation**. Die RISC-V-Spezifikation
nennt sie als Grund, warum `mtval` das Befehlswort enthalten darf: Der Handler muss es
nicht aus dem Speicher laden.

![Ein popc-Wort auf zwei CPUs, mit den Taktnummern aus dem Trace](../../img/de/c3-trap-path.drawio.svg)

Das ist richtig, aber teuer: Jedes `popc` kostet jetzt etwa 1390 Takte und 199 Befehle im
Trap-Handler. Die Zählschleife braucht 86854 Takte statt 14072. Mit Emulation kann eine
CPU ohne eine Erweiterung (ohne Multiplizierer, ohne Gleitkommaeinheit) trotzdem Code
ausführen, der dafür übersetzt wurde, nur langsam. Und genau das konnte arves nicht: Ohne
Exception kommt nie ein Handler an die Reihe.

## Schritt 4 · Ein Timer-Interrupt

[`fw/timer.c`](../../examples/c3-neorv32/fw/timer.c) lässt die Software-Zählschleife noch
einmal laufen, während ein Timer sie alle 2000 Takte unterbricht. Der Timer ist der
**CLINT** von NEORV32: ein 64-Bit-Zähler `mtime`, der Takte zählt, und ein Vergleichsregister
`mtimecmp`. Solange `mtime ≥ mtimecmp` gilt, ist die Interrupt-Leitung `mti` zur CPU aktiv.
Wie beim UART und beim GIC in [A3](../erklaerung/a3-interrupts.md) gibt es mehrere Tore
hintereinander: Die Quelle muss auslösen (`mtimecmp`), dieser Interrupt muss freigegeben
sein (`mie.MTIE`), und Interrupts müssen global freigegeben sein (`mstatus.MIE`):

```c
    neorv32_clint_mtimecmp_set(neorv32_clint_time_get() + PERIOD);   /* first interrupt */
    neorv32_cpu_csr_set(CSR_MIE, 1 << CSR_MIE_MTIE);         /* enable the timer interrupt */
    neorv32_cpu_csr_set(CSR_MSTATUS, 1 << CSR_MSTATUS_MIE);  /* enable interrupts globally */
```

Der Handler schiebt `mtimecmp` eine Periode weiter (das löscht auch den Interrupt) und
notiert, wann und wo der Interrupt getroffen hat:

```c
static void timer_interrupt(void)
{
    if (ticks < LOG) {
        when[ticks]  = neorv32_cpu_csr_read(CSR_MCYCLE);
        where[ticks] = neorv32_cpu_csr_read(CSR_MEPC);
    }
    neorv32_clint_mtimecmp_set(neorv32_clint_mtimecmp_get() + PERIOD);
    ticks++;
}
```

```bash
make run PROG=fw/timer.c
```

```text
bits = 1002, loop took 19499 cycles, 9 interrupts
interrupt 0: mcycle=10473 mepc=00000318
interrupt 1: mcycle=12472 mepc=00000314
interrupt 2: mcycle=14472 mepc=00000338
interrupt 3: mcycle=16472 mepc=00000318
tb_c3.vhdl:73:5:@967145ns:(report note): result = 1002 after 96705 cycles
tb_c3.vhdl:77:5:@967145ns:(report note): PASS
```

Drei Beobachtungen:

- **Das Ergebnis ist immer noch 1002.** Die Schleife wurde 9-mal unterbrochen und hat
  nichts gemerkt: Die RTE hat jedes Register um den Handler herum gesichert und
  wiederhergestellt. Das ist der Vertrag eines Interrupt-Handlers.
- **Die Interrupts liegen 2000 Takte auseinander**, ab dem zweiten exakt (12472, 14472,
  16472), weil der Handler `PERIOD` zu `mtimecmp` addiert und nicht zur aktuellen Zeit.
- **`mepc` ist jedes Mal anders.** Ein Interrupt hat, anders als die Exception in Schritt
  3, nichts mit dem Befehl zu tun, den er trifft. `mepc` ist der nächste Befehl, der nach
  dem Handler ausgeführt wird (`make dis PROG=fw/timer.c` zeigt, dass `0x314`–`0x338` die
  Zählschleife ist). Und `mcause` ist `0x80000007` (Bit 31 = 1 für „Interrupt“, Code 7 für
  „Machine Timer“): der Wert, für den der Handler installiert wurde, `TRAP_CODE_MTI`.

Der Trace zeigt den Moment:

```bash
grep -m1 -B2 TRAP_ENTRY ../../../../work/labs/c3/neorv32_trace0.log | cut -c1-80
```

```text
2182         10203        0x00000338  0xfc079ee3  M  bne         x15, x0, -36
2183         10208        0x00000314  0xfff78613  M  addi        x12, x15, -1
2184         10219        0x00000570  0x34011073  M  csrrw       x0, mscratch, x
```

Die CPU beendet `addi` bei `0x314`, nimmt den Interrupt statt des nächsten Befehls bei
`0x318` und startet den Handler bei `0x570`. Deshalb ist `mepc` = `0x318`.

Was kostet ein Interrupt? Ohne Interrupts brauchte die Schleife 14072 Takte (Schritt 3),
jetzt 19499: etwa 600 Takte für jeden der 9 Interrupts, fürs Sichern und Wiederherstellen
von 31 Registern, das Finden des Handlers und den Handler selbst.

### Vorhersage: Wie schnell ist zu schnell?

Die Periode ist ein C-Makro, das du überschreiben kannst. Erst die **Vorhersage**: Was
passiert mit der Schleifenzeit bei einer Periode von 1000, 700, 600, 500 Takten, wenn
jeder Interrupt etwa 600 kostet?

```bash
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=1000
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=700
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=600 MAX_CYCLES=3000000
make run PROG=fw/timer.c EXTRA_CFLAGS=-DPERIOD=500 MAX_CYCLES=3000000
```

| `PERIOD` | Takte der Schleife | Interrupts | |
|---|---|---|---|
| (keine, Schritt 3) | 14072 | 0 | |
| 2000 | 19499 | 9 | |
| 1000 | 32780 | 32 | 2,3× langsamer |
| 700 | 81716 | 116 | 5,8× langsamer |
| 600 | 424700 | 708 | 30× langsamer, und die Interrupts liegen jetzt 630 Takte auseinander, nicht 600 |
| 500 | wird nie fertig | | `FAIL: no result after 3000000 cycles` |

Bei 500 zeigt der Trace das erste `TRAP_ENTRY` in Takt 8720 und danach nur noch
Handler-Code: Jeder Handler dauert länger als die Periode. Wenn `mret` zurückkehrt, ist
der nächste Interrupt schon anhängig, und die CPU nimmt ihn, bevor sie auch nur einen
Befehl von `main()` ausführt. Das ist ein **Interrupt-Sturm**, und deshalb halten echte
Treiber ihre Handler kurz und geben die Arbeit weiter (an eine Bottom Half, einen Thread
oder DMA).

## Schritt 5 · Optional: im Waveform zuschauen

```bash
make wave PROG=fw/timer.c
gtkwave ../../../../work/labs/c3/wave.ghw
```

[`wave.opt`](../../examples/c3-neorv32/wave.opt) zeichnet einige Signale des CLINT und des
Steuerwerks der CPU auf. Achte auf:

- `mti`, die Timer-Interrupt-Leitung vom CLINT, und `mtime_lo`, den Zähler;
- `exec`, einen Record: Klapp ihn auf und füg `state` hinzu. Du siehst die
  Zustandsmaschine aus Schritt 2 (`s_dispatch`, `s_execute`, `s_mem_req`, `s_mem_rsp`,
  `s_branch`, …);
- nachdem `mti` steigt und Interrupts freigegeben sind: `irq_fire`, dann
  `state = s_trap_enter` mit `env_enter = '1'`, und `exec.pc` springt nach `0x570`.

Für Schritt 3 zeichnest du stattdessen `PROG=fw/trap.c` auf und schaust, wie
`monitor_cnt` zählt, solange der Zustand `s_alu_wait` ist: Das ist der Watchdog.

## Schritt 6 · popc in Hardware: die Custom Functions Unit

NEORV32 hat einen vorbereiteten Platz für eigene Befehle: die **CFU**,
`rtl/core/neorv32_cpu_alu_cfu.vhd`. Mit `RISCV_ISA_Xcfu => true` reicht die CPU ihr
custom-0- und custom-1-Befehle weiter, über eine kleine Schnittstelle:

| Port | Richtung | Bedeutung |
|---|---|---|
| `start_i` | in | Puls für einen Takt: ein Befehl für dich |
| `inst_i` | in | das Befehlswort (`funct3` und `funct7` wählen deine Operation) |
| `rs1_i`, `rs2_i` | in | die Werte der Quellregister |
| `result_o` | out | dein Ergebnis, wird nach `rd` geschrieben |
| `valid_o` | out | '1' = fertig. Nie '1' = illegaler Befehl (der Watchdog aus Schritt 3) |

Die CFU bringt ein Beispiel mit: einen XTEA-Verschlüsselungsbeschleuniger, der custom-0 mit
**funct3 = 0 bis 4** belegt. Deshalb benutzt unser `popc` funct3 = 5. Jedes andere funct3
landet in `when others`, und das lässt `valid_o` auf '0'.

**Vorhersage:** Was passiert, wenn du die CFU einschaltest, sie aber noch nicht änderst?

```bash
make run PROG=fw/trap.c CFU=1
```

```text
software loop: 1002 bits, 14072 cycles
first trap: mcause=00000002 mepc=0000034c mtval=0007d78b
popc:          1002 bits, 86854 cycles, 64 traps
```

Genau wie ohne CFU: Die CFU bekommt den Befehl, kennt funct3 = 5 nicht, sagt nie `valid`,
und der Watchdog löst die Exception aus. Jetzt fügst du die Operation hinzu. Öffne die Datei, die
`make where` ausgibt. Füg nach `xtea_init_c` eine Konstante ein:

```vhdl
  constant popc_c        : std_ulogic_vector(2 downto 0) := "101"; -- lab C3: population count
```

Der Ergebnis-Multiplexer ist der Prozess `result_select`. Er liest jetzt auch `rs1_i`
(in die Sensitivitätsliste aufnehmen) und braucht eine Variable:

```vhdl
  result_select: process(itype, funct3, imm12, xtea, key_mem, rs1_i)
    variable ones : natural range 0 to 32;
```

Und die Operation, vor `when others`:

```vhdl
        when popc_c => -- lab C3: popc rd, rs1 = number of 1-bits in rs1
          ones := 0;
          for i in 0 to 31 loop
            if rs1_i(i) = '1' then
              ones := ones + 1;
            end if;
          end loop;
          result_o <= std_ulogic_vector(to_unsigned(ones, 32));
          valid_o  <= '1'; -- pure-combinatorial, done in the same cycle
```

Das ist der Addiererbaum aus C2, mit einem Unterschied: Er setzt auch `valid_o <= '1'`,
im selben Takt. Eine Mehrtakt-Operation (wie XTEA) würde `valid_o` später aus einem Register
setzen.

```bash
make diff
```

```text
 rtl/core/neorv32_cpu_alu_cfu.vhd | 13 ++++++++++++-
 1 file changed, 12 insertions(+), 1 deletion(-)
```

(Kommst du nicht weiter: `make reset && make solution` spielt die Referenzversion ein.)

```bash
make run PROG=fw/trap.c CFU=1
```

```text
software loop: 1002 bits, 14072 cycles
popc:          1002 bits, 1222 cycles, 0 traps
tb_c3.vhdl:73:5:@485555ns:(report note): result = 1002 after 48546 cycles
tb_c3.vhdl:77:5:@485555ns:(report note): PASS
```

**Dasselbe Programm-Binary**, drei CPUs:

| CPU | `popc` ist … | Zählschleife |
|---|---|---|
| NEORV32, Software-Schleife (kein `popc`) | nicht benutzt | 14072 Takte |
| NEORV32 ohne CFU, oder CFU ohne deine Änderung | ein illegaler Befehl, vom Trap-Handler emuliert | 86854 Takte, 64 Traps |
| NEORV32 mit deiner CFU-Änderung | von der CFU ausgeführt | **1222 Takte**, 0 Traps |

71-mal schneller als die Emulation, 11,5-mal schneller als die Software-Schleife. Und
`make run PROG=fw/trap.c CFU=0` funktioniert weiterhin: Dem Programm ist egal, ob `popc`
Hardware ist oder emuliert wird, es wird nur schneller. So kann ein Trap-Handler Software
über verschiedene CPU-Varianten hinweg kompatibel halten.

Vergleich die Arbeit mit C2: In arves hast du drei Dateien geändert (Decoder, ALU, Kern),
weil nichts für neue Befehle vorbereitet war. NEORV32 erledigt Dekodierung, Operanden
holen, Zurückschreiben und die Exception für unbekannte Operationen selbst; du lieferst
nur die Operation.

## Was du erreicht hast

- Du hast einen NEORV32 aus Generics gebaut, C dafür mit seinem Software-Framework
  übersetzt und das Ergebnis über einen GPIO-Vertrag geprüft.
- Du hast CPI mit `mcycle` und `minstret` gemessen und gesehen, warum eine Mehrtakt-CPU
  etwa 4 Takte pro Befehl braucht.
- Du hast gesehen, wie eine CPU einen unbekannten Befehl erkennt, hast `mcause`, `mepc`
  und `mtval` gelesen und den Befehl in einem Trap-Handler emuliert.
- Du hast Timer-Interrupts genommen, gesehen, dass der unterbrochene Code nichts merkt, und
  die CPU in einen Interrupt-Sturm getrieben.
- Du hast der CFU von NEORV32 in einer Datei einen Befehl hinzugefügt und dasselbe Binary
  71-mal schneller gemacht.

## Prüfe dein Verständnis

<details>
<summary>1. Die Exception in Schritt 3 hat mepc = der popc-Befehl; der Interrupt in Schritt 4 hat mepc = der nächste Befehl. Warum der Unterschied?</summary>

Eine Exception wird von einem Befehl ausgelöst, der nicht fertig wurde. Der Handler muss
wissen, welcher es war, um ihn zu reparieren (hier: zu emulieren) und dann zu überspringen;
deshalb addiert die RTE bei Exceptions 4 zu `mepc`. Ein Interrupt kommt von außen,
zwischen zwei Befehlen; der unterbrochene Befehl ist fertig, also muss die CPU mit dem
nächsten weitermachen, und dorthin zeigt `mepc`. Bei Interrupts lässt die RTE `mepc`
unverändert.
</details>

<details>
<summary>2. Warum liest der Trap-Handler rs1 mit neorv32_rte_context_get(), statt das Register direkt zu benutzen?</summary>

Wenn der C-Handler läuft, haben die RTE und der übersetzte Handler-Code die Register schon
für ihre eigene Arbeit benutzt. Die Werte der Anwendung stehen nur noch in dem
Stack-Frame, den die RTE beim Eintritt gesichert hat. Ebenso muss das Ergebnis in diesen
Frame, weil die RTE die Register vor `mret` daraus wiederherstellt.
</details>

<details>
<summary>3. Der Watchdog wartet 512 Takte. Warum hat NEORV32 keine Liste illegaler custom-0-Befehle?</summary>

Weil die CPU nicht weiß, was in der CFU steckt: Es ist dein Modul, und du kannst es
komplett ersetzen. Nur die CFU weiß, welche Kombinationen von `funct3`/`funct7` sie
umsetzt, also entscheidet sie, indem sie antwortet oder nicht. Der Timeout schützt außerdem
vor einem Koprozessor, der hängt.
</details>

<details>
<summary>4. In deinem FPGA-Design löst ein Sensor alle 5 µs einen Interrupt aus, und die CPU läuft mit 100 MHz. Was sagt dir Schritt 4?</summary>

5 µs bei 100 MHz sind 500 Takte: die PERIOD, die in Schritt 4 nie fertig wurde. Mit einem
Handler von etwa 600 Takten kommt diese CPU überhaupt nicht hinterher. Möglichkeiten: ein
kürzerer Handler (weniger Register sichern, weniger tun), eine schnellere
CPU-Konfiguration, oder Hardware, die die Daten ohne CPU sammelt (ein FIFO oder DMA) und
einmal pro Block unterbricht.
</details>

**Als Nächstes:** zurück zum [Lernpfad](../../README.de.md). Die Teile A3 und A4 erklären
dieselben Mechanismen auf Arm, wo Xen und Linux sie benutzen.

## Quellen

- NEORV32-Datenblatt <https://stnolting.github.io/neorv32/>, Abschnitte:
  [Architektur](https://stnolting.github.io/neorv32/#_architecture) („pipelined
  multi-cycle architecture“),
  [CPU-ALU](https://stnolting.github.io/neorv32/#_cpu_arithmetic_logic_unit)
  (Multi-Cycle Execution Monitor),
  [Custom Functions Unit](https://stnolting.github.io/neorv32/#_custom_functions_unit_cfu),
  [CLINT](https://stnolting.github.io/neorv32/#_core_local_interruptor_clint),
  [UART0](https://stnolting.github.io/neorv32/#_primary_universal_asynchronous_receiver_and_transmitter_uart0)
  (Simulationsmodus), [Trace Logger](https://stnolting.github.io/neorv32/#_trace_logger),
  [Laufzeitumgebung](https://stnolting.github.io/neorv32/#_neorv32_runtime_environment)
- NEORV32 User Guide <https://stnolting.github.io/neorv32/ug/>: GHDL-Simulation,
  Übersetzen von Anwendungsprogrammen
- NEORV32-Release v1.13.9: <https://github.com/stnolting/neorv32/releases/tag/v1.13.9>
- RISC-V ISA Manuals, Volume II (privileged), Kapitel „Machine-Level ISA“: `mcause`,
  `mepc`, `mtval`, `mtime`/`mtimecmp`, `MRET`.
  <https://docs.riscv.org/reference/isa/v20260120/priv/machine.html>

Alle am 2026-12-09 online geprüft; siehe [Quellen](../quellen.md).
