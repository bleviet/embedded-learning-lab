# embedded-learning-lab

Learn the **Xen hypervisor, dom0, domU and dom0less** for AMD Versal (Gen 2)
style systems, **without a board and without Vivado**. Everything runs in QEMU
on a normal Linux / WSL2 PC, and everything is built from source by
scripts you can read.

| | |
|---|---|
| Hypervisor | Xen **4.22.1**, built from source (debug build) |
| Kernel | Linux **6.18 LTS**, one image for dom0 and the guests |
| dom0 userland | Alpine 3.25 aarch64 + Alpine's `xen` toolstack (`xl`, `xenstored`, …) |
| Boot flow | U-Boot runs `boot.scr`, made by Xen's **ImageBuilder**. The script starts Xen, and Xen starts dom0 |
| Board | QEMU `virt` with EL2, GICv3, Cortex-A76 (closest to the Versal Gen 2 A78AE that `virt` accepts) |

> **What this is not:** QEMU doesn't emulate the Versal programmable logic (PL),
> AI Engines or real timing. Your own FPGA designs and performance work need
> hardware. Everything about Xen itself carries over: boot, device trees,
> dom0/domU, dom0less, scheduling, consoles, passthrough concepts.

---

## Quick start

```bash
make deps        # once: apt packages (asks for sudo) + Python env for the TUI
make tui         # build everything (about 10 min the first time, mostly Linux) and watch it live
make run         # boot U-Boot, Xen and dom0: root shell after about 10 s
```

In dom0:

```text
[dom0] ~ # xl list
[dom0] ~ # xl create -c /etc/xen/domu1.cfg      # start a guest, attach to its console
[domu1] ~ # cat /sys/hypervisor/type             # prints xen
            Ctrl-]                               # back to dom0
[dom0] ~ # xl shutdown -w domu1
[dom0] ~ # poweroff
```

QEMU keys: **Ctrl-T x** quits, **Ctrl-T c** opens the QEMU monitor.
On the Xen console, **Ctrl-A pressed 3 times** cycles keyboard input between
Xen, dom0 and dom0less guests.

Other boot scenario and the automated check:

```bash
make run-dom0less   # Xen starts dom0 AND a guest itself at boot (no xl involved)
make test           # unattended boot of both scenarios (pexpect), fully logged
```

## Make targets

| target | what it does |
|---|---|
| `make deps` | install host packages, create `tui/.venv` |
| `make fetch` / `xen` / `linux` / `rootfs` / `boot` | run one build stage |
| `make all` | stages 10 to 50 in this terminal (colored, spinner, summary) |
| `make tui` | the same, inside the TUI (`STAGES="30 40"` for a subset) |
| `make watch` | attach the TUI to the newest run (for example `make all` in another terminal) |
| `make run` / `make run-dom0less` | boot the emulated board |
| `make test` | boot smoke test of both scenarios |
| `make lab-c1` | learning lab C1: a C program on a RISC-V CPU written in VHDL, simulated in GHDL ([tutorial](docs/learn/en/tutorials/c1-a-cpu-in-vhdl.md)) |
| `make lab-c2` | learning lab C2: add your own instruction to that CPU ([tutorial](docs/learn/en/tutorials/c2-a-custom-instruction.md)) |
| `make lab-c3` | learning lab C3: NEORV32, a complete RISC-V microcontroller in VHDL: exceptions, interrupts, custom instructions ([tutorial](docs/learn/en/tutorials/c3-neorv32.md)) |
| `make clean` / `distclean` | remove build output / everything generated |

## Folder structure

```text
embedded-learning-lab/
├── Makefile                     entry point (make help)
├── config/
│   ├── lab.env                  ALL versions, paths, QEMU machine, memory sizes
│   ├── local.env                (git-ignored) your machine-local overrides
│   ├── xen/xen-lab.config       Xen Kconfig fragment (debug, dom0less, schedulers)
│   ├── kernel/xen-lab.config    Linux Kconfig fragment (dom0 backends, PV frontends)
│   ├── imagebuilder/            ImageBuilder configs, one per boot scenario
│   │   ├── dom0.cfg
│   │   └── dom0less.cfg
│   └── rootfs/                  files copied over the Alpine base
│       ├── dom0/                inittab, rc.sysinit (starts xenstored…), xl configs
│       └── domu/                /init (console detection), rc.sysinit
├── scripts/
│   ├── lib/common.sh            logging, step runner, error capture, TUI events
│   ├── 00-install-deps.sh       host packages (sudo)
│   ├── 10-fetch-sources.sh      git / tarballs, sha256 verified, cached
│   ├── 20-build-xen.sh          cross-compile Xen, output work/out/xen
│   ├── 30-build-linux.sh        cross-compile Linux, output work/out/Image
│   ├── 40-build-rootfs.sh       Alpine + xen tools into rootfs images, no root needed
│   ├── 50-gen-boot.sh           DT dump, ImageBuilder, SD image work/out/sd.img
│   ├── 60-smoke-test.sh         optional: boot test
│   ├── build-all.sh             runs the stages as one logged run
│   └── run-qemu.sh              boots the board
├── tests/smoke_test.py          serial-console test (pexpect)
├── tui/                         the build monitor (Python, Textual)
└── work/                        (git-ignored) downloads, src, build, out, logs
```

Everything generated lives in `work/`, so the repo stays small and can be
committed as-is.

## How the emulated board boots

```text
 QEMU virt (EL2, GICv3, 4× Cortex-A76, 4 GiB)       sd.img (virtio disk)
 ┌────────────────────────────────────────┐        ┌─────────────────────────┐
 │ U-Boot (-bios)                         │  load  │ p1 FAT  boot.scr        │
 │  └ runs boot.scr (made by ImageBuilder)│◄───────│         xen  Image      │
 │     loads xen, Image, virt.dtb, initrd │        │         virt.dtb        │
 │     adds /chosen nodes (bootargs, dom0,│        │         domu-rootfs.cpio│
 │     dom0less domUs) and runs  booti    │        ├─────────────────────────┤
 │                                        │        │ p2 ext4 dom0 rootfs     │
 │ Xen (EL2)  console = PL011 @0x09000000 │        │   Alpine + xl/xenstored │
 │  ├ dom0  Linux, root=/dev/vda2, hvc0   │◄───────│   /root/guests/…        │
 │  │   xenstored · xenconsoled · xenbr0  │        └─────────────────────────┘
 │  │   └ xl create → domu1 (PV console,  │
 │  │                  netfront→xenbr0)   │
 │  └ dom0less domU (only in that         │
 │     scenario; vpl011 console, (d1))    │
 └────────────────────────────────────────┘
```

The device tree that Xen receives is dumped from QEMU (`work/out/virt.dts` is
a readable copy). That's why `run-qemu.sh` refuses to start if you change the
QEMU machine settings without running `make boot` again.

On a real Versal board the picture is the same, except that the PLM/BOOT.BIN
starts U-Boot from flash or SD, and the device tree comes from the hardware
design.

## Logging: what every script does

Every script prints colored, timestamped steps with a live spinner, its start
time, end time and duration, and a summary table. Every run gets a directory:

```text
work/logs/<run-id>/            work/logs/latest = newest run
├── run.log                    the console output, without colors
├── errors.log                 each failure: step, exit code, error lines, last 20 lines
├── events.jsonl               progress events (the TUI reads these)
├── steps/<stage>/NN-<step>.log  complete output of every step
└── console-<scenario>.log     serial console of a QEMU boot
```

When a step fails, the script stops and shows the suspicious lines plus the
log tail, and the same goes into `errors.log`. Ctrl-C stops the running step's
whole process tree and still prints the summary.

## The TUI (`make tui`, `make watch`)

Steps on the left (status, live duration, error badge), the selected step's
output on the right. Errors are red and warnings yellow. It follows the running
step automatically; quitting doesn't stop the build.

| key | |
|---|---|
| **e / E** | jump to the next / previous error, across all steps |
| j k ↓ ↑ | move (steps list or output lines) |
| ctrl-d ctrl-u / ctrl-f ctrl-b | half page / page |
| gg / G | top / bottom (G turns follow back on) |
| / then n N | search, next / previous match |
| tab, h, l / enter | switch panels |
| f | toggle follow · **a** auto-track the running step |
| x x | abort the build · **?** help · **q** quit |

## Configuration

All knobs are in [`config/lab.env`](config/lab.env). Override them for one
command (`QEMU_SMP=2 make run`) or permanently in `config/local.env`.

* **The Xen version must equal the Alpine toolstack version.** dom0's `xl`/libxl comes from
  Alpine's `xen` package and has to match the hypervisor release. Stage 40
  checks this and stops if they differ.
* `QEMU_CPU=cortex-a72` mimics Versal Gen 1. After changing machine settings,
  run `make boot`.
* `XEN_EXTRA_CMD`, `DOM0_MEM`, `DOM0_VCPUS` and the `DOMU_*` values go into
  the ImageBuilder configs.

## Troubleshooting

| symptom | fix |
|---|---|
| `missing host commands …` | `make deps` |
| step failed | `make watch`, press **e**; or read `work/logs/latest/errors.log` |
| boot hangs after `Starting kernel` | check `XEN_CMD` in the generated `work/build/boot/boot-*.source` |
| "machine settings changed" | `make boot` (re-dumps the device tree) |
| slow boot | everything is emulated (TCG). On this PC dom0 is up in about 10 s and a domU in about 3 s; reduce `QEMU_SMP` or Xen logging (`XEN_EXTRA_CMD=`) on slower machines |
| Xen build fails at `BANNER .banner` | your `figlet` is TOIlet's. The build already wraps it (`work/build/host-shims/figlet`) |

## Known quirks (kept on purpose, documented)

* **`/pl061@9030000` and `/gpio-keys` are removed from the device tree**
  (`DT_REMOVE_NODES` in `config/lab.env`). With QEMU 10.2 and Xen 4.22, dom0
  takes a synchronous external abort when the Linux AMBA bus probes QEMU's
  PL061 GPIO, even though Xen maps it (`P2MType=5` in the boot log). Other
  AMBA devices (PL031 RTC) work. That GPIO only backs QEMU's virtual power
  button; `poweroff` goes through PSCI via Xen. Set `DT_REMOVE_NODES=""` and
  run `make boot run` to reproduce it, which is a good debugging exercise.
* **Xen is a debug build with device-tree debug output.** The boot log lists
  every node and MMIO range given to dom0. Remove `CONFIG_DEVICE_TREE_DEBUG`
  from `config/xen/xen-lab.config` for a quieter boot.
* **Alpine package scripts don't run** (`apk --no-scripts`, since they're
  aarch64 binaries). dom0's `/etc/xenlab/rc.sysinit` does their work instead.

## Where to go next

New to processors, embedded Linux or Xen? Start with the learning path in
[`docs/learn/`](docs/learn/README.md) (English and German): processor basics first,
explained for hardware/IP-core designers, with diagrams, animations and tutorials.

See [`docs/exercises.md`](docs/exercises.md) for a guided path. In short:

1. **Stage 1 (this repo):** Xen concepts on the generic `virt` board.
2. **Stage 2:** QEMU 10.x already has `amd-versal2-virt` (Versal Gen 2 board
   model: real memory map, UARTs, GIC). Retarget the device tree and Xen
   console to it.
3. **Stage 3:** AMD's Yocto flow (meta-xilinx + meta-virtualization) for a
   VEK385 image with Xen, run in AMD's QEMU fork. It's closest to production
   and doesn't need a Vivado license when you use AMD's prebuilt hardware
   description.

## License

[MIT](LICENSE). Downloaded and built third-party software (Xen, Linux,
Alpine, U-Boot, QEMU) keeps its own license; none of it is stored in this repo.
