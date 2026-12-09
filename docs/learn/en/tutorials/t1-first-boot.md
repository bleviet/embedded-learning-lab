# Tutorial 1 · Your first boot: from a single store instruction to a hypervisor

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 30 minutes (plus about 10 minutes of build time if you've never built the lab).
> **You need:** this repository on Linux or WSL2. No board, no Vivado.

In this tutorial you will:

1. run a 10-line program directly on the emulated CPU, with no operating system, and
   watch it write to a UART;
2. boot the full lab (U-Boot → Xen → dom0 Linux) and follow the boot in the console;
3. look around in dom0 and find the traces of the hypervisor;
4. switch the console to Xen itself, then shut everything down cleanly.

You don't need to understand everything you see. The explanation chapters
([A1](../explanation/a1-what-a-cpu-is.md)–[A6](../explanation/a6-what-an-operating-system-does.md))
are there for that, and each step links to the one that explains it.

---

## Step 0 · Make sure the lab is built

In a terminal, in the repository folder:

```bash
ls work/out/sd.img work/out/xen work/out/Image
```

If all three files are listed, go to step 1.

If not, build the lab once (the first time takes about 10 minutes, mostly for Linux):

```bash
make deps      # once: installs host packages (asks for your sudo password)
make tui       # builds everything and shows the progress live
```

When the build monitor shows all stages green, press `q` and run the `ls` command
again.

## Step 1 · Talk to a UART with one store instruction

First you'll run a program with no operating system at all: a "bare-metal" program.
Build it with the cross-toolchain (chapter A1, section 5):

```bash
cd docs/learn/examples/bare-metal-uart
aarch64-linux-gnu-as -o hello.o hello.S
aarch64-linux-gnu-ld -Ttext=0x40000000 -o hello.elf hello.o
```

Look at the machine code the assembler produced:

```bash
aarch64-linux-gnu-objdump -d hello.elf | head -16
```

You should see the instructions with their addresses and encodings, among them:

```text
    40000010:	39000023 	strb	w3, [x1]
```

Now start an emulated CPU of the same kind the lab uses, with your program loaded
into its RAM:

```bash
qemu-system-aarch64 -M virt -cpu cortex-a76 -nographic -kernel hello.elf
```

The terminal shows:

```text
Hello from a CPU store instruction!
```

Every character you see was one `strb` to address `0x0900_0000`, the UART's data
register. The program then sleeps in `wfi`. Quit QEMU with **Ctrl-A**, then **x**.

Go back to the repository folder:

```bash
cd ../../../..
```

> What happened: the CPU fetched instructions from RAM at `0x4000_0000` and executed
> them; the store went over the interconnect into the PL011's register bank.
> → [A1](../explanation/a1-what-a-cpu-is.md), [A2](../explanation/a2-how-software-reaches-hardware.md)

## Step 2 · Boot the lab

Start the full emulated board:

```bash
make run
```

Text scrolls by quickly. After about 10 seconds it stops at a prompt:

```text
[dom0] ~ #
```

You're logged in as root in **dom0**, the first virtual machine that Xen started.

The boot passed through these stages. You'll read them back in step 7.

![Boot timeline](../../img/en/t1-boot-timeline.drawio.svg)

## Step 3 · Look around in dom0

Type each command at the `[dom0] ~ #` prompt and compare with the output shown.

Which CPU architecture is this?

```text
[dom0] ~ # uname -m
aarch64
```

Is this Linux running on a hypervisor?

```text
[dom0] ~ # cat /sys/hypervisor/type
xen
```

Is this the privileged domain?

```text
[dom0] ~ # cat /proc/xen/capabilities
control_d
```

Which domains exist?

```text
[dom0] ~ # xl list
Name                                        ID   Mem VCPUs	State	Time(s)
Domain-0                                     0  1024     2     r-----       4.0
```

dom0 has 1024 MiB and 2 virtual CPUs. Now ask Xen about the whole machine:

```text
[dom0] ~ # xl info | grep -E 'nr_cpus|total_memory|free_memory|xen_version|xen_scheduler'
nr_cpus                : 4
total_memory           : 4096
free_memory            : 3012
xen_version            : 4.22.1
xen_scheduler          : credit2
```

The machine has 4 CPUs and 4096 MiB, and dom0 sees only part of it. About 3 GiB is
still free for more guests.

> What happened: `xl` asked Xen through a hypercall, a call from EL1 into EL2.
> → [A4](../explanation/a4-privilege-levels-and-exceptions.md)

## Step 4 · Find the hardware that dom0 *doesn't* get

The board has a PL011 UART at `0x0900_0000` and a PL031 real-time clock at
`0x0901_0000`. Ask dom0 which device memory and RAM it uses:

```text
[dom0] ~ # grep -E 'pl0|RAM' /proc/iomem
09010000-09010fff : pl031@9010000
  09010000-09010fff : rtc-pl031
c0000000-ffffffff : System RAM
```

The RTC is there, but **the UART is missing**, and RAM starts at `0xc000_0000` instead
of the board's `0x4000_0000`.

Now the interrupts:

```text
[dom0] ~ # grep GICv3 /proc/interrupts
 11:       1034        963    GICv3  27 Level     arch_timer
 12:         28         98    GICv3  16 Level     events
 13:         15          0    GICv3  78 Edge      virtio0
 14:        268          0    GICv3  79 Edge      virtio1
 16:          0          0    GICv3  34 Level     rtc-pl031
```

INTID 34 (the RTC) is there; **INTID 33 (the UART) isn't**. Your counts will differ.
Run the command twice: the `arch_timer` counts keep rising.

> What happened: Xen kept the UART for its own console and gave dom0 one block of RAM.
> Stage-2 translation makes everything else invisible to dom0.
> → [A3](../explanation/a3-interrupts.md), [A5](../explanation/a5-virtual-memory-and-the-mmu.md)

## Step 5 · Talk to Xen directly

The console you're typing into is connected to the UART, which Xen owns. Xen forwards
your keys to dom0. You can redirect them to Xen itself.

Press **Ctrl-A three times**. The console answers:

```text
(XEN) *** Serial input to Xen (type 'CTRL-a' three times to switch input)
```

Press **h** (no Enter needed). Xen lists its debug keys:

```text
(XEN) 'h' pressed -> showing installed handlers
(XEN)  key '*' (ascii '2a') => print all diagnostics
...
(XEN)  key 'd' (ascii '64') => dump registers
(XEN)  key 'q' (ascii '71') => dump domain (and guest debug) info
(XEN)  key 'r' (ascii '72') => dump run queues
...
```

Press **r** to see Xen's scheduler run queues: which virtual CPU runs on which
physical CPU.

Press **Ctrl-A three times** again:

```text
(XEN) *** Serial input to DOM0 (type 'CTRL-a' three times to switch input)
```

Press **Enter**, and the `[dom0] ~ #` prompt is back.

## Step 6 · Shut down

```text
[dom0] ~ # poweroff
```

dom0 stops its services, then the kernel asks Xen to power off:

```text
[   17.208203] reboot: Power down
(XEN) Hardware Dom0 halted: halting machine
```

QEMU exits and the host prints a summary with the run's duration.

## Step 7 · Read the boot back

Every serial output of the run was saved. Find the stage markers from the timeline:

```bash
grep -n -m1 'U-Boot 20' work/logs/latest/console-dom0.log
grep -n -m1 'Starting kernel' work/logs/latest/console-dom0.log
grep -n -m1 'Xen version' work/logs/latest/console-dom0.log
grep -n -m1 'LOADING DOMAIN 0' work/logs/latest/console-dom0.log
grep -n -m1 'Allocating 1:1 mappings' work/logs/latest/console-dom0.log
grep -n -m1 'Linux version' work/logs/latest/console-dom0.log
grep -n -m1 'Run /sbin/init' work/logs/latest/console-dom0.log
```

Each command prints one line with its line number. The numbers grow from top to bottom:
U-Boot, then Xen, then dom0's Linux, then user space. That's the boot chain from
[A6](../explanation/a6-what-an-operating-system-does.md).

> Why not `xl dmesg` inside dom0? Xen's in-memory log is a ring buffer of 32 KiB.
> With the lab's verbose debug output, the early boot lines have been overwritten by
> the time you can type `xl dmesg`. The serial log on the host keeps everything.

## What you've achieved

- You ran code on a bare CPU and controlled an IP core with plain store instructions.
- You booted a hypervisor and an operating system through a real boot chain.
- You saw with your own eyes that dom0 is a virtual machine: fewer CPUs, part of the
  RAM at different addresses, a device and its interrupt hidden.
- You switched the console between dom0 and the hypervisor.

**Next:** read the explanation chapters if you haven't, then continue with Tutorial 2
(start and stop a guest), coming in the next batch.
