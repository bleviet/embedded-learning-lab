# Tutorial H2 · Bare metal vs. RTOS: who decides what runs next

> **Diátaxis type:** Tutorial. Follow the steps in order; each one has a visible result.
> **Time:** about 75 minutes (each simulation takes about half a minute).
> **You need:** [Tutorial C3](c3-neorv32.md) done (same tools: GHDL, a RISC-V GCC,
> `make`, a host `gcc`). [H0 §7 and §8](../explanation/h0-how-we-got-here.md#7-microcontroller-and-bare-metal-19711974)
> tell the story this tutorial measures; [A3](../explanation/a3-interrupts.md) explains
> interrupts.
> **You'll edit:** nothing. You run four programs and switch options with `make`
> variables.

A microcontroller program has more than one job. In this lab it has three. It must
answer a **fast event** within 25 µs, finish the work for a **slow event**, and keep a
**background job** going. There's one CPU, so something has to decide what runs next.
[H0](../explanation/h0-how-we-got-here.md) gave the history in two lines. Bare metal
puts everything in one main loop, and deadlines get in each other's way. An **RTOS**
splits the program into tasks with priorities and lets a scheduler choose, at the price
of code, RAM and cycles.

This tutorial solves the same job four ways on NEORV32 and lets the testbench measure
each one, in clock cycles, from the outside:

1. a **super-loop**: no interrupts, everything in turn;
2. **interrupts**, with all the work in the handler;
3. interrupts with the slow work **deferred** to the main loop ("foreground/background");
4. **FreeRTOS** with three tasks and priorities.

Then you find the RTOS's price on this small CPU (about 1300 cycles per wake-up), the
usual way around it, and the one situation where only preemption helps.

![The same two events in four designs: who waits, and for how long](../../img/en/h2-timeline.drawio.svg)

---

## Step 0 · Get the lab

```bash
cd docs/learn/examples/h2-baremetal-rtos
make check
make fetch
```

```text
  NEORV32 at f462f14 2026-12-06 (v1.13.9)
  FreeRTOS-Kernel at c47de1b 2026-12-01
```

`make fetch` clones the NEORV32 release from C3 and H1, and the FreeRTOS kernel at the
commit that NEORV32 v1.13.9 pins as its submodule (version 11.1.0+, MIT license).

### The job, and how the testbench measures it

[`tb_h2.vhdl`](../../examples/h2-baremetal-rtos/tb_h2.vhdl) is the outside world. It
drives NEORV32's GPIO inputs and watches its outputs:

| | Request | The firmware must | Measured |
|---|---|---|---|
| **fast event** | `in(0)` rises, its number on `in(15..8)`, about every 5000 cycles (pseudo-random, the same sequence for every program) | copy the number to `out(7..0)` | cycles from request to answer; **deadline 2500 cycles = 25 µs** |
| **slow event** | `in(1)` rises, its number on `in(23..16)`, every 25000 cycles | do about 3000 cycles of work, then copy the number to `out(15..8)` | cycles from request to answer |
| **background** | | do units of work (about 500 cycles each), forever | `out(30..16)` counts finished units; the testbench turns that into a share of the CPU |

A request stays high until it's answered. After 40 fast events the testbench reports
and ends. The result it checks is the number of **missed deadlines**, against the
value the Makefile expects for each program. So PASS means "the measurement came out
as in this tutorial", not "good design".

All four programs share [`fw/lab.h`](../../examples/h2-baremetal-rtos/fw/lab.h). Look at
`lab_out()` before you go on. The background job and the event handlers both write the
one GPIO output register, so each write is a read-modify-write of a shadow copy, done
with interrupts disabled. That's a **critical section**. You need one even on bare
metal as soon as an interrupt handler and the main loop share anything. Without it, an
answer written by a handler can be overwritten by the background's next write a few
instructions later.

---

## Step 1 · The super-loop

[`fw/superloop.c`](../../examples/h2-baremetal-rtos/fw/superloop.c), the whole design:

```c
while (1) {
    if (fast request and new)  fast_answer();
    if (slow request and new)  slow_answer();    /* 3000 cycles of work */
    bg_unit();                                    /* 500 cycles of work  */
}
```

```bash
make run PROG=fw/superloop.c
```

```text
super-loop
slow work: 3036 cycles, background unit: 516 cycles
tb_h2.vhdl:102:5:@179455ns:(report note): firmware ready after 17936 cycles
tb_h2.vhdl:156:5:@2500495ns:(report note): fast events: 40 answered, latency min 191 / avg 716 / max 3473 cycles; 1 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2500495ns:(report note): slow events: 9 done, max 3880 cycles from request to answer
tb_h2.vhdl:163:5:@2500495ns:(report note): background: 301 units in 232104 cycles = 64 % of the CPU
tb_h2.vhdl:168:5:@2500495ns:(report note): PASS
```

The first line is the program measuring its own work with `mcycle`, so you know the
real costs: 3036 and 516 cycles.

The fast event's latency is anything from 191 to 3473 cycles, depending on where the
loop was when the request came. The worst case is easy to work out. The request comes
just after the loop checked for it, then the loop does the slow work (3036), then a
background unit (516), and only then looks again. **Every piece of work in the loop
adds to every other piece's response time.** One of 40 fast events missed its
deadline, the one that came at the worst moment.

The super-loop's strengths are real too. 3268 bytes of code, no interrupts, no
concurrency bugs, and the most background work of all four designs (64 %). If its
worst case meets all deadlines, it's the right design.

---

## Step 2 · Interrupts, all work in the handler

[`fw/irq.c`](../../examples/h2-baremetal-rtos/fw/irq.c): the main loop only does
background work. A rising edge on either event pin raises NEORV32's GPIO interrupt, and
the handler (installed with NEORV32's runtime environment, as in C3) answers the event
right there.

```bash
make run PROG=fw/irq.c
```

```text
interrupts, all work in the handler
tb_h2.vhdl:102:5:@70025ns:(report note): firmware ready after 6993 cycles
tb_h2.vhdl:156:5:@2354275ns:(report note): fast events: 40 answered, latency min 292 / avg 624 / max 3273 cycles; 2 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2354275ns:(report note): slow events: 9 done, max 3584 cycles from request to answer
tb_h2.vhdl:163:5:@2354275ns:(report note): background: 276 units in 228425 cycles = 60 % of the CPU
tb_h2.vhdl:168:5:@2354275ns:(report note): PASS
```

The average got better (624 instead of 716), because the background no longer delays
anything. The worst case didn't: **2 misses**. A RISC-V CPU disables interrupts while
it's in a trap handler, as you saw in C3. While the handler does the 3036 cycles of
slow work, the fast event's interrupt waits. The minimum also went up, from 191 to 292:
entering the handler (saving registers, as in C3) costs about 300 cycles before your
code runs.

That's the classic rule **keep interrupt handlers short**. A long handler blocks every
other interrupt, including the urgent ones.

---

## Step 3 · Foreground/background: defer the slow work

[`fw/defer.c`](../../examples/h2-baremetal-rtos/fw/defer.c) follows the rule. The handler
answers the fast event (urgent and short) and only sets a flag for the slow one. The main
loop does the slow work when it sees the flag, with interrupts enabled.

```bash
make run PROG=fw/defer.c
```

```text
interrupts, slow work deferred to the main loop
tb_h2.vhdl:102:5:@79605ns:(report note): firmware ready after 7951 cycles
tb_h2.vhdl:156:5:@2277745ns:(report note): fast events: 40 answered, latency min 320 / avg 409 / max 529 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2277745ns:(report note): slow events: 9 done, max 4922 cycles from request to answer
tb_h2.vhdl:163:5:@2277745ns:(report note): background: 259 units in 219814 cycles = 58 % of the CPU
tb_h2.vhdl:168:5:@2277745ns:(report note): PASS
```

**Fast: 320 to 529 cycles, every deadline met**, with a narrow spread: the answer
no longer depends on what the rest of the program is doing. The slow event pays
instead. Its worst case grew from 3584 to 4922, because the flag has to wait until the
main loop finishes its current background unit.

This is the standard bare-metal architecture, usually called **foreground/background**:
the handlers are the foreground, the main loop is the background. Look at what you built.
It's a scheduler with exactly two priority levels, "in a handler" and "in the main loop",
and a hand-written run queue (the flag). Add a third kind of event with its own deadline
and you're writing a third level by hand. An RTOS is that scheduler, written once.

---

## Step 4 · FreeRTOS: three tasks with priorities

[`fw/rtos.c`](../../examples/h2-baremetal-rtos/fw/rtos.c). Each job is a task, a function
with its own stack that runs as if it had the CPU to itself:

```c
static void fast(void *arg) {                 /* priority 3 */
    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);   /* blocked until notified */
        fast_answer();
    }
}
static void slow(void *arg) { ... the same, priority 2, slow_answer() ... }
static void bg(void *arg)   { while (1) bg_unit(); }       /* priority 1 */
```

The interrupt handler only **notifies** a task (`vTaskNotifyGiveFromISR`). If the
notified task has a higher priority than the one that was interrupted, FreeRTOS switches
to it before the handler returns (`portYIELD_FROM_ISR`): that's **preemption**. The
FreeRTOS scheduler always runs the highest-priority task that's ready. A 1 ms tick
(the CLINT timer from C3) drives its time keeping.

```bash
make run PROG=fw/rtos.c
```

```text
FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1
tb_h2.vhdl:102:5:@600605ns:(report note): firmware ready after 60051 cycles
tb_h2.vhdl:156:5:@3258675ns:(report note): fast events: 40 answered, latency min 1333 / avg 1559 / max 2294 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@3258675ns:(report note): slow events: 11 done, max 9664 cycles from request to answer
tb_h2.vhdl:163:5:@3258675ns:(report note): background: 154 units in 265807 cycles = 28 % of the CPU
tb_h2.vhdl:168:5:@3258675ns:(report note): PASS
```

Every deadline is met, but look at the numbers. The **best** fast answer takes 1333
cycles, four times step 3's. The slow event takes up to 9664 cycles for 3036 cycles of
work. The background gets 28 % of the CPU instead of 58 %. Where do the cycles go? The
lab answered that with NEORV32's instruction trace (`TRACE_SIMLOG_EN`, as in C3), mapped
onto the program's symbols:

![The path of one fast event through FreeRTOS, with cycles from the instruction trace](../../img/en/h2-rtos-path.drawio.svg)

About **1300 cycles to wake a task**: save 31 registers, find the source, mark the task
ready, pick the highest priority, restore the task's 31 registers, return through the
API. Then about **1200 more when the task blocks again**, because blocking is a trap of
its own (`ecall`). On a slow event, every fast event that comes during its 3000 cycles
of work costs it about 2500 cycles more: that's the 9664.

The memory price, from `make size`:

| Program | Code (text) | Zeroed RAM (bss) |
|---|---|---|
| super-loop | 3268 | 8 |
| interrupts (irq, defer) | 6120, 6156 | 264, 268 |
| FreeRTOS | 9576 | 9504 (8 KiB heap for stacks and task control blocks + 1 KiB interrupt stack) |

Keep the scale in mind. NEORV32 here needs about 4 cycles per instruction (C3) and has
no multiply or divide. The same few hundred instructions take a fraction of the time on
a pipelined core that does about one instruction per cycle at several hundred MHz. On
any CPU, though, the RTOS turns every event into two trips through the scheduler. You
pay that per event, so it decides how many events per second the design can take.

---

## Step 5 · The usual way: urgent part in the handler, the rest in tasks

```bash
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DANSWER_IN_ISR
```

```text
FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1, fast answered in the handler
tb_h2.vhdl:102:5:@622635ns:(report note): firmware ready after 62254 cycles
tb_h2.vhdl:156:5:@2858305ns:(report note): fast events: 40 answered, latency min 462 / avg 503 / max 1112 cycles; 0 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@2858305ns:(report note): slow events: 9 done, max 5131 cycles from request to answer
tb_h2.vhdl:163:5:@2858305ns:(report note): background: 228 units in 223567 cycles = 50 % of the CPU
tb_h2.vhdl:168:5:@2858305ns:(report note): PASS
```

With `-DANSWER_IN_ISR` the handler answers the fast event itself, as in step 3, and
notifies only the slow task. Fast: 462 to 1112, slow: 5131, background back to 50 %.
That's how RTOS systems are normally built. The handler does the minimum that can't
wait (acknowledge the device, copy the data out of the FIFO), and a task does the
processing. Linux drivers split their work the same way: a short handler, with the
processing deferred.

---

## Step 6 · Predict: a background job you can't split

So far the background came in 516-cycle units, and in steps 1 and 3 the loop could
look for work between them. Real background jobs aren't always that polite: a
compression, a flash erase, a library call that takes 200 µs. Make one unit 20000
cycles. What happens to the fast and the slow event in the super-loop, in
foreground/background, and with FreeRTOS? Write down your guess, then:

```bash
make run PROG=fw/superloop.c BG_UNIT=20000
make run PROG=fw/defer.c BG_UNIT=20000
make run PROG=fw/rtos.c BG_UNIT=20000
```

<details>
<summary>Output (report lines only)</summary>

```text
super-loop
slow work: 3036 cycles, background unit: 20028 cycles
fast events: 40 answered, latency min 13533 / avg 18263 / max 20349 cycles; 40 missed the deadline of 2500; 0 lost
slow events: 37 done, max 23531 cycles from request to answer

interrupts, slow work deferred to the main loop
fast events: 40 answered, latency min 315 / avg 406 / max 412 cycles; 0 missed the deadline of 2500; 0 lost
slow events: 8 done, max 27615 cycles from request to answer

FreeRTOS V11.1.0+: fast prio 3, slow prio 2, background prio 1
fast events: 40 answered, latency min 1333 / avg 1558 / max 2394 cycles; 0 missed the deadline of 2500; 0 lost
slow events: 11 done, max 9793 cycles from request to answer
```

- **Super-loop:** every fast event misses. The loop can't look while it's in the
  20000-cycle unit.
- **Foreground/background:** the fast event is still fine (it's in the handler), but the
  slow event now waits up to 27615 cycles, for the background unit to finish.
- **FreeRTOS:** the numbers barely moved (9793 against 9664). The slow task
  **preempts** the background job in the middle of its unit.
</details>

This is what an RTOS really buys. With fixed-priority preemption, a task's response
time depends on the tasks **above** it, not on the ones below. You can add, grow or
rewrite background work without touching the timing of the urgent jobs. In bare metal
every new piece of work is a new term in everyone's worst case.

---

## Step 7 · Predict: the priorities the wrong way round

Same program, but the slow task gets priority 3 and the fast task 2. How many deadlines
will the fast event miss?

```bash
make run PROG=fw/rtos.c EXTRA_CFLAGS=-DSWAP_PRIO
```

<details>
<summary>Output</summary>

```text
FreeRTOS V11.1.0+: fast prio 2, slow prio 3, background prio 1
tb_h2.vhdl:102:5:@600685ns:(report note): firmware ready after 60059 cycles
tb_h2.vhdl:156:5:@3626465ns:(report note): fast events: 40 answered, latency min 1332 / avg 2478 / max 7135 cycles; 12 missed the deadline of 2500; 0 lost
tb_h2.vhdl:161:5:@3626465ns:(report note): slow events: 12 done, max 5338 cycles from request to answer
tb_h2.vhdl:163:5:@3626465ns:(report note): background: 207 units in 302578 cycles = 34 % of the CPU
tb_h2.vhdl:168:5:@3626465ns:(report note): PASS
```

12 misses. A fast event that comes while the slow task works now waits for all of
it. The slow event improves (5338), but it had no deadline problem.
</details>

An RTOS doesn't make a design real-time. It makes it **analysable**, and the priorities
are your design decision. The classic rule comes from Liu and Layland (1973):
**rate-monotonic** priority assignment. For periodic tasks whose deadline is their
period, the task with the shorter period gets the higher priority, and no other fixed
priority order does better. With that, and the measured worst-case cost of each
task (including the RTOS's 1300 + 1200 cycles), you can calculate whether every
deadline holds before you build the system.

---

## The price list

All seven runs side by side (fast-event latency in cycles, deadline 2500):

| Design | Fast min / max | Missed | Slow max | Background | Code |
|---|---|---|---|---|---|
| super-loop | 191 / 3473 | 1 | 3880 | 64 % | 3.2 KB |
| interrupts, work in handler | 292 / 3273 | 2 | 3584 | 60 % | 6.0 KB |
| foreground/background | 320 / 529 | 0 | 4922 | 58 % | 6.0 KB |
| FreeRTOS, three tasks | 1333 / 2294 | 0 | 9664 | 28 % | 9.4 KB + 9.3 KB RAM |
| FreeRTOS, fast in handler | 462 / 1112 | 0 | 5131 | 50 % | 9.4 KB + 9.3 KB RAM |
| foreground/background, 20000-cycle unit | 315 / 412 | 0 | **27615** | | |
| FreeRTOS, 20000-cycle unit | 1333 / 2394 | 0 | **9793** | | |

No row wins everywhere. That's H0's chain again: each design solves the previous one's
problem and brings its own price.

---

## Where you meet this

- **Versal RPU** (Cortex-R5F): this is where bare metal and an RTOS live on Versal. AMD's
  Vitis platform has "standalone" (bare-metal) libraries and a FreeRTOS BSP, for the RPU
  and the APU (FreeRTOS is not supported on the Gen 2 Prime and AI Edge devices). H1's TCM is how such code gets a fixed memory latency to go with fixed
  priorities.
- **Versal APU** under Linux or Xen: a general-purpose OS shares the cores among many
  jobs, and its paths from interrupt to thread are far longer and harder to bound than
  the ones you measured here. That's why the time-critical part of a design often runs
  on the RPU, or in a separate real-time guest.
- **Your IP core's driver**: step 5 is the pattern, whatever the OS. Acknowledge and grab
  the data in the handler, and process it in a task or thread.
- **A further price**: once tasks share data, they need locks, and a lock held by a
  low-priority task can stall a high-priority one (**priority inversion**). The best
  known case reset the Mars Pathfinder lander in 1997. The fix is a mutex with priority
  inheritance, which FreeRTOS provides.

---

## What you've achieved

- You measured the same job in four architectures, from the outside and cycle-exact.
- You can work out a super-loop's worst case, and you know why long interrupt handlers
  hurt everyone.
- You built foreground/background by hand and saw that it's a two-level scheduler.
- You measured an RTOS's real price on a small CPU (about 1300 cycles to wake a task,
  1200 to block, 9 KB of code and 9 KB of RAM) and traced where the cycles go.
- You saw what only preemption gives: urgent work whose timing doesn't depend on
  background work.
- You know that priorities are a design decision, and the rate-monotonic rule for
  making it.

---

## Check your understanding

<details>
<summary>1. A super-loop handles a sensor with a deadline of 100 µs at 100 MHz. The loop also writes a log entry over SPI (300 µs). Can it work?</summary>

Not as written. The worst case for the sensor includes the whole log write, 300 µs >
100 µs (step 1's arithmetic). Options: split the log write into pieces shorter than
100 µs minus everything else (a state machine), move the sensor into an interrupt
handler (steps 3 and 5), or use an RTOS with the sensor at higher priority (step 6).
</details>

<details>
<summary>2. Why did the fast event in step 2 sometimes wait over 3000 cycles, although it has its own interrupt?</summary>

Because the CPU doesn't take an interrupt while it's in a trap handler: on RISC-V, trap
entry clears `mstatus.MIE`, and `mret` sets it again. The slow event's handler ran for
3036 cycles, and the fast event's interrupt stayed pending until it returned. Nested
interrupts (re-enabling MIE inside a handler) are possible, but they need care with the
stack and with shared data. Keeping handlers short is simpler.
</details>

<details>
<summary>3. FreeRTOS was slower than bare metal for the fast event in every run. Why use it at all?</summary>

For step 6: preemption makes each task's timing independent of lower-priority work, so
a system can grow without re-analysing everything. And for structure: each job is a
sequential function that blocks while it waits, instead of a state machine inside one
loop. Step 5 shows the latency doesn't have to suffer: put the urgent part in the
handler.
</details>

<details>
<summary>4. Two tasks: A every 1 ms with 200 µs of work, B every 10 ms with 2 ms of work. Which gets the higher priority, and does it fit?</summary>

Rate-monotonic: A, the shorter period. CPU load: 200/1000 + 2000/10000 = 20 % + 20 % =
40 %. That's below Liu and Layland's bound for two tasks (about 83 %), so both meet
their deadlines, provided the 200 µs and 2 ms already include the RTOS's switching
costs. With B above A, B's 2 ms of work would block A for longer than A's period.
</details>

**Next:** back to the [learning path](../../README.md), or re-read
[H0](../explanation/h0-how-we-got-here.md) §8–§10: multicore is the next chapter.

## References

- FreeRTOS documentation <https://www.freertos.org/>: tasks and scheduling, task
  notifications, `vTaskNotifyGiveFromISR`, `ulTaskNotifyTake`, `portYIELD_FROM_ISR`
- FreeRTOS kernel, commit `c47de1b` (V11.1.0+): `portable/GCC/RISC-V/portASM.S`
  (`freertos_risc_v_application_interrupt_handler`) <https://github.com/FreeRTOS/FreeRTOS-Kernel>
- NEORV32 v1.13.9: `sw/example/freeRTOS` (the port this lab's configuration is derived
  from), GPIO interrupts, runtime environment <https://stnolting.github.io/neorv32/>
- C. L. Liu, J. W. Layland, "Scheduling Algorithms for Multiprogramming in a
  Hard-Real-Time Environment", Journal of the ACM 20(1), 1973
- Mike Jones, "What really happened on Mars?", and Glenn Reeves' reply (JPL), 1997
  (Mars Pathfinder priority inversion)
- AMD UG1304, *Versal Adaptive SoC System Software Developers Guide*: FreeRTOS software
  stack
- Micrium µC/OS-III documentation: foreground/background systems

All checked online; see [references](../references.md), Part H.
