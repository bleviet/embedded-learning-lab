#!/usr/bin/env bash
# =============================================================================
#  run-qemu.sh — boot the emulated board: U-Boot -> boot.scr -> Xen -> dom0
#     scripts/run-qemu.sh [dom0|dom0less] [-- extra qemu args]
#
#  Keys on the console:
#     Ctrl-T x     quit QEMU                Ctrl-T c   QEMU monitor (again: back)
#     Ctrl-A x3    switch Xen console input between Xen / dom0 / dom0less guests
#  The whole serial console is also logged to work/logs/<run>/console-<scenario>.log
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

SCENARIO=${1:-dom0}; shift || true
[[ ${1:-} == -- ]] && shift
case $SCENARIO in dom0|dom0less) ;; *) die "unknown scenario '$SCENARIO' (dom0 | dom0less)";; esac

qemu_base_args
[[ -f $SD_IMG ]] || die "no SD image at $SD_IMG — build first: make all"
if [[ $(cat "$OUT_DIR/machine.stamp" 2>/dev/null) != "$(machine_stamp)" ]]; then
  die "machine settings changed since the device tree was dumped — run: make boot"
fi
need_cmd "$QEMU_BIN" mcopy || die "missing tools — run: make deps"

STAGE_ID=run-qemu
run_begin "Run QEMU ($SCENARIO)" "run-qemu|Run QEMU ($SCENARIO)"
START_US=$(now_us)
CONSOLE_LOG="$XENLAB_RUN_DIR/console-$SCENARIO.log"

# select the scenario: copy boot-<scenario>.scr over boot.scr inside the FAT
tmp=$(mktemp)
mcopy -n -i "$SD_FAT" "::boot-$SCENARIO.scr" "$tmp"
mcopy -o -i "$SD_FAT" "$tmp" ::boot.scr
rm -f "$tmp"

_rule '━' "$C_MAG" "embedded-learning-lab · boot scenario: $SCENARIO"
_out "  ${C_DIM}machine${C_RST} $(machine_stamp)"
_out "  ${C_DIM}sd card${C_RST} ${SD_IMG#"$XENLAB_ROOT"/}"
_out "  ${C_DIM}console${C_RST} ${CONSOLE_LOG#"$XENLAB_ROOT"/}"
_out "  ${C_DIM}started${C_RST} $(now_human)"
_out "  ${C_BOLD}keys${C_RST}    Ctrl-T x quit · Ctrl-T c monitor · Ctrl-A ×3 cycle Xen/dom0/domU console input"
_out ""
(( XENLAB_TOP )) && emit stage_start "stage=run-qemu" "title=Run QEMU ($SCENARIO)" '#steps=["Emulated board running"]'

rc=0
"$QEMU_BIN" "${QEMU_BASE[@]}" \
  -nodefaults -display none \
  -bios "$UBOOT_BIN" \
  -drive if=none,id=sd,file="$SD_IMG",format=raw \
  -device virtio-blk-device,drive=sd \
  -netdev user,id=net0 -device virtio-net-device,netdev=net0 \
  -chardev stdio,id=con,mux=on,signal=off,logfile="$CONSOLE_LOG" \
  -serial chardev:con -mon chardev=con,mode=readline -echr 0x14 \
  "$@" || rc=$?

dur=$(( $(now_us) - START_US ))
(( XENLAB_TOP )) && emit stage_end "stage=run-qemu" "status=$([[ $rc == 0 ]] && echo ok || echo failed)" "#rc=$rc" "#dur=$dur"
_out ""
_rule '─' "$C_BLU" "QEMU exited"
_out "  ${C_DIM}finished${C_RST} $(now_human)"
_out "  ${C_DIM}duration${C_RST} ${C_BOLD}$(fmt_dur "$dur")${C_RST}"
_out "  ${C_DIM}exit    ${C_RST} $rc"
(( rc == 0 )) || error "QEMU exited with $rc — see ${CONSOLE_LOG#"$XENLAB_ROOT"/}"
run_end "$rc"
exit "$rc"
