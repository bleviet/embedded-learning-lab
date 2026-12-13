# A3 · Interrupts

> **Diátaxis type:** Explanation · **Reading time:** about 30 minutes
> **Previous:** [A2 · How software reaches hardware](a2-how-software-reaches-hardware.md) · **Next:** [A4 · Privilege levels and exceptions](a4-privilege-levels-and-exceptions.md)

After this chapter you will understand:

- why interrupts exist, and what they cost compared with polling;
- the complete path from your IP's `irq` output to the line of driver code that
  handles it;
- what the **GIC** is, what **SPI**, **PPI** and **INTID** mean, and how to read
  `/proc/interrupts`.

---

## 1. The problem: the CPU doesn't know when your IP needs it

Your UART receives a byte. The CPU is busy running some program. How does it find out?

**Polling:** the program reads `UARTFR` again and again until bit RXFE (RX FIFO
empty) becomes 0. Polling is simple and gives the fastest possible reaction, but the
core does nothing useful in the meantime and burns power. Bare-metal code and many real-time
loops do exactly this.

**Interrupts:** the IP raises a **wire**. The CPU keeps doing useful work, and the
hardware **forces** it to drop what it's doing and run a handler as soon as the wire
goes active. This is the same principle as an asynchronous event input on your FSM,
except that the "FSM" saves its state, runs a different program for a while, and then
continues exactly where it stopped.

You already design one half of this: the `irq` output of your IP. Most IP cores
surround it with a small set of registers (raw status, mask, masked status, clear),
and the PL011 follows exactly this pattern:

| Register | Role | Typical VHDL |
|---|---|---|
| `UARTRIS` raw status | event happened (set by hardware) | `ris(4) <= '1' when rx_fifo_level >= threshold` |
| `UARTIMSC` mask | software enables which events may interrupt | written by the driver |
| `UARTMIS` masked status | `RIS and IMSC` | combinational |
| `UARTICR` clear | software acknowledges an event | write-1-to-clear |
| `UARTINTR` output | `or_reduce(MIS)`, the wire to the interrupt controller | the IP's `irq` port |

## 2. The interrupt controller: the GIC

A Versal chip has hundreds of interrupt sources and several cores. Wiring every
`irq` line into every core doesn't scale, so an **interrupt controller** sits in
between. On Arm application processors this is the **GIC** (Generic Interrupt
Controller). The lab uses **GICv3**, the same generation as Versal (GIC-500 on Versal
Gen 1, GICv3 architecture on Versal Gen 2).

The GIC is itself an IP with a register bank in the address map (`0x0800_0000`
distributor, `0x080A_0000` redistributors, see chapter A2). It has three parts:

| Part | One per… | Job |
|---|---|---|
| **Distributor** (GICD) | system | Receives all *shared* interrupt wires. Per interrupt: enabled?, priority, level/edge, which core(s) to send it to. |
| **Redistributor** (GICR) | core | Handles the interrupts private to one core (timer, inter-core signals) and forwards to the core. |
| **CPU interface** (ICC_* system registers) | core | The core's side: "which interrupt is it?" (acknowledge), "I'm done" (end of interrupt), priority mask. |

Every interrupt has an **INTID** (interrupt ID), in ranges by type:

| INTIDs | Type | Example in the lab |
|---|---|---|
| 0–15 | **SGI**, software-generated: one core pokes another | the `IPI0`… lines in `/proc/interrupts` |
| 16–31 | **PPI**, private per core | the per-core timer: INTID 27 |
| 32–1019 | **SPI**, shared peripheral interrupt: the wires from IP cores | UART = SPI 1 = INTID **33**, RTC = SPI 2 = INTID **34** |
| 8192+ | **LPI**, message-based (PCIe MSI) | not used here |

This explains the device tree line `interrupts = <0x00 0x01 0x04>` from chapter A2:
type 0 = SPI, number 1 → INTID 32 + 1 = 33, flags 4 = level-sensitive, active high.

### Each interrupt is a small state machine

For every INTID, the GIC keeps a state, which you can think of as a 2-bit FSM:

```text
           wire goes active                    CPU acknowledges (reads IAR)
inactive ─────────────────────▶ pending ─────────────────────────────────▶ active
   ▲                                                                         │
   └──────────── CPU signals end of interrupt (writes EOIR) ────────────────┘
                 (if the wire is still active: back to pending)
```

That's why a level-sensitive interrupt that the driver doesn't clear fires again
immediately: after EOI the wire is still high, so the state goes straight back to
*pending*. This is the classic *interrupt storm*, the software version of a missing
acknowledge in a handshake.

## 3. The complete path

![The interrupt path from IP to handler](../../img/en/a3-interrupt-path.drawio.svg)

*Linux running directly on the hardware. Under Xen, Xen adds one more step.
Section 5 describes it.*

Step by step:

1. **IP:** a byte arrives, `RXRIS` is set, the mask allows it, so `UARTINTR` = '1'.
2. **Distributor:** INTID 33 is enabled and routed to core 0, so its state becomes
   *pending*.
3. **Redistributor/CPU interface:** the priority is higher than the core's current
   mask, so the CPU interface asserts IRQ to the core.
4. **Core:** finishes the current instruction, saves the PC (in `ELR_EL1`) and
   PSTATE (in `SPSR_EL1`), masks further IRQs, and jumps to a fixed offset in the
   **vector table**, whose base address the kernel wrote into `VBAR_EL1` at boot.
   That's an *exception*, the mechanism of chapter A4.
5. **Kernel entry code** (`gic_handle_irq()`): reads `ICC_IAR1_EL1` and gets 33,
   and the GIC marks 33 *active*. It looks up which driver registered for 33.
6. **Driver handler** (`pl011_int()` in `drivers/tty/serial/amba-pl011.c`): reads
   `UARTMIS` to learn the reason, reads `UARTDR` to get the byte (the RX FIFO empties,
   the condition goes away, the wire drops), writes `UARTICR`, and passes the byte on
   to the terminal layer.
7. **End:** writes `ICC_EOIR1_EL1`, and the state returns to *inactive*. `eret` restores PC and PSTATE,
   and the interrupted program continues as if nothing happened.

### The same, as a timing diagram

You know this kind of picture from simulation. The red cursor runs through the
sequence; the text below it explains each phase.

![Interrupt timing animation](../../img/en/anim-a3-interrupt-waveform.svg)

## 4. How a driver connects to an interrupt

A driver doesn't install itself into the vector table. It asks the kernel:

```c
/* simplified from drivers/tty/serial/amba-pl011.c */
ret = request_irq(uap->port.irq, pl011_int, IRQF_SHARED, "uart-pl011", uap);
```

`uap->port.irq` came from the `interrupts` property of the device tree node.
`pl011_int` is the function to call. The kernel's *generic IRQ layer* remembers the
pairing, and step 5 above uses it. This is the connection between the hardware wire
you design and a C function someone else writes. Its only documentation is one line in
the device tree.

## 5. See it in the lab

`/proc/interrupts` lists every interrupt Linux has registered, with counts per CPU.
Real output from dom0:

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

How to read a line: Linux's own number · count on CPU0 · count on CPU1 · which
controller · the INTID on that controller · level/edge · the driver's name.

- `GICv3 34 Level rtc-pl031`: the RTC, SPI 2 → INTID 34, level-sensitive. This
  matches the value derived from the device tree.
- `GICv3 27 Level arch_timer`: the core's built-in timer, a PPI (16 + 11). It counts
  hundreds of ticks per CPU, because the kernel uses it to switch between programs.
- `GICv3 78`, `79`: the virtio disk and network devices (SPIs 46, 47).
- **No INTID 33.** The UART's interrupt belongs to Xen, like its registers (chapter A2).
- The `xen-dyn` lines aren't GIC interrupts at all. They are **event channels**,
  Xen's software interrupts between domains. For example `hvc_console` is how Xen
  tells dom0 "there is console input for you". Part B explains them.

Under Xen there is one more step between 3 and 4. The physical IRQ is delivered to
**Xen** at EL2 first. Xen decides which domain owns INTID 34 and *injects* a
**virtual interrupt** into that domain's virtual CPU, using special GIC hardware
(the *list registers*: the `GICH_LR` / `VCPU_LR` lines in Xen's debug output). The
guest then runs steps 4–7 as described, without noticing that a hypervisor was
involved. Chapter A4 explains how the hardware routes exceptions to EL2.

## 6. Check your understanding

<details>
<summary>1. Your IP's driver forgets to write the interrupt-clear register, and the IP's irq is level-sensitive. What do you observe?</summary>

An interrupt storm: after EOI the line is still high, so the GIC sets the interrupt
pending again immediately. The CPU spends all its time entering the handler, and the
count in `/proc/interrupts` rises fast. Linux eventually disables the interrupt
("nobody cared").
</details>

<details>
<summary>2. Why does the CPU have to save PC and PSTATE before jumping to the vector table?</summary>

The interrupt can arrive between any two instructions of a program that doesn't know
about it. To continue that program unchanged afterwards (`eret`), the CPU must remember
where it was and in which state (flags, exception level, interrupt masks). The handler
must also save and restore any general-purpose registers it uses.
</details>

<details>
<summary>3. A new IP in the PL is wired to PL-to-PS interrupt input SPI 84. What INTID does the driver see, and what goes into the device tree?</summary>

INTID 32 + 84 = 116. The device tree gets `interrupts = <0 84 4>` (SPI, number 84,
level high). On Versal the AMD tools generate this line from the block design.
</details>

<details>
<summary>4. When is polling the better choice?</summary>

When latency must be minimal and predictable, and a core can be dedicated to the job
(a tight real-time loop), or when events are so frequent that the cost of entering and
leaving an interrupt handler exceeds the useful work. Linux network drivers switch to
polling (NAPI) under high load for this reason.
</details>

## Further reading (checked online on 2026-12-08)

- **Arm: Learn the architecture – Arm Generic Interrupt Controller v3 and v4,
  Overview** (document 198123). INTID ranges, the states, distributor/redistributor/
  CPU interface: <https://developer.arm.com/documentation/198123/latest/>
- **Linux kernel: "Linux generic IRQ handling"**. `request_irq()`, flow handlers,
  `irq_chip`: <https://www.kernel.org/doc/html/latest/core-api/genericirq.html>
- **OSTEP, chapter 36 "I/O Devices"**. Polling vs interrupts, from the OS side:
  <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Linux kernel: "The /proc Filesystem"**, section on `/proc/interrupts`:
  <https://www.kernel.org/doc/html/latest/filesystems/proc.html>
- In this repo, after `make fetch`: `work/src/linux-6.18.67/drivers/tty/serial/amba-pl011.c`
  (search for `pl011_int`) and `work/src/linux-6.18.67/drivers/irqchip/irq-gic-v3.c`
  (search for `gic_handle_irq`).
