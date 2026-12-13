# Tutorial H1 · Der Cache: eine Kopie in der Nähe

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 60 Minuten.
> **Du brauchst:** [Tutorial C3](c3-neorv32.md) abgeschlossen (dieselben Werkzeuge: GHDL,
> ein RISC-V-GCC, `make`, ein `gcc` für den Host). Der Überblick in
> [H0 §6](../erklaerung/h0-wie-wir-hierher-kamen.md#6-cache-19651969) hilft, ist aber
> keine Voraussetzung.
> **Du änderst:** nichts. Du führst vier kleine C-Programme aus und änderst den Cache
> über `make`-Variablen.

[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) hat die Geschichte in einem Satz erzählt:
Die Logik wurde viel rascher schneller als der Speicher, also hält die CPU **eine Kopie
in der Nähe** der Daten, mit denen sie gerade arbeitet. Dieses Tutorial macht den Satz
messbar. Du gibst NEORV32 einen langsamen externen Speicher, setzt seinen Datencache
davor und zählst Takte und Misses mit den eigenen Zählern der CPU. Du wirst sehen:

1. dieselbe Schleife ungecacht, mit kaltem und mit warmem Cache: 56, 21 und 15 Takte
   pro Ladebefehl;
2. warum der Cache ganze Blöcke holt, und den Fall, in dem er dadurch **langsamer** ist
   als gar kein Cache;
3. die Kante, wenn die Daten nicht mehr hineinpassen, und zwei Wörter, die sich ständig
   gegenseitig verdrängen, obwohl der Cache fast leer ist;
4. den Preis der Kopie: ein DMA-Gerät und die CPU, die sich über ein Wort im Speicher
   uneinig sind, bis du einen Befehl ergänzt.

Wie in C3 kannst du bis zum letzten Signal hineinschauen. Hier ist das „DRAM“ VHDL in
deiner Testbench, also bestimmst du, wie langsam es ist.

![Das Lab: NEORV32 mit Datencache, und eine Testbench, die langsamer Speicher, DMA-Gerät und Prüfer zugleich ist](../../img/de/h1-lab-setup.drawio.svg)

---

## Schritt 0 · Das Lab holen

```bash
cd docs/learn/examples/h1-cache
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

`make fetch` klont dasselbe NEORV32-Release wie in C3 nach `work/labs/h1/neorv32`. Die
Testbench [`tb_h1.vhdl`](../../examples/h1-cache/tb_h1.vhdl) unterscheidet sich in vier
Punkten von der aus C3:

- **`DCACHE_EN => true`**: ein Datencache aus `DC_BLOCKS` × `DC_BLOCK` Byte,
  standardmäßig 32 Blöcke zu 32 Byte = **1 KiB**. Der Cache von NEORV32 ist *direkt
  abgebildet* (direct-mapped) und arbeitet mit *Write-back*; beide Begriffe erklären
  wir unten.
- **`XBUS_EN => true`**: der externe Bus von NEORV32. Jede Adresse, die nicht zu IMEM,
  DMEM oder einem Peripheriegerät gehört, geht auf ihn hinaus. Die Testbench antwortet
  darauf als **langsamer Speicher**: Das erste Wort eines Zugriffs dauert `LAT` = 40
  Takte, jedes weitere Wort eines Bursts 1 Takt. So verhält sich DRAM: Eine Zeile zu
  öffnen ist langsam, aus ihr zu streamen ist schnell.
- **Zwei Fenster auf einen Speicher.** Die Testbench dekodiert nur die Adressbits 15..0,
  also erscheinen dieselben 64 KiB bei `0x4000_0000` und bei `0xF000_0000`. NEORV32
  cacht Adressen ab `CACHE_UC_BASE` = `0xF000_0000` nie (dort liegen seine
  Peripheriegeräte). `CACHED[i]` und `UNCACHED[i]` in
  [`fw/lab.h`](../../examples/h1-cache/fw/lab.h) sind also dasselbe Wort, einmal durch
  den Cache gelesen und einmal an ihm vorbei.
- **Zwei zusätzliche Zähler** (`RISCV_ISA_Zihpm`): `mhpmcounter3` zählt Misses des
  Datencaches, `mhpmcounter4` zählt Takte, in denen die CPU auf einen Lade- oder
  Speicherbefehl wartet. `MEASURE()` in `lab.h` liest sie, zusammen mit `mcycle` und
  `minstret`, vor und nach einem Stück Code.

---

## Schritt 1 · Eine Schleife, dreimal

[`fw/sum.c`](../../examples/h1-cache/fw/sum.c) schreibt 0..127 in 128 Wörter (512 Byte)
des langsamen Speichers und summiert sie dann dreimal mit derselben Funktion:

```c
MEASURE(unc,  s1 = sum(UNCACHED, N));   /* am Cache vorbei             */
MEASURE(cold, s2 = sum(CACHED, N));     /* durch ihn, Cache leer       */
MEASURE(warm, s3 = sum(CACHED, N));     /* durch ihn, Daten schon drin */
```

```bash
make run PROG=fw/sum.c
```

```text
sum = 8128 8128 8128
uncached: 7226 cycles, 527 instructions, 0 misses, 5389 wait cycles, 56 cycles/load
cold:     2794 cycles, 527 instructions, 16 misses, 944 wait cycles, 21 cycles/load
warm:     1981 cycles, 527 instructions, 0 misses, 129 wait cycles, 15 cycles/load
tb_h1.vhdl:192:5:@1024275ns:(report note): external bus: 256 word reads, 128 word writes, 272 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1024275ns:(report note): result = 8128 after 102418 cycles
tb_h1.vhdl:200:5:@1024275ns:(report note): PASS
```

Jedes Mal dieselben 527 Befehle; nur das Warten unterscheidet sich.

| Lauf | Takte pro Ladebefehl | Was passiert ist |
|---|---|---|
| ungecacht | 56 | jeder Ladebefehl geht nach draußen: 40 Takte Latenz plus etwa 15 für die Schleife selbst (C3 hat ≈ 4 Takte pro Befehl gezeigt, die Schleife hat 4) |
| kalt | 21 | 16 Misses bei 128 Ladebefehlen: Jeder Miss holt einen **Block** aus 8 Wörtern (32 Byte) als einen Burst. 944 / 16 = **59 Wartetakte pro Miss**, aber die nächsten 7 Ladebefehle treffen |
| warm | 15 | 0 Misses: Die Schleife läuft in ihrem eigenen Tempo. Die 129 Wartetakte sind der Preis des Caches selbst: etwa **1 Takt mehr pro Treffer** |

Die letzte Meldung der Testbench prüft das von der Speicherseite aus. 128 Wörter wurden
ungecacht geschrieben, eines nach dem anderen (128 langsame Zugriffe). Die ungecachte
Summe hat 128 Wörter einzeln gelesen (weitere 128). Der kalte Lauf hat 16 Bursts zu
8 Wörtern gelesen (16 langsame Zugriffe, 128 Wörter). 128 + 128 + 16 = 272 langsame
Zugriffe, 128 + 128 = 256 gelesene Wörter. Der warme Lauf hat den Bus gar nicht berührt.

### Woher weiß der Cache Bescheid?

Ein Miss holt einen Block, aber wohin legt der Cache ihn, und wie findet ein späterer
Ladebefehl ihn wieder? Der Cache teilt jede Adresse in drei Felder:

![Suche nach Adresse 0x4000_0100: Der Index wählt eine Zeile, der Tag sagt, wessen Kopie dort liegt](../../img/de/h1-lookup.drawio.svg)

- **Offset** (Bits 4..0): welches Byte innerhalb des 32-Byte-Blocks;
- **Index** (Bits 9..5): welche der 32 Zeilen. Ein direkt abgebildeter Cache hat für
  jede Adresse genau einen Platz: Zeile = (Adresse / 32) mod 32;
- **Tag** (Bits 31..10): der Rest der Adresse, neben den Daten gespeichert, damit der
  Cache erkennt, *wessen* Kopie in der Zeile liegt. Ein Ladebefehl trifft, wenn die
  Zeile **valid** ist und ihr Tag gleich dem Tag der Adresse ist.

In Hardware ist das ein kleines RAM für die Daten, ein RAM für Tag + Valid + Dirty und
ein Komparator. Alles steht in `rtl/core/neorv32_cache.vhd` (der Zustandsautomat) und
`neorv32_cache_ram.vhd`, wenn du es lesen möchtest.

Die Lehrbuchformel zu diesem Schritt ist die **mittlere Speicherzugriffszeit**
(Average Memory Access Time, Hennessy & Patterson):

> AMAT = Trefferzeit + Missrate × Miss-Strafe

Mit den Zahlen des kalten Laufs: Missrate = 16 / 128 = 12,5 %, Miss-Strafe ≈ 59 Takte,
also kostet ein Ladebefehl im Mittel etwa 1 + 0,125 × 59 ≈ 8 Wartetakte. Gemessen:
944 / 128 = 7,4. Die nächsten beiden Schritte verändern die Missrate.

---

## Schritt 2 · Räumliche Lokalität: was ein Block bringt, und was er kostet

Ein Miss holt 8 Wörter, weil Programme meist die **Nachbarn** dessen brauchen, was sie
gerade benutzt haben: Arrays, Structs, den Stack, den nächsten Befehl. Das ist
*räumliche Lokalität*. [`fw/stride.c`](../../examples/h1-cache/fw/stride.c) prüft sie:
immer 128 Ladebefehle, jedes Mal mit leerem Cache, aber der Abstand zwischen zwei
Ladebefehlen (der **Stride**) verdoppelt sich von 4 auf 64 Byte.

```bash
make run PROG=fw/stride.c
```

```text
cache: 32 blocks of 32 bytes
stride 4 bytes: 16 misses for 128 loads, 24 cycles/load
stride 8 bytes: 32 misses for 128 loads, 30 cycles/load
stride 16 bytes: 64 misses for 128 loads, 43 cycles/load
stride 32 bytes: 128 misses for 128 loads, 68 cycles/load
stride 64 bytes: 128 misses for 128 loads, 68 cycles/load
tb_h1.vhdl:192:5:@1173605ns:(report note): external bus: 2944 word reads, 0 word writes, 368 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1173605ns:(report note): result = 128 after 117351 cycles
tb_h1.vhdl:200:5:@1173605ns:(report note): PASS
```

Misses = Ladebefehle × Stride / 32, bis jeder Ladebefehl in einem neuen Block landet.
Ab dann schau auf den Preis: **68 Takte pro Ladebefehl, mehr als die 56 aus Schritt 1
ganz ohne Cache.** Jeder Miss holt 8 Wörter (40 + 7 Takte), und das Programm benutzt
eines davon. Der Cache setzt Lokalität voraus. Hat das Programm keine, holt jeder Miss 7 Wörter,
die das Programm nie benutzt, und der Cache kostet mehr, als er spart.

### Vorhersage: größere Blöcke

Gleiche Cachegröße (1 KiB), aber 16 Blöcke zu 64 Byte. Welche Strides werden besser,
welche schlechter? Schreib es auf, dann:

```bash
make run PROG=fw/stride.c DC_BLOCKS=16 DC_BLOCK=64 EXPECT=128
```

<details>
<summary>Ausgabe</summary>

```text
cache: 16 blocks of 64 bytes
stride 4 bytes: 8 misses for 128 loads, 21 cycles/load
stride 8 bytes: 16 misses for 128 loads, 25 cycles/load
stride 16 bytes: 32 misses for 128 loads, 32 cycles/load
stride 32 bytes: 64 misses for 128 loads, 47 cycles/load
stride 64 bytes: 128 misses for 128 loads, 76 cycles/load
tb_h1.vhdl:196:5:@1122805ns:(report note): result = 128 after 112271 cycles
tb_h1.vhdl:200:5:@1122805ns:(report note): PASS
```

Kleine Strides halbieren ihre Misses: Ein langsamer Zugriff bringt jetzt 16 Wörter. Bei
Stride 64 aber streamt jeder Miss 16 Wörter für eines, und der Preis steigt von 68 auf
76 Takte. Größere Blöcke sind besser fürs Streamen und schlechter für verstreute
Zugriffe. Bei fester Cachegröße bedeuten sie außerdem weniger Zeilen, was die Konflikte
aus Schritt 3 wahrscheinlicher macht. Die Blockgröße ist ein Kompromiss; der Cortex-A72
in Versal nutzt 64-Byte-Zeilen.
</details>

---

## Schritt 3 · Das Working Set, und zwei Wörter, die sich nicht vertragen

Der warme Lauf in Schritt 1 hatte keine Misses, weil 512 Byte in 1 KiB passen. Was,
wenn nicht? [`fw/workset.c`](../../examples/h1-cache/fw/workset.c) hat zwei Teile.
**A** summiert Arrays mit ¼, ½, 1 und 2 × der Cachegröße, jeweils vier Durchläufe, und
misst die Durchläufe 2 bis 4. **B** liest zwei Wörter abwechselnd, 100-mal: einmal
32 Byte auseinander, einmal genau 1 KiB (eine Cachegröße) auseinander.

```bash
make run PROG=fw/workset.c
```

```text
cache: 1024 bytes (32 blocks of 32 bytes)
A: array size -> misses in passes 2..4, cycles/load
  256 bytes: 0 misses, 15 cycles/load
  512 bytes: 0 misses, 15 cycles/load
  1024 bytes: 0 misses, 15 cycles/load
  2048 bytes: 192 misses, 21 cycles/load
B: two words, 100 rounds -> misses
  32 bytes apart: 2 misses, 23 cycles/round
  1024 bytes apart: 200 misses, 124 cycles/round
tb_h1.vhdl:192:5:@1855325ns:(report note): external bus: 4112 word reads, 0 word writes, 514 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1855325ns:(report note): result = 7 after 185523 cycles
tb_h1.vhdl:200:5:@1855325ns:(report note): PASS
```

**A** ist eine Kante, keine Rampe. Bis 1 KiB trifft jeder wiederholte Durchlauf. Bei
2 KiB verfehlt *jeder* Block in *jedem* Durchlauf (64 Blöcke × 3 Durchläufe = 192). Das
Array wandert pro Durchlauf zweimal von Zeile 0 bis 31 durch den Cache, und die zweite
Hälfte verdrängt die erste immer, bevor sie wieder gebraucht wird. Ein Byte zu groß
kostet so viel wie viel zu groß.

**B** ist seltsamer. Zwei Wörter, 8 Byte Daten, in einem 1-KiB-Cache, und **jeder
Ladebefehl verfehlt**. Schau ins Diagramm zur Adresssuche: `0x4000_0000` und
`0x4000_0400` haben denselben Index (Zeile 0) und verschiedene Tags. Ein direkt
abgebildeter Cache hat für beide genau einen Platz, also wirft jeder Ladebefehl den
anderen hinaus.

Mark Hills klassische Einteilung der Misses (die „drei Cs“, aus seiner Dissertation von
1987) benennt, was du gerade gesehen hast:

| Miss-Art | Ursache | Gesehen in | Abhilfe in Hardware |
|---|---|---|---|
| **compulsory** (Pflicht) | erste Berührung eines Blocks | Schritt 1 kalt, Durchlauf 1 in A | größere Blöcke, Prefetching |
| **capacity** (Kapazität) | das Working Set ist größer als der Cache | A bei 2 KiB | ein größerer Cache |
| **conflict** (Konflikt) | Adressen konkurrieren um dieselbe Zeile | B bei 1 KiB | **Assoziativität**: 2, 4 … Plätze pro Index, gewählt von einer Ersetzungsstrategie |

Ein *2-fach satzassoziativer* Cache hätte zwei Zeilen pro Index, und B würde ab der
ersten Runde treffen. Das kostet einen zweiten Tag-Komparator und eine Entscheidung,
welcher Weg ersetzt wird.
Der L1-Datencache des Cortex-A72 zum Beispiel ist 2-fach satzassoziativ mit
64-Byte-Zeilen. Auch Software kann Konflikte vermeiden: Lege Daten, die
zusammen benutzt werden, nicht genau eine Cachegröße auseinander.

---

## Schritt 4 · Der Preis: zwei Kopien eines Worts

H0 hat gesagt, jede „Kopie in der Nähe“ kostet **Kohärenz**: Es gibt jetzt zwei
Versionen der Daten, und jemand muss sie in Übereinstimmung halten. Die CPU sieht ihre
Kopie, andere Master am Bus aber sehen den Speicher. In einem FPGA-Design sind das deine
DMA-Engines und deine IP-Cores.
[`fw/stale.c`](../../examples/h1-cache/fw/stale.c) teilt ein Wort (Offset `0x100`)
zwischen der CPU und dem DMA-Gerät der Testbench:

```bash
make run PROG=fw/stale.c
```

```text
a) CPU writes 111 through the cache
tb_h1.vhdl:165:11:@51495ns:(report note): DMA device reads  0x40000100 in memory: 0
b) CPU flushes (fence w,w)
tb_h1.vhdl:165:11:@84375ns:(report note): DMA device reads  0x40000100 in memory: 111
c) device writes 222, CPU reads again
tb_h1.vhdl:169:11:@123615ns:(report note): DMA device writes 0x40000100 in memory: 222
   CPU reads 111 through the cache, 222 around it
d) CPU invalidates (fence r,r) and reads again
   CPU reads 222 through the cache
tb_h1.vhdl:192:5:@342555ns:(report note): external bus: 17 word reads, 8 word writes, 4 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@342555ns:(report note): result = 222 after 34246 cycles
tb_h1.vhdl:200:5:@342555ns:(report note): PASS
```

Beide Richtungen gehen schief:

- **a) Von der CPU zum Gerät.** Der Cache von NEORV32 arbeitet mit **Write-back**: Ein
  Speicherbefehl ändert nur die Kopie und markiert die Zeile als **dirty**. Der
  Speicher bekommt den Wert später, wenn die Zeile verdrängt wird. Das Gerät liest den
  Speicher und sieht 0. Ein *Write-through*-Cache würde sofort auch den Speicher
  schreiben, um den Preis eines Buszugriffs pro Speicherbefehl.
- **b)** `fence w,w` lässt NEORV32 jede dirty Zeile zurückschreiben (ein **Clean**,
  oder *Flush*). Die 8 geschriebenen Wörter in der Busmeldung sind genau dieser eine
  Block. Jetzt sieht das Gerät 111.
- **c) Vom Gerät zur CPU.** Das Gerät schreibt 222 in den Speicher. Die CPU hält noch eine
  gültige, saubere Kopie des Blocks, also trifft ihr Ladebefehl und liefert **111:
  veraltete Daten**. Das ungecachte Fenster, das den Speicher liest, zeigt 222.
- **d)** `fence r,r` verwirft jede saubere Zeile (ein **Invalidate**). Der nächste
  Ladebefehl verfehlt, holt den Block und liefert 222.

`fence` ist der RISC-V-Befehl, der Speicherzugriffe ordnet; NEORV32 nutzt ihn, um seine
Caches zu säubern und zu invalidieren (siehe `lab_cache_flush()` und
`lab_cache_invalidate()` in `lab.h`). Jede Architektur hat eine Variante dieser zwei
Operationen:

| | Bevor das Gerät **liest**, was die CPU geschrieben hat | Bevor die CPU **liest**, was das Gerät geschrieben hat |
|---|---|---|
| Operation | Clean (zurückschreiben) | Invalidate |
| NEORV32 | `fence w,w` | `fence r,r` |
| RISC-V Zicbom | `cbo.clean` | `cbo.inval` |
| Arm (AArch64) | `DC CVAC` | `DC IVAC` |
| Linux-Treiber | `dma_sync_single_for_device()` | `dma_sync_single_for_cpu()` |

In einem Linux-Treiber rufst du die letzte Zeile auf, und der Kernel erzeugt die Befehle
für die Architektur: Das ist die Treiberschicht aus
[A6](../erklaerung/a6-was-ein-betriebssystem-tut.md) bei der Arbeit. Die Alternative ist
**Kohärenz** in Hardware: ein Interconnect, über den Geräte in die Caches der CPU
schauen (snoopen) können, sodass niemand daran denken muss. Das kostet Fläche, Strom und
Entwicklungsaufwand. Mit zwei CPU-Kernen tritt dasselbe Problem zwischen ihren Caches
auf; das ist ein späteres Kapitel.

Der Fehler aus Schritt c ist ein Klassiker in FPGA-SoCs. Dein IP-Core schreibt
Ergebnisse per DMA, die CPU liest alte Werte, und alles funktioniert in der Simulation
ohne Cache und scheitert auf dem Board.

---

## Schritt 5 · Optional: gar kein Cache

```bash
make run PROG=fw/sum.c DCACHE=0
```

```text
sum = 8128 8128 8128
uncached: 7097 cycles, 527 instructions, 0 misses, 5249 wait cycles, 55 cycles/load
cold:     7097 cycles, 527 instructions, 0 misses, 5247 wait cycles, 55 cycles/load
warm:     7101 cycles, 527 instructions, 0 misses, 5249 wait cycles, 55 cycles/load
tb_h1.vhdl:196:5:@1138015ns:(report note): result = 8128 after 113792 cycles
tb_h1.vhdl:200:5:@1138015ns:(report note): PASS
```

Ohne Cache kosten alle drei Läufe gleich viel, und der ungecachte Lauf ist **1 Takt
pro Ladebefehl schneller** als mit vorhandenem Cache (55 statt 56). Auch ein Zugriff,
der am Cache vorbeigeht, muss durch dessen Prüfungen. Ein Cache ist nicht umsonst, selbst
wenn du ihn nicht benutzt.

---

## Wo du das wiedertriffst

- **Versal-APU** (Cortex-A72, Versal-Bausteine der ersten Generation): pro Kern 48 KiB
  Befehls- und 32 KiB Daten-L1-Cache, 1 MiB gemeinsamer L2. Linux, Xen und deine Anwendungen laufen ständig mit diesen Caches.
  Schritt 3 ist der Grund, warum „der Code wurde 3-mal langsamer, als die Tabelle
  gewachsen ist“ oft kein Fehler ist.
- **Versal-RPU** (Cortex-R5F): pro Kern 32 KiB Befehls- und 32 KiB Datencache **und**
  128 KiB Tightly-Coupled Memory (TCM), ein RAM direkt am Kern mit fester Latenz
  (256 KiB, wenn die beiden Kerne im Lock-Step laufen). Echtzeit-Code legt seinen heißen Code und seine
  Daten in den TCM. Schritt 1 hat gezeigt, warum: Dieselbe Schleife brauchte je nach
  Vorgeschichte 21 oder 15 Takte pro Ladebefehl. Wenn du eine Deadline *garantieren*
  musst, ist ein Zeitverhalten, das von der Vorgeschichte abhängt, ein Problem: Die
  Analyse der Worst-Case-Ausführungszeit muss es eingrenzen (Wilhelm u. a.). Daran
  knüpft das RTOS-Kapitel (H2) an.
- **Dein DMA-IP**: Schritt 4. Entweder ist der Interconnect kohärent, oder der Treiber
  macht Clean und Invalidate, oder der Puffer ist ungecacht (wie das Fenster bei
  `0xF000_0000`).

---

## Was du erreicht hast

- Du hast die Speichermauer und die Antwort des Caches an echter RTL gemessen:
  56, dann 21, dann 15 Takte pro Ladebefehl.
- Du weißt, wie ein direkt abgebildeter Cache ein Wort findet (Offset, Index, Tag,
  Valid, Dirty) und wo das im VHDL von NEORV32 steht.
- Du hast die drei Arten von Misses entstehen sehen und kennst die Antwort der Hardware
  auf jede.
- Du hast den Cache verlieren sehen: ohne Lokalität (68 > 56) und ungenutzt (56 > 55).
- Du hast veraltete Daten in beide Richtungen erzeugt und mit Clean und Invalidate
  behoben, denselben Operationen, die ein Linux-DMA-Treiber ausführt.

---

## Prüfe dein Verständnis

<details>
<summary>1. Eine Schleife liest eine 4-KiB-Tabelle einmal von vorn bis hinten. Hilft ein 1-KiB-Cache, und warum?</summary>

Ja, allein durch räumliche Lokalität: Es ist Schritt 2 mit Stride 4. Jeder Miss bringt
8 Wörter, also treffen 7 von 8 Ladebefehlen (der kalte Lauf aus Schritt 1: 21 statt 56
Takte pro Ladebefehl). Dass die Tabelle nicht hineinpasst, spielt keine Rolle, weil
nichts zweimal gelesen wird. Die Kapazität zählt nur bei Wiederverwendung (Schritt 3).
</details>

<details>
<summary>2. Bei 32-Byte-Blöcken und 32 Zeilen: Welche Adressen teilen sich eine Zeile mit 0x4000_0100?</summary>

Jede Adresse mit denselben Bits 9..5, also jede `0x4000_0100 + k × 1024`
(`0x4000_0500`, `0x4000_0900`, …). Allgemein: Adressen, die eine Cachegröße
auseinanderliegen. Das ist das Muster aus Schritt 3B und aus der Notiz im Diagramm zur
Adresssuche.
</details>

<details>
<summary>3. Dein IP-Core schreibt per DMA ein Bild ins DDR und löst einen Interrupt aus. Der Linux-Treiber liest danach das Bild und sieht manchmal Teile des vorherigen. Was fehlt?</summary>

Das Invalidate vor dem Lesen (Schritt 4 c/d): Die CPU hat noch Blöcke des alten Bilds in
ihrem Cache, und ihre Ladebefehle treffen sie. In Linux erledigt das die DMA-API,
`dma_sync_single_for_cpu()` oder das Unmap eines Streaming-Mappings, außer das Gerät ist
kohärent angebunden. „Manchmal“, weil es davon abhängt, welche Blöcke noch im Cache
liegen: Das von der Vorgeschichte abhängige Zeitverhalten aus H0 zeigt sich hier als von
der Vorgeschichte abhängige Daten.
</details>

<details>
<summary>4. Warum macht NEORV32 alles ab 0xF000_0000 ungecacht, und warum willst du das für ein Peripheriegerät?</summary>

Dort liegen die Peripheriegeräte (`0xFFE0_0000`). Ein Statusregister ändert sich von
selbst, und eine gecachte Kopie würde für immer einen alten Wert zeigen. Ein Schreiben
in ein Steuerregister muss das Gerät jetzt erreichen, nicht erst, wenn die Zeile
verdrängt wird. Jedes SoC markiert Gerätespeicher als ungecacht: Arm über die
Speicherattribute in seinen Seitentabellen
([A5](../erklaerung/a5-virtueller-speicher-und-mmu.md)), NEORV32 über eine feste
Adressgrenze.
</details>

**Weiter:** zurück zum [Lernpfad](../../README.de.md), oder lies
[H0](../erklaerung/h0-wie-wir-hierher-kamen.md) §6 und §7 noch einmal: Das nächste
Kapitel (H2, Bare Metal vs. RTOS) greift die RPU und ihren TCM auf.

## Quellen

- NEORV32-Datenblatt <https://stnolting.github.io/neorv32/>, Abschnitte
  [Data Cache](https://stnolting.github.io/neorv32/#_data_cache_dcache),
  [External Bus Interface](https://stnolting.github.io/neorv32/#_processor_external_bus_interface_xbus),
  [Hardware Performance Monitors](https://stnolting.github.io/neorv32/#_zihpm_isa_extension)
- NEORV32-Quellcode, v1.13.9: `rtl/core/neorv32_cache.vhd` („direct-mapped“,
  „write-back & write-allocate“), `neorv32_core_complex.vhd` (wie `fence` säubert und
  invalidiert)
- Hennessy & Patterson, *Computer Architecture: A Quantitative Approach*, 6. Auflage,
  Anhang B (AMAT, die drei Cs, Assoziativität)
- M. D. Hill, *Aspects of Cache Memory and Instruction Buffer Performance*, Dissertation,
  UC Berkeley, 1987 (die drei Cs); M. D. Hill, A. J. Smith, „Evaluating Associativity
  in CPU Caches“, IEEE Transactions on Computers 38(12), Dezember 1989
- M. V. Wilkes, „Slave Memories and Dynamic Storage Allocation“, IEEE Transactions on
  Electronic Computers, April 1965
- R. Wilhelm u. a., „The worst-case execution-time problem“, ACM TECS 7(3), 2008
- Arm Technical Reference Manuals zu Cortex-A72 und Cortex-R5 (Caches, TCM)
- RISC-V Zicbom (Cache-Block-Verwaltung) in der RISC-V-CMO-Spezifikation
- Arm-A-Profil-Architektur: `DC CVAC`, `DC IVAC`
- Linux-Kernel, *Dynamic DMA mapping Guide* (dma-api-howto)
- AMD Versal Adaptive SoC Technical Reference Manual (AM011): Speicher von APU und RPU

Alle online geprüft; siehe [Quellen](../quellen.md), Teil H.
