# Lernpfad: vom IP-Core zu Xen auf Versal

**English:** [README.md](README.md)

Das Thema dieses Repositorys ist der Xen-Hypervisor auf Arm/Versal, mit Embedded Linux
als dom0 und als Gäste. Dieser Lernpfad vermittelt es jemandem, der IP-Cores in VHDL
entwickelt, aber noch nicht auf der Prozessorseite gearbeitet hat. Er beginnt bei „Was
macht eine CPU?“ und baut Mechanismus für Mechanismus auf, bis Xen als normales Programm
verständlich wird, das diese Mechanismen nutzt.

Er folgt dem [Diátaxis](https://diataxis.fr/)-Framework: vier Dokumentarten für vier
verschiedene Bedürfnisse.

| | **Lernen** (Studium) | **Arbeiten** (im Job) |
|---|---|---|
| **Tun** (praktisch) | **Tutorials**: geführte Lektionen mit garantiertem Ergebnis | **How-to-Anleitungen**: Rezepte für eine konkrete Aufgabe *(Lieferung 3)* |
| **Denken** (theoretisch) | **Erklärung**: warum die Dinge so sind, wie sie sind | **Referenz**: Fakten zum Nachschlagen *(Lieferung 3)* |

## Empfohlene Reihenfolge

Lies **ein Erklärungskapitel und probiere dann im Lab aus, was es beschreibt**.
Tutorial 1 funktioniert am besten nach A1–A3, du kannst es aber auch zuerst machen,
wenn du das System lieber laufen siehst, bevor du es studierst.

### Teil H · Wie wir hierher kamen (Erklärung und Labs)

Fang hier an, wenn du zuerst das große Bild willst: welches Problem jedes Konzept gelöst
hat und was es gekostet hat.

| # | Kapitel | Du verstehst | Diagramme |
|---|---|---|---|
| H0 | [Wie wir hierher kamen: die Probleme hinter den Konzepten](de/erklaerung/h0-wie-wir-hierher-kamen.md) | Speicherprogramm, Interrupts, Betriebssystem, virtueller Speicher, Cache, Bare Metal, RTOS, Bootloader und Device Tree, Multicore, Hypervisor, heterogene SoCs: jeweils als Problem → Lösung → Preis, von 1945 bis Versal | die Kette aus Problemen und Lösungen (animiert), die Konzepte auf einem Versal-Baustein |
| H1 | [Der Cache: eine Kopie in der Nähe](de/tutorials/h1-der-cache.md) (Tutorial, Lab) | der Datencache von NEORV32 vor einem langsamen Speicher, den du in VHDL schreibst: ungecacht, kalt und warm (56 → 21 → 15 Takte pro Ladebefehl), räumliche Lokalität und wann der Cache verliert, die Kante beim Working Set und Konflikt-Misses, veraltete Daten neben einem DMA-Gerät und wie Clean/Invalidate sie beheben | die Lab-Testbench, eine Adresssuche (Tag, Index, Offset) |
| H2 | [Bare Metal vs. RTOS: wer entscheidet, was als Nächstes läuft](de/tutorials/h2-bare-metal-und-rtos.md) (Tutorial, Lab) | eine Aufgabe (ein schnelles Ereignis mit Deadline, ein langsames Ereignis, Hintergrundarbeit) in vier Entwürfen: Super-Loop, Interrupts, Foreground/Background, FreeRTOS; von der Testbench in Takten gemessen. Der Preis des RTOS (etwa 1300 Takte pro Aufwecken, per Trace verfolgt), die Aufteilung Handler/Task, Preemption bei Hintergrundarbeit, die sich nicht teilen lässt, Rate-monotone Prioritäten | dieselben Ereignisse in vier Entwürfen (Zeitachse), der Weg eines Ereignisses durch FreeRTOS |
| H3 | [Mehrkern: zwei Kerne, ein Speicher](de/tutorials/h3-mehrkern.md) (Tutorial, Lab) | NEORV32 mit zwei Kernen in GHDL: der Speedup und warum ein gemeinsamer Bus ihn begrenzt (Amdahl), ein gemeinsamer Zähler, der die Hälfte seiner Erhöhungen verliert, atomare Befehle und ein Spinlock mit lr/sc, die Übergabe eines Werts zwischen Kernen, deren Caches nicht kohärent sind (Fences auf beiden Seiten: Release und Acquire), zwei Zähler in einem Cache-Block (False Sharing) | der Zweikern-Aufbau des Labs, Nachrichtenübergabe in vier Varianten, ein Block, den zwei Kerne zurückschreiben |
| H4 | [Der Hypervisor: zwei Gäste auf einer CPU](de/tutorials/h4-der-hypervisor.md) (Tutorial, Lab) | ein Hypervisor aus etwa 300 Zeilen auf NEORV32 (Machine-Mode, User-Mode, PMP) in GHDL: der Weltwechsel und was ein Exit kostet (659 Takte für einen leeren Hypercall), Zeitscheiben, Isolation mit und ohne die Prüfung in Hardware, ein Gerät per Trap-and-Emulate oder per Hypercall (Paravirtualisierung), echte und virtuelle Zeit; jeder Teil auf Xen auf Arm abgebildet | das Labor (Privilegstufen, PMP, Exits), die Kosten eines Exits und eines Zeichens auf vier Arten, der Monitor neben Xen auf Arm |

### Teil A · Prozessor-Grundlagen (Erklärung)

| # | Kapitel | Du verstehst danach | Grafiken |
|---|---|---|---|
| A1 | [Was eine CPU ist](de/erklaerung/a1-was-eine-cpu-ist.md) | die CPU als generischer Zustandsautomat; Befehle, Register, PC; den „Syntheseflow“ der Software | Blockschaltbild, **Animation Holen-Dekodieren-Ausführen** |
| A2 | [Wie Software die Hardware erreicht](de/erklaerung/a2-wie-software-die-hardware-erreicht.md) | Adresskarte, Memory-mapped I/O, deine Registerbank aus Sicht der Software, Device Tree | Adresskarte, Store-Pfad (Software ↔ VHDL) |
| A3 | [Interrupts](de/erklaerung/a3-interrupts.md) | vom `irq`-Pin deines IPs über den GIC bis zum Handler des Treibers | Interrupt-Pfad, **Timing-Diagramm-Animation** |
| A4 | [Privilegstufen und Exceptions](de/erklaerung/a4-privilegstufen-und-exceptions.md) | EL0–EL3, den Exception-Mechanismus, Systemaufrufe und Hypercalls | Exception Levels, **Animation des Trap-Pfads** |
| A5 | [Virtueller Speicher und die MMU](de/erklaerung/a5-virtueller-speicher-und-mmu.md) | Seiten, Seitentabellen, TLB und die **zweistufige Übersetzung**, den Kern von Xens Isolation | ein- und zweistufige Übersetzung |
| A6 | [Was ein Betriebssystem tut](de/erklaerung/a6-was-ein-betriebssystem-tut.md) | Kernel, Treiber, Prozesse, Root-Dateisystem; die Bootkette | Software-Stack, Bootkette (Lab vs. Versal) |

### Tutorials

| # | Tutorial | Ergebnis |
|---|---|---|
| T1 | [Dein erster Boot](de/tutorials/t1-erster-boot.md) | ein Bare-Metal-Programm gibt Text über einen einzigen Store-Befehl aus; du bootest Xen + dom0 und findest, was der Hypervisor verbirgt |

### Teil C · Eine CPU bauen (Tutorials)

Wie ein Prozessor, etwa ein Soft-Core, in VHDL entsteht, simuliert wird und Code von einem
normalen Compiler bekommt. Braucht GHDL, einen RISC-V-GCC und GTKWave, nicht das Xen-Lab.
Am besten nach A1.

| # | Tutorial | Ergebnis | Grafiken |
|---|---|---|---|
| C1 | [C-Code auf einer CPU in VHDL ausführen](de/tutorials/c1-eine-cpu-in-vhdl.md) | ein C-Programm, übersetzt mit einem normalen RISC-V-GCC, läuft auf **arves** (RV32I in VHDL) in GHDL; du verfolgst es Takt für Takt in einem Trace und einer Waveform und stößt an die Grenzen der CPU | Datenpfad des Kerns, der Weg von C zu `firmware.hex` |
| C2 | [Einer CPU einen eigenen Befehl hinzufügen](de/tutorials/c2-ein-eigener-befehl.md) | du entwirfst `popc` im Opcode-Bereich custom-0, rufst ihn mit `.insn` aus C auf (ohne GCC-Änderung), setzt ihn im VHDL um und zählst Bits 14-mal schneller; dann vergleichst du ihn mit dem Standardbefehl `cpop` | der Vertrag zwischen Hardware und Software, Befehlskodierungen |
| C3 | [Ein echter RISC-V-Mikrocontroller in VHDL: NEORV32](de/tutorials/c3-neorv32.md) | **NEORV32** in deiner eigenen Testbench: UART-Ausgabe, CPI aus seinen Zählern, `popc` aus C2 als Illegal-Instruction-Exception, im Trap-Handler emuliert, ein Timer-Interrupt bis zum Interrupt-Sturm, dann `popc` in seiner Custom Functions Unit (71-mal schneller als die Emulation) | das SoC in der Testbench, der Trap-Pfad mit Taktnummern |

### Als Nächstes

- **Teil B · Xen** (Erklärung): was ein Hypervisor auf Arm tut · die Bootkette mit
  ImageBuilder · Device Trees unter Xen · dom0, domU, dom0less · PV-Treiber, Xenstore,
  Event Channels, Grant Tables · das Build-System des Labs · QEMU vs. echtes Versal.
- **Tutorials 2–4**: einen Gast starten und stoppen · dom0less-Boot · deine erste Änderung.
- **How-to-Anleitungen** und **Referenzseiten**.

Alle externen Quellen sind mit ihrer jeweiligen Prüfmethode in
[de/quellen.md](de/quellen.md) aufgeführt.

## Glossar in IP-Core-Sprache

| Begriff | Bedeutung | Am nächsten in deiner Welt |
|---|---|---|
| **CPU-Kern** | führt Befehle aus dem Speicher nacheinander aus | eine FSM, deren nächste Aktion aus einem RAM kommt |
| **Befehl** (Instruction) | ein 32-Bit-Wort, das eine Operation kodiert | ein Kommandowort, das dein IP dekodiert |
| **Register** (CPU) | winziger Speicher im Kern (`x0`–`x30`) | ein Multiport-Registersatz |
| **Programmzähler (PC)** | Adresse des nächsten Befehls | ein Lesezeiger in das Befehls-RAM |
| **Adresskarte** (Address Map) | welcher Adressbereich zu welchem Speicher oder Gerät gehört | der Adressdecoder, eine Ebene über deinem Registerdecoder |
| **MMIO** | ein Gerät mit gewöhnlichen Loads und Stores steuern | Software, die deine Registerbank beschreibt |
| **Device Tree** | eine Textbeschreibung der Geräte des Boards, die Software beim Booten liest | eine maschinenlesbare Adress-/IRQ-Karte deines Blockdesigns |
| **Treiber** | der Kernel-Code, der eine Geräteart kennt | die Softwarehälfte deines IPs |
| **Interrupt** | eine Leitung, die die CPU zwingt, einen Handler auszuführen | der `irq`-Ausgang deines IPs, bis in die Software verfolgt |
| **GIC** | Arms Interrupt-Controller | ein großer, konfigurierbarer Interrupt-Sammel-IP |
| **Exception** | der Hardwaresprung der CPU zu einem Handler (Interrupt, Fault, Systemaufruf) | eine feste „Zustand sichern und springen“-FSM im Kern |
| **Exception Level (EL0–EL3)** | die Privilegstufe der CPU | ein „privilegiert“-Bit (wie AXI `AxPROT[0]`), mit vier Werten |
| **MMU** | übersetzt virtuelle in physikalische Adressen, Seite für Seite | eine Lookup-Tabelle im RAM, mit einem CAM (dem TLB) als Cache |
| **Stage 2** | die zweite Übersetzung, gesteuert vom Hypervisor | ein Adressfilter, den der Gast weder sieht noch umgehen kann |
| **Kernel** | der Kern des Betriebssystems, in EL1 | — |
| **User Space** | Programme in EL0 | — |
| **Bootloader** (U-Boot) | lädt das nächste Programm ins RAM und startet es | der PLM, der dein PDI lädt, eine Ebene höher |
| **Cross-Compiler** | läuft auf x86, erzeugt Arm-Code | Vivado auf deinem PC, das einen FPGA-Bitstream erzeugt |
| **Image** (`Image`, `xen`) | ein Binärabbild, bereit zum Laden ins RAM und Ausführen | ein Bitstream |
| **QEMU** | ein Programm, das ein ganzes Board emuliert | eine Testbench mit Verhaltensmodellen |
| **Hypervisor** (Xen) | Software in EL2, die mehrere Betriebssysteme nebeneinander betreibt | — |
| **Domain** (dom0, domU) | eine virtuelle Maschine unter Xen | — |

## Wie das Material entsteht

- **Grafiken** sind draw.io-SVGs mit eingebettetem Diagramm. Öffne eine beliebige
  `*.drawio.svg` in draw.io, um sie zu bearbeiten. Sie werden in beiden Sprachen von
  [`tools/diagrams.py`](tools/diagrams.py) erzeugt (benötigt draw.io Desktop).
- **Animationen** (`anim-*.svg`) sind reine SVGs mit SMIL-Animation. Sie laufen in jedem
  Browser, in der Markdown-Vorschau von VS Code und auf GitHub. Erzeugt von
  [`tools/animations.py`](tools/animations.py).
- Die **Website** wird von [`tools/site.py`](tools/site.py) aus diesen Markdown-Dateien
  gebaut: `make site` schreibt sie nach `work/site/`, `make site-serve` liefert sie
  zusätzlich aus und baut neu, sobald sich eine Datei ändert. Das Markdown bleibt die
  einzige Quelle. Die Website ergänzt Fortschrittsanzeige, Schritt-Checklisten,
  Selbsttest-Karten (aus den Fragen unter „Prüfe dein Verständnis“), Glossar-Pop-ups und
  Karteikarten (aus der Tabelle oben), einen Player für die Animationen, eine
  Diagrammansicht mit Zoom und eine Suche.
- **Konsolenausgaben** in den Kapiteln sind echte Ausgaben dieses Labs, aufgezeichnet am
  08.12.2026.
- Das **Bare-Metal-Beispiel** liegt in [`examples/bare-metal-uart/`](examples/bare-metal-uart/).
- **Lab C1** (Testbench, Firmware, Makefile) liegt in [`examples/c1-arves/`](examples/c1-arves/);
  `make lab-c1` im Repository-Ordner führt es aus. **Lab C2** liegt in
  [`examples/c2-custom-instruction/`](examples/c2-custom-instruction/). Beide teilen sich
  [`examples/arves.mk`](examples/arves.mk).
