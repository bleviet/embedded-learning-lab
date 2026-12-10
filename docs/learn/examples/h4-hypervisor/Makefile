# Lab H4 · The hypervisor: two guests on one CPU
# NEORV32 with user mode and PMP in GHDL. fw/monitor.c is a small hypervisor in machine
# mode; each lab program adds two guests (one in step 3) that run in user mode.
# Tutorial: docs/learn/en/tutorials/h4-hypervisor.md
#
#   make run PROG=fw/two.c                  step 1: two guests take turns on one CPU
#   make run PROG=fw/two.c SLICE=2000       step 1: shorter time slices
#   make run PROG=fw/isolate.c              step 2: guest B reads guest A's memory (ISOLATION=0: allowed)
#   make run PROG=fw/device.c               step 3: a UART for a guest: emulated, or by hypercall
#   make run PROG=fw/vtime.c                step 4: guest A times its work (VTIME=1: virtual time, SOLO=1: alone)

SHELL := /bin/bash
LAB   := h4
HERE  := $(abspath $(dir $(firstword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/$(LAB)

# NEORV32, pinned to the release the lab was tested with (the same one as C3, H1-H3)
NEORV32_URL ?= https://github.com/stnolting/neorv32.git
NEORV32_TAG ?= v1.13.9
NEORV32_REV ?= f462f142824ee2f31bfaaa174073801bc013a29b

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

PROG      ?= fw/two.c
NAME      := $(basename $(notdir $(PROG)))
SLICE     ?= 20000
ISOLATION ?= 1
VTIME     ?= 0
# vtime.c: 1 = guest A alone (the baseline)
SOLO      ?= 0
EXTRA_CFLAGS ?=

# the result each program reports (as measured)
# (with the default SLICE: other slices change the timing in step 4)
EXPECT_two     := 14406
EXPECT_isolate := $(if $(filter 0,$(ISOLATION)),6210279,1)
EXPECT_device  := 64
EXPECT_vtime   := $(if $(filter 1,$(SOLO)),288036,$(if $(filter 1,$(VTIME)),295592,612233))
EXPECT ?= $(EXPECT_$(NAME))
MAX_CYCLES ?= 6000000

DEFS := -DHV_SLICE=$(SLICE) -DHV_ISOLATION=$(ISOLATION) -DHV_VTIME=$(VTIME) $(if $(filter 1,$(SOLO)),-DSOLO)
# one build folder per program and options: NEORV32's makefile does not notice changed flags
BUILD := $(W)/build/$(NAME)-$(shell printf '%s' '$(DEFS) $(EXTRA_CFLAGS)' | md5sum | cut -c1-8)

FW_VARS := NEORV32_HOME=$(W)/neorv32 RISCV_PREFIX=$(CROSS) \
           MARCH=rv32im_zicsr_zifencei MABI=ilp32 EFFORT=-O1 \
           APP_SRC="$(HERE)/fw/monitor.c $(HERE)/fw/entry.S $(HERE)/$(PROG)" APP_INC="-I $(HERE)/fw" \
           USER_FLAGS="-Wl,--defsym,__neorv32_rom_size=32k -Wl,--defsym,__neorv32_ram_size=16k $(DEFS) $(EXTRA_CFLAGS)"

GFLAGS := --std=08 --workdir=ghdl --work=neorv32
RFLAGS := -gexpected=$(EXPECT) -gmax_cycles=$(MAX_CYCLES) \
          --max-stack-alloc=0 --ieee-asserts=disable --assert-level=error

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware model run dis clean

help: ## list targets
	@printf '\n  %s\n\n' 'Lab H4 · A small hypervisor on NEORV32'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s SLICE=%s ISOLATION=%s VTIME=%s SOLO=%s EXPECT=%s\n\n' \
	  '$(PROG)' '$(SLICE)' '$(ISOLATION)' '$(VTIME)' '$(SOLO)' '$(EXPECT)'

check: ## check that GHDL, the RISC-V GCC and make are installed
	@ok=1; for t in $(GHDL) $(CROSS)gcc $(CROSS)objcopy $(CROSS)objdump gcc git make; do \
	  if command -v $$t >/dev/null; then printf '  ok       %s\n' "$$t"; \
	  else printf '  MISSING  %s\n' "$$t"; ok=0; fi; done; \
	if [ $$ok = 0 ]; then echo; echo '  Ubuntu/Debian: sudo apt install ghdl gcc-riscv64-unknown-elf gcc make'; exit 1; fi

$(W)/neorv32/.rev:
	@mkdir -p $(W)
	@if [ ! -d $(W)/neorv32/.git ]; then \
	  git -c advice.detachedHead=false clone --quiet --depth 1 --branch $(NEORV32_TAG) $(NEORV32_URL) $(W)/neorv32; fi
	@[ "$$(git -C $(W)/neorv32 rev-parse HEAD)" = $(NEORV32_REV) ] || \
	  { echo "  $(NEORV32_TAG) is not commit $(NEORV32_REV)"; exit 1; }
	@echo $(NEORV32_REV) > $@
	@echo "  NEORV32 at $$(git -C $(W)/neorv32 log -1 --format='%h %ad' --date=short) ($(NEORV32_TAG))"

fetch: $(W)/neorv32/.rev ## download NEORV32 into the lab's work folder

firmware: $(W)/neorv32/.rev ## compile the monitor and PROG into a VHDL image for the instruction memory
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -s -C $(BUILD) -f $(W)/neorv32/sw/common/common.mk $(FW_VARS) image asm
	@cp $(BUILD)/neorv32_imem_image.vhd $(W)/neorv32_imem_image.vhd

model: firmware
	@cp $(HERE)/tb_h4.vhdl $(W)/tb_h4.vhdl
	@mkdir -p $(W)/ghdl
	@cd $(W) && $(GHDL) import $(GFLAGS) $$(ls neorv32/rtl/core/*.vhd | grep -v neorv32_imem_image.vhd) \
	  neorv32_imem_image.vhd tb_h4.vhdl
	@cd $(W) && $(GHDL) make $(GFLAGS) tb_h4 > /dev/null

run: model ## build the monitor + PROG and simulate it; PASS if the result == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_h4 $(RFLAGS)

dis: firmware ## show the disassembly of the compiled program (main.asm)
	@cat $(BUILD)/main.asm

clean: ## delete this lab's work folder, including the downloaded NEORV32
	rm -rf $(W)
