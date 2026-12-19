# A4 · Privilegstufen und Exceptions

> **Diátaxis-Typ:** Erklärung · **Lesezeit:** etwa 30 Minuten
> **Zurück:** [A3 · Interrupts](a3-interrupts.md) · **Weiter:** [A5 · Virtueller Speicher und die MMU](a5-virtueller-speicher-und-mmu.md)

Nach diesem Kapitel verstehst du,

- warum eine CPU **Privilegstufen** hat und was Arms **EL0–EL3** sind;
- was eine **Exception** ist: der eine Mechanismus hinter Systemaufrufen, Interrupts,
  Faults und Hypercalls;
- wie Xen „unterhalb“ von Linux sitzen kann und warum Linux ihm nicht entkommen kann.

---

## 1. Warum Privilegien?

In Kapitel A2 hat `hello.S` direkt in den UART geschrieben. Das ist in Ordnung, solange
ein einziges Programm die ganze Maschine besitzt. Im Lab laufen auf denselben 4 Kernen
aber gleichzeitig Xen, der Kernel von dom0, die Programme von dom0 und Gastsysteme.
Könnte jeder von ihnen in jedes Register schreiben,

- könnte ein fehlerhaftes Programm die MMU umprogrammieren und den Kernel überschreiben;
- könnte ein Gast den GIC umkonfigurieren und einem anderen Gast seine Interrupts stehlen;
- wäre nichts mehr vertrauenswürdig.

Die Lösung muss **in Hardware** liegen: Die CPU muss bestimmte Operationen verweigern,
solange sie nicht auf einer ausreichend *privilegierten* Stufe läuft. Die Hardware-Seite
davon kennst du vielleicht schon. AXI überträgt ein Schutzsignal (`AxPROT`), und dessen
Bit 0 sagt „dieser Zugriff ist privilegiert“. Manche IPs akzeptieren
Konfigurationsschreibzugriffe nur, wenn dieses Bit gesetzt ist. Die Privilegstufen der
CPU sind die Quelle solcher Bits.

## 2. Arms vier Exception Levels

AArch64 hat vier Privilegstufen, genannt **Exception Levels** (der Name ergibt in
Abschnitt 3 Sinn). Eine höhere Zahl bedeutet mehr Privilegien:

| Stufe | Dort läuft | Darf |
|---|---|---|
| **EL0** | Anwendungen („User Space“) | rechnen, auf den eigenen Speicher zugreifen. Sonst nichts. |
| **EL1** | ein Betriebssystem-Kernel (Linux) | seine eigene MMU konfigurieren (Stage 1), seine Interrupts behandeln, auf die ihm zugewiesenen Geräte zugreifen |
| **EL2** | ein Hypervisor (**Xen**) | alles, was EL1 darf, für *alle* Gäste, und zusätzlich entscheiden, was jedes EL1 sehen darf: Stage-2-Übersetzung, Interrupt-Routing, Traps |
| **EL3** | Secure-Monitor-Firmware (TF-A auf Versal) | zwischen Secure und Non-secure World umschalten, Power-Management (PSCI) |

![Exception Levels](../../img/de/a4-exception-levels.drawio.svg)

*Links: ein gewöhnliches Arm-Linux-Board. Rechts: dieses Lab. Xen belegt EL2, und der
Kernel jeder Domain läuft auf EL1, ohne zu wissen, dass er nicht allein ist.*

Die aktuelle Stufe ist Teil von `PSTATE` (Kapitel A1). Sie ist kein Register, das
Software überschreiben kann. **Ändern lässt sie sich nur durch Exceptions (nach
oben) und `eret` (nach unten).**

## 3. Exceptions: ein Mechanismus für alles

Eine **Exception** ist jedes Ereignis, das die CPU den normalen Befehlsfluss anhalten
und zu einem Handler auf demselben oder einem höheren Exception Level springen lässt.
Es gibt zwei Arten:

| Art | Ursache | Beispiele |
|---|---|---|
| **Synchron**: vom Befehl selbst verursacht | der Befehl fordert sie an | `svc` (Systemaufruf → EL1), `hvc` (Hypercall → EL2), `smc` (→ EL3) |
| | der Befehl schlägt fehl | ein Load von einer nicht gemappten Adresse (*Data Abort*), ein unbekannter Befehl, ein verbotener Systemregister-Zugriff |
| **Asynchron**: kommt von außen | eine Interrupt-Leitung | IRQ, FIQ (Kapitel A3) |
| | ein Systemfehler | SError (z. B. ein verspätet gemeldeter Busfehler) |

Egal, was die Ursache ist: Die Hardware führt immer dieselben wenigen Schritte aus. In
Hardware-Begriffen ist das eine feste, winzige FSM:

1. die Rücksprungadresse in `ELR_ELx` und das alte `PSTATE` in `SPSR_ELx` sichern
   (`x` = die betretene Stufe);
2. bei synchronen Exceptions den **Grund** in `ESR_ELx` schreiben (das *Syndrom*:
   „Data Abort, Schreiben, 1 Byte“, „svc #0“, „hvc #0xEA1“…) und bei Faults die
   fehlerhafte Adresse in `FAR_ELx`;
3. die neue Stufe in PSTATE setzen und Interrupts maskieren;
4. zu `VBAR_ELx` + einem Offset springen, der von der Art (synchron / IRQ / FIQ /
   SError) und von der Herkunft abhängt. Das ist die **Vektortabelle**: 16 Einträge
   zu je 0x80 Bytes, geschrieben von der Software, der diese Stufe gehört.

Der Handler liest `ESR_ELx`, erledigt seine Aufgabe und endet mit **`eret`**. Dieser
Befehl lädt den PC aus `ELR_ELx` und PSTATE aus `SPSR_ELx` und damit wieder die
niedrigere Stufe.

Die Interrupt-Sequenz aus Kapitel A3 (PC + PSTATE sichern, in die Vektortabelle
springen) war eine Exception der asynchronen Art.

### Welche Stufe behandelt eine Exception?

Jede Art von Exception hat eine **Zielstufe**:

- `svc` → EL1, `hvc` → EL2, `smc` → EL3. Ein Befehl kann keine niedrigere Stufe
  anfragen.
- Faults gehen normalerweise an die Stufe, der die fehlgeschlagene Übersetzung gehört:
  ein Stage-1-Fault an den Gast-Kernel auf EL1, ein **Stage-2-Fault an Xen auf EL2**
  (Kapitel A5).
- Interrupts gehen dorthin, wo die *Konfiguration* es festlegt. Xen setzt
  `HCR_EL2.IMO = 1`, was **alle physischen IRQs an EL2** leitet. So bekommt Xen jeden
  Interrupt zuerst (Kapitel A3, Abschnitt 5).
- EL2 kann die Hardware außerdem anweisen, bestimmte harmlos aussehende
  Gast-Operationen an EL2 zu **trappen**: Zugriffe auf manche Systemregister oder den
  Befehl `wfi` („wait for interrupt“). Xen trappt `wfi` standardmäßig, damit ein
  untätiger Gast seine physische CPU zurückgibt. Die Option `vwfi=native` in
  `docs/exercises.md` schaltet diesen Trap ab, für geringere Interrupt-Latenz.

## 4. Ein Systemaufruf und ein Hypercall, Schritt für Schritt

Die Animation folgt der kürzesten interessanten Reise im Lab: `echo hi` in der Shell
von dom0 eintippen. Beobachte, wie das rote Token durch die Stufen nach unten und
wieder zurück wandert.

![Animation des Trap-Pfads](../../img/de/anim-a4-trap-path.svg)

Auf der Website ist die nächste Abbildung ein Modell, das du drehen kannst. Jede Stufe
ist ein Stockwerk, und dom0 und domU stehen nebeneinander auf denselben zwei
Stockwerken. Gehe vier Reisen Schritt für Schritt durch: dieses `echo hi`, einen
Interrupt, einen untätigen Gast und einen Hypercall, den Xen ablehnt. Auf GitHub öffnet
der Link die Datendatei des Modells.

[Die Exception-Level als Stockwerke, mit vier Reisen zum Durchgehen](../../scenes/a4-privilege-stack.json)

Die Aufrufkonventionen sind schlichte Vereinbarungen über Register, wie das
Handshake-Protokoll einer Schnittstelle:

| Aufruf | Befehl | Nummer in | Argumente in | Ergebnis in |
|---|---|---|---|---|
| Linux-Systemaufruf (arm64) | `svc #0` | `x8` (z. B. 64 = `write`) | `x0`…`x5` | `x0` |
| Xen-Hypercall (arm64) | `hvc #0xEA1` | `x16` (z. B. 18 = `console_io`) | `x0`…`x4` | `x0` |

`0xEA1` ist Xens Kennung. Sie ist im `hvc`-Befehl codiert und landet in `ESR_EL2`,
sodass Xen seine eigenen Hypercalls erkennen kann (aus
`xen/include/public/arch-arm.h` im Xen-Quellcode).

> **Die zentrale Erkenntnis für Teil B:** Ein Gast-Kernel auf EL1 hat keinen Befehl,
> mit dem er sich aus eigenem Antrieb auf EL2 heben kann. `hvc` *bittet* nur, und Xens
> Handler entscheidet. Dieselbe Hardware-FSM erzwingt die Isolation zwischen Domains
> bei jeder Exception, ob die Gast-Software mitspielt oder nicht.

## 5. Im Lab ansehen

- Das Xen-Bootlog zeigt, was die Hardware Xen über sich selbst mitteilt. Wenn Xen
  Register ausgibt (zum Beispiel in den langen Register-Dumps weiter unten in einem
  Bootlog), nennt jeder Dump die Stufe, in der der Kern war:

  ```text
  (XEN) CPSR:   0000000000400249 MODE:64-bit EL2h (Hypervisor, handler)
  ```

  `EL2h` = Exception Level 2 mit eigenem Stackpointer (`h` = Handler-Modus).
  Einen solchen Dump kannst du selbst erzeugen: Schalte die Konsoleneingabe mit
  **dreimal Ctrl-A** auf Xen um und drücke dann **d** (Register ausgeben). Mit **h**
  bekommst du die Liste aller Xen-Debug-Tasten, und mit erneut dreimal Ctrl-A geht es
  zurück zu dom0.
- Der Kernel von dom0 stellt beim Booten fest, dass er auf EL1 unter Xen läuft:

  ```text
  [dom0] ~ # dmesg | grep -i xen | head -3
  [    0.000000] Xen 4.22 support found
  [    0.134267] xen:grant_table: Grant tables using version 1 layout
  [    0.137845] xen:events: Using FIFO-based ABI
  ```

  „support found“ bedeutet, dass der Device Tree einen `hypervisor`-Knoten hat. Xen
  hat ihn vor dem Start von dom0 hinzugefügt.
- Was dom0 besonders macht, ist eine *Berechtigung*, die Xen bei bestimmten Hypercalls
  prüft, keine andere CPU-Stufe:

  ```text
  [dom0] ~ # cat /proc/xen/capabilities
  control_d
  ```

  `control_d` = diese Domain darf andere Domains steuern (erzeugen, zerstören, ihren
  Speicher mappen). Der Kernel einer domU läuft auf demselben EL1, aber Xen verweigert
  ihm solche Hypercalls.

## 6. Verständnis prüfen

<details>
<summary>1. Ein Programm auf EL0 führt <code>msr TTBR0_EL1, x0</code> aus (Schreiben des Basisregisters der Seitentabelle). Was passiert?</summary>

Die CPU führt ihn nicht aus. Ein EL1-Systemregister von EL0 aus zu schreiben ist
verboten, also löst der Befehl eine synchrone Exception (undefinierter Befehl) an EL1
aus. Linux beendet das Programm daraufhin mit `SIGILL`.
</details>

<details>
<summary>2. Warum heißt es „Exception Level“ und nicht „Privilege Level“?</summary>

Weil der einzige Weg, eine Stufe zu *betreten*, eine Exception zu dieser Stufe ist.
Stufen und Exceptions sind zwei Seiten desselben Mechanismus: Eine Exception hat eine
Zielstufe, und eine Stufe ist dadurch definiert, welche Exceptions sie behandelt.
</details>

<details>
<summary>3. dom0 und eine domU lassen ihre Kernel beide auf EL1 laufen. Woher kommt der Unterschied in ihrer Macht?</summary>

Von Xen auf EL2. Xen entscheidet, was die Stage-2-Tabellen jeder Domain mappen
(Speicher und Geräte), welche Interrupts sie bekommt und welche Hypercalls sie machen
darf (`control_d` für dom0). Die CPU-Stufe ist dieselbe; die von der Stufe darüber
erzwungenen Berechtigungen unterscheiden sich.
</details>

<details>
<summary>4. Linux auf Versal ohne Xen: Welche ELs werden benutzt?</summary>

EL3: TF-A (Trusted Firmware-A, vom PLM geladen). EL2: meist nur kurz, U-Boot läuft
dort, und Linux startet dort. Linux wechselt dann entweder auf EL1 oder behält EL2 für
KVM. EL1: der Linux-Kernel. EL0: Anwendungen.
</details>

## Weiterführende Quellen (online geprüft am 08.12.2026)

- **Arm: Learn the architecture – AArch64 Exception Model** (Dokument 102412).
  Exception Levels, die Vektortabelle, `ESR`/`ELR`/`SPSR`, Routing:
  <https://developer.arm.com/documentation/102412/latest/>
- **Arm: Learn the architecture – AArch64 Virtualization** (Dokument 102142).
  EL2, Traps, virtuelle Exceptions, Stage 2: <https://developer.arm.com/documentation/102142/latest/>
- **Linux-Kernel: „Booting AArch64 Linux“**. Der Exception Level und der
  Registerzustand, die der Kernel beim Einsprung erwartet: <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html>
- **Xen-Kommandozeilenoptionen**, Eintrag `vwfi (arm)`:
  <https://xenbits.xen.org/docs/unstable/misc/xen-command-line.html>
- **OSTEP, Kapitel 6 „Mechanism: Limited Direct Execution“**. Systemaufrufe und Traps,
  von Grund auf erklärt: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
