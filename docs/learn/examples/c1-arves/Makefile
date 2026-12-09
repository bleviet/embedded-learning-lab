# Lab C1 · Run C code on a CPU written in VHDL
# arves (an educational RV32I core in VHDL) + GHDL + a standard RISC-V GCC.
# Tutorial: docs/learn/en/tutorials/c1-a-cpu-in-vhdl.md
#
#   make            list the targets
#   make run        build the C program fw/prog.c and run it on the core
#
# Everything generated goes to work/labs/c1/ in the repository (git-ignored).

SHELL := /bin/bash
HERE  := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
ROOT  := $(abspath $(HERE)/../../../..)
W     := $(ROOT)/work/labs/c1
# the same folder as a relative path, for shorter command lines in the output
WR    := $(shell realpath -m --relative-to=$(HERE) $(W))

# arves, pinned to the commit this lab was tested with
ARVES_URL ?= https://github.com/ghaiklor/arves.git
ARVES_REV ?= bc5c5b7b8fa812553dc34f47bfea2276141d7514

CROSS ?= riscv64-unknown-elf-
GHDL  ?= ghdl

# What to run, and what the testbench expects in register a0 (x10) at the end
PROG       ?= fw/prog.c
EXPECT     ?= 143
TRACE      ?= true
MAX_CYCLES ?= 2000
# le = correct; be = swap the 4 bytes of every instruction (an experiment)
BYTE_ORDER ?= le

CFLAGS := -march=rv32i -mabi=ilp32 -O1 -ffreestanding -nostdlib -fno-pic -Wl,--build-id=none
# GHDL always runs inside $(W): rom.vhdl opens "firmware.hex" in the current folder
GFLAGS := --std=08 -fsynopsys --workdir=ghdl
RFLAGS := --ieee-asserts=disable-at-0 -gexpected_a0=$(EXPECT) -gtrace=$(TRACE) -gmax_cycles=$(MAX_CYCLES)

# A C program gets the start-up code fw/start.S; an assembly program brings its own _start.
ifeq ($(suffix $(PROG)),.c)
  FW_SRC := fw/start.S $(PROG)
else
  FW_SRC := $(PROG)
endif

ARVES_RTL := alu decoder hart program_counter ram register_file soc

.DEFAULT_GOAL := help
.PHONY: help check fetch firmware run wave dis clean

help: ## list targets
	@printf '\n  Lab C1 · C code on a CPU written in VHDL (arves + GHDL)\n\n'
	@awk 'BEGIN{FS=":.*## "} /^[a-z0-9-]+:.*## /{printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n  variables: PROG=%s EXPECT=%s TRACE=%s MAX_CYCLES=%s BYTE_ORDER=%s\n\n' \
	  '$(PROG)' '$(EXPECT)' '$(TRACE)' '$(MAX_CYCLES)' '$(strip $(BYTE_ORDER))'

check: ## check that GHDL, the RISC-V GCC and GTKWave are installed
	@ok=1; for t in $(GHDL) $(CROSS)gcc $(CROSS)objcopy $(CROSS)objdump git od; do \
	  if command -v $$t >/dev/null; then printf '  ok       %s\n' "$$t"; \
	  else printf '  MISSING  %s\n' "$$t"; ok=0; fi; done; \
	command -v gtkwave >/dev/null && printf '  ok       gtkwave\n' || printf '  optional gtkwave (only for the waveform step)\n'; \
	$(GHDL) --version 2>/dev/null | head -1 | sed 's/^/  /'; \
	$(CROSS)gcc --version 2>/dev/null | head -1 | sed 's/^/  /'; \
	if [ $$ok = 0 ]; then echo; echo '  Ubuntu/Debian: sudo apt install ghdl gcc-riscv64-unknown-elf gtkwave'; exit 1; fi

# ---- arves: clone once, at the pinned commit ------------------------------------------
$(W)/arves/.rev:
	@mkdir -p $(W)
	@if [ ! -d $(W)/arves/.git ]; then git clone --quiet $(ARVES_URL) $(W)/arves; fi
	@git -C $(W)/arves -c advice.detachedHead=false checkout --quiet $(ARVES_REV)
	@echo $(ARVES_REV) > $@
	@echo "  arves at $$(git -C $(W)/arves log -1 --format='%h %ad %s' --date=short)"

fetch: $(W)/arves/.rev ## download arves (the CPU) into work/labs/c1/arves

# rom.vhdl names a variable "line", like its type. VHDL-93 tolerates that, VHDL-2008
# (needed for the testbench's external names) does not. We use a copy with one name changed.
$(W)/rom08.vhdl: $(W)/arves/.rev
	@sed -e 's/variable line      : line;/variable l         : line;/' \
	     -e 's/readline(mem_file, line);/readline(mem_file, l);/' \
	     -e 's/hread(line, mem_value);/hread(l, mem_value);/' $(W)/arves/rtl/rom.vhdl > $@
	@grep -q 'variable l         : line;' $@ || { echo 'rom.vhdl: patch did not apply'; rm -f $@; exit 1; }

# ---- simulation model: analyse arves + testbench, elaborate ----------------------------
$(W)/ghdl/.stamp: $(W)/rom08.vhdl $(HERE)/tb_c1.vhdl
	@rm -rf $(W)/ghdl && mkdir -p $(W)/ghdl
	@cp $(HERE)/tb_c1.vhdl $(W)/tb_c1.vhdl
	@cd $(W) && $(GHDL) analyze $(GFLAGS) $(ARVES_RTL:%=arves/rtl/%.vhdl) rom08.vhdl tb_c1.vhdl
	@cd $(W) && $(GHDL) elaborate $(GFLAGS) tb_c1
	@touch $@
	@echo "  GHDL: arves + tb_c1 analysed and elaborated"

# ---- firmware: C/assembly -> ELF -> raw bytes -> firmware.hex (one byte per line) --------
firmware: $(W)/arves/.rev ## compile PROG into work/labs/c1/firmware.hex
	@mkdir -p $(W)
	$(CROSS)gcc $(CFLAGS) -T fw/arves.ld -o $(WR)/prog.elf $(FW_SRC)
	$(CROSS)objcopy -O binary -j .text $(WR)/prog.elf $(WR)/prog.bin
	@od -An -v -tx1 -w1 $(W)/prog.bin | tr -d ' ' > $(W)/firmware.le.hex
	@if [ '$(strip $(BYTE_ORDER))' = be ]; then \
	  awk '{b[NR%4]=$$0} NR%4==0{print b[0]; print b[3]; print b[2]; print b[1]}' $(W)/firmware.le.hex > $(W)/firmware.hex; \
	  echo "  firmware.hex: $$(wc -l < $(W)/firmware.hex) bytes, BYTE_ORDER=be (each instruction byte-swapped)"; \
	else cp $(W)/firmware.le.hex $(W)/firmware.hex; \
	  echo "  firmware.hex: $$(wc -l < $(W)/firmware.hex) bytes"; fi

run: firmware $(W)/ghdl/.stamp ## build PROG and simulate it; PASS if a0 == EXPECT
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_c1 $(RFLAGS)

wave: firmware $(W)/ghdl/.stamp ## like run, and also write a waveform (work/labs/c1/wave.ghw)
	@cd $(W) && $(GHDL) run $(GFLAGS) tb_c1 $(RFLAGS) -gtrace=false \
	  --read-wave-opt=$(HERE)/wave.opt --wave=$(W)/wave.ghw
	@echo "  open it with:  gtkwave $(WR)/wave.ghw   (from this folder)"

dis: firmware ## disassemble the compiled program (address, machine code, instruction)
	@$(CROSS)objdump -d $(W)/prog.elf

clean: ## remove work/labs/c1 (arves is downloaded again next time)
	rm -rf $(W)
