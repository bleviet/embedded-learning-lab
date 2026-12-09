# A6 · What an operating system does, and how it gets started

> **Diátaxis type:** Explanation · **Reading time:** about 30 minutes
> **Previous:** [A5 · Virtual memory and the MMU](a5-virtual-memory-and-the-mmu.md) · **Next:** [Tutorial 1 · Your first boot](../tutorials/t1-first-boot.md)

After this chapter you will understand:

- what the **kernel**, **drivers**, **user space**, **processes** and the
  **root filesystem** are;
- what a **bootloader** does, and why a system boots in a **chain** of stages;
- how all of this looks in the lab's dom0, step by step from power-on to the shell.

This chapter ties A1–A5 together. Every mechanism you met there has its owner here.

---

## 1. The kernel: one program in charge of the hardware

An operating system kernel (Linux, in dom0 and in the guests) is a normal program in
the A1 sense: instructions in memory, executed by the cores. What makes it special is
that it runs at **EL1** (chapter A4) and owns the mechanisms from the previous chapters:

| Mechanism | What the kernel does with it | Chapter |
|---|---|---|
| exception levels | runs programs at EL0, so they can't touch the hardware | A4 |
| MMU, stage 1 | gives each program its own virtual address space | A5 |
| vector table | receives system calls, interrupts and faults | A3, A4 |
| GIC | routes interrupts to drivers | A3 |
| MMIO | talks to devices through drivers | A2 |
| timer interrupt | takes the CPU back from a program regularly | A3 |

![Software stack in dom0](../../img/en/a6-software-stack.drawio.svg)

### Processes and the scheduler

A running program, together with its own address space (its page tables) and saved
registers, is a **process**. The lab's dom0 has dozens of them, though only 2 virtual
CPUs. The kernel's **scheduler** makes this work: at every timer interrupt (the
`arch_timer` line in `/proc/interrupts`, chapter A3) it can stop the current process,
save its registers, load another process's registers and page-table base
(`TTBR0_EL1`), and `eret` into it. Each process believes it runs alone, the same
illusion Xen creates one level lower for whole operating systems.

```text
[dom0] ~ # ps -o pid,comm | head
PID   COMMAND
    1 init                 ← the first user-space process
    2 kthreadd             ← kernel threads: work done by the kernel itself
   15 ksoftirqd/0
   31 xenbus               ← Xen-specific kernel threads
   32 xenwatch
```

### Drivers: the software half of your IP

A **driver** is the part of the kernel that knows one kind of device: its register map
(A2), its interrupt (A3) and its quirks. It hides all of this behind a **standard
interface**. The PL031 RTC driver doesn't offer "write to offset 0x08". It offers
"set the time" on `/dev/rtc0`, the same for every RTC chip on earth.

For an IP designer this is the most direct connection: **every IP you put into a
Versal PL design needs a driver**, or a user-space program that maps its registers
(Linux's UIO framework does this). The driver's author reads your register map
documentation and your interrupt behaviour, so the quality of your documentation decides
how hard that job is.

### System calls: the only door from EL0

A user program can't access hardware, other processes or the kernel's memory. The MMU
and the exception levels prevent it. Everything goes through **system calls**
(`svc #0`, chapter A4): `open`, `read`, `write`, `mmap`, `ioctl` and a few hundred
more. The shell's `echo hi` is one `write` system call; the animation in A4 showed its
full path.

### The root filesystem: where user space comes from

The kernel is one file (`Image`). All programs (the shell, `ls`, `xl`, `xenstored`),
their libraries and configuration files live in a **root filesystem**. That's a
directory tree on a disk partition (for dom0: `/dev/vda2`, an ext4 image built by
`scripts/40-build-rootfs.sh` from Alpine Linux packages) or packed into RAM as an
**initramfs** (for the lab's guests: `domu-rootfs.cpio.gz`). At the end of booting,
the kernel mounts it at `/` and starts one program from it: `/sbin/init`. Every other
process descends from that one.

## 2. Booting: a relay race

After reset a core starts fetching instructions at a fixed address (A1). At that
moment there's no operating system, no device tree in RAM, often not even
initialised DDR memory. Getting from there to a shell takes a **chain** of programs,
each one a little more capable than the one before:

![Boot chain](../../img/en/a6-boot-chain.drawio.svg)

| Stage | Can do | Hands over |
|---|---|---|
| **BootROM** (in silicon) | read a fixed place on a boot device | the next stage in on-chip RAM |
| **Platform firmware** (PLM on Versal) | initialise DDR, clocks, load the **PDI** (including your PL bitstream), load the next stages | TF-A + U-Boot in DDR |
| **TF-A** (EL3) | install the secure monitor and PSCI (power control for cores) | jump to U-Boot at EL2 |
| **U-Boot** (EL2) | drivers for disks, network, USB; file systems; a script language | the kernel or Xen, a device tree, a command line |
| **Xen** (EL2) | take over the machine, build dom0 (and dom0less guests) | dom0's kernel at EL1 |
| **Linux** (EL1) | everything | `/sbin/init` at EL0 |

In the lab, QEMU replaces the first three stages. It loads U-Boot into the emulated
flash (`-bios`), and the cores start directly at EL2. From U-Boot onwards it's the same
chain as on a real Versal board.

### The hand-over contract

Every hand-over follows the same simple contract, defined for Linux in "Booting
AArch64 Linux" and adopted by Xen:

1. the next image is in RAM at a suitable address;
2. **register `x0` holds the physical address of the device tree** (the description of
   the hardware, chapter A2);
3. the MMU is off, caches are in a defined state, interrupts are masked;
4. jump to the first instruction of the image.

The device tree's `/chosen` node carries the **command line** (options for the next
program) and the locations of extra files (*modules*: dom0's kernel, initramfs images).
U-Boot's script `boot.scr` builds exactly this, and Xen's ImageBuilder writes the
script. In the lab's U-Boot output:

```text
** Booting bootflow 'virtio-blk#31.bootdev.part_1' with script
42109440 bytes read in 16 ms (2.5 GiB/s)            ← Image (Linux kernel for dom0)
1212464 bytes read in 1 ms (1.1 GiB/s)              ← xen
7783 bytes read in 1 ms (7.4 MiB/s)                 ← virt.dtb (device tree)
   Booting using the fdt blob at 0x43000000          ← x0 = 0x43000000
Starting kernel ...                                  ← jump into Xen
```

And Xen's first lines confirm what it received:

```text
(XEN) MODULE[0]: 0000000042e00000 - 0000000042f73fff Xen
(XEN) MODULE[1]: 0000000043000000 - 0000000043002fff Device Tree
(XEN) MODULE[2]: 0000000040400000 - 0000000042ceffff Kernel
(XEN) Command line: console=dtuart dtuart=/pl011@9000000 dom0_mem=1024M dom0_max_vcpus=2 bootscrub=0 loglvl=all guest_loglvl=all
```

## 3. User-space start-up in dom0

Once the kernel runs `/sbin/init`, everything else is just programs. The lab keeps
this part deliberately small, so you can read all of it:

1. [`config/rootfs/dom0/etc/inittab`](../../../../config/rootfs/dom0/etc/inittab)
   tells BusyBox `init` what to start;
2. [`config/rootfs/dom0/etc/xenlab/rc.sysinit`](../../../../config/rootfs/dom0/etc/xenlab/rc.sysinit)
   mounts `/proc`, `/sys`, `/dev`, then does **the three things a dom0 must do before
   `xl` works**: mount `xenfs` on `/proc/xen`, start `xenstored`, register dom0 in
   xenstore; it also starts `xenconsoled` and builds the network bridge `xenbr0`;
3. `getty` opens a login on `hvc0`, the Xen console, and the shell appears.

On a desktop Linux distribution the same work is spread over hundreds of systemd
units. Here it's 60 lines.

## 4. Check your understanding

<details>
<summary>1. Why can't the kernel simply let programs access devices directly, to save the system-call overhead?</summary>

Then any program could disturb any other and the kernel itself, for example by
reprogramming a disk controller's DMA to overwrite kernel memory. Exclusive access
through the kernel also lets it share one device among many programs (many programs
writing to one terminal). Where direct access is really needed, the kernel can
*grant* it explicitly by mapping a device's registers into one process (UIO, VFIO).
</details>

<details>
<summary>2. What is the difference between the kernel <code>Image</code> and the root filesystem?</summary>

`Image` is one program, the kernel. It runs at EL1 and is loaded by the bootloader. The
root filesystem is a tree of files for **user space**: programs, libraries, configuration.
The kernel mounts it after it has started, and runs `/sbin/init` from it.
</details>

<details>
<summary>3. On a Versal board, where does your PL bitstream get loaded in this chain, and why does that matter for Linux?</summary>

The PLM loads it from the PDI, *before* TF-A, U-Boot and Linux run. So when Linux
starts, your IPs already exist in the address map, and the device tree (generated from
your design) can describe them. If the PL were loaded later, Linux would need a
*device tree overlay* to learn about the new devices.
</details>

<details>
<summary>4. In the lab, what replaces the BootROM, PLM and TF-A?</summary>

QEMU itself. It loads U-Boot into the emulated flash (`-bios`), creates the device
tree, and starts the cores directly at EL2. There is no EL3 in the emulated machine.
</details>

## Further reading (checked online on 2026-12-08)

- **Bootlin: Embedded Linux training**, with free slides (PDF) and labs. Covers
  toolchains, bootloaders, the kernel, root filesystems:
  <https://bootlin.com/training/embedded-linux/>
- **OSTEP, chapters 4–6**: "Processes", "Process API", "Direct Execution":
  <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Linux kernel: "Booting AArch64 Linux"**. The hand-over contract (`x0` = DTB):
  <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html>
- **The U-Boot Documentation**: <https://docs.u-boot.org/en/latest/>
- **Linux kernel: "The kernel's command-line parameters"** (`console=`, `root=`,
  `rootwait`…): <https://docs.kernel.org/admin-guide/kernel-parameters.html>
- **AMD Versal Adaptive SoC Technical Reference Manual (AM011)**. The PMC, PLM and
  boot flow on real Versal hardware: <https://docs.amd.com/r/en-US/am011-versal-acap-trm>
