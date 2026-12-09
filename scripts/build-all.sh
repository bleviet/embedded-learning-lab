#!/usr/bin/env bash
# =============================================================================
#  build-all.sh — run every build stage in order, as one logged run
#     scripts/build-all.sh                 # everything
#     scripts/build-all.sh 30 40 50        # only the given stages (prefixes)
#     scripts/build-all.sh 60              # optional stage: boot smoke test
#  Watch it live in another terminal with:  make watch
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

STAGES=(
  "10-fetch-sources|Fetch sources"
  "20-build-xen|Build Xen hypervisor"
  "30-build-linux|Build Linux kernel"
  "40-build-rootfs|Build dom0 / domU root filesystems"
  "50-gen-boot|Generate boot artefacts (ImageBuilder, SD image)"
)
OPTIONAL=( "60-smoke-test|Smoke test (boot in QEMU)" )   # only when asked for: build-all.sh 60

selected=()
for s in "${STAGES[@]}" "${OPTIONAL[@]}"; do
  if (( $# == 0 )); then [[ " ${OPTIONAL[*]} " == *" $s "* ]] || selected+=("$s"); continue; fi
  for want in "$@"; do [[ ${s%%|*} == "$want"* ]] && selected+=("$s"); done
done
(( ${#selected[@]} )) || die "no stage matches: $*"

run_begin "Build all" "${selected[@]}"
START_US=$(now_us); START_HUMAN=$(now_human)
RESULTS=() DURS=() FAILED=''
_INT=0
trap '_INT=1' INT TERM

_rule '═' "$C_CYN" "embedded-learning-lab · build-all · ${#selected[@]} stages"
_out "  ${C_DIM}run    ${C_RST} $XENLAB_RUN_ID"
_out "  ${C_DIM}started${C_RST} $START_HUMAN"
_out "  ${C_DIM}watch  ${C_RST} make watch   (TUI: steps left, output right, e = jump to errors)"

for s in "${selected[@]}"; do
  id=${s%%|*}
  t0=$(now_us)
  rc=0
  STAGE_ID=$id "$XENLAB_ROOT/scripts/$id.sh" || rc=$?
  RESULTS+=("$rc") DURS+=("$(( $(now_us) - t0 ))")
  if (( rc != 0 )); then FAILED=$id; break; fi
  (( _INT )) && { FAILED=$id; break; }
done

TOTAL=$(( $(now_us) - START_US ))
_rule '═' "$C_CYN" "build-all · summary"
for i in "${!selected[@]}"; do
  s=${selected[i]}
  if (( i >= ${#RESULTS[@]} )); then _out "  ${C_GRY}○  ${s#*|}  (not run)${C_RST}"; continue; fi
  if (( RESULTS[i] == 0 )); then icon="${C_GRN}✔${C_RST}"; else icon="${C_RED}✘${C_RST}"; fi
  printf -v line '  %s  %-52s %10s' "$icon" "${s#*|}" "$(fmt_dur "${DURS[i]}")"
  _out "$line"
done
_out "  ${C_DIM}started ${C_RST} $START_HUMAN"
_out "  ${C_DIM}finished${C_RST} $(now_human)"
_out "  ${C_DIM}duration${C_RST} ${C_BOLD}$(fmt_dur "$TOTAL")${C_RST}"
if [[ -z $FAILED ]]; then
  _out "  ${C_DIM}status  ${C_RST} ${C_GRN}${C_BOLD}SUCCESS${C_RST} — boot it with: ${C_BOLD}make run${C_RST}"
  run_end 0; exit 0
else
  rc=${RESULTS[-1]}; (( _INT )) && rc=130
  _out "  ${C_DIM}status  ${C_RST} ${C_RED}${C_BOLD}FAILED in $FAILED${C_RST}  → ${XENLAB_RUN_DIR#"$XENLAB_ROOT"/}/errors.log"
  run_end "$rc"; exit "$rc"
fi
