# Tutorial 1 · Dein erster Boot: von einem einzelnen Store-Befehl bis zum Hypervisor

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 30 Minuten (plus etwa 10 Minuten Build-Zeit, falls du das Lab noch nie gebaut hast).
> **Du brauchst:** dieses Repository unter Linux oder WSL2. Kein Board, kein Vivado.

In diesem Tutorial wirst du

1. ein 10-zeiliges Programm direkt auf der emulierten CPU ausführen, ganz ohne
   Betriebssystem, und zusehen, wie es in einen UART schreibt;
2. das komplette Lab booten (U-Boot → Xen → dom0-Linux) und den Bootvorgang in der
   Konsole verfolgen;
3. dich in dom0 umsehen und die Spuren des Hypervisors finden;
4. die Konsole auf Xen selbst umschalten und anschließend alles sauber herunterfahren.

Du musst nicht alles verstehen, was du siehst. Dafür sind die Erklärungskapitel
([A1](../erklaerung/a1-was-eine-cpu-ist.md)–[A6](../erklaerung/a6-was-ein-betriebssystem-tut.md))
da, und jeder Schritt verweist auf das Kapitel, das ihn erklärt.

---

## Schritt 0 · Sicherstellen, dass das Lab gebaut ist

In einem Terminal, im Repository-Ordner:

```bash
ls work/out/sd.img work/out/xen work/out/Image
```

Werden alle drei Dateien aufgelistet, geh weiter zu Schritt 1.

Wenn nicht, baue das Lab einmal (beim ersten Mal dauert das etwa 10 Minuten, vor allem
wegen Linux):

```bash
make deps      # once: installs host packages (asks for your sudo password)
make tui       # builds everything and shows the progress live
```

Wenn der Build-Monitor alle Stufen grün zeigt, drücke `q` und führe den `ls`-Befehl
noch einmal aus.

## Schritt 1 · Mit einem einzigen Store-Befehl mit einem UART sprechen

Zuerst führst du ein Programm ganz ohne Betriebssystem aus: ein „Bare-Metal“-Programm.
Baue es mit der Cross-Toolchain (Kapitel A1, Abschnitt 5):

```bash
cd docs/learn/examples/bare-metal-uart
aarch64-linux-gnu-as -o hello.o hello.S
aarch64-linux-gnu-ld -Ttext=0x40000000 -o hello.elf hello.o
```

Sieh dir den Maschinencode an, den der Assembler erzeugt hat:

```bash
aarch64-linux-gnu-objdump -d hello.elf | head -16
```

Du solltest die Befehle mit ihren Adressen und Codierungen sehen, darunter:

```text
    40000010:	39000023 	strb	w3, [x1]
```

Starte jetzt eine emulierte CPU derselben Art, wie sie das Lab verwendet, mit deinem
Programm in ihrem RAM:

```bash
qemu-system-aarch64 -M virt -cpu cortex-a76 -nographic -kernel hello.elf
```

Das Terminal zeigt:

```text
Hello from a CPU store instruction!
```

Jedes Zeichen, das du siehst, war ein `strb` auf die Adresse `0x0900_0000`, das
Datenregister des UART. Danach schläft das Programm in `wfi`. Beende QEMU mit
**Ctrl-A**, dann **x**.

Geh zurück in den Repository-Ordner:

```bash
cd ../../../..
```

> Was passiert ist: Die CPU hat Befehle aus dem RAM bei `0x4000_0000` geholt und
> ausgeführt; der Store ist über den Interconnect in die Registerbank des PL011
> gelangt.
> → [A1](../erklaerung/a1-was-eine-cpu-ist.md), [A2](../erklaerung/a2-wie-software-die-hardware-erreicht.md)

## Schritt 2 · Das Lab booten

Starte das komplette emulierte Board:

```bash
make run
```

Text scrollt schnell vorbei. Nach etwa 10 Sekunden hält er an einem Prompt an:

```text
[dom0] ~ #
```

Du bist als root in **dom0** angemeldet, der ersten virtuellen Maschine, die Xen
gestartet hat.

Der Bootvorgang hat diese Stufen durchlaufen. In Schritt 7 liest du sie nach.

![Zeitachse des Bootvorgangs](../../img/de/t1-boot-timeline.drawio.svg)

## Schritt 3 · Sich in dom0 umsehen

Tippe jeden Befehl am Prompt `[dom0] ~ #` ein und vergleiche mit der gezeigten Ausgabe.

Welche CPU-Architektur ist das?

```text
[dom0] ~ # uname -m
aarch64
```

Läuft dieses Linux auf einem Hypervisor?

```text
[dom0] ~ # cat /sys/hypervisor/type
xen
```

Ist das die privilegierte Domain?

```text
[dom0] ~ # cat /proc/xen/capabilities
control_d
```

Welche Domains gibt es?

```text
[dom0] ~ # xl list
Name                                        ID   Mem VCPUs	State	Time(s)
Domain-0                                     0  1024     2     r-----       4.0
```

dom0 hat 1024 MiB und 2 virtuelle CPUs. Frag jetzt Xen nach der ganzen Maschine:

```text
[dom0] ~ # xl info | grep -E 'nr_cpus|total_memory|free_memory|xen_version|xen_scheduler'
nr_cpus                : 4
total_memory           : 4096
free_memory            : 3012
xen_version            : 4.22.1
xen_scheduler          : credit2
```

Die Maschine hat 4 CPUs und 4096 MiB, und dom0 sieht nur einen Teil davon. Etwa 3 GiB
sind noch frei für weitere Gäste.

> Was passiert ist: `xl` hat Xen über einen Hypercall gefragt, einen Aufruf von EL1 in
> EL2.
> → [A4](../erklaerung/a4-privilegstufen-und-exceptions.md)

## Schritt 4 · Die Hardware finden, die dom0 *nicht* bekommt

Das Board hat einen PL011-UART bei `0x0900_0000` und eine PL031-Echtzeituhr bei
`0x0901_0000`. Frag dom0, welchen Gerätespeicher und welches RAM es benutzt:

```text
[dom0] ~ # grep -E 'pl0|RAM' /proc/iomem
09010000-09010fff : pl031@9010000
  09010000-09010fff : rtc-pl031
c0000000-ffffffff : System RAM
```

Die RTC ist da, aber **der UART fehlt**, und das RAM beginnt bei `0xc000_0000` statt
bei `0x4000_0000` wie auf dem Board.

Jetzt die Interrupts:

```text
[dom0] ~ # grep GICv3 /proc/interrupts
 11:       1034        963    GICv3  27 Level     arch_timer
 12:         28         98    GICv3  16 Level     events
 13:         15          0    GICv3  78 Edge      virtio0
 14:        268          0    GICv3  79 Edge      virtio1
 16:          0          0    GICv3  34 Level     rtc-pl031
```

INTID 34 (die RTC) ist da; **INTID 33 (der UART) nicht**. Deine Zählerstände werden
abweichen. Führe den Befehl zweimal aus: Die Zähler von `arch_timer` steigen weiter.

> Was passiert ist: Xen hat den UART für seine eigene Konsole behalten und dom0 einen
> RAM-Block gegeben. Die Stage-2-Übersetzung macht alles andere für dom0 unsichtbar.
> → [A3](../erklaerung/a3-interrupts.md), [A5](../erklaerung/a5-virtueller-speicher-und-mmu.md)

## Schritt 5 · Direkt mit Xen sprechen

Die Konsole, in die du tippst, ist mit dem UART verbunden, und der gehört Xen. Xen
leitet deine Tastendrücke an dom0 weiter. Du kannst sie auf Xen selbst umleiten.

Drücke **dreimal Ctrl-A**. Die Konsole antwortet:

```text
(XEN) *** Serial input to Xen (type 'CTRL-a' three times to switch input)
```

Drücke **h** (kein Enter nötig). Xen listet seine Debug-Tasten auf:

```text
(XEN) 'h' pressed -> showing installed handlers
(XEN)  key '*' (ascii '2a') => print all diagnostics
...
(XEN)  key 'd' (ascii '64') => dump registers
(XEN)  key 'q' (ascii '71') => dump domain (and guest debug) info
(XEN)  key 'r' (ascii '72') => dump run queues
...
```

Drücke **r**, um die Run Queues von Xens Scheduler zu sehen: welche virtuelle CPU auf
welcher physischen CPU läuft.

Drücke noch einmal **dreimal Ctrl-A**:

```text
(XEN) *** Serial input to DOM0 (type 'CTRL-a' three times to switch input)
```

Drücke **Enter**, und der Prompt `[dom0] ~ #` ist zurück.

## Schritt 6 · Herunterfahren

```text
[dom0] ~ # poweroff
```

dom0 beendet seine Dienste, dann bittet der Kernel Xen, die Maschine auszuschalten:

```text
[   17.208203] reboot: Power down
(XEN) Hardware Dom0 halted: halting machine
```

QEMU beendet sich, und der Host gibt eine Zusammenfassung mit der Dauer des Laufs aus.

## Schritt 7 · Den Bootvorgang nachlesen

Jede serielle Ausgabe des Laufs wurde gespeichert. Finde die Stufenmarken aus der
Zeitachse:

```bash
grep -n -m1 'U-Boot 20' work/logs/latest/console-dom0.log
grep -n -m1 'Starting kernel' work/logs/latest/console-dom0.log
grep -n -m1 'Xen version' work/logs/latest/console-dom0.log
grep -n -m1 'LOADING DOMAIN 0' work/logs/latest/console-dom0.log
grep -n -m1 'Allocating 1:1 mappings' work/logs/latest/console-dom0.log
grep -n -m1 'Linux version' work/logs/latest/console-dom0.log
grep -n -m1 'Run /sbin/init' work/logs/latest/console-dom0.log
```

Jeder Befehl gibt eine Zeile mit ihrer Zeilennummer aus. Die Nummern wachsen von oben
nach unten: U-Boot, dann Xen, dann das Linux von dom0, dann der User Space. Das ist die
Bootkette aus [A6](../erklaerung/a6-was-ein-betriebssystem-tut.md).

> Warum nicht `xl dmesg` in dom0? Xens Log im Speicher ist ein Ringpuffer von 32 KiB.
> Bei der ausführlichen Debug-Ausgabe des Labs sind die frühen Bootzeilen schon
> überschrieben, bis du `xl dmesg` tippen kannst. Das serielle Log auf dem Host behält
> alles.

## Was du erreicht hast

- Du hast Code auf einer nackten CPU ausgeführt und einen IP-Core mit schlichten
  Store-Befehlen gesteuert.
- Du hast einen Hypervisor und ein Betriebssystem über eine echte Bootkette gebootet.
- Du hast mit eigenen Augen gesehen, dass dom0 eine virtuelle Maschine ist: weniger
  CPUs, ein Teil des RAM an anderen Adressen, ein Gerät samt Interrupt verborgen.
- Du hast die Konsole zwischen dom0 und dem Hypervisor umgeschaltet.

**Weiter:** Lies die Erklärungskapitel, falls du es noch nicht getan hast, und mach
dann mit Tutorial 2 weiter (einen Gast starten und stoppen), das mit der nächsten
Lieferung kommt.
