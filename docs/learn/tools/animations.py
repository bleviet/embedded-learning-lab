#!/usr/bin/env python3
"""Generate the animated SVGs of the learning path (SMIL animation, no JavaScript),
in English and German.

    python3 docs/learn/tools/animations.py

Output: docs/learn/img/{en,de}/anim-*.svg. Open them in any web browser, VS Code's
Markdown preview or on GitHub; they loop forever. The static diagrams are made with
draw.io (tools/diagrams.py); these animations show what changes over *time*,
which a static diagram cannot.
"""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

IMG = Path(__file__).resolve().parent.parent / "img"
SANS = "Segoe UI, Helvetica, Arial, sans-serif"
MONO = "Consolas, Courier New, monospace"
LANGS = ("en", "de")


def fmt(x: float) -> str:
    return f"{x:.6f}".rstrip("0").rstrip(".") or "0"


def vis(t0: float, t1: float, T: float) -> str:
    """Visible from t0 to t1 within a loop of T seconds (opacity, discrete)."""
    if t0 <= 0 and t1 >= T:
        return ""
    if t0 <= 0:
        vals, kt = "1;0", f"0;{fmt(t1 / T)}"
    elif t1 >= T:
        vals, kt = "0;1", f"0;{fmt(t0 / T)}"
    else:
        vals, kt = "0;1;0", f"0;{fmt(t0 / T)};{fmt(t1 / T)}"
    return (f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" keyTimes="{kt}" '
            f'dur="{fmt(T)}s" repeatCount="indefinite"/>')


def track(attr: str, pts: list[tuple[float, float]], T: float) -> str:
    """Linear animation of a numeric attribute through (time, value) points."""
    pts = sorted(pts)
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < T:
        pts.append((T, pts[-1][1]))
    clean = []          # keyTimes must strictly increase after rounding
    for t, v in pts:
        if clean and fmt(t / T) == fmt(clean[-1][0] / T):
            clean[-1] = (t, v) if t >= T else clean[-1]
            continue
        clean.append((t, v))
    pts = clean
    kt = ";".join(fmt(t / T) for t, _ in pts)
    vals = ";".join(fmt(v) for _, v in pts)
    return (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="{fmt(T)}s" '
            f'repeatCount="indefinite"/>')


def text(x, y, s, size=14, weight="normal", fill="#222", family=SANS, anchor="start", anim="", opacity=None):
    op = "" if opacity is None else f' opacity="{opacity}"'
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{op}>{escape(s)}{anim}</text>')


def timed_text(x, y, items, T, **kw):
    """items: list of (t0, t1, string). One <text> per item, visible in its window."""
    out = []
    for t0, t1, s in items:
        out.append(text(x, y, s, anim=vis(t0, t1, T), opacity=1 if t0 <= 0 else 0, **kw))
    return "".join(out)


def wrap(s: str, width: int) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def caption_block(x, y, items, T, width=110, size=14):
    """Multi-line captions that change over time. items: (t0, t1, text)."""
    out = []
    for t0, t1, s in items:
        lines = wrap(s, width)
        tspans = "".join(f'<tspan x="{x}" dy="{0 if i == 0 else size + 6}">{escape(l)}</tspan>'
                         for i, l in enumerate(lines))
        out.append(f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" fill="#222" '
                   f'opacity="{1 if t0 <= 0 else 0}">{tspans}{vis(t0, t1, T)}</text>')
    return "".join(out)


def svg(w, h, body, title, steps=None):
    """steps: optional [(start time, label)]. The learning website reads them from the
    data-steps attribute to offer Back / Next buttons; other viewers ignore it."""
    data = ""
    if steps:
        data = ' data-steps="' + escape(json.dumps([[round(t, 4), s] for t, s in steps], ensure_ascii=False),
                                        {'"': "&quot;"}) + '"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{w}" height="{h}" viewBox="0 0 {w} {h}"{data}>'
            f'<title>{escape(title)}</title>'
            f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>')


def rect(x, y, w, h, fill="#fff", stroke="#666", rx=6, extra="", anim=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" {extra}>{anim}</rect>'


# =====================================================================================
# 1. fetch – decode – execute: the bare-metal hello program, instruction by instruction
# =====================================================================================
def anim_fetch_execute(lang: str) -> str:
    L = (lambda en, de: en if lang == "en" else de)
    # (address, machine code, label, assembly): objdump -d of examples/bare-metal-uart/hello.S
    prog = [
        ("0x4000_0000", "5800_0241", "", "ldr  x1, =0x09000000"),
        ("0x4000_0004", "1000_00e2", "", "adr  x2, msg"),
        ("0x4000_0008", "3840_1443", "1:", "ldrb w3, [x2], #1"),
        ("0x4000_000c", "3400_0063", "", "cbz  w3, 2f"),
        ("0x4000_0010", "3900_0023", "", "strb w3, [x1]"),
        ("0x4000_0014", "17ff_fffd", "", "b    1b"),
        ("0x4000_0018", "d503_207f", "2:", "wfi"),
        ("0x4000_001c", "17ff_ffff", "", "b    2b"),
    ]
    # The fields the decoder reads from each word: (bits, kind, short name), and what the
    # instruction does with them. kind: op = fixed opcode bits, reg = a register number,
    # imm = an immediate value.
    fields = [
        [("01011000", "op", "opcode"), ("0000000000000010010", "imm", "imm19 = 18"), ("00001", "reg", "Rt = 1")],
        [("0", "op", "op"), ("00", "imm", "immlo"), ("10000", "op", "opcode"),
         ("0000000000000000111", "imm", "immhi"), ("00010", "reg", "Rd = 2")],
        [("00111000010", "op", "opcode"), ("000000001", "imm", "imm9 = 1"), ("01", "op", L("post", "Post")),
         ("00010", "reg", "Rn = 2"), ("00011", "reg", "Rt = 3")],
        [("00110100", "op", "opcode"), ("0000000000000000011", "imm", "imm19 = 3"), ("00011", "reg", "Rt = 3")],
        [("0011100100", "op", "opcode"), ("000000000000", "imm", "imm12 = 0"), ("00001", "reg", "Rn = 1"),
         ("00011", "reg", "Rt = 3")],
        [("000101", "op", "opcode"), ("11111111111111111111111101", "imm", "imm26 = -3")],
        [("11010101000000110010", "op", "opcode HINT"), ("0000011", "imm", L("hint 3", "Hint 3")), ("11111", "op", "")],
        [("000101", "op", "opcode"), ("11111111111111111111111111", "imm", "imm26 = -1")],
    ]
    meaning = [
        L("LDR (literal), 64 bit: x1 = the 8 bytes at PC + 18 × 4 = 0x4000_0048",
          "LDR (Literal), 64 Bit: x1 = die 8 Bytes bei PC + 18 × 4 = 0x4000_0048"),
        L("ADR: x2 = PC + 28 (immhi:immlo) = 0x4000_0020", "ADR: x2 = PC + 28 (immhi:immlo) = 0x4000_0020"),
        L("LDRB, post-index: w3 = the byte at x2, then x2 = x2 + 1",
          "LDRB, Post-Index: w3 = das Byte bei x2, dann x2 = x2 + 1"),
        L("CBZ, 32 bit: if w3 = 0, then PC = PC + 3 × 4 = 0x4000_0018",
          "CBZ, 32 Bit: wenn w3 = 0, dann PC = PC + 3 × 4 = 0x4000_0018"),
        L("STRB: write the byte in w3 to address x1 + 0", "STRB: das Byte in w3 an Adresse x1 + 0 schreiben"),
        L("B: PC = PC - 3 × 4 = 0x4000_0008", "B: PC = PC - 3 × 4 = 0x4000_0008"),
        L("HINT 3 = WFI: wait for interrupt, no operands", "HINT 3 = WFI: auf Interrupt warten, keine Operanden"),
        L("B: PC = PC - 1 × 4 = 0x4000_0018", "B: PC = PC - 1 × 4 = 0x4000_0018"),
    ]
    for (_a, hx, _l, _i), fs in zip(prog, fields):
        bits = "".join(f[0] for f in fs)
        assert len(bits) == 32 and int(bits, 2) == int(hx.replace("_", ""), 16), hx
    msg = "Hello"
    full = "Hello from a CPU store instruction!"
    S = 1.6            # seconds per instruction
    ph = S / 3         # fetch / decode / execute
    LIT = 0x40000048   # where the assembler put the constant for ldr x1, =0x09000000
    steps = []         # (instr index, caption, regs-after dict, effect)
    steps.append((0, L("ldr x1, =0x09000000 – a bus READ. The assembler stored the constant 0x09000000 in memory, at 0x4000_0048 "
                       "behind the text. The instruction loads it from there into x1: the UART's address.",
                       "ldr x1, =0x09000000 – ein Bus-LESEZUGRIFF. Der Assembler hat die Konstante 0x09000000 im Speicher abgelegt, "
                       "bei 0x4000_0048 hinter dem Text. Der Befehl lädt sie von dort nach x1: die Adresse des UARTs."),
                  {"x1": "0x0000000009000000"}, ("lit", None)))
    steps.append((1, L("adr x2, msg – x2 = address of the text in memory (0x40000020). The CPU computes it from the PC; nothing is read.",
                       "adr x2, msg – x2 = Adresse des Textes im Speicher (0x40000020). Die CPU berechnet sie aus dem PC; nichts wird gelesen."),
                  {"x2": "0x0000000040000020"}, None))
    for i, ch in enumerate(msg):
        a = 0x40000020 + i
        first = i == 0
        steps.append((2, L(f"ldrb w3, [x2], #1 – a bus READ: one byte from address 0x{a:08x} into w3 ('{ch}' = 0x{ord(ch):02x}), then x2 = x2 + 1.",
                           f"ldrb w3, [x2], #1 – ein Bus-LESEZUGRIFF: ein Byte von Adresse 0x{a:08x} nach w3 ('{ch}' = 0x{ord(ch):02x}), dann x2 = x2 + 1."),
                      {"w3": f"0x{ord(ch):02x}  '{ch}'", "x2": f"0x{a + 1:016x}"}, ("read", i)))
        steps.append((3, L(f"cbz w3, 2f – compare and branch if zero: w3 is '{ch}', not 0, so just continue with the next instruction.",
                           f"cbz w3, 2f – vergleichen und springen, wenn null: w3 ist '{ch}', nicht 0, also einfach mit dem nächsten Befehl weiter."),
                      {}, None))
        steps.append((4, L("strb w3, [x1] – a bus WRITE to address 0x09000000. That address is the UART's data register (UARTDR): "
                           f"the byte goes into the UART's TX FIFO and '{ch}' appears on the terminal." if first else
                           f"strb w3, [x1] – bus WRITE to 0x09000000 (UARTDR): '{ch}' appears on the terminal.",
                           "strb w3, [x1] – ein Bus-SCHREIBZUGRIFF auf Adresse 0x09000000. Diese Adresse ist das Datenregister des UARTs (UARTDR): "
                           f"Das Byte kommt in den TX-FIFO des UARTs und '{ch}' erscheint im Terminal." if first else
                           f"strb w3, [x1] – Bus-SCHREIBZUGRIFF auf 0x09000000 (UARTDR): '{ch}' erscheint im Terminal."),
                      {}, ("write", msg[: i + 1])))
        steps.append((5, L("b 1b – branch back to label 1: PC = 0x40000008. This is the loop." if first else
                           "b 1b – back to label 1: next character.",
                           "b 1b – zurückspringen zu Label 1: PC = 0x40000008. Das ist die Schleife." if first else
                           "b 1b – zurück zu Label 1: nächstes Zeichen."),
                      {}, None))
    steps.append((2, L("… the same 4 instructions run for every character. At the end of the text, ldrb reads the 0 byte that ends the string.",
                       "… dieselben 4 Befehle laufen für jedes Zeichen. Am Ende des Textes liest ldrb das 0-Byte, das den String abschließt."),
                  {"w3": "0x00", "x2": "0x0000000040000045"}, ("end", full)))
    steps.append((3, L("cbz w3, 2f – now w3 IS zero, so the branch is taken: PC = 0x40000018 (label 2).",
                       "cbz w3, 2f – jetzt IST w3 null, also wird gesprungen: PC = 0x40000018 (Label 2)."),
                  {}, None))
    steps.append((6, L("wfi – wait for interrupt: the core sleeps. No operating system, no driver: the program talked to the UART directly.",
                       "wfi – auf Interrupt warten: Der Kern schläft. Kein Betriebssystem, kein Treiber: Das Programm sprach direkt mit dem UART."),
                  {}, None))
    HOLD = 4.0
    T = len(steps) * S + HOLD

    W, H = 980, 720
    b = []
    b.append(text(20, 34, L("Fetch – decode – execute: docs/learn/examples/bare-metal-uart/hello.S running on the lab's CPU",
                            "Holen – dekodieren – ausführen: docs/learn/examples/bare-metal-uart/hello.S auf der CPU des Labs"),
                  18, "bold"))
    # memory panel: address, machine code, label, assembly
    PB = 440          # bottom of the three panels
    b.append(rect(20, 55, 360, PB - 55, "#d5e8d4", "#82b366"))
    b.append(text(35, 80, L("RAM (program and data)", "RAM (Programm und Daten)"), 15, "bold"))
    XA, XH, XL, XI = 30, 112, 198, 220
    b.append(text(XA, 102, L("address", "Adresse"), 11, fill="#555"))
    b.append(text(XH, 102, L("machine code", "Maschinencode"), 11, fill="#555"))
    b.append(text(XI, 102, L("assembly", "Assembler"), 11, fill="#555"))
    LY = lambda i: 124 + i * 22
    for i, (addr, hx, lab, ins) in enumerate(prog):
        b.append(text(XA, LY(i), addr, 12, family=MONO, fill="#555"))
        b.append(text(XH, LY(i), hx, 12, family=MONO, fill="#1f4e79"))
        b.append(text(XL, LY(i), lab, 12, family=MONO, fill="#9673a6", weight="bold"))
        b.append(text(XI, LY(i), ins, 12, family=MONO))
    # current-instruction highlight (moves)
    hl_pts = []
    for k, (idx, *_r) in enumerate(steps):
        hl_pts += [(k * S, LY(idx) - 16), (k * S + S - 0.001, LY(idx) - 16)]
    b.append(f'<rect x="26" y="{LY(0) - 16}" width="348" height="22" rx="4" fill="#ffd966" opacity="0.55">'
             f'{track("y", hl_pts, T)}</rect>')
    # data: the text as rows of 4 bytes, and the constant for ldr x1
    DY = LY(len(prog)) + 8
    b.append(f'<line x1="28" y1="{DY - 16}" x2="372" y2="{DY - 16}" stroke="#82b366" stroke-dasharray="4 3"/>')
    data = [("0x4000_0020", "48 65 6c 6c", "msg:", "'H' 'e' 'l' 'l'"),
            ("0x4000_0024", "6f 20 66 72", "", "'o' ' ' 'f' 'r'"),
            ("…", "", "", ""),
            ("0x4000_0044", "00", "", L("'\\0' ends the text", "'\\0' = Ende des Texts")),
            ("0x4000_0048", "0900_0000", "", L("constant for ldr x1", "Konstante für ldr x1"))]
    DYi = lambda i: DY + i * 20
    XD = XI + 14
    for i, (addr, hx, lab, what) in enumerate(data):
        b.append(text(XA, DYi(i), addr, 12, family=MONO, fill="#555"))
        b.append(text(XH, DYi(i), hx, 12, family=MONO, fill="#1f4e79"))
        b.append(text(XL, DYi(i), lab, 12, family=MONO, fill="#9673a6", weight="bold"))
        b.append(text(XD, DYi(i), what, 12, family=MONO))
    CH = 7.2          # width of one character at 12 px
    BX = lambda i: XD + (4 * (i % 4) + 1.5) * CH              # the character of byte i of the text
    BY = lambda i: DYi(i // 4) - 4
    LITY = DYi(4)
    b.append(text(XA, PB - 14, L("Words are stored little-endian: 5800_0241 is the bytes 41 02 00 58.",
                                 "Wörter liegen little-endian: 5800_0241 sind die Bytes 41 02 00 58."), 11, fill="#555"))
    # CPU panel
    b.append(rect(410, 55, 260, PB - 55, "#dae8fc", "#6c8ebf"))
    b.append(text(425, 80, L("CPU core", "CPU-Kern"), 15, "bold"))
    b.append(text(425, 112, "PC", 14, "bold"))
    b.append(timed_text(470, 112, [(k * S, (k + 1) * S if k < len(steps) - 1 else T, prog[idx][0])
                                   for k, (idx, *_r) in enumerate(steps)], T, size=14, family=MONO))
    # phases
    names = [L("FETCH", "HOLEN"), L("DECODE", "DEKOD."), L("EXECUTE", "AUSFÜHR.")]
    for p, nm in enumerate(names):
        x = 425 + p * 82
        wins = [(k * S + p * ph, k * S + (p + 1) * ph) for k in range(len(steps))]
        b.append(rect(x, 132, 76, 26, "#ffffff", "#6c8ebf", 4))
        for t0, t1 in wins:
            b.append(rect(x, 132, 76, 26, "#ff9933", "#cc6600", 4, 'opacity="0"', vis(t0, t1, T)))
        b.append(text(x + 38, 150, nm, 12, "bold", anchor="middle"))
    # registers
    regs = {"x1": "0x0000000000000000", "x2": "0x0000000000000000", "w3": "0x00"}
    hist = {r: [(0.0, v)] for r, v in regs.items()}
    for k, (_idx, _c, upd, _e) in enumerate(steps):
        for r, v in upd.items():
            hist[r].append((k * S + 2 * ph, v))
    for j, r in enumerate(("x1", "x2", "w3")):
        y = 200 + j * 40
        b.append(text(425, y, r, 14, "bold"))
        b.append(rect(460, y - 18, 195, 26, "#ffffff", "#6c8ebf", 3))
        h = hist[r]
        items = [(t, h[i + 1][0] if i + 1 < len(h) else T, v) for i, (t, v) in enumerate(h)]
        b.append(timed_text(467, y, items, T, size=13, family=MONO))
        for t, _v in h[1:]:   # flash on change
            b.append(rect(460, y - 18, 195, 26, "#ff9933", "none", 3, 'opacity="0"', vis(t, t + ph, T)))
    b.append(text(425, 330, L("x1–x30: 64-bit registers;", "x1–x30: 64-Bit-Register;"), 12, fill="#444"))
    b.append(text(425, 348, L("w3 = the lower 32 bits of x3", "w3 = die unteren 32 Bit von x3"), 12, fill="#444"))
    # UART panel
    b.append(rect(700, 55, 260, PB - 55, "#ffe6cc", "#d79b00"))
    b.append(text(715, 80, L("UART (PL011) @ 0x09000000", "UART (PL011) @ 0x09000000"), 15, "bold"))
    b.append(text(715, 104, L("your terminal:", "dein Terminal:"), 13, fill="#555"))
    b.append(rect(715, 115, 230, 120, "#1e1e1e", "#444", 4))
    outs = [(0.0, "")]
    for k, (_i, _c, _u, eff) in enumerate(steps):
        if eff and eff[0] in ("write", "end"):
            outs.append((k * S + 2 * ph + 0.15, eff[1]))
    items = [(t, outs[i + 1][0] if i + 1 < len(outs) else T, s) for i, (t, s) in enumerate(outs)]
    for t0, t1, s in items:
        lines = wrap(s, 22) or [""]
        tsp = "".join(f'<tspan x="725" dy="{0 if i == 0 else 20}">{escape(l)}</tspan>' for i, l in enumerate(lines))
        b.append(f'<text x="725" y="142" font-family="{MONO}" font-size="15" fill="#7CFC00" opacity="{1 if t0 <= 0 else 0}">'
                 f'{tsp}{vis(t0, t1, T)}</text>')
    b.append(text(715, 262, L("A store to 0x09000000 is not", "Ein Store auf 0x09000000 ist kein"), 12, fill="#444"))
    b.append(text(715, 280, L("a memory write: the interconnect", "Speicherzugriff: Das Interconnect"), 12, fill="#444"))
    b.append(text(715, 298, L("routes it to the UART's register", "leitet ihn an die Registerbank des"), 12, fill="#444"))
    b.append(text(715, 316, L("bank (memory-mapped I/O).", "UARTs (Memory-mapped I/O)."), 12, fill="#444"))
    # static bus lines
    b.append('<line x1="380" y1="112" x2="410" y2="112" stroke="#999" stroke-width="2" marker-end="url(#ah)"/>')
    b.append(f'<line x1="380" y1="{DYi(1)}" x2="410" y2="240" stroke="#999" stroke-width="2" marker-end="url(#ah)"/>')
    b.append('<line x1="670" y1="280" x2="700" y2="190" stroke="#999" stroke-width="2" marker-end="url(#ah)"/>')
    # moving dots: instruction fetch on every step, data read for ldr and ldrb, data write for strb
    for k, (idx, _c, _u, eff) in enumerate(steps):
        t0 = k * S
        te = t0 + 2 * ph
        b.append(f'<circle r="7" fill="#2a7ae2" opacity="0" cy="{LY(idx) - 5}">'
                 f'{track("cx", [(t0, 300), (t0 + ph, 420)], T)}'
                 f'{track("cy", [(t0, LY(idx) - 5), (t0 + ph, 112)], T)}{vis(t0, t0 + ph, T)}</circle>')
        src = None
        if eff and eff[0] == "lit":
            src = (XH + 35, LITY - 4)
        elif eff and eff[0] == "read":
            src = (BX(eff[1]), BY(eff[1]))
        elif eff and eff[0] == "end":
            src = (XH + 8, DYi(3) - 4)
        if src:
            b.append(f'<circle r="7" fill="#2e8b57" opacity="0">{track("cx", [(te, src[0]), (te + ph, 430)], T)}'
                     f'{track("cy", [(te, src[1]), (te + ph, 230)], T)}{vis(te, te + ph, T)}</circle>')
        if eff and eff[0] == "write":
            b.append(f'<circle r="7" fill="#e67e22" opacity="0">{track("cx", [(te, 640), (te + ph, 720)], T)}'
                     f'{track("cy", [(te, 290), (te + ph, 180)], T)}{vis(te, te + ph, T)}</circle>')
    # decoder strip: the current word, split into the fields the decoder reads
    SY = PB + 15
    b.append(rect(20, SY, 940, 92, "#f5f9ff", "#6c8ebf"))
    b.append(text(35, SY + 22, L("decoder: the instruction word, split into its fields",
                                 "Decoder: das Befehlswort, in seine Felder zerlegt"), 13, "bold"))
    COL = {"op": ("#e1d5e7", "#6a3d7a"), "reg": ("#dae8fc", "#1f4e79"), "imm": ("#ffe6cc", "#8a5300")}
    CW = 8.4          # width of one bit
    for k, (idx, *_r) in enumerate(steps):
        t0, t1 = k * S + ph, (k + 1) * S if k < len(steps) - 1 else T
        parts = [text(35, SY + 55, f"0x{prog[idx][1].replace('_', '')}", 14, "bold", family=MONO)]
        x = 135
        for j, (bits, kind, name) in enumerate(fields[idx]):
            w = len(bits) * CW
            fill, ink = COL[kind]
            parts.append(rect(x, SY + 36, w, 26, fill, ink, 3))
            parts.append(text(x + w / 2, SY + 54, bits, 13, family=MONO, anchor="middle", fill=ink))
            if name:      # names alternate between two rows, so narrow fields don't collide
                parts.append(text(x + w / 2, SY + 76 + (j % 2) * 13, name, 11, anchor="middle", fill=ink))
            x += w + 5
        parts.append(caption_block(x + 12, SY + 47, [(0, T, meaning[idx])], T, 52, 13))
        b.append(f'<g opacity="0">{"".join(parts)}{vis(t0, t1, T)}</g>')
    lg2 = [("op", L("opcode (fixed bits)", "Opcode (feste Bits)")), ("reg", L("register number", "Registernummer")),
           ("imm", L("immediate value", "Direktwert"))]
    for i, (kind, nm) in enumerate(lg2):
        x = 560 + i * 135
        b.append(rect(x, SY + 10, 12, 12, COL[kind][0], COL[kind][1], 2))
        b.append(text(x + 17, SY + 21, nm, 11, fill="#444"))
    # caption
    CY = SY + 107
    b.append(rect(20, CY, 940, 100, "#fff2cc", "#d6b656"))
    caps = [(k * S, (k + 1) * S if k < len(steps) - 1 else T, c) for k, (_i, c, _u, _e) in enumerate(steps)]
    b.append(caption_block(35, CY + 28, caps, T, 120, 15))
    # legend
    lg = [("#2a7ae2", L("instruction fetch (bus read)", "Befehlsabruf (Bus-Lesen)")),
          ("#2e8b57", L("data read (ldr, ldrb)", "Daten lesen (ldr, ldrb)")),
          ("#e67e22", L("data write (strb) to the UART", "Daten schreiben (strb) zum UART"))]
    for i, (col, nm) in enumerate(lg):
        x = 30 + i * 310
        b.append(f'<circle cx="{x}" cy="{H - 22}" r="7" fill="{col}"/>')
        b.append(text(x + 14, H - 17, nm, 13))
    b.append(text(960, H - 4, L(f"loop: {T:.0f} s", f"Schleife: {T:.0f} s"), 11, fill="#888", anchor="end"))
    phase = [L("fetch", "holen"), L("decode", "dekodieren"), L("execute", "ausführen")]
    marks = [(k * S + p * ph, f"{' '.join(prog[idx][3].split())} · {phase[p]}")
             for k, (idx, *_r) in enumerate(steps) for p in range(3)]
    return svg(W, H, "".join(b), L("Fetch-decode-execute animation", "Animation Holen-Dekodieren-Ausführen"), marks)


# =====================================================================================
# 2. an interrupt as a timing diagram, with a moving cursor
# =====================================================================================
def anim_interrupt_waveform(lang: str) -> str:
    L = (lambda en, de: en if lang == "en" else de)
    X0, X1 = 230, 950
    # event x positions on the time axis
    rx0, rx1 = 270, 410      # serial frame on RX
    ris = 415                # RX interrupt status set
    take = 480               # CPU takes the exception
    iar = 540                # handler reads IAR -> active
    rd = 640                 # driver reads UARTDR -> status clears
    icr = 690                # driver writes UARTICR
    eoi = 750                # EOI -> inactive
    ret = 790                # eret -> back to main
    rows = [L("RX pin (serial in)", "RX-Pin (seriell rein)"), "UARTRIS.RXRIS", L("UARTINTR (irq wire)", "UARTINTR (irq-Leitung)"),
            L("GIC: INTID 33", "GIC: INTID 33"), L("CPU runs …", "CPU führt aus …")]
    RY = lambda i: 110 + i * 70     # baseline (low level) of row i
    HI = 30
    W, H = 980, 620
    b = []
    b.append(text(20, 34, L("An interrupt as a timing diagram – the view you know from simulation",
                            "Ein Interrupt als Timing-Diagramm – die Sicht, die du aus der Simulation kennst"), 18, "bold"))
    for i, nm in enumerate(rows):
        b.append(text(20, RY(i) - 8, nm, 14, "bold"))
        b.append(f'<line x1="{X0}" y1="{RY(i) + 12}" x2="{X1}" y2="{RY(i) + 12}" stroke="#eee"/>')

    def wave(i, edges, init):
        """digital waveform: edges = list of x where level toggles."""
        y_hi, y_lo = RY(i) - HI + 10, RY(i) + 10
        lvl = init
        pts = [(X0, y_hi if lvl else y_lo)]
        for x in edges:
            pts.append((x, y_hi if lvl else y_lo))
            lvl = not lvl
            pts.append((x, y_hi if lvl else y_lo))
        pts.append((X1, y_hi if lvl else y_lo))
        d = " ".join(f"{x},{y}" for x, y in pts)
        return f'<polyline points="{d}" fill="none" stroke="#1f6feb" stroke-width="2.5"/>'

    # RX: idle high, start bit low, data bits 'A' = 0x41 LSB first: 1 0 0 0 0 0 1 0, stop high
    bits = [0, 1, 0, 0, 0, 0, 0, 1, 0, 1]
    bw = (rx1 - rx0) / len(bits)
    edges, lvl = [], 1
    for k, bit in enumerate(bits):
        if bit != lvl:
            edges.append(rx0 + k * bw)
            lvl = bit
    b.append(wave(0, edges, True))
    b.append(text((rx0 + rx1) / 2, RY(0) - 26, L("start · 8 data bits ('A') · stop", "Start · 8 Datenbits ('A') · Stopp"), 11, fill="#555", anchor="middle"))
    b.append(wave(1, [ris, rd], False))
    b.append(wave(2, [ris + 5, rd + 5], False))

    def bus(i, segs):
        out = []
        for xa, xb, label, col in segs:
            y = RY(i) - HI + 10
            out.append(f'<polygon points="{xa},{y + HI / 2} {xa + 6},{y} {xb - 6},{y} {xb},{y + HI / 2} {xb - 6},{y + HI} {xa + 6},{y + HI}" '
                       f'fill="{col}" stroke="#555"/>')
            out.append(text((xa + xb) / 2, y + HI / 2 + 5, label, 12, anchor="middle"))
        return "".join(out)

    b.append(bus(3, [(X0, ris + 15, "inactive", "#f5f5f5"), (ris + 15, iar, "pending", "#ffe599"),
                     (iar, eoi, "active", "#f4b183"), (eoi, X1, "inactive", "#f5f5f5")]))
    b.append(bus(4, [(X0, take, L("main program", "Hauptprogramm"), "#dae8fc"), (take, iar, L("vector", "Vektor"), "#e1d5e7"),
                     (iar, eoi, "handler pl011_int()", "#f8cecc"), (eoi, ret, "eret", "#e1d5e7"),
                     (ret, X1, L("main program", "Hauptprogramm"), "#dae8fc")]))
    # register-access markers on the time axis
    for n, (x, lab) in enumerate(((iar, L("read IAR", "IAR lesen")), (rd, L("read UARTDR", "UARTDR lesen")),
                                  (icr, L("write UARTICR", "UARTICR schreiben")), (eoi, L("write EOIR", "EOIR schreiben")))):
        b.append(f'<line x1="{x}" y1="70" x2="{x}" y2="{RY(4) + 25 + (n % 2) * 16}" stroke="#bbb" stroke-dasharray="3,3"/>')
        b.append(text(x, RY(4) + 40 + (n % 2) * 16, lab, 11, fill="#555", anchor="middle"))
    # cursor
    T_RUN, T_HOLD = 18.0, 3.0
    T = T_RUN + T_HOLD
    tx = lambda x: (x - X0) / (X1 - X0) * T_RUN
    b.append(f'<line y1="60" y2="{RY(4) + 30}" stroke="#d62728" stroke-width="2">'
             f'{track("x1", [(0, X0), (T_RUN, X1)], T)}{track("x2", [(0, X0), (T_RUN, X1)], T)}</line>')
    # captions by phase
    caps = [
        (0, tx(rx0), L("The CPU runs its main program. The UART is idle; the RX line sits high.",
                       "Die CPU führt ihr Hauptprogramm aus. Der UART ist untätig; die RX-Leitung liegt auf high.")),
        (tx(rx0), tx(ris), L("A byte arrives on the RX pin, bit by bit. The UART's receiver shifts it into the RX FIFO. The CPU knows nothing yet: it keeps running its program.",
                             "Ein Byte kommt Bit für Bit am RX-Pin an. Der Empfänger des UARTs schiebt es in den RX-FIFO. Die CPU weiß noch nichts und arbeitet weiter.")),
        (tx(ris), tx(take), L("Byte complete → RXRIS = 1. Because the driver set UARTIMSC.RXIM = 1 earlier, UARTINTR goes high. The GIC sees its input 33 high: state 'pending'.",
                              "Byte vollständig → RXRIS = 1. Weil der Treiber vorher UARTIMSC.RXIM = 1 gesetzt hat, geht UARTINTR auf high. Der GIC sieht seinen Eingang 33 high: Zustand „pending“.")),
        (tx(take), tx(iar), L("The GIC signals IRQ to the core. The core finishes the current instruction, saves PC and PSTATE, and jumps to its vector table (address in VBAR_EL1). No polling needed.",
                              "Der GIC meldet IRQ an den Kern. Der Kern beendet den aktuellen Befehl, sichert PC und PSTATE und springt in seine Vektortabelle (Adresse in VBAR_EL1). Kein Polling nötig.")),
        (tx(iar), tx(rd), L("Kernel entry code reads ICC_IAR1_EL1 from the GIC: answer 33. The GIC marks 33 'active'. Linux looks up who registered for 33: pl011_int().",
                            "Der Einstiegscode des Kernels liest ICC_IAR1_EL1 vom GIC: Antwort 33. Der GIC markiert 33 als „active“. Linux sucht, wer sich für 33 registriert hat: pl011_int().")),
        (tx(rd), tx(icr), L("The handler reads UARTMIS (why did you interrupt?), then UARTDR: the byte 'A'. The RX FIFO is now empty, so RXRIS drops and the irq wire goes low.",
                            "Der Handler liest UARTMIS (warum hast du unterbrochen?), dann UARTDR: das Byte 'A'. Der RX-FIFO ist jetzt leer, also fällt RXRIS und die irq-Leitung geht auf low.")),
        (tx(icr), tx(eoi), L("It writes UARTICR to clear any remaining interrupt flags, and hands 'A' to the tty layer (later: to the shell).",
                             "Er schreibt UARTICR, um restliche Interrupt-Flags zu löschen, und gibt 'A' an die tty-Schicht weiter (später: an die Shell).")),
        (tx(eoi), tx(ret), L("Kernel writes ICC_EOIR1_EL1: end of interrupt, the GIC sets 33 back to 'inactive'. Then eret restores PC and PSTATE.",
                             "Der Kernel schreibt ICC_EOIR1_EL1: Interrupt-Ende, der GIC setzt 33 zurück auf „inactive“. Dann stellt eret PC und PSTATE wieder her.")),
        (tx(ret), T, L("The main program continues exactly where it was interrupted. It never noticed. Compare: without interrupts the CPU would have to read UARTFR in a loop (polling).",
                       "Das Hauptprogramm läuft genau dort weiter, wo es unterbrochen wurde. Es hat nichts gemerkt. Zum Vergleich: Ohne Interrupts müsste die CPU UARTFR in einer Schleife lesen (Polling).")),
    ]
    b.append(rect(20, 470, 940, 120, "#fff2cc", "#d6b656"))
    b.append(caption_block(35, 500, caps, T, 118, 15))
    b.append(text(960, 612, L("Linux directly on the hardware. Under Xen, Xen takes the physical IRQ first and injects a virtual one (chapter B2).",
                              "Linux direkt auf der Hardware. Unter Xen nimmt Xen den physikalischen IRQ zuerst an und injiziert einen virtuellen (Kapitel B2)."),
                  11, fill="#888", anchor="end"))
    return svg(W, H, "".join(b), L("Interrupt timing animation", "Animation Interrupt-Timing"))


# =====================================================================================
# 3. a trap path through the exception levels: echo hi in dom0
# =====================================================================================
def anim_trap_path(lang: str) -> str:
    L = (lambda en, de: en if lang == "en" else de)
    bands = [
        ("EL0", L("dom0 user space", "dom0 User Space"), "#f5f5f5", L("shell: echo hi", "Shell: echo hi")),
        ("EL1", L("dom0 Linux kernel", "dom0-Linux-Kernel"), "#dae8fc", L("tty → hvc_xen driver", "tty → hvc_xen-Treiber")),
        ("EL2", L("Xen hypervisor", "Xen-Hypervisor"), "#e1d5e7", L("do_console_io() → serial driver", "do_console_io() → serieller Treiber")),
        ("HW", L("hardware", "Hardware"), "#ffe6cc", L("PL011 UART @ 0x09000000", "PL011 UART @ 0x09000000")),
    ]
    BY = lambda i: 70 + i * 95
    BH = 80
    W, H = 980, 640
    b = []
    b.append(text(20, 36, L("One line of output in dom0: down through the privilege levels and back",
                            "Eine Ausgabezeile in dom0: durch die Privilegstufen hinab und zurück"), 18, "bold"))
    for i, (el, nm, col, what) in enumerate(bands):
        b.append(rect(20, BY(i), 600, BH, col, "#999", 4))
        b.append(text(35, BY(i) + 32, el, 20, "bold"))
        b.append(text(35, BY(i) + 56, nm, 12, fill="#444"))
        b.append(text(605, BY(i) + 24, what, 13, family=MONO if i else SANS, anchor="end", fill="#444"))
    # terminal
    b.append(rect(650, 70, 310, 175, "#1e1e1e", "#444", 4))
    b.append(text(665, 95, L("serial console (your terminal)", "serielle Konsole (dein Terminal)"), 12, fill="#aaa"))
    b.append(text(665, 125, "[dom0] ~ # echo hi", 15, family=MONO, fill="#7CFC00"))
    steps = [
        (0, L("The shell runs at EL0. To print, it may not touch any device: it can only ask the kernel. It calls write(1, \"hi\\n\", 3).",
              "Die Shell läuft in EL0. Zum Ausgeben darf sie kein Gerät anfassen: Sie kann nur den Kernel bitten. Sie ruft write(1, \"hi\\n\", 3) auf."), "write(1, \"hi\\n\", 3)"),
        (1, L("svc #0 – system call. The CPU takes an exception and jumps to EL1, into the kernel's vector table. The kernel finds file 1 = /dev/hvc0, the console.",
              "svc #0 – Systemaufruf. Die CPU nimmt eine Exception und springt nach EL1 in die Vektortabelle des Kernels. Der Kernel findet Datei 1 = /dev/hvc0, die Konsole."), "svc #0   (x8 = 64: write)"),
        (2, L("dom0 does not own the UART: Xen does. So the hvc_xen driver calls dom0_write_console() → HYPERVISOR_console_io(CONSOLEIO_write, …): the instruction hvc #0xEA1 traps to EL2.",
              "dom0 besitzt den UART nicht, Xen schon. Deshalb ruft der hvc_xen-Treiber dom0_write_console() → HYPERVISOR_console_io(CONSOLEIO_write, …) auf: Der Befehl hvc #0xEA1 springt nach EL2."), "hvc #0xEA1   (hypercall)"),
        (3, L("Xen checks that the caller may do this (dom0 may), then its PL011 driver writes 'h', 'i', '\\n' into UARTDR – the same store you saw in chapter A1.",
              "Xen prüft, ob der Aufrufer das darf (dom0 darf es), dann schreibt sein PL011-Treiber 'h', 'i', '\\n' in UARTDR – derselbe Store wie in Kapitel A1."), "strb → UARTDR"),
        (2, L("eret – Xen returns to EL1 with the result in x0. The kernel's write is done.",
              "eret – Xen kehrt mit dem Ergebnis in x0 nach EL1 zurück. Das write des Kernels ist fertig."), "eret"),
        (1, L("eret – the kernel returns to EL0. write() returns 3 (bytes written). The shell prints its prompt again – the same journey once more.",
              "eret – der Kernel kehrt nach EL0 zurück. write() liefert 3 (geschriebene Bytes). Die Shell gibt wieder ihren Prompt aus – dieselbe Reise noch einmal."), "eret → write() = 3"),
        (0, L("Two exceptions up (svc, hvc), two returns down (eret, eret). The hardware enforces this path: EL0 and EL1 code in dom0 has no mapping for the UART at all.",
              "Zwei Exceptions hinauf (svc, hvc), zwei Rücksprünge hinab (eret, eret). Die Hardware erzwingt diesen Weg: Der EL0- und EL1-Code in dom0 hat für den UART überhaupt keine Abbildung."), ""),
    ]
    S = 4.0
    T = len(steps) * S
    MOVE = 0.8
    # token path
    xs, ys = [], []
    for k, (lvl, _c, _i) in enumerate(steps):
        x = 200
        y = BY(lvl) + BH / 2
        if k == 0:
            xs += [(0, x)]
            ys += [(0, y)]
        else:
            xs += [(k * S - 0.001, xs[-1][1]), (k * S + MOVE, x)]
            ys += [(k * S - 0.001, ys[-1][1]), (k * S + MOVE, y)]
    xs.append((T - 0.001, xs[-1][1]))
    ys.append((T - 0.001, ys[-1][1]))
    b.append(f'<circle r="14" fill="#d62728" stroke="#fff" stroke-width="2">{track("cx", xs, T)}{track("cy", ys, T)}</circle>')
    # instruction label next to the token
    for k, (lvl, _c, ins) in enumerate(steps):
        if ins:
            b.append(text(225, BY(lvl) + BH / 2 + 14, ins, 14, "bold", family=MONO, fill="#b22222",
                          anim=vis(k * S + MOVE, (k + 1) * S, T), opacity=0))
    # arrows on the right edge of the bands
    def arrow(y1, y2, label, dashed=False):
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        return (f'<line x1="600" y1="{y1}" x2="600" y2="{y2}" stroke="#555" stroke-width="2"{dash} marker-end="url(#ah)"/>'
                + text(590, (y1 + y2) / 2 + 4, label, 12, family=MONO, anchor="end", fill="#555"))
    b.append(arrow(BY(0) + BH - 10, BY(1) + 10, "svc"))
    b.append(arrow(BY(1) + BH - 10, BY(2) + 10, "hvc"))
    # output appears when Xen writes
    b.append(text(665, 150, "hi", 15, family=MONO, fill="#7CFC00", anim=vis(3 * S + MOVE + 0.5, T, T), opacity=0))
    b.append(text(665, 175, "[dom0] ~ #", 15, family=MONO, fill="#7CFC00", anim=vis(5 * S + MOVE, T, T), opacity=0))
    # caption
    b.append(rect(20, 460, 940, 110, "#fff2cc", "#d6b656"))
    caps = [(k * S, (k + 1) * S, c) for k, (_l, c, _i) in enumerate(steps)]
    b.append(caption_block(35, 490, caps, T, 118, 15))
    b.append(text(20, 600, L("Sources: Linux drivers/tty/hvc/hvc_xen.c (dom0_write_console), Xen xen/include/public/arch-arm.h (XEN_HYPERCALL_TAG 0xEA1).",
                             "Quellen: Linux drivers/tty/hvc/hvc_xen.c (dom0_write_console), Xen xen/include/public/arch-arm.h (XEN_HYPERCALL_TAG 0xEA1)."),
                  11, fill="#888"))
    return svg(W, H, "".join(b), L("Trap path animation", "Animation Trap-Pfad"))


if __name__ == "__main__":
    for name, fn in (("anim-a1-fetch-execute", anim_fetch_execute),
                     ("anim-a3-interrupt-waveform", anim_interrupt_waveform),
                     ("anim-a4-trap-path", anim_trap_path)):
        for lang in LANGS:
            out = IMG / lang / f"{name}.svg"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(fn(lang), encoding="utf-8")
            print(f"  {out}")
