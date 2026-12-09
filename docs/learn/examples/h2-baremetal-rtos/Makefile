# Lab H2 · Bare metal vs. RTOS
# The testbench is the outside world: it raises fast events (deadline 2500 cycles)
# and slow events (3000 cycles of work each) on GPIO inputs and measures, in clock
# cycles, how long the firmware takes to answer. The same events, in the same order,
# for every program. The firmware also does background work; the testbench counts it.
# Tutorial: docs/learn/en/tutorials/h2-baremetal-rtos.md
#
#   make run PROG=fw/superloop.c   step 1: a super-loop, no interrupts
#   make run PROG=fw/irq.c         step 2: interrupts, all work in the handler
#   make run PROG=fw/defer.c       step 3: interrupts, slow work deferred to the main loop
#   make run PROG=fw/rtos.c        step 4: FreeRTOS, three tasks with priorities
#   make run PROG=fw/rtos.c EXTRA_CFLAGS=-DANSWER_IN_ISR   step 5: urgent part in the handler, rest in a task
#   make run PROG=fw/defer.c BG_UNIT=20000   step 6: a background job that cannot be split finely
#   make run PROG=fw/rtos.c EXTRA_CFLAGS=-DSWAP_PRIO     step 7: the priorities the wrong way round

SHELL := /bin/bash
LAB   := h2
HERE  := $(abspath $(dir $(firstword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/$(LAB)

# NEORV32, pinned to the release the lab was tested with (the same one as C3 and H1)
NEORV32_URL ?= https://github.com/stnolting/neorv32.git
NEORV32_TAG ?= v1.13.9
NEORV32_REV ?= f462f142824ee2f31bfaaa174073801bc013a29b
# FreeRTOS kernel: the commit NEORV32 v1.13.9 pins as its submodule (V11.1.0+)
FREERTOS_URL ?= https://github.com/FreeRTOS/FreeRTOS-Kernel.git
FREERTOS_REV ?= c47de1b5fa835d94dca33d393ff0cd9a24fa4945

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

PROG  ?= fw/superloop.c
NAME  := $(basename $(notdir $(PROG)))
EXTRA_CFLAGS ?=
# cycles of one unit of background work (BG_UNIT=20000: a job that cannot be split finely)
BG_UNIT ?= 500
# the number of fast events that miss their deadline, per program (as measured)
EXPECT_superloop := $(if $(filter 20000,$(BG_UNIT)),40,1)
EXPECT_irq       := 2
EXPECT_defer     := 0
EXPECT_rtos      := 0
EXPECT_rtos_swap := 12
EXPECT ?= $(if $(findstring SWAP_PRIO,$(EXTRA_CFLAGS)),$(EXPECT_rtos_swap),$(EXPECT_$(NAME)))
N_FAST   ?= 40
DEADLINE ?= 2500
# safety net: stop the simulation if the firmware never gets ready
STOP_TIME ?= 40ms

BUILD := $(W)/build/$(NAME)-bg$(BG_UNIT)$(if $(strip $(EXTRA_CFLAGS)),-$(shell printf '%s' '$(EXTRA_CFLAGS)' | md5sum | cut -c1-8))
FRT   := $(W)/FreeRTOS-Kernel

# FreeRTOS is compiled in only for fw/rtos.c
RTOS_SRC = $(wildcard $(FRT)/*.c) $(FRT)/portable/GCC/RISC-V/port.c \
           $(FRT)/portable/GCC/RISC-V/portASM.S $(FRT)/portable/MemMang/heap_4.c
RTOS_INC := -I $(HERE)/fw/rtos -I $(FRT)/include -I $(FRT)/portable/GCC/RISC-V
IS_RTOS  := $(filter rtos,$(NAME))

FW_VARS = NEORV32_HOME=$(W)/neorv32 RISCV_PREFIX=$(CROSS) \
          MARCH=rv32i_zicsr_zifencei MABI=ilp32 EFFORT=-O1 \
          APP_SRC="$(HERE)/$(PROG) $(if $(IS_RTOS),$(RTOS_SRC))" \
          APP_INC="-I $(HERE)/fw $(if $(IS_RTOS),$(RTOS_INC))" \
          ASM_INC="-I $(HERE)/fw $(if $(IS_RTOS),$(RTOS_INC))" \
          USER_FLAGS="-Wl,--defsym,__neorv32_rom_size=32k -Wl,--defsym,__neorv32_ram_size=16k -DBG_UNIT=$(BG_UNIT) $(EXTRA_CFLAGS)"

GFLAGS := --std=08 --workdir=ghdl --work=neorv32
RFLAGS = -gexpected=$(EXPECT) -gn_fast=$(N_FAST) -gdeadline=$(DEADLINE) -gbg_unit=$(BG_UNIT) \
         --max-stack-alloc=0 --ieee-asserts=disable --assert-level=error --stop-time=$(STOP_TIME)

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware model run dis size clean

help: ## list targets
	@printf '\n  %s\n\n' 'Lab H2 · Bare metal vs. RTOS on NEORV32'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s EXPECT=%s BG_UNIT=%s N_FAST=%s DEADLINE=%s EXTRA_CFLAGS=%s\n\n' \
	  '$(PROG)' '$(EXPECT)' '$(BG_UNIT)' '$(N_FAST)' '$(DEADLINE)' '$(EXTRA_CFLAGS)'

check: ## check that GHDL, the RISC-V GCC and make are installed
	@ok=1; for t in $(GHDL) $(CROSS)gcc $(CROSS)objcopy $(CROSS)objdump $(CROSS)size gcc git make; do \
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

# FreeRTOS: only the one pinned commit, not the whole history
$(FRT)/.rev:
	@mkdir -p $(W)
	@if [ ! -d $(FRT)/.git ]; then git init -q $(FRT) && git -C $(FRT) remote add origin $(FREERTOS_URL); fi
	@git -C $(FRT) fetch -q --depth 1 origin $(FREERTOS_REV)
	@git -C $(FRT) -c advice.detachedHead=false checkout -q $(FREERTOS_REV)
	@echo $(FREERTOS_REV) > $@
	@echo "  FreeRTOS-Kernel at $$(git -C $(FRT) log -1 --format='%h %ad' --date=short)"

fetch: $(W)/neorv32/.rev $(FRT)/.rev ## download NEORV32 and the FreeRTOS kernel into the lab's work folder

firmware: $(W)/neorv32/.rev $(FRT)/.rev ## compile PROG into a VHDL image for the instruction memory
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -s -C $(BUILD) -f $(W)/neorv32/sw/common/common.mk $(FW_VARS) image asm
	@cp $(BUILD)/neorv32_imem_image.vhd $(W)/neorv32_imem_image.vhd

model: firmware
	@cp $(HERE)/tb_h2.vhdl $(W)/tb_h2.vhdl
	@mkdir -p $(W)/ghdl
	@cd $(W) && $(GHDL) import $(GFLAGS) $$(ls neorv32/rtl/core/*.vhd | grep -v neorv32_imem_image.vhd) \
	  neorv32_imem_image.vhd tb_h2.vhdl
	@cd $(W) && $(GHDL) make $(GFLAGS) tb_h2 > /dev/null

run: model ## build PROG and simulate it; PASS if the missed deadlines == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_h2 $(RFLAGS)

size: firmware ## memory used by PROG: code (text), initialized data, zeroed data (bss)
	@$(CROSS)size $(BUILD)/main.elf

dis: firmware ## show the disassembly of the compiled program (main.asm)
	@cat $(BUILD)/main.asm

clean: ## delete this lab's work folder, including the downloads
	rm -rf $(W)
