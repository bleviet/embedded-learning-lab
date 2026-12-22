# A5 · Virtual memory and the MMU

> **Diátaxis type:** Explanation · **Reading time:** about 35 minutes
> **Previous:** [A4 · Privilege levels and exceptions](a4-privilege-levels-and-exceptions.md) · **Next:** [A6 · What an operating system does](a6-what-an-operating-system-does.md)

After this chapter you will understand:

- why the addresses a program uses are **not** the addresses on the bus;
- how the **MMU** translates them, in hardware terms (a lookup in RAM, plus a
  cache called the TLB);
- **two-stage translation**: the mechanism that lets Xen give each guest its own
  "physical" memory. This is the most important hardware feature for part B.

---

## 1. The problem

In chapter A2 every address was a real bus address. That works for one program, but
an operating system runs hundreds:

- every program is linked to run at the same addresses (for example starting at
  `0x0000_aaaa_0000_0000`);
- one program must not read or overwrite another's memory, or the kernel's;
- physical RAM gets fragmented, yet a program wants one large contiguous block;
- a program should not be able to touch a device by knowing its address.

The fix is to put a **translator** between the CPU and the bus: the **MMU** (memory
management unit). Every address the CPU produces for a load, a store or an instruction
fetch is a **virtual address (VA)**. The MMU converts it into a **physical address
(PA)** before it reaches the interconnect. Each program gets its own translation, so
each one sees its own private address space.

## 2. Pages: translation in 4 KiB blocks

Translating every byte address separately would need an impossibly large table, so
memory is divided into **pages**, usually 4 KiB. The lower 12 bits of an address
(the byte inside the page) pass through unchanged. Only the upper part, the **page
number**, is translated:

```text
 virtual address (48 bits used)
 ┌──────────┬──────────┬──────────┬──────────┬──────────────┐
 │ 47 … 39  │ 38 … 30  │ 29 … 21  │ 20 … 12  │   11 … 0     │
 │ level 0  │ level 1  │ level 2  │ level 3  │ byte offset  │
 │ index    │ index    │ index    │ index    │ (unchanged)  │
 └──────────┴──────────┴──────────┴──────────┴──────────────┘
      9 bits     9 bits     9 bits     9 bits      12 bits
```

![Address translation, one and two stages](../../img/en/a5-translation.drawio.svg)

### The page table is a tree in RAM

The translation table is too big to keep in the CPU, so it lives in ordinary RAM.
The kernel builds it; the MMU only reads it. It's a tree with up to 4 levels. Each
level is one 4 KiB page holding 512 entries of 8 bytes (512 = 2⁹, hence 9 index bits
per level):

1. a system register (`TTBR0_EL1` for user space) holds the physical address of the
   level-0 table;
2. bits 47…39 of the VA select an entry in it, which points to a level-1 table;
3. bits 38…30 select an entry in that table, and so on down to level 3;
4. the level-3 entry contains the **physical page number** plus **attributes**; the
   PA is that page number with the 12 offset bits appended.

In hardware terms, the **table walk** is a small FSM in the MMU that performs up to
4 dependent bus reads. That would make every memory access 5 times slower, so the MMU
has a cache of recent translations: the **TLB** (translation lookaside buffer). A TLB
is a small, fully associative lookup table, essentially a **CAM** with page number
in and physical page + attributes out. A TLB hit costs nothing; a miss costs a walk.

### Every entry carries attributes

A page table entry contains more than an address. Among other things:

| Attribute | Meaning | Connection |
|---|---|---|
| valid | Is there a mapping at all? | invalid → fault |
| access permissions | read-only or read/write; accessible from EL0 or only EL1 | user programs can't touch kernel memory |
| execute-never | may instructions be fetched from here? | data can't be executed by mistake |
| memory type | **Normal** (cacheable) or **Device** (no cache, no reordering) | the "registers aren't memory" table in chapter A2 |

### When translation fails: a fault

If the entry is invalid, or the access breaks a permission, the MMU doesn't send
anything to the bus. It raises a synchronous exception (chapter A4), a *data abort*
or *instruction abort*, with the faulting address in `FAR_EL1`. The kernel then
decides:

- the page is valid but not loaded yet (for example still on disk) → load it, fix
  the table, return with `eret`, and the program never notices (*demand paging*);
- the program accessed something it must not → kill it: the famous
  **"Segmentation fault"**.

## 3. Two stages: how a hypervisor virtualises memory

Now add Xen. A guest kernel such as dom0's Linux believes it owns the machine. It
builds page tables and writes "physical" addresses into them. But these addresses
can't be the real ones: two guests would both use address `0x4000_0000`.

Arm's virtualisation extensions solve this with a **second translation stage**,
controlled from EL2:

| | Stage 1 | Stage 2 |
|---|---|---|
| Translates | VA → **IPA** (intermediate physical address) | IPA → PA |
| Tables built by | the guest kernel (EL1) | **Xen** (EL2), one set per domain |
| Base register | `TTBR0_EL1` / `TTBR1_EL1` | `VTTBR_EL2` |
| The guest can see it? | yes, it wrote it | **no**: invisible and unchangeable from EL1 |
| Fault goes to | the guest kernel (EL1) | **Xen** (EL2) |

The IPA is what the guest *believes* is physical. Only after stage 2 does an address
reach the bus. The guest can't avoid stage 2: no EL1 instruction disables or modifies
it. **This is the hardware basis of isolation between domains.** A domain can only
reach memory and devices that Xen put into its stage-2 tables. Everything else
doesn't exist for it.

When a stage-2 translation fails, Xen gets the exception at EL2. This is how Xen
**emulates** devices: it deliberately leaves a hole in stage 2 where a virtual device
should be (for example the guest's virtual GIC distributor, or the `vpl011` UART of a
dom0less guest). Every guest access to it traps into Xen, which looks at `ESR_EL2`
("store, 4 bytes, register x3") and does what the device would have done.

### Memory types combine

Stage 2 also has memory attributes. The resulting type is the *stricter* of the two
stages: if either says Device, the access is treated as Device. That's why Xen can map
dom0's MMIO regions with a permissive type and leave the exact choice to dom0's driver.

## 4. See it in the lab

### dom0: mapped 1:1, but still filtered

At boot, Xen prints how it built dom0's memory:

```text
(XEN) Allocating 1:1 mappings totalling 1024MB for d0:
(XEN) BANK[0] 0x000000c0000000-0x00000100000000 (1024MB)
```

**1:1** means that IPA = PA for dom0. Xen gives dom0 real physical RAM at the same
addresses it believes it has. On Arm, dom0 is mapped this way because it drives real
devices that do DMA with physical addresses. dom0 confirms it:

```text
[dom0] ~ # cat /proc/iomem | grep "System RAM"
c0000000-ffffffff : System RAM
```

1:1 doesn't mean "everything". Xen then maps each device region it gives to dom0,
and logs it:

```text
(XEN)   - MMIO: 0009020000 - 0009020018 P2MType=5
```

`P2MType=5` is `p2m_mmio_direct_c` (from `xen/arch/arm/include/asm/p2m.h`): a direct
stage-2 mapping of a device region. The UART at `0x0900_0000` gets **no** such line:
it isn't in dom0's stage 2, which is why it's missing from dom0's `/proc/iomem`
(chapter A2). Xen's summary lists everything dom0 got. Xen prints it when you press the debug key
**q** on the Xen console (Tutorial 1, step 5):

```text
(XEN) Rangesets belonging to domain 0:
(XEN)     Interrupts { 34-38, 48-79 }
(XEN)     I/O Memory { 0-7fff, 9010, 9020, a000-a003, 10000-3efff, … }
```

`I/O Memory` lists page numbers (address ÷ 4 KiB): `9010` = `0x0901_0000` (RTC),
`9020` = `0x0902_0000` (fw_cfg). There is no `9000` (UART). The interrupts likewise
skip 33.

### A domU: a fresh, fake physical address space

A guest started with `xl create` is **not** mapped 1:1. Whatever physical RAM Xen
finds free, the guest always sees its RAM starting at IPA `0x4000_0000`. That's
`GUEST_RAM0_BASE` in Xen's public header `xen/include/public/arch-arm.h`, part of the
fixed *guest memory map* that every Xen-on-Arm guest is built for. Tutorial 2 lets you
check this inside a guest.

On the website, the next figure is a model you can turn. The three kinds of address
are three planes: VA, IPA and PA. Follow one address down through stage 1 and stage 2,
for dom0 and for domU, and see two accesses that end at a hole in the middle plane. On
GitHub the link opens the model's data file.

[Three address planes, with four accesses to step through](../../scenes/a5-memory-planes.json)

## 5. Check your understanding

<details>
<summary>1. Why do the lower 12 bits pass through the MMU unchanged?</summary>

Pages are 4 KiB = 2¹² bytes, and translation maps whole pages. The position of a byte
inside its page is the same in the virtual and the physical page.
</details>

<details>
<summary>2. dom0 is mapped 1:1. Then why does it need stage 2 at all?</summary>

As a filter. 1:1 only says *where* the mapped addresses go. Stage 2 also decides
*what* is mapped: Xen's own memory, the other domains' memory and Xen's UART are absent,
so dom0 can't reach them even though it runs with full EL1 privileges.
</details>

<details>
<summary>3. A domU writes to IPA <code>0x0300_1000</code>, its virtual GIC distributor (<code>GUEST_GICV3_GICD_BASE</code>). Nothing is mapped there in stage 2. What happens?</summary>

A stage-2 data abort to EL2. Xen reads `ESR_EL2` and `HPFAR_EL2` (the faulting IPA),
recognises the vGIC region, emulates the register write (for example enabling a
virtual interrupt), advances the guest's PC past the instruction, and returns with
`eret`. The guest can't tell this apart from a real device.
</details>

<details>
<summary>4. Why do TLBs matter for real-time systems on Versal?</summary>

A TLB miss under two-stage translation can need many memory reads: each of up to 4
stage-1 table reads is itself an IPA that needs a stage-2 walk. This makes worst-case
memory latency longer and less predictable. Real-time designs use large pages and
static memory layouts (for example Xen's static memory and cache colouring, see
`docs/exercises.md`, section 7) to reduce it.
</details>

## Further reading (checked online on 2026-12-08)

- **OSTEP, chapters 13, 15, 18, 19**: "Address Spaces", "Address Translation",
  "Introduction to Paging", "Translation Lookaside Buffers". The clearest
  introduction there is: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- **Arm: Learn the architecture – AArch64 memory management** (document 101811).
  Translation tables, TLBs, memory attributes:
  <https://developer.arm.com/documentation/101811/latest/>
- **Arm: Learn the architecture – AArch64 Virtualization** (document 102142),
  section on stage 2 translation: <https://developer.arm.com/documentation/102142/latest/>
- **AMD Adaptive Computing wiki: Xen Hypervisor**. Xen on Zynq UltraScale+ and Versal,
  including cache colouring: <https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842530/Xen+Hypervisor>
