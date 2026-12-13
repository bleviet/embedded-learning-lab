# A2 · Wie Software die Hardware erreicht

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 30 Minuten
> **Zurück:** [A1 · Was eine CPU ist](a1-was-eine-cpu-ist.md) · **Weiter:** [A3 · Interrupts](a3-interrupts.md)

Nach diesem Kapitel verstehst du:

- was eine **Adresskarte** ist und wer sie festlegt;
- wie ein einzelner CPU-Befehl als Schreibzugriff in der Registerbank *deines* IP
  landet (**Memory-mapped I/O**);
- wie Software herausfindet, wo die Hardware liegt: über den **Device Tree**.

Das ist für einen IP-Designer das wichtigste Kapitel. Hier treffen sich deine Welt
(Register, Decoder, Bus-Slaves) und die Welt der Software.

---

## 1. Ein Adressraum für alles

Dein IP hat eine Registerbank. Du dekodierst die unteren Adressbits
(`paddr(11 downto 2)`), um ein Register auszuwählen. Eine Ebene höher macht der SoC
genau dasselbe mit den oberen Adressbits, um ein IP auszuwählen. Das Ergebnis ist eine
große **Adresskarte**. Jeder Speicher und jedes Peripheriegerät im System bekommt einen
eigenen Adressbereich.

![Adresskarte des QEMU-virt-Boards](../../img/de/a2-address-map.drawio.svg)

*Die Adresskarte des Lab-Boards. Der PL011-UART belegt 4 KiB ab `0x0900_0000`; seine
Register liegen an festen Offsets innerhalb dieses Fensters.*

Ein paar Dinge fallen auf:

- **RAM ist nur ein Bereich unter vielen.** Auf diesem Board beginnt es bei
  `0x4000_0000`. Adresse `0x0` ist überhaupt kein RAM, sondern Flash.
- **Echte Peripheriegeräte bekommen ein Fenster von 4 KiB (oder mehr)**, auch wenn sie
  nur wenige Register haben. 4 KiB ist die kleinste Einheit, die die MMU abbilden kann
  (Kapitel A5), daher kann man jedes Gerät einzeln einem Programm zuteilen oder vor ihm
  verbergen. (QEMU packt seine 32 emulierten virtio-Geräte in Fenster von 0x200 Byte.
  Für emulierte Geräte, die immer an denselben Besitzer gehen, ist das in Ordnung, aber
  echte Hardware würdest du so nicht entwerfen.)
- **Die CPU kann RAM nicht von einem Gerät unterscheiden.** Sie legt eine Adresse auf den
  Bus, und der Interconnect leitet den Zugriff anhand der Adresse weiter. Die CPU nimmt die
  Antwort von dem Gerät an, das antwortet.

Auf einem Versal-Board baust du einen Teil dieser Karte selbst. Wenn du ein AXI-IP in
die programmierbare Logik setzt, gibt ihm der *Address Editor* von Vivado ein Fenster
(zum Beispiel `0xA400_0000`, 64 KiB). Die Software sieht genau dieses Fenster.

## 2. Memory-mapped I/O: ein Store ist ein Registerschreibzugriff

Weil Geräte in der Adresskarte liegen, steuert Software sie mit denselben Befehlen, die
sie für den Speicher verwendet: **Load** (`ldr`) liest ein Register, **Store** (`str`)
schreibt eines. Das nennt man **Memory-mapped I/O (MMIO)**.

![Ein Store-Befehl wird zu einem Registerschreibzugriff](../../img/de/a2-store-path.drawio.svg)

*Dasselbe Ereignis von beiden Seiten gesehen. Links die Software, die es schreibt.
Rechts das VHDL, das es empfängt.*

Das Bare-Metal-Beispiel [`hello.S`](../../examples/bare-metal-uart/hello.S) macht
nichts anderes. Es hat keinen Treiber, kein Betriebssystem und keine Bibliothek. Es
speichert Bytes nach `0x0900_0000`, und sie erscheinen in deinem Terminal. In C schreibt
man dasselbe als Zeiger auf eine feste Adresse:

```c
#define UARTDR ((volatile uint8_t *)0x09000000)
*UARTDR = 'H';
```

Das Schlüsselwort `volatile` sagt dem Compiler: *Jeder* Zugriff auf diese Adresse zählt,
also optimiere keinen weg und fasse keine zusammen. Im RAM ist es dasselbe, ob man
`'H'` zweimal oder einmal schreibt. In einem TX-FIFO ist es das nicht.

### Geräteregister sind kein Speicher

Du kennst das aus deinen eigenen Designs, aber Software-Leute müssen es auf die harte
Tour lernen:

| Eigenschaft | RAM | Ein Geräteregister (z. B. UARTDR) |
|---|---|---|
| Zweimal lesen, denselben Wert bekommen? | Ja | Nein: Jeder Lesezugriff **entnimmt** ein Element aus dem RX-FIFO |
| Hat ein Schreibzugriff Seiteneffekte? | Nein | Ja: Ein Byte wird gesendet |
| Darf die CPU es cachen? | Ja, dafür sind Caches da | **Nein**: Der Wert muss beim IP ankommen |
| Darf die CPU Zugriffe umsortieren? | Ja, nach Regeln | **Nein**: „Daten schreiben, dann GO schreiben“ muss in dieser Reihenfolge ankommen |

Mit welcher Art von Adresse sie es zu tun hat, erfährt die CPU aus den
**Speicherattributen** in den Seitentabellen (Kapitel A5). Arm definiert *Normal*
Memory (cachebar, umsortierbar) und *Device* Memory (nicht gecacht, nicht umsortiert,
keine spekulativen Lesezugriffe). Wenn Linux die Register eines Treibers mit
`ioremap()` einblendet, markiert es sie als Device Memory.

### Die Registerbank eines echten IP lesen: PL011

Der UART in diesem Lab ist Arms **PL011**, ein klassischer IP-Core mit einem
AMBA-**APB**-Slave-Interface. Seine Registerkarte (aus dem Technical Reference Manual
des PL011 und aus `include/linux/amba/serial.h` von Linux):

| Offset | Name | Funktion |
|---|---|---|
| `0x000` | `UARTDR` | Schreiben: ein Byte senden. Lesen: ein empfangenes Byte holen. |
| `0x018` | `UARTFR` | Flags: Bit 5 TXFF (TX-FIFO voll), Bit 4 RXFE (RX-FIFO leer), Bit 3 BUSY |
| `0x024`/`0x028` | `UARTIBRD`/`UARTFBRD` | Baudraten-Teiler (Ganzzahl- / Nachkommaanteil) |
| `0x02C` | `UARTLCR_H` | Leitungssteuerung: Wortlänge, Parität, FIFO-Freigabe |
| `0x030` | `UARTCR` | Steuerung: UART-Freigabe, TX-Freigabe, RX-Freigabe |
| `0x038` | `UARTIMSC` | Interrupt-Maske: welche Ereignisse die Interrupt-Leitung setzen dürfen |
| `0x03C`/`0x040` | `UARTRIS`/`UARTMIS` | Roher / maskierter Interrupt-Status |
| `0x044` | `UARTICR` | Interrupt löschen: 1 schreiben, um ein Flag zu löschen |
| `0xFE0`–`0xFFC` | `UARTPeriphID0-3`, `UARTPCellID0-3` | Identifikationsregister (siehe Abschnitt 4) |

Ein sorgfältiger Treiber prüft vor jedem Schreibzugriff auf `UARTDR` das Bit
`UARTFR.TXFF`. `hello.S` lässt die Prüfung weg, weil das UART-Modell von QEMU nie
volläuft. Auf echter Hardware würde diese Abkürzung Zeichen verlieren. Das ist ein
typischer Bring-up-Fehler, wie du ihn von der Hardwareseite her erwarten würdest.

## 3. Wer legt die Adressen fest?

Der **Hardwaredesigner**. In diesem Lab sind das die Autoren des `virt`-Boards von QEMU.
Bei Versal ist ein Teil der Karte von AMD im Silizium festgelegt (DDR, die UARTs, der
GIC), und den PL-Teil legst du in Vivado fest.

Danach **muss die Software sie lernen**. Dafür gibt es zwei Wege:

1. **Fest einprogrammiert:** `0x09000000` in den Quelltext schreiben. So machen es
   `hello.S`, die meiste Bare-Metal-Firmware und viele Mikrocontroller-Programme.
   Einfach, aber das Binary funktioniert nur auf genau einem Board.
2. **Beschrieben:** Das Board liefert eine *Beschreibung* seiner Hardware mit, und
   generische Software liest sie beim Booten. Auf Arm-Systemen ist diese Beschreibung
   der **Device Tree**. Deshalb kann ein und dasselbe Linux-`Image` auf QEMU, auf einem
   Versal-Board und als Xen-Gast laufen.

## 4. Der Device Tree: eine Adresskarte, die Software lesen kann

Ein Device Tree ist eine Textdatei (`.dts`), die in ein kompaktes Binärformat (`.dtb`)
kompiliert wird. Er ist ein Baum aus **Knoten**, einer pro Gerät, jeder mit
**Properties**. Hier ist der UART-Knoten des Lab-Boards aus
[`work/out/virt.dts`](../../../../work/out/virt.dts) (erzeugt von `make boot`):

```dts
pl011@9000000 {
        clock-names = "uartclk", "apb_pclk";
        clocks = <0x8000 0x8000>;
        interrupts = <0x00 0x01 0x04>;
        reg = <0x00 0x9000000 0x00 0x1000>;
        compatible = "arm,pl011", "arm,primecell";
};
```

Lies ihn wie einen Eintrag in einem IP-Katalog:

| Property | Bedeutung | Hardware-Sicht |
|---|---|---|
| Knotenname `pl011@9000000` | ein Name und die Basisadresse (für Menschen) | Instanzname |
| `reg = <0x00 0x9000000 0x00 0x1000>` | Basis `0x0_0900_0000`, Größe `0x0_0000_1000` (4 KiB). Jeweils zwei 32-Bit-Zellen, weil der Wurzelknoten `#address-cells = <2>` angibt. | das Fenster in der Adresskarte |
| `interrupts = <0x00 0x01 0x04>` | Typ 0 = SPI (Shared Peripheral Interrupt), Nummer 1, Flags 4 = Level High | an welchen GIC-Eingang dein `irq`-Pin angeschlossen ist (Kapitel A3) |
| `compatible = "arm,pl011", "arm,primecell"` | um welche Art von Gerät es sich handelt, das spezifischste zuerst | Name und Version des IP: wählt den Treiber aus |
| `clocks` | eine Referenz (`phandle`) auf den Clock-Knoten `apb-pclk` (24 MHz) | welches Taktnetz es treibt |

Wenn Linux bootet, läuft es den Baum ab. Für jeden Knoten sucht es einen Treiber, dessen
Liste von `compatible`-Strings passt, und ruft dann die *Probe*-Funktion dieses
Treibers mit den Werten aus `reg` und `interrupts` auf. Der Treiber enthält nie eine
fest einprogrammierte Adresse.

Der zweite String, `"arm,primecell"`, hat eine besondere Konsequenz. Arm-PrimeCell-IPs
(PL011, PL031, PL061…) tragen am Ende ihres 4-KiB-Fensters
**Identifikationsregister**. Für solche Knoten **liest** der AMBA-Bus-Code von Linux
(`drivers/amba/bus.c`, `amba_read_periphid()`) zuerst die Offsets `0xFE0`–`0xFFC` und
wählt den Treiber anhand der dort gefundenen ID aus (der PL011-Treiber verlangt die ID
`0x00041011`). Genau dieser Probe-Lesezugriff lässt dom0 abstürzen, wenn der
PL061-GPIO-Knoten im Device Tree des Labs bleibt (siehe README, „Known quirks“). Nach
den Kapiteln A4 und A5 hast du das Vokabular, um das zu untersuchen: Der Absturz ist ein
*Synchronous External Abort*. Der Lesezugriff kam durch die Adressübersetzung, aber der
Bus antwortete mit einem Fehler.

### Wer schreibt den Device Tree?

| Plattform | Quelle des DT |
|---|---|
| Dieses Lab | QEMU erzeugt ihn für das Board, das es emuliert (`-machine dumpdtb=…`, erledigt von `scripts/50-gen-boot.sh`). |
| Versal | Die Werkzeuge von AMD erzeugen ihn aus deinem Hardwaredesign (der von Vivado exportierten XSA), einschließlich deiner PL-IPs. |
| Unter Xen | Xen **schreibt** den DT **um**, bevor es ihn an dom0 übergibt: Es entfernt, was dom0 nicht sehen darf, und fügt einen `hypervisor`-Knoten hinzu. Teil B zeigt das. |

## 5. Im Lab ansehen

Das Linux in dom0 veröffentlicht die Adresskarte, die es tatsächlich verwendet, in
`/proc/iomem`. Das ist echte Ausgabe aus dem Lab (gekürzt):

```text
[dom0] ~ # cat /proc/iomem
08000000-0800ffff : GICD
080a0000-08ffffff : GICR
09010000-09010fff : pl031@9010000
  09010000-09010fff : rtc-pl031
0a003c00-0a003dff : a003c00.virtio_mmio virtio_mmio@a003c00
0a003e00-0a003fff : a003e00.virtio_mmio virtio_mmio@a003e00
c0000000-ffffffff : System RAM
  c0000000-c1f9ffff : Kernel code
  c22d0000-c28effff : Kernel data
```

Vergleiche das mit der Abbildung der Adresskarte. Zwei Dinge überraschen, und beide
gehen auf Xen zurück:

1. **Es gibt keine Zeile `09000000 : pl011`.** Der UART existiert auf dem Board, aber
   dom0 sieht ihn nicht. Xen behält ihn für seine eigene Konsole
   (`dtuart=/pl011@9000000` in der Kommandozeile von Xen) und hat den Knoten aus dem
   Device Tree von dom0 entfernt.
2. **Das RAM beginnt bei `0xc0000000`, nicht bei `0x40000000`, und ist nur 1 GiB
   groß.** Xen hat dom0 genau einen Block von 1 GiB gegeben (`dom0_mem=1024M`), und
   dieser Block beginnt zufällig bei `0xc0000000`. Die übrigen 3 GiB des Boards gehören
   Xen und künftigen Gästen.

Die Adresskarte, die ein Programm sieht, ist also nicht unbedingt die Adresskarte des
Boards. Ein Hypervisor kann sie filtern. Kapitel A5 erklärt die Hardware, die dieses Filtern
übernimmt.

## 6. Verständnis prüfen

<details>
<summary>1. Warum bekommt jedes Peripheriegerät mindestens 4 KiB Adressraum, selbst der PL011 mit etwa 20 Registern?</summary>

4 KiB ist die kleinste Seite, die die MMU abbilden oder schützen kann. Würden sich zwei
Geräte eine 4-KiB-Seite teilen, könntest du nicht das eine einem Gast geben und das
andere von ihm fernhalten.
</details>

<details>
<summary>2. Der C-Code eines Kollegen liest <code>UARTFR</code> in einer Schleife, aber nach dem Einschalten der Compiler-Optimierung endet die Schleife nie. Warum?</summary>

Der Zeiger ist vermutlich nicht `volatile`. Der Compiler nimmt dann an, dass sich der
Speicher nicht von selbst ändert, liest den Wert einmal und läuft in der Schleife über
die zwischengespeicherte Kopie in einem Register.
</details>

<details>
<summary>3. Im Device Tree gehört <code>interrupts = &lt;0x00 0x02 0x04&gt;</code> zur RTC. Welche GIC-Interrupt-Nummer (INTID) wird Linux dafür anzeigen?</summary>

SPI Nummer 2. SPIs beginnen bei INTID 32, also 32 + 2 = **34**. `/proc/interrupts` in
dom0 zeigt `GICv3 34 Level rtc-pl031` (Kapitel A3).
</details>

<details>
<summary>4. Warum kann dasselbe Linux-<code>Image</code> auf QEMU virt und auf einem Versal-Board laufen, <code>hello.S</code> aber nicht?</summary>

Linux lernt die Adressen beim Booten aus dem Device Tree. In `hello.S` ist die
UART-Adresse `0x09000000` fest einprogrammiert. Bei Versal liegt der UART woanders (und
es ist ein anderes IP), also würden die Stores an der falschen Stelle landen.
</details>

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **QEMU documentation: 'virt' generic virtual platform**. Das Board, das dieses Lab
  emuliert, mit seinen Optionen (`virtualization=on`, `gic-version=3`):
  <https://www.qemu.org/docs/master/system/arm/virt.html>
- **Linux kernel: „Linux and the Devicetree“**. Wie Linux `compatible`, `/chosen` und
  das Probing von Knoten verwendet:
  <https://www.kernel.org/doc/html/latest/devicetree/usage-model.html>
- **Devicetree Specification** (v0.4, mit Links zu den PDF-Releases):
  <https://www.devicetree.org/specifications/>
- **Arm PrimeCell UART (PL011) Technical Reference Manual** (DDI 0183). Die
  vollständige Registerbeschreibung: <https://developer.arm.com/documentation/ddi0183/latest/>
- **Linux kernel: „The /proc Filesystem“**. Enthält `/proc/interrupts` und den Eintrag
  `iomem`: <https://www.kernel.org/doc/html/latest/filesystems/proc.html>
- In diesem Repo, nach `make fetch`: `work/src/linux-6.18.67/include/linux/amba/serial.h`
  (Register-Offsets des PL011) und `work/src/linux-6.18.67/drivers/amba/bus.c`
  (`amba_read_periphid()`).
