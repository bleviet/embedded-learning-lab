# Tutorial H4 · Der Hypervisor: zwei Gäste auf einer CPU

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares
> Ergebnis.
> **Zeit:** etwa 90 Minuten (jede Simulation dauert bis zu zwei Minuten).
> **Du brauchst:** [Tutorial C3](c3-neorv32.md) abgeschlossen (dieselben Werkzeuge: GHDL,
> ein RISC-V-GCC, `make`, ein Host-`gcc`); die Trap-Behandlung aus C3 und
> [A4](../erklaerung/a4-privilegstufen-und-exceptions.md) (Privilegstufen) sind die
> Grundlage dieses Labors. [H0 §11](../erklaerung/h0-wie-wir-hierher-kamen.md#11-der-hypervisor-1967-wieder-20032011)
> erzählt die Geschichte, und [Tutorial 1](t1-erster-boot.md) bootet das Original: Xen.
> **Du bearbeitest:** nichts. Du liest etwa 300 Zeilen Hypervisor, führst vier Programme
> aus und schaltest Optionen mit `make`-Variablen um.

Tutorial 1 hat Xen gebootet, und dom0 und ein Gast liefen nebeneinander auf einem
emulierten Board. H0 hat die Geschichte in einer Zeile erzählt: eine Privilegstufe mehr,
unter den Betriebssystemen, die jedem Gast eine eigene Maschine gibt. Und H0 hat den Preis
genannt: zweistufige Adressübersetzung, virtuelle Geräte und Aufwand bei jedem Exit zum
Hypervisor. Xen ist viel zu groß, um ihm bei der Arbeit zuzusehen. Dieses Tutorial baut
einen Hypervisor, der klein genug ist, um ihn in einem Rutsch zu lesen, auf NEORV32 in
GHDL, und misst jeden Teil dieses Preises in Taktzyklen.

Der Hypervisor heißt hier **Monitor**, der klassische Name (ein „Virtual Machine
Monitor“). Er läuft im Machine-Mode (M) von RISC-V; die Gäste laufen im User-Mode (U).
Physical Memory Protection (**PMP**) entscheidet, was ein Gast anfassen darf. Alles
andere, jedes `ecall`, jeder verbotene Zugriff, jeder verbotene Befehl, jeder Timer-Tick,
führt per Trap in den Monitor. So ein Trap ist ein **Exit**: Der Gast hält an, der Monitor
läuft, und der Monitor entscheidet, was der Gast sieht.

1. **Zwei Gäste, eine CPU:** Der Monitor gibt jedem Gast Zeitscheiben. Was kostet ein
   Exit?
2. **Isolation:** Gast B liest den Speicher von Gast A.
3. **Ein Gerät für einen Gast:** ein unveränderter Treiber (Trap-and-Emulate) gegen
   Hypercalls (Paravirtualisierung).
4. **Wessen Zeit?** Ein Gast misst seine eigene Arbeit, während der andere Gast läuft.

![Das Labor: der Monitor im Machine-Mode, zwei Gäste im User-Mode, PMP dazwischen](../../img/de/h4-lab-setup.drawio.svg)

---

## Schritt 0 · Das Labor holen

```bash
cd docs/learn/examples/h4-hypervisor
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

### Die Hardware

[`tb_h4.vhdl`](../../examples/h4-hypervisor/tb_h4.vhdl) baut einen einzelnen NEORV32-Kern
mit zwei Eigenschaften, die C3 nicht brauchte:

- `RISCV_ISA_U => true`: **User-Mode**. Code im User-Mode kommt nicht an die Steuer- und
  Statusregister des Machine-Mode (`mstatus`, `mtvec`, die PMP-Register), und er kann kein
  `mret` ausführen. Beides zu versuchen ist eine Illegal-Instruction-Exception, die im
  Machine-Mode behandelt wird.
- `PMP_NUM_REGIONS => 4`, `PMP_TOR_MODE_EN => true`: **Physical Memory Protection**. Jede
  Region ist ein Adressbereich mit Rechten (lesen, schreiben, ausführen). Für Code im
  User-Mode ist ein Zugriff, den keine Region erlaubt, ein Access Fault, ebenfalls im
  Machine-Mode behandelt. Der Machine-Mode selbst wird durch diese Regionen nicht
  eingeschränkt.

Das DMEM hat 32 KiB. Der Monitor nutzt die ersten 16 KiB für seine Daten und Stacks;
jeder Gast bekommt eine Seite von 8 KiB, bei `0x8000_4000` (A) und `0x8000_6000` (B).

Mehr Hardware braucht ein Hypervisor auf so einer CPU nicht: eine Stufe, an die die Gäste
nicht herankommen, und einen Weg, sie in ihrem Speicher zu halten. Das Diagramm oben
zeigt die Speicherkarte. Achte auf die letzte Spalte: was der User-Mode darf. Nichts im
Speicher des Monitors, nichts im IO-Bereich, und im DMEM nur die eigene Seite.

### Der Monitor

Die Firmware des Labors hat zwei Teile: den Monitor
([`fw/monitor.c`](../../examples/h4-hypervisor/fw/monitor.c) und
[`fw/entry.S`](../../examples/h4-hypervisor/fw/entry.S)), für jeden Schritt derselbe,
und ein Programm pro Schritt, das die Gäste definiert. Ein Gast ist eine C-Funktion, die
einen Zeiger auf ihre Seite bekommt und nur lokale Variablen und diese Seite benutzen
darf:

```c
const struct guest_def lab_guests[] = {{"A", guest_a}, {"B", guest_b}};
```

Für jeden Gast führt der Monitor eine `struct vm` ([`fw/hv.h`](../../examples/h4-hypervisor/fw/hv.h)):
die 32 Register und den pc, die Seite des Gasts, seinen Zustand, Zähler. Diese Struktur
ist die **virtuelle CPU** des Gasts: Solange der Gast nicht läuft, wohnen seine Register
dort. Einen Gast zu starten heißt, seinen pc, seinen Stack-Pointer (das obere Ende seiner
Seite) und `a0` (seine Seite) einzutragen und dann mit `mret` hineinzuspringen, wie der
Trap-Handler in C3, aber mit `mstatus.MPP` auf User-Mode.

Das Herz des Monitors ist `entry.S`, der **Weltwechsel** (World Switch). Wenn ein Gast
trappt, springt die CPU im Machine-Mode zu `hv_trap_entry`. `mscratch` hält die Adresse
der `struct vm` des laufenden Gasts:

```asm
hv_trap_entry:
    csrrw t6, mscratch, t6          /* t6 = &vm, mscratch = the guest's t6 */
    sw x1,   4(t6)                  /* ... all 31 registers ... */
    csrr t5, mepc
    sw t5, 128(t6)                  /* and the pc */
    la sp, hv_stack + 2048          /* the monitor's own stack */
    mv a0, t6
    call hv_trap                    /* a0 = the struct vm to run next */
hv_enter:
    ...                             /* restore 31 registers of THAT guest, mret */
```

`hv_trap()` in `monitor.c` sieht sich `mcause` an und behandelt den Exit. Es gibt die
`struct vm` zurück, die als Nächstes laufen soll: denselben Gast oder den anderen. Ist es
der andere, setzt die CPU jetzt ein anderes Programm fort, mit anderen Registern und einer
anderen Sicht auf den Speicher. So teilt ein Hypervisor eine CPU, und es ist der
Trap-Handler aus C3 mit einer Änderung: Die Register werden pro Gast gesichert statt auf
einem Stack.

---

## Schritt 1 · Zwei Gäste, eine CPU

[`fw/two.c`](../../examples/h4-hypervisor/fw/two.c): Gast A zählt Primzahlen, Gast B
zählt Collatz-Schritte. Sie geben über **Hypercalls** aus, den Weg eines Gasts, den
Hypervisor um einen Dienst zu bitten. In diesem Labor ist ein Hypercall ein `ecall` mit
der Dienstnummer in `a7`, so wie Systemaufrufe unter Linux auf RISC-V funktionieren. Der
Monitor stellt den Machine-Timer so, dass er alle 20 000 Takte unterbricht (`SLICE`), und
wechselt dann den Gast. Keiner der beiden Gäste enthält Code dafür.

Gast A macht zuerst einen **leeren Hypercall**, einen Aufruf, der nichts tut. Monitor und
Gast lesen denselben Taktzähler, also kann der Monitor melden, wann er die Kontrolle bekam
und wann er fertig war.

```bash
make run PROG=fw/two.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] a null hypercall took 659 cycles: in 350, monitor 74, out 235
[B] 50 numbers done
[A] 50 primes so far
[B] 100 numbers done
[B] 150 numbers done
[A] 100 primes so far
[B] 200 numbers done
[B] 250 numbers done
[B] 300 numbers done
[A] 150 primes so far
[A] 200 primes so far
[monitor] all guests finished, 34 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     37     19      0      0      0       695176
[monitor] guest B     16     13      0      0      0       306978
[monitor] results: A = 239 primes, B = 14167 Collatz steps
tb_h4.vhdl:74:5:@12756905ns:(report note): result = 14406 after 1275681 cycles
tb_h4.vhdl:77:5:@12756905ns:(report note): PASS
```

Die Zeilen der Gäste sind verschränkt, obwohl jeder Gast eine gerade Schleife läuft: Der
Monitor wechselt zwischen ihnen. Die Tabelle zählt die Exits jedes Gasts nach Art;
`cycles run` ist die Zeit, die jeder Gast die CPU tatsächlich hatte.

Der leere Hypercall ist die Zahl, die du dir merken solltest: **659 Takte, um nichts zu
tun**. 350 hinein (der Trap, 31 Register sichern, der Stack des Monitors, die Ursache
lesen), 74 für die eigentliche Arbeit des Monitors, 235 hinaus (31 Register
wiederherstellen, `mret`). 89 % eines Exits sind der Weltwechsel selbst: 64 Wörter, die
zwischen Registern und Speicher bewegt werden, vor und nach ein paar Befehlen echter
Arbeit.

![Was ein Exit kostet: ein leerer Hypercall, geteilt in rein, Arbeit und raus; und ein Zeichen auf vier Arten ausgegeben](../../img/de/h4-exit-cost.drawio.svg)

Jetzt sag voraus: Mit zehnmal kürzeren Zeitscheiben, um wie viel länger dauert dieselbe
Arbeit?

```bash
make run PROG=fw/two.c SLICE=2000
```

<details>
<summary>Ausgabe (nur die Zeilen des Monitors)</summary>

```text
[monitor] 2 guest(s), slice 2000 cycles, isolation on, virtual time off
[monitor] all guests finished, 582 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A    557     19      0      0      0       941158
[monitor] guest B    290     13      0      0      0       436474
[monitor] results: A = 239 primes, B = 14167 Collatz steps
tb_h4.vhdl:74:5:@22052745ns:(report note): result = 14406 after 2205265 cycles
tb_h4.vhdl:77:5:@22052745ns:(report note): PASS
```

Dieselbe Arbeit brauchte 2 205 265 Takte statt 1 275 681, 73 % länger. Die Gäste hatten 847 Timer-Exits statt 53, und jeder zusätzliche kostete etwa 1170 Takte: der Exit selbst, das Umschalten der PMP-Regionen und das Stellen des nächsten Timers.
</details>

Das ist ein echter Zielkonflikt in jedem Hypervisor und jedem Betriebssystem: Kurze
Scheiben lassen jeden Gast schneller reagieren, lange Scheiben verschwenden weniger mit
Wechseln. Die Scheduler von Xen haben genau so einen Parameter (bei credit2
`ratelimit_us`, die kürzeste Zeit, die eine vCPU läuft, bevor sie verdrängt werden kann).

---

## Schritt 2 · Isolation

[`fw/isolate.c`](../../examples/h4-hypervisor/fw/isolate.c): Gast A legt ein Geheimnis in
seine Seite und arbeitet weiter. Gast B liest die Seite von A:

```c
uint32_t v = *(volatile uint32_t *)GUEST_A_BASE;   /* 0x8000_4000 */
```

```bash
make run PROG=fw/isolate.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] my secret is in my page at 0x80004000
[B] reading guest A's page at 0x80004000
[monitor] guest B stopped: load access fault at 0x80004000 at pc 0x00000c88
[A] done, still running
[monitor] all guests finished, 2 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     20      3      0      0      0       371887
[monitor] guest B      0      1      0      0      1         1588
tb_h4.vhdl:74:5:@5833295ns:(report note): result = 1 after 583320 cycles
tb_h4.vhdl:77:5:@5833295ns:(report note): PASS
```

Das Laden von B hat nichts geliefert. PMP hatte keine Region, die es erlaubte, also hat
die CPU einen **Load Access Fault** ausgelöst, mit der Adresse in `mtval`; der Monitor hat
Gast B angehalten, und Gast A lief weiter. Das ist die Aufgabe des Hypervisors in einem
Satz: Ein Gast kann sich selbst kaputt machen, aber nicht seinen Nachbarn.

Wie macht der Monitor das? Er hält eine PMP-Region pro laufendem Gast: Bei jedem Wechsel
von A zu B schreibt er die Regionen 1 und 2 neu, sodass sie die Seite von B abdecken
(`pmp_map()` in `monitor.c`). Führe jetzt dasselbe Programm mit `ISOLATION=0` aus; dann
gibt der Monitor beiden Gästen eine Region über beide Seiten:

```bash
make run PROG=fw/isolate.c ISOLATION=0
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation off, virtual time off
[A] my secret is in my page at 0x80004000
[B] reading guest A's page at 0x80004000
[B] got 6210279
[A] done, still running
[monitor] all guests finished, 2 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     20      3      0      0      0       371891
[monitor] guest B      0      5      0      0      0         3941
tb_h4.vhdl:74:5:@5776085ns:(report note): result = 6210279 after 577599 cycles
tb_h4.vhdl:77:5:@5776085ns:(report note): PASS
```

6210279 ist `0x5EC2E7`, das Geheimnis von A. Ohne den Speicherschutz ist eine „virtuelle
Maschine“ nur ein Programm in einem gemeinsamen Adressraum, und die Buchführung des
Hypervisors schützt nichts. Erst die Prüfung in Hardware bei jedem Zugriff macht die
Trennung echt.

Auf Arm macht Xen dasselbe mit **Stage-2-Übersetzung**
([A5](../erklaerung/a5-virtueller-speicher-und-mmu.md)): Jeder Gast hat seine eigene
Übersetzungstabelle von gast-physischen zu echten Adressen, und Xen schaltet die Tabelle
(`VTTBR_EL2`) um, wenn es den Gast wechselt. Das ist der erste Preis in der Liste von H0,
die zweistufige Übersetzung: flexibler als die wenigen Regionen von PMP, und bezahlt mit
einem weiteren Tabellendurchlauf bei jedem TLB-Miss.

---

## Schritt 3 · Ein Gerät für einen Gast

[`fw/device.c`](../../examples/h4-hypervisor/fw/device.c), ein Gast. Ein Betriebssystem
erwartet, dass ihm seine Geräte gehören: Sein UART-Treiber schreibt die Register des
UART. Der Gast hier benutzt genau den Code, den ein Bare-Metal-Treiber hätte:

```c
static void driver_putc(char c)                 /* what an unmodified OS would do */
{
    while (NEORV32_UART0->CTRL & (1u << UART_CTRL_TX_FULL))
        ;
    NEORV32_UART0->DATA = (uint32_t)c;
}
```

Aber der UART liegt im IO-Bereich, und PMP gibt dem Gast keinen Zugriff darauf. Jeder der
beiden Registerzugriffe trappt. Der Monitor sieht, dass die Adresse der UART ist, liest den
Befehl am pc des Gasts (`lw` oder `sw`, und welches Register) und tut, was ein UART täte:
Beim Laden legt er „nicht voll“ in das Register des Gasts, beim Speichern gibt er das
Zeichen aus. Dann setzt er den pc des Gasts hinter den Befehl. Der Gast merkt keinen
Unterschied. Das ist **Trap-and-Emulate**, und so geben Hypervisoren unveränderten Gästen
virtuelle Geräte.

Das Programm gibt dieselbe Zeile mit 32 Zeichen auf vier Arten aus und misst jede:

```bash
make run PROG=fw/device.c
```

```text
[monitor] 1 guest(s), slice 20000 cycles, isolation on, virtual time off
the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[A] the quick brown fox jumps over.
[monitor] all guests finished, 0 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A      0     34     64      0      0        48696
[monitor] cycles per character:
[monitor]   native, monitor in M-mode     67
[monitor]   guest, emulated UART        1528
[monitor]   guest, hypercall per char    820
[monitor]   guest, one hypercall         224
tb_h4.vhdl:74:5:@2222035ns:(report note): result = 64 after 222194 cycles
tb_h4.vhdl:77:5:@2222035ns:(report note): PASS
```

| Wie das Zeichen hinauskommt | Takte pro Zeichen | Gegenüber nativ |
|---|---|---|
| nativ: der Monitor schreibt den UART selbst | 67 | 1× |
| emuliert: der Treiber des Gasts, 2 Exits | 1528 | 23× |
| paravirtuell: ein Hypercall pro Zeichen | 820 | 12× |
| paravirtuell, gebündelt: ein Hypercall für die Zeile | 224 | 3,3× |

Die 64 MMIO-Exits (zwei pro Zeichen) sind das Ergebnis des Programms. Emulation ist
**23-mal langsamer** als nativ, weil jeder Registerzugriff ein vollständiger
Weltwechsel plus eine Befehlsdekodierung wird. Und davon gibt es zwei pro Zeichen: Wie ein
echter UART-Treiber liest der Treiber des Gasts zuerst das Statusregister und schreibt dann
das Datenregister, also fallen die Kosten doppelt an.

Die Alternative ist, den Gast zu ändern. Weiß der Gast, dass er auf einem Hypervisor
läuft, tut er nicht so, als treibe er einen UART; er bittet den Monitor um die Ausgabe:
ein Hypercall pro Zeichen (820 Takte) oder einer für die ganze Zeile (224 pro
Zeichen). Das ist **Paravirtualisierung**, die Idee, mit der Xen 2003 angefangen hat: ein
geänderter Gast-Kernel mit Treibern, die direkt mit dem Hypervisor sprechen, gebündelt,
statt emulierte Hardware Register für Register anzufassen. Linux hat solche Treiber für
Xen (`netfront`, `blkfront`): Sie legen Anfragen in einen Ring im gemeinsamen Speicher und
benachrichtigen die andere Seite über einen **Event Channel**, sodass sich viele Anfragen
einen Exit teilen.

---

## Schritt 4 · Wessen Zeit?

[`fw/vtime.c`](../../examples/h4-hypervisor/fw/vtime.c): Gast A misst dreimal dasselbe
Stück Arbeit mit dem Taktzähler (`csrr cycle`). Gast B arbeitet einfach. Zuerst Gast A
allein, als Vergleichswert:

```bash
make run PROG=fw/vtime.c SOLO=1
```

```text
[monitor] 1 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] work took 288036 cycles
[A] work took 288036 cycles
[A] work took 288036 cycles
[monitor] all guests finished, 0 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A      0     10      0      0      0       871856
tb_h4.vhdl:74:5:@9902205ns:(report note): result = 288036 after 990211 cycles
tb_h4.vhdl:77:5:@9902205ns:(report note): PASS
```

288 036 Takte. Jetzt mit Gast B:

```bash
make run PROG=fw/vtime.c
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time off
[A] work took 612237 cycles
[A] work took 612231 cycles
[A] work took 612233 cycles
[B] busy work done
[monitor] all guests finished, 93 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     46     10      0      0      0       893574
[monitor] guest B     57      2      0      0      0      1108179
tb_h4.vhdl:74:5:@22727635ns:(report note): result = 612233 after 2272754 cycles
tb_h4.vhdl:77:5:@22727635ns:(report note): PASS
```

**612 233 Takte für dieselbe Arbeit.** Die Arbeit ist nicht langsamer geworden. Der
Taktzähler zählt echte Zeit, und zwischen seinen beiden Lesezugriffen war Gast A für ganze
Scheiben ausgewechselt, während B lief. Ein Programm, das sein eigenes Timing misst (ein
Benchmark, ein Timeout, ein Scheduler im Gast), sieht Zeit vergehen, in der es nicht lief.

Ein Hypervisor kann jedem Gast seine eigene Zeit geben. Mit `VTIME=1` löscht der Monitor
das Bit in `mcounteren`, das dem User-Mode erlaubt, `cycle` zu lesen; jedes Lesen trappt
dann als illegaler Befehl. Der Monitor emuliert den Befehl und antwortet mit der
**virtuellen Zeit** des Gasts: den Takten, die dieser Gast tatsächlich gelaufen ist
(`emulate_csr()` in `monitor.c`).

```bash
make run PROG=fw/vtime.c VTIME=1
```

```text
[monitor] 2 guest(s), slice 20000 cycles, isolation on, virtual time on
[A] work took 295586 cycles
[A] work took 295590 cycles
[A] work took 295592 cycles
[B] busy work done
[monitor] all guests finished, 93 world switches
[monitor] exits    timer  hcall   mmio    csr  fault   cycles run
[monitor] guest A     46     10      0      6      0       896400
[monitor] guest B     57      2      0      0      0      1108179
tb_h4.vhdl:74:5:@22763855ns:(report note): result = 295592 after 2276376 cycles
tb_h4.vhdl:77:5:@22763855ns:(report note): PASS
```

295 592 Takte: innerhalb von 2,6 % des Vergleichswerts, egal, was Gast B tut. Der
Unterschied ist der Teil jedes Timer-Exits, den der Monitor als Zeit des Gasts zählt,
etwa 520 Takte pro Zeitscheibe. Das ist der Preis, und eine Entwurfsentscheidung: Soll
die Uhr eines Gasts die Zeit enthalten, die der Hypervisor für ihn gearbeitet hat? Echte
Hypervisoren geben Gästen beide Arten von Uhr. Der Generic Timer von Arm hat einen
**virtuellen Zähler**: den physischen Zählerstand minus einen Offset in `CNTVOFF_EL2`, den
der Hypervisor pro Gast setzt. Der Gast liest ihn ohne jeden Exit.

---

## Die Preisliste

| Was du gemessen hast | Zahl | Der Preis für … |
|---|---|---|
| ein leerer Hypercall | 659 Takte (89 % Weltwechsel) | einen ganzen CPU-Zustand sichern und wiederherstellen |
| 10× kürzere Zeitscheiben | 73 % länger (847 statt 53 Timer-Exits) | öfter den Gast wechseln |
| Gast B liest die Seite von Gast A | durch einen Load Access Fault angehalten | eine Prüfung in Hardware bei jedem Zugriff (PMP; auf Arm Stage 2) |
| ein Zeichen per unverändertem Treiber | 1528 Takte, 23× nativ | Trap-and-Emulate: zwei Exits und eine Dekodierung |
| ein Zeichen per Hypercall, gebündelt | 224 Takte | einen geänderten Gast (Paravirtualisierung) |
| Arbeit messen, während ein anderer Gast läuft | 612 233 statt 288 036 | das Teilen der CPU |
| virtuelle Zeit | 295 592, ein Exit pro Lesen | den Hypervisor, der entscheidet, was die Uhr eines Gasts zeigt |

Jede Zeile ist derselbe Zug aus H0: Eine Ebene der Indirektion mehr löst ein Problem (eine
Maschine für jeden Gast), und jede Indirektion kostet einen Exit. Hardware-Unterstützung
für Virtualisierung entfernt diese Struktur nicht. Sie macht Exits seltener und billiger.

![Der Monitor des Labors und Xen auf Arm, Zeile für Zeile](../../img/de/h4-xen-map.drawio.svg)

---

## Wo dir das begegnet

- **Xen auf der Versal-APU** (und in [Tutorial 1](t1-erster-boot.md)): Xen läuft in EL2,
  die Gäste in EL1. Jede Zeile des Diagramms oben passiert dort: Hypercalls mit `hvc`
  ([A4](../erklaerung/a4-privilegstufen-und-exceptions.md)), Stage-2-Tabellen pro Gast
  ([A5](../erklaerung/a5-virtueller-speicher-und-mmu.md)), der Interrupt-Controller der
  Gäste per Trap-and-Emulate emuliert (der vGIC), PV-Treiber mit Ringen und Event
  Channels, und der virtuelle Zähler.
- **Arm macht das Dekodieren überflüssig.** Trifft ein einfaches Laden oder Speichern eines
  Gasts (ein Register, ohne Writeback) eine Adresse ohne Stage-2-Abbildung, sagt das
  Exception-Syndrom (`ESR_EL2`) schon, welches Register, wie breit, lesen oder schreiben. Der Monitor hier liest und dekodiert
  den Befehl selbst, weil RISC-V ohne die Hypervisor-Erweiterung nicht hilft.
- **RISC-V hat auch eine Hypervisor-Erweiterung** (H): Sie fügt die Stufen und die
  zweistufige Übersetzung hinzu, die NEORV32 nicht hat. Die Struktur dieses Labors bleibt
  dieselbe.
- **Dein IP-Core in einem virtualisierten System** hat zwei Möglichkeiten: Ein Gast
  bekommt das Gerät direkt (Passthrough; die SMMU schützt dann den Speicher vor dem DMA des
  Geräts, wie Stage 2 es für die CPU tut), oder der Hypervisor oder dom0 besitzt das Gerät,
  und Gäste erreichen es über PV-Treiber. Schritt 3 ist der Grund, warum Passthrough für
  alles Schnelle beliebt ist.

---

## Was du erreicht hast

- Du hast einen vollständigen Hypervisor gelesen: einen Weltwechsel von 31 Registern,
  einen Trap-Handler, einen Scheduler, Speicherschutz pro Gast.
- Du hast einen Exit gemessen: 659 Takte für einen Hypercall, der nichts tut, 89 % davon
  der Wechsel selbst.
- Du hast gesehen, wie Isolation hält, und wie sie ohne die Prüfung in Hardware versagt.
- Du hast Trap-and-Emulate mit Paravirtualisierung verglichen, einen Faktor von etwa
  6,8 dazwischen gefunden, und den Grund, warum Xen mit Paravirtualisierung
  angefangen hat.
- Du hast gesehen, wie die Uhr eines Gasts Zeit zählt, in der er nicht lief, und wie ein
  Hypervisor das behebt.

---

## Prüfe dein Verständnis

<details>
<summary>1. Warum kann Gast B nicht einfach die PMP-Register ändern, um sich die Seite von A zu geben?</summary>

Die PMP-Register sind CSRs des Machine-Mode. Im User-Mode ist `csrw pmpaddr0, …` ein
illegaler Befehl: Er trappt in den Monitor, der den Gast anhält (die Spalte `fault`). Das
ganze Schema ruht darauf: Der einzige Code, der den Schutz ändern kann, läuft auf einer
Stufe, an die die Gäste nicht herankommen.
</details>

<details>
<summary>2. Der Netzwerktreiber eines Gasts fasst pro Paket 6 Geräteregister an. Bei 750 Takten pro Exit, was kostet Trap-and-Emulate bei 100 000 Paketen pro Sekunde auf einer CPU mit 100 MHz?</summary>

6 × 750 = 4500 Takte pro Paket, × 100 000 = 450 Millionen Takte pro Sekunde: 4,5-mal mehr,
als die CPU hat. Das kann nicht funktionieren. Ein PV-Treiber, der 32 Pakete in einen Ring
legt und einmal benachrichtigt, braucht etwa 3 000 Exits pro Sekunde statt 600 000. Oder
das Gerät wird an den Gast durchgereicht, und der Hypervisor ist gar nicht beteiligt.
</details>

<details>
<summary>3. In Schritt 1 hatte Gast A mehr Timer-Exits als Gast B. Warum, obwohl beide dieselben Scheiben bekamen?</summary>

Gast B war zuerst fertig. Danach war Gast A allein, aber der Timer unterbrach ihn weiter
alle 20 000 Takte; der Monitor fand keinen anderen Gast und ließ A weiterlaufen. Diese
Exits taten nichts Nützliches. Ein Hypervisor kann sie vermeiden: Der `null`-Scheduler
von Xen, gedacht für eingebettete Systeme, lässt jede vCPU auf einem eigenen Kern laufen
und stellt gar keine Zeitscheiben (vCPUs über die Zahl der Kerne hinaus warten, bis ein
Kern frei wird).
</details>

<details>
<summary>4. Die Bedingung von Popek und Goldberg sagt: Eine CPU lässt sich per Trap-and-Emulate virtualisieren, wenn jeder sensitive Befehl privilegiert ist. Was ginge in diesem Labor kaputt, wenn das Lesen von `cycle` im User-Mode erlaubt wäre, ohne jede Möglichkeit, es abzufangen?</summary>

Die Abhilfe aus Schritt 4: Der Monitor könnte Gästen keine virtuelle Zeit mehr geben, weil
der Gast den echten Zähler direkt läse und der Monitor es nie erführe. Den Zähler zu lesen
ist sensitiv (das Ergebnis hängt von der echten Maschine ab), also muss die CPU dem
Monitor erlauben, es abzufangen. RISC-V tut das über `mcounteren`. Das ursprüngliche x86
hatte solche Befehle, die nicht trappten. Deshalb benutzte VMware binäre Übersetzung und
Xen Paravirtualisierung, bevor Intel und AMD VT-x und AMD-V einführten.
</details>

**Weiter:** zurück zum [Lernpfad](../../README.de.md), oder lies
[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) §12 noch einmal: Soft-Cores und
heterogene SoCs, das letzte Konzept in der Kette.

## Quellen

- G. J. Popek, R. P. Goldberg, „Formal requirements for virtualizable third generation
  architectures“, Communications of the ACM 17(7), 1974
- J. S. Robin, C. E. Irvine, „Analysis of the Intel Pentium's ability to support a secure
  virtual machine monitor“, USENIX Security Symposium 2000
- P. Barham u. a., „Xen and the Art of Virtualization“, SOSP 2003
- K. Adams, O. Agesen, „A Comparison of Software and Hardware Techniques for x86
  Virtualization“, ASPLOS 2006
- The RISC-V Instruction Set Manual, Volume II: Privileged Architecture: Machine- und
  User-Mode, `mcounteren`, `mtval`, Physical Memory Protection, die Hypervisor-Erweiterung
  <https://docs.riscv.org/reference/isa/>
- NEORV32 v1.13.9, Datenblatt <https://stnolting.github.io/neorv32/>: User-Mode, PMP
- Arm, *Learn the architecture: AArch64 virtualization*: EL2, Stage 2, `ESR_EL2`-Syndrome,
  der virtuelle Zähler
- Xen-Project-Dokumentation: Xen auf Arm, PV-Treiber, Event Channels, Scheduler
  <https://xenbits.xen.org/docs/>

Alle online geprüft; siehe [Quellen](../quellen.md), Teil H.
