# A4 · Privilege levels and exceptions

> **Diátaxis type:** Explanation · **Reading time:** about 30 minutes
> **Previous:** [A3 · Interrupts](a3-interrupts.md) · **Next:** [A5 · Virtual memory and the MMU](a5-virtual-memory-and-the-mmu.md)

After this chapter you will understand:

- why a CPU has **privilege levels**, and what Arm's **EL0–EL3** are;
- what an **exception** is: the single mechanism behind system calls, interrupts,
  faults and hypercalls;
- how Xen can sit "below" Linux, and why Linux can't escape from it.

---

## 1. Why privilege?

In chapter A2, `hello.S` wrote directly to the UART. That's fine when one program
owns the whole machine. In the lab, though, the same 4 cores run Xen, dom0's kernel,
dom0's programs and guest systems at the same time. If any of them could write to
any register:

- a buggy program could reprogram the MMU and overwrite the kernel;
- a guest could reconfigure the GIC and steal another guest's interrupts;
- nothing could be trusted.

The fix has to be **in hardware**: the CPU must refuse certain operations unless it is
currently running at a sufficiently *privileged* level. You may know the hardware
side of this already. AXI carries a protection signal (`AxPROT`), and its bit 0 says
"this access is privileged". Some IPs only accept configuration writes with that bit
set. The CPU's privilege levels are where such bits come from.

## 2. Arm's four exception levels

AArch64 has four privilege levels, called **exception levels** (the name will make
sense in section 3). A higher number means more privilege:

| Level | Runs | May do |
|---|---|---|
| **EL0** | applications ("user space") | compute, access its own memory. Nothing else. |
| **EL1** | an OS kernel (Linux) | configure its own MMU (stage 1), handle its interrupts, access the devices it was given |
| **EL2** | a hypervisor (**Xen**) | everything EL1 may do for *all* guests, plus decide what each EL1 may see: stage-2 translation, interrupt routing, traps |
| **EL3** | secure monitor firmware (TF-A on Versal) | switch between the secure and non-secure worlds, power management (PSCI) |

![Exception levels](../../img/en/a4-exception-levels.drawio.svg)

*Left: an ordinary Arm Linux board. Right: this lab. Xen occupies EL2, and every
domain's kernel runs at EL1, unaware that it isn't alone.*

The current level is part of `PSTATE` (chapter A1). It's not a register that software
can overwrite. **The only ways to change it are exceptions (up) and `eret`
(down).**

## 3. Exceptions: one mechanism for everything

An **exception** is any event that makes the CPU stop the normal flow of
instructions and jump to a handler at the same or a higher exception level. There
are two kinds:

| Kind | Cause | Examples |
|---|---|---|
| **Synchronous**: caused by the instruction itself | the instruction asks for it | `svc` (system call → EL1), `hvc` (hypercall → EL2), `smc` (→ EL3) |
| | the instruction fails | a load from an unmapped address (*data abort*), an unknown instruction, a forbidden system-register access |
| **Asynchronous**: comes from outside | an interrupt wire | IRQ, FIQ (chapter A3) |
| | a system error | SError (e.g. a bus error reported late) |

Whatever the cause, the hardware always does the same few steps. In hardware terms,
it's a fixed, tiny FSM:

1. save the return address in `ELR_ELx` and the old `PSTATE` in `SPSR_ELx`
   (`x` = the level being entered);
2. for synchronous exceptions, write the **reason** into `ESR_ELx` (the
   *syndrome*: "data abort, write, 1 byte", "svc #0", "hvc #0xEA1"…) and, for faults,
   the faulting address into `FAR_ELx`;
3. set the new level in PSTATE and mask interrupts;
4. jump to `VBAR_ELx` + an offset that depends on the kind (synchronous / IRQ / FIQ /
   SError) and on where it came from. That's the **vector table**: 16 entries of 0x80
   bytes each, written by the software that owns that level.

The handler reads `ESR_ELx`, does its job, and finishes with **`eret`**. That
instruction loads PC from `ELR_ELx` and PSTATE from `SPSR_ELx`, and with it the lower
level again.

The interrupt sequence from chapter A3 (save PC + PSTATE, jump to the vector table)
was an exception of the asynchronous kind.

### Which level handles an exception?

Each kind of exception has a **target level**:

- `svc` → EL1, `hvc` → EL2, `smc` → EL3. An instruction can't ask a lower level.
- Faults normally go to the level that owns the failed translation: a stage-1 fault
  goes to the guest kernel at EL1, a **stage-2 fault to Xen at EL2** (chapter A5).
- Interrupts go where the *configuration* says. Xen sets `HCR_EL2.IMO = 1`, which
  routes **all physical IRQs to EL2**. That's how Xen gets every interrupt first
  (chapter A3, section 5).
- EL2 can also ask the hardware to **trap** certain harmless-looking guest operations
  to EL2: accesses to some system registers, or the `wfi` ("wait for interrupt")
  instruction. Xen traps `wfi` by default, so that an idle guest gives its physical
  CPU back. The `vwfi=native` option in `docs/exercises.md` turns that trap off, for
  lower interrupt latency.

## 4. A system call and a hypercall, step by step

The animation follows the shortest interesting journey in the lab: typing
`echo hi` in dom0's shell. Watch the red token move down through the levels and back.

![Trap path animation](../../img/en/anim-a4-trap-path.svg)

On the website, the next figure is a model you can turn. Each level is a floor, and
dom0 and domU stand side by side on the same two floors. Step through four journeys:
this `echo hi`, an interrupt, an idle guest and a hypercall that Xen refuses. On GitHub
the link opens the model's data file.

[The exception levels as floors, with four journeys to step through](../../scenes/a4-privilege-stack.json)

The calling conventions are plain register agreements, like the handshake protocol
of an interface:

| Call | Instruction | Number in | Arguments in | Result in |
|---|---|---|---|---|
| Linux system call (arm64) | `svc #0` | `x8` (e.g. 64 = `write`) | `x0`…`x5` | `x0` |
| Xen hypercall (arm64) | `hvc #0xEA1` | `x16` (e.g. 18 = `console_io`) | `x0`…`x4` | `x0` |

`0xEA1` is Xen's tag. It is encoded inside the `hvc` instruction and lands in
`ESR_EL2`, so Xen can recognise its own hypercalls (from
`xen/include/public/arch-arm.h` in the Xen source).

> **The key insight for part B:** a guest kernel at EL1 has no instruction that can
> lift it to EL2 by its own choice. `hvc` only *asks*, and Xen's handler decides.
> The same hardware FSM enforces the isolation between domains on every exception,
> whether or not the guest software cooperates.

## 5. See it in the lab

- The Xen boot log shows what the hardware tells Xen about itself. When Xen dumps
  registers (for example in the long register dumps further down a boot log), each
  dump says which level the core was in:

  ```text
  (XEN) CPSR:   0000000000400249 MODE:64-bit EL2h (Hypervisor, handler)
  ```

  `EL2h` = exception level 2, using its own stack pointer (`h` = handler mode).
  You can get such a dump yourself: switch the console input to Xen with **Ctrl-A
  three times**, then press **d** (dump registers). Press **h** for the list of all
  Xen debug keys, and Ctrl-A three times again to go back to dom0.
- dom0's kernel finds out at boot that it runs at EL1 under Xen:

  ```text
  [dom0] ~ # dmesg | grep -i xen | head -3
  [    0.000000] Xen 4.22 support found
  [    0.134267] xen:grant_table: Grant tables using version 1 layout
  [    0.137845] xen:events: Using FIFO-based ABI
  ```

  "support found" means the device tree has a `hypervisor` node. Xen added it before
  starting dom0.
- What makes dom0 special is a *permission* that Xen checks on certain hypercalls,
  not a different CPU level:

  ```text
  [dom0] ~ # cat /proc/xen/capabilities
  control_d
  ```

  `control_d` = this domain may control other domains (create, destroy, map their
  memory). A domU's kernel runs at the same EL1, but Xen refuses such hypercalls from
  it.

## 6. Check your understanding

<details>
<summary>1. A program at EL0 executes <code>msr TTBR0_EL1, x0</code> (write the page-table base register). What happens?</summary>

The CPU doesn't execute it. Writing an EL1 system register from EL0 is forbidden, so
it raises a synchronous exception (undefined instruction) to EL1. Linux then kills the
program with `SIGILL`.
</details>

<details>
<summary>2. Why is it called an "exception level" and not a "privilege level"?</summary>

Because the only way to *enter* a level is to take an exception to it. Levels and
exceptions are two sides of the same mechanism: an exception has a target level,
and a level is defined by which exceptions it handles.
</details>

<details>
<summary>3. dom0 and a domU both run their kernels at EL1. Where does the difference in their power come from?</summary>

From Xen at EL2. Xen decides what each domain's stage-2 tables map (memory and
devices), which interrupts it gets, and which hypercalls it may make (`control_d` for
dom0). The CPU level is the same; the permissions enforced by the level above are
different.
</details>

<details>
<summary>4. Linux on Versal without Xen: which ELs are used?</summary>

EL3: TF-A (Trusted Firmware-A, loaded by the PLM). EL2: usually only briefly, U-Boot
runs there and Linux starts there. Linux either drops to EL1 or keeps EL2 for KVM.
EL1: the Linux kernel. EL0: applications.
</details>

## Further reading (checked online on 2026-12-08)

- **Arm: Learn the architecture – AArch64 Exception Model** (document 102412).
  Exception levels, the vector table, `ESR`/`ELR`/`SPSR`, routing:
  <https://developer.arm.com/documentation/102412/latest/>
- **Arm: Learn the architecture – AArch64 Virtualization** (document 102142).
  EL2, traps, virtual exceptions, stage 2: <https://developer.arm.com/documentation/102142/latest/>
- **Linux kernel: "Booting AArch64 Linux"**. The exception level and register state
  the kernel expects at entry: <https://www.kernel.org/doc/html/latest/arch/arm64/booting.html>
- **Xen command-line options**, entry `vwfi (arm)`:
  <https://xenbits.xen.org/docs/unstable/misc/xen-command-line.html>
- **OSTEP, chapter 6 "Mechanism: Limited Direct Execution"**. System calls and
  traps explained from first principles: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
