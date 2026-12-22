# A5 · Virtueller Speicher und die MMU

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 35 Minuten
> **Zurück:** [A4 · Privilegstufen und Exceptions](a4-privilegstufen-und-exceptions.md) · **Weiter:** [A6 · Was ein Betriebssystem tut und wie es startet](a6-was-ein-betriebssystem-tut.md)

Nach diesem Kapitel verstehst du,

- warum die Adressen, die ein Programm benutzt, **nicht** die Adressen auf dem Bus sind;
- wie die **MMU** sie übersetzt, in Hardware-Begriffen (ein Nachschlagen im RAM plus
  ein Cache namens TLB);
- die **zweistufige Übersetzung**: den Mechanismus, mit dem Xen jedem Gast seinen
  eigenen „physischen“ Speicher gibt. Das ist das wichtigste Hardware-Feature für
  Teil B.

---

## 1. Das Problem

In Kapitel A2 war jede Adresse eine echte Busadresse. Das funktioniert für ein
Programm, aber ein Betriebssystem führt Hunderte aus:

- jedes Programm ist so gelinkt, dass es an denselben Adressen läuft (zum Beispiel ab
  `0x0000_aaaa_0000_0000`);
- ein Programm darf den Speicher eines anderen oder den des Kernels weder lesen noch
  überschreiben;
- physisches RAM wird fragmentiert, ein Programm möchte aber einen großen
  zusammenhängenden Block;
- ein Programm soll ein Gerät nicht deshalb anfassen können, weil es dessen
  Adresse kennt.

Die Lösung ist ein **Übersetzer** zwischen CPU und Bus: die **MMU** (Memory Management
Unit). Jede Adresse, die die CPU für einen Load, einen Store oder einen Befehlsabruf
erzeugt, ist eine **virtuelle Adresse (VA)**. Die MMU wandelt sie in eine **physische
Adresse (PA)** um, bevor sie den Interconnect erreicht. Jedes Programm bekommt seine
eigene Übersetzung, also sieht jedes seinen eigenen privaten Adressraum.

## 2. Seiten: Übersetzung in 4-KiB-Blöcken

Jede Byteadresse einzeln zu übersetzen bräuchte eine unmöglich große Tabelle, deshalb
wird der Speicher in **Seiten** aufgeteilt, meist 4 KiB groß. Die unteren 12 Bits einer
Adresse (das Byte innerhalb der Seite) laufen unverändert durch. Nur der obere Teil,
die **Seitennummer**, wird übersetzt:

```text
 virtual address (48 bits used)
 ┌──────────┬──────────┬──────────┬──────────┬──────────────┐
 │ 47 … 39  │ 38 … 30  │ 29 … 21  │ 20 … 12  │   11 … 0     │
 │ level 0  │ level 1  │ level 2  │ level 3  │ byte offset  │
 │ index    │ index    │ index    │ index    │ (unchanged)  │
 └──────────┴──────────┴──────────┴──────────┴──────────────┘
      9 bits     9 bits     9 bits     9 bits      12 bits
```

![Adressübersetzung, ein- und zweistufig](../../img/de/a5-translation.drawio.svg)

### Die Seitentabelle ist ein Baum im RAM

Die Übersetzungstabelle ist zu groß, um sie in der CPU zu halten, also liegt sie im
gewöhnlichen RAM. Der Kernel baut sie auf; die MMU liest sie nur. Sie ist ein Baum mit
bis zu 4 Ebenen. Jede Ebene ist eine 4-KiB-Seite mit 512 Einträgen zu 8 Bytes
(512 = 2⁹, daher 9 Indexbits pro Ebene):

1. ein Systemregister (`TTBR0_EL1` für User Space) enthält die physische Adresse der
   Tabelle auf Ebene 0;
2. die Bits 47…39 der VA wählen darin einen Eintrag, der auf eine Tabelle der Ebene 1
   zeigt;
3. die Bits 38…30 wählen einen Eintrag in dieser Tabelle, und so weiter bis Ebene 3;
4. der Eintrag auf Ebene 3 enthält die **physische Seitennummer** plus **Attribute**;
   die PA ist diese Seitennummer mit den 12 angehängten Offset-Bits.

In Hardware-Begriffen ist der **Table Walk** eine kleine FSM in der MMU, die bis zu 4
voneinander abhängige Buslesezugriffe ausführt. Das würde jeden Speicherzugriff 5-mal
langsamer machen, deshalb hat die MMU einen Cache für kürzlich benutzte Übersetzungen:
den **TLB** (Translation Lookaside Buffer). Ein TLB ist eine kleine, voll assoziative
Nachschlagetabelle, im Grunde ein **CAM** mit der Seitennummer als Eingang und
physischer Seite + Attributen als Ausgang. Ein TLB-Treffer kostet nichts; ein Fehlgriff
kostet einen Walk.

### Jeder Eintrag trägt Attribute

Ein Eintrag der Seitentabelle enthält mehr als eine Adresse. Unter anderem:

| Attribut | Bedeutung | Zusammenhang |
|---|---|---|
| valid | Gibt es überhaupt ein Mapping? | ungültig → Fault |
| Zugriffsrechte | nur lesen oder lesen/schreiben; von EL0 aus zugänglich oder nur von EL1 | Anwenderprogramme können Kernel-Speicher nicht anfassen |
| execute-never | Dürfen von hier Befehle geholt werden? | Daten können nicht versehentlich ausgeführt werden |
| Speichertyp | **Normal** (cachebar) oder **Device** (kein Cache, keine Umordnung) | die Tabelle „Register sind kein Speicher“ in Kapitel A2 |

### Wenn die Übersetzung scheitert: ein Fault

Ist der Eintrag ungültig oder verletzt der Zugriff eine Berechtigung, schickt die MMU
nichts auf den Bus. Sie löst eine synchrone Exception aus (Kapitel A4), einen *Data
Abort* oder *Instruction Abort*, mit der fehlerhaften Adresse in `FAR_EL1`. Der Kernel
entscheidet dann:

- die Seite ist gültig, aber noch nicht geladen (zum Beispiel noch auf der Platte) →
  laden, die Tabelle korrigieren, mit `eret` zurückkehren, und das Programm merkt nie
  etwas davon (*demand paging*);
- das Programm hat auf etwas zugegriffen, das es nicht darf → beenden: der
  berühmte **„Segmentation fault“**.

## 3. Zwei Stufen: wie ein Hypervisor Speicher virtualisiert

Jetzt kommt Xen dazu. Ein Gast-Kernel wie das Linux von dom0 glaubt, ihm gehöre die
Maschine. Er baut Seitentabellen und schreibt „physische“ Adressen hinein. Diese
Adressen können aber nicht die echten sein: Zwei Gäste würden beide die Adresse
`0x4000_0000` benutzen.

Arms Virtualisierungserweiterungen lösen das mit einer **zweiten Übersetzungsstufe**,
die von EL2 aus gesteuert wird:

| | Stage 1 | Stage 2 |
|---|---|---|
| Übersetzt | VA → **IPA** (Intermediate Physical Address) | IPA → PA |
| Tabellen gebaut von | dem Gast-Kernel (EL1) | **Xen** (EL2), ein Satz pro Domain |
| Basisregister | `TTBR0_EL1` / `TTBR1_EL1` | `VTTBR_EL2` |
| Für den Gast sichtbar? | ja, er hat sie geschrieben | **nein**: von EL1 aus unsichtbar und unveränderbar |
| Fault geht an | den Gast-Kernel (EL1) | **Xen** (EL2) |

Die IPA ist das, was der Gast für physisch *hält*. Erst nach Stage 2 erreicht eine
Adresse den Bus. Der Gast kann Stage 2 nicht umgehen: Kein EL1-Befehl schaltet sie ab
oder verändert sie. **Das ist die Hardware-Grundlage der Isolation zwischen Domains.**
Eine Domain kann nur Speicher und Geräte erreichen, die Xen in ihre Stage-2-Tabellen
eingetragen hat. Alles andere existiert für sie nicht.

Scheitert eine Stage-2-Übersetzung, bekommt Xen die Exception auf EL2. So
**emuliert** Xen Geräte: Es lässt absichtlich ein Loch in Stage 2, wo ein virtuelles
Gerät sein soll (zum Beispiel der virtuelle GIC-Distributor des Gasts oder der
`vpl011`-UART eines dom0less-Gasts). Jeder Gastzugriff darauf trappt in Xen, das
`ESR_EL2` ansieht („Store, 4 Bytes, Register x3“) und tut, was das Gerät getan hätte.

### Speichertypen werden kombiniert

Auch Stage 2 hat Speicherattribute. Der resultierende Typ ist der *strengere* der
beiden Stufen: Sagt eine von beiden Device, wird der Zugriff als Device behandelt.
Deshalb kann Xen die MMIO-Bereiche von dom0 mit einem großzügigen Typ mappen und die
genaue Wahl dem Treiber in dom0 überlassen.

## 4. Im Lab ansehen

### dom0: 1:1 gemappt, aber trotzdem gefiltert

Beim Booten gibt Xen aus, wie es den Speicher von dom0 aufgebaut hat:

```text
(XEN) Allocating 1:1 mappings totalling 1024MB for d0:
(XEN) BANK[0] 0x000000c0000000-0x00000100000000 (1024MB)
```

**1:1** bedeutet, dass für dom0 IPA = PA gilt. Xen gibt dom0 echtes physisches RAM an
denselben Adressen, an denen dom0 es vermutet. Auf Arm wird dom0 so gemappt, weil es
echte Geräte steuert, die DMA mit physischen Adressen machen. dom0 bestätigt das:

```text
[dom0] ~ # cat /proc/iomem | grep "System RAM"
c0000000-ffffffff : System RAM
```

1:1 heißt nicht „alles“. Xen mappt anschließend jeden Gerätebereich, den es dom0 gibt,
und protokolliert das:

```text
(XEN)   - MMIO: 0009020000 - 0009020018 P2MType=5
```

`P2MType=5` ist `p2m_mmio_direct_c` (aus `xen/arch/arm/include/asm/p2m.h`): ein
direktes Stage-2-Mapping eines Gerätebereichs. Der UART bei `0x0900_0000` bekommt
**keine** solche Zeile: Er ist nicht in der Stage 2 von dom0, und deshalb fehlt er in
`/proc/iomem` von dom0 (Kapitel A2). Xens Zusammenfassung listet alles auf, was dom0
bekommen hat. Xen gibt sie aus, wenn du auf der Xen-Konsole die Debug-Taste **q** drückst
(Tutorial 1, Schritt 5):

```text
(XEN) Rangesets belonging to domain 0:
(XEN)     Interrupts { 34-38, 48-79 }
(XEN)     I/O Memory { 0-7fff, 9010, 9020, a000-a003, 10000-3efff, … }
```

`I/O Memory` listet Seitennummern (Adresse ÷ 4 KiB): `9010` = `0x0901_0000` (RTC),
`9020` = `0x0902_0000` (fw_cfg). Es gibt kein `9000` (UART). Ebenso lassen die
Interrupts die 33 aus.

### Eine domU: ein frischer, vorgetäuschter physischer Adressraum

Ein mit `xl create` gestarteter Gast wird **nicht** 1:1 gemappt. Egal, welches
physische RAM Xen frei vorfindet: Der Gast sieht sein RAM immer ab IPA `0x4000_0000`.
Das ist `GUEST_RAM0_BASE` in Xens öffentlichem Header `xen/include/public/arch-arm.h`,
Teil der festen *Guest Memory Map*, für die jeder Xen-on-Arm-Gast gebaut wird. In
Tutorial 2 prüfst du das innerhalb eines Gasts nach.

Auf der Website ist die nächste Abbildung ein Modell, das du drehen kannst. Die drei
Arten von Adressen sind drei Ebenen: VA, IPA und PA. Verfolge eine Adresse durch
Stage 1 und Stage 2 nach unten, für dom0 und für domU, und sieh dir zwei Zugriffe an,
die an einem Loch in der mittleren Ebene enden. Auf GitHub öffnet der Link die
Datendatei des Modells.

[Drei Adressebenen, mit vier Zugriffen zum Durchgehen](../../scenes/a5-memory-planes.json)

## 5. Verständnis prüfen

<details>
<summary>1. Warum laufen die unteren 12 Bits unverändert durch die MMU?</summary>

Seiten sind 4 KiB = 2¹² Bytes groß, und die Übersetzung bildet ganze Seiten ab. Die
Position eines Bytes innerhalb seiner Seite ist in der virtuellen und der physischen
Seite dieselbe.
</details>

<details>
<summary>2. dom0 ist 1:1 gemappt. Wozu braucht es dann überhaupt Stage 2?</summary>

Als Filter. 1:1 sagt nur, *wohin* die gemappten Adressen gehen. Stage 2 entscheidet
außerdem, *was* gemappt ist: Xens eigener Speicher, der Speicher der anderen Domains
und Xens UART fehlen, sodass dom0 sie nicht erreichen kann, obwohl es mit vollen
EL1-Privilegien läuft.
</details>

<details>
<summary>3. Eine domU schreibt auf IPA <code>0x0300_1000</code>, ihren virtuellen GIC-Distributor (<code>GUEST_GICV3_GICD_BASE</code>). In Stage 2 ist dort nichts gemappt. Was passiert?</summary>

Ein Stage-2-Data-Abort an EL2. Xen liest `ESR_EL2` und `HPFAR_EL2` (die fehlerhafte
IPA), erkennt den vGIC-Bereich, emuliert den Registerschreibzugriff (zum Beispiel das
Freischalten eines virtuellen Interrupts), setzt den PC des Gasts hinter den Befehl
und kehrt mit `eret` zurück. Der Gast kann das nicht von einem echten Gerät
unterscheiden.
</details>

<details>
<summary>4. Warum sind TLBs für Echtzeitsysteme auf Versal wichtig?</summary>

Ein TLB-Fehlgriff bei zweistufiger Übersetzung kann viele Speicherlesezugriffe nötig
machen: Jeder der bis zu 4 Stage-1-Tabellenlesezugriffe ist selbst eine IPA, die einen
Stage-2-Walk braucht. Das macht die Speicherlatenz im schlimmsten Fall länger und
schlechter vorhersagbar. Echtzeit-Designs verwenden große Seiten und statische
Speicherlayouts (zum Beispiel Xens Static Memory und Cache Coloring, siehe
`docs/exercises.md`, Abschnitt 7), um das zu verringern.
</details>

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **OSTEP, Kapitel 13, 15, 18, 19**: „Address Spaces“, „Address Translation“,
  „Introduction to Paging“, „Translation Lookaside Buffers“. Die klarste Einführung,
  die es gibt: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Arm: Learn the architecture – AArch64 memory management** (Dokument 101811).
  Übersetzungstabellen, TLBs, Speicherattribute:
  <https://developer.arm.com/documentation/101811/latest/>
- **Arm: Learn the architecture – AArch64 Virtualization** (Dokument 102142),
  Abschnitt zur Stage-2-Übersetzung: <https://developer.arm.com/documentation/102142/latest/>
- **AMD Adaptive Computing Wiki: Xen Hypervisor**. Xen auf Zynq UltraScale+ und Versal,
  einschließlich Cache Coloring: <https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842530/Xen+Hypervisor>
