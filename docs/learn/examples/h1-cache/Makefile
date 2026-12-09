# Lab H1 · The cache: why it helps, when it does not, and what it costs
# Runs C programs on NEORV32 in GHDL. The testbench adds a slow external memory
# ("DRAM": LAT cycles for the first word of an access, 1 cycle for each further word
# of a burst) that the CPU sees twice: at 0x40000000 through the data cache and at
# 0xF0000000 around it. The testbench can also act as a DMA device on that memory.
# Tutorial: docs/learn/en/tutorials/h1-cache.md
#
#   make run PROG=fw/sum.c        step 1: the same loop uncached, cold and warm
#   make run PROG=fw/stride.c     step 2: spatial locality: one load every STRIDE bytes
#   make run PROG=fw/workset.c    step 3: the working set grows past the cache; conflicts
#   make run PROG=fw/stale.c      step 4: the price: stale data next to a DMA device
#
# Cache shape: DC_BLOCKS blocks of DC_BLOCK bytes (default 32 x 32 = 1 KiB). DCACHE=0
# builds the processor without a data cache.

SHELL := /bin/bash
LAB   := h1
HERE  := $(abspath $(dir $(firstword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/$(LAB)
WR    := $(shell realpath -m --relative-to=$(HERE) $(W))

# NEORV32, pinned to the release the lab was tested with (the same one as lab C3)
NEORV32_URL ?= https://github.com/stnolting/neorv32.git
NEORV32_TAG ?= v1.13.9
NEORV32_REV ?= f462f142824ee2f31bfaaa174073801bc013a29b

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

PROG       ?= fw/sum.c
NAME       := $(basename $(notdir $(PROG)))
# the result each program reports on the GPIO port at the end
EXPECT_sum     := 8128
EXPECT_stride  := 128
EXPECT_workset := 7
EXPECT_stale   := 222
EXPECT     ?= $(EXPECT_$(NAME))
MAX_CYCLES ?= 3000000
EXTRA_CFLAGS ?=

# the processor's data cache and the external memory
DCACHE    ?= 1
DC_BLOCKS ?= 32
DC_BLOCK  ?= 32
LAT       ?= 40

# one build folder per program, cache shape and EXTRA_CFLAGS: NEORV32's makefile does not
# notice changed flags, and the firmware prints the cache shape it was compiled for
BUILD := $(W)/build/$(NAME)-$(DC_BLOCKS)x$(DC_BLOCK)$(if $(strip $(EXTRA_CFLAGS)),-$(shell printf '%s' '$(EXTRA_CFLAGS)' | md5sum | cut -c1-8))

FW_VARS := NEORV32_HOME=$(W)/neorv32 RISCV_PREFIX=$(CROSS) \
           MARCH=rv32i_zicsr_zifencei MABI=ilp32 EFFORT=-O1 \
           APP_SRC=$(HERE)/$(PROG) APP_INC="-I $(HERE)/fw" \
           USER_FLAGS="-Wl,--defsym,__neorv32_rom_size=16k -Wl,--defsym,__neorv32_ram_size=8k \
                       -DDC_BLOCKS=$(DC_BLOCKS) -DDC_BLOCK=$(DC_BLOCK) $(EXTRA_CFLAGS)"

GFLAGS := --std=08 --workdir=ghdl --work=neorv32
RFLAGS := -gexpected=$(EXPECT) -gmax_cycles=$(MAX_CYCLES) \
          -gdcache=$(if $(filter 1,$(DCACHE)),true,false) \
          -gdc_blocks=$(DC_BLOCKS) -gdc_block=$(DC_BLOCK) -glat=$(LAT) \
          --max-stack-alloc=0 --ieee-asserts=disable --assert-level=error

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware model run dis clean

help: ## list targets
	@printf '\n  %s\n\n' 'Lab H1 · The cache on NEORV32'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s DCACHE=%s DC_BLOCKS=%s DC_BLOCK=%s LAT=%s EXTRA_CFLAGS=%s\n\n' \
	  '$(PROG)' '$(DCACHE)' '$(DC_BLOCKS)' '$(DC_BLOCK)' '$(LAT)' '$(EXTRA_CFLAGS)'

check: ## check that GHDL, the RISC-V GCC and make are installed
	@ok=1; for t in $(GHDL) $(CROSS)gcc $(CROSS)objcopy $(CROSS)objdump gcc git make; do \
	  if command -v $$t >/dev/null; then printf '  ok       %s\n' "$$t"; \
	  else printf '  MISSING  %s\n' "$$t"; ok=0; fi; done; \
	$(GHDL) --version 2>/dev/null | head -1 | sed 's/^/  /'; \
	$(CROSS)gcc --version 2>/dev/null | head -1 | sed 's/^/  /'; \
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
	@cp $(HERE)/tb_h1.vhdl $(W)/tb_h1.vhdl
	@mkdir -p $(W)/ghdl
	@cd $(W) && $(GHDL) import $(GFLAGS) $$(ls neorv32/rtl/core/*.vhd | grep -v neorv32_imem_image.vhd) \
	  neorv32_imem_image.vhd tb_h1.vhdl
	@cd $(W) && $(GHDL) make $(GFLAGS) tb_h1 > /dev/null

run: model ## build PROG and simulate it; PASS if the result == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_h1 $(RFLAGS)

dis: firmware ## show the disassembly of the compiled program (main.asm)
	@cat $(BUILD)/main.asm

clean: ## delete this lab's work folder, including the downloaded NEORV32
	rm -rf $(W)
