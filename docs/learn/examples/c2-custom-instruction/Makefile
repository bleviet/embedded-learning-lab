# Lab C2 · Add your own instruction to a CPU written in VHDL
# Extends arves (lab C1) with "popc rd, rs1" in the RISC-V custom-0 opcode space and
# calls it from C with the assembler directive .insn.
# Tutorial: docs/learn/en/tutorials/c2-a-custom-instruction.md
#
#   make run HW=0   count bits in software (works on the unchanged CPU)
#   make run HW=1   count bits with popc (needs your change to the VHDL)
#
# The CPU you edit is work/labs/c2/arves/rtl/ (a git checkout: `make diff` shows your
# changes, `make reset` undoes them). `make clean` deletes it, edits included.

LAB        := c2
LAB_TITLE  := Lab C2 · A custom instruction for arves (VHDL + .insn)
PROG       ?= fw/popcount.c
EXPECT     ?= 1002
HW         ?= 1
TRACE      ?= false
MAX_CYCLES ?= 20000
EXTRA_CFLAGS := -DHW=$(HW)
HELP_VARS  := PROG HW EXPECT TRACE MAX_CYCLES

include $(dir $(lastword $(MAKEFILE_LIST)))../arves.mk

.PHONY: where diff reset solution unit

where: $(W)/arves/.rev ## print the folder with the CPU's VHDL files (the ones you edit)
	@echo "  $(WR)/arves/rtl"

diff: $(W)/arves/.rev ## show your changes to the CPU (git diff)
	@git -C $(W)/arves --no-pager diff --stat -- rtl
	@git -C $(W)/arves --no-pager diff -- rtl

reset: $(W)/arves/.rev ## undo all changes to the CPU's VHDL files
	@git -C $(W)/arves checkout -- rtl
	@echo "  arves/rtl is back to the original"

solution: $(W)/arves/.rev ## apply the reference solution (solution/popc.patch)
	@git -C $(W)/arves diff --quiet -- rtl || { echo "  arves/rtl has changes: run 'make reset' first"; exit 1; }
	@git -C $(W)/arves apply $(HERE)/solution/popc.patch
	@git -C $(W)/arves --no-pager diff --stat -- rtl

# arves' own unit testbenches (VHDL-93, as its author runs them). They print
# "... is done" at the end, and an assertion error for every failed check.
unit: $(W)/arves/.rev ## run arves' unit testbenches for ALU and decoder
	@mkdir -p $(W)/unit && cd $(W)/unit && rm -f -- *.cf *.o && for t in alu decoder; do \
	  $(GHDL) analyze -fsynopsys ../arves/rtl/$$t.vhdl ../arves/rtl/$${t}_tb.vhdl && \
	  $(GHDL) run -fsynopsys $${t}_tb --ieee-asserts=disable-at-0 || exit 1; done
