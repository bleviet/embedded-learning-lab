# Lab H3 · Multicore: two cores, one memory
# NEORV32 as a dual-core processor (DUAL_CORE_EN) in GHDL: two RV32IMAC cores share
# IMEM, DMEM and the peripherals through one bus arbiter. CACHES=1 gives each core
# its own instruction and data cache, without snooping: the caches are not coherent.
# Tutorial: docs/learn/en/tutorials/h3-multicore.md
#
#   make run PROG=fw/speedup.c                  step 1: one job on one core, then on two
#   make run PROG=fw/speedup.c CACHES=1         step 1: the same with caches
#   make run PROG=fw/race.c                     step 2: one counter, two cores: plain, atomic, lock
#   make run PROG=fw/flag.c CACHES=1 MODE=0     step 3: handing over a value (MODE 0..3)
#   make run PROG=fw/share.c CACHES=1           step 4: two counters in one cache block (PAD=1: apart)

SHELL := /bin/bash
LAB   := h3
HERE  := $(abspath $(dir $(firstword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/$(LAB)

# NEORV32, pinned to the release the lab was tested with (the same one as C3, H1, H2)
NEORV32_URL ?= https://github.com/stnolting/neorv32.git
NEORV32_TAG ?= v1.13.9
NEORV32_REV ?= f462f142824ee2f31bfaaa174073801bc013a29b

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

PROG   ?= fw/speedup.c
NAME   := $(basename $(notdir $(PROG)))
CACHES ?= 0
# speedup.c: compute or memory
KERNEL ?= compute
# flag.c: 0 = no fences, 1 = producer fences, 2 = both, 3 = atomic flag only
MODE   ?= 0
# share.c: 1 = counters in different cache blocks
PAD    ?= 0
EXTRA_CFLAGS ?=

# the result each program reports (as measured)
EXPECT_speedup := 1
EXPECT_race    := 1000
FLAG_CACHED    := $(word $(shell echo $$(($(MODE)+1))),9999 9999 42 0)
EXPECT_flag    := $(if $(filter 1,$(CACHES)),$(FLAG_CACHED),42)
EXPECT_share   := $(if $(filter 1,$(CACHES)),$(if $(filter 1,$(PAD)),400,201),400)
EXPECT ?= $(EXPECT_$(NAME))
MAX_CYCLES ?= 3000000

DEFS := $(if $(filter memory,$(KERNEL)),-DKERNEL_MEMORY) -DFLAG_MODE=$(MODE) $(if $(filter 1,$(PAD)),-DPAD)
# one build folder per program and options: NEORV32's makefile does not notice changed flags
BUILD := $(W)/build/$(NAME)-$(shell printf '%s' '$(DEFS) $(EXTRA_CFLAGS)' | md5sum | cut -c1-8)

FW_VARS := NEORV32_HOME=$(W)/neorv32 RISCV_PREFIX=$(CROSS) \
           MARCH=rv32imac_zicsr_zifencei MABI=ilp32 EFFORT=-O1 \
           APP_SRC=$(HERE)/$(PROG) APP_INC="-I $(HERE)/fw" \
           USER_FLAGS="-Wl,--defsym,__neorv32_rom_size=32k -Wl,--defsym,__neorv32_ram_size=16k $(DEFS) $(EXTRA_CFLAGS)"

GFLAGS := --std=08 --workdir=ghdl --work=neorv32
RFLAGS := -gexpected=$(EXPECT) -gmax_cycles=$(MAX_CYCLES) -gcaches=$(if $(filter 1,$(CACHES)),true,false) \
          --max-stack-alloc=0 --ieee-asserts=disable --assert-level=error

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware model run dis clean

help: ## list targets
	@printf '\n  %s\n\n' 'Lab H3 · Multicore on NEORV32'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s CACHES=%s KERNEL=%s MODE=%s PAD=%s EXPECT=%s\n\n' \
	  '$(PROG)' '$(CACHES)' '$(KERNEL)' '$(MODE)' '$(PAD)' '$(EXPECT)'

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

firmware: $(W)/neorv32/.rev ## compile PROG into a VHDL image for the instruction memory
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -s -C $(BUILD) -f $(W)/neorv32/sw/common/common.mk $(FW_VARS) image asm
	@cp $(BUILD)/neorv32_imem_image.vhd $(W)/neorv32_imem_image.vhd

model: firmware
	@cp $(HERE)/tb_h3.vhdl $(W)/tb_h3.vhdl
	@mkdir -p $(W)/ghdl
	@cd $(W) && $(GHDL) import $(GFLAGS) $$(ls neorv32/rtl/core/*.vhd | grep -v neorv32_imem_image.vhd) \
	  neorv32_imem_image.vhd tb_h3.vhdl
	@cd $(W) && $(GHDL) make $(GFLAGS) tb_h3 > /dev/null

run: model ## build PROG and simulate it; PASS if the result == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_h3 $(RFLAGS)

dis: firmware ## show the disassembly of the compiled program (main.asm)
	@cat $(BUILD)/main.asm

clean: ## delete this lab's work folder, including the downloaded NEORV32
	rm -rf $(W)
