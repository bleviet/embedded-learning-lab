# Lab C3 · A real RISC-V microcontroller in VHDL: NEORV32
# Runs C programs on the NEORV32 processor in GHDL: text output over the UART,
# an exception that emulates the popc instruction of lab C2, a timer interrupt,
# and finally popc in hardware in NEORV32's Custom Functions Unit (CFU).
# Tutorial: docs/learn/en/tutorials/c3-neorv32.md
#
#   make run PROG=fw/hello.c         step 1: hello world, the C1 program, CPU counters
#   make run PROG=fw/trap.c          step 2: popc traps and is emulated in software
#   make run PROG=fw/timer.c         step 3: a timer interrupt every 2000 cycles
#   make run PROG=fw/trap.c CFU=1    step 4: popc in the CFU (needs your VHDL change)
#
# NEORV32 is cloned to work/labs/c3/neorv32 (a git checkout: `make diff` shows your
# changes, `make reset` undoes them). `make clean` deletes it, edits included.

SHELL := /bin/bash
LAB   := c3
HERE  := $(abspath $(dir $(firstword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/$(LAB)
# the same folder as a relative path, for shorter command lines in the output
WR    := $(shell realpath -m --relative-to=$(HERE) $(W))

# NEORV32, pinned to the release the lab was tested with
NEORV32_URL ?= https://github.com/stnolting/neorv32.git
NEORV32_TAG ?= v1.13.9
NEORV32_REV ?= f462f142824ee2f31bfaaa174073801bc013a29b

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

# What to run, and the result the testbench expects on the GPIO port at the end
PROG       ?= fw/hello.c
EXPECT     ?= $(if $(findstring hello,$(PROG)),143,1002)
# 1 = build the processor with the Custom Functions Unit (RISCV_ISA_Xcfu)
CFU        ?= 0
MAX_CYCLES ?= 1000000
# extra compiler options, e.g. EXTRA_CFLAGS=-DPERIOD=1000 for fw/timer.c
EXTRA_CFLAGS ?=

NAME  := $(basename $(notdir $(PROG)))
# one build folder per program and EXTRA_CFLAGS: NEORV32's makefile does not notice changed flags
BUILD := $(W)/build/$(NAME)$(if $(strip $(EXTRA_CFLAGS)),-$(shell printf '%s' '$(EXTRA_CFLAGS)' | md5sum | cut -c1-8))
CFU_BOOL := $(if $(filter 1,$(CFU)),true,false)

# The NEORV32 software framework does the compiling (sw/common/common.mk):
# start-up code, linker script, driver library, and the image generator that turns
# the program into a VHDL package for the processor's instruction memory (IMEM).
FW_VARS := NEORV32_HOME=$(W)/neorv32 RISCV_PREFIX=$(CROSS) \
           MARCH=rv32i_zicsr_zifencei MABI=ilp32 EFFORT=-O1 \
           APP_SRC=$(HERE)/$(PROG) APP_INC="-I $(HERE)/fw" \
           USER_FLAGS="-Wl,--defsym,__neorv32_rom_size=16k -Wl,--defsym,__neorv32_ram_size=8k $(EXTRA_CFLAGS)"

# GHDL runs inside $(W): the processor writes its instruction trace to the current folder
GFLAGS := --std=08 --workdir=ghdl --work=neorv32
RFLAGS := -gexpected=$(EXPECT) -gmax_cycles=$(MAX_CYCLES) -gcfu=$(CFU_BOOL) \
          --max-stack-alloc=0 --ieee-asserts=disable --assert-level=error

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware model run wave dis where diff reset solution clean

help: ## list targets
	@printf '\n  %s\n\n' 'Lab C3 · NEORV32: UART, exceptions, interrupts and the CFU'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s EXPECT=%s CFU=%s MAX_CYCLES=%s EXTRA_CFLAGS=%s\n\n' '$(PROG)' '$(EXPECT)' '$(CFU)' '$(MAX_CYCLES)' '$(EXTRA_CFLAGS)'

check: ## check that GHDL, the RISC-V GCC, a host C compiler and GTKWave are installed
	@ok=1; for t in $(GHDL) $(CROSS)gcc $(CROSS)objcopy $(CROSS)objdump gcc git make; do \
	  if command -v $$t >/dev/null; then printf '  ok       %s\n' "$$t"; \
	  else printf '  MISSING  %s\n' "$$t"; ok=0; fi; done; \
	command -v gtkwave >/dev/null && printf '  ok       gtkwave\n' || printf '  optional gtkwave (only for the waveform step)\n'; \
	$(GHDL) --version 2>/dev/null | head -1 | sed 's/^/  /'; \
	$(CROSS)gcc --version 2>/dev/null | head -1 | sed 's/^/  /'; \
	if [ $$ok = 0 ]; then echo; echo '  Ubuntu/Debian: sudo apt install ghdl gcc-riscv64-unknown-elf gcc make gtkwave'; exit 1; fi

# ---- NEORV32: clone once (only the tagged release, not the whole history) -------------
$(W)/neorv32/.rev:
	@mkdir -p $(W)
	@if [ ! -d $(W)/neorv32/.git ]; then \
	  git -c advice.detachedHead=false clone --quiet --depth 1 --branch $(NEORV32_TAG) $(NEORV32_URL) $(W)/neorv32; fi
	@[ "$$(git -C $(W)/neorv32 rev-parse HEAD)" = $(NEORV32_REV) ] || \
	  { echo "  $(NEORV32_TAG) is not commit $(NEORV32_REV)"; exit 1; }
	@echo $(NEORV32_REV) > $@
	@echo "  NEORV32 at $$(git -C $(W)/neorv32 log -1 --format='%h %ad' --date=short) ($(NEORV32_TAG))"

fetch: $(W)/neorv32/.rev ## download NEORV32 into the lab's work folder

# ---- firmware: C -> ELF -> neorv32_imem_image.vhd (a VHDL package with the program) -----
firmware: $(W)/neorv32/.rev ## compile PROG into a VHDL image for the instruction memory
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -s -C $(BUILD) -f $(W)/neorv32/sw/common/common.mk $(FW_VARS) image asm
	@cp $(BUILD)/neorv32_imem_image.vhd $(W)/neorv32_imem_image.vhd

# ---- simulation: register all VHDL files, let GHDL (re)analyse what changed ----------------
# The processor's own placeholder image in rtl/core is left out; ours takes its place.
model: firmware
	@cp $(HERE)/tb_c3.vhdl $(W)/tb_c3.vhdl
	@mkdir -p $(W)/ghdl
	@cd $(W) && $(GHDL) import $(GFLAGS) $$(ls neorv32/rtl/core/*.vhd | grep -v neorv32_imem_image.vhd) \
	  neorv32_imem_image.vhd tb_c3.vhdl
	@cd $(W) && $(GHDL) make $(GFLAGS) tb_c3 > /dev/null

run: model ## build PROG and simulate it; PASS if the result == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_c3 $(RFLAGS)
	@echo "  instruction trace: $(WR)/neorv32_trace0.log"

wave: model ## like run, and also write a waveform (wave.ghw)
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_c3 $(RFLAGS) \
	  --read-wave-opt=$(HERE)/wave.opt --wave=$(W)/wave.ghw
	@echo "  open it with:  gtkwave $(WR)/wave.ghw   (from this folder)"

dis: firmware ## show the disassembly of the compiled program (main.asm)
	@cat $(BUILD)/main.asm

where: $(W)/neorv32/.rev ## print the path of the CFU's VHDL file (the one you edit)
	@echo "  $(WR)/neorv32/rtl/core/neorv32_cpu_alu_cfu.vhd"

diff: $(W)/neorv32/.rev ## show your changes to NEORV32 (git diff)
	@git -C $(W)/neorv32 --no-pager diff --stat -- rtl
	@git -C $(W)/neorv32 --no-pager diff -- rtl

reset: $(W)/neorv32/.rev ## undo all changes to NEORV32's VHDL files
	@git -C $(W)/neorv32 checkout -- rtl
	@echo "  neorv32/rtl is back to the original"

solution: $(W)/neorv32/.rev ## apply the reference solution (solution/popc-cfu.patch)
	@git -C $(W)/neorv32 diff --quiet -- rtl || { echo "  neorv32/rtl has changes: run 'make reset' first"; exit 1; }
	@git -C $(W)/neorv32 apply $(HERE)/solution/popc-cfu.patch
	@git -C $(W)/neorv32 --no-pager diff --stat -- rtl

clean: ## delete this lab's work folder, including the downloaded NEORV32 and any edits in it
	rm -rf $(W)
