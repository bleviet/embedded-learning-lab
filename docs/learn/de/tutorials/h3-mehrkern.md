# Tutorial H3 · Mehrkern: zwei Kerne, ein Speicher

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares
> Ergebnis.
> **Zeit:** etwa 75 Minuten (jede Simulation dauert bis zu einer Minute).
> **Du brauchst:** [Tutorial C3](c3-neorv32.md) abgeschlossen (dieselben Werkzeuge: GHDL,
> ein RISC-V-GCC, `make`, ein Host-`gcc`) und [H1](h1-der-cache.md), denn in den Schritten
> 3 und 4 geht es um Caches. [H0 §10](../erklaerung/h0-wie-wir-hierher-kamen.md#10-multicore-20012005)
> erzählt die Geschichte, die dieses Tutorial misst.
> **Du bearbeitest:** nichts. Du führst vier Programme aus und schaltest Optionen mit
> `make`-Variablen um.

Als die Taktraten Mitte der 2000er aufhörten zu steigen, steckten die Chiphersteller die
zusätzlichen Transistoren stattdessen in mehr Kerne
([H0 §10](../erklaerung/h0-wie-wir-hierher-kamen.md#10-multicore-20012005)). H0 nannte den
Preis in einem Satz: Software wird nur schneller, wenn sie parallel geschrieben ist,
Kerne mit gemeinsamem Speicher müssen ihre Caches kohärent halten, und Code, der Daten
teilt, braucht Locks. Dieses Tutorial lässt jeden Teil dieses Satzes auf Hardware
passieren, die du lesen kannst.

NEORV32 lässt sich mit zwei Kernen bauen (`DUAL_CORE_EN`). Sie teilen sich einen Bus,
einen Programmspeicher und einen Datenspeicher. Mit `CACHES=1` bekommt jeder Kern einen
eigenen Befehls- und Datencache, und die beiden Datencaches beobachten sich **nicht**
gegenseitig: Es gibt keine Kohärenz in Hardware. Für einen Prozessor, auf dem Linux
läuft, ist das ungewöhnlich, zum Lernen aber ideal: Jedes Problem, das kohärente
Hardware vor dir versteckt, liegt hier offen.

1. **Speedup:** eine Aufgabe auf einem Kern, dann auf zwei verteilt. Wie nah kommt sie an 2×?
2. **Ein gemeinsamer Zähler:** Beide Kerne addieren 1, je 1000-mal. Einfach, atomar und
   mit Lock.
3. **Einen Wert übergeben:** Kern 0 schreibt Daten und ein Flag, Kern 1 wartet auf das
   Flag. Vier Varianten, mit Caches, die nicht kohärent sind.
4. **Zwei Zähler in einem Cache-Block:** Jeder Kern schreibt nur seinen eigenen Zähler.

![Das Labor: zwei NEORV32-Kerne, jeder mit optionalen Caches, ein Bus-Arbiter, ein Speicher](../../img/de/h3-lab-setup.drawio.svg)

---

## Schritt 0 · Das Labor holen

```bash
cd docs/learn/examples/h3-multicore
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

`make fetch` klont dasselbe NEORV32-Release wie in C3, H1 und H2.

### Die Hardware

[`tb_h3.vhdl`](../../examples/h3-multicore/tb_h3.vhdl) instanziiert `neorv32_top` mit
`DUAL_CORE_EN => true`. Zwei Dinge in den Generics zählen für dieses Labor:

- **Die A-Erweiterung**, in ihre zwei Hälften geteilt: `RISCV_ISA_Zaamo` (atomare
  Read-Modify-Write-Befehle wie `amoadd.w`, `amoswap.w`) und `RISCV_ISA_Zalrsc`
  (Load-Reserved / Store-Conditional, `lr.w` und `sc.w`). Schritt 2 braucht beide.
- **`caches`**, gesetzt durch `CACHES=1`: ein Befehlscache und ein Datencache mit je
  1 KiB pro Kern (32 Blöcke zu 32 Byte, wie in H1).

Beide Kerne erreichen IMEM, DMEM und die Peripherie über **einen Bus-Arbiter**. Er
nimmt einen Zugriff nach dem anderen an und wechselt sich ab, wenn beide Kerne den Bus
wollen (Round-Robin). Es gibt keine zwei Speicher und keinen zweiten Bus. Der
Prüfprozess der Testbench arbeitet wie in C3: Wenn das Programm GPIO-Bit 31 schreibt,
vergleicht er die Bits 30..0 mit dem `EXPECT`-Wert aus dem Makefile. PASS heißt also
„die Messung kam heraus wie in diesem Tutorial“, nicht „das Programm ist richtig“. In
zwei der Schritte ist das richtige Ergebnis eine falsche Antwort.

### Wie der zweite Kern startet

Nach dem Reset führt nur Kern 0 `main()` aus. Kern 1 läuft ebenfalls durch den
Startcode und schläft dann, bis Kern 0 ihn weckt.
[`fw/lab.h`](../../examples/h3-multicore/fw/lab.h) verpackt den Aufruf aus der
NEORV32-Bibliothek:

```c
static volatile uint8_t __attribute__((aligned(16))) lab_core1_stack[2048];

static inline int lab_start_core1(int (*fn)(void))
{
    return neorv32_smp_launch(fn, (uint8_t *)lab_core1_stack, sizeof(lab_core1_stack));
}
```

`neorv32_smp_launch` schreibt, wo Kern 1 beginnen soll (`fn`) und wo sein Stack liegt,
in die Register von Kern 1 im CLINT und weckt ihn dann mit einem Software-Interrupt,
ebenfalls über den CLINT. Ab da laufen beide Kerne
gleichzeitig: zwei Programmzähler, zwei Registersätze, zwei `mcycle`-Zähler, ein
Speicher. Kern 1 braucht einen eigenen Stack, denn ein Stack ist privater
Arbeitsspeicher. Zwei Kerne auf einem Stack würden gegenseitig ihre Rücksprungadressen
überschreiben.

`lab.h` definiert auch die Helfer, die die Schritte 2 bis 4 benutzen:

```c
static inline void lab_publish(void) { asm volatile ("fence rw, rw" ::: "memory"); }

static inline uint32_t atomic_load(volatile uint32_t *p) { return neorv32_cpu_amoadd((uint32_t)p, 0); }
static inline void atomic_store(volatile uint32_t *p, uint32_t v) { neorv32_cpu_amoswap((uint32_t)p, v); }
static inline uint32_t atomic_add(volatile uint32_t *p, uint32_t v) { return neorv32_cpu_amoadd((uint32_t)p, v); }
```

Merk dir zwei Tatsachen über NEORV32, die du ab Schritt 3 brauchst. Ein atomarer Befehl
geht **am Datencache vorbei** direkt zum Speicher: Hält der Cache eine dirty Kopie dieses
Blocks, schreibt er sie vorher zurück und verwirft sie. Und `fence rw,rw` lässt den
Datencache jeden dirty Block zurückschreiben und danach jeden Block verwerfen; das
NEORV32-Datenblatt nennt das die „vollständige Synchronisation“.

---

## Schritt 1 · Speedup: eine Aufgabe, ein Kern, dann zwei

[`fw/speedup.c`](../../examples/h3-multicore/fw/speedup.c) hat eine Aufgabe mit 2048
Schritten. Jeder Schritt ist ein kleiner Hash, in Registern gerechnet (der
„compute“-Kernel). Kern 0 erledigt zuerst die ganze Aufgabe allein, während Kern 1 noch
schläft. Dann startet er Kern 1 auf der zweiten Hälfte, rechnet die erste Hälfte selbst,
wartet, bis Kern 1 meldet, und addiert beide Ergebnisse:

```c
uint32_t one = job(0, N);                    /* gemessen: 1 Kern  */

lab_start_core1(core1);                      /* gemessen: 2 Kerne, von hier ... */
uint32_t s0 = job(0, N / 2);                 /* Kern 1 rechnet derweil job(N / 2, N) */
while (atomic_load(&done1) == 0)
    ;
uint32_t two = s0 + atomic_load(&result1);   /* ... bis hier */
```

Das Ergebnis, das die Testbench prüft, ist `one == two`; 1 heißt also, dass beide Wege
dieselbe Summe ergaben. Bevor du startest: zwei Kerne, je die halbe Arbeit. Welchen
Speedup erwartest du?

```bash
make run PROG=fw/speedup.c
```

```text
2 core(s), kernel: compute
1 core:  233520 cycles
2 cores: 156576 cycles
speedup: 1.49
tb_h3.vhdl:80:5:@5022265ns:(report note): result = 1 after 502217 cycles
tb_h3.vhdl:83:5:@5022265ns:(report note): PASS
```

**1,49, nicht 2.** Sieh dir das Diagramm noch einmal an. Mit `CACHES=0` wird jeder
Befehl, den ein Kern ausführt, über den einen Bus aus dem IMEM geholt. Beide Kerne
laufen dieselbe Schleife, beide brauchen den Bus in fast jedem Takt, also lässt der
Arbiter sie abwechselnd dran. Der zweite Kern brachte Rechenleistung, aber keine
Speicherbandbreite. Gib jedem Kern einen eigenen Befehls- und Datencache, und die
meisten Fetches bleiben im Kern:

```bash
make run PROG=fw/speedup.c CACHES=1
```

```text
2 core(s), kernel: compute
1 core:  233582 cycles
2 cores: 118439 cycles
speedup: 1.97
tb_h3.vhdl:80:5:@4842165ns:(report note): result = 1 after 484207 cycles
tb_h3.vhdl:83:5:@4842165ns:(report note): PASS
```

**1,97.** Tausch jetzt die Aufgabe gegen eine, die in jedem Schritt den Speicher
anfasst: die Summe eines 8-KiB-Arrays (`KERNEL=memory`):

```bash
make run PROG=fw/speedup.c KERNEL=memory
make run PROG=fw/speedup.c KERNEL=memory CACHES=1
```

<details>
<summary>Ausgabe (nur die Zeilen des Programms)</summary>

```text
2 core(s), kernel: memory
1 core:  49187 cycles
2 cores: 29544 cycles
speedup: 1.66
2 core(s), kernel: memory
1 core:  53362 cycles
2 cores: 28303 cycles
speedup: 1.88
```
</details>

| Kernel | `CACHES=0` | `CACHES=1` |
|---|---|---|
| compute (Register) | 1,49 | 1,97 |
| memory (Array-Summe) | 1,66 | 1,88 |

Zwei Lektionen in vier Zahlen:

- **Eine gemeinsame Ressource ist ein serieller Teil.** Gene Amdahl argumentierte 1967,
  dass der Teil einer Aufgabe, der sich nicht verteilen lässt, den Gewinn durch mehr
  Prozessoren begrenzt. Die übliche Form seines Arguments: Läuft ein Anteil *p* der
  Arbeit parallel auf *n* Kernen, ist der Speedup höchstens 1 / ((1 − *p*) + *p*/*n*).
  Hier ist der serielle Teil nicht nur Code (Kern 1 starten, die beiden Hälften
  addieren), sondern der Bus: Solange ein Kern ihn benutzt, wartet der andere. Aus 1,97
  ergibt sich *p* zu etwa 0,985; bei 1,49 verhält sich ein Drittel der Zeit, als wäre
  es seriell.
- **Der Cache half dem memory-Kernel auf einem Kern nicht:** 53 362 Takte mit Caches
  gegen 49 187 ohne. Jedes Array-Element wird einmal gelesen, also kann ein Cache es
  nicht wiederverwenden (der Stride-Schritt in H1), und in einem Zweikern-Build mit
  beiden Caches setzt NEORV32 eine Registerstufe in den Bus jedes Kerns
  (`neorv32_top.vhd`), sodass jeder Zugriff, der den Bus doch erreicht, länger dauert.
  Was die Caches hier vor allem bringen, sind die Befehls-Fetches, die nicht mehr um den
  Bus konkurrieren.

---

## Schritt 2 · Ein gemeinsamer Zähler

[`fw/race.c`](../../examples/h3-multicore/fw/race.c): Beide Kerne addieren 1 zum selben
Zähler, je 1000-mal; die Antwort sollte also 2000 sein. Drei Versionen, jede auf beiden
Kernen im selben Moment gestartet:

```c
counter++;                           /* a) einfach                    */
atomic_add(&counter, 1);             /* b) ein atomarer Befehl        */
spin_lock(); counter++; spin_unlock();   /* c) ein Lock um a)            */
```

```bash
make run PROG=fw/race.c
```

```text
2 cores, each adds 1 to one counter 1000 times
plain counter++: counter = 1000 (expected 2000), 36143 cycles
atomic amoadd  : counter = 2000 (expected 2000), 36137 cycles
spinlock (lr/sc): counter = 2000 (expected 2000), 154170 cycles
tb_h3.vhdl:80:5:@2968135ns:(report note): result = 1000 after 296804 cycles
tb_h3.vhdl:83:5:@2968135ns:(report note): PASS
```

Das geprüfte Ergebnis ist der einfache Zähler: **1000 von 2000**. Genau die Hälfte der
Erhöhungen geht verloren. `make dis PROG=fw/race.c` zeigt, warum. `counter++` sind drei
Befehle:

```text
 19a:	00c62683          	lw	a3,12(a2)
 19e:	0685                	addi	a3,a3,1
 1a0:	00d62623          	sw	a3,12(a2)
```

Laden, addieren, speichern. Laden beide Kerne denselben Wert, bevor einer speichert,
speichern beide Wert + 1, und eine Erhöhung ist weg. Das ist eine **Race Condition**.
Hier laufen die beiden Kerne dieselbe Schleife gleich schnell, im Gleichschritt, also
kollidieren sie bei jeder einzelnen Erhöhung. Auf echter Hardware würde der Verlust von
Lauf zu Lauf schwanken, und der Fehler wäre viel schwerer zu finden. Die Simulation ist
deterministisch und zeigt ihn jedes Mal.

Die atomare Version erledigt das Read-Modify-Write in **einem** Befehl, der am Cache
vorbei als eine unteilbare Busoperation zum Speicher geht; der andere Kern kann nicht
dazwischen:

```text
 1b0:	00e8a6af          	amoadd.w	a3,a4,(a7)
```

2000, in derselben Zeit wie die kaputte Version: Auf diesem Bus kostet ein `amoadd`
etwa so viel wie ein Laden und ein Speichern. Atomare Befehle wirken auf ein Wort. Um
mehr zu schützen (eine Liste, einen Puffer mit seinem Index, einen Datensatz aus
mehreren Feldern), brauchst du einen **Lock**. Der Spinlock in `race.c` ist aus der
anderen Hälfte der A-Erweiterung gebaut:

```text
 1ba:	160f26af          	lr.w.aqrl	a3,(t5)        # Lock laden und seine Adresse reservieren
 1be:	e689                	bnez	a3,1c8              # belegt? nochmal versuchen
 1c0:	1aef2eaf          	sc.w.rl	t4,a4,(t5)      # 1 speichern, nur wenn seit lr niemand geschrieben hat
 1c4:	fe0e9be3          	bnez	t4,1ba              # sc gescheitert: von vorn
```

`lr.w` lädt das Lock-Wort und setzt eine Reservierung auf seine Adresse; `sc.w`
speichert nur, wenn die Reservierung noch gilt, und meldet in `t4`, ob es geklappt hat.
Hat der andere Kern das Wort dazwischen geschrieben, scheitert `sc`, und die Schleife
beginnt von vorn. GCC hat diese Schleife aus `__sync_bool_compare_and_swap(&lock, 0, 1)`
erzeugt. Freigeben ist ein atomares Speichern von 0.

Der Lock ist richtig, und **4,3-mal langsamer** (154 170 Takte gegen 36 143): Jede
Erhöhung kostet jetzt ein `lr`, ein `sc`, ein `amoswap`, und obendrein das Warten,
während der andere Kern den Lock hält. Es kommt immer nur ein Kern voran, also das
Gegenteil dessen, wofür der zweite Kern da war. Der Preis des Teilens fällt bei jedem
Zugriff auf die gemeinsamen Daten an. Deshalb teilt Mehrkern-Code so wenig wie möglich:
Jeder Kern zählt in seiner eigenen Variablen, und die Ergebnisse werden einmal am Ende
addiert, wie in `speedup.c`.

---

## Schritt 3 · Einen Wert übergeben

Das häufigste Muster zwischen zwei Kernen ist **Nachrichtenübergabe** (Message
Passing): Ein Kern bereitet Daten vor und setzt dann ein Flag; der andere wartet auf das
Flag und liest dann die Daten.

```c
/* Kern 0 (Erzeuger) */              /* Kern 1 (Verbraucher) */
data = 42;                           while (flag == 0)
flag = 1;                                ;
                                     use(data);
```

[`fw/flag.c`](../../examples/h3-multicore/fw/flag.c) macht genau das. Kern 1 gibt nach
3000 Versuchen auf und meldet 9999. Bevor Kern 0 etwas schreibt, wartet er, bis Kern 1
das Flag einmal gelesen hat; Kern 1 pollt also schon, wie in einem echten System. Das
Ergebnis ist der Wert, den Kern 1 aus `data` gelesen hat. Zuerst ohne Caches:

```bash
make run PROG=fw/flag.c
```

```text
message passing, MODE=0
core 1 read data = 42
tb_h3.vhdl:80:5:@191345ns:(report note): result = 42 after 19125 cycles
tb_h3.vhdl:83:5:@191345ns:(report note): PASS
```

42, wie erwartet: Ohne Caches gibt es von jeder Variablen nur eine Kopie, im DMEM. Jetzt
mit Caches. `MODE=0` ist der Code oben, ohne irgendetwas sonst. Was wird Kern 1 lesen?

```bash
make run PROG=fw/flag.c CACHES=1 MODE=0
```

<details>
<summary>Ausgabe</summary>

```text
message passing, MODE=0
core 1 read data = 9999 (gave up: never saw the flag)
tb_h3.vhdl:80:5:@838455ns:(report note): result = 9999 after 83836 cycles
tb_h3.vhdl:83:5:@838455ns:(report note): PASS
```

Kern 1 **sieht das Flag nie**. Sein erstes Lesen hat den Block mit `flag = 0` in den
Datencache von Kern 1 geholt, und jedes spätere Lesen trifft diese Kopie. Das
`flag = 1` von Kern 0 ging in den Datencache von Kern 0 und bleibt dort: Write-back,
wie in H1. Niemand sagt dem Cache von Kern 1, dass seine Kopie alt ist. Genau das
bedeutet „nicht kohärent“.
</details>

Die naheliegende Abhilfe: Der Erzeuger schreibt seine Daten zurück. `MODE=1` setzt auf
Kern 0 ein `fence w,w` nach `data = 42` und noch eines nach `flag = 1`. Sag das Ergebnis
voraus, dann starte:

```bash
make run PROG=fw/flag.c CACHES=1 MODE=1
```

<details>
<summary>Ausgabe</summary>

```text
message passing, MODE=1
core 1 read data = 9999 (gave up: never saw the flag)
tb_h3.vhdl:80:5:@839845ns:(report note): result = 9999 after 83975 cycles
tb_h3.vhdl:83:5:@839845ns:(report note): PASS
```

Dasselbe. Jetzt stehen 42 und 1 im Speicher, aber Kern 1 liest immer noch seine eigene
alte Kopie des Flags. Veröffentlichen auf einer Seite reicht nicht.
</details>

`MODE=2` ergänzt die andere Seite: Kern 1 macht vor jedem Lesen des Flags ein
`fence r,r`. Das verwirft seine sauberen Cache-Blöcke, und das nächste Lesen geht zum
Speicher.

```bash
make run PROG=fw/flag.c CACHES=1 MODE=2
```

```text
message passing, MODE=2
core 1 read data = 42
tb_h3.vhdl:80:5:@245735ns:(report note): result = 42 after 24564 cycles
tb_h3.vhdl:83:5:@245735ns:(report note): PASS
```

42. Und auch die Reihenfolge der Fences von Kern 0 zählt: Das erste `fence w,w` steht
**zwischen** den beiden Schreibzugriffen. Würde Kern 0 beide schreiben und erst am Ende
einmal fencen, schriebe der Cache die dirty Blöcke in seiner eigenen Reihenfolge zurück
(nach Cache-Index, nicht nach Programmreihenfolge), und Kern 1 könnte das Flag vor den
Daten im Speicher sehen.

Letzte Variante. `MODE=3` benutzt atomare Befehle für das Flag (ein `amoswap` zum Setzen,
ein `amoadd` von 0 zum Lesen) und gar keine Fences. Atomare Befehle gehen zum Speicher,
also wird Kern 1 das Flag sehen. Was wird er aus `data` lesen?

```bash
make run PROG=fw/flag.c CACHES=1 MODE=3
```

<details>
<summary>Ausgabe</summary>

```text
message passing, MODE=3
core 1 read data = 0
tb_h3.vhdl:80:5:@239295ns:(report note): result = 0 after 23920 cycles
tb_h3.vhdl:83:5:@239295ns:(report note): PASS
```

**0.** Kern 1 hat das Flag gesehen und Daten gelesen, die, soweit der Speicher weiß, nie
geschrieben wurden: `data = 42` ist noch dirty im Cache von Kern 0. Der atomare Befehl
hat nur seinen eigenen Block zurückgeschrieben (den des Flags; `flag.c` legt `data` und
`flag` absichtlich in verschiedene 32-Byte-Blöcke). Das ist das schlimmste der vier
Ergebnisse: kein Hänger, kein Fehler, nur eine falsche Zahl.
</details>

![Wo data und flag stehen, wenn Kern 1 nachsieht, in den vier Modi](../../img/de/h3-message-passing.drawio.svg)

Die funktionierende Version hat einen Namen. Das Fence des Schreibers zwischen Daten und
Flag ist ein **Release**: „Alles, was ich vor diesem Punkt geschrieben habe, ist sichtbar,
bevor irgendetwas sichtbar wird, das ich danach schreibe.“ Das Fence des Lesers nach dem
Sehen des Flags (hier: vor jedem Lesen) ist ein **Acquire**: „Nichts, was ich nach diesem
Punkt lese, stammt von vorher.“ Du brauchst beide, als Paar. Das ist nicht spezifisch für
NEORV32:

- Auf Prozessoren mit **kohärenten** Caches, etwa den Cortex-A72-Kernen der Versal-APU,
  würde `MODE=0` das Flag irgendwann sehen. Aber das Speichermodell von Arm erlaubt einem
  Kern, die Schreibzugriffe eines anderen Kerns auf verschiedene Adressen in anderer
  Reihenfolge zu beobachten; Kern 1 könnte also trotzdem `flag = 1` vor `data = 42`
  sehen. Die Fences kommen als Barrieren (`dmb`) oder als Load-Acquire-/Store-Release-
  Befehle zurück.
- In C schreibst du Fences nicht von Hand. C11 hat `atomic_store_explicit(&flag, 1,
  memory_order_release)` und `atomic_load_explicit(&flag, memory_order_acquire)`; der
  Linux-Kernel hat `smp_store_release()` und `smp_load_acquire()`. Der Compiler erzeugt,
  was das Ziel braucht, auch gar nichts auf einer CPU, die die Reihenfolge ohnehin
  garantiert.

---

## Schritt 4 · Zwei Zähler in einem Cache-Block

[`fw/share.c`](../../examples/h3-multicore/fw/share.c) vermeidet alles, was in Schritt 2
schiefging. Kern 0 erhöht nur `a`, Kern 1 nur `b`, je 200-mal. Keine Variable wird von
beiden Kernen geschrieben, und jeder Kern veröffentlicht jede Erhöhung mit
`fence rw,rw`:

```c
struct counters {
    volatile uint32_t a;
#ifdef PAD
    uint32_t pad[7];         /* 28 bytes: b starts in the next 32-byte block */
#endif
    volatile uint32_t b;
};
```

```bash
make run PROG=fw/share.c
make run PROG=fw/share.c CACHES=1
```

<details>
<summary>Ausgabe</summary>

```text
a at 80000020, b at 80000024: the same block
a = 200, b = 200 (expected 200 each)
a at 80000020, b at 80000024: the same block
a = 1, b = 200 (expected 200 each)
```
</details>

Ohne Caches: 200 und 200. Mit Caches: **a = 1**. Die anderen 199 Erhöhungen von Kern 0
sind verloren, obwohl Kern 1 `a` nie geschrieben hat. Die erste Zeile des Programms sagt,
warum: `a` und `b` liegen 4 Byte auseinander, im selben 32-Byte-Block. Ein Cache hält
keine Variablen, er hält Blöcke, und er schreibt einen dirty Block **als Ganzes** zurück:

![Zwei Zähler in einem Block: jedes Zurückschreiben trägt die alte Kopie des anderen Zählers mit](../../img/de/h3-false-sharing.drawio.svg)

Jeder Kern holt den Block, ändert sein eigenes Wort und schreibt alle 32 Byte zurück,
einschließlich seiner alten Kopie des Zählers des anderen Kerns. Wer zuletzt
zurückschreibt, gewinnt den ganzen Block. Wie in Schritt 2 laufen die Kerne hier im
Gleichschritt, also verliert jedes Mal derselbe Kern; bei anderem Timing verlieren beide
Zähler etwas. Leg `b` in den nächsten Block:

```bash
make run PROG=fw/share.c CACHES=1 PAD=1
```

```text
a at 80000020, b at 80000040: different blocks
a = 200, b = 200 (expected 200 each)
tb_h3.vhdl:80:5:@674725ns:(report note): result = 400 after 67463 cycles
tb_h3.vhdl:83:5:@674725ns:(report note): PASS
```

200 und 200. Die 28 Byte Füllung sind die Abhilfe.

Auf kohärenter Hardware liefert dieses Programm auch ohne Füllung das richtige Ergebnis:
Das Kohärenzprotokoll gibt den Block dem Kern, der schreibt, und nimmt ihn dem anderen
weg (ein Protokoll wie MESI führt Buch, welcher Cache welchen Block in welchem Zustand
hält). Aber dann wandert der Block bei jeder Erhöhung zwischen den beiden Caches hin und
her. Das heißt **False Sharing**: Die Kerne teilen keine Daten, nur einen Block, und sie
zahlen dafür mit Zeit, nicht mit falschen Ergebnissen. Die Abhilfe sind dieselben 28
Byte. Der Linux-Kernel hat dafür ein Makro, `____cacheline_aligned_in_smp`, das Daten
pro Kern eine eigene Cache-Zeile gibt.

Das erklärt auch, warum `race.c` für `CACHES=0` gedacht ist. Lock-Wort und Zähler liegen
12 Byte auseinander, in einem Block. Mit Caches schreibt das einfache `counter++` von
Kern 1 den ganzen Block zurück, Lock-Wort eingeschlossen, und das Programm wird nicht
fertig.

---

## Die Preisliste

| Was du gemessen hast | Zahl | Der Preis für … |
|---|---|---|
| Speedup, compute, ohne Caches | 1,49 | einen Bus für zwei Kerne |
| Speedup, compute, mit Caches | 1,97 | Kern 1 starten und die Ergebnisse zusammenführen |
| gemeinsamer Zähler, einfach | 1000 von 2000 | ein Read-Modify-Write, das nicht atomar ist |
| gemeinsamer Zähler, atomar | 2000, gleiche Zeit | hier nichts extra, aber nur für ein Wort |
| gemeinsamer Zähler, Lock mit `lr`/`sc` | 2000, 4,3-fache Zeit | die Kerne abwechselnd arbeiten lassen |
| Nachrichtenübergabe, ohne Fences oder nur beim Schreiber | kommt nie an | fehlende Kohärenz |
| Nachrichtenübergabe, nur atomares Flag | kommt an, mit alten Daten (0) | keine Ordnung der Daten |
| Nachrichtenübergabe, Release + Acquire | 42 | zwei Fences pro Nachricht |
| zwei Zähler, ein Block | a = 1 | Zurückschreiben ganzer Blöcke (kohärente CPUs: False Sharing, Zeit) |

Ein zweiter Kern verdoppelt die Rechenleistung und bringt eine neue Art Fehler: falsche
Ergebnisse, die vom Timing abhängen. Jede Zeile außer den ersten beiden handelt vom
**Teilen**: Je weniger zwei Kerne teilen, desto weniger kosten sie einander. Das ist
wieder die Kette aus H0: Jede Abhilfe (atomare Befehle, Locks, Fences,
Kohärenzprotokolle) löst ein Problem und bringt ihren eigenen Preis.

---

## Wo dir das begegnet

- **Versal-APU** (zwei Cortex-A72-Kerne): Die Hardware hält ihre Caches kohärent, und
  Linux läuft auf beiden als ein System (SMP). Die Schritte 1, 2 und 4 gelten
  unverändert: Amdahl, atomare Befehle und Locks, False Sharing. Schritt 3 gilt als
  **Ordnung**: Arm-Kerne dürfen umordnen, also benutzt Linux-Code
  `smp_store_release()` / `smp_load_acquire()` oder Locks.
- **Versal-RPU** (zwei Cortex-R5F-Kerne): Im Split-Modus laufen sie als zwei getrennte
  Prozessoren, jeder mit seinem eigenen Programm, oft einer bare metal und einer mit
  FreeRTOS (H2). Teilen sich RPU und APU einen Puffer im Speicher, bist du nah an Schritt 3:
  Die Zugriffe der RPU lassen sich so führen, dass sie die Caches der APU sehen, aber
  die APU kann nicht in die Caches der RPU sehen. Die Software der RPU muss explizit
  veröffentlichen und ihre Kopien verwerfen, mit Cache-Wartung.
- **Dein IP-Core mit DMA** ist dasselbe Problem mit nur einer CPU (Schritt 5 in H1). Ein
  Gerät, das Speicher liest oder schreibt, ist ein weiterer „Kern“, dessen Sicht auf den
  Speicher nicht durch den Cache der CPU geht.
- **Xen** gibt jedem Gast virtuelle CPUs und bildet sie auf physische Kerne ab. Ein Gast,
  der glaubt, zwei Kerne zu haben, führt genau den Code aus diesem Labor aus und erbt
  seine Preise.

---

## Was du erreicht hast

- Du hast auf NEORV32 einen zweiten Kern gestartet und gemessen, was er bringt: 1,97×,
  wenn die Kerne nicht konkurrieren, 1,49×, wenn sie sich für jeden Fetch einen Bus
  teilen.
- Du hast gesehen, wie eine Race Condition genau die Hälfte von 2000 Erhöhungen verliert,
  und sie zweimal behoben: mit einem atomaren Befehl und mit einem Spinlock aus
  `lr`/`sc`, zum 4,3-fachen Preis.
- Du hast einen Wert durch Caches, die nicht kohärent sind, von einem Kern zum anderen
  übergeben und festgestellt, dass es ein Fence auf **beiden** Seiten braucht: Release
  und Acquire.
- Du hast gesehen, dass ein Cache ganze Blöcke schreibt und dass zwei Variablen in einem
  Block geteilt sind, egal, was das Programm sagt.

---

## Prüfe dein Verständnis

<details>
<summary>1. Eine Aufgabe ist zu 90 % parallel. Was ist der beste Speedup auf 2 Kernen, und auf 16?</summary>

Amdahl: 1 / (0,1 + 0,9/2) = 1 / 0,55 ≈ 1,8 auf 2 Kernen und 1 / (0,1 + 0,9/16) =
1 / 0,156 ≈ 6,4 auf 16. Selbst mit unendlich vielen Kernen kommt er nie über
1 / 0,1 = 10. Und das setzt voraus, dass der parallele Teil um nichts konkurriert, etwa
um den Bus aus Schritt 1.
</details>

<details>
<summary>2. Warum kostete der atomare Zähler nicht mehr Zeit als der kaputte, der Lock aber das 4,3-Fache?</summary>

`amoadd.w` ist eine Busoperation, die im Speicher liest, addiert und schreibt, etwa so
teuer wie das Laden und Speichern, das das einfache `counter++` ohnehin macht. Der Lock
fügt pro Erhöhung ein `lr`, ein `sc` und ein `amoswap` hinzu, und vor allem serialisiert
er die Kerne: Solange einer den Lock hält, dreht der andere Runden. Deshalb nimmst du
einen einzelnen atomaren Befehl, wenn du nur ein Wort schützt.
</details>

<details>
<summary>3. In Schritt 3, MODE=1, standen Daten und Flag im Speicher. Warum hat Kern 1 sie trotzdem nicht gesehen?</summary>

Weil Kern 1 nie wieder zum Speicher ging. Sein erstes Lesen hat den Block des Flags in
seinen Datencache geholt; jedes spätere Lesen war ein Hit auf dieser Kopie. Ein Fence
auf Kern 0 ändert den Cache von Kern 0 und den Speicher, nicht den Cache von Kern 1.
Kern 1 muss seine Kopie selbst verwerfen (`fence r,r`, die Acquire-Seite).
</details>

<details>
<summary>4. Vier Threads auf einem kohärenten Vierkernprozessor zählen Ereignisse in `counts[thread]`, einem `uint32_t`-Array. Das ist richtig, aber langsam. Warum, und was hilft?</summary>

Die vier Zähler liegen in einer Cache-Zeile (16 Byte einer 64-Byte-Zeile), also nimmt
jede Erhöhung die Zeile den anderen Kernen weg: False Sharing (Schritt 4). Gib jedem
Zähler seine eigene Zeile, zum Beispiel eine Struktur aus Zähler und Füllung auf 64 Byte,
an 64 ausgerichtet.
</details>

**Weiter:** zurück zum [Lernpfad](../../README.de.md), oder lies
[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) §11 noch einmal: der Hypervisor, das
nächste Konzept in der Kette.

## Quellen

- G. M. Amdahl, „Validity of the single processor approach to achieving large scale
  computing capabilities“, AFIPS Spring Joint Computer Conference, 1967, S. 483–485
  (ein Argument in Worten; die Formel ist eine spätere Formalisierung)
- NEORV32 v1.13.9, Datenblatt <https://stnolting.github.io/neorv32/>: Zweikern-
  Konfiguration, Caches und Kohärenz, atomare Speicheroperationen, `neorv32_smp_launch`
- The RISC-V Instruction Set Manual, Volume I: Unprivileged ISA: Erweiterung „A“ (Zaamo,
  Zalrsc), `FENCE`, das Speichermodell RVWMO <https://github.com/riscv/riscv-isa-manual>
- Linux-Kernel, `Documentation/memory-barriers.txt` und `include/linux/cache.h`
- J. L. Hennessy, D. A. Patterson, *Computer Architecture: A Quantitative Approach*,
  6. Auflage (Morgan Kaufmann, 2017), Kapitel 5 „Multiprocessors and Thread-Level
  Parallelism“: Snooping-Kohärenz, False Sharing
- M. S. Papamarcos, J. H. Patel, „A low-overhead coherence solution for multiprocessors
  with private cache memories“, ISCA 1984, S. 348–354 (das Protokoll, das heute MESI heißt)
- AMD AM011, *Versal Adaptive SoC Technical Reference Manual*: APU und RPU

Alle online geprüft; siehe [Quellen](../quellen.md), Teil H.
