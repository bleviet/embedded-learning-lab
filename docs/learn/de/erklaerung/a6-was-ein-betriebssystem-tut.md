# A6 · Was ein Betriebssystem tut und wie es startet

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 30 Minuten
> **Zurück:** [A5 · Virtueller Speicher und die MMU](a5-virtueller-speicher-und-mmu.md) · **Weiter:** [Tutorial 1 · Dein erster Boot](../tutorials/t1-erster-boot.md)

Nach diesem Kapitel verstehst du,

- was **Kernel**, **Treiber**, **User Space**, **Prozesse** und das
  **Root-Dateisystem** sind;
- was ein **Bootloader** tut und warum ein System in einer **Kette** von Stufen bootet;
- wie all das in der dom0 des Labs aussieht, Schritt für Schritt vom Einschalten bis
  zur Shell.

Dieses Kapitel verbindet A1–A5. Jeder Mechanismus, den du dort kennengelernt hast, hat
hier seinen Besitzer.

---

## 1. Der Kernel: ein Programm, das über die Hardware bestimmt

Ein Betriebssystem-Kernel (Linux, in dom0 und in den Gästen) ist ein normales Programm
im Sinne von A1: Befehle im Speicher, ausgeführt von den Kernen. Besonders macht ihn,
dass er auf **EL1** läuft (Kapitel A4) und die Mechanismen aus den vorigen Kapiteln
besitzt:

| Mechanismus | Was der Kernel damit tut | Kapitel |
|---|---|---|
| Exception Levels | lässt Programme auf EL0 laufen, damit sie die Hardware nicht anfassen können | A4 |
| MMU, Stage 1 | gibt jedem Programm seinen eigenen virtuellen Adressraum | A5 |
| Vektortabelle | empfängt Systemaufrufe, Interrupts und Faults | A3, A4 |
| GIC | leitet Interrupts an Treiber weiter | A3 |
| MMIO | spricht über Treiber mit Geräten | A2 |
| Timer-Interrupt | holt sich die CPU regelmäßig von einem Programm zurück | A3 |

![Software-Stack in dom0](../../img/de/a6-software-stack.drawio.svg)

### Prozesse und der Scheduler

Ein laufendes Programm zusammen mit seinem eigenen Adressraum (seinen Seitentabellen)
und seinen gesicherten Registern ist ein **Prozess**. Die dom0 des Labs hat Dutzende
davon, aber nur 2 virtuelle CPUs. Der **Scheduler** des Kernels macht das möglich: Bei
jedem Timer-Interrupt (die Zeile `arch_timer` in `/proc/interrupts`, Kapitel A3) kann
er den aktuellen Prozess anhalten, dessen Register sichern, die Register und die
Seitentabellenbasis (`TTBR0_EL1`) eines anderen Prozesses laden und per `eret` in ihn
springen. Jeder Prozess glaubt, allein zu laufen: dieselbe Illusion, die Xen eine Stufe
tiefer für ganze Betriebssysteme erzeugt.

```text
[dom0] ~ # ps -o pid,comm | head
PID   COMMAND
    1 init                 ← der erste User-Space-Prozess
    2 kthreadd             ← Kernel-Threads: Arbeit, die der Kernel selbst erledigt
   15 ksoftirqd/0
   31 xenbus               ← Xen-spezifische Kernel-Threads
   32 xenwatch
```

### Treiber: die Software-Hälfte deines IPs

Ein **Treiber** ist der Teil des Kernels, der eine Art von Gerät kennt: seine
Registerkarte (A2), seinen Interrupt (A3) und seine Eigenheiten. Er verbirgt all das
hinter einer **Standardschnittstelle**. Der PL031-RTC-Treiber bietet nicht „schreibe
an Offset 0x08“ an. Er bietet „stelle die Uhrzeit“ über `/dev/rtc0` an, gleich für
jeden RTC-Chip der Welt.

Für einen IP-Designer ist das die direkteste Verbindung: **Jedes IP, das du in ein
Versal-PL-Design einbaust, braucht einen Treiber**, oder ein User-Space-Programm, das
seine Register mappt (das Linux-Framework UIO erledigt das). Die Autorin oder der Autor
des Treibers liest deine Dokumentation der Registerkarte und deines
Interrupt-Verhaltens, und die Qualität deiner Dokumentation entscheidet, wie schwer diese Aufgabe wird.

### Systemaufrufe: die einzige Tür aus EL0

Ein Anwenderprogramm kann nicht auf Hardware, andere Prozesse oder den Speicher des
Kernels zugreifen. Die MMU und die Exception Levels verhindern das. Alles läuft über
**Systemaufrufe** (`svc #0`, Kapitel A4): `open`, `read`, `write`, `mmap`, `ioctl` und
einige hundert weitere. Das `echo hi` der Shell ist ein einziger `write`-Systemaufruf;
die Animation in A4 hat seinen vollständigen Weg gezeigt.

### Das Root-Dateisystem: woher der User Space kommt

Der Kernel ist eine einzige Datei (`Image`). Alle Programme (die Shell, `ls`, `xl`,
`xenstored`), ihre Bibliotheken und Konfigurationsdateien liegen in einem
**Root-Dateisystem**. Das ist ein Verzeichnisbaum auf einer Plattenpartition (für dom0:
`/dev/vda2`, ein ext4-Image, das `scripts/40-build-rootfs.sh` aus Alpine-Linux-Paketen
baut) oder in den RAM gepackt als **initramfs** (für die Gäste des Labs:
`domu-rootfs.cpio.gz`). Am Ende des Bootvorgangs hängt der Kernel es unter `/` ein und
startet daraus ein Programm: `/sbin/init`. Jeder andere Prozess stammt von diesem ab.

## 2. Booten: ein Staffellauf

Nach dem Reset beginnt ein Kern, Befehle an einer festen Adresse zu holen (A1). In
diesem Moment gibt es kein Betriebssystem, keinen Device Tree im RAM, oft nicht einmal
initialisierten DDR-Speicher. Um von dort zu einer Shell zu kommen, braucht es eine
**Kette** von Programmen, von denen jedes ein wenig mehr kann als das vorige:

![Bootkette](../../img/de/a6-boot-chain.drawio.svg)

| Stufe | Kann | Übergibt |
|---|---|---|
| **BootROM** (im Silizium) | eine feste Stelle auf einem Bootgerät lesen | die nächste Stufe im On-Chip-RAM |
| **Plattform-Firmware** (PLM auf Versal) | DDR und Takte initialisieren, das **PDI** laden (einschließlich deines PL-Bitstreams), die nächsten Stufen laden | TF-A + U-Boot im DDR |
| **TF-A** (EL3) | den Secure Monitor und PSCI (Power-Steuerung für Kerne) installieren | Sprung zu U-Boot auf EL2 |
| **U-Boot** (EL2) | Treiber für Platten, Netzwerk, USB; Dateisysteme; eine Skriptsprache | den Kernel oder Xen, einen Device Tree, eine Kommandozeile |
| **Xen** (EL2) | die Maschine übernehmen, dom0 (und dom0less-Gäste) aufbauen | den Kernel von dom0 auf EL1 |
| **Linux** (EL1) | alles | `/sbin/init` auf EL0 |

Im Lab ersetzt QEMU die ersten drei Stufen. Es lädt U-Boot in den emulierten Flash
(`-bios`), und die Kerne starten direkt auf EL2. Ab U-Boot ist es dieselbe Kette wie
auf einem echten Versal-Board.

### Der Übergabevertrag

Jede Übergabe folgt demselben einfachen Vertrag, für Linux in „Booting AArch64 Linux“
festgelegt und von Xen übernommen:

1. das nächste Image liegt an einer geeigneten Adresse im RAM;
2. **Register `x0` enthält die physische Adresse des Device Tree** (die Beschreibung
   der Hardware, Kapitel A2);
3. die MMU ist aus, die Caches sind in einem definierten Zustand, Interrupts sind
   maskiert;
4. Sprung zum ersten Befehl des Images.

Der Knoten `/chosen` des Device Tree trägt die **Kommandozeile** (Optionen für das
nächste Programm) und die Orte zusätzlicher Dateien (*Module*: der Kernel von dom0,
initramfs-Images). U-Boots Skript `boot.scr` baut genau das auf, und Xens ImageBuilder
schreibt das Skript. In der U-Boot-Ausgabe des Labs:

```text
** Booting bootflow 'virtio-blk#31.bootdev.part_1' with script
42109440 bytes read in 16 ms (2.5 GiB/s)            ← Image (Linux-Kernel für dom0)
1212464 bytes read in 1 ms (1.1 GiB/s)              ← xen
7783 bytes read in 1 ms (7.4 MiB/s)                 ← virt.dtb (Device Tree)
   Booting using the fdt blob at 0x43000000          ← x0 = 0x43000000
Starting kernel ...                                  ← Sprung in Xen
```

Und Xens erste Zeilen bestätigen, was es erhalten hat:

```text
(XEN) MODULE[0]: 0000000042e00000 - 0000000042f73fff Xen
(XEN) MODULE[1]: 0000000043000000 - 0000000043002fff Device Tree
(XEN) MODULE[2]: 0000000040400000 - 0000000042ceffff Kernel
(XEN) Command line: console=dtuart dtuart=/pl011@9000000 dom0_mem=1024M dom0_max_vcpus=2 bootscrub=0 loglvl=all guest_loglvl=all
```

## 3. Der Start des User Space in dom0

Sobald der Kernel `/sbin/init` ausführt, ist alles Weitere nur noch Programme. Das Lab
hält diesen Teil bewusst klein, damit du ihn komplett lesen kannst:

1. [`config/rootfs/dom0/etc/inittab`](../../../../config/rootfs/dom0/etc/inittab)
   sagt BusyBox-`init`, was es starten soll;
2. [`config/rootfs/dom0/etc/xenlab/rc.sysinit`](../../../../config/rootfs/dom0/etc/xenlab/rc.sysinit)
   hängt `/proc`, `/sys`, `/dev` ein und erledigt dann **die drei Dinge, die eine dom0
   tun muss, bevor `xl` funktioniert**: `xenfs` unter `/proc/xen` einhängen,
   `xenstored` starten, dom0 im xenstore registrieren; außerdem startet es
   `xenconsoled` und baut die Netzwerkbrücke `xenbr0` auf;
3. `getty` öffnet einen Login auf `hvc0`, der Xen-Konsole, und die Shell erscheint.

Auf einer Desktop-Linux-Distribution ist dieselbe Arbeit auf Hunderte von
systemd-Units verteilt. Hier sind es 60 Zeilen.

## 4. Verständnis prüfen

<details>
<summary>1. Warum kann der Kernel Programme nicht einfach direkt auf Geräte zugreifen lassen, um den Aufwand der Systemaufrufe zu sparen?</summary>

Dann könnte jedes Programm jedes andere und den Kernel selbst stören, zum Beispiel
indem es den DMA eines Plattencontrollers so umprogrammiert, dass er Kernel-Speicher
überschreibt. Exklusiver Zugriff über den Kernel erlaubt es ihm außerdem, ein Gerät
unter vielen Programmen aufzuteilen (viele Programme schreiben auf ein Terminal). Wo
direkter Zugriff wirklich nötig ist, kann der Kernel ihn ausdrücklich *gewähren*, indem
er die Register eines Geräts in einen Prozess mappt (UIO, VFIO).
</details>

<details>
<summary>2. Was ist der Unterschied zwischen dem Kernel-<code>Image</code> und dem Root-Dateisystem?</summary>

`Image` ist ein einziges Programm, der Kernel. Er läuft auf EL1 und wird vom Bootloader
geladen. Das Root-Dateisystem ist ein Dateibaum für den **User Space**: Programme,
Bibliotheken, Konfiguration. Der Kernel hängt es ein, nachdem er gestartet ist, und
führt daraus `/sbin/init` aus.
</details>

<details>
<summary>3. Wo in dieser Kette wird auf einem Versal-Board dein PL-Bitstream geladen, und warum ist das für Linux wichtig?</summary>

Der PLM lädt ihn aus dem PDI, *bevor* TF-A, U-Boot und Linux laufen. Wenn Linux
startet, existieren deine IPs also schon in der Adresskarte, und der Device Tree (aus
deinem Design generiert) kann sie beschreiben. Würde die PL später geladen, bräuchte
Linux ein *Device-Tree-Overlay*, um von den neuen Geräten zu erfahren.
</details>

<details>
<summary>4. Was ersetzt im Lab das BootROM, den PLM und TF-A?</summary>

QEMU selbst. Es lädt U-Boot in den emulierten Flash (`-bios`), erzeugt den Device Tree
und startet die Kerne direkt auf EL2. In der emulierten Maschine gibt es kein EL3.
</details>

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **Bootlin: Embedded Linux training**, mit kostenlosen Folien (PDF) und Übungen.
  Behandelt Toolchains, Bootloader, den Kernel, Root-Dateisysteme:
  <https://bootlin.com/training/embedded-linux/>
- **OSTEP, Kapitel 4–6**: „Processes“, „Process API“, „Direct Execution“:
  <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Linux-Kernel: „Booting AArch64 Linux“**. Der Übergabevertrag (`x0` = DTB):
  <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html>
- **The U-Boot Documentation**: <https://docs.u-boot.org/en/latest/>
- **Linux-Kernel: „The kernel's command-line parameters“** (`console=`, `root=`,
  `rootwait`…): <https://docs.kernel.org/admin-guide/kernel-parameters.html>
- **AMD Versal Adaptive SoC Technical Reference Manual (AM011)**. Der PMC, der PLM und
  der Bootablauf auf echter Versal-Hardware: <https://docs.amd.com/r/en-US/am011-versal-acap-trm>
