#!/usr/bin/env python3
"""Generate the learning-path diagrams as draw.io files, in English and German,
and export them to SVG with the draw.io desktop CLI (diagram XML embedded, so
every exported SVG can be opened and edited in draw.io).

    python3 docs/learn/tools/diagrams.py            # all diagrams
    python3 docs/learn/tools/diagrams.py a2-address-map

Each diagram is defined once; every label carries its English and German text.
Output: docs/learn/img/en/<name>.drawio.svg and docs/learn/img/de/<name>.drawio.svg
Needs draw.io Desktop (set DRAWIO=/path/to/drawio if it is not found).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"

# ---- colours: one meaning per colour, used the same way in every diagram ----------
BASE = "rounded=1;whiteSpace=wrap;html=1;arcSize=8;fontSize=13;"
CPU = BASE + "fillColor=#dae8fc;strokeColor=#6c8ebf;"        # processor
MEM = BASE + "fillColor=#d5e8d4;strokeColor=#82b366;"        # memory
PER = BASE + "fillColor=#ffe6cc;strokeColor=#d79b00;"        # peripherals (IP cores)
XEN = BASE + "fillColor=#e1d5e7;strokeColor=#9673a6;"        # Xen / hypervisor
SW = BASE + "fillColor=#f5f5f5;strokeColor=#666666;"         # generic software
RED = BASE + "fillColor=#f8cecc;strokeColor=#b85450;"        # faults, removed things
FW = BASE + "fillColor=#fff2cc;strokeColor=#d6b656;"         # firmware / boot
NOTE = ("shape=note;whiteSpace=wrap;html=1;size=14;align=left;verticalAlign=top;"
        "spacingLeft=8;spacingTop=4;fontSize=12;fillColor=#fff2cc;strokeColor=#d6b656;")
CODE = ("rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=8;"
        "spacingTop=4;fontFamily=Courier New;fontSize=12;fillColor=#1e1e1e;fontColor=#e6e6e6;strokeColor=#444444;")
GROUP = ("rounded=1;whiteSpace=wrap;html=1;arcSize=3;verticalAlign=top;align=left;spacingLeft=10;"
         "spacingTop=4;fontStyle=1;fontSize=14;dashed=1;fillColor=none;strokeColor=#666666;")
TITLE = "text;html=1;align=left;verticalAlign=middle;fontSize=18;fontStyle=1;whiteSpace=wrap;"
TEXT = "text;html=1;align=left;verticalAlign=top;fontSize=12;whiteSpace=wrap;"
BAND = "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=middle;spacingLeft=10;fontSize=14;fontStyle=1;"
EDGE = "endArrow=block;endFill=1;html=1;rounded=0;strokeWidth=2;fontSize=12;labelBackgroundColor=#ffffff;"
ORTHO = EDGE + "edgeStyle=orthogonalEdgeStyle;"
FLOW = "flowAnimation=1;"  # draw.io's animated (moving dashes) connector


class Diagram:
    def __init__(self, name: str):
        self.name = name
        self.cells: list[tuple] = []
        self._n = 0

    def _id(self) -> str:
        self._n += 1
        return f"c{self._n}"

    def box(self, en, de, x, y, w, h, style=SW, cid=None):
        cid = cid or self._id()
        self.cells.append(("v", cid, en, de, style, (x, y, w, h)))
        return cid

    def edge(self, src, dst, en="", de="", style=EDGE, points=()):
        cid = self._id()
        self.cells.append(("e", cid, en, de, style, (src, dst, points)))
        return cid

    def line(self, x1, y1, x2, y2, en="", de="", style=EDGE):
        """An edge between two free points (no shapes attached)."""
        cid = self._id()
        self.cells.append(("p", cid, en, de, style, (x1, y1, x2, y2)))
        return cid

    def xml(self, lang: str) -> str:
        out = ['<mxGraphModel adaptiveColors="auto"><root><mxCell id="0"/><mxCell id="1" parent="0"/>']
        for kind, cid, en, de, style, geo in self.cells:
            text = en if lang == "en" else (de if de is not None else en)
            text = re.sub(r"  +", lambda m: "&nbsp;" * len(m.group(0)), text)
            label = quoteattr(text)
            st = quoteattr(style)
            if kind == "v":
                x, y, w, h = geo
                out.append(f'<mxCell id="{cid}" value={label} style={st} vertex="1" parent="1">'
                           f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            elif kind == "e":
                src, dst, points = geo
                pts = ""
                if points:
                    pts = "<Array as=\"points\">" + "".join(
                        f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
                out.append(f'<mxCell id="{cid}" value={label} style={st} edge="1" parent="1" '
                           f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry">{pts}'
                           f'</mxGeometry></mxCell>')
            else:
                x1, y1, x2, y2 = geo
                out.append(f'<mxCell id="{cid}" value={label} style={st} edge="1" parent="1">'
                           f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
                           f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')
        out.append("</root></mxGraphModel>")
        return "".join(out)


DIAGRAMS: dict[str, Diagram] = {}


def diagram(fn):
    d = Diagram(fn.__name__.replace("_", "-"))
    fn(d)
    DIAGRAMS[d.name] = d
    return fn


# =====================================================================================
# A1 — what a CPU is
# =====================================================================================
@diagram
def a1_cpu_block(d: Diagram):
    d.box("A CPU is a big state machine that reads its next step from memory",
          "Eine CPU ist ein großer Zustandsautomat, der seinen nächsten Schritt aus dem Speicher liest",
          20, 10, 900, 36, TITLE)
    d.box("CPU core (one of the 4 Cortex-A76 cores in the lab)",
          "CPU-Kern (einer der 4 Cortex-A76-Kerne im Lab)", 20, 60, 540, 380, GROUP)
    pc = d.box("① <b>PC</b> – program counter<br><font face='Courier New'>0x4000_0008</font><br><i>address of the next instruction</i>",
               "① <b>PC</b> – Programmzähler<br><font face='Courier New'>0x4000_0008</font><br><i>Adresse des nächsten Befehls</i>",
               40, 100, 200, 80, CPU)
    dec = d.box("② <b>Instruction decoder<br>+ control FSM</b><br><i>like the control FSM in your IP,<br>but the 'program' is data in RAM</i>",
                "② <b>Befehlsdecoder + Steuer-FSM</b><br><i>wie die Steuer-FSM in deinem IP,<br>aber das Programm liegt als Daten im RAM</i>",
                280, 100, 260, 90, CPU)
    rf = d.box("<b>Register file</b><br>x0 … x30 (31 × 64 bit)<br>sp (stack pointer)<br>PSTATE (flags, level)<br><i>≈ a small multi-port RAM<br>inside the core</i>",
               "<b>Registersatz</b><br>x0 … x30 (31 × 64 Bit)<br>sp (Stack-Pointer)<br>PSTATE (Flags, Level)<br><i>≈ ein kleines Multiport-RAM<br>im Kern</i>",
               40, 230, 200, 190, CPU)
    alu = d.box("③ <b>ALU</b><br>add, sub, and, or,<br>shift, compare",
                "③ <b>ALU</b><br>add, sub, and, or,<br>shift, compare", 300, 230, 110, 80, CPU)
    lsu = d.box("③ <b>Load/Store unit</b><br>ldr = read<br>str = write",
                "③ <b>Load/Store</b><br>ldr = lesen<br>str = schreiben", 300, 330, 110, 90, CPU)
    bus = d.box("<b>Bus master</b><br>address<br>data<br>read/write",
                "<b>Bus-Master</b><br>Adresse<br>Daten<br>lesen/schreiben", 440, 230, 100, 190, CPU)
    ic = d.box("<b>Interconnect</b><br>(address decoder)", "<b>Interconnect</b><br>(Adressdecoder)",
               595, 60, 45, 380, PER + "horizontal=0;")
    # address | machine code | assembly, from objdump -d of examples/bare-metal-uart/hello.S
    code = [
        ("0x4000_0000", "5800_0241", "  ", "ldr  x1, =0x09000000"),
        ("0x4000_0004", "1000_00e2", "  ", "adr  x2, msg"),
        ("0x4000_0008", "3840_1443", "1:", "ldrb w3, [x2], #1"),
        ("0x4000_000c", "3400_0063", "  ", "cbz  w3, 2f"),
        ("0x4000_0010", "3900_0023", "  ", "strb w3, [x1]"),
        ("0x4000_0014", "17ff_fffd", "  ", "b    1b"),
        ("0x4000_0018", "d503_207f", "2:", "wfi"),
        ("0x4000_001c", "17ff_ffff", "  ", "b    2b"),
    ]

    def ram_label(title, head, data, note):
        nb = lambda t: t.replace(" ", "&nbsp;")
        lines = [nb(f"{head[0]:<13}{head[1]:<14}{head[2]}")]
        lines += [nb(f"{a}  <font color='#1f4e79'>{h}</font>  <font color='#9673a6'><b>{l}</b></font> {i}")
                  for a, h, l, i in code]
        lines.append("<font color='#82b366'>" + nb("-" * 48) + "</font>")
        lines += [nb(f"{a:<11}  <font color='#1f4e79'>{h:<12}</font>{l:<5}{w}") for a, h, l, w in data]
        sans = "<font face='Helvetica' style='font-size:13px'>"
        return (f"{sans}{title}</font><br>{'<br>'.join(lines)}"
                f"<br><font face='Helvetica'><i>{note}</i></font>")

    ram = d.box(ram_label("<b>RAM</b> (program + data)", ("address", "machine code", "assembly"),
                          [("0x4000_0020", "48 65 6c 6c", "msg:", "'H' 'e' 'l' 'l'"),
                           ("0x4000_0024", "6f 20 66 72", "", "'o' ' ' 'f' 'r'"),
                           ("…", "", "", ""),
                           ("0x4000_0044", "00", "", "'\\0' ends the text"),
                           ("0x4000_0048", "0900_0000", "", "constant for ldr x1")],
                          "Words are stored little-endian: 5800_0241 is the bytes 41 02 00 58."),
                ram_label("<b>RAM</b> (Programm + Daten)", ("Adresse", "Maschinencode", "Assembler"),
                          [("0x4000_0020", "48 65 6c 6c", "msg:", "'H' 'e' 'l' 'l'"),
                           ("0x4000_0024", "6f 20 66 72", "", "'o' ' ' 'f' 'r'"),
                           ("…", "", "", ""),
                           ("0x4000_0044", "00", "", "'\\0' = Ende des Texts"),
                           ("0x4000_0048", "0900_0000", "", "Konstante für ldr x1")],
                          "Wörter liegen little-endian: 5800_0241 sind die Bytes 41 02 00 58."),
                665, 55, 345, 250, MEM + "align=left;verticalAlign=top;spacingLeft=8;spacingTop=4;fontFamily=Courier New;fontSize=11;")
    uart = d.box("<b>UART (PL011)</b> – an IP core<br>register bank at <font face='Courier New'>0x0900_0000</font>",
                 "<b>UART (PL011)</b> – ein IP-Core<br>Registerbank bei <font face='Courier New'>0x0900_0000</font>",
                 665, 350, 345, 70, PER)
    d.edge(pc, dec, "", "", EDGE)
    d.edge(dec, alu, "", "", EDGE + "exitX=0.288;exitY=1;entryX=0.5;entryY=0;")
    d.edge(rf, alu, "", "", EDGE + "startArrow=block;startFill=1;")
    d.edge(lsu, bus, "", "", EDGE)
    d.edge(bus, ic, "", "", EDGE + FLOW + "startArrow=block;startFill=1;")
    d.edge(ic, ram, "", "", EDGE + FLOW + "startArrow=block;startFill=1;exitX=1;exitY=0.34;entryX=0;entryY=0.5;")
    d.edge(ic, uart, "", "", EDGE + FLOW + "exitX=1;exitY=0.855;entryX=0;entryY=0.5;")
    d.box("<b>The loop the CPU repeats forever:</b> ① fetch the instruction at PC from memory → ② decode it → "
          "③ execute it (compute in the ALU, or read/write memory) → PC = PC + 4 (or a jump target) → again.<br>"
          "<b>The idea for an IP designer:</b> your FSM has its behaviour fixed in VHDL. A CPU's FSM is generic: what it does "
          "next is an <i>instruction word</i> it reads from memory. Software is simply the contents of that memory.",
          "<b>Die Schleife, die die CPU endlos wiederholt:</b> ① Befehl an Adresse PC aus dem Speicher holen → ② dekodieren → "
          "③ ausführen (in der ALU rechnen oder Speicher lesen/schreiben) → PC = PC + 4 (oder Sprungziel) → von vorn.<br>"
          "<b>Die Idee für IP-Entwickler:</b> Das Verhalten deiner FSM steht fest im VHDL. Die FSM einer CPU ist generisch: Was sie als Nächstes tut, "
          "steht in einem <i>Befehlswort</i>, das sie aus dem Speicher liest. Software ist einfach der Inhalt dieses Speichers.",
          20, 460, 990, 80, NOTE)


# =====================================================================================
# A2 — address map and memory-mapped I/O
# =====================================================================================
@diagram
def a2_address_map(d: Diagram):
    d.box("The address map of the lab's board (QEMU virt) – what the CPU sees",
          "Die Adresskarte des Lab-Boards (QEMU virt) – was die CPU sieht", 20, 10, 900, 36, TITLE)
    rows = [
        ("0x4000_0000 – 0x1_3FFF_FFFF", "<b>RAM</b> 4 GiB", "<b>RAM</b> 4 GiB", MEM, 80),
        ("0x1000_0000 – 0x3EFE_FFFF", "PCIe window (unused here)", "PCIe-Fenster (hier ungenutzt)", SW, 40),
        ("0x0A00_0000 – 0x0A00_3FFF", "32 × virtio-mmio (virtual disk, network)", "32 × virtio-mmio (virtuelle Disk, Netzwerk)", PER, 40),
        ("0x0903_0000", "PL061 GPIO (removed from the DT in this lab)", "PL061 GPIO (in diesem Lab aus dem DT entfernt)", RED, 30),
        ("0x0902_0000", "fw_cfg (QEMU configuration interface)", "fw_cfg (QEMU-Konfigurationsschnittstelle)", PER, 30),
        ("0x0901_0000", "PL031 real-time clock", "PL031 Echtzeituhr", PER, 30),
        ("0x0900_0000", "<b>PL011 UART</b> (serial console)", "<b>PL011 UART</b> (serielle Konsole)", PER, 30),
        ("0x080A_0000 – 0x08FF_FFFF", "GICv3 redistributors (one per core)", "GICv3-Redistributoren (je Kern einer)", CPU, 34),
        ("0x0800_0000 – 0x0800_FFFF", "GICv3 distributor (interrupt controller)", "GICv3-Distributor (Interrupt-Controller)", CPU, 34),
        ("0x0000_0000 – 0x07FF_FFFF", "Flash 2 × 64 MiB (U-Boot starts here)", "Flash 2 × 64 MiB (hier startet U-Boot)", FW, 50),
    ]
    y = 70
    uart_id = None
    for addr, en, de, style, h in rows:
        d.box(f"<font face='Courier New'>{addr}</font>", None, 20, y, 210, h, TEXT + "align=right;verticalAlign=middle;")
        cid = d.box(en, de, 240, y, 330, h, style + "rounded=0;")
        if "PL011" in en:
            uart_id = cid
        y += h + 4
    d.box("addresses grow ↑<br><i>(not drawn to scale)</i>", "Adressen wachsen ↑<br><i>(nicht maßstäblich)</i>",
          240, y + 4, 330, 36, TEXT + "align=center;")
    zoom = d.box("<b>Zoom: the PL011's register bank</b> (offset from 0x0900_0000)<br><font face='Courier New'>"
                 "0x000  UARTDR    data: write = send byte, read = received byte<br>"
                 "0x018  UARTFR    flags: TX FIFO full, RX FIFO empty, busy<br>"
                 "0x024  UARTIBRD  baud rate divisor, integer part<br>"
                 "0x028  UARTFBRD  baud rate divisor, fraction part<br>"
                 "0x02C  UARTLCR_H line control: 8N1, FIFO enable<br>"
                 "0x030  UARTCR    control: UART enable, TX enable, RX enable<br>"
                 "0x038  UARTIMSC  interrupt mask (which events raise the IRQ)<br>"
                 "0x03C  UARTRIS   raw interrupt status<br>"
                 "0x040  UARTMIS   masked interrupt status (= RIS and IMSC)<br>"
                 "0x044  UARTICR   interrupt clear (write 1 to clear)</font>",
                 "<b>Zoom: die Registerbank des PL011</b> (Offset ab 0x0900_0000)<br><font face='Courier New'>"
                 "0x000  UARTDR    Daten: schreiben = Byte senden, lesen = empfangenes Byte<br>"
                 "0x018  UARTFR    Flags: TX-FIFO voll, RX-FIFO leer, busy<br>"
                 "0x024  UARTIBRD  Baudraten-Teiler, ganzzahliger Teil<br>"
                 "0x028  UARTFBRD  Baudraten-Teiler, Nachkommateil<br>"
                 "0x02C  UARTLCR_H Leitungssteuerung: 8N1, FIFO an<br>"
                 "0x030  UARTCR    Steuerung: UART an, TX an, RX an<br>"
                 "0x038  UARTIMSC  Interrupt-Maske (welche Ereignisse den IRQ auslösen)<br>"
                 "0x03C  UARTRIS   Roh-Interruptstatus<br>"
                 "0x040  UARTMIS   maskierter Interruptstatus (= RIS und IMSC)<br>"
                 "0x044  UARTICR   Interrupt löschen (1 schreiben = löschen)</font>",
                 620, 230, 470, 230, PER + "align=left;spacingLeft=8;rounded=0;fontSize=12;")
    d.edge(uart_id, zoom, "", "", EDGE + "dashed=1;endArrow=none;")
    d.box("<b>Where to see this map yourself</b><br>• <font face='Courier New'>work/out/virt.dts</font> – the board description (device tree)<br>"
          "• <font face='Courier New'>cat /proc/iomem</font> in dom0 – the map as Linux uses it<br>"
          "• the Xen boot log: <font face='Courier New'>(XEN) - MMIO: …</font> lines",
          "<b>Wo du diese Karte selbst siehst</b><br>• <font face='Courier New'>work/out/virt.dts</font> – die Boardbeschreibung (Device Tree)<br>"
          "• <font face='Courier New'>cat /proc/iomem</font> in dom0 – die Karte, wie Linux sie nutzt<br>"
          "• das Xen-Bootlog: Zeilen <font face='Courier New'>(XEN) - MMIO: …</font>",
          620, 70, 470, 120, NOTE)


@diagram
def a2_store_path(d: Diagram):
    d.box("One store instruction becomes one write to your register bank",
          "Ein Store-Befehl wird zu einem Schreibzugriff auf deine Registerbank", 20, 10, 900, 36, TITLE)
    a = d.box("<b>CPU</b> executes<br><font face='Courier New'>strb w3, [x1]</font><br>x1 = 0x0900_0000<br>w3 = 0x48 ('H')",
              "<b>CPU</b> führt aus<br><font face='Courier New'>strb w3, [x1]</font><br>x1 = 0x0900_0000<br>w3 = 0x48 ('H')",
              20, 70, 190, 110, CPU)
    b = d.box("<b>Bus transaction</b><br>address = 0x0900_0000<br>data = 0x48<br>write, 1 byte",
              "<b>Bus-Transaktion</b><br>Adresse = 0x0900_0000<br>Daten = 0x48<br>schreiben, 1 Byte",
              260, 70, 190, 110, SW)
    c = d.box("<b>Interconnect</b><br>compares the upper address bits:<br>0x0900_0xxx → select UART",
              "<b>Interconnect</b><br>vergleicht die oberen Adressbits:<br>0x0900_0xxx → UART auswählen",
              500, 70, 200, 110, PER)
    e = d.box("<b>UART register decode</b><br>offset 0x000 = UARTDR<br>→ push 0x48 into TX FIFO",
              "<b>UART-Registerdecoder</b><br>Offset 0x000 = UARTDR<br>→ 0x48 in den TX-FIFO",
              750, 70, 200, 110, PER)
    f = d.box("<b>Shift register → TX pin</b><br>start bit, 8 data bits, stop bit<br>→ 'H' on your terminal",
              "<b>Schieberegister → TX-Pin</b><br>Startbit, 8 Datenbits, Stoppbit<br>→ 'H' im Terminal",
              1000, 70, 200, 110, PER)
    for s, t in ((a, b), (b, c), (c, e), (e, f)):
        d.edge(s, t, "", "", EDGE + FLOW)
    d.box("<b>Software side</b> (what the programmer writes)", "<b>Softwareseite</b> (was der Programmierer schreibt)",
          20, 210, 560, 24, TEXT + "fontSize=13;")
    d.box("// assembly (docs/learn/examples/bare-metal-uart/hello.S)<br>"
          "ldr   x1, =0x09000000    // x1 = UART base address<br>"
          "strb  w3, [x1]           // write 1 byte to offset 0<br><br>"
          "/* the same in C: a pointer to a fixed address */<br>"
          "#define UARTDR ((volatile uint8_t *)0x09000000)<br>"
          "*UARTDR = 'H';",
          "// Assembler (docs/learn/examples/bare-metal-uart/hello.S)<br>"
          "ldr   x1, =0x09000000    // x1 = UART-Basisadresse<br>"
          "strb  w3, [x1]           // 1 Byte an Offset 0 schreiben<br><br>"
          "/* dasselbe in C: ein Zeiger auf eine feste Adresse */<br>"
          "#define UARTDR ((volatile uint8_t *)0x09000000)<br>"
          "*UARTDR = 'H';",
          20, 238, 560, 140, CODE)
    d.box("<b>Hardware side</b> (what you write in VHDL – simplified APB slave)",
          "<b>Hardwareseite</b> (was du in VHDL schreibst – vereinfachter APB-Slave)",
          620, 210, 580, 24, TEXT + "fontSize=13;")
    d.box("-- PL011 has an AMBA APB slave interface<br>"
          "if rising_edge(pclk) then<br>"
          "&nbsp;&nbsp;tx_fifo_wr &lt;= '0';<br>"
          "&nbsp;&nbsp;if psel = '1' and penable = '1' and pwrite = '1' then<br>"
          "&nbsp;&nbsp;&nbsp;&nbsp;case paddr(11 downto 2) is<br>"
          "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;when \"0000000000\" =&gt;  -- 0x000 UARTDR<br>"
          "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tx_fifo_wr &nbsp;&nbsp;&lt;= '1';<br>"
          "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tx_fifo_data &lt;= pwdata(7 downto 0);<br>"
          "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;when others =&gt; null;",
          None, 620, 238, 580, 140, CODE)
    d.box("Both sides describe the same event. The address is the only contract between them, and the device tree "
          "(chapter A2, section 4) is how software learns it.",
          "Beide Seiten beschreiben dasselbe Ereignis. Die Adresse ist der einzige Vertrag zwischen ihnen, und über den Device Tree "
          "(Kapitel A2, Abschnitt 4) erfährt die Software sie.",
          20, 395, 1180, 40, NOTE)


# =====================================================================================
# A3 — interrupts
# =====================================================================================
@diagram
def a3_interrupt_path(d: Diagram):
    d.box("From your IP's irq output to the code that handles it (Linux directly on the hardware, no Xen)",
          "Vom irq-Ausgang deines IPs bis zum Code, der ihn behandelt (Linux direkt auf der Hardware, ohne Xen)", 20, 10, 1000, 36, TITLE)
    uart = d.box("<b>UART (PL011)</b><br>byte received →<br>UARTRIS.RXRIS = 1<br>UARTIMSC.RXIM = 1<br>→ <b>UARTINTR = '1'</b>",
                 "<b>UART (PL011)</b><br>Byte empfangen →<br>UARTRIS.RXRIS = 1<br>UARTIMSC.RXIM = 1<br>→ <b>UARTINTR = '1'</b>",
                 20, 70, 170, 130, PER)
    gicd = d.box("<b>GIC distributor</b><br>wire SPI 1 → <b>INTID 33</b><br>(SPIs start at 32)<br>enabled? priority?<br>which core?<br>state: <i>pending</i>",
                 "<b>GIC-Distributor</b><br>Leitung SPI 1 → <b>INTID 33</b><br>(SPIs beginnen bei 32)<br>freigegeben? Priorität?<br>welcher Kern?<br>Zustand: <i>pending</i>",
                 250, 70, 180, 130, CPU)
    gicr = d.box("<b>Redistributor +<br>CPU interface</b><br>(one per core)<br>priority mask,<br>signals IRQ to core",
                 "<b>Redistributor +<br>CPU-Interface</b><br>(je Kern eines)<br>Prioritätsmaske,<br>meldet IRQ an Kern",
                 490, 70, 170, 130, CPU)
    core = d.box("<b>CPU core</b><br>finishes current instruction,<br>saves PC + PSTATE,<br>jumps to the <b>vector table</b><br>(address in VBAR_EL1)",
                 "<b>CPU-Kern</b><br>beendet aktuellen Befehl,<br>sichert PC + PSTATE,<br>springt in die <b>Vektortabelle</b><br>(Adresse in VBAR_EL1)",
                 720, 70, 200, 130, CPU)
    d.edge(uart, gicd, "irq wire", "irq-Leitung", EDGE + FLOW)
    d.edge(gicd, gicr, "", "", EDGE + FLOW)
    d.edge(gicr, core, "IRQ", "IRQ", EDGE + FLOW)
    entry = d.box("<b>Kernel IRQ entry</b><br><font face='Courier New'>gic_handle_irq()</font><br>reads ICC_IAR1_EL1 → 33<br>(GIC state: <i>active</i>)<br>finds the handler for 33",
                  "<b>Kernel-IRQ-Einstieg</b><br><font face='Courier New'>gic_handle_irq()</font><br>liest ICC_IAR1_EL1 → 33<br>(GIC-Zustand: <i>active</i>)<br>sucht den Handler für 33",
                  720, 250, 200, 120, SW)
    isr = d.box("<b>Driver handler</b><br><font face='Courier New'>pl011_int()</font><br>reads UARTMIS: why?<br>reads UARTDR: the byte<br>writes UARTICR: clear",
                "<b>Treiber-Handler</b><br><font face='Courier New'>pl011_int()</font><br>liest UARTMIS: warum?<br>liest UARTDR: das Byte<br>schreibt UARTICR: löschen",
                440, 250, 220, 110, SW)
    eoi = d.box("<b>End of interrupt</b><br>write ICC_EOIR1_EL1<br>(GIC state: <i>inactive</i>)<br><font face='Courier New'>eret</font> → back to the<br>interrupted program",
                "<b>Interrupt-Ende</b><br>ICC_EOIR1_EL1 schreiben<br>(GIC-Zustand: <i>inactive</i>)<br><font face='Courier New'>eret</font> → zurück ins<br>unterbrochene Programm",
                180, 250, 200, 110, SW)
    d.edge(core, entry, "", "", EDGE + FLOW)
    d.edge(entry, isr, "", "", EDGE + FLOW)
    d.edge(isr, eoi, "", "", EDGE + FLOW)
    d.edge(isr, uart, "register reads/writes<br>→ UARTINTR = '0'", "Registerzugriffe<br>→ UARTINTR = '0'",
           ORTHO + "dashed=1;exitX=0.5;exitY=1;entryX=0.5;entryY=1;", points=((550, 400), (105, 400)))
    d.box("<b>Check it in the lab (dom0):</b> <font face='Courier New'>cat /proc/interrupts</font> shows "
          "<font face='Courier New'>16: … GICv3 34 Level rtc-pl031</font>. The RTC is SPI 2 in the device tree "
          "(<font face='Courier New'>interrupts = &lt;0x00 0x02 0x04&gt;</font>) → 32 + 2 = INTID 34, level-triggered. "
          "INTID 33 (the UART) is missing in dom0's list: Xen keeps the UART for its own console.",
          "<b>Im Lab prüfen (dom0):</b> <font face='Courier New'>cat /proc/interrupts</font> zeigt "
          "<font face='Courier New'>16: … GICv3 34 Level rtc-pl031</font>. Die RTC ist im Device Tree SPI 2 "
          "(<font face='Courier New'>interrupts = &lt;0x00 0x02 0x04&gt;</font>) → 32 + 2 = INTID 34, pegelgesteuert. "
          "INTID 33 (der UART) fehlt in der Liste von dom0: Xen behält den UART für seine eigene Konsole.",
          20, 430, 900, 70, NOTE)


# =====================================================================================
# A4 — exception levels
# =====================================================================================
@diagram
def a4_exception_levels(d: Diagram):
    d.box("Exception levels: four privilege rings, with the most powerful at the bottom",
          "Exception Levels: vier Privilegstufen, die mächtigste unten", 20, 10, 1000, 36, TITLE)
    d.box("A typical Arm Linux board", "Ein typisches Arm-Linux-Board", 160, 60, 300, 30, TEXT + "fontStyle=1;fontSize=14;align=center;")
    d.box("This lab (Xen)", "Dieses Lab (Xen)", 500, 60, 480, 30, TEXT + "fontStyle=1;fontSize=14;align=center;")
    levels = [
        ("EL0", "user space<br>least privilege", "User Space<br>geringstes Privileg", "#f5f5f5"),
        ("EL1", "OS kernel", "Betriebssystemkern", "#dae8fc"),
        ("EL2", "hypervisor", "Hypervisor", "#e1d5e7"),
        ("EL3", "secure monitor<br>most privilege", "Secure Monitor<br>höchstes Privileg", "#fff2cc"),
    ]
    y = 100
    for el, en, de, col in levels:
        d.box(f"<b>{el}</b><br><span style='font-weight:normal;font-size:11px'>{en}</span>",
              f"<b>{el}</b><br><span style='font-weight:normal;font-size:11px'>{de}</span>",
              20, y, 120, 90, BAND + f"fillColor={col};strokeColor=#999999;")
        y += 100
    # left column
    d.box("apps: shell, ls, your program", "Apps: Shell, ls, dein Programm", 160, 110, 300, 70, SW)
    k = d.box("Linux kernel: drivers, scheduler, memory manager",
              "Linux-Kernel: Treiber, Scheduler, Speicherverwaltung", 160, 210, 300, 70, CPU)
    d.box("unused (or KVM)", "ungenutzt (oder KVM)", 160, 310, 300, 70, SW + "dashed=1;fontColor=#999999;")
    d.box("firmware: TF-A (Trusted Firmware-A), PSCI power control",
          "Firmware: TF-A (Trusted Firmware-A), PSCI-Energiesteuerung", 160, 410, 300, 70, FW)
    # right column
    d.box("dom0 apps: <b>xl</b>, xenstored, shell", "dom0-Apps: <b>xl</b>, xenstored, Shell", 500, 110, 230, 70, SW)
    d.box("domU apps", "domU-Apps", 750, 110, 230, 70, SW)
    d.box("dom0 Linux kernel", "dom0-Linux-Kernel", 500, 210, 230, 70, CPU)
    d.box("domU Linux kernel", "domU-Linux-Kernel", 750, 210, 230, 70, CPU)
    d.box("<b>Xen hypervisor</b> – owns the real CPUs, RAM, GIC and the UART",
          "<b>Xen-Hypervisor</b> – besitzt die echten CPUs, RAM, GIC und den UART", 500, 310, 480, 70, XEN)
    d.box("not emulated here (QEMU virt without secure=on).<br>On Versal: TF-A runs here.",
          "hier nicht emuliert (QEMU virt ohne secure=on).<br>Auf Versal: hier läuft TF-A.", 500, 410, 480, 70,
          FW + "dashed=1;")
    # transitions
    d.line(1010, 180, 1010, 220, "<font face='Courier New'>svc</font> (system call)", "<font face='Courier New'>svc</font> (Systemaufruf)",
           EDGE + "align=left;labelPosition=right;spacingLeft=4;")
    d.line(1010, 280, 1010, 320, "<font face='Courier New'>hvc</font> (hypercall)", "<font face='Courier New'>hvc</font> (Hypercall)",
           EDGE + "align=left;labelPosition=right;spacingLeft=4;")
    d.line(1010, 380, 1010, 420, "<font face='Courier New'>smc</font> (secure monitor call)", "<font face='Courier New'>smc</font> (Secure Monitor Call)",
           EDGE + "align=left;labelPosition=right;spacingLeft=4;")
    d.line(1240, 420, 1240, 180, "<font face='Courier New'>eret</font> (return)", "<font face='Courier New'>eret</font> (Rücksprung)",
           EDGE + "dashed=1;align=left;labelPosition=right;spacingLeft=4;")
    d.box("<b>Rule:</b> code only gets to a more privileged level through an <i>exception</i>: an instruction asking for it "
          "(svc/hvc/smc), an interrupt, or a fault. It returns with <font face='Courier New'>eret</font>. Each level controls what "
          "the levels above it may touch. That is how the hardware itself, not good behaviour, keeps a guest away from Xen's memory.",
          "<b>Regel:</b> Code kommt nur durch eine <i>Exception</i> auf eine privilegiertere Stufe: einen Befehl, der darum bittet "
          "(svc/hvc/smc), einen Interrupt oder einen Fehler. Zurück geht es mit <font face='Courier New'>eret</font>. Jede Stufe legt fest, "
          "was die Stufen über ihr anfassen dürfen. So hält die Hardware selbst, nicht gutes Benehmen, einen Gast von Xens Speicher fern.",
          20, 500, 1000, 70, NOTE)


# =====================================================================================
# A5 — virtual memory, MMU, two stages
# =====================================================================================
@diagram
def a5_translation(d: Diagram):
    d.box("Address translation: every load and store goes through the MMU",
          "Adressübersetzung: Jeder Load und Store läuft durch die MMU", 20, 10, 1000, 36, TITLE)
    d.box("<b>1 · One stage (Linux without Xen)</b>", "<b>1 · Eine Stufe (Linux ohne Xen)</b>", 20, 55, 600, 26, TEXT + "fontSize=14;")
    va = d.box("<b>Virtual address (VA)</b><br>what the program uses<br><font face='Courier New'>0x0000_aaaa_bbbb_c123</font>",
               "<b>Virtuelle Adresse (VA)</b><br>was das Programm benutzt<br><font face='Courier New'>0x0000_aaaa_bbbb_c123</font>",
               20, 90, 210, 80, SW)
    split = d.box("<font face='Courier New'>[ page number | offset ]</font><br>upper bits: which 4 KiB page<br>lower 12 bits: byte in the page (kept)",
                  "<font face='Courier New'>[ Seitennummer | Offset ]</font><br>obere Bits: welche 4-KiB-Seite<br>untere 12 Bits: Byte in der Seite (bleibt)",
                  270, 90, 240, 80, SW)
    mmu = d.box("<b>MMU</b><br>TLB (cache of recent translations)<br>miss → walk the page tables in RAM<br>tables written by the kernel (TTBR0/1_EL1)",
                "<b>MMU</b><br>TLB (Cache der letzten Übersetzungen)<br>Miss → Seitentabellen im RAM durchlaufen<br>Tabellen schreibt der Kernel (TTBR0/1_EL1)",
                550, 80, 260, 100, CPU)
    pa = d.box("<b>Physical address (PA)</b><br>goes out on the bus<br><font face='Courier New'>0x0000_0000_c3a2_1123</font>",
               "<b>Physikalische Adresse (PA)</b><br>geht auf den Bus<br><font face='Courier New'>0x0000_0000_c3a2_1123</font>",
               850, 90, 210, 80, MEM)
    d.edge(va, split, "", "", EDGE)
    d.edge(split, mmu, "", "", EDGE + FLOW)
    d.edge(mmu, pa, "", "", EDGE + FLOW)
    d.box("no mapping or no permission → <b>fault</b> (exception to EL1): e.g. 'Segmentation fault'",
          "keine Abbildung oder keine Berechtigung → <b>Fault</b> (Exception nach EL1): z. B. „Segmentation fault“",
          550, 185, 510, 26, TEXT + "fontColor=#b85450;")

    d.box("<b>2 · Two stages (a guest under Xen)</b>", "<b>2 · Zwei Stufen (ein Gast unter Xen)</b>", 20, 230, 600, 26, TEXT + "fontSize=14;")
    va2 = d.box("<b>VA</b><br>program in the guest", "<b>VA</b><br>Programm im Gast", 20, 270, 150, 70, SW)
    s1 = d.box("<b>Stage 1</b><br>guest kernel's tables<br>(EL1 controls them)", "<b>Stage 1</b><br>Tabellen des Gast-Kernels<br>(EL1 steuert sie)",
               210, 265, 180, 80, CPU)
    ipa = d.box("<b>IPA</b> – intermediate physical address<br>what the guest <i>believes</i> is physical",
                "<b>IPA</b> – Intermediate Physical Address<br>was der Gast für physikalisch <i>hält</i>",
                430, 265, 220, 80, SW)
    s2 = d.box("<b>Stage 2</b><br>Xen's tables, one set per domain<br>(EL2 controls them, VTTBR_EL2)", "<b>Stage 2</b><br>Xens Tabellen, je Domain ein Satz<br>(EL2 steuert sie, VTTBR_EL2)",
               690, 265, 200, 80, XEN)
    pa2 = d.box("<b>PA</b><br>real RAM / device", "<b>PA</b><br>echtes RAM / Gerät", 930, 270, 130, 70, MEM)
    for s, t in ((va2, s1), (s1, ipa), (ipa, s2), (s2, pa2)):
        d.edge(s, t, "", "", EDGE + FLOW)

    d.box("<b>Real numbers from this lab</b><br>"
          "• <b>dom0</b> is mapped 1:1 (IPA = PA). Xen log: <font face='Courier New'>Allocating 1:1 mappings totalling 1024MB for d0</font>, "
          "<font face='Courier New'>BANK[0] 0xc0000000-0x100000000</font>. In dom0, <font face='Courier New'>/proc/iomem</font> shows "
          "<font face='Courier New'>c0000000-ffffffff : System RAM</font>.<br>"
          "• A <b>domU</b> always sees its RAM starting at IPA <font face='Courier New'>0x4000_0000</font> (GUEST_RAM0_BASE in Xen's "
          "<font face='Courier New'>public/arch-arm.h</font>). Stage 2 puts it wherever Xen found free physical RAM.<br>"
          "• Stage 2 is also a <b>filter</b>: the UART at 0x0900_0000 is not in dom0's stage-2 tables, so it is missing from dom0's "
          "<font face='Courier New'>/proc/iomem</font>, and an access would fault into Xen.",
          "<b>Echte Zahlen aus diesem Lab</b><br>"
          "• <b>dom0</b> ist 1:1 abgebildet (IPA = PA). Xen-Log: <font face='Courier New'>Allocating 1:1 mappings totalling 1024MB for d0</font>, "
          "<font face='Courier New'>BANK[0] 0xc0000000-0x100000000</font>. In dom0 zeigt <font face='Courier New'>/proc/iomem</font> "
          "<font face='Courier New'>c0000000-ffffffff : System RAM</font>.<br>"
          "• Ein <b>domU</b> sieht sein RAM immer ab IPA <font face='Courier New'>0x4000_0000</font> (GUEST_RAM0_BASE in Xens "
          "<font face='Courier New'>public/arch-arm.h</font>). Stage 2 legt es dorthin, wo Xen freies physikalisches RAM gefunden hat.<br>"
          "• Stage 2 ist auch ein <b>Filter</b>: Der UART bei 0x0900_0000 steht nicht in den Stage-2-Tabellen von dom0. Deshalb fehlt er in "
          "<font face='Courier New'>/proc/iomem</font> von dom0, und ein Zugriff würde in Xen einen Fault auslösen.",
          20, 370, 1040, 130, NOTE)


# =====================================================================================
# A6 — operating system and boot chain
# =====================================================================================
@diagram
def a6_software_stack(d: Diagram):
    d.box("What an operating system is: the layers inside dom0",
          "Was ein Betriebssystem ist: die Schichten in dom0", 20, 10, 900, 36, TITLE)
    d.box("<b>User space (EL0)</b> – programs, each in its own virtual address space",
          "<b>User Space (EL0)</b> – Programme, jedes in seinem eigenen virtuellen Adressraum", 20, 60, 900, 120, GROUP)
    apps = [("/sbin/init<br>(BusyBox)", None), ("sh<br>(the shell)", "sh<br>(die Shell)"), ("xl<br>(Xen toolstack)", "xl<br>(Xen-Toolstack)"),
            ("xenstored", None), ("xenconsoled", None), ("ls, cat, dmesg …", None)]
    x = 40
    for en, de in apps:
        d.box(en, de, x, 95, 130, 70, SW)
        x += 145
    d.box("<b>System call interface</b> – <font face='Courier New'>svc #0</font>: open, read, write, ioctl, mmap, …",
          "<b>Systemaufruf-Schnittstelle</b> – <font face='Courier New'>svc #0</font>: open, read, write, ioctl, mmap, …",
          20, 195, 900, 36, BASE + "fillColor=#e6e6e6;strokeColor=#666666;")
    d.box("<b>Linux kernel (EL1)</b> – one program, full access to the hardware it was given",
          "<b>Linux-Kernel (EL1)</b> – ein Programm mit vollem Zugriff auf die Hardware, die es bekommen hat", 20, 245, 900, 150, GROUP)
    parts = [("scheduler<br>(who runs on which core)", "Scheduler<br>(wer läuft auf welchem Kern)"),
             ("memory manager<br>(page tables)", "Speicherverwaltung<br>(Seitentabellen)"),
             ("file systems<br>(ext4, proc, sys)", "Dateisysteme<br>(ext4, proc, sys)"),
             ("network stack<br>(bridge xenbr0)", "Netzwerkstack<br>(Bridge xenbr0)")]
    x = 40
    for en, de in parts:
        d.box(en, de, x, 280, 200, 50, CPU)
        x += 215
    d.box("<b>drivers</b>: one per IP core type – pl031 (RTC), virtio-blk (disk), gic-v3, Xen: hvc_xen (console), xen-netback, evtchn, gntdev …",
          "<b>Treiber</b>: je IP-Core-Typ einer – pl031 (RTC), virtio-blk (Disk), gic-v3, Xen: hvc_xen (Konsole), xen-netback, evtchn, gntdev …",
          40, 340, 860, 40, CPU)
    d.box("<b>Hardware</b> (in dom0's case: what Xen passes through or emulates) – CPU cores, RAM, GIC, RTC, virtio disk",
          "<b>Hardware</b> (bei dom0: was Xen durchreicht oder emuliert) – CPU-Kerne, RAM, GIC, RTC, virtio-Disk",
          20, 410, 900, 40, PER)
    d.box("<b>Root filesystem</b> (/dev/vda2, ext4)<br>all files of user space: /sbin/init, /bin/sh, /usr/sbin/xl, /etc/…",
          "<b>Root-Dateisystem</b> (/dev/vda2, ext4)<br>alle Dateien des User Space: /sbin/init, /bin/sh, /usr/sbin/xl, /etc/…",
          950, 60, 220, 120, MEM)
    d.box("A <b>driver</b> is the software half of an IP core: it knows the register map and the interrupt, and "
          "offers the rest of the system a standard interface (a file in /dev, a network card, a disk).",
          "Ein <b>Treiber</b> ist die Softwarehälfte eines IP-Cores: Er kennt die Registerkarte und den Interrupt und "
          "bietet dem restlichen System eine Standardschnittstelle (eine Datei in /dev, eine Netzwerkkarte, eine Disk).",
          950, 260, 220, 190, NOTE)


@diagram
def a6_boot_chain(d: Diagram):
    d.box("The boot chain: each stage loads the next one into RAM and jumps to it",
          "Die Bootkette: Jede Stufe lädt die nächste ins RAM und springt hinein", 20, 10, 1100, 36, TITLE)
    lanes = [
        ("This lab<br>(QEMU)", "Dieses Lab<br>(QEMU)", [
            ("QEMU reset<br>CPUs start at EL2", "QEMU-Reset<br>CPUs starten in EL2", FW),
            ("<b>U-Boot</b><br>from flash (-bios)", "<b>U-Boot</b><br>aus dem Flash (-bios)", FW),
            ("<b>boot.scr</b><br>loads xen, Image,<br>virt.dtb from disk", "<b>boot.scr</b><br>lädt xen, Image,<br>virt.dtb von Disk", FW),
            ("<b>Xen</b> (EL2)<br>takes the machine,<br>builds dom0", "<b>Xen</b> (EL2)<br>übernimmt die Maschine,<br>baut dom0", XEN),
            ("<b>dom0 Linux</b> (EL1)<br>drivers, mounts<br>/dev/vda2", "<b>dom0-Linux</b> (EL1)<br>Treiber, mountet<br>/dev/vda2", CPU),
            ("<b>/sbin/init</b> (EL0)<br>rc.sysinit: xenstored,<br>xenconsoled, xenbr0", "<b>/sbin/init</b> (EL0)<br>rc.sysinit: xenstored,<br>xenconsoled, xenbr0", SW),
            ("root shell<br><font face='Courier New'>[dom0] ~ #</font>", "Root-Shell<br><font face='Courier New'>[dom0] ~ #</font>", SW),
        ]),
        ("Real Versal<br>board", "Echtes<br>Versal-Board", [
            ("<b>BootROM</b><br>in the PMC<br>(fixed in silicon)", "<b>BootROM</b><br>im PMC<br>(fest im Silizium)", FW),
            ("<b>PLM</b><br>loads the PDI:<br>PL bitstream, …", "<b>PLM</b><br>lädt das PDI:<br>PL-Bitstream, …", FW),
            ("<b>TF-A</b> (EL3)<br>secure monitor,<br>PSCI", "<b>TF-A</b> (EL3)<br>Secure Monitor,<br>PSCI", FW),
            ("<b>U-Boot</b> (EL2)<br>runs boot.scr", "<b>U-Boot</b> (EL2)<br>führt boot.scr aus", FW),
            ("<b>Xen</b> (EL2)", "<b>Xen</b> (EL2)", XEN),
            ("<b>dom0 Linux</b> (EL1)", "<b>dom0-Linux</b> (EL1)", CPU),
            ("init, shell, xl …", "init, Shell, xl …", SW),
        ]),
    ]
    y = 70
    for lname_en, lname_de, steps in lanes:
        d.box(f"<b>{lname_en}</b>", f"<b>{lname_de}</b>", 20, y, 100, 90, TEXT + "verticalAlign=middle;")
        prev = None
        x = 130
        for en, de, st in steps:
            cid = d.box(en, de, x, y, 140, 90, st + "fontSize=12;")
            if prev:
                d.edge(prev, cid, "", "", EDGE + FLOW)
            prev = cid
            x += 160
        y += 130
    d.box("<b>Why so many stages?</b> Each one can do a little more than the one before: the BootROM can only read a fixed place; "
          "U-Boot understands file systems and scripts; Xen and Linux need RAM, a device tree and a command line that someone "
          "else prepared. The hand-over is always the same: code in RAM + the address of the device tree in register x0 + a jump.",
          "<b>Warum so viele Stufen?</b> Jede kann etwas mehr als die vorige: Das BootROM kann nur von einer festen Stelle lesen; "
          "U-Boot versteht Dateisysteme und Skripte; Xen und Linux brauchen RAM, einen Device Tree und eine Kommandozeile, die jemand "
          "anderes vorbereitet hat. Die Übergabe ist immer gleich: Code im RAM + Adresse des Device Trees in Register x0 + ein Sprung.",
          20, 330, 1230, 70, NOTE)


# =====================================================================================
# Tutorial 1 — the boot log as a timeline
# =====================================================================================
@diagram
def t1_boot_timeline(d: Diagram):
    d.box("Tutorial 1: what to look for in the console while the board boots (times from a real run on this PC)",
          "Tutorial 1: Worauf du in der Konsole beim Booten achtest (Zeiten aus einem echten Lauf auf diesem PC)",
          20, 10, 1200, 36, TITLE)
    d.line(20, 140, 1240, 140, "", "", EDGE + "strokeColor=#333333;")
    marks = [
        (20, "t ≈ 0 s", "U-Boot 2025.10 …<br>Hit any key to stop autoboot", "U-Boot 2025.10 …<br>Hit any key to stop autoboot",
         "firmware/bootloader is running", "Firmware/Bootloader läuft", FW),
        (225, "t ≈ 2 s", "… /boot.scr<br>Starting kernel ...", "… /boot.scr<br>Starting kernel ...",
         "U-Boot found the script, loaded Xen and jumps", "U-Boot fand das Skript, lud Xen und springt", FW),
        (430, "t ≈ 3 s", "(XEN) Xen version 4.22.1<br>(XEN) GICv3 initialization", "(XEN) Xen version 4.22.1<br>(XEN) GICv3 initialization",
         "the hypervisor sets up the machine", "der Hypervisor richtet die Maschine ein", XEN),
        (635, "t ≈ 3 s", "(XEN) *** LOADING DOMAIN 0 ***<br>(XEN) - MMIO: …", "(XEN) *** LOADING DOMAIN 0 ***<br>(XEN) - MMIO: …",
         "Xen builds dom0 and gives it devices", "Xen baut dom0 und gibt ihm Geräte", XEN),
        (840, "t ≈ 4 s", "[ 0.000000] Linux version 6.18.67<br>[ 1.466026] Run /sbin/init", "[ 0.000000] Linux version 6.18.67<br>[ 1.466026] Run /sbin/init",
         "dom0's kernel boots, then starts user space", "Kernel von dom0 bootet, startet dann User Space", CPU),
        (1040, "t ≈ 10 s", "[dom0] ~ #", "[dom0] ~ #",
         "root shell: you are in dom0", "Root-Shell: du bist in dom0", SW),
    ]
    for x, t, en, de, wen, wde, st in marks:
        d.box(f"<b>{t}</b>", None, x, 110, 195, 24, TEXT + "align=center;")
        d.box(f"<font face='Courier New' style='font-size:11px'>{en}</font>", f"<font face='Courier New' style='font-size:11px'>{de}</font>",
              x, 160, 195, 70, st + "align=left;spacingLeft=4;")
        d.box(f"<i>{wen}</i>", f"<i>{wde}</i>", x, 235, 195, 40, TEXT + "align=center;")
        d.line(x + 97, 140, x + 97, 160, "", "", EDGE + "endArrow=none;strokeWidth=1;strokeColor=#333333;")
    d.box("Everything before <font face='Courier New'>(XEN)</font> lines is U-Boot. Every line that starts with "
          "<font face='Courier New'>(XEN)</font> is printed by the hypervisor directly to the UART. Every line that starts "
          "with <font face='Courier New'>[ seconds ]</font> is dom0's Linux kernel; its text reaches the UART through Xen (hypercall).",
          "Alles vor den <font face='Courier New'>(XEN)</font>-Zeilen ist U-Boot. Jede Zeile, die mit <font face='Courier New'>(XEN)</font> "
          "beginnt, gibt der Hypervisor direkt auf dem UART aus. Jede Zeile, die mit <font face='Courier New'>[ Sekunden ]</font> beginnt, "
          "kommt vom Linux-Kernel von dom0; sein Text erreicht den UART über Xen (Hypercall).",
          20, 295, 1200, 55, NOTE)


# =====================================================================================
# C1 — a CPU in VHDL (arves)
# =====================================================================================
MUX = BASE + "fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=12;"
PROBE = ("rounded=1;whiteSpace=wrap;html=1;fontSize=11;dashed=1;fillColor=#fff2cc;"
         "strokeColor=#d6b656;fontColor=#7f6000;")


@diagram
def c1_arves_datapath(d: Diagram):
    d.box("Inside arves: one RISC-V instruction per clock cycle (rtl/hart.vhdl)",
          "Im Inneren von arves: ein RISC-V-Befehl pro Taktzyklus (rtl/hart.vhdl)", 20, 10, 1180, 36, TITLE)
    d.box("hart0: the core (hart.vhdl)", "hart0: der Kern (hart.vhdl)", 210, 60, 800, 470, GROUP)
    rom = d.box("<b>ROM</b> (instructions)<br><font face='Courier New'>rom.vhdl</font><br><i>filled from firmware.hex<br>at simulation start</i>",
                "<b>ROM</b> (Befehle)<br><font face='Courier New'>rom.vhdl</font><br><i>beim Simulationsstart aus<br>firmware.hex gefüllt</i>",
                20, 100, 160, 110, MEM)
    ram = d.box("<b>RAM</b> (data)<br><font face='Courier New'>ram.vhdl</font><br><i>variables and stack</i><br>address = ALU result<br>store data = rs2 data<br>write at the clock edge ⏱",
                "<b>RAM</b> (Daten)<br><font face='Courier New'>ram.vhdl</font><br><i>Variablen und Stack</i><br>Adresse = ALU-Ergebnis<br>Store-Daten = rs2-Daten<br>Schreiben an der Taktflanke ⏱",
                1030, 90, 170, 140, MEM)
    dec = d.box("<b>Decoder</b><br><font face='Courier New'>decoder.vhdl</font><br>splits the 32-bit word into<br>opcode · rd · rs1 · rs2<br>funct3 · funct7 · imm<br><i>(pure combinational logic)</i>",
                "<b>Decoder</b><br><font face='Courier New'>decoder.vhdl</font><br>zerlegt das 32-Bit-Wort in<br>opcode · rd · rs1 · rs2<br>funct3 · funct7 · imm<br><i>(reine Kombinatorik)</i>",
                230, 100, 190, 130, CPU)
    rf = d.box("<b>Register file</b><br><font face='Courier New'>register_file.vhdl</font><br>x0 … x31, 32 bit<br>2 read ports (rs1, rs2)<br>1 write port (rd) ⏱",
               "<b>Registersatz</b><br><font face='Courier New'>register_file.vhdl</font><br>x0 … x31, 32 Bit<br>2 Leseports (rs1, rs2)<br>1 Schreibport (rd) ⏱",
               460, 100, 170, 130, CPU)
    muxb = d.box("mux B<br>rs2 | imm<br><i style='font-size:10px'>(imm from<br>the decoder)</i>",
                 "Mux B<br>rs2 | imm<br><i style='font-size:10px'>(imm vom<br>Decoder)</i>", 665, 160, 95, 80, MUX)
    alu = d.box("<b>ALU</b><br><font face='Courier New'>alu.vhdl</font><br>add sub and or xor<br>shift, compare",
                "<b>ALU</b><br><font face='Courier New'>alu.vhdl</font><br>add sub and or xor<br>Shift, Vergleich",
                790, 100, 190, 90, CPU)
    wb = d.box("<b>write-back mux</b>: what goes into rd?<br>ALU result | RAM data | PC+4 | imm | PC+imm",
               "<b>Write-back-Mux</b>: was kommt nach rd?<br>ALU-Ergebnis | RAM-Daten | PC+4 | imm | PC+imm",
               640, 290, 340, 60, MUX)
    pc = d.box("<b>PC</b> ⏱<br><font face='Courier New'>program_counter.vhdl</font><br>reset → 0x0000_0000",
               "<b>PC</b> ⏱<br><font face='Courier New'>program_counter.vhdl</font><br>Reset → 0x0000_0000",
               230, 290, 190, 70, CPU)
    nxt = d.box("<b>next PC</b><br>PC + 4, or the jump target<br>PC+imm (branch, jal) · rs1+imm (jalr)",
                "<b>nächster PC</b><br>PC + 4 oder das Sprungziel<br>PC+imm (Branch, jal) · rs1+imm (jalr)",
                230, 420, 250, 80, MUX)
    br = d.box("<b>branch compare</b><br>beq bne blt bge bltu bgeu:<br>rs1 ? rs2 → jump or not",
               "<b>Branch-Vergleich</b><br>beq bne blt bge bltu bgeu:<br>rs1 ? rs2 → springen oder nicht",
               540, 420, 230, 80, CPU)
    d.edge(pc, rom, "address", "Adresse", ORTHO + "exitX=0;exitY=0.5;entryX=0.5;entryY=1;")
    d.edge(rom, dec, "instruction", "Befehl", EDGE)
    d.edge(dec, rf, "rs1 rs2 rd", "rs1 rs2 rd", EDGE)
    d.edge(rf, alu, "rs1 data", "rs1-Daten", ORTHO + "exitX=1;exitY=0.25;entryX=0;entryY=0.25;")
    d.edge(rf, muxb, "rs2 data", "rs2-Daten", ORTHO + "exitX=1;exitY=0.75;entryX=0;entryY=0.5;")
    d.edge(muxb, alu, "", "", ORTHO + "exitX=1;exitY=0.5;entryX=0;entryY=0.75;")
    d.edge(alu, ram, "address", "Adresse", EDGE + FLOW)
    d.edge(alu, wb, "", "", ORTHO + "exitX=0.75;exitY=1;entryX=0.9;entryY=0;")
    d.edge(ram, wb, "load data", "Ladedaten", ORTHO + "exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
    d.edge(wb, rf, "→ rd", "→ rd", ORTHO + "exitX=0.1;exitY=0;entryX=0.5;entryY=1;")
    d.edge(nxt, pc, "", "", EDGE + "exitX=0.3;exitY=0;entryX=0.3;entryY=1;")
    d.edge(br, nxt, "jump?", "Sprung?", EDGE)
    d.box("<b>Single-cycle:</b> only the parts marked ⏱ are clocked: PC, register file and the RAM write. "
          "Everything between them is combinational. So in one clock period the instruction is fetched, decoded and "
          "executed, and at the rising edge PC, rd and RAM take their new values together.<br>"
          "<b>Harvard:</b> ROM and RAM are separate memories on separate buses, both starting at address 0. "
          "Loads and stores only reach the RAM.",
          "<b>Eintakt-Design:</b> Getaktet sind nur die mit ⏱ markierten Teile: PC, Registersatz und das Schreiben ins RAM. "
          "Alles dazwischen ist Kombinatorik. In einer Taktperiode wird der Befehl also geholt, dekodiert und ausgeführt, "
          "und an der steigenden Flanke übernehmen PC, rd und RAM gemeinsam ihre neuen Werte.<br>"
          "<b>Harvard:</b> ROM und RAM sind getrennte Speicher an getrennten Bussen, beide ab Adresse 0. "
          "Loads und Stores erreichen nur das RAM.",
          20, 550, 860, 95, NOTE)
    d.box("<b>tb_c1 probes</b> (VHDL-2008 external names), sampled every cycle:<br>"
          "PC · instruction · rd + write data + write enable · RAM address + data + write enable",
          "<b>Sonden von tb_c1</b> (VHDL-2008 External Names), in jedem Takt abgetastet:<br>"
          "PC · Befehl · rd + Schreibdaten + Write-Enable · RAM-Adresse + Daten + Write-Enable",
          900, 550, 300, 95, PROBE)


@diagram
def c1_firmware_flow(d: Diagram):
    d.box("From C source to a running simulation: the lab C1 flow (make run)",
          "Vom C-Quelltext zur laufenden Simulation: der Ablauf von Lab C1 (make run)", 20, 10, 1180, 36, TITLE)
    steps = [
        ("<b>prog.c</b> + <b>start.S</b><br><i>your program +<br>reset code</i>",
         "<b>prog.c</b> + <b>start.S</b><br><i>dein Programm +<br>Reset-Code</i>", SW),
        ("<b>gcc</b><br><font face='Courier New' style='font-size:11px'>-march=rv32i<br>-mabi=ilp32<br>-T arves.ld</font>",
         "<b>gcc</b><br><font face='Courier New' style='font-size:11px'>-march=rv32i<br>-mabi=ilp32<br>-T arves.ld</font>", SW),
        ("<b>prog.elf</b><br><i>machine code<br>+ addresses<br>+ symbols</i>",
         "<b>prog.elf</b><br><i>Maschinencode<br>+ Adressen<br>+ Symbole</i>", FW),
        ("<b>objcopy</b><br><font face='Courier New' style='font-size:11px'>-O binary<br>-j .text</font>",
         "<b>objcopy</b><br><font face='Courier New' style='font-size:11px'>-O binary<br>-j .text</font>", SW),
        ("<b>prog.bin</b><br><i>raw bytes,<br>as in memory</i>", "<b>prog.bin</b><br><i>rohe Bytes,<br>wie im Speicher</i>", FW),
        ("<b>od</b><br><i>one byte<br>per line</i>", "<b>od</b><br><i>ein Byte<br>pro Zeile</i>", SW),
        ("<b>firmware.hex</b><br><font face='Courier New' style='font-size:11px'>37<br>f1<br>00<br>00<br>…</font>",
         "<b>firmware.hex</b><br><font face='Courier New' style='font-size:11px'>37<br>f1<br>00<br>00<br>…</font>", FW),
        ("<b>GHDL</b><br>rom.vhdl reads it<br>(hread), tb_c1 runs<br>the clock", "<b>GHDL</b><br>rom.vhdl liest sie<br>(hread), tb_c1 treibt<br>den Takt", CPU),
        ("<b>trace</b> per cycle<br>+ <b>PASS</b>/<b>FAIL</b><br>+ wave.ghw", "<b>Trace</b> pro Takt<br>+ <b>PASS</b>/<b>FAIL</b><br>+ wave.ghw", CPU),
    ]
    ids = []
    x = 20
    for en, de, st in steps:
        ids.append(d.box(en, de, x, 80, 118, 110, st))
        x += 132
    for a, b in zip(ids, ids[1:]):
        d.edge(a, b, "", "", EDGE)
    d.box("<b>arves.ld</b> = the memory map, for the linker<br>"
          "<font face='Courier New' style='font-size:11px'>ROM 0x0000–0x7FFF: .text<br>RAM 0x8000–0xFFFF: .bss, stack</font><br>"
          "ASSERT: <font face='Courier New' style='font-size:11px'>_start</font> at 0 · no .rodata · no .data",
          "<b>arves.ld</b> = die Adresskarte, für den Linker<br>"
          "<font face='Courier New' style='font-size:11px'>ROM 0x0000–0x7FFF: .text<br>RAM 0x8000–0xFFFF: .bss, Stack</font><br>"
          "ASSERT: <font face='Courier New' style='font-size:11px'>_start</font> bei 0 · kein .rodata · kein .data",
          150, 230, 300, 90, NOTE)
    d.box("<b>Byte order:</b> RISC-V is little-endian. The instruction <font face='Courier New'>0x0000F137</font> "
          "is stored as the bytes <font face='Courier New'>37 f1 00 00</font>, lowest address first. rom.vhdl puts them back "
          "together as <font face='Courier New'>mem(a+3) &amp; mem(a+2) &amp; mem(a+1) &amp; mem(a)</font>.",
          "<b>Byte-Reihenfolge:</b> RISC-V ist Little-Endian. Der Befehl <font face='Courier New'>0x0000F137</font> "
          "liegt als Bytes <font face='Courier New'>37 f1 00 00</font> im Speicher, niedrigste Adresse zuerst. rom.vhdl setzt sie "
          "wieder zusammen als <font face='Courier New'>mem(a+3) &amp; mem(a+2) &amp; mem(a+1) &amp; mem(a)</font>.",
          560, 230, 360, 90, NOTE)
    d.box("<b>The same idea in your world:</b><br>VHDL → synthesis → implementation → bitstream → load into the FPGA.<br>"
          "Here: C → compiler → linker → binary image → load into the ROM.",
          "<b>Dieselbe Idee in deiner Welt:</b><br>VHDL → Synthese → Implementierung → Bitstream → ins FPGA laden.<br>"
          "Hier: C → Compiler → Linker → Binärabbild → ins ROM laden.",
          940, 230, 260, 90, NOTE)
    d.line(216, 190, 216, 230, "", "", EDGE + "endArrow=none;dashed=1;strokeWidth=1;strokeColor=#999999;")
    d.line(830, 190, 830, 230, "", "", EDGE + "endArrow=none;dashed=1;strokeWidth=1;strokeColor=#999999;")


# =====================================================================================
# C2 — a custom instruction
# =====================================================================================
@diagram
def c2_encoding(d: Diagram):
    d.box("One 32-bit word, six fields: a standard instruction, your custom one, and the official twin",
          "Ein 32-Bit-Wort, sechs Felder: ein Standardbefehl, dein eigener und der offizielle Zwilling",
          20, 10, 1180, 36, TITLE)
    fields = [  # (label, bits, width)
        ("funct7", "31…25", 210), ("rs2", "24…20", 150), ("rs1", "19…15", 150),
        ("funct3", "14…12", 110), ("rd", "11…7", 150), ("opcode", "6…0", 210)]
    x0 = 250
    x = x0
    for name, bits, w in fields:
        d.box(f"<b>{name}</b><br><font style='font-size:11px'>bits {bits}</font>",
              f"<b>{name}</b><br><font style='font-size:11px'>Bits {bits}</font>", x, 60, w, 44, TEXT + "align=center;")
        x += w
    code = "<font face='Courier New'>{}</font>"
    rows = [
        ("<b>add a0, a0, a5</b><br><font face='Courier New'>0x00F50533</font><br><i>standard RV32I (R-type)</i>",
         "<b>add a0, a0, a5</b><br><font face='Courier New'>0x00F50533</font><br><i>Standard-RV32I (R-Typ)</i>",
         ["0000000", "01111<br>x15 (a5)", "01010<br>x10 (a0)", "000", "01010<br>x10 (a0)", "0110011<br>OP"],
         ["0000000", "01111<br>x15 (a5)", "01010<br>x10 (a0)", "000", "01010<br>x10 (a0)", "0110011<br>OP"], SW),
        ("<b>popc a5, a5</b><br><font face='Courier New'>0x0007878B</font><br><i>your instruction (R-type)</i>",
         "<b>popc a5, a5</b><br><font face='Courier New'>0x0007878B</font><br><i>dein Befehl (R-Typ)</i>",
         ["0000000<br>= 0", "00000<br>x0 (unused)", "01111<br>x15 (a5)", "000<br>= 0", "01111<br>x15 (a5)", "0001011<br><b>custom-0</b>"],
         ["0000000<br>= 0", "00000<br>x0 (unbenutzt)", "01111<br>x15 (a5)", "000<br>= 0", "01111<br>x15 (a5)", "0001011<br><b>custom-0</b>"], PER),
        ("<b>cpop a0, a0</b><br><font face='Courier New'>0x60251513</font><br><i>official Zbb extension</i>",
         "<b>cpop a0, a0</b><br><font face='Courier New'>0x60251513</font><br><i>offizielle Zbb-Erweiterung</i>",
         ["0110000", "00010", "01010<br>x10 (a0)", "001", "01010<br>x10 (a0)", "0010011<br>OP-IMM"],
         ["0110000", "00010", "01010<br>x10 (a0)", "001", "01010<br>x10 (a0)", "0010011<br>OP-IMM"], CPU),
    ]
    y = 110
    for en, de, cells_en, cells_de, st in rows:
        d.box(en, de, 20, y, 220, 70, st)
        x = x0
        for (name, bits, w), ce, cd in zip(fields, cells_en, cells_de):
            d.box(code.format(ce), code.format(cd), x, y, w, 70, st)
            x += w
        y += 80
    d.box("Under <b>cpop</b> the first 12 bits are one field (imm = 0x602): 'which OP-IMM operation'.",
          "Bei <b>cpop</b> bilden die ersten 12 Bits ein Feld (imm = 0x602): „welche OP-IMM-Operation“.",
          250, 350, 720, 26, TEXT)
    d.box("<b>In C</b> (fw/popcount.c):<br><font face='Courier New' style='font-size:11px'>"
          ".insn r CUSTOM_0, 0, 0, %0, %1, x0</font><br>"
          "arguments in order: opcode, funct3, funct7, rd, rs1, rs2.<br>"
          "The assembler fills in the fields; GCC picks the registers for <font face='Courier New'>%0</font> and "
          "<font face='Courier New'>%1</font>. Neither needs to know what the instruction does.",
          "<b>In C</b> (fw/popcount.c):<br><font face='Courier New' style='font-size:11px'>"
          ".insn r CUSTOM_0, 0, 0, %0, %1, x0</font><br>"
          "Argumente der Reihe nach: opcode, funct3, funct7, rd, rs1, rs2.<br>"
          "Der Assembler füllt die Felder; GCC wählt die Register für <font face='Courier New'>%0</font> und "
          "<font face='Courier New'>%1</font>. Keiner von beiden muss wissen, was der Befehl tut.",
          20, 390, 560, 100, NOTE)
    d.box("<b>In VHDL</b> the same fields are what the decoder cuts out: "
          "<font face='Courier New'>instruction(6 downto 0)</font> selects the case, the ALU looks at "
          "<font face='Courier New'>funct7 &amp; funct3 &amp; opcode</font>. "
          "RISC-V recommends the major opcodes custom-0…3 for this: future standard extensions will avoid them.",
          "<b>Im VHDL</b> sind es genau die Felder, die der Decoder ausschneidet: "
          "<font face='Courier New'>instruction(6 downto 0)</font> wählt den Fall, die ALU schaut auf "
          "<font face='Courier New'>funct7 &amp; funct3 &amp; opcode</font>. "
          "RISC-V empfiehlt dafür die Major-Opcodes custom-0…3: Künftige Standarderweiterungen meiden sie.",
          600, 390, 600, 100, NOTE)


@diagram
def c2_contract(d: Diagram):
    d.box("Adding an instruction: two sides that only share the encoding",
          "Einen Befehl hinzufügen: zwei Seiten, die nur die Kodierung teilen", 20, 10, 1180, 36, TITLE)
    d.box("Software side (no change to GCC or binutils)", "Software-Seite (keine Änderung an GCC oder binutils)",
          20, 60, 470, 420, GROUP)
    d.box("Hardware side (arves: 3 files, 20 lines added, 1 changed)", "Hardware-Seite (arves: 3 Dateien, 20 Zeilen neu, 1 geändert)",
          730, 60, 470, 420, GROUP)
    c = d.box("<b>popcount.c</b><br><font face='Courier New' style='font-size:11px'>__asm__(\".insn r CUSTOM_0, 0, 0,<br>%0, %1, x0\" : \"=r\"(n) : \"r\"(x));</font>",
              "<b>popcount.c</b><br><font face='Courier New' style='font-size:11px'>__asm__(\".insn r CUSTOM_0, 0, 0,<br>%0, %1, x0\" : \"=r\"(n) : \"r\"(x));</font>",
              40, 100, 430, 70, SW)
    g = d.box("<b>GCC</b> chooses registers (here a5 for both) and treats the line as a black box",
              "<b>GCC</b> wählt die Register (hier a5 für beide) und behandelt die Zeile als Black Box",
              40, 200, 430, 60, SW)
    a = d.box("<b>GNU as</b> packs the fields into one word:<br><font face='Courier New'>0x0007878B</font>",
              "<b>GNU as</b> packt die Felder in ein Wort:<br><font face='Courier New'>0x0007878B</font>",
              40, 290, 430, 60, SW)
    o = d.box("<b>objdump</b> has no name for it:<br><font face='Courier New' style='font-size:11px'>50: 0007878b  .insn 4, 0x0007878b</font>",
              "<b>objdump</b> kennt keinen Namen dafür:<br><font face='Courier New' style='font-size:11px'>50: 0007878b  .insn 4, 0x0007878b</font>",
              40, 380, 430, 60, SW)
    enc = d.box("<b>The contract</b><br><font face='Courier New'>opcode 0001011</font><br><font face='Courier New'>funct3 000</font><br>"
                "<font face='Courier New'>funct7 0000000</font><br>rd ← popcount(rs1)",
                "<b>Der Vertrag</b><br><font face='Courier New'>opcode 0001011</font><br><font face='Courier New'>funct3 000</font><br>"
                "<font face='Courier New'>funct7 0000000</font><br>rd ← popcount(rs1)",
                520, 200, 180, 130, FW)
    dc = d.box("<b>decoder.vhdl</b> (+1 constant, 1 line changed)<br>custom-0 is cut up like an R-type instruction:<br>"
               "<font face='Courier New' style='font-size:11px'>when alu_r_type | custom_0_type =&gt;</font>",
               "<b>decoder.vhdl</b> (+1 Konstante, 1 Zeile geändert)<br>custom-0 wird wie ein R-Typ-Befehl zerlegt:<br>"
               "<font face='Courier New' style='font-size:11px'>when alu_r_type | custom_0_type =&gt;</font>",
               750, 100, 430, 80, CPU)
    al = d.box("<b>alu.vhdl</b> (+14 lines)<br>the operation: a loop that counts 1-bits,<br>"
               "synthesised as an adder tree",
               "<b>alu.vhdl</b> (+14 Zeilen)<br>die Operation: eine Schleife, die 1-Bits zählt,<br>"
               "als Addiererbaum synthetisiert",
               750, 210, 430, 80, CPU)
    ht = d.box("<b>hart.vhdl</b> (+4 lines)<br>rs2 to ALU input B · ALU result to rd · write enable",
               "<b>hart.vhdl</b> (+4 Zeilen)<br>rs2 auf ALU-Eingang B · ALU-Ergebnis nach rd · Write-Enable",
               750, 320, 430, 60, CPU)
    d.box("<i>Without the hardware change the word still runs, and silently does the wrong thing (step 3).</i>",
          "<i>Ohne die Hardware-Änderung läuft das Wort trotzdem, und tut stillschweigend das Falsche (Schritt 3).</i>",
          750, 400, 430, 50, TEXT + "align=center;")
    d.edge(c, g, "", "", EDGE)
    d.edge(g, a, "", "", EDGE)
    d.edge(a, o, "", "", EDGE)
    d.edge(a, enc, "", "", ORTHO + "exitX=1;exitY=0.5;entryX=0;entryY=0.75;")
    d.edge(enc, dc, "", "", ORTHO + "exitX=1;exitY=0.25;entryX=0;entryY=0.5;")
    d.edge(dc, al, "", "", EDGE)
    d.edge(al, ht, "", "", EDGE)


# =====================================================================================
# C3 — NEORV32
# =====================================================================================
@diagram
def c3_soc(d: Diagram):
    d.box("Lab C3: the NEORV32 processor in tb_c3.vhdl",
          "Labor C3: der NEORV32-Prozessor in tb_c3.vhdl", 20, 10, 1180, 36, TITLE)
    d.box("Software (NEORV32 framework)", "Software (NEORV32-Framework)", 20, 60, 300, 450, GROUP)
    c = d.box("<b>fw/hello.c · trap.c · timer.c</b><br>+ lab.h", "<b>fw/hello.c · trap.c · timer.c</b><br>+ lab.h",
              40, 100, 260, 50, SW)
    g = d.box("<b>riscv64-unknown-elf-gcc</b><br>rv32i_zicsr_zifencei, -O1<br>+ crt0, linker script, drivers<br>"
              "<font style='font-size:11px'>(sw/common/common.mk)</font>",
              "<b>riscv64-unknown-elf-gcc</b><br>rv32i_zicsr_zifencei, -O1<br>+ crt0, Linker-Skript, Treiber<br>"
              "<font style='font-size:11px'>(sw/common/common.mk)</font>",
              40, 180, 260, 90, SW)
    ig = d.box("<b>image_gen</b><br>main.elf → VHDL package", "<b>image_gen</b><br>main.elf → VHDL-Package",
               40, 300, 260, 50, SW)
    im = d.box("<b>neorv32_imem_image.vhd</b><br>the program as a VHDL constant", "<b>neorv32_imem_image.vhd</b><br>das Programm als VHDL-Konstante",
               40, 380, 260, 60, FW)
    d.edge(c, g)
    d.edge(g, ig)
    d.edge(ig, im)

    d.box("tb_c3.vhdl (testbench)", "tb_c3.vhdl (Testbench)", 360, 60, 840, 450, GROUP)
    d.box("neorv32_top, configured by generics", "neorv32_top, per Generics konfiguriert",
          380, 95, 650, 310, GROUP + "fillColor=#ffffff;")
    cpu = d.box("<b>CPU</b> (RV32I + Zicsr + Zicntr)<br>multi-cycle control unit<br>"
                "<font style='font-size:11px'>dispatch → execute → mem / alu_wait / branch</font><br>"
                "CSRs: mcause, mepc, mtval, mtvec, mie, mstatus",
                "<b>CPU</b> (RV32I + Zicsr + Zicntr)<br>Mehrtakt-Steuerwerk<br>"
                "<font style='font-size:11px'>dispatch → execute → mem / alu_wait / branch</font><br>"
                "CSRs: mcause, mepc, mtval, mtvec, mie, mstatus",
                400, 135, 300, 110, CPU)
    cfu = d.box("<b>CFU</b> (custom-0/1), optional<br>gets rs1, rs2, instruction word<br>returns result + valid<br><i>you add popc</i>",
                "<b>CFU</b> (custom-0/1), optional<br>bekommt rs1, rs2, Befehlswort<br>liefert Ergebnis + valid<br><i>du ergänzt popc</i>",
                780, 135, 230, 110, CPU + "dashed=1;")
    d.edge(cpu, cfu, style=EDGE + "startArrow=block;startFill=1;")
    bus = d.box("bus", "Bus", 400, 275, 610, 28, SW + "fontSize=11;")
    d.edge(cpu, bus, style=EDGE + "exitX=0.4;exitY=1;entryX=0.2;entryY=0;")
    per = [("<b>IMEM</b> (ROM)<br>0x00000000", "<b>IMEM</b> (ROM)<br>0x00000000", MEM),
           ("<b>DMEM</b> (RAM)<br>0x80000000", "<b>DMEM</b> (RAM)<br>0x80000000", MEM),
           ("<b>CLINT</b><br>mtime, mtimecmp", "<b>CLINT</b><br>mtime, mtimecmp", PER),
           ("<b>UART0</b><br>sim mode", "<b>UART0</b><br>Sim-Modus", PER),
           ("<b>GPIO</b><br>output port", "<b>GPIO</b><br>Ausgangsport", PER)]
    pid = []
    for i, (en, de, st) in enumerate(per):
        pid.append(d.box(en, de, 400 + i * 125, 335, 110, 55, st))
        d.edge(bus, pid[-1], style=EDGE + "startArrow=block;startFill=1;exitX=%.3f;exitY=1;" % ((55 + i * 125) / 610))
    imem, dmem, clint, uart, gpio = pid
    d.edge(im, imem, "initial contents", "Anfangsinhalt", ORTHO + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
    d.edge(clint, cpu, "", "", ORTHO + FLOW + "exitX=0.8;exitY=0;entryX=1;entryY=0.8;strokeColor=#b85450;dashed=1;",
           points=((738, 223),))
    d.box("<font color='#b85450'><b>mti</b><br>timer<br>interrupt</font>", "<font color='#b85450'><b>mti</b><br>Timer-<br>Interrupt</font>",
          742, 190, 60, 50, TEXT + "fontSize=11;")
    con = d.box("simulator console:<br><font face='Courier New'>Hello from<br>NEORV32!</font>",
                "Simulator-Konsole:<br><font face='Courier New'>Hello from<br>NEORV32!</font>",
                760, 425, 120, 75, NOTE)
    chk = d.box("check process:<br>bit 31 = done<br>bits 30..0 = result<br>→ PASS / FAIL",
                "Prüfprozess:<br>Bit 31 = fertig<br>Bits 30..0 = Ergebnis<br>→ PASS / FAIL",
                900, 425, 140, 75, NOTE)
    d.edge(uart, con)
    d.edge(gpio, chk)


@diagram
def c3_trap_path(d: Diagram):
    d.box("One popc word, two CPUs: measured in the instruction trace (clock cycles)",
          "Ein popc-Wort, zwei CPUs: gemessen im Befehls-Trace (Taktzyklen)", 20, 10, 1180, 36, TITLE)
    d.box("NEORV32 without popc in the CFU: illegal instruction, emulated in software (about 1390 cycles)",
          "NEORV32 ohne popc in der CFU: illegaler Befehl, in Software emuliert (etwa 1390 Takte)",
          20, 60, 1180, 250, GROUP)
    s = [
        ("<b>22181</b> lw a5,0(a1)<br>loads 0x2B1F4D63", "<b>22181</b> lw a5,0(a1)<br>lädt 0x2B1F4D63", CPU),
        ("<b>custom0</b> 0x0007D78B<br>ALU waits for a co-processor:<br>nobody answers", "<b>custom0</b> 0x0007D78B<br>ALU wartet auf einen Koprozessor:<br>niemand antwortet", RED),
        ("<b>22697</b> watchdog after 512 cycles:<br>illegal instruction<br>mcause=2, mepc=0x34C,<br>mtval=0x0007D78B", "<b>22697</b> Watchdog nach 512 Takten:<br>illegaler Befehl<br>mcause=2, mepc=0x34C,<br>mtval=0x0007D78B", RED),
        ("<b>22707</b> pc ← mtvec<br>RTE saves 31 registers,<br>calls your handler", "<b>22707</b> pc ← mtvec<br>RTE sichert 31 Register,<br>ruft deinen Handler", FW),
        ("<b>handler</b> decodes mtval,<br>counts bits of rs1 in software,<br>writes the saved rd;<br>RTE: mepc += 4, restores registers", "<b>Handler</b> dekodiert mtval,<br>zählt die Bits von rs1 in Software,<br>schreibt das gesicherte rd;<br>RTE: mepc += 4, stellt Register her", FW),
        ("<b>23566</b> mret → pc ← mepc<br><b>23571</b> add s0,s0,a5<br>a5 = 0x11 (17)", "<b>23566</b> mret → pc ← mepc<br><b>23571</b> add s0,s0,a5<br>a5 = 0x11 (17)", CPU),
    ]
    ids = []
    for i, (en, de, st) in enumerate(s):
        ids.append(d.box(en, de, 40 + i * 193, 100, 175, 125, st + "fontSize=12;"))
    for a, b in zip(ids, ids[1:]):
        d.edge(a, b, style=EDGE + FLOW)
    d.box("199 instructions in the trap handler (RTE + yours, up to mret) per popc; 64 popc → 86854 cycles for the counting loop (plain software loop: 14072)",
          "199 Befehle im Trap-Handler (RTE + deiner, bis mret) pro popc; 64 popc → 86854 Takte für die Zählschleife (reine Software-Schleife: 14072)",
          40, 240, 1140, 40, TEXT + "fontSize=13;align=center;")

    d.box("NEORV32 with popc in the CFU (your VHDL change)", "NEORV32 mit popc in der CFU (deine VHDL-Änderung)",
          20, 330, 1180, 190, GROUP)
    t = [
        ("<b>lw</b> a5,0(a1)", "<b>lw</b> a5,0(a1)", CPU),
        ("<b>custom0</b> 0x0007D78B<br>CFU: funct3 = 101 → popc,<br>valid = 1 in the same cycle", "<b>custom0</b> 0x0007D78B<br>CFU: funct3 = 101 → popc,<br>valid = 1 im selben Takt", MEM),
        ("<b>add</b> s0,s0,a5<br>a5 = 0x11 (17)", "<b>add</b> s0,s0,a5<br>a5 = 0x11 (17)", CPU),
    ]
    tid = [d.box(en, de, 40 + i * 300, 380, 230, 80, st + "fontSize=12;") for i, (en, de, st) in enumerate(t)]
    for a, b in zip(tid, tid[1:]):
        d.edge(a, b, style=EDGE + FLOW)
    d.box("no trap · 0 handler instructions<br>64 popc → <b>1222 cycles</b> for the counting loop (19 per word)",
          "keine Ausnahme · 0 Handler-Befehle<br>64 popc → <b>1222 Takte</b> für die Zählschleife (19 pro Wort)",
          940, 380, 240, 80, NOTE)


# =====================================================================================
# H0 — how we got here
# =====================================================================================
# (era, problem en/de, driver?, solution en/de, price en/de, price leads to next problem?)
H0_ROWS = [
    ("1945–48", "Changing the job means<br>rewiring the machine", "Eine neue Aufgabe heißt:<br>die Maschine neu verdrahten", False,
     "<b>Stored program</b>: instructions are data in memory<br><font style='font-size:11px'>EDVAC report 1945 · Manchester Baby 1948</font>",
     "<b>Speicherprogramm</b>: Befehle sind Daten im Speicher<br><font style='font-size:11px'>EDVAC-Bericht 1945 · Manchester Baby 1948</font>",
     "the CPU waits while slow<br>devices work", "die CPU wartet, während langsame<br>Geräte arbeiten", True),
    ("1953–54", None, None, False,
     "<b>Interrupts</b>: the device reports when it's done<br><font style='font-size:11px'>UNIVAC 1103 1953 · DYSEAC 1954</font>",
     "<b>Interrupts</b>: das Gerät meldet, wenn es fertig ist<br><font style='font-size:11px'>UNIVAC 1103 1953 · DYSEAC 1954</font>",
     "every program drives devices<br>and interrupts itself", "jedes Programm bedient Geräte<br>und Interrupts selbst", True),
    ("1956–69", None, None, False,
     "<b>Operating system</b>: one program manages the machine<br><font style='font-size:11px'>GM-NAA I/O 1956 · Unix 1969 · Linux 1991</font>",
     "<b>Betriebssystem</b>: ein Programm verwaltet die Maschine<br><font style='font-size:11px'>GM-NAA I/O 1956 · Unix 1969 · Linux 1991</font>",
     "programs share one machine:<br>one bug can hit all", "Programme teilen eine Maschine:<br>ein Fehler trifft alle", True),
    ("1962", None, None, False,
     "<b>Privilege levels + virtual memory</b>: each program in its own address space<br><font style='font-size:11px'>Atlas 1962</font>",
     "<b>Privilegstufen + virtueller Speicher</b>: jedes Programm im eigenen Adressraum<br><font style='font-size:11px'>Atlas 1962</font>",
     "more memory accesses, and<br>memory is slower than the CPU", "mehr Speicherzugriffe, und der<br>Speicher ist langsamer als die CPU", True),
    ("1965–69", None, None, False,
     "<b>Cache</b>: a small fast copy of recently used memory<br><font style='font-size:11px'>Wilkes 1965 · IBM System/360 Model 85, 1968</font>",
     "<b>Cache</b>: eine kleine, schnelle Kopie des zuletzt genutzten Speichers<br><font style='font-size:11px'>Wilkes 1965 · IBM System/360 Model 85, 1968</font>",
     "copies can disagree; timing<br>depends on history", "Kopien können sich widersprechen;<br>das Timing hängt von der Vorgeschichte ab", False),
    ("1971–74", "A computer is too big and expensive<br>to put inside a product", "Ein Computer ist zu groß und teuer,<br>um in ein Produkt zu passen", True,
     "<b>Microcontroller</b>: CPU, memory, I/O on one chip; <b>bare metal</b><br><font style='font-size:11px'>Intel 4004 1971 · TI TMS1000 1974</font>",
     "<b>Mikrocontroller</b>: CPU, Speicher, I/O auf einem Chip; <b>Bare Metal</b><br><font style='font-size:11px'>Intel 4004 1971 · TI TMS1000 1974</font>",
     "one main loop for every job:<br>deadlines get in each other's way", "eine Hauptschleife für alles:<br>Deadlines kommen sich in die Quere", True),
    ("1980s", None, None, False,
     "<b>RTOS</b>: tasks with priorities, a scheduler on the timer interrupt<br><font style='font-size:11px'>VRTX early 1980s · FreeRTOS ~2003</font>",
     "<b>RTOS</b>: Tasks mit Prioritäten, ein Scheduler am Timer-Interrupt<br><font style='font-size:11px'>VRTX Anfang der 1980er · FreeRTOS ~2003</font>",
     "more code, but every deadline<br>can be calculated", "mehr Code, aber jede Deadline<br>lässt sich berechnen", False),
    ("1994–2011", "One OS kernel, thousands of<br>different boards", "Ein Betriebssystemkern, tausende<br>verschiedene Boards", True,
     "<b>Boot loader + device tree</b>: hardware described as data, not code<br><font style='font-size:11px'>Open Firmware 1994 · PPCBoot 2000 → U-Boot 2002 · Arm Linux 2011</font>",
     "<b>Bootloader + Device Tree</b>: Hardware als Daten beschrieben, nicht als Code<br><font style='font-size:11px'>Open Firmware 1994 · PPCBoot 2000 → U-Boot 2002 · Arm-Linux 2011</font>",
     "a long boot chain of stages<br>that must trust each other", "eine lange Boot-Kette aus Stufen,<br>die einander vertrauen müssen", False),
    ("2001–05", "Clock frequency stops rising:<br>the chip gets too hot", "Die Taktfrequenz steigt nicht mehr:<br>der Chip wird zu heiß", True,
     "<b>Multicore</b>: several CPUs on one chip, sharing memory<br><font style='font-size:11px'>IBM POWER4 2001 · \"The Free Lunch Is Over\" 2005</font>",
     "<b>Multicore</b>: mehrere CPUs auf einem Chip, mit gemeinsamem Speicher<br><font style='font-size:11px'>IBM POWER4 2001 · „The Free Lunch Is Over“ 2005</font>",
     "cache coherency, locks, races;<br>more cores than one system needs", "Cache-Kohärenz, Locks, Races;<br>mehr Kerne, als ein System braucht", True),
    ("1967 · 2003–11", None, None, False,
     "<b>Hypervisor</b>: several operating systems on one machine, isolated<br><font style='font-size:11px'>CP-40 1967 · Popek &amp; Goldberg 1974 · Xen 2003 · VT-x 2005 · Cortex-A15 2010</font>",
     "<b>Hypervisor</b>: mehrere Betriebssysteme auf einer Maschine, isoliert<br><font style='font-size:11px'>CP-40 1967 · Popek &amp; Goldberg 1974 · Xen 2003 · VT-x 2005 · Cortex-A15 2010</font>",
     "two-stage translation,<br>virtual devices, overhead", "zweistufige Übersetzung,<br>virtuelle Geräte, Overhead", False),
    ("2000–18", "One kind of core can't do every job<br>well; fixed hardware can't change", "Eine Art Kern kann nicht alles gut;<br>feste Hardware lässt sich nicht ändern", True,
     "<b>Soft cores, heterogeneous SoCs</b>: CPUs + FPGA logic + accelerators<br><font style='font-size:11px'>Nios 2000 · MicroBlaze 2001 · Zynq-7000 2011 · Versal 2018</font>",
     "<b>Soft-Cores, heterogene SoCs</b>: CPUs + FPGA-Logik + Beschleuniger<br><font style='font-size:11px'>Nios 2000 · MicroBlaze 2001 · Zynq-7000 2011 · Versal 2018</font>",
     "partitioning: which job runs where,<br>and how the parts talk", "Partitionierung: welche Aufgabe wo läuft,<br>und wie die Teile reden", False),
]


@diagram
def h0_chain(d: Diagram):
    d.box("Every solution creates the next problem", "Jede Lösung erzeugt das nächste Problem",
          20, 10, 1180, 36, TITLE)
    hdr = TEXT + "fontStyle=1;fontSize=13;"
    d.box("Era", "Zeit", 20, 52, 110, 24, hdr)
    d.box("Problem", "Problem", 140, 52, 270, 24, hdr)
    d.box("Solution (and its first examples)", "Lösung (und ihre ersten Beispiele)", 450, 52, 440, 24, hdr)
    d.box("Price: what it costs", "Preis: was sie kostet", 930, 52, 270, 24, hdr)
    y0, step, h = 80, 74, 58
    prev = None  # (box id, en, de) of the previous price, if it leads on
    for i, (era, pen, pde, driver, sen, sde, cen, cde, chain) in enumerate(H0_ROWS):
        y = y0 + i * step
        d.box(era, era.replace("1980s", "1980er"), 20, y, 110, h, TEXT + "verticalAlign=middle;fontSize=12;fontStyle=1;")
        if pen is None:  # the price of the row above is this row's problem
            pb = d.box(prev[1], prev[2], 140, y, 270, h, RED + "fontSize=12;")
            d.edge(prev[0], pb, style=EDGE + FLOW + "edgeStyle=orthogonalEdgeStyle;exitX=0.5;exitY=1;entryX=0.5;entryY=0;"
                   "strokeColor=#b85450;strokeWidth=1.5;")
        else:
            pb = d.box(pen, pde, 140, y, 270, h, RED + "fontSize=12;" + ("dashed=1;" if driver else ""))
        sb = d.box(sen, sde, 450, y, 440, h, CPU + "fontSize=12;")
        cb = d.box(cen, cde, 930, y, 270, h, FW + "fontSize=12;")
        d.edge(pb, sb, style=EDGE)
        d.edge(sb, cb, style=EDGE)
        prev = (cb, cen, cde) if chain else None
        if not chain and i + 1 < len(H0_ROWS) and H0_ROWS[i + 1][1] is None:
            raise ValueError("row without problem must follow a chained price")
    d.box("A red arrow: the price becomes the next problem. A <b>dashed problem</b> came from outside: "
          "new technology, physics or a new market.",
          "Ein roter Pfeil: Der Preis wird zum nächsten Problem. Ein <b>gestricheltes Problem</b> kam von außen: "
          "neue Technik, Physik oder ein neuer Markt.",
          140, y0 + len(H0_ROWS) * step, 1060, 30, TEXT + "fontSize=12;")


@diagram
def h0_versal_map(d: Diagram):
    d.box("Where the concepts live on one Versal device", "Wo die Konzepte auf einem Versal-Baustein wohnen",
          20, 10, 1180, 36, TITLE)
    # boot chain strip
    d.box("Boot chain (A6, T1)", "Boot-Kette (A6, T1)", 20, 55, 1180, 85, GROUP)
    steps = [("BootROM<br><font style='font-size:11px'>in the PMC</font>", "BootROM<br><font style='font-size:11px'>im PMC</font>", FW),
             ("PLM<br><font style='font-size:11px'>loads the PDI, PL bitstream</font>", "PLM<br><font style='font-size:11px'>lädt PDI, PL-Bitstream</font>", FW),
             ("TF-A<br><font style='font-size:11px'>EL3</font>", "TF-A<br><font style='font-size:11px'>EL3</font>", FW),
             ("U-Boot<br><font style='font-size:11px'>+ device tree</font>", "U-Boot<br><font style='font-size:11px'>+ Device Tree</font>", FW),
             ("Xen<br><font style='font-size:11px'>EL2, hypervisor</font>", "Xen<br><font style='font-size:11px'>EL2, Hypervisor</font>", XEN),
             ("dom0 Linux<br><font style='font-size:11px'>EL1, operating system</font>", "dom0-Linux<br><font style='font-size:11px'>EL1, Betriebssystem</font>", SW)]
    ids = [d.box(en, de, 40 + i * 195, 85, 170, 45, st + "fontSize=12;") for i, (en, de, st) in enumerate(steps)]
    for a, b in zip(ids, ids[1:]):
        d.edge(a, b, style=EDGE + FLOW)

    d.box("Versal device", "Versal-Baustein", 20, 155, 1180, 430, GROUP)
    d.box("<b>PMC</b>, platform management controller<br>ROM code unit runs the BootROM,<br>then the PLM takes control<br><br>"
          "<i>stored program, boot chain</i>",
          "<b>PMC</b>, Platform Management Controller<br>die ROM-Code-Unit führt das BootROM aus,<br>dann übernimmt der PLM<br><br>"
          "<i>Speicherprogramm, Boot-Kette</i>",
          40, 190, 260, 150, FW + "fontSize=12;")
    d.box("<b>APU</b>: 2 × Cortex-A72 (Armv8-A)<br>own L1 cache per core, shared 1 MB L2,<br>MMU with two stages, EL0–EL3<br><br>"
          "<i>multicore, cache coherency, virtual memory, privilege levels, hypervisor (Xen), operating system (Linux)</i>",
          "<b>APU</b>: 2 × Cortex-A72 (Armv8-A)<br>eigener L1-Cache pro Kern, gemeinsamer 1-MB-L2,<br>MMU mit zwei Stufen, EL0–EL3<br><br>"
          "<i>Multicore, Cache-Kohärenz, virtueller Speicher, Privilegstufen, Hypervisor (Xen), Betriebssystem (Linux)</i>",
          320, 190, 440, 150, CPU + "fontSize=12;")
    d.box("<b>RPU</b>: 2 × Cortex-R5F<br>dual or lock-step,<br>tightly coupled memory (TCM)<br>for deterministic timing<br><br>"
          "<i>bare metal, RTOS, interrupts</i>",
          "<b>RPU</b>: 2 × Cortex-R5F<br>getrennt oder im Lock-Step,<br>eng gekoppelter Speicher (TCM)<br>für deterministisches Timing<br><br>"
          "<i>Bare Metal, RTOS, Interrupts</i>",
          780, 190, 400, 150, CPU + "fontSize=12;")
    d.box("<b>Programmable logic (PL)</b><br>your IP cores with register banks and <font face='Courier New'>irq</font> pins;<br>"
          "soft cores such as MicroBlaze or NEORV32 (C1–C3)<br><br><i>interrupts, memory-mapped I/O, soft cores, custom instructions</i>",
          "<b>Programmierbare Logik (PL)</b><br>deine IP-Cores mit Registerbänken und <font face='Courier New'>irq</font>-Pins;<br>"
          "Soft-Cores wie MicroBlaze oder NEORV32 (C1–C3)<br><br><i>Interrupts, Memory-Mapped I/O, Soft-Cores, eigene Befehle</i>",
          40, 400, 560, 130, PER + "fontSize=12;")
    d.box("<b>AI Engines</b><br>an array of tiles, each with<br>a VLIW vector (SIMD) processor<br><br>"
          "<i>heterogeneous computing: the right core for the job</i>",
          "<b>AI Engines</b><br>ein Feld aus Kacheln, jede mit<br>einem VLIW-Vektor-(SIMD-)Prozessor<br><br>"
          "<i>heterogenes Rechnen: der passende Kern für die Aufgabe</i>",
          620, 400, 560, 130, MEM + "fontSize=12;")
    d.box("interconnect (coherent for APU caches) · DDR memory · GIC interrupt controller",
          "Interconnect (kohärent für die APU-Caches) · DDR-Speicher · GIC-Interrupt-Controller",
          40, 355, 1140, 30, SW + "fontSize=12;")
    d.box("<i>Each italic line names the concepts from the chain diagram that you'll meet in that block.</i>",
          "<i>Jede kursive Zeile nennt die Konzepte aus dem Ketten-Diagramm, die dir in diesem Block begegnen.</i>",
          40, 545, 1140, 30, TEXT + "fontSize=12;align=center;")


# =====================================================================================
# H1 — the cache
# =====================================================================================
@diagram
def h1_lab_setup(d: Diagram):
    d.box("Lab H1: a data cache in front of a slow memory (tb_h1.vhdl)",
          "Labor H1: ein Datencache vor einem langsamen Speicher (tb_h1.vhdl)", 20, 10, 1180, 36, TITLE)
    d.box("neorv32_top", "neorv32_top", 20, 60, 560, 420, GROUP + "fillColor=#ffffff;")
    cpu = d.box("<b>CPU</b> (RV32I)<br>counters: mcycle, minstret,<br>hpm3 = d-cache misses,<br>hpm4 = load/store wait cycles",
                "<b>CPU</b> (RV32I)<br>Zähler: mcycle, minstret,<br>hpm3 = D-Cache-Misses,<br>hpm4 = Lade-/Speicher-Wartetakte",
                40, 100, 240, 100, CPU)
    dc = d.box("<b>D-cache</b><br>32 blocks × 32 bytes = 1 KiB<br>direct-mapped, write-back<br>"
               "<font style='font-size:11px'>DC_BLOCKS, DC_BLOCK</font>",
               "<b>D-Cache</b><br>32 Blöcke × 32 Byte = 1 KiB<br>direkt abgebildet, Write-back<br>"
               "<font style='font-size:11px'>DC_BLOCKS, DC_BLOCK</font>",
               40, 250, 240, 90, MEM)
    d.edge(cpu, dc, "< 0xF000_0000", "< 0xF000_0000", EDGE + "startArrow=block;startFill=1;")
    dec = d.box("<b>bus switch</b><br>IMEM 0x0000_0000, DMEM 0x8000_0000,<br>IO 0xFFE0_0000;<br>everything else → XBUS",
                "<b>Bus-Weiche</b><br>IMEM 0x0000_0000, DMEM 0x8000_0000,<br>IO 0xFFE0_0000;<br>alles andere → XBUS",
                320, 240, 250, 100, SW + "fontSize=12;")
    d.edge(dc, dec, "", "", EDGE + "startArrow=block;startFill=1;")
    d.edge(cpu, dec, "≥ 0xF000_0000: around the cache", "≥ 0xF000_0000: am Cache vorbei",
           ORTHO + "exitX=1;exitY=0.5;entryX=0.5;entryY=0;startArrow=block;startFill=1;dashed=1;", points=((445, 150),))
    gp = d.box("<b>GPIO</b><br>out 31 = done, 30..0 = result<br>out 1..0 = DMA command, in 0 = ack",
               "<b>GPIO</b><br>out 31 = fertig, 30..0 = Ergebnis<br>out 1..0 = DMA-Befehl, in 0 = ack",
               40, 380, 240, 70, PER + "fontSize=12;")
    xb = d.box("<b>XBUS</b> (pipelined Wishbone)<br>one stb per word,<br>bursts for whole blocks",
               "<b>XBUS</b> (Wishbone, pipelined)<br>ein stb pro Wort,<br>Bursts für ganze Blöcke",
               330, 380, 230, 70, SW + "fontSize=12;")
    d.edge(dec, xb)

    d.box("testbench", "Testbench", 640, 60, 560, 420, GROUP)
    mem = d.box("<b>slow memory (\"DRAM\")</b>, 64 KiB<br>first word of an access: <b>LAT = 40</b> cycles<br>"
                "each further word of a burst: 1 cycle<br>"
                "<font style='font-size:11px'>only address bits 15..0 decoded: the same memory<br>at 0x4000_0000 (cached) and 0xF000_0000 (uncached)</font>",
                "<b>langsamer Speicher (\"DRAM\")</b>, 64 KiB<br>erstes Wort eines Zugriffs: <b>LAT = 40</b> Takte<br>"
                "jedes weitere Wort eines Bursts: 1 Takt<br>"
                "<font style='font-size:11px'>nur Adressbits 15..0 dekodiert: derselbe Speicher<br>bei 0x4000_0000 (gecacht) und 0xF000_0000 (ungecacht)</font>",
                680, 330, 480, 120, MEM)
    d.edge(xb, mem, "", "", EDGE + FLOW + "startArrow=block;startFill=1;exitX=1;exitY=0.5;entryX=0;entryY=0.75;")
    dma = d.box("<b>DMA device</b><br>reads or writes the word at 0x100<br>directly in memory: the cache does not see it",
                "<b>DMA-Gerät</b><br>liest oder schreibt das Wort bei 0x100<br>direkt im Speicher: der Cache merkt nichts",
                680, 180, 280, 90, PER)
    d.edge(dma, mem, "", "", EDGE + FLOW + "startArrow=block;startFill=1;strokeColor=#b85450;exitX=0.5;exitY=1;entryX=0.27;entryY=0;")
    d.edge(gp, dma, "command / ack", "Befehl / ack",
           ORTHO + "exitX=0.5;exitY=1;entryX=0;entryY=0.5;startArrow=block;startFill=1;dashed=1;",
           points=((160, 470), (610, 470), (610, 225)))
    d.box("<b>check process</b><br>PASS if result = EXPECT<br>reports the bus traffic:<br>word reads, writes, slow accesses",
                "<b>Prüfprozess</b><br>PASS, wenn Ergebnis = EXPECT<br>meldet den Busverkehr:<br>Lese-, Schreibwörter, langsame Zugriffe",
                980, 180, 200, 90, NOTE)
    d.box("Every load below 0xF000_0000 goes through the cache. A miss fetches the whole block as one burst: "
          "40 cycles for the first word, then one per word.",
          "Jedes Laden unter 0xF000_0000 geht durch den Cache. Ein Miss holt den ganzen Block als einen Burst: "
          "40 Takte für das erste Wort, dann eines pro Wort.",
          680, 95, 500, 60, TEXT + "fontSize=12;")


@diagram
def h1_lookup(d: Diagram):
    d.box("One load, looked up in the cache: address 0x4000_0100",
          "Ein Ladebefehl, im Cache nachgeschlagen: Adresse 0x4000_0100", 20, 10, 1180, 36, TITLE)
    # the address, split into three fields
    d.box("32-bit address", "32-Bit-Adresse", 40, 60, 200, 24, TEXT + "fontStyle=1;")
    tag = d.box("<b>tag</b> · bits 31..10 (22 bits)<br>0x10_0000", "<b>Tag</b> · Bits 31..10 (22 Bit)<br>0x10_0000",
                40, 88, 420, 50, CPU)
    idx = d.box("<b>index</b> · 9..5<br>8", "<b>Index</b> · 9..5<br>8", 460, 88, 130, 50, PER)
    ofs = d.box("<b>offset</b> · 4..0<br>0 = word 0", "<b>Offset</b> · 4..0<br>0 = Wort 0", 590, 88, 130, 50, FW)
    d.box("5 bits index → 2<sup>5</sup> = 32 blocks · 5 bits offset → 2<sup>5</sup> = 32 bytes per block",
          "5 Bit Index → 2<sup>5</sup> = 32 Blöcke · 5 Bit Offset → 2<sup>5</sup> = 32 Byte pro Block",
          40, 142, 700, 24, TEXT + "fontSize=12;")

    # the cache table
    d.box("the cache: 32 rows (blocks)", "der Cache: 32 Zeilen (Blöcke)", 40, 180, 400, 24, TEXT + "fontStyle=1;")
    hdr = [("row", "Zeile", 60), ("V", "V", 40), ("D", "D", 40), ("tag", "Tag", 140), ("data: 8 words = 32 bytes", "Daten: 8 Wörter = 32 Byte", 400)]
    x = 40
    for en, de, w in hdr:
        d.box(en, de, x, 208, w, 26, BAND + "fontSize=12;fillColor=#f5f5f5;align=center;spacingLeft=0;")
        x += w
    rows = [("0", "1", "0", "0x10_0000", "w0 w1 w2 w3 w4 w5 w6 w7", SW),
            ("1", "1", "0", "0x10_0000", "…", SW),
            ("⋮", "", "", "", "", TEXT + "align=center;"),
            ("8", "1", "1", "0x10_0000", "<b>111</b> w1 w2 w3 w4 w5 w6 w7", PER),
            ("⋮", "", "", "", "", TEXT + "align=center;"),
            ("31", "0", "0", "–", "", SW)]
    row8 = None
    y = 234
    for r in rows:
        x = 40
        for (_, _, w), val in zip(hdr, r[:5]):
            b = d.box(val, val, x, y, w, 30, r[5].replace("rounded=1", "rounded=0") + "fontSize=12;")
            if r[0] == "8" and w == 60:
                row8 = b
            if r[0] == "8" and w == 140:
                tag8 = b
            x += w
        y += 30
    d.edge(idx, row8, "selects row 8", "wählt Zeile 8",
           ORTHO + FLOW + "exitX=0.5;exitY=1;entryX=0;entryY=0.5;strokeColor=#d79b00;", points=((525, 175), (20, 175), (20, 339)))

    cmp_ = d.box("<b>=</b>", "<b>=</b>", 820, 160, 60, 60, CPU + "ellipse;fontSize=22;")
    d.edge(tag, cmp_, "address tag", "Adress-Tag", ORTHO + "exitX=0.5;exitY=0;entryX=0.5;entryY=0;", points=((250, 52), (850, 52)))
    d.edge(tag8, cmp_, "stored tag", "gespeicherter Tag", ORTHO + "exitX=0.5;exitY=1;entryX=0.5;entryY=1;",
           points=((250, 369), (850, 369)))
    hit = d.box("<b>hit</b> (V = 1 and tags equal)<br>the word comes from the cache:<br>about 1 extra cycle",
                "<b>Hit</b> (V = 1 und Tags gleich)<br>das Wort kommt aus dem Cache:<br>etwa 1 Takt mehr",
                940, 100, 250, 80, MEM)
    miss = d.box("<b>miss</b><br>1. block dirty (D = 1)? write it back first<br>2. fetch the new block: one burst,<br>"
                 "40 + 7 cycles<br>3. set tag, V = 1, D = 0",
                 "<b>Miss</b><br>1. Block dirty (D = 1)? erst zurückschreiben<br>2. neuen Block holen: ein Burst,<br>"
                 "40 + 7 Takte<br>3. Tag setzen, V = 1, D = 0",
                 940, 210, 250, 110, RED)
    d.edge(cmp_, hit, "yes", "ja", EDGE + "exitX=1;exitY=0.3;")
    d.edge(cmp_, miss, "no", "nein", EDGE + "exitX=1;exitY=0.7;")
    d.box("<b>V</b> = valid: the row holds a copy · <b>D</b> = dirty: the copy was written and memory is out of date",
          "<b>V</b> = valid: die Zeile hält eine Kopie · <b>D</b> = dirty: die Kopie wurde beschrieben, der Speicher ist veraltet",
          40, 430, 760, 24, TEXT + "fontSize=12;")
    d.box("0x4000_0500 has the same index 8 (tag 0x10_0001). In a direct-mapped cache only one of the two "
          "addresses fits at a time: they evict each other (step 3B).",
          "0x4000_0500 hat denselben Index 8 (Tag 0x10_0001). In einem direkt abgebildeten Cache passt immer nur "
          "eine der beiden Adressen: sie verdrängen sich gegenseitig (Schritt 3B).",
          940, 340, 250, 90, NOTE + "fillColor=#fff2cc;strokeColor=#d6b656;")


# =====================================================================================
# H2 — bare metal vs. RTOS
# =====================================================================================
H2_SCALE = 0.135   # pixels per clock cycle
H2_X0 = 250        # x of cycle 0


def _h2_seg(d, y, t0, t1, en, de, style):
    return d.box(en, de, H2_X0 + t0 * H2_SCALE, y, (t1 - t0) * H2_SCALE, 34, style + "fontSize=11;rounded=0;")


@diagram
def h2_timeline(d: Diagram):
    d.box("One slow event at cycle 0, one fast event at cycle 1000: who answers when?",
          "Ein langsames Ereignis bei Takt 0, ein schnelles bei Takt 1000: wer antwortet wann?", 20, 10, 1180, 36, TITLE)
    # time axis
    for t in range(0, 7001, 1000):
        x = H2_X0 + t * H2_SCALE
        d.box(f"{t}", f"{t}", x - 25, 56, 50, 18, TEXT + "fontSize=11;align=center;")
    # event lines
    d.line(H2_X0, 76, H2_X0, 520, "", "", "endArrow=none;html=1;dashed=1;strokeColor=#d79b00;strokeWidth=2;")
    d.line(H2_X0 + 1000 * H2_SCALE, 76, H2_X0 + 1000 * H2_SCALE, 520, "", "",
           "endArrow=none;html=1;dashed=1;strokeColor=#b85450;strokeWidth=2;")
    d.box("<font color='#d79b00'><b>slow event</b></font>", "<font color='#d79b00'><b>langsames Ereignis</b></font>",
          H2_X0 - 60, 520, 120, 20, TEXT + "fontSize=11;align=center;")
    d.box("<font color='#b85450'><b>fast event</b> (deadline 2500)</font>", "<font color='#b85450'><b>schnelles Ereignis</b> (Deadline 2500)</font>",
          H2_X0 + 1000 * H2_SCALE - 90, 520, 180, 20, TEXT + "fontSize=11;align=center;")

    BG, SLOW, FAST, ISR, OS = SW, PER, MEM, FW, XEN
    rows = [
        ("<b>1 · super-loop</b><br>no interrupts", "<b>1 · Super-Loop</b><br>keine Interrupts",
         [(0, 300, "bg", "bg", BG), (300, 3340, "slow work (polled)", "langsame Arbeit (gepollt)", SLOW),
          (3340, 3860, "bg", "bg", BG), (3860, 3950, "", "", FAST), (3950, 4470, "bg", "bg", BG)],
         "fast: ≈ 2900", "schnell: ≈ 2900"),
        ("<b>2 · interrupts</b><br>all work in the handler", "<b>2 · Interrupts</b><br>alles im Handler",
         [(0, 300, "entry", "Eintritt", ISR), (300, 3340, "slow work in the handler (interrupts off)", "langsame Arbeit im Handler (Interrupts aus)", SLOW),
          (3340, 3640, "", "", ISR), (3640, 3700, "", "", FAST), (3700, 4200, "bg", "bg", BG)],
         "fast: ≈ 2700", "schnell: ≈ 2700"),
        ("<b>3 · interrupts + deferred</b><br>handler sets a flag", "<b>3 · Interrupts + verschoben</b><br>Handler setzt ein Flag",
         [(0, 300, "flag", "Flag", ISR), (300, 520, "bg", "bg", BG), (520, 1000, "slow", "langsam", SLOW),
          (1000, 1340, "", "", ISR), (1340, 1400, "", "", FAST), (1400, 4000, "slow work, continued", "langsame Arbeit, weiter", SLOW),
          (4000, 4500, "bg", "bg", BG)],
         "fast: ≈ 400", "schnell: ≈ 400"),
        ("<b>4 · FreeRTOS</b><br>three tasks", "<b>4 · FreeRTOS</b><br>drei Tasks",
         [(0, 1300, "handler + switch to slow", "Handler + Wechsel zu slow", OS), (1300, 2600, "handler + switch to fast", "Handler + Wechsel zu fast", OS),
          (2600, 2680, "", "", FAST), (2680, 3900, "fast blocks", "fast blockiert", OS),
          (3900, 6940, "slow task", "Task slow", SLOW), (6940, 7000, "", "", BG)],
         "fast: ≈ 1700", "schnell: ≈ 1700"),
    ]
    y = 90
    for en, de, segs, len_en, len_de in rows:
        d.box(en, de, 20, y, 220, 50, TEXT + "fontSize=12;verticalAlign=middle;")
        for t0, t1, sen, sde, st in segs:
            _h2_seg(d, y + 8, t0, t1, sen, sde, st)
        # where the fast answer happens: the green segment
        fa = [s for s in segs if s[4] is FAST][0]
        xa = H2_X0 + fa[0] * H2_SCALE
        d.line(H2_X0 + 1000 * H2_SCALE, y + 50, xa, y + 50, len_en, len_de,
               EDGE + FLOW + "strokeColor=#b85450;strokeWidth=2;fontSize=11;fontColor=#b85450;")
        y += 105
    legend = [("background work", "Hintergrundarbeit", BG), ("slow work", "langsame Arbeit", SLOW),
              ("fast answer", "schnelle Antwort", FAST), ("interrupt handler", "Interrupt-Handler", ISR),
              ("RTOS: save, notify, switch, restore", "RTOS: sichern, benachrichtigen, wechseln, wiederherstellen", OS)]
    x = 250
    for en, de, st in legend:
        d.box(en, de, x, 550, 175 if st is not OS else 300, 24, st + "fontSize=11;rounded=0;")
        x += 185
    d.box("Schematic, with the lab's measured costs: slow work 3036 cycles, background unit 516, handler entry about 300, "
          "RTOS wake-up about 1300, blocking about 1200. Red arrow: how long the fast event waited.",
          "Schematisch, mit den im Lab gemessenen Kosten: langsame Arbeit 3036 Takte, Hintergrund-Einheit 516, Handler-Eintritt etwa 300, "
          "RTOS-Aufwecken etwa 1300, Blockieren etwa 1200. Roter Pfeil: wie lange das schnelle Ereignis gewartet hat.",
          20, 585, 1180, 36, TEXT + "fontSize=12;")


@diagram
def h2_rtos_path(d: Diagram):
    d.box("A fast event through FreeRTOS on NEORV32: from the GPIO edge to the answer (instruction trace, clock cycles)",
          "Ein schnelles Ereignis durch FreeRTOS auf NEORV32: von der GPIO-Flanke bis zur Antwort (Befehls-Trace, Taktzyklen)",
          20, 10, 1180, 36, TITLE)
    d.box("wake-up: about 1330 cycles (measured minimum: 1333)", "Aufwecken: etwa 1330 Takte (gemessenes Minimum: 1333)",
          20, 60, 1180, 200, GROUP)
    s = [
        ("<b>trap entry</b><br>save 31 registers<br>on the task's stack<br><b>≈ 200</b>", "<b>Trap-Eintritt</b><br>31 Register auf den<br>Stack des Tasks<br><b>≈ 200</b>", FW),
        ("<b>dispatch</b><br>not the timer →<br>application handler,<br>read + clear GPIO<br><b>≈ 180</b>", "<b>Verteilen</b><br>nicht der Timer →<br>Application-Handler,<br>GPIO lesen + löschen<br><b>≈ 180</b>", FW),
        ("<b>vTaskNotify-<br>GiveFromISR</b><br>task: blocked → ready<br><b>≈ 280</b>", "<b>vTaskNotify-<br>GiveFromISR</b><br>Task: blockiert → bereit<br><b>≈ 280</b>", XEN),
        ("<b>vTaskSwitchContext</b><br>highest ready priority<br>(count leading zeros)<br><b>≈ 230</b>", "<b>vTaskSwitchContext</b><br>höchste bereite Priorität<br>(führende Nullen zählen)<br><b>≈ 230</b>", XEN),
        ("<b>restore</b><br>31 registers of the<br>fast task, mret<br><b>≈ 230</b>", "<b>Wiederherstellen</b><br>31 Register des<br>Tasks fast, mret<br><b>≈ 230</b>", FW),
        ("<b>ulTaskNotifyTake</b><br>returns in the task<br><b>≈ 120</b><br>then the answer: <b>≈ 90</b>", "<b>ulTaskNotifyTake</b><br>kehrt im Task zurück<br><b>≈ 120</b><br>dann die Antwort: <b>≈ 90</b>", MEM),
    ]
    ids = [d.box(en, de, 40 + i * 193, 100, 175, 125, st + "fontSize=12;") for i, (en, de, st) in enumerate(s)]
    for a, b in zip(ids, ids[1:]):
        d.edge(a, b, style=EDGE + FLOW)
    d.box("and back: the task calls ulTaskNotifyTake again, has nothing to do and blocks (lists, then a yield by ecall = another trap): about 1200 cycles",
          "und zurück: der Task ruft wieder ulTaskNotifyTake, hat nichts zu tun und blockiert (Listen, dann ein Yield per ecall = noch ein Trap): etwa 1200 Takte",
          40, 230, 1140, 24, TEXT + "fontSize=12;align=center;")

    d.box("answered in the handler (-DANSWER_IN_ISR): about 460 cycles", "im Handler beantwortet (-DANSWER_IN_ISR): etwa 460 Takte",
          20, 280, 1180, 150, GROUP)
    t = [("<b>trap entry</b><br>save 31 registers<br><b>≈ 200</b>", "<b>Trap-Eintritt</b><br>31 Register sichern<br><b>≈ 200</b>", FW),
         ("<b>dispatch</b>, read GPIO,<br><b>answer</b> at once<br><b>≈ 260</b>", "<b>Verteilen</b>, GPIO lesen,<br><b>sofort antworten</b><br><b>≈ 260</b>", MEM),
         ("<b>restore</b>, mret<br>back to the interrupted task", "<b>Wiederherstellen</b>, mret<br>zurück zum unterbrochenen Task", FW)]
    tid = [d.box(en, de, 40 + i * 300, 320, 230, 80, st + "fontSize=12;") for i, (en, de, st) in enumerate(t)]
    for a, b in zip(tid, tid[1:]):
        d.edge(a, b, style=EDGE + FLOW)
    d.box("no task switch on the urgent path; the RTOS still schedules the slow work and the background",
          "kein Task-Wechsel auf dem dringenden Pfad; das RTOS plant weiter die langsame Arbeit und den Hintergrund",
          940, 320, 240, 80, NOTE)


# =====================================================================================
# H3 — multicore
# =====================================================================================
@diagram
def h3_lab_setup(d: Diagram):
    d.box("Lab H3: NEORV32 with two cores (DUAL_CORE_EN), one bus, one memory (tb_h3.vhdl)",
          "Labor H3: NEORV32 mit zwei Kernen (DUAL_CORE_EN), ein Bus, ein Speicher (tb_h3.vhdl)", 20, 10, 1180, 36, TITLE)
    d.box("neorv32_top", "neorv32_top", 20, 60, 900, 480, GROUP + "fillColor=#ffffff;")
    cores = []
    for i, x in enumerate((50, 500)):
        c = d.box(f"<b>core {i}</b> (RV32IMAC)<br>own registers, own mcycle<br>"
                  + ("starts at reset, runs main()" if i == 0 else "sleeps until core 0<br>calls neorv32_smp_launch()"),
                  f"<b>Kern {i}</b> (RV32IMAC)<br>eigene Register, eigenes mcycle<br>"
                  + ("startet beim Reset, führt main() aus" if i == 0 else "schläft, bis Kern 0<br>neorv32_smp_launch() aufruft"),
                  x, 100, 370, 80, CPU)
        ic = d.box("<b>I-cache</b><br>32 × 32 B", "<b>I-Cache</b><br>32 × 32 B", x, 220, 170, 60, MEM + "dashed=1;")
        dc = d.box("<b>D-cache</b><br>32 × 32 B, write-back", "<b>D-Cache</b><br>32 × 32 B, Write-back",
                   x + 200, 220, 170, 60, MEM + "dashed=1;")
        d.edge(c, ic, "", "", EDGE + "exitX=0.23;exitY=1;startArrow=block;startFill=1;")
        d.edge(c, dc, "", "", EDGE + "exitX=0.77;exitY=1;startArrow=block;startFill=1;")
        cores.append((c, ic, dc))
    # no snooping between the two data caches
    d.line(420, 250, 500, 250, "", "", "endArrow=none;html=1;dashed=1;strokeWidth=2;strokeColor=#b85450;")
    d.box("<font color='#b85450'><b>✗</b> no snooping</font>", "<font color='#b85450'><b>✗</b> kein Snooping</font>",
          400, 255, 120, 22, TEXT + "fontSize=11;align=center;")
    arb = d.box("<b>bus arbiter</b>, round-robin: one access at a time", "<b>Bus-Arbiter</b>, Round-Robin: ein Zugriff nach dem anderen",
                50, 330, 820, 40, SW + "fontSize=13;")
    for c, ic, dc in cores:
        d.edge(ic, arb, "", "", EDGE + FLOW + "startArrow=block;startFill=1;")
        d.edge(dc, arb, "", "", EDGE + FLOW + "startArrow=block;startFill=1;")
    im = d.box("<b>IMEM</b> 32 KiB<br>0x0000_0000: the program", "<b>IMEM</b> 32 KiB<br>0x0000_0000: das Programm", 50, 420, 250, 60, MEM)
    dm = d.box("<b>DMEM</b> 16 KiB<br>0x8000_0000: data, both stacks", "<b>DMEM</b> 16 KiB<br>0x8000_0000: Daten, beide Stacks", 335, 420, 250, 60, MEM)
    io = d.box("<b>IO</b>: GPIO, UART0,<br>CLINT (wakes core 1)", "<b>IO</b>: GPIO, UART0,<br>CLINT (weckt Kern 1)", 620, 420, 250, 60, PER)
    for t in (im, dm, io):
        d.edge(arb, t, "", "", EDGE + "startArrow=block;startFill=1;")
    d.box("CACHES=1 adds the dashed caches. CACHES=0: every fetch, load and store goes straight to the arbiter.",
          "CACHES=1 fügt die gestrichelten Caches hinzu. CACHES=0: jeder Fetch, jedes Laden und Speichern geht direkt zum Arbiter.",
          50, 495, 840, 30, TEXT + "fontSize=12;")

    d.box("testbench", "Testbench", 950, 380, 250, 160, GROUP)
    d.box("<b>check process</b><br>GPIO out 31 = done,<br>30..0 = result<br>PASS if result = EXPECT",
          "<b>Prüfprozess</b><br>GPIO out 31 = fertig,<br>30..0 = Ergebnis<br>PASS, wenn Ergebnis = EXPECT",
          970, 420, 210, 90, NOTE)
    d.box("Atomics (amoadd, amoswap, lr/sc) go past the D-cache to memory: a dirty copy of that block is written back "
          "and dropped first.",
          "Atomare Befehle (amoadd, amoswap, lr/sc) gehen am D-Cache vorbei zum Speicher: eine dirty Kopie dieses Blocks wird "
          "vorher zurückgeschrieben und verworfen.",
          950, 70, 250, 120, NOTE)
    d.box("fence rw,rw: write back every dirty block, then drop every block of this core's D-cache.",
          "fence rw,rw: jeden dirty Block zurückschreiben, dann jeden Block im D-Cache dieses Kerns verwerfen.",
          950, 210, 250, 100, NOTE)


@diagram
def h3_message_passing(d: Diagram):
    d.box("Core 0 writes data = 42, then flag = 1. Where are the values when core 1 looks? (CACHES=1)",
          "Kern 0 schreibt data = 42, dann flag = 1. Wo stehen die Werte, wenn Kern 1 nachsieht? (CACHES=1)",
          20, 10, 1180, 36, TITLE)
    cols = [("core 0's D-cache", "D-Cache von Kern 0", 240, 200), ("memory (DMEM)", "Speicher (DMEM)", 540, 200),
            ("core 1's D-cache", "D-Cache von Kern 1", 840, 230)]
    for en, de, x, w in cols:
        d.box(en, de, x, 56, w, 24, TEXT + "fontStyle=1;align=center;")
    d.box("core 1 reads", "Kern 1 liest", 1090, 56, 110, 24, TEXT + "fontStyle=1;align=center;")
    OLD = RED + "fontSize=12;"
    NEW = MEM + "fontSize=12;"
    NONE = SW + "fontSize=12;dashed=1;fontColor=#999999;"
    rows = [
        ("<b>MODE 0</b><br>no fences", "<b>MODE 0</b><br>keine Fences",
         ("data = 42, flag = 1<br>(dirty: still only here)", "data = 42, flag = 1<br>(dirty: nur hier)", NEW),
         ("data = 0, flag = 0", "data = 0, flag = 0", OLD),
         ("flag = 0<br>(old copy, never re-read)", "flag = 0<br>(alte Kopie, nie neu gelesen)", OLD),
         "9999<br>never sees the flag", "9999<br>sieht das Flag nie", OLD, ()),
        ("<b>MODE 1</b><br>fence w,w on core 0", "<b>MODE 1</b><br>fence w,w auf Kern 0",
         ("clean", "clean", NONE),
         ("data = 42, flag = 1", "data = 42, flag = 1", NEW),
         ("flag = 0<br>(old copy, never re-read)", "flag = 0<br>(alte Kopie, nie neu gelesen)", OLD),
         "9999<br>never sees the flag", "9999<br>sieht das Flag nie", OLD, ("wb",)),
        ("<b>MODE 2</b><br>fence w,w on core 0,<br>fence r,r on core 1", "<b>MODE 2</b><br>fence w,w auf Kern 0,<br>fence r,r auf Kern 1",
         ("clean", "clean", NONE),
         ("data = 42, flag = 1", "data = 42, flag = 1", NEW),
         ("dropped on every loop:<br>flag, then data from memory", "bei jedem Durchlauf verworfen:<br>flag, dann data aus dem Speicher", NEW),
         "42", "42", NEW, ("wb", "rd")),
        ("<b>MODE 3</b><br>flag by amoswap / amoadd,<br>no fences", "<b>MODE 3</b><br>flag per amoswap / amoadd,<br>keine Fences",
         ("data = 42<br>(dirty: still only here)", "data = 42<br>(dirty: nur hier)", NEW),
         ("data = 0, <b>flag = 1</b>", "data = 0, <b>flag = 1</b>", OLD),
         ("flag by amoadd: from memory<br>data: miss, from memory", "flag per amoadd: aus dem Speicher<br>data: Miss, aus dem Speicher", SW + "fontSize=12;"),
         "0<br>flag seen, old data", "0<br>Flag gesehen, alte Daten", OLD, ("amo",)),
    ]
    y = 90
    for en, de, c0, mem, c1, ren, rde, rst, arrows in rows:
        d.box(en, de, 20, y, 220, 80, TEXT + "fontSize=12;verticalAlign=middle;")
        b0 = d.box(c0[0], c0[1], 240, y + 10, 200, 60, c0[2])
        bm = d.box(mem[0], mem[1], 540, y + 10, 200, 60, mem[2])
        b1 = d.box(c1[0], c1[1], 840, y + 10, 230, 60, c1[2])
        d.box(ren, rde, 1090, y + 10, 110, 60, rst)
        if "wb" in arrows:
            d.edge(b0, bm, "write-back", "zurückschreiben", EDGE + FLOW + "fontSize=11;")
        if "rd" in arrows:
            d.edge(bm, b1, "re-read", "neu lesen", EDGE + FLOW + "fontSize=11;")
        if "amo" in arrows:
            d.edge(b0, bm, "flag: amo", "flag: amo", EDGE + FLOW + "fontSize=11;dashed=1;")
            d.edge(bm, b1, "", "", EDGE + FLOW + "fontSize=11;")
        y += 100
    d.box("Green: the new value. Red: an old value that a core is about to use. "
          "Coherence needs both sides: the writer publishes (fence w,w = release), the reader drops its old copies (fence r,r = acquire).",
          "Grün: der neue Wert. Rot: ein alter Wert, den ein Kern gleich benutzt. "
          "Kohärenz braucht beide Seiten: der Schreiber veröffentlicht (fence w,w = Release), der Leser verwirft seine alten Kopien (fence r,r = Acquire).",
          20, 495, 1180, 40, TEXT + "fontSize=12;")


@diagram
def h3_false_sharing(d: Diagram):
    d.box("Two counters in one 32-byte block: a write-back carries the whole block",
          "Zwei Zähler in einem 32-Byte-Block: ein Zurückschreiben trägt den ganzen Block",
          20, 10, 1180, 36, TITLE)
    lanes = [("core 0<br>(increments a)", "Kern 0<br>(erhöht a)", 90), ("memory<br>block 0x8000_0020", "Speicher<br>Block 0x8000_0020", 230),
             ("core 1<br>(increments b)", "Kern 1<br>(erhöht b)", 370)]
    for en, de, y in lanes:
        d.box(en, de, 20, y, 150, 60, TEXT + "fontSize=13;fontStyle=1;verticalAlign=middle;")
        d.line(180, y + 30, 1190, y + 30, "", "", "endArrow=none;html=1;strokeColor=#cccccc;strokeWidth=1;")
    B = "rounded=0;whiteSpace=wrap;html=1;fontSize=12;"
    m0 = d.box("a = 5 | b = 7", "a = 5 | b = 7", 190, 240, 130, 40, B + "fillColor=#d5e8d4;strokeColor=#82b366;")
    r0 = d.box("① miss: copy<br>a = 5 | b = 7", "① Miss: Kopie<br>a = 5 | b = 7", 360, 95, 150, 50, B + "fillColor=#dae8fc;strokeColor=#6c8ebf;")
    r1 = d.box("① miss: copy<br>a = 5 | b = 7", "① Miss: Kopie<br>a = 5 | b = 7", 360, 375, 150, 50, B + "fillColor=#dae8fc;strokeColor=#6c8ebf;")
    d.edge(m0, r0, "", "", EDGE + FLOW + "exitX=1;exitY=0.3;entryX=0;entryY=0.5;")
    d.edge(m0, r1, "", "", EDGE + FLOW + "exitX=1;exitY=0.7;entryX=0;entryY=0.5;")
    w0 = d.box("② a++ in the cache<br><b>a = 6</b> | b = 7", "② a++ im Cache<br><b>a = 6</b> | b = 7", 560, 95, 150, 50, B + "fillColor=#ffe6cc;strokeColor=#d79b00;")
    w1 = d.box("② b++ in the cache<br>a = 5 | <b>b = 8</b>", "② b++ im Cache<br>a = 5 | <b>b = 8</b>", 560, 375, 150, 50, B + "fillColor=#ffe6cc;strokeColor=#d79b00;")
    d.edge(r0, w0)
    d.edge(r1, w1)
    m1 = d.box("③ fence: <b>a = 6</b> | b = 7", "③ fence: <b>a = 6</b> | b = 7", 760, 240, 170, 40, B + "fillColor=#d5e8d4;strokeColor=#82b366;")
    m2 = d.box("④ fence: a = <b>5</b> | <b>b = 8</b>", "④ fence: a = <b>5</b> | <b>b = 8</b>", 990, 240, 190, 40, B + "fillColor=#f8cecc;strokeColor=#b85450;")
    d.edge(w0, m1, "whole block", "ganzer Block", EDGE + FLOW + "exitX=1;exitY=0.5;entryX=0.5;entryY=0;", )
    d.edge(w1, m2, "whole block, with the old a", "ganzer Block, mit dem alten a",
           ORTHO + FLOW + "exitX=1;exitY=0.5;entryX=0.5;entryY=1;strokeColor=#b85450;", points=((1085, 400),))
    d.edge(m1, m2, "", "", EDGE + "dashed=1;")
    d.box("<b>a's increment is lost</b>, although core 1 never wrote a. Without coherence that is wrong data. "
          "With coherent caches (Cortex-A72, x86) the result is right, but the block travels between the cores on every "
          "write: <b>false sharing</b>, a slowdown. The fix is the same: put data that different cores write into "
          "different blocks (PAD=1).",
          "<b>Die Erhöhung von a geht verloren</b>, obwohl Kern 1 a nie geschrieben hat. Ohne Kohärenz sind das falsche Daten. "
          "Mit kohärenten Caches (Cortex-A72, x86) stimmt das Ergebnis, aber der Block wandert bei jedem Schreiben zwischen den "
          "Kernen: <b>False Sharing</b>, eine Bremse. Die Abhilfe ist dieselbe: Daten, die verschiedene Kerne schreiben, in "
          "verschiedene Blöcke legen (PAD=1).",
          20, 460, 1180, 60, TEXT + "fontSize=12;")


# =====================================================================================
# H4 — the hypervisor
# =====================================================================================
@diagram
def h4_lab_setup(d: Diagram):
    d.box("Lab H4: a monitor in machine mode, two guests in user mode, PMP in between",
          "Labor H4: ein Monitor im Machine-Mode, zwei Gäste im User-Mode, PMP dazwischen",
          20, 10, 1180, 36, TITLE)
    # privilege levels on the left
    d.box("<b>user mode (U)</b>", "<b>User-Mode (U)</b>", 20, 70, 160, 30, TEXT + "fontSize=13;")
    ga = d.box("<b>guest A</b><br>its own registers (saved in its struct vm),<br>its stack in its page",
               "<b>Gast A</b><br>eigene Register (gesichert in seiner struct vm),<br>sein Stack in seiner Seite",
               20, 105, 270, 80, CPU)
    gb = d.box("<b>guest B</b><br>the same, in its own page",
               "<b>Gast B</b><br>dasselbe, in seiner eigenen Seite",
               310, 105, 220, 80, CPU)
    d.box("<b>machine mode (M)</b>", "<b>Machine-Mode (M)</b>", 20, 300, 200, 30, TEXT + "fontSize=13;")
    mon = d.box("<b>monitor</b> (fw/monitor.c, fw/entry.S)<br>save guest → <b>hv_trap()</b> → restore a guest, mret<br>"
                "hypercalls · UART emulation · virtual time · time slices · PMP switch",
                "<b>Monitor</b> (fw/monitor.c, fw/entry.S)<br>Gast sichern → <b>hv_trap()</b> → einen Gast wiederherstellen, mret<br>"
                "Hypercalls · UART-Emulation · virtuelle Zeit · Zeitscheiben · PMP-Wechsel",
                20, 335, 510, 80, XEN)
    exits = [("ecall<br><b>hypercall</b>", "ecall<br><b>Hypercall</b>", 25),
             ("load/store fault<br><b>device or attack</b>", "Lade-/Speicherfehler<br><b>Gerät oder Angriff</b>", 145),
             ("illegal instruction<br><b>csrr cycle</b>", "illegaler Befehl<br><b>csrr cycle</b>", 265),
             ("timer interrupt<br><b>slice over</b>", "Timer-Interrupt<br><b>Scheibe vorbei</b>", 385)]
    for en, de, x in exits:
        d.box(en, de, x, 210, 112, 50, RED + "fontSize=11;")
        d.line(x + 56, 187, x + 56, 208, "", "", "endArrow=none;html=1;strokeWidth=2;dashed=1;strokeColor=#b85450;")
        d.line(x + 56, 262, x + 56, 333, "", "", EDGE + FLOW + "strokeColor=#b85450;")
    d.box("<b>red: exits</b>, the only ways from a guest into the monitor",
          "<b>rot: Exits</b>, die einzigen Wege von einem Gast in den Monitor",
          20, 420, 510, 22, TEXT + "fontSize=11;")
    d.line(515, 333, 515, 187, "", "", EDGE + "strokeColor=#9673a6;")
    d.box("<font color='#9673a6'><b>mret</b></font>", "<font color='#9673a6'><b>mret</b></font>", 520, 240, 50, 20, TEXT + "fontSize=11;")

    # memory map on the right
    d.box("memory map, and what PMP lets <b>user mode</b> do", "Speicherkarte, und was PMP dem <b>User-Mode</b> erlaubt",
          600, 60, 600, 30, TEXT + "fontSize=13;")
    rows = [("0x0000_0000", "<b>IMEM</b> 32 KiB: monitor and guest code", "<b>IMEM</b> 32 KiB: Code von Monitor und Gästen", "read, execute (PMP region 0)", "lesen, ausführen (PMP-Region 0)", MEM),
            ("0x8000_0000", "<b>DMEM</b> 16 KiB: the monitor's data, struct vm, stacks", "<b>DMEM</b> 16 KiB: Daten des Monitors, struct vm, Stacks", "nothing", "nichts", RED),
            ("0x8000_4000", "<b>guest A's page</b> 8 KiB", "<b>Seite von Gast A</b> 8 KiB", "read, write while A runs (regions 1-2)", "lesen, schreiben, solange A läuft (Regionen 1-2)", CPU),
            ("0x8000_6000", "<b>guest B's page</b> 8 KiB", "<b>Seite von Gast B</b> 8 KiB", "read, write while B runs (regions 1-2)", "lesen, schreiben, solange B läuft (Regionen 1-2)", CPU),
            ("0xFFE0_0000", "<b>IO</b>: UART0, GPIO, CLINT", "<b>IO</b>: UART0, GPIO, CLINT", "nothing", "nichts", RED)]
    y = 100
    for addr, en, de, pen, pde, st in rows:
        d.box(addr, addr, 600, y, 100, 50, TEXT + "fontSize=11;verticalAlign=middle;fontFamily=monospace;")
        d.box(en, de, 700, y, 270, 50, st + "fontSize=12;rounded=0;")
        d.box(pen, pde, 980, y, 220, 50, TEXT + "fontSize=12;verticalAlign=middle;")
        y += 60
    d.box("On every switch from A to B the monitor rewrites PMP regions 1-2: the guest's view of memory changes with the guest. "
          "Machine mode is not restricted by these regions.",
          "Bei jedem Wechsel von A zu B schreibt der Monitor die PMP-Regionen 1-2 neu: Die Sicht des Gasts auf den Speicher wechselt mit dem Gast. "
          "Der Machine-Mode ist durch diese Regionen nicht eingeschränkt.",
          600, 405, 600, 45, TEXT + "fontSize=12;")
    d.box("testbench: GPIO bit 31 = done, 30..0 = result, PASS if result = EXPECT",
          "Testbench: GPIO-Bit 31 = fertig, 30..0 = Ergebnis, PASS, wenn Ergebnis = EXPECT",
          20, 442, 510, 24, TEXT + "fontSize=11;")


@diagram
def h4_exit_cost(d: Diagram):
    d.box("What an exit costs: one null hypercall, and one character printed four ways (measured, clock cycles)",
          "Was ein Exit kostet: ein leerer Hypercall, und ein Zeichen auf vier Arten ausgegeben (gemessen, Taktzyklen)",
          20, 10, 1180, 36, TITLE)
    S = 1.2   # pixels per cycle
    x0 = 40
    parts = [(350, "<b>in</b>: trap, save 31 registers,<br>monitor stack, read the cause<br><b>350</b>",
              "<b>rein</b>: Trap, 31 Register sichern,<br>Monitor-Stack, Ursache lesen<br><b>350</b>", FW),
             (74, "<b>work</b><br><b>74</b>", "<b>Arbeit</b><br><b>74</b>", MEM),
             (235, "<b>out</b>: restore 31 registers,<br>mret<br><b>235</b>",
              "<b>raus</b>: 31 Register<br>wiederherstellen, mret<br><b>235</b>", FW)]
    x = x0
    prev = None
    for c, en, de, st in parts:
        b = d.box(en, de, x, 70, c * S, 70, st + "fontSize=11;rounded=0;")
        x += c * S
    d.box("one null hypercall from guest A: 659 cycles, 89 % of them the world switch itself",
          "ein leerer Hypercall von Gast A: 659 Takte, 89 % davon der Weltwechsel selbst",
          x0, 145, 800, 24, TEXT + "fontSize=12;")

    d.box("one character for a guest, cycles per character", "ein Zeichen für einen Gast, Takte pro Zeichen",
          x0, 200, 700, 24, TEXT + "fontSize=13;fontStyle=1;")
    bars = [("native: the monitor writes the UART", "nativ: der Monitor schreibt den UART", 67, MEM),
            ("emulated: the guest's driver, 2 exits (lw CTRL, sw DATA)", "emuliert: der Treiber des Gasts, 2 Exits (lw CTRL, sw DATA)", 1528, RED),
            ("paravirtual: one hypercall per character", "paravirtuell: ein Hypercall pro Zeichen", 820, PER),
            ("paravirtual, batched: one hypercall per line", "paravirtuell, gebündelt: ein Hypercall pro Zeile", 224, CPU)]
    y = 235
    S2 = 0.55
    for en, de, c, st in bars:
        d.box(en, de, x0, y, 360, 40, TEXT + "fontSize=12;verticalAlign=middle;")
        d.box(f"<b>{c}</b>", f"<b>{c}</b>", x0 + 370, y + 5, max(c * S2, 40), 30, st + "fontSize=12;rounded=0;align=left;spacingLeft=6;")
        y += 50
    d.box("Trap-and-emulate runs the guest unchanged and pays per register access. Paravirtualization changes the guest so "
          "that it asks the hypervisor directly, and batching makes each exit carry more work.",
          "Trap-and-Emulate lässt den Gast unverändert und zahlt pro Registerzugriff. Paravirtualisierung ändert den Gast, "
          "damit er den Hypervisor direkt fragt, und Bündeln lässt jeden Exit mehr Arbeit tragen.",
          x0, 440, 1140, 40, TEXT + "fontSize=12;")


@diagram
def h4_xen_map(d: Diagram):
    d.box("The lab's monitor and Xen on Arm: the same jobs, with more help from the hardware",
          "Der Monitor des Labors und Xen auf Arm: dieselben Aufgaben, mit mehr Hilfe von der Hardware",
          20, 10, 1180, 36, TITLE)
    d.box("Lab H4 on NEORV32 (RISC-V, no H extension)", "Labor H4 auf NEORV32 (RISC-V, ohne H-Erweiterung)",
          220, 56, 440, 30, BAND + "fillColor=#e1d5e7;")
    d.box("Xen on the Versal APU (Armv8-A)", "Xen auf der Versal-APU (Armv8-A)", 680, 56, 500, 30, BAND + "fillColor=#dae8fc;")
    rows = [("privilege", "Privileg",
             "monitor in M-mode, guests in U-mode", "Monitor im M-Mode, Gäste im U-Mode",
             "Xen at EL2, guest kernels at EL1, their programs at EL0", "Xen in EL2, Gast-Kernel in EL1, ihre Programme in EL0"),
            ("memory", "Speicher",
             "PMP: one region per guest, rewritten on every switch", "PMP: eine Region pro Gast, bei jedem Wechsel neu geschrieben",
             "stage-2 translation: a table per guest (IPA → PA), switched with VTTBR_EL2", "Stage-2-Übersetzung: eine Tabelle pro Gast (IPA → PA), umgeschaltet mit VTTBR_EL2"),
            ("hypercall", "Hypercall",
             "ecall, number in a7", "ecall, Nummer in a7",
             "hvc, number in x16 (A4)", "hvc, Nummer in x16 (A4)"),
            ("device", "Gerät",
             "access fault; the monitor decodes lw/sw itself", "Zugriffsfehler; der Monitor dekodiert lw/sw selbst",
             "stage-2 data abort; ESR_EL2 already names register and size (vGIC, vUART); or PV drivers", "Stage-2-Data-Abort; ESR_EL2 nennt Register und Größe schon (vGIC, vUART); oder PV-Treiber"),
            ("time", "Zeit",
             "csrr cycle traps; the monitor answers", "csrr cycle trappt; der Monitor antwortet",
             "virtual counter = physical count − CNTVOFF_EL2: no trap", "virtueller Zähler = physischer Zähler − CNTVOFF_EL2: kein Trap"),
            ("CPU", "CPU",
             "timer interrupt, round-robin between two guests", "Timer-Interrupt, Round-Robin zwischen zwei Gästen",
             "Xen's scheduler: vCPUs on physical cores (credit2, null, …)", "Xen-Scheduler: vCPUs auf physischen Kernen (credit2, null, …)")]
    y = 96
    for k_en, k_de, l_en, l_de, x_en, x_de in rows:
        d.box(k_en, k_de, 20, y, 190, 56, TEXT + "fontSize=13;fontStyle=1;verticalAlign=middle;")
        d.box(l_en, l_de, 220, y, 440, 56, XEN + "fontSize=12;")
        d.box(x_en, x_de, 680, y, 500, 56, CPU + "fontSize=12;")
        y += 66
    d.box("Both columns are trap-and-emulate at heart. Hardware support (EL2, stage 2, syndrome registers, a virtual counter) "
          "makes the exits fewer and cheaper; it does not make them free.",
          "Beide Spalten sind im Kern Trap-and-Emulate. Hardware-Unterstützung (EL2, Stage 2, Syndrom-Register, ein virtueller Zähler) "
          "macht die Exits seltener und billiger, aber nicht kostenlos.",
          20, y + 4, 1160, 40, TEXT + "fontSize=12;")


# =====================================================================================
def find_drawio() -> list[str]:
    if os.environ.get("DRAWIO"):
        return [os.environ["DRAWIO"]]
    for cand in ("drawio", "/mnt/c/Program Files/draw.io/draw.io.exe",
                 "/Applications/draw.io.app/Contents/MacOS/draw.io"):
        if shutil.which(cand) or Path(cand).exists():
            return [cand]
    sys.exit("draw.io Desktop not found; set DRAWIO=/path/to/drawio")


def export(names: list[str]) -> None:
    drawio = find_drawio()
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        for name in names:
            dg = DIAGRAMS[name]
            for lang in ("en", "de"):
                src = Path(tmp) / f"{name}.{lang}.drawio"
                out = Path(tmp) / f"{name}.{lang}.drawio.svg"
                src.write_text(dg.xml(lang), encoding="utf-8")
                # relative paths: works for native Linux/macOS and for the Windows exe under WSL
                subprocess.run(drawio + ["-x", "-f", "svg", "-e", "-b", "10", "-o", out.name, src.name],
                               cwd=tmp, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                dest = IMG / lang / f"{name}.drawio.svg"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(out), dest)
                print(f"  {dest.relative_to(HERE.parent.parent.parent)}")


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(DIAGRAMS)
    unknown = [w for w in wanted if w not in DIAGRAMS]
    if unknown:
        sys.exit(f"unknown diagram(s): {unknown}; known: {list(DIAGRAMS)}")
    export(wanted)
