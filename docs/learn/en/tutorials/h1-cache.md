# Tutorial H1 · The cache: a copy close by

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 60 minutes.
> **You need:** [Tutorial C3](c3-neorv32.md) done (same tools: GHDL, a RISC-V GCC,
> `make`, a host `gcc`). The overview in [H0 §6](../explanation/h0-how-we-got-here.md#6-cache-19651969)
> helps but isn't required.
> **You'll edit:** nothing. You run four small C programs and change the cache with
> `make` variables.

[H0](../explanation/h0-how-we-got-here.md) told the story in one line: logic got faster
much sooner than memory did, so the CPU keeps **a copy close by** of the data it's
using. This tutorial makes that line measurable. You give NEORV32 a slow external
memory, put its data cache in front of it, and count cycles and misses with the CPU's
own counters. You will see:

1. the same loop uncached, with a cold cache, and with a warm cache: 56, 21 and 15
   cycles per load;
2. why the cache fetches whole blocks, and the case where that makes it **slower**
   than no cache;
3. the cliff when the data no longer fits, and two words that keep evicting each
   other although the cache is almost empty;
4. the price of the copy: a DMA device and the CPU that disagree about one word in
   memory, until you add one instruction.

As in C3, you can look at every signal. Here the "DRAM" is VHDL in your testbench, so
you decide how slow it is.

![The lab: NEORV32 with a data cache, and a testbench that is a slow memory, a DMA device and the checker](../../img/en/h1-lab-setup.drawio.svg)

---

## Step 0 · Get the lab

```bash
cd docs/learn/examples/h1-cache
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

`make fetch` clones the same NEORV32 release as C3 into `work/labs/h1/neorv32`.
The testbench [`tb_h1.vhdl`](../../examples/h1-cache/tb_h1.vhdl) differs from C3's
in four ways:

- **`DCACHE_EN => true`**: a data cache of `DC_BLOCKS` × `DC_BLOCK` bytes, by default
  32 blocks of 32 bytes = **1 KiB**. NEORV32's cache is *direct-mapped* and
  *write-back*; both words get explained below.
- **`XBUS_EN => true`**: NEORV32's external bus. Every address that isn't IMEM, DMEM
  or a peripheral goes out on it. The testbench answers it as a **slow memory**: the
  first word of an access takes `LAT` = 40 cycles, each further word of a burst takes
  1. That's how DRAM behaves: opening a row is slow, streaming from it is fast.
- **Two windows on one memory.** The testbench decodes only address bits 15..0, so the
  same 64 KiB appear at `0x4000_0000` and at `0xF000_0000`. NEORV32 never caches
  addresses from `CACHE_UC_BASE` = `0xF000_0000` upward (that's where its peripherals
  are). So `CACHED[i]` and `UNCACHED[i]` in [`fw/lab.h`](../../examples/h1-cache/fw/lab.h)
  are the same word, one read through the cache and one around it.
- **Two more counters** (`RISCV_ISA_Zihpm`): `mhpmcounter3` counts data-cache misses,
  `mhpmcounter4` counts cycles in which the CPU waits for a load or store. `MEASURE()`
  in `lab.h` reads them, with `mcycle` and `minstret`, before and after a piece of code.

---

## Step 1 · One loop, three times

[`fw/sum.c`](../../examples/h1-cache/fw/sum.c) writes 0..127 into 128 words (512 bytes)
of the slow memory, then sums them three times with the same function:

```c
MEASURE(unc,  s1 = sum(UNCACHED, N));   /* around the cache          */
MEASURE(cold, s2 = sum(CACHED, N));     /* through it, cache empty   */
MEASURE(warm, s3 = sum(CACHED, N));     /* through it, data inside   */
```

```bash
make run PROG=fw/sum.c
```

```text
sum = 8128 8128 8128
uncached: 7226 cycles, 527 instructions, 0 misses, 5389 wait cycles, 56 cycles/load
cold:     2794 cycles, 527 instructions, 16 misses, 944 wait cycles, 21 cycles/load
warm:     1981 cycles, 527 instructions, 0 misses, 129 wait cycles, 15 cycles/load
tb_h1.vhdl:192:5:@1024275ns:(report note): external bus: 256 word reads, 128 word writes, 272 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1024275ns:(report note): result = 8128 after 102418 cycles
tb_h1.vhdl:200:5:@1024275ns:(report note): PASS
```

The same 527 instructions each time; only the waiting differs.

| Run | Cycles per load | What happened |
|---|---|---|
| uncached | 56 | every load goes out: 40 cycles of latency plus about 15 for the loop itself (C3 showed ≈ 4 cycles per instruction, the loop has 4) |
| cold | 21 | 16 misses for 128 loads: each miss fetches a **block** of 8 words (32 bytes) as one burst. 944 / 16 = **59 wait cycles per miss**, but the next 7 loads hit |
| warm | 15 | 0 misses: the loop runs at its own speed. The 129 wait cycles are the cache's own price: about **1 extra cycle per hit** |

The testbench's last report checks this from the memory side. 128 words were written
uncached, one at a time (128 slow accesses). The uncached sum read 128 words one at a
time (128 more). The cold run read 16 bursts of 8 words (16 slow accesses, 128 words).
128 + 128 + 16 = 272 slow accesses, 128 + 128 = 256 words read. The warm run didn't
touch the bus at all.

### How does the cache know?

A miss fetches a block, but where does it put it, and how does a later load find it?
The cache splits every address into three fields:

![Looking up address 0x4000_0100: the index selects one row, the tag says whose copy it is](../../img/en/h1-lookup.drawio.svg)

- **offset** (bits 4..0): which byte inside the 32-byte block;
- **index** (bits 9..5): which of the 32 rows. A direct-mapped cache has exactly one
  place for every address: row = (address / 32) mod 32;
- **tag** (bits 31..10): the rest of the address, stored next to the data so the cache
  can tell *whose* copy is in the row. A load hits if the row is **valid** and its tag
  equals the address's tag.

Hardware-wise that's a small RAM for the data, a RAM for tag + valid + dirty, and one
comparator. It's all in `rtl/core/neorv32_cache.vhd` (the state machine) and
`neorv32_cache_ram.vhd` if you want to read it.

The textbook formula for this step is the **average memory access time**
(Hennessy & Patterson):

> AMAT = hit time + miss rate × miss penalty

With the cold numbers: miss rate = 16 / 128 = 12.5 %, miss penalty ≈ 59 cycles, so a
load costs on average about 1 + 0.125 × 59 ≈ 8 wait cycles. Measured: 944 / 128 = 7.4.
The next two steps change the miss rate.

---

## Step 2 · Spatial locality: what a block buys, and what it costs

A miss fetches 8 words because programs tend to use the **neighbours** of what they just
used: arrays, structs, the stack, the next instruction. That's *spatial locality*.
[`fw/stride.c`](../../examples/h1-cache/fw/stride.c) tests it: always 128 loads, cache
empty each time, but the distance between two loads (the **stride**) doubles from 4 to
64 bytes.

```bash
make run PROG=fw/stride.c
```

```text
cache: 32 blocks of 32 bytes
stride 4 bytes: 16 misses for 128 loads, 24 cycles/load
stride 8 bytes: 32 misses for 128 loads, 30 cycles/load
stride 16 bytes: 64 misses for 128 loads, 43 cycles/load
stride 32 bytes: 128 misses for 128 loads, 68 cycles/load
stride 64 bytes: 128 misses for 128 loads, 68 cycles/load
tb_h1.vhdl:192:5:@1173605ns:(report note): external bus: 2944 word reads, 0 word writes, 368 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1173605ns:(report note): result = 128 after 117351 cycles
tb_h1.vhdl:200:5:@1173605ns:(report note): PASS
```

Misses = loads × stride / 32, until every load lands in a new block. From then on,
look at the price: **68 cycles per load, more than the 56 of step 1 without any
cache.** Each miss fetches 8 words (40 + 7 cycles), and the program uses one of them.
The cache assumes locality. When the program has none, each miss fetches 7 words the
program never uses, and the cache costs more than it saves.

### Predict: bigger blocks

Same cache size (1 KiB), but 16 blocks of 64 bytes. Which strides get better, which get
worse? Write it down, then:

```bash
make run PROG=fw/stride.c DC_BLOCKS=16 DC_BLOCK=64 EXPECT=128
```

<details>
<summary>Output</summary>

```text
cache: 16 blocks of 64 bytes
stride 4 bytes: 8 misses for 128 loads, 21 cycles/load
stride 8 bytes: 16 misses for 128 loads, 25 cycles/load
stride 16 bytes: 32 misses for 128 loads, 32 cycles/load
stride 32 bytes: 64 misses for 128 loads, 47 cycles/load
stride 64 bytes: 128 misses for 128 loads, 76 cycles/load
tb_h1.vhdl:196:5:@1122805ns:(report note): result = 128 after 112271 cycles
tb_h1.vhdl:200:5:@1122805ns:(report note): PASS
```

Small strides halve their misses: one slow access now brings 16 words. But at stride 64
every miss streams 16 words for one, and the price grows from 68 to 76 cycles. Bigger
blocks are better for streaming and worse for scattered accesses. With a fixed cache
size they also mean fewer rows, which makes the conflicts of step 3 more likely. Block
size is a compromise; the Cortex-A72 in Versal uses 64-byte lines.
</details>

---

## Step 3 · The working set, and two words that don't get along

The warm run in step 1 had no misses because 512 bytes fit into 1 KiB. What if they
don't? [`fw/workset.c`](../../examples/h1-cache/fw/workset.c) has two parts.
**A** sums arrays of ¼, ½, 1 and 2 × the cache size, four passes each, and measures
passes 2 to 4. **B** reads two words in turns, 100 times: once 32 bytes apart, once
exactly 1 KiB (one cache size) apart.

```bash
make run PROG=fw/workset.c
```

```text
cache: 1024 bytes (32 blocks of 32 bytes)
A: array size -> misses in passes 2..4, cycles/load
  256 bytes: 0 misses, 15 cycles/load
  512 bytes: 0 misses, 15 cycles/load
  1024 bytes: 0 misses, 15 cycles/load
  2048 bytes: 192 misses, 21 cycles/load
B: two words, 100 rounds -> misses
  32 bytes apart: 2 misses, 23 cycles/round
  1024 bytes apart: 200 misses, 124 cycles/round
tb_h1.vhdl:192:5:@1855325ns:(report note): external bus: 4112 word reads, 0 word writes, 514 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@1855325ns:(report note): result = 7 after 185523 cycles
tb_h1.vhdl:200:5:@1855325ns:(report note): PASS
```

**A** is a cliff, not a slope. Up to 1 KiB every repeated pass hits. At 2 KiB *every*
block misses in *every* pass (64 blocks × 3 passes = 192). The array walks through the
cache from row 0 to 31 twice per pass, and the second half always evicts the first
before it's needed again. Being one byte too large costs as much as being much too large.

**B** is stranger. Two words, 8 bytes of data, in a 1 KiB cache, and **every load
misses**. Look at the lookup diagram: `0x4000_0000` and `0x4000_0400` have the same
index (row 0) and different tags. A direct-mapped cache has exactly one place for both,
so each load throws out the other.

Mark Hill's classic sorting of misses (the "three Cs", from his 1987 PhD thesis) names
what you just saw:

| Miss type | Cause | Seen in | Fix in hardware |
|---|---|---|---|
| **compulsory** | first touch of a block | step 1 cold, pass 1 in A | bigger blocks, prefetching |
| **capacity** | the working set is larger than the cache | A at 2 KiB | a bigger cache |
| **conflict** | addresses compete for the same row | B at 1 KiB | **associativity**: 2, 4 … places per index, chosen by a replacement policy |

A *2-way set-associative* cache would have two rows per index, and B would hit after
the first round. It costs a second tag comparator and a choice which way to replace.
The Cortex-A72's L1 data cache, for example, is 2-way set-associative with 64-byte
lines.
Software can avoid conflicts too: don't place data that is used together exactly a
cache size apart.

---

## Step 4 · The price: two copies of one word

H0 said every "copy close by" costs **coherency**: there are now two versions of the
data, and someone must keep them in agreement. The CPU sees its copy, but other masters
on the bus see memory. In an FPGA design those are your DMA engines and your IP cores.
[`fw/stale.c`](../../examples/h1-cache/fw/stale.c) shares one word (offset `0x100`)
between the CPU and the testbench's DMA device:

```bash
make run PROG=fw/stale.c
```

```text
a) CPU writes 111 through the cache
tb_h1.vhdl:165:11:@51495ns:(report note): DMA device reads  0x40000100 in memory: 0
b) CPU flushes (fence w,w)
tb_h1.vhdl:165:11:@84375ns:(report note): DMA device reads  0x40000100 in memory: 111
c) device writes 222, CPU reads again
tb_h1.vhdl:169:11:@123615ns:(report note): DMA device writes 0x40000100 in memory: 222
   CPU reads 111 through the cache, 222 around it
d) CPU invalidates (fence r,r) and reads again
   CPU reads 222 through the cache
tb_h1.vhdl:192:5:@342555ns:(report note): external bus: 17 word reads, 8 word writes, 4 accesses paid the full latency of 40 cycles
tb_h1.vhdl:196:5:@342555ns:(report note): result = 222 after 34246 cycles
tb_h1.vhdl:200:5:@342555ns:(report note): PASS
```

Both directions go wrong:

- **a) CPU to device.** NEORV32's cache is **write-back**: a store only changes the copy
  and marks the row **dirty**. Memory gets the value later, when the row is evicted.
  The device reads memory and sees 0. A *write-through* cache would also write memory
  at once, at the price of a bus access per store.
- **b)** `fence w,w` makes NEORV32 write every dirty row back (a **clean**, or
  *flush*). The 8 word writes in the bus report are this one block. Now the device
  sees 111.
- **c) Device to CPU.** The device writes 222 into memory. The CPU still holds a valid,
  clean copy of the block, so its load hits and returns **111: stale data**. The
  uncached window, which reads memory, shows 222.
- **d)** `fence r,r` drops every clean row (an **invalidate**). The next load misses,
  fetches the block, and returns 222.

`fence` is the RISC-V instruction that orders memory accesses; NEORV32 uses it to clean
and invalidate its caches (see `lab_cache_flush()` and `lab_cache_invalidate()` in
`lab.h`). Every architecture has a version of these two operations:

| | Before the device **reads** what the CPU wrote | Before the CPU **reads** what the device wrote |
|---|---|---|
| operation | clean (write back) | invalidate |
| NEORV32 | `fence w,w` | `fence r,r` |
| RISC-V Zicbom | `cbo.clean` | `cbo.inval` |
| Arm (AArch64) | `DC CVAC` | `DC IVAC` |
| Linux driver | `dma_sync_single_for_device()` | `dma_sync_single_for_cpu()` |

In a Linux driver you call the last row, and the kernel emits the instructions for the
architecture: that's [A6](../explanation/a6-what-an-operating-system-does.md)'s
"driver" layer at work. The alternative is hardware **coherency**: an interconnect that
lets devices snoop the CPU's caches, so no one has to remember. It costs area,
power and design effort. With two CPU cores the same problem appears between their
caches; that's a later chapter.

The bug from step c is a classic in FPGA SoCs. Your IP core writes results by DMA,
the CPU reads old values, and everything works in the simulation without a cache and
fails on the board.

---

## Step 5 · Optional: no cache at all

```bash
make run PROG=fw/sum.c DCACHE=0
```

```text
sum = 8128 8128 8128
uncached: 7097 cycles, 527 instructions, 0 misses, 5249 wait cycles, 55 cycles/load
cold:     7097 cycles, 527 instructions, 0 misses, 5247 wait cycles, 55 cycles/load
warm:     7101 cycles, 527 instructions, 0 misses, 5249 wait cycles, 55 cycles/load
tb_h1.vhdl:196:5:@1138015ns:(report note): result = 8128 after 113792 cycles
tb_h1.vhdl:200:5:@1138015ns:(report note): PASS
```

Without the cache all three runs cost the same, and the uncached run is **1 cycle per
load faster** than with the cache present (55 vs 56). Even an access that bypasses the
cache has to pass its checks. A cache isn't free even when you don't use it.

---

## Where you meet this

- **Versal APU** (Cortex-A72, first-generation Versal devices): per core 48 KiB
  instruction and 32 KiB data L1 cache, 1 MiB shared L2. Linux, Xen and your applications run with these caches on all the time. Step 3
  is why "the code got 3 × slower when the table grew" is often not a bug.
- **Versal RPU** (Cortex-R5F): 32 KiB instruction and 32 KiB data cache per core
  **and** 128 KiB of tightly-coupled memory (TCM), a RAM next to the core with fixed
  latency (256 KiB when the two cores run in lock-step). Real-time code puts its hot code and data
  into TCM. Step 1 showed why: the same loop took 21 or 15 cycles per load depending on
  history. If you have to *guarantee* a deadline, a timing that depends on history is
  a problem: worst-case execution time analysis has to bound it (Wilhelm et al.). The RTOS
  chapter (H2) continues from here.
- **Your DMA IP**: step 4. Either the interconnect is coherent, or the driver cleans and
  invalidates, or the buffer is uncached (like the `0xF000_0000` window).

---

## What you've achieved

- You measured the memory wall and the cache's answer on real RTL: 56, then 21, then 15
  cycles per load.
- You know how a direct-mapped cache finds a word (offset, index, tag, valid, dirty)
  and where that is in NEORV32's VHDL.
- You saw the three kinds of misses happen and know the hardware answer to each.
- You saw the cache lose: no locality (68 > 56) and an unused cache (56 > 55).
- You produced stale data in both directions and fixed it with clean and invalidate,
  the same operations a Linux DMA driver performs.

---

## Check your understanding

<details>
<summary>1. A loop reads a 4 KiB table once, start to end. Will a 1 KiB cache help, and why?</summary>

Yes, through spatial locality alone: it's step 2 at stride 4. Each miss brings 8 words,
so 7 of 8 loads hit (the cold run of step 1: 21 instead of 56 cycles per load). The
table not fitting doesn't matter, because nothing is read twice. Capacity only matters
for reuse (step 3).
</details>

<details>
<summary>2. With 32-byte blocks and 32 rows, which addresses share a row with 0x4000_0100?</summary>

Every address with the same bits 9..5, that is every `0x4000_0100 + k × 1024`
(`0x4000_0500`, `0x4000_0900`, …). In general: addresses one cache size apart. It's
the pattern of step 3B and of the note in the lookup diagram.
</details>

<details>
<summary>3. Your IP core writes a frame into DDR by DMA and raises an interrupt. The Linux driver then reads the frame and sometimes sees parts of the previous one. What's missing?</summary>

The invalidate before reading (step 4 c/d): the CPU still has blocks of the old frame
in its cache, and its loads hit them. In Linux the DMA API does it,
`dma_sync_single_for_cpu()` or the unmap of a streaming mapping, unless the device is
connected coherently. "Sometimes" because it depends on which blocks are still cached:
the history-dependent timing from H0 shows up as history-dependent data.
</details>

<details>
<summary>4. Why does NEORV32 make 0xF000_0000 and up uncached, and why would you want that for a peripheral?</summary>

Peripherals live there (`0xFFE0_0000`). A status register changes by itself, and a
cached copy would show an old value forever. A write to a control register must reach
the device now, not when the row gets evicted. Every SoC marks device memory uncached:
Arm with the memory attributes in its page tables
([A5](../explanation/a5-virtual-memory-and-the-mmu.md)), NEORV32 with one fixed address
boundary.
</details>

**Next:** back to the [learning path](../../README.md), or re-read
[H0](../explanation/h0-how-we-got-here.md) §6 and §7: the next chapter (H2, bare metal
vs. RTOS) picks up the RPU and its TCM.

## References

- NEORV32 data sheet <https://stnolting.github.io/neorv32/>, sections
  [processor-internal data cache](https://stnolting.github.io/neorv32/#_data_cache_dcache),
  [external bus interface](https://stnolting.github.io/neorv32/#_processor_external_bus_interface_xbus),
  [hardware performance monitors](https://stnolting.github.io/neorv32/#_zihpm_isa_extension)
- NEORV32 source, v1.13.9: `rtl/core/neorv32_cache.vhd` ("direct-mapped",
  "write-back & write-allocate"), `neorv32_core_complex.vhd` (how `fence` cleans and
  invalidates)
- Hennessy & Patterson, *Computer Architecture: A Quantitative Approach*, 6th ed.,
  appendix B (AMAT, the three Cs, associativity)
- M. D. Hill, *Aspects of Cache Memory and Instruction Buffer Performance*, PhD thesis,
  UC Berkeley, 1987 (the three Cs); M. D. Hill, A. J. Smith, "Evaluating Associativity
  in CPU Caches", IEEE Transactions on Computers 38(12), December 1989
- M. V. Wilkes, "Slave Memories and Dynamic Storage Allocation", IEEE Transactions on
  Electronic Computers, April 1965
- R. Wilhelm et al., "The worst-case execution-time problem", ACM TECS 7(3), 2008
- Arm Cortex-A72 and Cortex-R5 Technical Reference Manuals (caches, TCM)
- RISC-V Zicbom (cache-block management) in the RISC-V CMO specification
- Arm A-profile architecture: `DC CVAC`, `DC IVAC`
- Linux kernel, *Dynamic DMA mapping Guide* (dma-api-howto)
- AMD Versal Adaptive SoC Technical Reference Manual (AM011): APU and RPU memory

All checked online; see [references](../references.md), Part H.
