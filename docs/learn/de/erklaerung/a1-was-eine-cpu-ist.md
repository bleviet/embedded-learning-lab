# A1 · Was eine CPU ist

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 25 Minuten
> Dieses Kapitel ist zum Lesen gedacht, nicht zum Mitmachen.
> **Weiter:** [A2 · Wie Software die Hardware erreicht](a2-wie-software-die-hardware-erreicht.md)

Nach diesem Kapitel verstehst du:

- was eine CPU wirklich tut, ausgedrückt in der Sprache der State Machines, die du
  ohnehin verwendest;
- was ein *Befehl*, ein *Register* und der *Programmzähler* sind;
- warum „Software“ nichts anderes ist als der Inhalt eines Speichers.

---

## 1. Fang bei dem an, was du kennst: deiner FSM

In deinen IP-Cores schreibst du State Machines. Eine typische sieht so aus:

```vhdl
process (clk)
begin
  if rising_edge(clk) then
    case state is
      when IDLE  => if start = '1' then state <= LOAD; end if;
      when LOAD  => acc <= din;            state <= ADD;
      when ADD   => acc <= acc + din;      state <= STORE;
      when STORE => dout <= acc;           state <= IDLE;
    end case;
  end if;
end process;
```

Ihr Verhalten ist **zum Zeitpunkt der Synthese festgelegt**. Soll sie subtrahieren
statt addieren, änderst du das VHDL, synthetisierst neu und lädst einen neuen Bitstream.

Stell dir jetzt ein anderes Designziel vor: **ein einziges** Stück Hardware, das *jede*
beliebige Folge von Operationen ausführen kann, ausgewählt *nachdem* der Chip gebaut
ist. Du würdest:

1. einen kleinen **Speicher mit Operationen** neben die FSM setzen;
2. der FSM einen **Zähler** geben, der in diesen Speicher zeigt;
3. die FSM das Wort an der Zählerposition lesen lassen, **seine Bits ansehen**, um zu
   entscheiden, welche Operation dran ist, sie ausführen, den Zähler erhöhen und das
   Ganze wiederholen.

Das ist eine CPU. Der Speicher mit Operationen ist das **Programm**, jedes Wort ist ein
**Befehl**, der Zähler ist der **Programmzähler (PC)**, und die Logik, die die Bits
ansieht, ist der **Befehlsdecoder**.

![Blockschaltbild einer CPU](../../img/de/a1-cpu-block.drawio.svg)

*Die Bestandteile eines CPU-Kerns und wie sie mit dem Speicher und einem IP-Core (dem
UART) verbunden sind. Pfeile mit wandernden Strichen zeigen Daten, die über den Bus
laufen.*

## 2. Die Schleife aus Holen – Dekodieren – Ausführen

Jede CPU, vom 8-Bit-Mikrocontroller bis zum Cortex-A78AE in Versal Gen 2, wiederholt
endlos dieselbe Schleife:

| Schritt | Was passiert | In deiner FSM-Sprache |
|---|---|---|
| **Holen** | Das 32-Bit-Befehlswort an Adresse PC aus dem Speicher lesen. | Ein Bus-Read, wie bei jedem Master, der ein Register liest. |
| **Dekodieren** | Die Bits ansehen: welche Operation? welche Register? welche Konstante? | Ein großes `case` über das Befehlswort. |
| **Ausführen** | Ausführen: in der ALU rechnen, Speicher lesen/schreiben oder den PC ändern (ein Sprung). | Die Aktionen in diesem `case`-Zweig. |
| **Weiter** | PC = PC + 4, außer der Befehl war ein Sprung. | `state <= next_state`. |

Echte Kerne überlappen diese Schritte (eine *Pipeline*: während ein Befehl ausgeführt
wird, wird der nächste dekodiert und der übernächste geholt), führen mehrere Befehle
parallel aus und sagen das Ergebnis von Sprüngen im Voraus vorher. Das sind
Geschwindigkeitstricks. Das **sichtbare Verhalten** ist immer genau diese einfache
Schleife, ein Befehl nach dem anderen. Dieses Versprechen heißt *Architektur* (für uns:
**Armv8-A, AArch64**). Wie ein bestimmter Kern es einhält, ist die
*Mikroarchitektur* (Cortex-A76, Cortex-A78AE, …). Das ist dieselbe Trennung wie
zwischen der Schnittstellenspezifikation eines IP und seinem RTL.

### Sieh zu, wie es läuft

Die Animation unten führt das echte Programm
[`examples/bare-metal-uart/hello.S`](../../examples/bare-metal-uart/hello.S) aus,
dasselbe, das du selbst auf der emulierten CPU des Labs laufen lassen kannst. Achte auf
drei Dinge: den gelben Balken (PC), der durch den Speicher wandert, die Register, die
sich ändern, und den Text, der im Terminal erscheint. Jeder farbige Punkt ist eine
Transaktion auf dem Bus.

![Animation von Holen, Dekodieren und Ausführen](../../img/de/anim-a1-fetch-execute.svg)

*Schleife von etwa 44 s. Blau = Befehl holen, Grün = Daten lesen, Orange = Daten zum
UART schreiben.*

## 3. Register: das eigene kleine RAM der CPU

Die ALU kann nicht direkt auf dem Hauptspeicher arbeiten. Alles, was sie berechnet,
kommt aus **Registern** und geht in Register zurück: einen kleinen, sehr schnellen
Speicher im Kern. Bei AArch64 sind das:

| Register | Breite | Zweck |
|---|---|---|
| `x0` … `x30` | 64 Bit | Allzweckregister. `w0` … `w30` sind Namen für ihre unteren 32 Bit. |
| `sp` | 64 Bit | Stack Pointer: wo die aktuelle Funktion ihre lokalen Daten ablegt. |
| `pc` | 64 Bit | Programmzähler. Nicht direkt beschreibbar; wird durch Sprünge geändert. |
| `PSTATE` | Flags | Bedingungsflags (Zero, Negative, Carry, Overflow), Interrupt-Masken, aktueller *Exception Level* (Kapitel A4). |
| Systemregister | 64 Bit | Hunderte von Spezialregistern, um den Kern selbst zu konfigurieren, zum Beispiel `VBAR_EL1` (wo die Interrupt-Handler liegen) oder `TTBR0_EL1` (wo die Seitentabellen liegen). Zugriff über die Spezialbefehle `mrs` und `msr`. |

Für dich als Hardwaredesigner: Die Allzweckregister sind ein Multiport-Registerfile
mit 31 × 64 Bit, mit zwei oder drei Leseports und einem oder zwei Schreibports pro
Befehl. Die **Systemregister** sind die eigene *Konfigurations-Registerbank* der CPU,
wie die Steuerregister deines IP, nur dass man sie über Spezialbefehle statt über eine
Busadresse anspricht.

## 4. Befehle sind nur Bitmuster

Hier ist der Befehl `strb w3, [x1]` aus dem Programm, so wie der Assembler ihn kodiert:

```text
40000010:  39000023   strb  w3, [x1]
```

`0x39000023` ist das 32-Bit-Wort, das im RAM an Adresse `0x40000010` steht. Der Decoder
liest Felder daraus, ganz ähnlich wie du in einem IP ein Kommandowort dekodierst:

```text
0x39000023 = 00111001000000000000000000100011 (binär)

Bit:      31 ........ 22   21 .......... 10   9 ... 5   4 ... 0
          0011100100       000000000000       00001     00011
          Opcode:          imm12 = 0          Rn = 1    Rt = 3
          „Byte speichern, (Offset, der zur   Basis-    Daten-
           vorzeichenloser  Adresse addiert   register  register
           Offset“          wird)             x1        w3
```

An „Software“ ist nichts Magisches. Ein Programm ist eine Liste solcher Wörter, die
jemand in den Speicher gelegt hat (ein Bootloader, ein Betriebssystem, die
`-kernel`-Option von QEMU). Die CPU weiß nicht und kümmert sich nicht darum, ob ein Wort
als Befehl oder als Daten gemeint war: Wenn der PC darauf zeigt, führt die CPU es aus.

> **Häufiges Missverständnis:** „Das Programm läuft *in* der CPU.“ Das Programm liegt im
> Speicher. Die CPU hält immer nur ein (oder wenige) Befehlswörter gleichzeitig, dazu
> die Register. Alles andere, auch die Befehle, muss über den Bus kommen.

## 5. Assembler, Compiler, Linker: der „Synthese-Flow“ der Software

Niemand schreibt `0x39000023` von Hand. Die Werkzeuge entsprechen dem Flow, den du
kennst:

| Software | Hardware-Entsprechung | In diesem Lab |
|---|---|---|
| Quelltext in C / Rust / … | VHDL-Quelltext | `work/src/linux-6.18.67/`, `work/src/xen/` |
| **Compiler** (`gcc`): C → Assembler | Synthese: RTL → Netzliste | `aarch64-linux-gnu-gcc` |
| **Assembler** (`as`): Assembler → Maschinencode | Technology Mapping | `aarch64-linux-gnu-as` |
| **Linker** (`ld`): legt Code an Adressen ab, löst Namen auf | Place & Route: gibt allem einen Ort | `aarch64-linux-gnu-ld -Ttext=0x40000000` |
| **Image** (`Image`, `xen`, `hello.elf`) | **Bitstream** | `work/out/Image`, `work/out/xen` |
| **Cross-Kompilieren**: auf x86 für Arm bauen | Auf deinem PC für ein FPGA bauen | das Präfix `aarch64-linux-gnu-` (`CROSS_COMPILE` in `config/lab.env`) |

Das Präfix `aarch64-linux-gnu-` vor jedem Werkzeugnamen sagt: *Diese Werkzeuge laufen
hier auf x86, erzeugen aber Code für AArch64*. In der FPGA-Welt ist das für dich
selbstverständlich: Niemand synthetisiert auf dem FPGA selbst.

## 6. Viele Kerne, ein Speicher

Das emulierte Board des Labs hat **4 Kerne** (`QEMU_SMP=4` in `config/lab.env`), und die
APU von Versal Gen 2 hat bis zu 8 Cortex-A78AE-Kerne. Jeder Kern ist eine vollständige
Kopie von allem oben Beschriebenen, mit eigenem PC und eigenen Registern, und arbeitet
seinen eigenen Befehlsstrom ab. Speicher und Peripherie teilen sie sich über den
Interconnect. Du kannst die Kerne in dom0 sehen:

```text
[dom0] ~ # cat /proc/cpuinfo | head -8
processor       : 0
BogoMIPS        : 125.00
Features        : fp asimd evtstrm aes pmull sha1 sha2 crc32 atomics fphp asimdhp cpuid asimdrdm lrcpc dcpop asimddp
CPU implementer : 0x41          ← 0x41 = 'A' = Arm Ltd.
CPU architecture: 8             ← Armv8
CPU variant     : 0x4
CPU part        : 0xd0b         ← 0xd0b = Cortex-A76
CPU revision    : 1
```

dom0 listet nur 2 Prozessoren auf, die Maschine hat aber 4. Warum? Xen hat dom0 2
*virtuelle* CPUs gegeben (`dom0_max_vcpus=2` in der Kommandozeile von Xen). Das ist das
erste Anzeichen dafür, dass der Hypervisor am Werk ist, und das Thema von Teil B.

## 7. Verständnis prüfen

<details>
<summary>1. Dein IP hat eine FSM mit 5 Zuständen. Ein CPU-Kern ist ebenfalls „eine FSM“. Was ist der grundlegende Unterschied?</summary>

Übergänge und Ausgänge deiner FSM sind in der Netzliste festgelegt. Die FSM einer CPU
ist generisch: Welche Operation sie als Nächstes ausführt, wählt ein Befehlswort aus,
das sie aus dem Speicher liest. Ändert man den Speicher, ändert sich das Verhalten,
ohne neuen Bitstream.
</details>

<details>
<summary>2. Warum gibt es in der Animation auch bei Befehlen, die nicht auf den Speicher zugreifen (wie <code>cbz</code>), einen blauen Punkt?</summary>

Jeder Befehl muss zuerst aus dem Speicher **geholt** werden: ein Bus-Read an Adresse PC.
Nur `ldrb` und `strb` greifen zusätzlich auf *Daten* zu (grüne / orange Punkte).
</details>

<details>
<summary>3. Was macht <code>ldrb w3, [x2], #1</code>, in Worten?</summary>

Ein Byte von der Speicheradresse, die in `x2` steht, in das Register `w3` lesen (mit
Nullen erweitert), dann 1 zu `x2` addieren (Post-Increment), sodass `x2` auf das nächste
Byte zeigt.
</details>

<details>
<summary>4. Warum kann dieselbe Linux-Datei <code>Image</code> als dom0 und als domU laufen?</summary>

Weil sie nur eine Folge von Armv8-A-Befehlen ist. Jeder Kern, der die Architektur
implementiert, kann sie ausführen. Die Unterschiede zwischen dom0 und domU kommen aus
der Umgebung, die sie vorfindet (dem Device Tree, der Hypervisor-Schnittstelle), nicht
aus den Befehlen selbst.
</details>

## Selbst eine bauen

[Tutorial C1](../tutorials/c1-eine-cpu-in-vhdl.md) zeigt dieselben Blöcke als VHDL: eine
kleine RISC-V-CPU, simuliert in GHDL, die ein mit einem normalen GCC übersetztes
C-Programm ausführt. Du verfolgst sie Taktzyklus für Taktzyklus.

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **Nand to Tetris** – baue einen Computer von Logikgattern bis zu einer CPU und einem
  Assembler, in einer Hardwarebeschreibungssprache. Die beste Brücke vom
  Hardwaredesign zur Software: <https://www.nand2tetris.org/> (Projekte 1–6).
- **Arm: Learn the architecture – A64 Instruction Set Architecture** (Dokument 102374).
  Register, Befehlsklassen, Loads und Stores:
  <https://developer.arm.com/documentation/102374/latest/>
- **GNU assembler manual** (`as`), Abschnitt „AArch64 Dependent Features“:
  <https://sourceware.org/binutils/docs/as/>
- **OSTEP, Kapitel 6 „Mechanism: Limited Direct Execution“** – wie ein Betriebssystem
  Programme direkt auf der CPU laufen lässt und trotzdem die Kontrolle behält:
  <https://pages.cs.wisc.edu/~remzi/OSTEP/>

In [quellen.md](../quellen.md) steht, wie jeder Link geprüft wurde.
