# Tutorial H3 · Multicore: two cores, one memory

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 75 minutes (each simulation takes up to a minute).
> **You need:** [Tutorial C3](c3-neorv32.md) done (same tools: GHDL, a RISC-V GCC,
> `make`, a host `gcc`), and [H1](h1-cache.md), because steps 3 and 4 are about caches.
> [H0 §10](../explanation/h0-how-we-got-here.md#10-multicore-20012005) tells the story
> this tutorial measures.
> **You'll edit:** nothing. You run four programs and switch options with `make`
> variables.

When clock rates stopped rising in the mid-2000s, chip makers used the extra transistors
for more cores instead ([H0 §10](../explanation/h0-how-we-got-here.md#10-multicore-20012005)).
H0 named the price in one sentence: software only gets faster if it's written in
parallel, cores that share memory must keep their caches coherent, and code that shares
data needs locks. This tutorial makes each part of that sentence happen on hardware you
can read.

NEORV32 can be built with two cores (`DUAL_CORE_EN`). They share one bus, one program
memory and one data memory. With `CACHES=1` each core gets its own instruction and data
cache, and the two data caches **don't** watch each other: there's no hardware
coherence. That's unusual for a processor that runs Linux, and ideal for learning,
because every problem that coherent hardware hides from you shows up here in plain
sight.

1. **Speedup:** one job on one core, then split over two. How close to 2× does it get?
2. **A shared counter:** both cores add 1, 1000 times each. Plain, atomic, and with a lock.
3. **Handing over a value:** core 0 writes data and a flag, core 1 waits for the flag.
   Four variants, with caches that aren't coherent.
4. **Two counters in one cache block:** each core writes only its own counter.

![The lab: two NEORV32 cores, each with optional caches, one bus arbiter, one memory](../../img/en/h3-lab-setup.drawio.svg)

---

## Step 0 · Get the lab

```bash
cd docs/learn/examples/h3-multicore
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
```

`make fetch` clones the same NEORV32 release as C3, H1 and H2.

### The hardware

[`tb_h3.vhdl`](../../examples/h3-multicore/tb_h3.vhdl) instantiates `neorv32_top` with
`DUAL_CORE_EN => true`. Two things in the generics matter for this lab:

- **The A extension**, split into its two halves: `RISCV_ISA_Zaamo` (atomic
  read-modify-write instructions such as `amoadd.w`, `amoswap.w`) and `RISCV_ISA_Zalrsc`
  (load-reserved / store-conditional, `lr.w` and `sc.w`). Step 2 needs both.
- **`caches`**, set by `CACHES=1`: a 1 KiB instruction cache and a 1 KiB data cache per
  core (32 blocks of 32 bytes, as in H1).

Both cores reach IMEM, DMEM and the peripherals through **one bus arbiter**, which takes
one access at a time and alternates when both cores want the bus (round-robin). There
are not two memories, and there's no second bus. The testbench's check process works as
in C3: when the program writes GPIO bit 31, it compares bits 30..0 with the `EXPECT`
value from the Makefile. So PASS means "the measurement came out as in this tutorial",
not "the program is correct". In two of the steps, the right result is a wrong answer.

### How the second core starts

After reset only core 0 runs `main()`. Core 1 goes through the start-up code too, then
sleeps until core 0 wakes it. [`fw/lab.h`](../../examples/h3-multicore/fw/lab.h) wraps
NEORV32's library call:

```c
static volatile uint8_t __attribute__((aligned(16))) lab_core1_stack[2048];

static inline int lab_start_core1(int (*fn)(void))
{
    return neorv32_smp_launch(fn, (uint8_t *)lab_core1_stack, sizeof(lab_core1_stack));
}
```

`neorv32_smp_launch` writes where core 1 should start (`fn`) and where its stack is
into core 1's registers in the CLINT, then wakes it with a software interrupt, also
through the CLINT. From then on both cores run at the
same time: two program counters, two register sets, two `mcycle` counters, one memory.
Core 1 needs its own stack because a stack is private working memory, and two cores
pushing onto one stack would overwrite each other's return addresses.

`lab.h` also defines the helpers that steps 2 to 4 use:

```c
static inline void lab_publish(void) { asm volatile ("fence rw, rw" ::: "memory"); }

static inline uint32_t atomic_load(volatile uint32_t *p) { return neorv32_cpu_amoadd((uint32_t)p, 0); }
static inline void atomic_store(volatile uint32_t *p, uint32_t v) { neorv32_cpu_amoswap((uint32_t)p, v); }
static inline uint32_t atomic_add(volatile uint32_t *p, uint32_t v) { return neorv32_cpu_amoadd((uint32_t)p, v); }
```

Hold on to two facts about NEORV32 that you'll need from step 3 on. An atomic
instruction goes **past** the data cache, straight to memory: if the cache holds a
dirty copy of that block, the cache writes it back and drops it first. And
`fence rw,rw` makes the data cache write back every dirty block and then drop every
block; the NEORV32 datasheet calls it the "full synchronization".

---

## Step 1 · Speedup: one job, one core, then two

[`fw/speedup.c`](../../examples/h3-multicore/fw/speedup.c) has a job of 2048 steps. Each
step is a small hash computed in registers (the "compute" kernel). Core 0 first does the
whole job alone, while core 1 is still asleep. Then it starts core 1 on the second half,
does the first half itself, waits until core 1 reports, and adds both results:

```c
uint32_t one = job(0, N);                    /* timed: 1 core  */

lab_start_core1(core1);                      /* timed: 2 cores, from here ... */
uint32_t s0 = job(0, N / 2);                 /* core 1 runs job(N / 2, N) meanwhile */
while (atomic_load(&done1) == 0)
    ;
uint32_t two = s0 + atomic_load(&result1);   /* ... to here */
```

The result the testbench checks is `one == two`, so 1 means both ways got the same sum.
Before you run it: two cores, half the work each. What speedup do you expect?

```bash
make run PROG=fw/speedup.c
```

```text
2 core(s), kernel: compute
1 core:  233520 cycles
2 cores: 156576 cycles
speedup: 1.49
tb_h3.vhdl:80:5:@5022265ns:(report note): result = 1 after 502217 cycles
tb_h3.vhdl:83:5:@5022265ns:(report note): PASS
```

**1.49, not 2.** Look at the diagram again. With `CACHES=0`, every instruction each
core executes is fetched from IMEM over the one bus. Both cores run the same loop and
both need the bus on almost every cycle, so the arbiter makes them take turns. The
second core added compute, but not memory bandwidth. Give each core its own instruction
and data cache, and most fetches stay inside the core:

```bash
make run PROG=fw/speedup.c CACHES=1
```

```text
2 core(s), kernel: compute
1 core:  233582 cycles
2 cores: 118439 cycles
speedup: 1.97
tb_h3.vhdl:80:5:@4842165ns:(report note): result = 1 after 484207 cycles
tb_h3.vhdl:83:5:@4842165ns:(report note): PASS
```

**1.97.** Now swap the job for one that touches memory on every step, the sum of an
8 KiB array (`KERNEL=memory`):

```bash
make run PROG=fw/speedup.c KERNEL=memory
make run PROG=fw/speedup.c KERNEL=memory CACHES=1
```

<details>
<summary>Output (program lines only)</summary>

```text
2 core(s), kernel: memory
1 core:  49187 cycles
2 cores: 29544 cycles
speedup: 1.66
2 core(s), kernel: memory
1 core:  53362 cycles
2 cores: 28303 cycles
speedup: 1.88
```
</details>

| Kernel | `CACHES=0` | `CACHES=1` |
|---|---|---|
| compute (registers) | 1.49 | 1.97 |
| memory (array sum) | 1.66 | 1.88 |

Two lessons in four numbers:

- **A shared resource is a serial part.** Gene Amdahl argued in 1967 that the part of a
  job that can't be spread out limits the gain from more processors. The usual form of
  his argument: if a fraction *p* of the work runs in parallel on *n* cores, the speedup
  is at most 1 / ((1 − *p*) + *p*/*n*). Here the serial part is not only code (starting
  core 1, adding the two halves) but the bus: while one core uses it, the other waits.
  From 1.97, *p* works out to about 0.985; from 1.49, a third of the time behaves as if
  it were serial.
- **The cache didn't help the memory kernel on one core:** 53 362 cycles with caches
  against 49 187 without. Each array element is read once, so a cache can't reuse it
  (H1's stride step), and in a dual-core build with both caches, NEORV32 puts a
  register stage into each core's bus (`neorv32_top.vhd`), so every access that does
  reach the bus takes longer. What the caches buy here is mostly the instruction fetches
  that no longer compete for the bus.

---

## Step 2 · A shared counter

[`fw/race.c`](../../examples/h3-multicore/fw/race.c): both cores add 1 to the same
counter, 1000 times each, so the answer should be 2000. Three versions, each started on
both cores at the same moment:

```c
counter++;                           /* a) plain                      */
atomic_add(&counter, 1);             /* b) one atomic instruction     */
spin_lock(); counter++; spin_unlock();   /* c) a lock around a)          */
```

```bash
make run PROG=fw/race.c
```

```text
2 cores, each adds 1 to one counter 1000 times
plain counter++: counter = 1000 (expected 2000), 36143 cycles
atomic amoadd  : counter = 2000 (expected 2000), 36137 cycles
spinlock (lr/sc): counter = 2000 (expected 2000), 154170 cycles
tb_h3.vhdl:80:5:@2968135ns:(report note): result = 1000 after 296804 cycles
tb_h3.vhdl:83:5:@2968135ns:(report note): PASS
```

The checked result is the plain counter: **1000 of 2000**. Exactly half the increments
are lost. `make dis PROG=fw/race.c` shows why. `counter++` is three instructions:

```text
 19a:	00c62683          	lw	a3,12(a2)
 19e:	0685                	addi	a3,a3,1
 1a0:	00d62623          	sw	a3,12(a2)
```

Load, add, store. If both cores load the same value before either stores, both store
value + 1, and one increment is gone. That's a **race condition**. Here the two cores
run the same loop at the same speed, in lockstep, so they collide on every single
increment. On real hardware the loss would vary from run to run, which makes the bug
much harder to find. The simulation is deterministic and shows it every time.

The atomic version does the read-modify-write as **one** instruction, which goes past the
cache to memory as one indivisible bus operation, so the other core can't get in
between:

```text
 1b0:	00e8a6af          	amoadd.w	a3,a4,(a7)
```

2000, in the same time as the broken version: on this bus an `amoadd` costs about what a
load and a store cost. Atomics work for one word. To protect more (a list, a buffer and
its index, a record of several fields) you need a **lock**. The spinlock in `race.c` is
built from the other half of the A extension:

```text
 1ba:	160f26af          	lr.w.aqrl	a3,(t5)        # load lock, and reserve its address
 1be:	e689                	bnez	a3,1c8              # taken? try again
 1c0:	1aef2eaf          	sc.w.rl	t4,a4,(t5)      # store 1, only if nobody wrote it since lr
 1c4:	fe0e9be3          	bnez	t4,1ba              # sc failed: start over
```

`lr.w` loads the lock word and places a reservation on its address; `sc.w` stores only
if the reservation still holds, and reports in `t4` whether it did. If the other core
wrote the word in between, `sc` fails and the loop starts again. GCC generated this loop
from `__sync_bool_compare_and_swap(&lock, 0, 1)`. Unlocking is an atomic store of 0.

The lock is correct, and **4.3× slower** (154 170 cycles against 36 143): every
increment now costs an `lr`, an `sc`, an `amoswap`, and on top of that the waiting while
the other core holds the lock. Only one core makes progress at a time, which is the
opposite of what the second core was for. The price of sharing is paid on every access
to the shared data, so multicore code tries to share as little as it can: each core
counts in its own variable, and the results are added once at the end, as `speedup.c`
did.

---

## Step 3 · Handing over a value

The most common pattern between two cores is **message passing**: one core prepares
data, then sets a flag; the other waits for the flag, then reads the data.

```c
/* core 0 (producer) */              /* core 1 (consumer) */
data = 42;                           while (flag == 0)
flag = 1;                                ;
                                     use(data);
```

[`fw/flag.c`](../../examples/h3-multicore/fw/flag.c) does exactly this. Core 1 gives up
after 3000 tries and reports 9999. Before core 0 writes anything, it waits until core 1
has read the flag once, so core 1 is already polling, as in a real system. The result is
the value core 1 read from `data`. First without caches:

```bash
make run PROG=fw/flag.c
```

```text
message passing, MODE=0
core 1 read data = 42
tb_h3.vhdl:80:5:@191345ns:(report note): result = 42 after 19125 cycles
tb_h3.vhdl:83:5:@191345ns:(report note): PASS
```

42, as you'd expect: without caches there's only one copy of each variable, in DMEM.
Now with caches. `MODE=0` is the code above, without anything else. What will core 1
read?

```bash
make run PROG=fw/flag.c CACHES=1 MODE=0
```

<details>
<summary>Output</summary>

```text
message passing, MODE=0
core 1 read data = 9999 (gave up: never saw the flag)
tb_h3.vhdl:80:5:@838455ns:(report note): result = 9999 after 83836 cycles
tb_h3.vhdl:83:5:@838455ns:(report note): PASS
```

Core 1 **never sees the flag**. Its first read brought the block with `flag = 0` into
core 1's data cache, and every later read hits that copy. Core 0's `flag = 1` went into
core 0's data cache and stays there: write-back, as in H1. Nobody tells core 1's cache
that its copy is old. That's what "not coherent" means.
</details>

The obvious fix is to make the producer write its data back. `MODE=1` adds `fence w,w`
on core 0 after `data = 42` and again after `flag = 1`. Predict, then run:

```bash
make run PROG=fw/flag.c CACHES=1 MODE=1
```

<details>
<summary>Output</summary>

```text
message passing, MODE=1
core 1 read data = 9999 (gave up: never saw the flag)
tb_h3.vhdl:80:5:@839845ns:(report note): result = 9999 after 83975 cycles
tb_h3.vhdl:83:5:@839845ns:(report note): PASS
```

The same. Now 42 and 1 are in memory, but core 1 still reads its own old copy of the
flag. Publishing on one side isn't enough.
</details>

`MODE=2` adds the other side: core 1 does `fence r,r` before each read of the flag,
which drops its clean cached blocks, so the next read goes to memory.

```bash
make run PROG=fw/flag.c CACHES=1 MODE=2
```

```text
message passing, MODE=2
core 1 read data = 42
tb_h3.vhdl:80:5:@245735ns:(report note): result = 42 after 24564 cycles
tb_h3.vhdl:83:5:@245735ns:(report note): PASS
```

42. And the order of core 0's fences matters too: the first `fence w,w` sits **between**
the two writes. If core 0 wrote both and fenced once at the end, the cache would write
the dirty blocks back in its own order (by cache index, not by program order), and core
1 could see the flag in memory before the data.

Last variant. `MODE=3` uses atomics for the flag (an `amoswap` to set it, an `amoadd` of
0 to read it) and no fences at all. Atomics go to memory, so core 1 will see the flag.
What will it read from `data`?

```bash
make run PROG=fw/flag.c CACHES=1 MODE=3
```

<details>
<summary>Output</summary>

```text
message passing, MODE=3
core 1 read data = 0
tb_h3.vhdl:80:5:@239295ns:(report note): result = 0 after 23920 cycles
tb_h3.vhdl:83:5:@239295ns:(report note): PASS
```

**0.** Core 1 saw the flag and read data that was never written, as far as memory knows:
`data = 42` is still dirty in core 0's cache. The atomic wrote back only its own block
(the flag's; `flag.c` puts `data` and `flag` in different 32-byte blocks on purpose).
This is the worst of the four results: no hang, no error, just a wrong number.
</details>

![Where data and flag are when core 1 looks, in the four modes](../../img/en/h3-message-passing.drawio.svg)

The working version has a name. The writer's fence between data and flag is a
**release**: "everything I wrote before this point is visible before anything I write
after it". The reader's fence after seeing the flag (here: before each read) is an
**acquire**: "nothing I read after this point comes from before it". You need both, as a
pair. That's not specific to NEORV32:

- On processors with **coherent** caches, such as the Cortex-A72 cores of the Versal APU,
  `MODE=0` would eventually see the flag. But Arm's memory model lets a core observe
  another core's writes to different addresses out of order, so core 1 could still see
  `flag = 1` before `data = 42`. The fences come back as barriers (`dmb`) or as
  load-acquire / store-release instructions.
- In C you don't write fences by hand. C11 has `atomic_store_explicit(&flag, 1,
  memory_order_release)` and `atomic_load_explicit(&flag, memory_order_acquire)`; the
  Linux kernel has `smp_store_release()` and `smp_load_acquire()`. The compiler emits
  whatever the target needs, including nothing on a CPU that already guarantees the
  order.

---

## Step 4 · Two counters in one cache block

[`fw/share.c`](../../examples/h3-multicore/fw/share.c) avoids everything that went wrong
in step 2. Core 0 increments only `a`, core 1 increments only `b`, 200 times each. No
variable is written by both cores, and each core publishes every increment with
`fence rw,rw`:

```c
struct counters {
    volatile uint32_t a;
#ifdef PAD
    uint32_t pad[7];         /* 28 bytes: b starts in the next 32-byte block */
#endif
    volatile uint32_t b;
};
```

```bash
make run PROG=fw/share.c
make run PROG=fw/share.c CACHES=1
```

<details>
<summary>Output</summary>

```text
a at 80000020, b at 80000024: the same block
a = 200, b = 200 (expected 200 each)
a at 80000020, b at 80000024: the same block
a = 1, b = 200 (expected 200 each)
```
</details>

Without caches: 200 and 200. With caches: **a = 1**. Core 0's other 199 increments
are lost, although core 1 never wrote `a`. The program's first line says why: `a` and
`b` are 4 bytes apart, in the same 32-byte block. A cache doesn't hold variables, it
holds blocks, and it writes a dirty block back **whole**:

![Two counters in one block: each write-back carries the writer's old copy of the other counter](../../img/en/h3-false-sharing.drawio.svg)

Each core fetches the block, changes its own word, and writes all 32 bytes back,
including its old copy of the other core's counter. Whoever writes back last wins
the whole block. As in step 2, the cores run in lockstep here, so the same core loses
every time; with other timing, both counters lose some. Move `b` into the next block:

```bash
make run PROG=fw/share.c CACHES=1 PAD=1
```

```text
a at 80000020, b at 80000040: different blocks
a = 200, b = 200 (expected 200 each)
tb_h3.vhdl:80:5:@674725ns:(report note): result = 400 after 67463 cycles
tb_h3.vhdl:83:5:@674725ns:(report note): PASS
```

200 and 200. The 28 bytes of padding are the fix.

On coherent hardware this program gives the right answer even without padding: the
coherence protocol hands the block to whichever core writes, and takes it away from the
other (a protocol such as MESI tracks which cache holds each block, and in which state).
But the block then moves back and forth between the two caches on every increment.
That's called **false sharing**: the cores share no data, only a block, and they pay
for it in time, not in wrong results. The fix is the same 28 bytes. The Linux kernel
has a macro for it, `____cacheline_aligned_in_smp`, which gives per-core data its own
cache line.

This also explains why `race.c` is meant for `CACHES=0`. The lock word and the counter
are 12 bytes apart, in one block. With caches, core 1's plain `counter++` writes back
the whole block, lock word included, and the program doesn't finish.

---

## The price list

| What you measured | Number | The price of… |
|---|---|---|
| speedup, compute, no caches | 1.49 | one bus for two cores |
| speedup, compute, with caches | 1.97 | starting core 1 and combining the results |
| shared counter, plain | 1000 of 2000 | a read-modify-write that isn't atomic |
| shared counter, atomic | 2000, same time | nothing extra here, but only for one word |
| shared counter, `lr`/`sc` lock | 2000, 4.3× the time | making the cores take turns |
| message passing, no fences, or only on the writer | never arrives | no coherence |
| message passing, atomic flag only | arrives, with old data (0) | no ordering of the data |
| message passing, release + acquire | 42 | two fences per message |
| two counters, one block | a = 1 | whole-block write-back (coherent CPUs: false sharing, time) |

A second core doubles the computing power and adds a new kind of bug: wrong results
that depend on timing. Every row except the first two is about **sharing**: the less two
cores share, the less they cost each other. That's H0's chain again: each fix (atomics,
locks, fences, coherence protocols) solves a problem and brings its own price.

---

## Where you meet this

- **Versal APU** (two Cortex-A72 cores): hardware keeps their caches coherent, and Linux
  runs on both as one system (SMP). Steps 1, 2 and 4 apply as they are: Amdahl, atomics
  and locks, false sharing. Step 3 applies as **ordering**: Arm cores can reorder, so
  Linux code uses `smp_store_release()` / `smp_load_acquire()` or locks.
- **Versal RPU** (two Cortex-R5F cores): in split mode they run as two separate
  processors, each with its own program, often one bare-metal and one FreeRTOS (H2).
  When the RPU and the APU share a buffer in memory, you're close to step 3: the RPU's
  accesses can be routed so that they see the APU's caches, but the APU can't see into
  the RPU's caches. The RPU software must publish and drop its copies explicitly, with
  cache maintenance.
- **Your IP core with DMA** is the same problem with only one CPU (H1's step 5). A
  device that reads or writes memory is one more "core" whose view of memory doesn't go
  through the CPU's cache.
- **Xen** gives each guest virtual CPUs and maps them onto physical cores. A guest that
  thinks it has two cores runs exactly the code from this lab, and inherits its prices.

---

## What you've achieved

- You started a second core on NEORV32 and measured what it gives: 1.97× when the cores
  don't compete, 1.49× when they share one bus for every fetch.
- You saw a race condition lose exactly half of 2000 increments, and fixed it twice:
  with an atomic instruction, and with a spinlock built from `lr`/`sc`, at 4.3× the
  cost.
- You handed a value from one core to another through caches that aren't coherent, and
  found that it takes a fence on **both** sides: release and acquire.
- You saw that a cache writes whole blocks, and that two variables in one block are
  shared, whatever the program says.

---

## Check your understanding

<details>
<summary>1. A job is 90 % parallel. What's the best speedup on 2 cores, and on 16?</summary>

Amdahl: 1 / (0.1 + 0.9/2) = 1 / 0.55 ≈ 1.8 on 2 cores, and 1 / (0.1 + 0.9/16) =
1 / 0.156 ≈ 6.4 on 16. Even with infinitely many cores it never exceeds 1 / 0.1 = 10.
And that assumes the parallel part doesn't compete for anything, such as step 1's bus.
</details>

<details>
<summary>2. Why did the atomic counter cost no more time than the broken one, but the lock 4.3× as much?</summary>

`amoadd.w` is one bus operation that reads, adds and writes in memory, about the cost of
the load and store that the plain `counter++` does anyway. The lock adds an `lr`, an
`sc` and an `amoswap` per increment, and above all it serializes the cores: while one
holds the lock, the other spins. That's why you use a single atomic instruction when one
word is all you protect.
</details>

<details>
<summary>3. In step 3, MODE=1, the data and the flag were in memory. Why did core 1 still not see them?</summary>

Because core 1 never went to memory again. Its first read put the flag's block into its
data cache; every later read was a hit on that copy. A fence on core 0 changes core 0's
cache and memory, not core 1's cache. Core 1 must drop its copy itself (`fence r,r`,
the acquire side).
</details>

<details>
<summary>4. Four threads on a coherent quad-core each count events in `counts[thread]`, a `uint32_t` array. It's correct but slow. Why, and what's the fix?</summary>

The four counters sit in one cache line (16 bytes of a 64-byte line), so every increment
takes the line away from the other cores: false sharing (step 4). Give each counter its
own line, for example a struct with the counter and padding to 64 bytes, aligned to 64.
</details>

**Next:** back to the [learning path](../../README.md), or re-read
[H0](../explanation/h0-how-we-got-here.md) §11: the hypervisor, the next concept in the
chain.

## References

- G. M. Amdahl, "Validity of the single processor approach to achieving large scale
  computing capabilities", AFIPS Spring Joint Computer Conference, 1967, pp. 483–485
  (a verbal argument; the formula is a later formalization)
- NEORV32 v1.13.9 datasheet <https://stnolting.github.io/neorv32/>: dual-core
  configuration, caches and coherence, atomic memory operations, `neorv32_smp_launch`
- The RISC-V Instruction Set Manual, Volume I: Unprivileged ISA: "A" extension (Zaamo,
  Zalrsc), `FENCE`, the RVWMO memory model <https://github.com/riscv/riscv-isa-manual>
- Linux kernel, `Documentation/memory-barriers.txt` and `include/linux/cache.h`
- J. L. Hennessy, D. A. Patterson, *Computer Architecture: A Quantitative Approach*,
  6th edition (Morgan Kaufmann, 2017), chapter 5 "Multiprocessors and Thread-Level
  Parallelism": snooping coherence, false sharing
- M. S. Papamarcos, J. H. Patel, "A low-overhead coherence solution for multiprocessors
  with private cache memories", ISCA 1984, pp. 348–354 (the protocol now known as MESI)
- AMD AM011, *Versal Adaptive SoC Technical Reference Manual*: APU and RPU

All checked online; see [references](../references.md), Part H.
