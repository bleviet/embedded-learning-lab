# Tutorial C2 · Einer CPU einen eigenen Befehl hinzufügen

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 60 Minuten.
> **Du brauchst:** [Tutorial C1](c1-eine-cpu-in-vhdl.md) abgeschlossen (dieselben Werkzeuge:
> GHDL, ein RISC-V-GCC).
> **Du änderst:** drei VHDL-Dateien der CPU arves, insgesamt etwa 20 Zeilen.

Soft-Core-Prozessoren wie MicroBlaze V und Nios V, und die meisten RISC-V-Cores, erlauben
eigene Befehle für die eigene Anwendung. Hier können FPGA-Entwickler am meisten gewinnen:
Eine Aufgabe, die in Software eine Schleife braucht, kann in Hardware einen Taktzyklus
dauern. In diesem Tutorial wirst du

1. eine kleine Aufgabe in Software messen: die 1-Bits in 64 Wörtern zählen;
2. einen neuen Befehl entwerfen, `popc rd, rs1`, und seine Kodierung festlegen;
3. ihn aus C aufrufen, **ohne GCC oder den Assembler zu ändern**;
4. sehen, was die unveränderte CPU damit macht (nichts Gutes);
5. ihn im VHDL von arves umsetzen: Decoder, ALU und Kern;
6. ihn erneut ausführen: dasselbe Ergebnis, beim Zählen 14-mal weniger Taktzyklen;
7. deinen Befehl mit dem offiziellen RISC-V-Befehl für dieselbe Aufgabe vergleichen.

Am Ende kommt ein zweiter Befehl, den du allein hinzufügst, mit automatischer Prüfung.

![Hardware-Seite und Software-Seite teilen nur die Kodierung](../../img/de/c2-contract.drawio.svg)

---

## Schritt 0 · Eine frische Kopie der CPU holen

Dieses Lab hat seine eigene Kopie von arves, getrennt von der aus C1, weil du sie änderst:

```bash
cd docs/learn/examples/c2-custom-instruction
make fetch
make where
```

```text
  arves at bc5c5b7 2023-06-21 [registers]: treat x0 as non-writable (#1)
  ../../../../work/labs/c2/arves/rtl
```

Die zweite Zeile ist der Ordner mit den VHDL-Dateien, die du bearbeitest. Er ist ein
git-Checkout: `make diff` zeigt deine Änderungen, `make reset` macht sie rückgängig.

> **Vorsicht:** `make clean` löscht `work/labs/c2` vollständig, deine Änderungen
> eingeschlossen. Nimm `make reset`, wenn du nur neu anfangen willst.

## Schritt 1 · Die Software-Version messen

Das Programm ist [`fw/popcount.c`](../../examples/c2-custom-instruction/fw/popcount.c).
Es füllt 64 Wörter im RAM mit Pseudozufallszahlen (ein *Xorshift*-Generator, der nur
Shifts und Xor braucht, also auf RV32I läuft) und zählt zusammen, wie viele Bits 1 sind.
Die Zählfunktion gibt es zweimal, gewählt über das C-Makro `HW`. Mit `HW=0` ist sie eine
Schleife:

```c
/* clear the lowest 1-bit until none is left: one loop pass per 1-bit */
static int popcount(unsigned int x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}
```

`x & (x - 1)` löscht das niederwertigste 1-Bit, die Schleife läuft also einmal pro 1-Bit.
Ein Python-Skript hat die erwartete Summe berechnet: 1002. Führe es auf der
**unveränderten** CPU aus:

```bash
make run HW=0
```

```text
HALT at pc=0x00000008 after 5043 cycles (50430 ns at 100 MHz). a0 = 1002
...
tb_c1.vhdl:123:11:@50461ns:(report note): PASS: a0 = 1002
```

5043 Taktzyklen. (Dieses Lab schaltet den Trace pro Takt standardmäßig ab; `TRACE=true`
schaltet ihn ein.) Die ersten 584 Takte füllen das Array; das siehst du in Schritt 6. Das
Zählen dauert also etwa 4460 Takte: bei 1002 Einsen etwa 4,5 Takte pro Bit.

## Schritt 2 · Den Befehl entwerfen

Was soll die Hardware tun? Die 1-Bits eines Registers zählen und die Anzahl in ein
anderes schreiben: `popc rd, rs1`. Jetzt legst du eine **Kodierung** fest, das 32-Bit-Muster,
das „popc“ bedeutet. Diese Wahl ist die gesamte Schnittstelle zwischen Hardware und
Software.

![Die Kodierung von popc neben add und cpop](../../img/de/c2-encoding.drawio.svg)

- **Format:** Verwende das R-Format von `add` wieder. Der Decoder kann es schon zerlegen:
  `rd`, `rs1`, `rs2`, `funct3`, `funct7`. `popc` braucht nur `rs1`, also ist `rs2` x0.
- **Opcode:** Die RISC-V-Spezifikation hält vier Major-Opcodes bereit, *custom-0* bis
  *custom-3*, und sagt, dass künftige Standarderweiterungen sie meiden. custom-0 ist `0001011`.
- **funct3 und funct7:** 0 und 0. Damit bleiben die anderen Werte frei für weitere eigene
  Befehle (in der Herausforderung nimmst du `funct3 = 001`).

## Schritt 3 · Ihn aus C aufrufen

Der Assembler kennt den Namen `popc` nicht, aber er kann mit der Direktive `.insn` jeden
Befehl aus seinen Feldern bauen. In C erledigt das eine Zeile Inline-Assembler (die
`HW=1`-Hälfte von `popcount.c`):

```c
/* popc rd, rs1: custom-0 opcode, R-type, funct3 = 0, funct7 = 0, rs2 unused (x0) */
static inline int popcount(unsigned int x)
{
    int n;
    __asm__ (".insn r CUSTOM_0, 0, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}
```

Lies sie von innen nach außen:

- `.insn r CUSTOM_0, 0, 0, %0, %1, x0`: ein R-Typ-Befehl mit Opcode custom-0,
  funct3 = 0, funct7 = 0, rd = `%0`, rs1 = `%1`, rs2 = x0. Die Reihenfolge ist die aus dem
  Handbuch des GNU-Assemblers: `.insn r opcode7, funct3, funct7, rd, rs1, rs2`.
- `"=r"(n)`: `%0` ist ein Ausgang, in einem beliebigen allgemeinen Register (`r`); danach
  kopiert GCC ihn nach `n`.
- `"r"(x)`: `%1` ist ein Eingang; GCC lädt `x` vorher in ein Register.

GCC schaut nicht in den String hinein. Es wählt nur die Register und gibt den Text an den
Assembler weiter, der die Felder in ein 32-Bit-Wort packt. Keines der beiden Werkzeuge muss
wissen, was der Befehl *tut*. Sieh dir das Ergebnis an:

```bash
make dis HW=1
```

```text
  4c:	00062783          	lw	a5,0(a2)
  50:	0007878b          	.insn	4, 0x0007878b
  54:	00f50533          	add	a0,a0,a5
  58:	00460613          	addi	a2,a2,4
  5c:	feb618e3          	bne	a2,a1,4c <main+0x40>
```

Die Zählschleife hat jetzt fünf Befehle pro Wort: laden, `popc`, addieren, Zeiger
weiterschieben, springen. Der Disassembler hat keinen Namen für `0x0007878b` und zeigt ihn
deshalb als rohes 4-Byte-`.insn`. GCC hat a5 für `%0` und `%1` gewählt: `popc a5, a5`.
Prüfe die Felder am Kodierungsbild oben.

## Schritt 4 · Vorhersagen, dann auf der unveränderten CPU ausführen

Du hast das VHDL noch nicht geändert. **Vorhersage:** Was passiert, wenn arves auf
`0x0007878b` trifft? Denk an C1, Schritt 3.

```bash
make run HW=1
```

```text
HALT at pc=0x00000008 after 906 cycles (9060 ns at 100 MHz). a0 = 1412965409
...
tb_c1.vhdl:125:11:@9091ns:(report failure): FAIL: a0 = 1412965409, expected 1002
```

Kein Fehler von der CPU, nur eine falsche Zahl. Woher kommt 1412965409 (`0x54382421`)?
Es ist genau die Summe der 64 Datenwörter. Im Decoder landet ein unbekannter Opcode in
`when others => null;`, die Ausgänge des Decoders behalten also die Werte des vorigen
Befehls, `lw a5,0(a2)`. Jedes `popc` lief als zweite Kopie dieses Loads, und das Programm
hat die Wörter addiert statt ihrer Bitanzahl.

Deshalb lösen echte CPUs für Opcodes, die sie nicht kennen, eine
*Illegal-Instruction*-Exception aus ([A4](../erklaerung/a4-privilegstufen-und-exceptions.md)):
Ein stilles falsches Ergebnis ist die schlimmste Art von Fehler.

## Schritt 5 · Im VHDL umsetzen

Drei Dateien, in der Reihenfolge, in der ein Befehl sie durchläuft. Öffne sie in dem
Ordner, den `make where` ausgegeben hat. Kommst du nicht weiter, spielt `make solution`
die Referenzlösung ein (nach `make reset`).

### 5a · Decoder: den Opcode erkennen

`decoder.vhdl` führt die bekannten Opcodes als Konstanten. Füg custom-0 nach `alu_r_type` ein:

```vhdl
  constant alu_r_type                  : std_logic_vector(6 downto 0) := "0110011";
  constant custom_0_type               : std_logic_vector(6 downto 0) := "0001011"; -- lab C2
```

Die Felder von custom-0 werden genauso ausgeschnitten wie bei einem R-Typ-Befehl, also
kann custom-0 diesen Zweig des `case` mitbenutzen. Ändere

```vhdl
      when alu_r_type =>
```

zu

```vhdl
      when alu_r_type | custom_0_type =>
```

### 5b · ALU: die Operation

`alu.vhdl` wählt die Operation aus `funct7 & funct3 & opcode` (17 Bit). Füg nach
`logical_and_r_type` eine Konstante für popc ein:

```vhdl
  -- lab C2: custom-0 opcode, funct3 = 000, funct7 = 0000000
  constant population_count_custom_type  : std_logic_vector(16 downto 0) := "0000000" & "000" & "0001011";
```

Der Prozess `compute` braucht eine Variable zum Zählen. Füg sie unter `compute_type` ein:

```vhdl
    variable compute_type : std_logic_vector(16 downto 0);
    variable ones         : natural range 0 to 32;
```

Und die Operation selbst, als neues `when` nach dem AND-Fall:

```vhdl
      -- POPC (lab C2) counts the 1-bits in a. The loop is unrolled into an adder tree.
      when population_count_custom_type =>

        ones := 0;
        for i in a'range loop
          if a(i) = '1' then
            ones := ones + 1;
          end if;
        end loop;
        result <= std_logic_vector(to_unsigned(ones, result'length));
```

Das ist ganz normales kombinatorisches VHDL. Die `for`-Schleife wird nicht Schritt für
Schritt ausgeführt. Sie beschreibt 32 bedingte Additionen, und die Synthese macht daraus
einen Addiererbaum.

### 5c · Kern: das Ergebnis anschließen

`hart.vhdl` hat eine eigene Kopie der Opcode-Konstanten. Füg dieselbe Zeile ein wie im Decoder:

```vhdl
  constant custom_0_type               : std_logic_vector(6 downto 0) := "0001011"; -- lab C2
```

Dann müssen drei Multiplexer custom-0 kennen. Füg in jeden eine Zeile ein, direkt nach
der `alu_r_type`-Zeile:

```vhdl
  alu_in_b <= register_file_out_data_b when decoder_out_opcode = alu_r_type else
              register_file_out_data_b when decoder_out_opcode = custom_0_type else
```

```vhdl
  register_file_in_data_write   <= alu_out_result when decoder_out_opcode = alu_i_type else
                                   alu_out_result when decoder_out_opcode = alu_r_type else
                                   alu_out_result when decoder_out_opcode = custom_0_type else
```

```vhdl
  register_file_in_write_enable <= '1' when decoder_out_opcode = alu_i_type else
                                   '1' when decoder_out_opcode = alu_r_type else
                                   '1' when decoder_out_opcode = custom_0_type else
```

Der erste schickt `rs2` an den B-Eingang der ALU (`popc` braucht ihn nicht, andere eigene
Befehle schon). Der zweite und dritte schreiben das ALU-Ergebnis nach `rd`. Der
Opcode-Eingang der ALU kommt schon direkt vom Decoder, sonst ändert sich nichts.

Prüfe deine Arbeit:

```bash
make diff
```

Die ersten Zeilen sind eine Zusammenfassung:

```text
 rtl/alu.vhdl     | 14 ++++++++++++++
 rtl/decoder.vhdl |  3 ++-
 rtl/hart.vhdl    |  4 ++++
 3 files changed, 20 insertions(+), 1 deletion(-)
```

## Schritt 6 · Noch einmal ausführen

```bash
make run HW=1
```

Das VHDL hat sich geändert, also analysiert das Makefile es zuerst neu:

```text
  GHDL: arves + tb_c1 analysed and elaborated
HALT at pc=0x00000008 after 906 cycles (9060 ns at 100 MHz). a0 = 1002
...
tb_c1.vhdl:123:11:@9091ns:(report note): PASS: a0 = 1002
```

Dasselbe Ergebnis wie die Software-Version. Sieh dir jetzt deinen Befehl bei der Arbeit an.
Die Zählschleife beginnt bei Adresse `0x48`:

```bash
make run HW=1 TRACE=true | grep -E '^cycle  58[4-9]'
```

```text
cycle  584  pc=0x00000048  instr=0x00000513  x10 <= 0x00000000
cycle  585  pc=0x0000004C  instr=0x00062783  x15 <= 0x2B1F4D63
cycle  586  pc=0x00000050  instr=0x0007878B  x15 <= 0x00000011
cycle  587  pc=0x00000054  instr=0x00F50533  x10 <= 0x00000011
cycle  588  pc=0x00000058  instr=0x00460613  x12 <= 0x00008004
cycle  589  pc=0x0000005C  instr=0xFEB618E3
```

Takt 585 lädt das erste Wort, `0x2B1F4D63`. Takt 586 ist `popc`: 17 Einsen (`0x11`), in
einem Taktzyklus. Beide Programme erreichen `li a0,0` bei Adresse `0x48` in Takt 584, also
ist der Zählteil allein:

| Version | Takte gesamt | Zählen (ab Takt 584) | Befehle pro Wort |
|---|---|---|---|
| Software-Schleife (`HW=0`) | 5043 | 4459 | etwa 70, abhängig von der Zahl der Einsen |
| `popc` (`HW=1`) | 906 | 322 | 5, immer |

Das Zählen ist etwa 14-mal schneller, und es dauert immer gleich lang, egal welche Daten
kommen. Für Echtzeitanwendungen ist die zweite Eigenschaft oft wichtiger als die erste.

## Schritt 7 · Prüfen, dass nichts anderes kaputt ist

Du hast gemeinsam genutzte Teile der CPU geändert: den R-Typ-Zweig des Decoders und drei
Multiplexer. arves bringt Unit-Testbenches für seine Blöcke mit. Führ die für ALU und
Decoder aus:

```bash
make unit
```

```text
../arves/rtl/alu_tb.vhdl:208:5:@12ns:(assertion note): test bench for ALU is done
../arves/rtl/decoder_tb.vhdl:191:5:@4ns:(assertion note): test bench for decoder is done
```

Keine Assertion-Fehler: Die vorhandenen Befehle verhalten sich wie vorher. Beide Programme
aus Schritt 6 (`HW=0` und `HW=1`) laufen zu lassen, ist die andere Hälfte dieses
Regressionstests.

## Schritt 8 · Was es in Hardware kostet

Nichts ist umsonst, es verschiebt sich nur:

- **Fläche:** Ein Popcount über 32 Eingänge ist ein Addiererbaum mit etwa fünf Ebenen. Du
  kannst das selbst sehen: Synthetisiere `alu.vhdl` in Vivado vor und nach der Änderung
  und vergleiche die Zahl der LUTs.
- **Geschwindigkeit:** arves führt jeden Befehl in einem Taktzyklus aus, also bestimmt der
  langsamste Befehl den Takt für alle. Ist der Addiererbaum langsamer als die bisherigen
  ALU-Operationen, sinkt die maximale Frequenz der ganzen CPU. In einem Core mit Pipeline
  würdest du popc stattdessen einen zusätzlichen Takt geben.
- **Software:** Dein Programm läuft jetzt nur noch auf CPUs, die `popc` haben. Auf jeder
  anderen RISC-V-CPU scheitert es wie in Schritt 4.

## Schritt 9 · Der offizielle Zwilling: `cpop`

RISC-V hat einen Standardbefehl für genau diese Aufgabe: `cpop` aus der
Bitmanipulations-Erweiterung **Zbb**. Vergleiche, was GCC aus seiner portablen
eingebauten Funktion `__builtin_popcount` macht
([`fw/builtin.c`](../../examples/c2-custom-instruction/fw/builtin.c)), zuerst für reines RV32I:

```bash
riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -O1 -S -o - fw/builtin.c
```

```text
count_bits:
	addi	sp,sp,-16
	sw	ra,12(sp)
	call	__popcountsi2
	lw	ra,12(sp)
	addi	sp,sp,16
	jr	ra
```

Ein Aufruf einer Hilfsfunktion aus der Bibliothek, wie `__mulsi3` in C1. Jetzt sag GCC,
dass die CPU Zbb hat:

```bash
riscv64-unknown-elf-gcc -march=rv32i_zbb -mabi=ilp32 -O1 -S -o - fw/builtin.c
```

```text
count_bits:
	cpop	a0,a0
	ret
```

Ein Befehl, vom Compiler selbst gewählt, ohne Inline-Assembler. Das ist der Unterschied
zwischen einem **eigenen** und einem **Standardbefehl**:

| | eigener (`popc`, custom-0) | Standard (`cpop`, Zbb) |
|---|---|---|
| Kodierung | wählst du selbst | von der Spezifikation festgelegt |
| Toolchain-Unterstützung | `.insn` im Inline-Assembler, von Hand | GCC nutzt ihn selbst mit `-march=…_zbb` |
| Portabilität des Codes | nur deine CPU | jede RISC-V-CPU mit Zbb |
| Gut für | Operationen, die niemand standardisiert: dein Algorithmus, dein Beschleuniger | häufige Operationen |

Zwischen diesen beiden Extremen gibt es weitere Stufen der Toolchain-Unterstützung. Du
kannst einen Mnemonic in die RISC-V-Opcode-Tabelle von binutils eintragen, damit du
`popc a5, a5` schreiben kannst und objdump ihn beim Namen nennt. Du kannst GCC auch eine
eingebaute Funktion oder ein Befehlsmuster dafür beibringen. Beides bedeutet, eine eigene
Toolchain zu bauen. Hier hat `.insn` genügt.

Hättest du statt einer eigenen Kodierung die von `cpop` umgesetzt (Opcode OP-IMM
`0010011`, funct3 `001`, obere 12 Bits `0x602`), bekämst du die Unterstützung von GCC
geschenkt. Wo es eine Standardkodierung gibt, ist sie meist das bessere Geschäft.

## Herausforderung · Ein zweiter Befehl, allein

Füg `bswap rd, rs1` hinzu: Er dreht die Byte-Reihenfolge eines Worts um (der Wechsel
zwischen Little- und Big-Endian aus C1, Schritt 3). Kodierung: custom-0, **funct3 = 001**,
funct7 = 0. Das Testprogramm [`fw/bswap.c`](../../examples/c2-custom-instruction/fw/bswap.c)
mischt die gedrehten Wörter in eine Prüfsumme; der erwartete Wert ist 1080588971.

**Zuerst vorhersagen:** Was gibt das aus, wenn deine popc-Änderungen drin sind, für bswap
aber noch nichts? Dann führ es aus:

```bash
make run PROG=fw/bswap.c EXPECT=1080588971
```

Wenn du herausgefunden hast, warum das Ergebnis so ist, setz bswap um, bis PASS kommt. Die
Software-Version (`HW=0`) zeigt die Taktzahl, die du schlagen sollst: 1613.

<details>
<summary>Warum das Ergebnis 0 ist, bevor du bswap hinzufügst</summary>

Decoder und Kern behandeln jetzt jeden custom-0-Befehl im R-Format, also wird das Wort
richtig dekodiert und sein ALU-Ergebnis nach `rd` geschrieben. Aber die ALU hat keinen
Fall für funct3 = 001, also nimmt sie `when others` und liefert 0. Jedes bswap liefert 0,
und die Prüfsumme bleibt 0. Das ist besser als in Schritt 4: falsch, aber vorhersagbar.
</details>

<details>
<summary>Lösung</summary>

Nur die ALU ändert sich, weil Dekodieren und Zurückschreiben für ganz custom-0 schon
vorhanden sind. Eine Konstante:

```vhdl
  constant byte_swap_custom_type         : std_logic_vector(16 downto 0) := "0000000" & "001" & "0001011";
```

und ein Fall:

```vhdl
      -- BSWAP: reverse the byte order of a. Only wires, no logic.
      when byte_swap_custom_type =>

        result <= a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
```

Ergebnis: PASS, a0 = 1080588971, in 1098 Takten. In Hardware braucht bswap keine eigene
Logik: nur Leitungen, plus einen weiteren Eingang am Ergebnis-Multiplexer der ALU. In
Software braucht GCC dafür neun Befehle pro Wort (Shifts, Ands und Ors, `0x68`–`0x88` in
`make dis PROG=fw/bswap.c HW=0`).
</details>

## Was du erreicht hast

- Du hast eine Befehlskodierung entworfen und gesehen, dass sie der einzige Vertrag
  zwischen Hardware und Software ist.
- Du hast einen neuen Befehl mit `.insn` aus C aufgerufen, ohne GCC oder binutils zu ändern.
- Du hast gesehen, wie eine unveränderte CPU einen unbekannten Befehl still und falsch ausführt.
- Du hast den Befehl in Decoder, ALU und Kern umgesetzt, einen Regressionstest gemacht und
  beim Zählen eine 14-fache Beschleunigung gemessen.
- Du hast einen eigenen Befehl mit einem Standardbefehl verglichen und gesehen, was
  Compiler-Unterstützung wert ist.

## Prüfe dein Verständnis

<details>
<summary>1. Warum musstest du drei Dateien ändern, für die Herausforderung aber nur eine?</summary>

Ein Befehl braucht Dekodierung (welche Felder was bedeuten), Ausführung (die Operation) und
Zurückschreiben (wohin das Ergebnis geht). Für popc war alles drei für custom-0 neu. bswap
benutzt denselben Opcode und dasselbe Format, also waren Dekodierung und Zurückschreiben
schon da; neu war nur die Operation.
</details>

<details>
<summary>2. GCC hat für Eingang und Ausgang von popc beide Male a5 gewählt. Ist das erlaubt?</summary>

Ja. Die Constraints `"=r"` und `"r"` bedeuten „irgendein allgemeines Register“. GCC weiß,
dass `x` nach dem Befehl nicht mehr gebraucht wird, und kann sein Register für das
Ergebnis wiederverwenden. Die Hardware liest `rs1` während des Takts und schreibt `rd` an
der steigenden Flanke, also funktioniert `rd = rs1`, genau wie bei `addi a5, a5, 4`.
</details>

<details>
<summary>3. Was müsstest du ändern, um popc ohne Inline-Assembler aus C aufzurufen?</summary>

GCC selbst: eine eingebaute Funktion oder ein Muster in der Maschinenbeschreibung, das den
Befehl erzeugt, und der Assembler muss seinen Namen kennen. Das ist ein eigener
Toolchain-Build. Oder du setzt die Standardkodierung `cpop` um und benutzt das vorhandene
`__builtin_popcount` mit `-march=rv32i_zbb`.
</details>

<details>
<summary>4. Dein FPGA-Design braucht eine CRC über einen Byte-Strom. Eigener Befehl oder IP-Core am Bus?</summary>

Das hängt von der Datenrate ab und davon, wie die Daten ankommen. Ein eigener Befehl passt
am besten, wenn die CPU die Daten schon in Registern hat und die Operation kurz ist (ein
CRC-Schritt pro Wort). Ein IP-Core mit eigenem Datenpfad (und DMA) ist besser, wenn die
Daten mit hoher Rate von woanders hereinströmen, weil die CPU dann nicht jedes Wort
anfassen muss.
</details>

**Als Nächstes:** [Tutorial C3](c3-neorv32.md): ein vollständiger RISC-V-Mikrocontroller
in VHDL (NEORV32), mit Exceptions und Interrupts, im Vergleich mit den Kapiteln A3 und A4.
Dort löst `popc` eine Exception aus, statt still falsch zu rechnen.

## Quellen

- RISC-V ISA Manuals, Volume I, Kapitel „RV32/64G Instruction Set Listings“: die
  Opcode-Tabelle mit custom-0…3. <https://docs.riscv.org/reference/isa/>
- RISC-V-Erweiterung „B“ für Bitmanipulation, Zbb, Befehl `cpop`:
  <https://docs.riscv.org/reference/isa/v20260120/unpriv/b-st-ext.html>
- GNU as, RISC-V-Befehlsformate (`.insn r opcode7, funct3, funct7, rd, rs1, rs2`,
  `CUSTOM_0`): <https://sourceware.org/binutils/docs/as/RISC_002dV_002dFormats.html>
- GCC, Extended Asm (Operanden und Constraints):
  <https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html>; einfache Constraints (`r`):
  <https://gcc.gnu.org/onlinedocs/gcc/Simple-Constraints.html>
- GCC, Bit Operation Builtins (`__builtin_popcount`):
  <https://gcc.gnu.org/onlinedocs/gcc/Bit-Operation-Builtins.html>
- GCC Internals, Integer-Bibliotheksroutinen (`__popcountsi2`):
  <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html>
- arves, auf dem hier verwendeten Commit: <https://github.com/ghaiklor/arves/tree/bc5c5b7>

Alle am 2026-12-09 online geprüft; siehe [Quellen](../quellen.md).
