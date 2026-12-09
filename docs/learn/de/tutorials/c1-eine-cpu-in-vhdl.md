# Tutorial C1 · C-Code auf einer CPU ausführen, die in VHDL geschrieben ist

> **Diátaxis-Typ:** Tutorial. Folge den Schritten der Reihe nach; jeder hat ein sichtbares Ergebnis.
> **Zeit:** etwa 45 Minuten.
> **Du brauchst:** dieses Repository unter Linux oder WSL2, dazu GHDL, einen RISC-V-GCC und
> (für einen Schritt) GTKWave. Kein Board, kein Vivado, und das Xen-Lab muss nicht gebaut sein.
> **Vorher lesen:** [A1 · Was eine CPU ist](../erklaerung/a1-was-eine-cpu-ist.md).

In Kapitel A1 war die CPU ein Blockschaltbild. In diesem Tutorial ist sie VHDL, das du
lesen kannst, und du siehst ihr zu, wie sie ein C-Programm ausführt, Taktzyklus für
Taktzyklus. Du wirst

1. **arves** holen, eine kleine RISC-V-CPU in VHDL, und die Blöcke aus dem A1-Bild in
   ihren Quelldateien wiederfinden;
2. ein Programm aus fünf Befehlen in GHDL darauf laufen lassen und den Befehls-Trace lesen;
3. das Programm absichtlich kaputt machen (falsche Byte-Reihenfolge) und sehen, wie eine
   CPU auf Unsinn reagiert;
4. ein **C-Programm mit einem ganz normalen GCC** übersetzen und es im Trace verfolgen:
   Funktionsaufruf, Schleife, Stores ins RAM;
5. einen Befehl in der **Waveform** finden, so wie in deiner eigenen Testbench;
6. an die zwei Grenzen dieser CPU stoßen und sehen, dass die Toolchain sie meldet.

arves ist ein Lern-Core des GitHub-Nutzers *ghaiklor*, MIT-Lizenz. Laut README entstand er
„for fun and education“. Er ist absichtlich einfach: keine Pipeline, jeder Befehl dauert
genau einen Taktzyklus. Das ist die am leichtesten lesbare Art von CPU.

> **Warum RISC-V, und warum keine Arbeit am GCC?** Nios II und das klassische MicroBlaze
> haben eigene Befehlssätze, also mussten Intel und AMD eigene GCC-Portierungen pflegen.
> GCC hat die Nios-II-Portierung in Version 15 entfernt. Beide Hersteller sind auf RISC-V
> umgestiegen (Nios V, MicroBlaze V). Eine CPU, die den RISC-V-Basisbefehlssatz **RV32I**
> umsetzt, kann Code aus dem ganz normalen RISC-V-GCC ausführen, unverändert. Genau das
> machst du hier.

---

## Schritt 0 · Werkzeuge prüfen

In einem Terminal, im Repository-Ordner:

```bash
cd docs/learn/examples/c1-arves
make check
```

Jede Zeile sollte mit `ok` beginnen. Ausgabe auf dem PC, auf dem dieses Tutorial
entstand:

```text
  ok       ghdl
  ok       riscv64-unknown-elf-gcc
  ok       riscv64-unknown-elf-objcopy
  ok       riscv64-unknown-elf-objdump
  ok       git
  ok       od
  ok       gtkwave
  GHDL 6.0.0-dev (b6.0.0.r159.gdadb10f98) [Dunoon edition]
  riscv32-xilinx-elf-gcc.real (GCC) 13.3.0
```

Fehlt etwas: `sudo apt install ghdl gcc-riscv64-unknown-elf gtkwave`.
(Der GCC oben ist der RISC-V-GCC aus AMD Vitis, die Toolchain für MicroBlaze V. Jeder
`riscv64-unknown-elf-gcc` funktioniert; ein „riscv64“-GCC baut auch 32-Bit-Code.)

> Alle Befehle in diesem Tutorial laufen in `docs/learn/examples/c1-arves`. Erzeugte
> Dateien landen in `work/labs/c1/` im Repository, das git ignoriert. `make clean`
> entfernt sie.

## Schritt 1 · Die CPU holen und bekannte Blöcke finden

```bash
make fetch
```

```text
  arves at bc5c5b7 2023-06-21 [registers]: treat x0 as non-writable (#1)
```

Damit liegt arves in `work/labs/c1/arves`, genau auf dem Commit, mit dem dieses Tutorial
getestet wurde. Sieh dir die Design-Dateien an:

```bash
ls ../../../../work/labs/c1/arves/rtl/
```

Jeder Block aus dem [A1-Blockschaltbild](../erklaerung/a1-was-eine-cpu-ist.md) ist eine
Datei (die `*_tb.vhdl`-Dateien sind die Unit-Testbenches des Autors):

| Datei | Block | Zeilen |
|---|---|---|
| `program_counter.vhdl` | der PC: ein 32-Bit-Register, `+4` bei jedem Takt oder mit einem Sprungziel geladen | 45 |
| `rom.vhdl` | Befehlsspeicher, beim Simulationsstart aus der Datei `firmware.hex` gefüllt | 66 |
| `decoder.vhdl` | zerlegt das 32-Bit-Befehlswort in seine Felder | 181 |
| `register_file.vhdl` | 32 Register x0…x31; x0 liest immer 0 | 66 |
| `alu.vhdl` | Addieren, Subtrahieren, And, Or, Xor, Shifts, Vergleiche | 150 |
| `ram.vhdl` | Datenspeicher, byteweise adressiert | 84 |
| `hart.vhdl` | der Kern: verbindet die Blöcke und enthält die Multiplexer | 283 |
| `soc.vhdl` | oberste Ebene: Kern + ROM + RAM | 173 |

![Datenpfad von arves](../../img/de/c1-arves-datapath.drawio.svg)

Öffne `hart.vhdl` und such die Zeile, die festlegt, was ins Zielregister geschrieben wird:

```vhdl
register_file_in_data_write   <= alu_out_result when decoder_out_opcode = alu_i_type else
                                 alu_out_result when decoder_out_opcode = alu_r_type else
                                 data_bus_data_in when decoder_out_opcode = load_type else
                                 ...
```

Das ist der **Write-back-Multiplexer** aus dem Bild: eine schlichte `when … else`-Kette,
genau das, was du für den Lese-Mux einer Registerbank schreiben würdest. Alles in
`hart.vhdl` ist Kombinatorik. Nur drei Dinge haben einen Takt: der PC, der Registersatz
und das Schreiben ins RAM. Ein Befehl läuft also in einer Taktperiode komplett durch, und
an der steigenden Flanke übernehmen alle drei gemeinsam ihre neuen Werte. Das bedeutet
„Eintakt-Design“ (single-cycle).

> **Harvard-Architektur.** ROM und RAM sind getrennte Speicher mit getrennten Bussen, und
> beide beginnen bei Adresse 0. Die CPU holt Befehle aus dem ROM; ihre Loads und Stores
> erreichen nur das RAM. Behalte das im Kopf, es kommt in Schritt 6 wieder.

## Schritt 2 · Das erste Programm ausführen

`fw/addi.S` ist das Beispielprogramm aus dem README von arves, mit zwei zusätzlichen
Zeilen am Ende:

```asm
_start:
        addi    x1, x0,  1000       # x1 = 0    + 1000 = 1000
        addi    x2, x1,  2000       # x2 = 1000 + 2000 = 3000
        addi    x3, x2, -1000       # x3 = 3000 - 1000 = 2000
        addi    x4, x3, -2000       # x4 = 2000 - 2000 = 0
        addi    x5, x4,  1000       # x5 = 0    + 1000 = 1000
        addi    x10, x5, 0          # a0 (= x10) = x5: the testbench checks a0
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
```

**Vorhersage:** Nach wie vielen Taktzyklen erreicht die CPU `j done`?

```bash
make run PROG=fw/addi.S EXPECT=1000
```

Beim ersten Lauf analysiert GHDL zusätzlich das VHDL. Dann gibt die Testbench eine Zeile
pro Taktzyklus aus:

```text
cycle    0  pc=0x00000000  instr=0x3E800093  x1 <= 0x000003E8
cycle    1  pc=0x00000004  instr=0x7D008113  x2 <= 0x00000BB8
cycle    2  pc=0x00000008  instr=0xC1810193  x3 <= 0x000007D0
cycle    3  pc=0x0000000C  instr=0x83018213  x4 <= 0x00000000
cycle    4  pc=0x00000010  instr=0x3E820293  x5 <= 0x000003E8
cycle    5  pc=0x00000014  instr=0x00028513  x10 <= 0x000003E8
cycle    6  pc=0x00000018  instr=0x0000006F
HALT at pc=0x00000018 after 6 cycles (60 ns at 100 MHz). a0 = 1000
  x1 = 0x000003E8 (1000)
  x2 = 0x00000BB8 (3000)
  x3 = 0x000007D0 (2000)
  x5 = 0x000003E8 (1000)
  x10 = 0x000003E8 (1000)
tb_c1.vhdl:123:11:@91ns:(report note): PASS: a0 = 1000
simulation finished @91ns
```

So liest du eine Zeile: Nummer des Takts · PC · das Befehlswort, das das ROM an dieser
Adresse liefert · was an der nächsten steigenden Flanke geschrieben wird (`x1 <= …`). Der
PC wächst pro Takt um 4, weil jeder Befehl 4 Bytes lang ist. Sechs Befehle, sechs Takte:
ein Befehl pro Takt.

Dekodiere das erste Wort von Hand, so wie der Decoder es tut. `0x3E800093` binär,
aufgeteilt in die Felder eines I-Typ-Befehls:

```text
 imm[11:0]      rs1    funct3  rd     opcode
 001111101000   00000  000     00001  0010011
 = 1000         = x0   = ADDI  = x1   = "ALU mit Immediate"
```

Vergleiche das mit dem Zweig `alu_i_type` in `decoder.vhdl`: Er schneidet genau so, mit
`instruction(31 downto 20)`, `instruction(19 downto 15)` und so weiter.

Die Testbench [`tb_c1.vhdl`](../../examples/c1-arves/tb_c1.vhdl) verändert arves nicht.
Sie schaut mit **External Names aus VHDL-2008** ins Design hinein, wie eine Messsonde:

```vhdl
alias pc    is <<signal .tb_c1.uut.hart0.program_counter_out_address : std_logic_vector(31 downto 0)>>;
```

Sie hält an, wenn der Befehl `0x0000006F` ist (`j .`, ein Sprung auf sich selbst, der
übliche Weg, ein Bare-Metal-Programm zu beenden), und vergleicht Register a0 mit
`EXPECT`. Weichen sie ab, endet die Simulation mit einem Fehler und `make` schlägt fehl:
Die Testbench prüft sich selbst.

## Schritt 3 · Kaputt machen: die falsche Byte-Reihenfolge

RISC-V ist **Little-Endian**: Das niederwertigste Byte eines Worts liegt an der
niedrigsten Adresse. Der Befehl `0x3E800093` steht im Speicher als `93 00 80 3E`.
`firmware.hex` enthält diese Bytes eines pro Zeile, in Speicherreihenfolge, und `rom.vhdl`
setzt jeweils vier wieder zusammen:

```vhdl
data <= memory(to_integer(unsigned(address) + 3)) &
        memory(to_integer(unsigned(address) + 2)) &
        memory(to_integer(unsigned(address) + 1)) &
        memory(to_integer(unsigned(address)));
```

Das README von arves zeigt seine Beispiel-`firmware.hex` in der anderen Reihenfolge
(`3e 80 00 93`). **Vorhersage:** Was macht die CPU, wenn du das Programm so lädst?

```bash
make run PROG=fw/addi.S EXPECT=1000 BYTE_ORDER=be MAX_CYCLES=10
```

```text
cycle    0  pc=0x00000000  instr=0x9300803E
cycle    1  pc=0x00000004  instr=0x1381007D
cycle    2  pc=0x00000008  instr=0x930181C1
cycle    3  pc=0x0000000C  instr=0x13820183  x3 <= 0x00000000
cycle    4  pc=0x00000010  instr=0x9302823E  x3 <= 0x00000000
cycle    5  pc=0x00000014  instr=0x13850200  x3 <= 0x00000000
cycle    6  pc=0x00000018  instr=0x6F000000  x3 <= 0x00000000
cycle    7  pc=0x0000001C  instr=0x00000000  x3 <= 0x00000000
cycle    8  pc=0x00000020  instr=0x00000000  x3 <= 0x00000000
cycle    9  pc=0x00000024  instr=0x00000000  x3 <= 0x00000000
tb_c1.vhdl:133:5:@121ns:(report failure): FAIL: no 'j .' reached within 10 cycles
ghdl:error: report failed
```

Die CPU weiß nicht, dass die Bytes falsch sind. Sie holt, was da ist, und dekodiert es:

- `0x9300803E`: Die unteren 7 Bits (der Opcode) sind `0111110`. Das ist kein
  RV32I-Opcode, also passiert nichts.
- `0x13820183`: Der Opcode ist `0000011`, ein **Load**. Zufällig ist dieses Wort ein
  gültiger Befehl: „lade aus dem RAM nach x3“. Das RAM ist leer, also wird x3 zu 0.
- Ab Takt 4 hat jedes Wort wieder einen unbekannten Opcode, aber „x3 <= 0“ wiederholt
  sich. Sieh ans Ende von `decoder.vhdl`: Für einen unbekannten Opcode steht dort
  `when others => null;`, seine Ausgänge **behalten also ihren letzten Wert**, wie ein
  Latch. Der Decoder sagt immer noch „lade nach x3“.
- Das `j .` kommt mit vertauschten Bytes an (`0x6F000000`), also hält das Programm nie an.
  Der PC läuft weiter ins leere ROM.

Eine echte CPU würde hier eine *Illegal-Instruction*-Exception auslösen (Kapitel
[A4](../erklaerung/a4-privilegstufen-und-exceptions.md)). arves hat keine Exceptions. Und
RISC-V definiert das Wort aus lauter Nullen absichtlich als ungültig, damit man das
Hineinlaufen in leeren Speicher erkennen kann.

## Schritt 4 · Ein C-Programm ausführen

Jetzt das Eigentliche: C, übersetzt mit dem normalen RISC-V-GCC. `fw/prog.c`:

```c
#define N 11

int fib[N];                         /* .bss: placed in the data RAM, zero after reset */

static int __attribute__((noinline)) sum(const int *a, int n)
{
    int s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

int main(void)
{
    fib[0] = 0;
    fib[1] = 1;
    for (int i = 2; i < N; i++)
        fib[i] = fib[i - 1] + fib[i - 2];
    return sum(fib, N);             /* 0+1+1+2+3+5+8+13+21+34+55 = 143 */
}
```

Bevor `main` laufen kann, braucht C zwei Dinge: einen Stack und jemanden, der `main`
aufruft. Das ist `fw/start.S`, drei Befehle ab Adresse 0, wo der PC nach dem Reset
beginnt:

```asm
_start:
        li      sp, 0xF000          # stack grows down from 0xF000 in the data RAM
        call    main                # result comes back in a0 (x10)
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
```

Und der Linker muss die Adresskarte kennen. Das ist `fw/arves.ld`: Code ins ROM ab
Adresse 0, Variablen und Stack ins RAM ab `0x8000`.

![Vom C-Quelltext zur Simulation](../../img/de/c1-firmware-flow.drawio.svg)

Übersetze es und sieh dir an, was GCC daraus gemacht hat:

```bash
make dis
```

```text
00000000 <_start>:
   0:	0000f137          	lui	sp,0xf
   4:	038000ef          	jal	3c <main>

00000008 <done>:
   8:	0000006f          	j	8 <done>

0000000c <sum>:
   c:	02b05463          	blez	a1,34 <sum+0x28>
  ...
  20:	0007a703          	lw	a4,0(a5)
  24:	00e50533          	add	a0,a0,a4
  28:	00478793          	addi	a5,a5,4
  2c:	fed79ae3          	bne	a5,a3,20 <sum+0x14>
  30:	00008067          	ret

0000003c <main>:
  3c:	ff010113          	addi	sp,sp,-16 # eff0 <fib+0x6ff0>
  40:	00112623          	sw	ra,12(sp)
  ...
```

Die Compiler-Optionen stehen im Makefile: `-march=rv32i -mabi=ilp32` (nur die
Basisbefehle, 32-Bit-`int` und -Zeiger), `-nostdlib` (keine C-Bibliothek: Es gibt kein
Betriebssystem und kein Ausgabegerät). **Vorhersage:** Wie viele Takte braucht das
Programm?

```bash
make run
```

Der Trace ist 122 Zeilen lang. Die wichtigen Stellen:

```text
cycle    0  pc=0x00000000  instr=0x0000F137  x2 <= 0x0000F000
cycle    1  pc=0x00000004  instr=0x038000EF  x1 <= 0x00000008
cycle    2  pc=0x0000003C  instr=0xFF010113  x2 <= 0x0000EFF0
cycle    3  pc=0x00000040  instr=0x00112623  MEM[0x0000EFFC] <= 0x00000008
cycle    4  pc=0x00000044  instr=0x000087B7  x15 <= 0x00008000
cycle    5  pc=0x00000048  instr=0x00078713  x14 <= 0x00008000
cycle    6  pc=0x0000004C  instr=0x00072023  MEM[0x00008000] <= 0x00000000
cycle    7  pc=0x00000050  instr=0x00100693  x13 <= 0x00000001
cycle    8  pc=0x00000054  instr=0x00D72223  MEM[0x00008004] <= 0x00000001
...
cycle   14  pc=0x0000006C  instr=0x00E7A423  MEM[0x00008008] <= 0x00000001
cycle   15  pc=0x00000070  instr=0x00478793  x15 <= 0x00008004
cycle   16  pc=0x00000074  instr=0xFEC796E3
cycle   17  pc=0x00000060  instr=0x0047A703  x14 <= 0x00000001
...
cycle   62  pc=0x0000006C  instr=0x00E7A423  MEM[0x00008028] <= 0x00000037
...
cycle   68  pc=0x00000084  instr=0xF89FF0EF  x1 <= 0x00000088
cycle   69  pc=0x0000000C  instr=0x02B05463
...
cycle  115  pc=0x00000024  instr=0x00E50533  x10 <= 0x0000008F
...
cycle  118  pc=0x00000030  instr=0x00008067
cycle  119  pc=0x00000088  instr=0x00C12083  x1 <= 0x00000008
cycle  120  pc=0x0000008C  instr=0x01010113  x2 <= 0x0000F000
cycle  121  pc=0x00000090  instr=0x00008067
cycle  122  pc=0x00000008  instr=0x0000006F
HALT at pc=0x00000008 after 122 cycles (1220 ns at 100 MHz). a0 = 143
...
tb_c1.vhdl:123:11:@1251ns:(report note): PASS: a0 = 143
```

Verfolge das C-Programm in der Hardware:

| Takt | Was passiert | In C |
|---|---|---|
| 0 | `sp` (x2) = `0xF000` | Start-Code: der Stack |
| 1 | `jal main`: Der PC springt auf `0x3C`, und die **Rücksprungadresse** 8 kommt nach `ra` (x1) | `call main` |
| 2–3 | `sp` wandert 16 Bytes nach unten, `ra` wird **auf dem Stack** im RAM bei `0xEFFC` gespeichert | Stack-Frame von `main` |
| 6, 8 | `fib[0]` und `fib[1]` werden bei `0x8000` und `0x8004` gespeichert | `fib[0] = 0; fib[1] = 1;` |
| 16, 22, … | `bne` bei `0x74`: Der PC der nächsten Zeile ist `0x60` statt `0x78`. Der Sprung wurde genommen. | die `for`-Schleife läuft noch einmal |
| 62 | `0x37` = 55 wird bei `0x8028` gespeichert | `fib[10]` |
| 68 | `jal sum`, Rücksprungadresse `0x88` in `ra` | `sum(fib, N)` |
| 115 | a0 = `0x8F` = 143 | das letzte `s += a[i]` |
| 118 | `ret` (= `jalr x0, 0(ra)`): zurück nach `0x88` | `return s;` |
| 119 | `ra` wird **vom Stack zurückgeladen**: 8 | `main` kehrt zurück … |
| 121 | `ret` → PC = 8, in das `j .` | … in den Start-Code |

Ein C-Funktionsaufruf ist in der Hardware also nichts Besonderes. Er ist ein Sprung, der
zusätzlich den alten PC + 4 in ein Register schreibt (`jal`), und ein Rücksprung ist ein
Sprung an die Adresse in diesem Register (`jalr`). Der Stack ist einfach RAM, das das
Programm mit `sp` verwaltet.

## Schritt 5 · Einen Befehl in der Waveform finden

```bash
make wave
gtkwave ../../../../work/labs/c1/wave.ghw
```

Die Datei enthält 18 Signale, aufgelistet in
[`wave.opt`](../../examples/c1-arves/wave.opt). Öffne in GTKWave links im Baum `tb_c1` →
`uut` → `hart0`, wähle die Signale aus und klick auf **Append**. Gute für den Anfang:
`program_counter_out_address`, `instruction_bus_data`, `decoder_out_opcode`,
`alu_out_result`, `data_bus_write_enable`, `data_bus_address`, `data_bus_data_out`. Dazu
`clk` und `reset` aus `tb_c1`.

**Finde:** den Store `sw ra,12(sp)` aus Takt 3.

- Der Reset geht bei 30 ns auf 0. Befehl *n* aus dem Trace liegt von 25 + 10·n ns bis zur
  steigenden Taktflanke bei 35 + 10·n ns auf den Bussen; an dieser Flanke wird er wirksam.
- Schau also zwischen **55 und 65 ns**: `program_counter_out_address` ist `00000040`,
  `instruction_bus_data` ist `00112623`, `data_bus_write_enable` ist `1`,
  `data_bus_address` ist `0000EFFC` (die ALU hat sp + 12 berechnet) und
  `data_bus_data_out` ist `00000008` (der Wert von `ra`).
- Bei 65 ns, der steigenden Flanke, übernimmt das RAM den Wert, und der PC geht weiter.

Jetzt hast du eine CPU so gesehen wie deine eigenen Designs: als Signale über der Zeit.

## Schritt 6 · An die Grenzen dieser CPU stoßen

Zwei kleine Programme, die ein normaler C-Compiler annimmt, die aber nicht zu arves passen.

**Eine Konstantentabelle.** [`fw/limit-const.c`](../../examples/c1-arves/fw/limit-const.c)
nimmt die beiden Startwerte aus `const int seed[2] = {0, 1};`.

```bash
make firmware PROG=fw/limit-const.c
```

```text
…/riscv32-xilinx-elf-ld.real: constants in ROM: the core cannot load them
collect2.real: error: ld returned 1 exit status
```

Der Linker gibt zuerst seinen eigenen Pfad aus; auf deinem PC ist der anders (mit dem
Ubuntu-Paket endet er auf `riscv64-unknown-elf-ld`). Die Meldung danach kommt vom Lab.

GCC legt Konstanten in die Section `.rodata`, und das Linker-Skript legt sie ins ROM,
neben den Code. Auf arves erreichen Loads aber nur das RAM, die CPU könnte sie also nie
lesen. Das Linker-Skript prüft das (`ASSERT(SIZEOF(.rodata) == 0, …)` in
[`arves.ld`](../../examples/c1-arves/fw/arves.ld)), also scheitert schon der Build,
statt dass das Programm später ein falsches Ergebnis liefert. Ein echtes System löst das
mit einem gemeinsamen Speicher (von Neumann) oder mit Start-Code, der die Konstanten ins
RAM kopiert.

**Eine Multiplikation.** [`fw/limit-mul.c`](../../examples/c1-arves/fw/limit-mul.c)
berechnet `a * b`.

```bash
make firmware PROG=fw/limit-mul.c
```

```text
limit-mul.c:(.text+0x20): undefined reference to `__mulsi3'
```

RV32I hat keinen Multiplikationsbefehl. Der gehört zur separaten Erweiterung „M“. GCC macht
aus `a * b` deshalb einen Aufruf der Hilfsfunktion `__mulsi3` aus seiner Hilfsbibliothek
`libgcc`, die mit Shifts und Additionen multipliziert. Wir linken ohne jede Bibliothek,
also findet der Linker sie nicht.

Das ist der Hardware/Software-Kompromiss in seiner kleinsten Form: **Was die Hardware
weglässt, muss die Toolchain in Software nachbauen.** Baust du einen Multiplizierer in
ALU und Decoder ein, kannst du mit `-march=rv32im` übersetzen, und GCC benutzt direkt den
Befehl `mul`. Das ist die Idee hinter dem nächsten Tutorial.

## Was du erreicht hast

- Du hast eine komplette CPU in etwa 1.000 Zeilen VHDL gelesen und jeden Block aus dem
  A1-Bild darin gefunden.
- Du hast Maschinencode darauf in GHDL ausgeführt und ein Befehlswort von Hand dekodiert.
- Du hast gesehen, was eine CPU mit falschen Eingaben macht: Sie dekodiert sie trotzdem.
- Du hast C mit einem normalen GCC übersetzt, einen Funktionsaufruf, eine Schleife und den
  Stack durch die Hardware verfolgt und das Ergebnis mit einer selbstprüfenden Testbench
  kontrolliert.
- Du hast einen Befehl als Signale in einer Waveform gefunden.
- Du hast gesehen, wie eine fehlende Hardware-Funktion zu einem Toolchain-Fehler wird.

## Prüfe dein Verständnis

<details>
<summary>1. Das Programm brauchte 122 Takte bei 100 MHz. Warum könnte arves nicht einfach mit 1 GHz laufen?</summary>

In einer Eintakt-CPU muss der ganze Pfad, ROM lesen → Decoder → Registersatz → ALU → RAM
→ Write-back-Mux → Eingang des Registersatzes, innerhalb einer Taktperiode einschwingen.
Dieser lange kombinatorische Pfad bestimmt die maximale Taktfrequenz. CPUs mit Pipeline
teilen den Pfad mit Registern in Stufen: höherer Takt, dafür aufwendigere Steuerung (das
README von arves schließt das absichtlich aus).
</details>

<details>
<summary>2. In Takt 1 schreibt `jal main` den Wert 8 nach x1. Woher kommt die 8?</summary>

`jal` steht an Adresse 4. Es schreibt PC + 4 = 8, die Adresse des nächsten Befehls, nach
`rd` (hier x1 = `ra`). In `hart.vhdl` ist das die Zeile
`std_logic_vector(signed(program_counter_out_address) + 4) when decoder_out_opcode = jump_and_link_type`
im Write-back-Mux.
</details>

<details>
<summary>3. Warum setzt `fw/start.S` den `sp`, bevor es `main` aufruft, und warum auf 0xF000?</summary>

C-Code benutzt den Stack für Rücksprungadressen (`sw ra,12(sp)` in Takt 3) und lokale
Variablen und erwartet, dass `sp` auf gültiges RAM zeigt. Der Stack wächst nach unten.
0xF000 liegt nahe am oberen Ende des RAMs, das das Linker-Skript angibt (0x8000–0xFFFF),
und weit weg von `fib[]` bei 0x8000.
</details>

<details>
<summary>4. Du willst, dass arves in Hardware multipliziert. Was änderst du?</summary>

Im VHDL: Der Decoder reicht `funct7` schon durch; die ALU braucht einen neuen Fall für
`funct7 = "0000001"` mit Opcode `0110011` (das `mul` der M-Erweiterung), der das Produkt
berechnet. In der Toolchain: mit `-march=rv32im` übersetzen. GCC erzeugt dann `mul`, statt
`__mulsi3` aufzurufen. Am GCC selbst ist nichts zu ändern, weil RV32IM eine
Standardvariante von RISC-V ist.
</details>

## Was arves weglässt

Damit du weißt, wo die Vereinfachungen sind, wenn du arves mit einem echten Core vergleichst:

- Byte- und Halbwort-Loads (`lb`, `lh`) werden nicht vorzeichenerweitert.
- Kein `fence`, `ecall`, `ebreak`, keine CSRs, keine Exceptions oder Interrupts.
  Unbekannte Befehle werden stillschweigend ignoriert (Schritt 3).
- Das ROM wird byteweise adressiert, aber 32 Bit auf einmal gelesen, aus einer
  Simulationsdatei. So, wie es ist, ist es nicht für die Synthese gedacht.
- Das RAM benutzt die volle 32-Bit-Adresse als Array-Index. Zwischen zwei Befehlen kann
  die Adresse für einige Delta-Zyklen kurz ein übrig gebliebenes ALU-Ergebnis sein, und
  GHDL hält mit „overflow detected“ an. Das Lab nimmt deshalb eine Kopie von `ram.vhdl`,
  die nur die unteren 16 Adressbits dekodiert, wie es echte Hardware für 64 KiB Speicher tun würde.

Ein vollständiger, gut dokumentierter RISC-V-Core in VHDL mit all dem ist **NEORV32**
(siehe Quellen). Er ist der natürliche nächste Schritt nach arves.

**Als Nächstes:** [Tutorial C2](c2-ein-eigener-befehl.md): der CPU einen eigenen Befehl hinzufügen und ihn aus C benutzen.

## Quellen

- arves, auf dem hier verwendeten Commit: <https://github.com/ghaiklor/arves/tree/bc5c5b7>
- RISC-V ISA Manuals, Volume I: Unprivileged Architecture, Kapitel „RV32I Base Integer
  Instruction Set“: <https://docs.riscv.org/reference/isa/>
- GHDL: Aufruf von GHDL (`--std`, `-fsynopsys`, `--workdir`):
  <https://ghdl.github.io/ghdl/using/InvokingGHDL.html>; Simulationsoptionen (`--wave`,
  `--read-wave-opt`): <https://ghdl.github.io/ghdl/using/Simulation.html>
- GTKWave-Dokumentation (liest GHW-Dateien): <https://gtkwave.github.io/gtkwave/>
- GCC, RISC-V-Optionen (`-march`, `-mabi`): <https://gcc.gnu.org/onlinedocs/gcc/RISC-V-Options.html>
- GCC Internals, Integer-Bibliotheksroutinen (`__mulsi3`):
  <https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html>
- GNU ld: `MEMORY` <https://sourceware.org/binutils/docs/ld/MEMORY.html>, `ASSERT`
  <https://sourceware.org/binutils/docs/ld/Miscellaneous-Commands.html>
- Harris & Harris, *Digital Design and Computer Architecture, RISC-V Edition*: Eintakt-,
  Mehrtakt- und Pipeline-RISC-V in SystemVerilog und VHDL.
  <https://pages.hmc.edu/harris/ddca/ddcarv.html>
- NEORV32, ein vollständiger RISC-V-Mikrocontroller in VHDL: <https://github.com/stnolting/neorv32>

Alle am 2026-12-09 online geprüft; siehe [Quellen](../quellen.md).
