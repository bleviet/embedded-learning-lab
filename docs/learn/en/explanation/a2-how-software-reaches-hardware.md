# A2 · How software reaches hardware

> **Diátaxis type:** Explanation · **Reading time:** about 30 minutes
> **Previous:** [A1 · What a CPU is](a1-what-a-cpu-is.md) · **Next:** [A3 · Interrupts](a3-interrupts.md)

After this chapter you will understand:

- what an **address map** is and who decides it;
- how a single CPU instruction ends up as a write into *your* IP's register bank
  (**memory-mapped I/O**);
- how software finds out where the hardware is: the **device tree**.

This is the most important chapter for an IP designer. It is where your world
(registers, decoders, bus slaves) and the software world meet.

---

## 1. One address space for everything

Your IP has a register bank. You decode the lower address bits (`paddr(11 downto 2)`)
to select a register. One level up, the SoC does exactly the same thing with the
upper address bits, to select an IP. The result is one big **address map**. Every
memory and every peripheral in the system gets its own range of addresses.

![Address map of the QEMU virt board](../../img/en/a2-address-map.drawio.svg)

*The address map of the lab's board. The PL011 UART occupies 4 KiB starting at
`0x0900_0000`; its registers are at fixed offsets inside that window.*

A few things to notice:

- **RAM is just one range among others.** On this board it starts at `0x4000_0000`.
  Address `0x0` isn't RAM at all. It's flash.
- **Real peripherals get a 4 KiB (or larger) window**, even if they have only a few
  registers. 4 KiB is the smallest unit the MMU can map (chapter A5), so each device
  can be given to, or hidden from, a program on its own. (QEMU packs its 32
  emulated virtio devices into 0x200-byte windows. That's fine for emulated devices
  that always go to the same owner, but you wouldn't design real hardware like that.)
- **The CPU can't tell RAM from a device.** It puts an address on the bus, and the
  interconnect routes the access by address. The CPU takes the response from whichever
  device answers.

On a Versal board you build part of this map yourself. When you place an AXI IP in
the programmable logic, the Vivado *Address Editor* gives it a window (for example
`0xA400_0000`, 64 KiB). The software sees that exact window.

## 2. Memory-mapped I/O: a store is a register write

Because devices sit in the address map, software controls them with the same
instructions it uses for memory: **load** (`ldr`) reads a register, **store** (`str`)
writes one. This is called **memory-mapped I/O (MMIO)**.

![A store instruction becomes a register write](../../img/en/a2-store-path.drawio.svg)

*The same event seen from both sides. Left, the software that writes it. Right, the
VHDL that receives it.*

The bare-metal example [`hello.S`](../../examples/bare-metal-uart/hello.S) does
nothing else. It has no driver, no operating system and no library. It stores bytes to
`0x0900_0000`, and they appear on your terminal. In C the same thing is written as a
pointer to a fixed address:

```c
#define UARTDR ((volatile uint8_t *)0x09000000)
*UARTDR = 'H';
```

The keyword `volatile` tells the compiler: *every* access to this address matters,
so don't optimise any away or combine them. In RAM, writing `'H'` twice is the same as
writing it once. In a TX FIFO, it isn't.

### Device registers aren't memory

You know this from your own designs, but software people have to learn it the hard
way:

| Property | RAM | A device register (e.g. UARTDR) |
|---|---|---|
| Read twice, get the same value? | Yes | No: each read **pops** the RX FIFO |
| Write has side effects? | No | Yes: a byte gets transmitted |
| May the CPU cache it? | Yes, that's what caches are for | **No**: the value must reach the IP |
| May the CPU reorder accesses? | Yes, within rules | **No**: "write data, then write GO" must arrive in that order |

The CPU learns which kind of address it is dealing with from **memory attributes** in
the page tables (chapter A5). Arm defines *Normal* memory (cacheable, reorderable) and
*Device* memory (not cached, not reordered, no speculative reads). When Linux maps a
driver's registers with `ioremap()`, it marks them as Device memory.

### Reading the register bank of a real IP: PL011

The UART in this lab is Arm's **PL011**, a classic IP core with an AMBA **APB** slave
interface. Its register map (from the PL011 technical reference manual and Linux's
`include/linux/amba/serial.h`):

| Offset | Name | What it does |
|---|---|---|
| `0x000` | `UARTDR` | Write: send a byte. Read: get a received byte. |
| `0x018` | `UARTFR` | Flags: bit 5 TXFF (TX FIFO full), bit 4 RXFE (RX FIFO empty), bit 3 BUSY |
| `0x024`/`0x028` | `UARTIBRD`/`UARTFBRD` | Baud rate divisor (integer / fraction) |
| `0x02C` | `UARTLCR_H` | Line control: word length, parity, FIFO enable |
| `0x030` | `UARTCR` | Control: UART enable, TX enable, RX enable |
| `0x038` | `UARTIMSC` | Interrupt mask: which events may raise the interrupt line |
| `0x03C`/`0x040` | `UARTRIS`/`UARTMIS` | Raw / masked interrupt status |
| `0x044` | `UARTICR` | Interrupt clear: write 1 to clear a flag |
| `0xFE0`–`0xFFC` | `UARTPeriphID0-3`, `UARTPCellID0-3` | Identification registers (see section 4) |

A careful driver checks `UARTFR.TXFF` before each write to `UARTDR`. `hello.S` skips
the check, because QEMU's UART model never fills up. On real hardware this
shortcut would lose characters. This is a typical bring-up bug, as you would guess
from the hardware side.

## 3. Who decides the addresses?

The **hardware designer** does. In this lab that's the authors of QEMU's `virt` board.
On Versal, part of the map is fixed in silicon by AMD (DDR, the UARTs, the GIC), and
the PL part is decided by you in Vivado.

Then **software has to learn it**. There are two ways:

1. **Hard-coded:** write `0x09000000` into the source code. That's what `hello.S`,
   most bare-metal firmware and many microcontroller programs do. Simple, but the
   binary only works on exactly one board.
2. **Described:** the board ships a *description* of its hardware, and generic
   software reads it at boot. On Arm systems this description is the **device tree**.
   That's why one Linux `Image` can run on QEMU, on a Versal board and as a Xen guest.

## 4. The device tree: an address map that software can read

A device tree is a text file (`.dts`) compiled into a compact binary (`.dtb`). It's
a tree of **nodes**, one per device, each with **properties**. Here is the UART node
of the lab's board, from [`work/out/virt.dts`](../../../../work/out/virt.dts)
(created by `make boot`):

```dts
pl011@9000000 {
        clock-names = "uartclk", "apb_pclk";
        clocks = <0x8000 0x8000>;
        interrupts = <0x00 0x01 0x04>;
        reg = <0x00 0x9000000 0x00 0x1000>;
        compatible = "arm,pl011", "arm,primecell";
};
```

Read it like an entry in an IP catalogue:

| Property | Meaning | Hardware view |
|---|---|---|
| node name `pl011@9000000` | a name and the base address (for humans) | instance name |
| `reg = <0x00 0x9000000 0x00 0x1000>` | base `0x0_0900_0000`, size `0x0_0000_1000` (4 KiB). Two 32-bit cells each, because the root node says `#address-cells = <2>`. | the window in the address map |
| `interrupts = <0x00 0x01 0x04>` | type 0 = SPI (shared peripheral interrupt), number 1, flags 4 = level high | which GIC input your `irq` pin is wired to (chapter A3) |
| `compatible = "arm,pl011", "arm,primecell"` | which kind of device this is, most specific first | the IP's name and version: picks the driver |
| `clocks` | a reference (`phandle`) to the clock node `apb-pclk` (24 MHz) | which clock net drives it |

When Linux boots, it walks the tree. For each node it looks for a driver whose list
of `compatible` strings matches, then calls that driver's *probe* function with the
`reg` and `interrupts` values. The driver never contains a hard-coded address.

The second string, `"arm,primecell"`, has a special consequence. Arm PrimeCell IPs
(PL011, PL031, PL061…) carry **identification registers** at the end of their 4 KiB
window. For such nodes, Linux's AMBA bus code (`drivers/amba/bus.c`,
`amba_read_periphid()`) first **reads** offsets `0xFE0`–`0xFFC` and matches the
driver by the ID it finds there (the PL011 driver asks for ID `0x00041011`). This
probe read is exactly what crashes dom0 when the PL061 GPIO node is left in the lab's
device tree (see the README, "Known quirks"). After chapters A4 and A5 you will have
the vocabulary to investigate it: the crash is a *synchronous external abort*. The
read got through address translation, but the bus answered with an error.

### Who writes the device tree?

| Platform | Source of the DT |
|---|---|
| This lab | QEMU generates it for the board it emulates (`-machine dumpdtb=…`, done by `scripts/50-gen-boot.sh`). |
| Versal | AMD's tools generate it from your hardware design (the XSA exported by Vivado), including your PL IPs. |
| Under Xen | Xen **rewrites** the DT before giving it to dom0: it removes what dom0 must not see and adds a `hypervisor` node. Part B shows this. |

## 5. See it in the lab

dom0's Linux publishes the address map it actually uses in `/proc/iomem`. This is
real output from the lab (shortened):

```text
[dom0] ~ # cat /proc/iomem
08000000-0800ffff : GICD
080a0000-08ffffff : GICR
09010000-09010fff : pl031@9010000
  09010000-09010fff : rtc-pl031
0a003c00-0a003dff : a003c00.virtio_mmio virtio_mmio@a003c00
0a003e00-0a003fff : a003e00.virtio_mmio virtio_mmio@a003e00
c0000000-ffffffff : System RAM
  c0000000-c1f9ffff : Kernel code
  c22d0000-c28effff : Kernel data
```

Compare it with the address map figure. Two things are surprising, and both are
caused by Xen:

1. **There is no `09000000 : pl011` line.** The UART exists on the board, but dom0
   doesn't see it. Xen keeps it for its own console (`dtuart=/pl011@9000000` on Xen's
   command line) and removed the node from dom0's device tree.
2. **RAM starts at `0xc0000000`, not `0x40000000`, and is only 1 GiB.** Xen
   gave dom0 exactly one block of 1 GiB (`dom0_mem=1024M`), and that block happens to
   start at `0xc0000000`. The board's other 3 GiB belong to Xen and to future guests.

So the address map a program sees isn't necessarily the board's address map. A hypervisor
can filter it. Chapter A5 explains the hardware that does this filtering.

## 6. Check your understanding

<details>
<summary>1. Why does every peripheral get at least 4 KiB of address space, even the PL011 with about 20 registers?</summary>

4 KiB is the smallest page the MMU can map or protect. If two devices shared one 4 KiB
page, you couldn't give one to a guest and keep the other one away from it.
</details>

<details>
<summary>2. A colleague's C code reads <code>UARTFR</code> in a loop, but after enabling compiler optimisation the loop never ends. Why?</summary>

The pointer is probably not `volatile`. The compiler then assumes that memory doesn't
change by itself, reads the value once and loops on the cached copy in a register.
</details>

<details>
<summary>3. In the device tree, <code>interrupts = &lt;0x00 0x02 0x04&gt;</code> belongs to the RTC. Which GIC interrupt number (INTID) will Linux show for it?</summary>

SPI number 2. SPIs start at INTID 32, so 32 + 2 = **34**. dom0's
`/proc/interrupts` shows `GICv3 34 Level rtc-pl031` (chapter A3).
</details>

<details>
<summary>4. Why can the same Linux <code>Image</code> run on QEMU virt and on a Versal board, but <code>hello.S</code> can't?</summary>

Linux learns the addresses from the device tree at boot. `hello.S` has the UART address
`0x09000000` hard-coded. On Versal the UART is somewhere else (and it's a different
IP), so the stores would go to the wrong place.
</details>

## Further reading (checked online on 2026-12-08)

- **QEMU documentation: 'virt' generic virtual platform**. The board this lab
  emulates, with its options (`virtualization=on`, `gic-version=3`):
  <https://www.qemu.org/docs/master/system/arm/virt.html>
- **Linux kernel: "Linux and the Devicetree"**. How Linux uses `compatible`,
  `/chosen` and node probing:
  <https://www.kernel.org/doc/html/latest/devicetree/usage-model.html>
- **Devicetree Specification** (v0.4, links to the PDF releases):
  <https://www.devicetree.org/specifications/>
- **Arm PrimeCell UART (PL011) Technical Reference Manual** (DDI 0183). The
  complete register description: <https://developer.arm.com/documentation/ddi0183/latest/>
- **Linux kernel: "The /proc Filesystem"**. Includes `/proc/interrupts` and the
  `iomem` entry: <https://www.kernel.org/doc/html/latest/filesystems/proc.html>
- In this repo, after `make fetch`: `work/src/linux-6.18.67/include/linux/amba/serial.h`
  (PL011 register offsets) and `work/src/linux-6.18.67/drivers/amba/bus.c`
  (`amba_read_periphid()`).
