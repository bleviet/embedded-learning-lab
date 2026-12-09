# Lab C1 · Run C code on a CPU written in VHDL
# arves (an educational RV32I core in VHDL) + GHDL + a standard RISC-V GCC.
# Tutorial: docs/learn/en/tutorials/c1-a-cpu-in-vhdl.md
#
#   make            list the targets
#   make run        build the C program fw/prog.c and run it on the core
#
# Everything generated goes to work/labs/c1/ in the repository (git-ignored).
# The rules are shared with the other arves labs: ../arves.mk

LAB       := c1
LAB_TITLE := Lab C1 · C code on a CPU written in VHDL (arves + GHDL)
PROG      ?= fw/prog.c
EXPECT    ?= 143
START     := fw/start.S
LDSCRIPT  := fw/arves.ld

include $(dir $(lastword $(MAKEFILE_LIST)))../arves.mk
