# embedded-learning-lab — Xen / dom0 / domU on an emulated Arm64 board (QEMU)
# `make` alone lists the targets. Every target is a thin wrapper around scripts/.

SHELL   := /bin/bash
S       := scripts
UV      ?= uv
TUI     := $(UV) run --quiet --project tui xenlab-tui
STAGES  ?=

.DEFAULT_GOAL := help
.PHONY: help deps fetch xen linux rootfs boot all tui watch run run-dom0less test lab-c1 lab-c2 lab-c3 lab-h1 lab-h2 lab-h3 lab-h4 site site-serve clean distclean

help: ## list targets
	@printf '\n  \033[1;35membedded-learning-lab\033[0m — Xen hypervisor lab on QEMU\n\n'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  first time:  make deps && make tui && make run\n\n'

deps: ## install host packages (asks for sudo) + Python env for the TUI
	@$(S)/00-install-deps.sh

fetch: ## download + verify sources (Xen, Linux, ImageBuilder, Alpine)
	@$(S)/build-all.sh 10
xen: ## build the Xen hypervisor
	@$(S)/build-all.sh 20
linux: ## build the Linux kernel (dom0 + domU)
	@$(S)/build-all.sh 30
rootfs: ## build dom0 / domU root filesystems
	@$(S)/build-all.sh 40
boot: ## generate U-Boot scripts (ImageBuilder) + SD card image
	@$(S)/build-all.sh 50
all: ## build everything (stages 10-50) in this terminal
	@$(S)/build-all.sh $(STAGES)

tui: ## build everything while watching it in the TUI (STAGES="30 40" for a subset)
	@$(TUI) --run $(STAGES)
watch: ## attach the TUI to the newest run (e.g. while `make all` runs elsewhere)
	@$(TUI)

run: ## boot scenario "dom0": Xen + dom0, start guests with xl
	@$(S)/run-qemu.sh dom0
run-dom0less: ## boot scenario "dom0less": Xen starts dom0 and a guest at boot
	@$(S)/run-qemu.sh dom0less
test: ## unattended boot test of both scenarios
	@$(S)/build-all.sh 60

lab-c1: ## learning lab C1: run C code on a RISC-V CPU written in VHDL (GHDL)
	@$(MAKE) --no-print-directory -C docs/learn/examples/c1-arves run
lab-c2: ## learning lab C2: a custom instruction (HW=0 software, default; HW=1 after your VHDL change)
	@$(MAKE) --no-print-directory -C docs/learn/examples/c2-custom-instruction run HW=$(if $(HW),$(HW),0)
lab-c3: ## learning lab C3: NEORV32 in GHDL (PROG=fw/hello.c, fw/trap.c or fw/timer.c; CFU=1)
	@$(MAKE) --no-print-directory -C docs/learn/examples/c3-neorv32 run $(if $(PROG),PROG=$(PROG)) $(if $(CFU),CFU=$(CFU))
lab-h1: ## learning lab H1: the data cache on NEORV32 (PROG=fw/sum.c, fw/stride.c, fw/workset.c or fw/stale.c)
	@$(MAKE) --no-print-directory -C docs/learn/examples/h1-cache run $(if $(PROG),PROG=$(PROG))
lab-h2: ## learning lab H2: bare metal vs. RTOS on NEORV32 (PROG=fw/superloop.c, fw/irq.c, fw/defer.c or fw/rtos.c)
	@$(MAKE) --no-print-directory -C docs/learn/examples/h2-baremetal-rtos run $(if $(PROG),PROG=$(PROG))

lab-h3: ## learning lab H3: two cores on NEORV32 (PROG=fw/speedup.c, fw/race.c, fw/flag.c or fw/share.c; CACHES=1)
	@$(MAKE) --no-print-directory -C docs/learn/examples/h3-multicore run $(if $(PROG),PROG=$(PROG)) $(if $(CACHES),CACHES=$(CACHES))
lab-h4: ## learning lab H4: a small hypervisor on NEORV32 (PROG=fw/two.c, fw/isolate.c, fw/device.c or fw/vtime.c)
	@$(MAKE) --no-print-directory -C docs/learn/examples/h4-hypervisor run $(if $(PROG),PROG=$(PROG))

site: ## build the interactive learning website from docs/learn/*.md into work/site/
	@$(UV) run --quiet docs/learn/tools/site.py
site-serve: ## build the website, serve it on http://127.0.0.1:8000 and rebuild when a file changes (PORT=8000)
	@$(UV) run --quiet docs/learn/tools/site.py --serve $(if $(PORT),--port $(PORT))

clean: ## remove build trees and outputs (keeps downloads, sources, logs)
	rm -rf work/build work/out
distclean: ## remove everything generated (work/ and the Python env)
	rm -rf work tui/.venv
