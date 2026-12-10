# H0 · Wie wir hierher kamen: die Probleme hinter den Konzepten

> **Diátaxis-Typ:** Erklärung. Dieses Kapitel ist zum Lesen, nicht zum Ausprobieren.
> **Lesezeit:** etwa 30 Minuten.
> **Weiter:** [A1 · Was eine CPU ist](a1-was-eine-cpu-ist.md), oder jedes Kapitel, auf das die Übersicht unten zeigt.

Single Core, Interrupts, Cache, Bare Metal, RTOS, U-Boot, Multicore, Hypervisor: In einem
Datenblatt sieht das aus wie eine Liste von Features. In Wirklichkeit ist es eine Kette
von **Antworten auf Probleme**, und fast jede Antwort hat das nächste Problem erzeugt.

Das kennst du aus dem Hardware-Design. Du fügst ein Pipeline-Register ein, um das Timing
zu schaffen, und hast jetzt einen Takt Latenz. Du fügst Forwarding ein, um die Latenz zu
verstecken, und hast jetzt einen Multiplexer im kritischen Pfad. Die Informatik hat
dasselbe 80 Jahre lang erlebt. Wenn du weißt, welches Problem ein Konzept löst und was es
kostet, weißt du, wann du es einsetzt, und wann nicht.

Nach diesem Kapitel weißt du für jedes Konzept:

- für welches **Problem** es erfunden wurde;
- welchen **Preis** es kostet, oft das nächste Problem;
- **wo** es dir auf einem Versal-Baustein und in diesem Repository begegnet.

---

## 1. Die Kette im Überblick

![Jede Lösung erzeugt das nächste Problem](../../img/de/h0-chain.drawio.svg)

Lies Zeile für Zeile: ein Problem (rot), die Lösung mit ihren ersten Beispielen (blau)
und was die Lösung kostet (gelb). Ein roter Pfeil heißt: Dieser Preis wurde zum nächsten
Problem. Ein gestricheltes Problem kam von außen: neue Technik, Physik oder ein neuer
Markt.

Die Jahreszahlen zeigen, wann eine Idee zuerst auftauchte, nicht wann sie verbreitet
war. Ideen haben oft Jahrzehnte gewartet: Der Hypervisor stammt aus den 1960ern, kam aber
erst um 2010 auf eingebettete Arm-Chips.

## 2. Speicherprogramm und Single Core (1945–1948)

**Problem.** Frühe elektronische Rechner wurden für eine Aufgabe eingerichtet, indem man
Kabel steckte und Schalter stellte. Eine neue Aufgabe hieß: die Maschine neu verdrahten.

**Idee.** Die Befehle in denselben Speicher legen wie die Daten. John von Neumanns *First
Draft of a Report on the EDVAC* (30. Juni 1945) beschreibt einen großen internen Speicher
für beides. Am 21. Juni 1948 führte das Manchester „Baby“ als erste Maschine ein Programm
aus, das in ihrem eigenen elektronischen Speicher stand.

**Preis.** Eine CPU, ein Befehl nach dem anderen. Wenn das Programm auf ein langsames
Gerät wartet, wartet die ganze Maschine.

**Heute.** Jeder Kern auf einem Versal ist immer noch diese Maschine. In der Sprache der
IP-Cores ([A1](a1-was-eine-cpu-ist.md)) ist sie eine Zustandsmaschine, deren nächste
Aktion aus einem RAM kommt. Du hast eine in [C1](../tutorials/c1-eine-cpu-in-vhdl.md)
gebaut: `firmware.hex` ist das gespeicherte Programm.

## 3. Interrupts (1953–1954)

**Problem.** Ein Programm, das auf ein Gerät wartet, muss *pollen*: ein Status-Bit lesen,
immer wieder. Das ist die Warteschleife, die du in VHDL nie schreiben würdest, weil die
Hardware einfach ein Signal setzen kann.

**Idee.** Genau das: Das Gerät setzt ein Signal, die CPU unterbricht, was sie tut, führt
einen Handler aus und macht dann weiter. Die UNIVAC 1103 (1953) wird oft als erster
Rechner mit Interrupts genannt; Mark Smothermans Geschichte der Interrupts sieht die
ersten I/O-Interrupts beim NBS DYSEAC (1954).

**Preis.** Jetzt gibt es Nebenläufigkeit in einer einzigen CPU: Der Handler kann zwischen
zwei beliebigen Befehlen deines Programms laufen und muss alles so hinterlassen, wie er
es vorgefunden hat. Und jedes Programm musste seinen eigenen Geräte- und Interrupt-Code
mitbringen.

**Heute.** Der `irq`-Pin deines IPs, der GIC, der Handler des Treibers: Kapitel
[A3](a3-interrupts.md). In [C3](../tutorials/c3-neorv32.md), Schritt 4, hast du gesehen,
wie ein Timer-Interrupt eine Schleife 9-mal trifft, ohne dass sie es merkt, und hast die
CPU dann in einen Interrupt-Sturm getrieben.

## 4. Das Betriebssystem (1956–1991)

**Problem.** Jedes Programm brachte eigenen Code mit, um Programme zu laden, Geräte zu
bedienen und Interrupts zu behandeln, und die teure Maschine stand still, während der
nächste Auftrag von Hand eingerichtet wurde.

**Idee.** Ein Programm, das im Speicher bleibt und die Maschine für alle anderen
verwaltet. Das System GM-NAA I/O für die IBM 704 bei General Motors (1956), ein
Batch-Monitor, wird oft das erste Betriebssystem genannt. Unix (Bell Labs, ab 1969) und
Linux (im August 1991 von Linus Torvalds angekündigt) sind seine Nachfahren auf deinem
Board.

**Preis.** Programme teilen sich jetzt eine Maschine. Ohne Schutz überschreibt ein
fehlerhaftes Programm die anderen, oder das Betriebssystem selbst.

**Heute.** Linux in dom0 und in Gästen: Kapitel [A6](a6-was-ein-betriebssystem-tut.md).

## 5. Privilegstufen und virtueller Speicher (1962)

**Problem.** Teilen braucht Schutz, und Programme werden größer als der Speicher.

**Idee.** Zwei Mechanismen, meist zusammen. *Privilegstufen*: Nur das Betriebssystem darf
bestimmte Befehle ausführen und bestimmte Register anfassen. *Virtueller Speicher*: Jede
Adresse, die ein Programm benutzt, wird von der Hardware übersetzt, sodass jedes Programm
seinen eigenen Adressraum sieht und Seiten, die nicht hineinpassen, auf einem langsameren
Speicher liegen können. Der Atlas-Rechner (University of Manchester und Ferranti, 1962)
führte den virtuellen Speicher ein; seine Entwickler nannten ihn „one-level store“.

**Preis.** Jeder Speicherzugriff braucht jetzt eine Übersetzung, die weitere
Speicherzugriffe braucht (Seitentabellen), und der Speicher ist ohnehin langsamer als die
CPU. Die Hardware bekommt einen Übersetzungs-Cache, den TLB, damit das bezahlbar bleibt.

**Heute.** EL0–EL3 auf der Versal-APU ([A4](a4-privilegstufen-und-exceptions.md)), die MMU
und die Seitentabellen ([A5](a5-virtueller-speicher-und-mmu.md)). In
[C3](../tutorials/c3-neorv32.md) hast du die RISC-V-Variante des Sprungs in eine höhere
Privilegstufe gesehen: `mcause`, `mepc`, `mtvec`.

## 6. Cache (1965–1969)

**Problem.** Die Logik wurde viel rascher schneller als der Speicher. Eine CPU, die bei jedem
Zugriff auf den Hauptspeicher wartet, läuft mit der Geschwindigkeit des Speichers. (1995
gaben Wulf und McKee dem Problem seinen bleibenden Namen: die *Memory Wall*.)

**Idee.** Eine kleine, schnelle Kopie des zuletzt benutzten Speichers halten, weil
Programme dieselben Daten und benachbarte Adressen gern wiederverwenden. Maurice Wilkes
beschrieb das 1965 als „slave memory“. Die IBM System/360 Model 85 (angekündigt 1968) war
die erste Maschine der System/360-Familie mit Cache und gilt allgemein als erster
kommerzieller Rechner mit Cache. In deinen Designs ist es der BRAM-Puffer vor dem DDR,
plus die Logik, die entscheidet, was drin bleibt.

**Preis.** Zwei neue Probleme. Eine Kopie kann vom Original abweichen, zum Beispiel wenn
eine DMA-Engine oder ein anderer Kern den Speicher beschreibt: Das ist *Kohärenz*. Und
die Dauer eines Zugriffs hängt jetzt davon ab, was vorher passiert ist; das macht das
Timing im schlechtesten Fall schwer vorhersagbar.

**Heute.** Jeder A72-Kern im Versal hat seinen eigenen L1-Cache, beide teilen sich einen
L2 mit 1 MB. Für Code mit harten Deadlines haben die R5F-Kerne in der RPU stattdessen eng
gekoppelte Speicher (TCM): kein Cache, also hängt das Timing nicht von der Vorgeschichte
ab.

## 7. Mikrocontroller und Bare Metal (1971–1974)

**Problem.** Integrierte Schaltungen machten es möglich, einen Rechner *in* ein Produkt
zu bauen: einen Taschenrechner, eine Waschmaschine. Ein Rechnerraum passt da nicht hinein,
ein Betriebssystem auch nicht.

**Idee.** Die ganze CPU auf einem Chip (Intel 4004, 1971, der erste kommerzielle
Mikroprozessor), dann CPU, Speicher und I/O auf einem Chip: der Mikrocontroller (TI
TMS1000, angekündigt 1974, auf Basis von TIs Taschenrechner-Chip TMS1802 von 1971). Die
Software läuft **Bare Metal**: kein Betriebssystem, nur dein Programm, meist eine
Endlosschleife:

```c
int main(void)
{
    init_hardware();
    while (1) {              /* die „Super-Loop“ */
        read_sensors();
        control_motor();
        update_display();
    }
}
```

**Preis.** Jede Aufgabe wartet auf jede andere. Dauert `update_display()` 5 ms, wartet
die Motorsteuerung 5 ms, jedes Mal. Weitere Aufgaben mit eigenen Deadlines passen nicht
in eine Schleife.

**Heute.** Alle drei Labs C1–C3 sind Bare Metal. Auf Versal läuft Bare-Metal-Code auf der
RPU oder auf einem Soft-Core in der PL.

## 8. Das Echtzeit-Betriebssystem (1980er)

**Problem.** Mehrere Aufgaben mit verschiedenen Deadlines auf einer kleinen CPU: der
Motor alle 100 µs, die Anzeige alle 20 ms, das Netzwerk, wann immer ein Paket kommt.

**Idee.** Das Programm in *Tasks* mit Prioritäten aufteilen. Ein kleiner Kern, angetrieben
von einem Timer-Interrupt, führt immer die dringendste Task aus, die bereit ist, und
unterbricht dafür bei Bedarf eine weniger dringende. Anders als ein Desktop-Betriebssystem
ist ein RTOS so gebaut, dass man die Antwortzeit im schlechtesten Fall berechnen kann.
VRTX von Hunter & Ready (Anfang der 1980er) war das erste kommerziell erhältliche RTOS;
FreeRTOS, um 2003 von Richard Barry begonnen, ist das, dem du heute am ehesten begegnest.

**Preis.** Mehr Code, und neue Arten von Fehlern: Tasks, die Daten teilen, brauchen
Locks, und eine Task mit niedriger Priorität, die einen Lock hält, kann eine mit hoher
Priorität blockieren.

**Heute.** Auf der RPU eines Versal läuft typischerweise ein RTOS oder Bare-Metal-Code.
Der Herzschlag jedes RTOS ist der Timer-Interrupt, den du in
[C3](../tutorials/c3-neorv32.md) programmiert hast.

## 9. Bootloader und Device Tree (1994–2011)

**Problem.** Ein Betriebssystemkern soll auf tausenden verschiedenen Boards laufen. Aber
der Kern muss wissen, was auf dem Board ist: wie viel Speicher, welcher UART an welcher
Adresse, welche Interrupt-Nummer. Jahrelang hatte Linux auf Arm C-Code für jedes Board im
Kern; im März 2011 beschwerte sich Linus Torvalds über die „endless amounts of new
pointless platform code“.

**Idee.** Zwei Teile. Ein **Bootloader** bereitet das Board vor und lädt den Kern. PPCBoot
(2000) wurde 2002 in Das U-Boot umbenannt, „the Universal Boot Loader“. Und das Board wird
als **Daten** beschrieben, nicht als Code: ein **Device Tree**, eine Idee aus Open Firmware
(IEEE 1275-1994). Linux auf PowerPC übernahm 2005 die „flache“ Form, Linux auf Arm ab
2011.

**Preis.** Die Kette der Boot-Stufen wird länger: BootROM, Plattform-Firmware, TF-A,
U-Boot, Hypervisor, Kern. Jede Stufe muss der vorigen vertrauen, also muss Secure Boot
jedes Glied schützen.

**Heute.** Die Boot-Kette in [A6](a6-was-ein-betriebssystem-tut.md) und in
[Tutorial 1](../tutorials/t1-erster-boot.md); der Device Tree in
[A2](a2-wie-software-die-hardware-erreicht.md). Dein PL-Design erreicht Linux über einen
Knoten im Device Tree.

## 10. Multicore (2001–2005)

**Problem.** Jahrzehntelang brachte jede neue Chip-Generation einen höheren Takt, und
Software wurde ohne Änderung schneller. Mitte der 2000er war damit Schluss: Höhere
Frequenzen machten die Chips zu heiß. Herb Sutters Artikel *The Free Lunch Is Over*
(2005) beschrieb die Folge: Die Chiphersteller wandten sich „en masse to hyperthreading
and multicore architectures“ zu.

**Idee.** Die zusätzlichen Transistoren für mehr Kerne nutzen statt für schnellere.
IBMs POWER4 (2001) brachte zwei Prozessorkerne auf einen Chip, „an industry first“, wie
IBM schreibt.

**Preis.** Software wird nur schneller, wenn sie parallel geschrieben ist. Kerne mit
gemeinsamem Speicher müssen ihre Caches kohärent halten, und Code, der Daten teilt,
braucht Locks, mit Races und Deadlocks. Und oft hat ein System mehr Kerne, als ein
Software-Stack braucht.

**Heute.** Die beiden A72-Kerne der Versal-APU führen Linux im SMP-Modus aus (Symmetric
Multiprocessing: ein Betriebssystem auf allen Kernen). Die Hardware hält ihre L1-Caches
kohärent.

## 11. Der Hypervisor (1967, wieder 2003–2011)

**Problem.** Mehrere vollständige Systeme sollen sich eine Maschine teilen, und jedes
soll glauben, es habe die Maschine für sich: zur Konsolidierung, zur Isolation, oder um
ein Linux neben einem sicherheitskritischen RTOS laufen zu lassen.

**Idee.** Eine weitere Privilegstufe, unterhalb der Betriebssysteme: der **Hypervisor**.
Er gibt jedem Gast-Betriebssystem eine virtuelle Maschine. IBM tat das als Erstes in den
1960ern (CP-40, ab Januar 1967 im Betrieb; VM/370 1972). 1974 schrieben Popek und
Goldberg die formalen Anforderungen auf, die eine CPU erfüllen muss, um sich effizient
virtualisieren zu lassen. Jahrzehnte später brachte Xen (2003) Virtualisierung auf
Standard-Hardware, indem die Gast-Betriebssysteme mit dem Hypervisor zusammenarbeiteten.
Dann bekamen die CPUs Hardware-Unterstützung: Intel VT-x 2005, und auf Arm der
Cortex-A15 (angekündigt 2010) und die 64-Bit-Architektur Armv8-A (2011) mit der
Exception-Stufe EL2 für den Hypervisor.

**Preis.** Zweistufige Adressübersetzung, virtuelle Geräte und Overhead bei jedem Wechsel
in den Hypervisor.

**Heute.** Dieses ganze Repository: Xen auf EL2 der Versal-APU, dom0 und Gäste auf EL1,
die zweistufige Übersetzung in [A5](a5-virtueller-speicher-und-mmu.md).

## 12. Soft-Cores und heterogene SoCs (2000–2018)

**Problem.** Eine Art Kern kann nicht jede Aufgabe gut: Ein großer Kern ist für eine
Regelschleife Verschwendung, ein kleiner für Linux zu langsam, und keine CPU kommt bei
Streaming-Signalverarbeitung an feste Hardware heran. Aber feste Hardware lässt sich nach
der Herstellung nicht mehr ändern.

**Idee.** Sie kombinieren. Prozessoren aus FPGA-Logik, *Soft-Cores*, wie Alteras Nios
(September 2000) und Xilinx' MicroBlaze (April 2001). Dann harte Prozessoren neben der
FPGA-Logik auf einem Chip: Xilinx Zynq-7000 (angekündigt 2011) mit Arm-Cortex-A9-Kernen.
Dann viele Arten von Rechenwerken auf einem Baustein: Xilinx stellte Versal im Oktober
2018 vor, mit Arm-Kernen, programmierbarer Logik und AI Engines.

**Preis.** Partitionierung: welche Aufgabe auf welchem Rechenwerk läuft, wie die Teile
Daten und Interrupts teilen, und welche Toolchain was baut.

**Heute.** Versal selbst. In [C1](../tutorials/c1-eine-cpu-in-vhdl.md)–[C3](../tutorials/c3-neorv32.md)
hast du Soft-Cores in der Simulation laufen lassen und einem einen eigenen Befehl
gegeben.

## 13. Drei Züge, die immer wiederkommen

Schau dir die Lösungen noch einmal an: Die meisten sind einer von drei Zügen, und jeder
Zug hat einen typischen Preis.

| Zug | Beispiele | Typischer Preis |
|---|---|---|
| **Eine Ebene der Indirektion einfügen**: das Ding nicht direkt benutzen, sondern nachschlagen | Speicherprogramm, virtueller Speicher, Device Tree, Hypervisor, RTOS-Scheduler | Zeit fürs Nachschlagen; eine Schicht mehr zum Verstehen und zum Vertrauen |
| **Eine Kopie in der Nähe halten** | Cache, TLB, TCM, die Registerbank selbst | Kopien, die sich widersprechen können (Kohärenz); Timing, das von der Vorgeschichte abhängt |
| **Mehr parallel tun** | Interrupts (zwei Abläufe auf einer CPU), Multicore, Beschleuniger, AI Engines | Koordination: Locks, Races, Partitionierung |

Dieselben drei Züge benutzt du im Hardware-Design: einen Adressdecoder (Indirektion),
einen FIFO oder BRAM-Puffer (eine Kopie in der Nähe), parallele Verarbeitungspfade
(Parallelität). Die Preise sind auch dieselben.

## 14. Alles auf einem Chip

![Wo die Konzepte auf einem Versal-Baustein wohnen](../../img/de/h0-versal-map.drawio.svg)

Ein Versal-Baustein enthält den größten Teil der Kette:

- Der **PMC** führt das BootROM aus, das den Platform Loader and Manager (PLM) lädt. Der
  PLM lädt den Rest, auch deinen PL-Bitstream. Das ist das Speicherprogramm und der
  Anfang der Boot-Kette.
- Die **APU** (zwei Cortex-A72-Kerne) hat Caches, eine MMU mit zweistufiger Übersetzung
  und alle vier Exception-Stufen. Auf ihr läuft der Stack, um den es in diesem Repository
  geht: TF-A auf EL3, Xen auf EL2, Linux auf EL1.
- Die **RPU** (zwei Cortex-R5F-Kerne, getrennt oder im Lock-Step) hat TCM für
  deterministisches Timing. Dorthin gehören Bare-Metal-Code und ein RTOS.
- Die **PL** enthält deine IP-Cores mit ihren Registerbänken und `irq`-Pins, und
  Soft-Cores, wenn du welche brauchst.
- Die **AI Engines** sind ein Feld aus VLIW-Vektorprozessoren: das heterogene Ende der
  Kette.

## 15. Wie es weitergeht

| Konzept | Lesen | Ausprobieren |
|---|---|---|
| Speicherprogramm, Single Core | [A1](a1-was-eine-cpu-ist.md) | [C1](../tutorials/c1-eine-cpu-in-vhdl.md): ein C-Programm auf einer CPU in VHDL |
| Memory-Mapped I/O, Device Tree | [A2](a2-wie-software-die-hardware-erreicht.md) | [Tutorial 1](../tutorials/t1-erster-boot.md): ein Store-Befehl gibt ein Zeichen aus |
| Interrupts | [A3](a3-interrupts.md) | [C3](../tutorials/c3-neorv32.md), Schritt 4: Timer-Interrupt und Interrupt-Sturm |
| Exceptions, Privilegstufen | [A4](a4-privilegstufen-und-exceptions.md) | [C3](../tutorials/c3-neorv32.md), Schritt 3: ein illegaler Befehl, emuliert |
| virtueller Speicher, MMU | [A5](a5-virtueller-speicher-und-mmu.md) | [Tutorial 1](../tutorials/t1-erster-boot.md): was der Hypervisor versteckt |
| Betriebssystem, Boot-Kette | [A6](a6-was-ein-betriebssystem-tut.md) | [Tutorial 1](../tutorials/t1-erster-boot.md): Xen und dom0 booten |
| Soft-Cores, eigene Befehle | | [C2](../tutorials/c2-ein-eigener-befehl.md), [C3](../tutorials/c3-neorv32.md), Schritt 6 |
| Bare Metal, RTOS, Prioritäten | §7, §8 oben | [H2](../tutorials/h2-bare-metal-und-rtos.md): eine Aufgabe als Super-Loop, mit Interrupts und mit FreeRTOS, in Takten gemessen |
| Cache, Lokalität, Kohärenz | §6 oben | [H1](../tutorials/h1-der-cache.md): ein Datencache vor einem langsamen Speicher, und veraltete Daten neben einem DMA-Gerät |
| Multicore, atomare Befehle, Kohärenz zwischen Kernen | §10 oben | [H3](../tutorials/h3-mehrkern.md): zwei NEORV32-Kerne, ein gemeinsamer Zähler und ein Wert, den ein Kern dem anderen übergibt |
| Hypervisor, Trap-and-Emulate, Paravirtualisierung | §11 oben | [H4](../tutorials/h4-der-hypervisor.md): ein Hypervisor aus 300 Zeilen auf NEORV32, zwei Gäste, und was jeder Exit kostet |

## Prüfe dein Verständnis

<details>
<summary>1. Ein Sensor-IP setzt seinen irq-Pin, wenn neue Daten bereit sind. Von welchen zwei früheren Lösungen hängt der Treiber ab, und welches Problem hat jede gelöst?</summary>

Interrupts (§3): Ohne sie müsste die CPU das Status-Bit des Sensors pollen und ihre Zeit
verschwenden. Memory-Mapped I/O mit der Adresse, die der Device Tree liefert (§9): So
findet derselbe Treiber die Register des Sensors auf jedem Board, ohne Board-spezifischen
Code.
</details>

<details>
<summary>2. Warum hat die Versal-RPU TCM, wenn die APU Caches hat?</summary>

Ein Cache macht den durchschnittlichen Zugriff schnell, aber sein Timing hängt davon ab,
was vorher passiert ist (§6), also ist der schlechteste Fall schwer zu berechnen.
Echtzeit-Code (§8) braucht einen schlechtesten Fall, auf den er sich verlassen kann. TCM
ist immer schnell, ohne Vorgeschichte, also ist das Timing deterministisch.
</details>

<details>
<summary>3. Welcher der drei Züge (§13) ist ein Hypervisor, und was ist sein typischer Preis auf Versal?</summary>

Eine Ebene der Indirektion: Die „physischen“ Adressen und Geräte des Gasts werden von Xen
und der Stufe 2 der MMU nachgeschlagen und übersetzt. Der Preis ist die Zeit für die
zweite Übersetzungsstufe und für jeden Wechsel in den Hypervisor, plus eine Schicht mehr,
der man vertrauen muss.
</details>

<details>
<summary>4. Die Super-Loop in §7 verpasst ihre Motor-Deadline, wenn das Aktualisieren der Anzeige langsam ist. Nenne zwei Lösungen aus der Kette.</summary>

Die Motorsteuerung in einen Timer-Interrupt-Handler verlegen (§3), damit sie pünktlich
läuft und die Schleife den Rest erledigt. Oder ein RTOS (§8) mit einer Motor-Task hoher
Priorität. Eine dritte, sehr FPGA-typische Antwort: die Motorsteuerung als Hardware-Block
in die PL verlegen (§12).
</details>

## Zum Weiterlesen (am 2026-12-09 online geprüft)

- **Hennessy & Patterson, *Computer Architecture: A Quantitative Approach***, 6. Auflage
  (Elsevier, 2017). Caches, Multicore und das Ende steigender Taktraten, mit Zahlen:
  <https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1>
- **Computer History Museum, Timeline of Computer History**:
  <https://www.computerhistory.org/timeline/>
- **Mark Smotherman, „Interrupts“**: eine kommentierte Geschichte der Interrupts und
  Exceptions: <https://mark.people.clemson.edu/interrupts.html>
- **Herb Sutter, „The Free Lunch Is Over“** (Dr. Dobb's Journal, März 2005):
  <http://www.gotw.ca/publications/concurrency-ddj.htm>
- **Popek & Goldberg, „Formal Requirements for Virtualizable Third Generation
  Architectures“**, Communications of the ACM 17(7), Juli 1974:
  <https://course.ece.cmu.edu/~ece845/docs/p412-popek.pdf>
- **OSTEP**, *Operating Systems: Three Easy Pieces*, für die Betriebssystem-Seite der
  Kette: <https://pages.cs.wisc.edu/~remzi/OSTEP/>

Jede Jahreszahl und jedes „erstes“ in diesem Kapitel steht mit seiner Quelle in
[quellen.md](../quellen.md), Abschnitt „Teil H“.
