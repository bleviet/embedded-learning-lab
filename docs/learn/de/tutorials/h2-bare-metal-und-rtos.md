# Tutorial H2 · Bare Metal vs. RTOS: wer entscheidet, was als Nächstes läuft

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 75 Minuten (jede Simulation dauert etwa eine halbe Minute).
> **Du brauchst:** [Tutorial C3](c3-neorv32.md) abgeschlossen (dieselben Werkzeuge: GHDL,
> ein RISC-V-GCC, `make`, ein `gcc` für den Host).
> [H0 §7 und §8](../erklaerung/h0-wie-wir-hierher-kamen.md#7-mikrocontroller-und-bare-metal-19711974)
> erzählen die Geschichte, die dieses Tutorial misst;
> [A3](../erklaerung/a3-interrupts.md) erklärt Interrupts.
> **Du änderst:** nichts. Du führst vier Programme aus und schaltest Optionen über
> `make`-Variablen.

Ein Mikrocontroller-Programm hat mehr als eine Aufgabe. In diesem Lab hat es drei: Es
muss ein **schnelles Ereignis** innerhalb von 25 µs beantworten, die Arbeit für ein
**langsames Ereignis** erledigen und eine **Hintergrundarbeit** am Laufen halten. Es gibt
eine CPU, also muss etwas entscheiden, was als Nächstes läuft.
[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) hat die Geschichte in zwei Zeilen erzählt.
Bare Metal steckt alles in eine Hauptschleife, und Deadlines kommen sich in die Quere.
Ein **RTOS** teilt das Programm in Tasks mit Prioritäten und lässt einen Scheduler
wählen, um den Preis von Code, RAM und Takten.

Dieses Tutorial löst dieselbe Aufgabe auf vier Arten auf NEORV32 und lässt die Testbench
jede davon von außen messen, in Taktzyklen:

1. eine **Super-Loop**: keine Interrupts, alles der Reihe nach;
2. **Interrupts**, mit der ganzen Arbeit im Handler;
3. Interrupts, bei denen die langsame Arbeit in die Hauptschleife **verschoben** wird
   („Foreground/Background“);
4. **FreeRTOS** mit drei Tasks und Prioritäten.

Dann findest du den Preis des RTOS auf dieser kleinen CPU (etwa 1300 Takte pro
Aufwecken), den üblichen Weg drumherum und die eine Situation, in der nur Preemption hilft.

![Dieselben zwei Ereignisse in vier Entwürfen: wer wartet, und wie lange](../../img/de/h2-timeline.drawio.svg)

---

## Schritt 0 · Das Lab holen

```bash
cd docs/learn/examples/h2-baremetal-rtos
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
  FreeRTOS-Kernel at c47de1b 2026-12-01
```

`make fetch` klont das NEORV32-Release aus C3 und H1 und den FreeRTOS-Kernel in dem
Commit, den NEORV32 v1.13.9 als Submodul festlegt (Version 11.1.0+, MIT-Lizenz).

### Die Aufgabe, und wie die Testbench sie misst

[`tb_h2.vhdl`](../../examples/h2-baremetal-rtos/tb_h2.vhdl) ist die Außenwelt. Sie
treibt die GPIO-Eingänge von NEORV32 und beobachtet seine Ausgänge:

| | Anfrage | Die Firmware muss | Gemessen |
|---|---|---|---|
| **schnelles Ereignis** | `in(0)` steigt, seine Nummer auf `in(15..8)`, etwa alle 5000 Takte (pseudozufällig, für jedes Programm dieselbe Folge) | die Nummer nach `out(7..0)` kopieren | Takte von Anfrage bis Antwort; **Deadline 2500 Takte = 25 µs** |
| **langsames Ereignis** | `in(1)` steigt, seine Nummer auf `in(23..16)`, alle 25000 Takte | etwa 3000 Takte arbeiten, dann die Nummer nach `out(15..8)` kopieren | Takte von Anfrage bis Antwort |
| **Hintergrund** | | Arbeitseinheiten erledigen (je etwa 500 Takte), für immer | `out(30..16)` zählt fertige Einheiten; die Testbench macht daraus einen Anteil der CPU |

Eine Anfrage bleibt aktiv, bis sie beantwortet ist. Nach 40 schnellen Ereignissen meldet
die Testbench die Ergebnisse und endet. Geprüft wird die Zahl der **verpassten
Deadlines**, gegen den Wert, den das Makefile für jedes Programm erwartet. PASS heißt
also „die Messung ist so ausgefallen wie in diesem Tutorial“, nicht „guter Entwurf“.

Alle vier Programme teilen sich
[`fw/lab.h`](../../examples/h2-baremetal-rtos/fw/lab.h). Schau dir `lab_out()` an, bevor
du weitermachst. Die Hintergrundarbeit und die Ereignis-Handler schreiben beide das eine
GPIO-Ausgangsregister, also ist jedes Schreiben ein Read-Modify-Write einer Schattenkopie
bei gesperrten Interrupts. Das ist ein **kritischer Abschnitt**. Du brauchst ihn auch auf
Bare Metal, sobald ein Interrupt-Handler und die Hauptschleife irgendetwas teilen. Ohne
ihn kann eine Antwort, die ein Handler geschrieben hat, ein paar Befehle später vom
nächsten Schreiben des Hintergrunds überschrieben werden.

---

## Schritt 1 · Die Super-Loop

[`fw/superloop.c`](../../examples/h2-baremetal-rtos/fw/superloop.c), der ganze Entwurf:

```c
while (1) {
    if (schnelle Anfrage und neu)   fast_answer();
    if (langsame Anfrage und neu)   slow_answer();   /* 3000 Takte Arbeit */
    bg_unit();                                        /* 500 Takte Arbeit  */
}
```

```bash
make run PROG=fw/superloop.c
```

```text
super-loop
slow work: 3036 cycles, background unit: 516 cycles
tb_h2.vhdl:102:5:@179455ns:(report note): firmware ready after 17936 cycles
tb_h2.vhdl:156:5:@2500495ns:(report note): fast events: 40 answered, latency min 191 / avg 716 / max 3473 cycles; 1 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2500495ns:(report note): slow events: 9 done, max 3880 cycles from request to answer
tb_h2.vhdl:163:5:@2500495ns:(report note): background: 301 units in 232104 cycles = 64 % of the CPU
tb_h2.vhdl:168:5:@2500495ns:(report note): PASS
```

In der ersten Zeile misst das Programm seine eigene Arbeit mit `mcycle`, damit du die
echten Kosten kennst: 3036 und 516 Takte.

Die Latenz des schnellen Ereignisses liegt irgendwo zwischen 191 und 3473 Takten, je
nachdem, wo die Schleife war, als die Anfrage kam. Der schlimmste Fall lässt sich leicht
ausrechnen. Die Anfrage kommt kurz nachdem die Schleife nachgesehen hat, dann erledigt
die Schleife die langsame Arbeit (3036), dann eine Hintergrund-Einheit (516), und erst
dann schaut sie wieder nach. **Jedes Stück Arbeit in der Schleife verlängert die
Antwortzeit jedes anderen.** Eines von 40 schnellen Ereignissen hat seine Deadline
verpasst, das, das im ungünstigsten Moment kam.

Die Stärken der Super-Loop sind ebenso echt. 3268 Byte Code, keine Interrupts, keine
Nebenläufigkeitsfehler und die meiste Hintergrundarbeit aller vier Entwürfe (64 %).
Wenn ihr schlimmster Fall alle Deadlines einhält, ist sie der richtige Entwurf.

---

## Schritt 2 · Interrupts, die ganze Arbeit im Handler

[`fw/irq.c`](../../examples/h2-baremetal-rtos/fw/irq.c): Die Hauptschleife erledigt nur
Hintergrundarbeit. Eine steigende Flanke an einem der Ereignis-Pins löst den
GPIO-Interrupt von NEORV32 aus, und der Handler (installiert über die
Laufzeitumgebung von NEORV32, wie in C3) beantwortet das Ereignis gleich dort.

```bash
make run PROG=fw/irq.c
```

```text
interrupts, all work in the handler
tb_h2.vhdl:102:5:@70025ns:(report note): firmware ready after 6993 cycles
tb_h2.vhdl:156:5:@2354275ns:(report note): fast events: 40 answered, latency min 292 / avg 624 / max 3273 cycles; 2 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2354275ns:(report note): slow events: 9 done, max 3584 cycles from request to answer
tb_h2.vhdl:163:5:@2354275ns:(report note): background: 276 units in 228425 cycles = 60 % of the CPU
tb_h2.vhdl:168:5:@2354275ns:(report note): PASS
```

Der Durchschnitt ist besser geworden (624 statt 716), weil der Hintergrund nichts mehr
verzögert. Der schlimmste Fall nicht: **2 verpasste Deadlines**. Eine RISC-V-CPU sperrt
Interrupts, während sie in einem Trap-Handler ist, wie du in C3 gesehen hast. Während der
Handler die 3036 Takte langsame Arbeit erledigt, wartet der Interrupt des schnellen
Ereignisses. Auch das Minimum ist gestiegen, von 191 auf 292: Der Eintritt in den
Handler (Register sichern, wie in C3) kostet etwa 300 Takte, bevor dein Code läuft.

Das ist die klassische Regel **Interrupt-Handler kurz halten**. Ein langer Handler
blockiert jeden anderen Interrupt, auch die dringenden.

---

## Schritt 3 · Foreground/Background: die langsame Arbeit verschieben

[`fw/defer.c`](../../examples/h2-baremetal-rtos/fw/defer.c) hält sich an die Regel. Der
Handler beantwortet das schnelle Ereignis (dringend und kurz) und setzt für das langsame
nur ein Flag. Die Hauptschleife erledigt die langsame Arbeit, wenn sie das Flag sieht,
mit freigegebenen Interrupts.

```bash
make run PROG=fw/defer.c
```

```text
interrupts, slow work deferred to the main loop
tb_h2.vhdl:102:5:@79605ns:(report note): firmware ready after 7951 cycles
tb_h2.vhdl:156:5:@2277745ns:(report note): fast events: 40 answered, latency min 320 / avg 409 / max 529 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2277745ns:(report note): slow events: 9 done, max 4922 cycles from request to answer
tb_h2.vhdl:163:5:@2277745ns:(report note): background: 259 units in 219814 cycles = 58 % of the CPU
tb_h2.vhdl:168:5:@2277745ns:(report note): PASS
```

**Schnell: 320 bis 529 Takte, jede Deadline eingehalten**, und mit geringer Streuung: Die
Antwort hängt nicht mehr davon ab, was der Rest des Programms gerade tut. Dafür zahlt das
langsame Ereignis. Sein schlimmster Fall ist von 3584 auf 4922 gestiegen, weil das Flag
warten muss, bis die Hauptschleife ihre aktuelle Hintergrund-Einheit beendet hat.

Das ist die übliche Bare-Metal-Architektur, meist **Foreground/Background** genannt: Die
Handler sind der Vordergrund, die Hauptschleife der Hintergrund. Schau, was du gebaut
hast. Es ist ein Scheduler mit genau zwei Prioritätsstufen, „in einem Handler“ und „in
der Hauptschleife“, und einer handgeschriebenen Warteschlange (dem Flag). Kommt eine
dritte Art von Ereignis mit eigener Deadline dazu, schreibst du eine dritte Stufe von
Hand. Ein RTOS ist dieser Scheduler, einmal geschrieben.

---

## Schritt 4 · FreeRTOS: drei Tasks mit Prioritäten

[`fw/rtos.c`](../../examples/h2-baremetal-rtos/fw/rtos.c). Jede Aufgabe ist ein Task,
eine Funktion mit eigenem Stack, die läuft, als hätte sie die CPU für sich allein:

```c
static void fast(void *arg) {                 /* Priorität 3 */
    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);   /* blockiert, bis benachrichtigt */
        fast_answer();
    }
}
static void slow(void *arg) { ... genauso, Priorität 2, slow_answer() ... }
static void bg(void *arg)   { while (1) bg_unit(); }       /* Priorität 1 */
```

Der Interrupt-Handler **benachrichtigt** nur einen Task (`vTaskNotifyGiveFromISR`). Hat
der benachrichtigte Task eine höhere Priorität als der unterbrochene, wechselt FreeRTOS
zu ihm, bevor der Handler zurückkehrt (`portYIELD_FROM_ISR`): Das ist **Preemption**. Der
Scheduler von FreeRTOS lässt immer den bereiten Task mit der höchsten Priorität laufen.
Ein Tick von 1 ms (der CLINT-Timer aus C3) treibt seine Zeitverwaltung.

```bash
make run PROG=fw/rtos.c
```

```text
FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1
tb_h2.vhdl:102:5:@600605ns:(report note): firmware ready after 60051 cycles
tb_h2.vhdl:156:5:@3258675ns:(report note): fast events: 40 answered, latency min 1333 / avg 1559 / max 2294 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@3258675ns:(report note): slow events: 11 done, max 9664 cycles from request to answer
tb_h2.vhdl:163:5:@3258675ns:(report note): background: 154 units in 265807 cycles = 28 % of the CPU
tb_h2.vhdl:168:5:@3258675ns:(report note): PASS
```

Jede Deadline ist eingehalten, aber schau auf die Zahlen. Die **beste** schnelle Antwort
dauert 1333 Takte, viermal so lange wie in Schritt 3. Das langsame Ereignis braucht bis zu
9664 Takte für 3036 Takte Arbeit. Der Hintergrund bekommt 28 % der CPU statt 58 %. Wohin
gehen die Takte? Das Lab hat es mit dem Befehls-Trace von NEORV32 beantwortet
(`TRACE_SIMLOG_EN`, wie in C3), abgebildet auf die Symbole des Programms:

![Der Weg eines schnellen Ereignisses durch FreeRTOS, mit Takten aus dem Befehls-Trace](../../img/de/h2-rtos-path.drawio.svg)

Etwa **1300 Takte, um einen Task aufzuwecken**: 31 Register sichern, die Quelle finden,
den Task als bereit markieren, die höchste Priorität wählen, die 31 Register des Tasks
wiederherstellen, durch die API zurückkehren. Dann etwa **1200 weitere, wenn der Task
wieder blockiert**, denn Blockieren ist ein eigener Trap (`ecall`). Für ein langsames
Ereignis kostet jedes schnelle Ereignis, das während seiner 3000 Takte Arbeit kommt, etwa
2500 Takte mehr: Daher die 9664.

Der Speicherpreis, aus `make size`:

| Programm | Code (text) | genulltes RAM (bss) |
|---|---|---|
| Super-Loop | 3268 | 8 |
| Interrupts (irq, defer) | 6120, 6156 | 264, 268 |
| FreeRTOS | 9576 | 9504 (8 KiB Heap für Stacks und Task-Kontrollblöcke + 1 KiB Interrupt-Stack) |

Behalte den Maßstab im Kopf. NEORV32 braucht hier etwa 4 Takte pro Befehl (C3) und hat
keine Multiplikation oder Division. Dieselben paar hundert Befehle brauchen auf einem
Kern mit Pipeline, der etwa einen Befehl pro Takt bei mehreren hundert MHz schafft, nur
einen Bruchteil der Zeit. Auf jeder CPU aber macht das RTOS aus jedem Ereignis zwei Wege
durch den Scheduler. Das zahlst du pro Ereignis, also bestimmt es, wie viele Ereignisse
pro Sekunde der Entwurf verkraftet.

---

## Schritt 5 · Der übliche Weg: das Dringende im Handler, der Rest in Tasks

```bash
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DANSWER_IN_ISR
```

```text
FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1, fast answered in the handler
tb_h2.vhdl:102:5:@622635ns:(report note): firmware ready after 62254 cycles
tb_h2.vhdl:156:5:@2858305ns:(report note): fast events: 40 answered, latency min 462 / avg 503 / max 1112 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2858305ns:(report note): slow events: 9 done, max 5131 cycles from request to answer
tb_h2.vhdl:163:5:@2858305ns:(report note): background: 228 units in 223567 cycles = 50 % of the CPU
tb_h2.vhdl:168:5:@2858305ns:(report note): PASS
```

Mit `-DANSWER_IN_ISR` beantwortet der Handler das schnelle Ereignis selbst, wie in
Schritt 3, und benachrichtigt nur den langsamen Task. Schnell: 462 bis 1112, langsam:
5131, Hintergrund wieder bei 50 %. So werden RTOS-Systeme normalerweise gebaut. Der
Handler erledigt das Minimum, das nicht warten kann (das Gerät quittieren, die Daten aus
dem FIFO kopieren), und ein Task erledigt die Verarbeitung. Linux-Treiber teilen ihre
Arbeit genauso auf: ein kurzer Handler, die Verarbeitung verschoben.

---

## Schritt 6 · Vorhersage: eine Hintergrundarbeit, die sich nicht teilen lässt

Bisher kam der Hintergrund in Einheiten von 516 Takten, und in den Schritten 1 und 3
konnte die Schleife dazwischen nach Arbeit schauen. Echte Hintergrundarbeit ist nicht
immer so höflich: eine Kompression, ein Flash-Erase, ein Bibliotheksaufruf, der 200 µs
dauert. Mach eine Einheit 20000 Takte lang. Was passiert mit dem schnellen und dem
langsamen Ereignis bei der Super-Loop, bei Foreground/Background und mit FreeRTOS? Schreib
deine Vermutung auf, dann:

```bash
make run PROG=fw/superloop.c BG_UNIT=20000
make run PROG=fw/defer.c BG_UNIT=20000
make run PROG=fw/rtos.c BG_UNIT=20000
```

<details>
<summary>Ausgabe (nur die Meldungen)</summary>

```text
super-loop
slow work: 3036 cycles, background unit: 20028 cycles
fast events: 40 answered, latency min 13533 / avg 18263 / max 20349 cycles; 40 missed the deadline of 2500; 0 lost
slow events: 37 done, max 23531 cycles from request to answer

interrupts, slow work deferred to the main loop
fast events: 40 answered, latency min 315 / avg 406 / max 412 cycles; 0 missed the deadline of 2500; 0 lost
slow events: 8 done, max 27615 cycles from request to answer

FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1
fast events: 40 answered, latency min 1333 / avg 1558 / max 2394 cycles; 0 missed the deadline of 2500; 0 lost
slow events: 11 done, max 9793 cycles from request to answer
```

- **Super-Loop:** Jedes schnelle Ereignis verpasst seine Deadline. Die Schleife kann
  nicht nachsehen, solange sie in der 20000-Takte-Einheit steckt.
- **Foreground/Background:** Das schnelle Ereignis ist weiter in Ordnung (es steckt im
  Handler), aber das langsame wartet jetzt bis zu 27615 Takte, bis die Hintergrund-Einheit
  fertig ist.
- **FreeRTOS:** Die Zahlen haben sich kaum bewegt (9793 gegenüber 9664). Der langsame
  Task **verdrängt** (preemptet) die Hintergrundarbeit mitten in ihrer Einheit.
</details>

Das ist es, was ein RTOS wirklich bringt. Mit Preemption nach festen Prioritäten hängt die
Antwortzeit eines Tasks von den Tasks **über** ihm ab, nicht von denen darunter. Du kannst
Hintergrundarbeit hinzufügen, vergrößern oder umschreiben, ohne das Zeitverhalten der
dringenden Aufgaben anzufassen. Auf Bare Metal ist jedes neue Stück Arbeit ein neuer
Summand im schlimmsten Fall aller anderen.

---

## Schritt 7 · Vorhersage: die Prioritäten falsch herum

Dasselbe Programm, aber der langsame Task bekommt Priorität 3 und der schnelle 2. Wie viele
Deadlines wird das schnelle Ereignis verpassen?

```bash
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DSWAP_PRIO
```

<details>
<summary>Ausgabe</summary>

```text
FreeRTOS V11.1.0+: fast prio 2, slow prio 3, background prio 1
tb_h2.vhdl:102:5:@600685ns:(report note): firmware ready after 60059 cycles
tb_h2.vhdl:156:5:@3626465ns:(report note): fast events: 40 answered, latency min 1332 / avg 2478 / max 7135 cycles; 12 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@3626465ns:(report note): slow events: 12 done, max 5338 cycles from request to answer
tb_h2.vhdl:163:5:@3626465ns:(report note): background: 207 units in 302578 cycles = 34 % of the CPU
tb_h2.vhdl:168:5:@3626465ns:(report note): PASS
```

12 verpasste Deadlines. Ein schnelles Ereignis, das kommt, während der langsame Task
arbeitet, wartet jetzt auf dessen ganze Arbeit. Das langsame Ereignis wird besser (5338),
aber es hatte kein Deadline-Problem.
</details>

Ein RTOS macht einen Entwurf nicht echtzeitfähig. Es macht ihn **analysierbar**, und die
Prioritäten sind deine Entwurfsentscheidung. Die klassische Regel stammt von Liu und
Layland (1973): **Rate-monotone** Prioritätenvergabe. Bei periodischen Tasks, deren Deadline ihre
Periode ist, bekommt der Task mit der kürzeren Periode die höhere Priorität, und keine
andere feste Prioritätsreihenfolge schneidet besser ab. Damit und mit den gemessenen
Kosten jedes Tasks im schlimmsten Fall (einschließlich der 1300 + 1200 Takte des RTOS)
kannst du ausrechnen, ob jede Deadline hält, bevor du das System baust.

---

## Die Preisliste

Alle sieben Läufe nebeneinander (Latenz des schnellen Ereignisses in Takten, Deadline 2500):

| Entwurf | Schnell min / max | Verpasst | Langsam max | Hintergrund | Code |
|---|---|---|---|---|---|
| Super-Loop | 191 / 3473 | 1 | 3880 | 64 % | 3,2 KB |
| Interrupts, Arbeit im Handler | 292 / 3273 | 2 | 3584 | 60 % | 6,0 KB |
| Foreground/Background | 320 / 529 | 0 | 4922 | 58 % | 6,0 KB |
| FreeRTOS, drei Tasks | 1333 / 2294 | 0 | 9664 | 28 % | 9,4 KB + 9,3 KB RAM |
| FreeRTOS, schnell im Handler | 462 / 1112 | 0 | 5131 | 50 % | 9,4 KB + 9,3 KB RAM |
| Foreground/Background, Einheit 20000 Takte | 315 / 412 | 0 | **27615** | | |
| FreeRTOS, Einheit 20000 Takte | 1333 / 2394 | 0 | **9793** | | |

Keine Zeile gewinnt überall. Das ist wieder die Kette aus H0: Jeder Entwurf löst das
Problem des vorigen und bringt seinen eigenen Preis mit.

---

## Wo du das wiedertriffst

- **Versal-RPU** (Cortex-R5F): Hier leben Bare Metal und ein RTOS auf Versal. Die
  Vitis-Plattform von AMD hat „Standalone“-Bibliotheken (Bare Metal) und ein FreeRTOS-BSP,
  für die RPU und die APU (FreeRTOS wird auf den Gen-2-Bausteinen Prime und AI Edge nicht
  unterstützt). Der TCM aus H1 gibt solchem Code eine feste
  Speicherlatenz zu den festen Prioritäten.
- **Versal-APU** unter Linux oder Xen: Ein Allzweck-Betriebssystem teilt die Kerne unter
  vielen Aufgaben auf, und seine Wege vom Interrupt zum Thread sind viel länger und
  schwerer einzugrenzen als die, die du hier gemessen hast. Deshalb läuft der
  zeitkritische Teil eines Entwurfs oft auf der RPU oder in einem eigenen Echtzeit-Gast.
- **Der Treiber deines IP-Cores**: Schritt 5 ist das Muster, egal welches
  Betriebssystem. Im Handler quittieren und die Daten abholen, in einem Task oder Thread
  verarbeiten.
- **Ein weiterer Preis**: Sobald Tasks Daten teilen, brauchen sie Locks, und ein Lock,
  den ein niedrig priorisierter Task hält, kann einen hoch priorisierten aufhalten
  (**Prioritätsinversion**). Der bekannteste Fall hat 1997 den Mars-Pathfinder-Lander
  immer wieder zurückgesetzt. Die Abhilfe ist ein Mutex mit Prioritätsvererbung, den
  FreeRTOS bietet.

---

## Was du erreicht hast

- Du hast dieselbe Aufgabe in vier Architekturen gemessen, von außen und taktgenau.
- Du kannst den schlimmsten Fall einer Super-Loop ausrechnen und weißt, warum lange
  Interrupt-Handler allen schaden.
- Du hast Foreground/Background von Hand gebaut und gesehen, dass es ein Scheduler mit
  zwei Stufen ist.
- Du hast den echten Preis eines RTOS auf einer kleinen CPU gemessen (etwa 1300 Takte,
  um einen Task aufzuwecken, 1200 zum Blockieren, 9 KB Code und 9 KB RAM) und
  verfolgt, wohin die Takte gehen.
- Du hast gesehen, was nur Preemption bietet: dringende Arbeit, deren Zeitverhalten nicht
  von der Hintergrundarbeit abhängt.
- Du weißt, dass Prioritäten eine Entwurfsentscheidung sind, und kennst die Rate-monotone
  Regel dafür.

---

## Prüfe dein Verständnis

<details>
<summary>1. Eine Super-Loop bedient einen Sensor mit einer Deadline von 100 µs bei 100 MHz. Die Schleife schreibt außerdem einen Log-Eintrag über SPI (300 µs). Kann das funktionieren?</summary>

Nicht so, wie es geschrieben ist. Der schlimmste Fall für den Sensor enthält den ganzen
Log-Schreibvorgang, 300 µs > 100 µs (die Rechnung aus Schritt 1). Möglichkeiten: den
Log-Schreibvorgang in Stücke kürzer als 100 µs minus alles andere teilen (ein
Zustandsautomat), den Sensor in einen Interrupt-Handler verlegen (Schritte 3 und 5) oder
ein RTOS mit dem Sensor auf höherer Priorität (Schritt 6).
</details>

<details>
<summary>2. Warum hat das schnelle Ereignis in Schritt 2 manchmal über 3000 Takte gewartet, obwohl es einen eigenen Interrupt hat?</summary>

Weil die CPU keinen Interrupt annimmt, solange sie in einem Trap-Handler ist: Bei RISC-V
löscht der Trap-Eintritt `mstatus.MIE`, und `mret` setzt es wieder. Der Handler des
langsamen Ereignisses lief 3036 Takte, und der Interrupt des schnellen blieb so lange
anhängig. Verschachtelte Interrupts (MIE im Handler wieder freigeben) sind möglich,
brauchen aber Sorgfalt mit dem Stack und mit geteilten Daten. Handler kurz zu halten ist
einfacher.
</details>

<details>
<summary>3. FreeRTOS war in jedem Lauf langsamer als Bare Metal beim schnellen Ereignis. Warum dann überhaupt?</summary>

Wegen Schritt 6: Preemption macht das Zeitverhalten jedes Tasks unabhängig von niedriger
priorisierter Arbeit, also kann ein System wachsen, ohne alles neu zu analysieren. Und
wegen der Struktur: Jede Aufgabe ist eine sequenzielle Funktion, die blockiert, während
sie wartet, statt ein Zustandsautomat in einer einzigen Schleife. Schritt 5 zeigt, dass
die Latenz nicht leiden muss: Leg das Dringende in den Handler.
</details>

<details>
<summary>4. Zwei Tasks: A alle 1 ms mit 200 µs Arbeit, B alle 10 ms mit 2 ms Arbeit. Wer bekommt die höhere Priorität, und passt es?</summary>

Rate-monoton: A, die kürzere Periode. CPU-Last: 200/1000 + 2000/10000 = 20 % + 20 % =
40 %. Das liegt unter der Schranke von Liu und Layland für zwei Tasks (etwa 83 %), also
halten beide ihre Deadlines, vorausgesetzt, die 200 µs und 2 ms enthalten schon die
Wechselkosten des RTOS. Mit B über A würden die 2 ms Arbeit von B den Task A länger
blockieren, als seine Periode dauert.
</details>

**Weiter:** zurück zum [Lernpfad](../../README.de.md), oder lies
[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) §8–§10 noch einmal: Multicore ist das
nächste Kapitel.

## Quellen

- FreeRTOS-Dokumentation <https://www.freertos.org/>: Tasks und Scheduling,
  Task-Benachrichtigungen, `vTaskNotifyGiveFromISR`, `ulTaskNotifyTake`, `portYIELD_FROM_ISR`
- FreeRTOS-Kernel, Commit `c47de1b` (V11.1.0+): `portable/GCC/RISC-V/portASM.S`
  (`freertos_risc_v_application_interrupt_handler`) <https://github.com/FreeRTOS/FreeRTOS-Kernel>
- NEORV32 v1.13.9: `sw/example/freeRTOS` (der Port, aus dem die Konfiguration dieses Labs
  abgeleitet ist), GPIO-Interrupts, Laufzeitumgebung <https://stnolting.github.io/neorv32/>
- C. L. Liu, J. W. Layland, „Scheduling Algorithms for Multiprogramming in a
  Hard-Real-Time Environment“, Journal of the ACM 20(1), 1973
- Mike Jones, „What really happened on Mars?“, und die Antwort von Glenn Reeves (JPL),
  1997 (Prioritätsinversion bei Mars Pathfinder)
- AMD UG1304, *Versal Adaptive SoC System Software Developers Guide*: FreeRTOS-Software-Stack
- Micrium-µC/OS-III-Dokumentation: Foreground/Background-Systeme

Alle online geprüft; siehe [Quellen](../quellen.md), Teil H.
