# A3 · Interrupts

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 30 Minuten
> **Zurück:** [A2 · Wie Software die Hardware erreicht](a2-wie-software-die-hardware-erreicht.md) · **Weiter:** [A4 · Privilegstufen und Exceptions](a4-privilegstufen-und-exceptions.md)

Nach diesem Kapitel verstehst du:

- warum es Interrupts gibt und was sie im Vergleich zu Polling kosten;
- den vollständigen Weg vom `irq`-Ausgang deines IP bis zu der Zeile Treibercode, die
  ihn behandelt;
- was der **GIC** ist, was **SPI**, **PPI** und **INTID** bedeuten und wie man
  `/proc/interrupts` liest.

---

## 1. Das Problem: Die CPU weiß nicht, wann dein IP sie braucht

Dein UART empfängt ein Byte. Die CPU ist damit beschäftigt, irgendein Programm
auszuführen. Wie erfährt sie davon?

**Polling:** Das Programm liest `UARTFR` immer wieder, bis das Bit RXFE (RX-FIFO leer)
0 wird. Polling ist einfach und liefert die schnellstmögliche Reaktion, aber der Kern tut in der
Zwischenzeit nichts Nützliches und verbraucht Strom. Bare-Metal-Code und viele
Echtzeitschleifen machen genau das.

**Interrupts:** Das IP setzt eine **Leitung**. Die CPU erledigt weiter nützliche Arbeit,
und die Hardware **zwingt** sie, das Laufende liegen zu lassen und einen Handler
auszuführen, sobald die Leitung aktiv wird. Das ist dasselbe Prinzip wie ein
asynchroner Ereigniseingang an deiner FSM, nur dass die „FSM“ ihren Zustand sichert,
eine Weile ein anderes Programm ausführt und dann genau dort weitermacht, wo sie
aufgehört hat.

Die eine Hälfte davon entwirfst du bereits: den `irq`-Ausgang deines IP. Die meisten
IP-Cores umgeben ihn mit einer kleinen Gruppe von Registern (Roh-Status, Maske,
maskierter Status, Löschen), und der PL011 folgt genau diesem Muster:

| Register | Rolle | Typisches VHDL |
|---|---|---|
| `UARTRIS` Raw Status | Ereignis ist eingetreten (von der Hardware gesetzt) | `ris(4) <= '1' when rx_fifo_level >= threshold` |
| `UARTIMSC` Maske | Software gibt frei, welche Ereignisse einen Interrupt auslösen dürfen | vom Treiber geschrieben |
| `UARTMIS` Masked Status | `RIS and IMSC` | kombinatorisch |
| `UARTICR` Clear | Software quittiert ein Ereignis | Write-1-to-Clear |
| `UARTINTR` Ausgang | `or_reduce(MIS)`, die Leitung zum Interrupt-Controller | der `irq`-Port des IP |

## 2. Der Interrupt-Controller: der GIC

Ein Versal-Chip hat Hunderte von Interrupt-Quellen und mehrere Kerne. Jede `irq`-Leitung
an jeden Kern zu verdrahten skaliert nicht, deshalb sitzt ein **Interrupt-Controller**
dazwischen. Bei Arm-Applikationsprozessoren ist das der **GIC** (Generic Interrupt
Controller). Das Lab verwendet **GICv3**, dieselbe Generation wie Versal (GIC-500 bei
Versal Gen 1, GICv3-Architektur bei Versal Gen 2).

Der GIC ist selbst ein IP mit einer Registerbank in der Adresskarte (`0x0800_0000`
Distributor, `0x080A_0000` Redistributoren, siehe Kapitel A2). Er besteht aus drei
Teilen:

| Teil | Einer pro… | Aufgabe |
|---|---|---|
| **Distributor** (GICD) | System | Empfängt alle *geteilten* Interrupt-Leitungen. Pro Interrupt: freigegeben?, Priorität, Level/Edge, an welche(n) Kern(e) weiterleiten. |
| **Redistributor** (GICR) | Kern | Behandelt die Interrupts, die zu einem einzelnen Kern gehören (Timer, Signale zwischen Kernen), und leitet an den Kern weiter. |
| **CPU-Interface** (ICC_*-Systemregister) | Kern | Die Seite des Kerns: „Welcher Interrupt ist es?“ (Acknowledge), „Ich bin fertig“ (End of Interrupt), Prioritätsmaske. |

Jeder Interrupt hat eine **INTID** (Interrupt-ID), in Bereichen nach Typ:

| INTIDs | Typ | Beispiel im Lab |
|---|---|---|
| 0–15 | **SGI**, softwaregeneriert: Ein Kern stößt einen anderen an | die Zeilen `IPI0`… in `/proc/interrupts` |
| 16–31 | **PPI**, privat pro Kern | der Timer pro Kern: INTID 27 |
| 32–1019 | **SPI**, Shared Peripheral Interrupt: die Leitungen von den IP-Cores | UART = SPI 1 = INTID **33**, RTC = SPI 2 = INTID **34** |
| 8192+ | **LPI**, nachrichtenbasiert (PCIe-MSI) | hier nicht verwendet |

Das erklärt die Device-Tree-Zeile `interrupts = <0x00 0x01 0x04>` aus Kapitel A2:
Typ 0 = SPI, Nummer 1 → INTID 32 + 1 = 33, Flags 4 = pegelgesteuert, aktiv high.

### Jeder Interrupt ist eine kleine State Machine

Für jede INTID führt der GIC einen Zustand, den du dir als 2-Bit-FSM vorstellen kannst:

```text
           Leitung wird aktiv                  CPU quittiert (liest IAR)
inactive ─────────────────────▶ pending ─────────────────────────────────▶ active
   ▲                                                                         │
   └──────────── CPU signalisiert End of Interrupt (schreibt EOIR) ──────────┘
                 (wenn die Leitung noch aktiv ist: zurück nach pending)
```

Deshalb feuert ein pegelgesteuerter Interrupt, den der Treiber nicht löscht, sofort
wieder: Nach dem EOI ist die Leitung noch high, also geht der Zustand direkt zurück auf
*pending*. Das ist der klassische *Interrupt-Sturm*, die Software-Version eines
fehlenden Acknowledge in einem Handshake.

## 3. Der vollständige Weg

![Der Interrupt-Weg vom IP zum Handler](../../img/de/a3-interrupt-path.drawio.svg)

*Linux läuft direkt auf der Hardware. Unter Xen fügt Xen einen weiteren Schritt hinzu.
Abschnitt 5 beschreibt ihn.*

Schritt für Schritt:

1. **IP:** Ein Byte kommt an, `RXRIS` wird gesetzt, die Maske lässt es durch, also
   `UARTINTR` = '1'.
2. **Distributor:** INTID 33 ist freigegeben und an Kern 0 geleitet, also wird sein
   Zustand *pending*.
3. **Redistributor/CPU-Interface:** Die Priorität ist höher als die aktuelle Maske des
   Kerns, also aktiviert das CPU-Interface IRQ zum Kern.
4. **Kern:** beendet den aktuellen Befehl, sichert den PC (in `ELR_EL1`) und PSTATE (in
   `SPSR_EL1`), maskiert weitere IRQs und springt an einen festen Offset in der
   **Vektortabelle**, deren Basisadresse der Kernel beim Booten in `VBAR_EL1`
   geschrieben hat. Das ist eine *Exception*, der Mechanismus aus Kapitel A4.
5. **Einsprungcode des Kernels** (`gic_handle_irq()`): liest `ICC_IAR1_EL1` und bekommt
   33, und der GIC markiert 33 als *active*. Er schlägt nach, welcher Treiber sich für
   33 registriert hat.
6. **Handler des Treibers** (`pl011_int()` in `drivers/tty/serial/amba-pl011.c`): liest
   `UARTMIS`, um den Grund zu erfahren, liest `UARTDR`, um das Byte zu holen (der
   RX-FIFO leert sich, die Bedingung verschwindet, die Leitung fällt), schreibt
   `UARTICR` und reicht das Byte an die Terminal-Schicht weiter.
7. **Ende:** schreibt `ICC_EOIR1_EL1`, und der Zustand wird wieder *inactive*. `eret` stellt PC und PSTATE
   wieder her, und das unterbrochene Programm läuft weiter, als wäre nichts gewesen.

### Dasselbe als Timing-Diagramm

Diese Art von Bild kennst du aus der Simulation. Der rote Cursor läuft durch die
Sequenz; der Text darunter erklärt jede Phase.

![Animation des Interrupt-Timings](../../img/de/anim-a3-interrupt-waveform.svg)

## 4. Wie sich ein Treiber mit einem Interrupt verbindet

Ein Treiber trägt sich nicht selbst in die Vektortabelle ein. Er fragt den Kernel:

```c
/* simplified from drivers/tty/serial/amba-pl011.c */
ret = request_irq(uap->port.irq, pl011_int, IRQF_SHARED, "uart-pl011", uap);
```

`uap->port.irq` stammt aus der Property `interrupts` des Device-Tree-Knotens.
`pl011_int` ist die aufzurufende Funktion. Die *generische IRQ-Schicht* des Kernels
merkt sich diese Zuordnung, und Schritt 5 oben verwendet sie. Das ist die Verbindung
zwischen der Hardware-Leitung, die du entwirfst, und einer C-Funktion, die jemand
anderes schreibt. Ihre einzige Dokumentation ist eine Zeile im Device Tree.

## 5. Im Lab ansehen

`/proc/interrupts` listet jeden Interrupt auf, den Linux registriert hat, mit Zählern
pro CPU. Echte Ausgabe aus dom0:

```text
[dom0] ~ # cat /proc/interrupts
           CPU0       CPU1
  0:          0         89  xen-dyn     Edge    -event     xenbus
 11:        763        801    GICv3  27 Level     arch_timer
 12:         23         92    GICv3  16 Level     events
 13:         15          0    GICv3  78 Edge      virtio0
 14:        294          0    GICv3  79 Edge      virtio1
 15:          6          0  xen-dyn     Edge    -virq      hvc_console
 16:          0          0    GICv3  34 Level     rtc-pl031
 17:          0          0 xen-dyn-lateeoi Edge  -event     evtchn:xenstored
IPI0:        60         58       Rescheduling interrupts
```

So liest du eine Zeile: Linux' eigene Nummer · Zähler auf CPU0 · Zähler auf CPU1 ·
welcher Controller · die INTID auf diesem Controller · Level/Edge · der Name des
Treibers.

- `GICv3 34 Level rtc-pl031`: die RTC, SPI 2 → INTID 34, pegelgesteuert. Das passt zu
  dem Wert, der aus dem Device Tree abgeleitet wurde.
- `GICv3 27 Level arch_timer`: der eingebaute Timer des Kerns, ein PPI (16 + 11). Er
  zählt Hunderte von Ticks pro CPU, weil der Kernel ihn verwendet, um zwischen
  Programmen umzuschalten.
- `GICv3 78`, `79`: die virtio-Festplatte und das virtio-Netzwerkgerät (SPIs 46, 47).
- **Keine INTID 33.** Der Interrupt des UART gehört Xen, genau wie seine Register
  (Kapitel A2).
- Die `xen-dyn`-Zeilen sind überhaupt keine GIC-Interrupts. Es sind **Event Channels**,
  die Software-Interrupts von Xen zwischen Domains. Zum Beispiel ist `hvc_console` der
  Weg, auf dem Xen dom0 mitteilt: „Es gibt Konsoleneingaben für dich.“ Teil B erklärt
  sie.

Unter Xen kommt zwischen 3 und 4 ein weiterer Schritt hinzu. Der physische IRQ wird
zuerst an **Xen** auf EL2 zugestellt. Xen entscheidet, welcher Domain INTID 34 gehört,
und *injiziert* einen **virtuellen Interrupt** in die virtuelle CPU dieser Domain, mit
Hilfe spezieller GIC-Hardware (der *List Registers*: die Zeilen `GICH_LR` / `VCPU_LR` in
der Debug-Ausgabe von Xen). Der Gast durchläuft dann die Schritte 4–7 wie beschrieben,
ohne zu bemerken, dass ein Hypervisor beteiligt war. Kapitel A4 erklärt, wie die
Hardware Exceptions an EL2 leitet.

## 6. Verständnis prüfen

<details>
<summary>1. Der Treiber deines IP vergisst, das Interrupt-Clear-Register zu schreiben, und der irq des IP ist pegelgesteuert. Was beobachtest du?</summary>

Einen Interrupt-Sturm: Nach dem EOI ist die Leitung noch high, also setzt der GIC den
Interrupt sofort wieder auf pending. Die CPU verbringt ihre gesamte Zeit damit, in den
Handler einzusteigen, und der Zähler in `/proc/interrupts` steigt schnell an. Linux
schaltet den Interrupt irgendwann ab („nobody cared“).
</details>

<details>
<summary>2. Warum muss die CPU PC und PSTATE sichern, bevor sie in die Vektortabelle springt?</summary>

Der Interrupt kann zwischen zwei beliebigen Befehlen eines Programms eintreffen, das
nichts von ihm weiß. Um dieses Programm danach unverändert fortzusetzen (`eret`), muss
sich die CPU merken, wo sie war und in welchem Zustand (Flags, Exception Level,
Interrupt-Masken). Der Handler muss außerdem alle Allzweckregister, die er verwendet,
sichern und wiederherstellen.
</details>

<details>
<summary>3. Ein neues IP in der PL ist an den PL-zu-PS-Interrupt-Eingang SPI 84 angeschlossen. Welche INTID sieht der Treiber, und was kommt in den Device Tree?</summary>

INTID 32 + 84 = 116. Der Device Tree bekommt `interrupts = <0 84 4>` (SPI, Nummer 84,
Level High). Bei Versal erzeugen die AMD-Werkzeuge diese Zeile aus dem Block Design.
</details>

<details>
<summary>4. Wann ist Polling die bessere Wahl?</summary>

Wenn die Latenz minimal und vorhersagbar sein muss und ein Kern exklusiv für die Aufgabe
abgestellt werden kann (eine enge Echtzeitschleife), oder wenn Ereignisse so häufig
sind, dass die Kosten für das Betreten und Verlassen eines Interrupt-Handlers die
nützliche Arbeit übersteigen. Linux-Netzwerktreiber wechseln aus diesem Grund unter
hoher Last auf Polling (NAPI).
</details>

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **Arm: Learn the architecture – Arm Generic Interrupt Controller v3 and v4,
  Overview** (Dokument 198123). INTID-Bereiche, die Zustände, Distributor/Redistributor/
  CPU-Interface: <https://developer.arm.com/documentation/198123/latest/>
- **Linux kernel: „Linux generic IRQ handling“**. `request_irq()`, Flow Handler,
  `irq_chip`: <https://www.kernel.org/doc/html/latest/core-api/genericirq.html>
- **OSTEP, Kapitel 36 „I/O Devices“**. Polling und Interrupts im Vergleich, aus Sicht
  des Betriebssystems: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Linux kernel: „The /proc Filesystem“**, Abschnitt zu `/proc/interrupts`:
  <https://www.kernel.org/doc/html/latest/filesystems/proc.html>
- In diesem Repo, nach `make fetch`: `work/src/linux-6.18.67/drivers/tty/serial/amba-pl011.c`
  (nach `pl011_int` suchen) und `work/src/linux-6.18.67/drivers/irqchip/irq-gic-v3.c`
  (nach `gic_handle_irq` suchen).
