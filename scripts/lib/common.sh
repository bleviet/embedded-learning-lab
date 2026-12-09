# shellcheck shell=bash
# =============================================================================
#  scripts/lib/common.sh — shared helpers for every embedded-learning-lab script
#
#  Provides
#    * colored, timestamped console output        info / warn / error / success
#    * a step runner with spinner, timing, logs   stage_begin + step
#    * error capture                              <run>/errors.log
#    * a JSON-lines event stream for the TUI      <run>/events.jsonl
#
#  Layout of one run (work/logs/<run-id>/, work/logs/latest -> newest run):
#    events.jsonl          machine-readable progress (read by the TUI)
#    run.log               everything printed on the console, without colors
#    errors.log            every failure with its error lines and log tail
#    steps/<stage>/NN-*.log full output of each step
#
#  Usage in a script:
#    source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
#    stage_begin "Build Xen" "Configure" "Compile"
#    step "Configure" my_configure_function
#    step "Compile"   make -C ... -j"$JOBS"
#  A step body may `return "$XL_SKIP"` to mark itself as skipped (up to date).
# =============================================================================

[[ -n "${_XENLAB_COMMON_LOADED:-}" ]] && return 0
_XENLAB_COMMON_LOADED=1

set -Eeuo pipefail
shopt -s inherit_errexit
export LC_NUMERIC=C            # EPOCHREALTIME must use '.' as decimal separator

XENLAB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export XENLAB_ROOT
# shellcheck source=/dev/null
[[ -f "$XENLAB_ROOT/config/local.env" ]] && source "$XENLAB_ROOT/config/local.env"
# shellcheck source=../../config/lab.env
source "$XENLAB_ROOT/config/lab.env"

readonly XL_SKIP=200            # step return code meaning "skipped / up to date"

# ---- colors ---------------------------------------------------------------------
if [[ -t 1 && -z "${NO_COLOR:-}" && "${TERM:-dumb}" != dumb ]]; then
  XL_TTY=1
  C_RST=$'\e[0m' C_BOLD=$'\e[1m' C_DIM=$'\e[2m' C_RED=$'\e[31m' C_GRN=$'\e[32m'
  C_YEL=$'\e[33m' C_BLU=$'\e[34m' C_MAG=$'\e[35m' C_CYN=$'\e[36m' C_GRY=$'\e[90m'
else
  XL_TTY=0
  C_RST='' C_BOLD='' C_DIM='' C_RED='' C_GRN='' C_YEL='' C_BLU='' C_MAG='' C_CYN='' C_GRY=''
fi

# Error-line heuristic (kept in sync with tui/xenlab_tui/patterns.py)
XL_ERR_RE='error|fatal|undefined reference|no such file or directory|permission denied|command not found|failed|traceback \(most recent|make(\[[0-9]+\])?: \*\*\*'
XL_ERR_EXCL_RE='-W(no-)?error|error\.[a-z]\b|_error|error_|\b0 errors?\b|errors?=0'

# ---- time helpers ---------------------------------------------------------------
now_us() { local t=$EPOCHREALTIME; echo "${t//[.,]/}"; }
now_human() { date '+%Y-%m-%d %H:%M:%S'; }
fmt_dur() { # microseconds -> 1h02m03s / 4m05s / 6.7s
  local us=$1 s
  s=$(( us / 1000000 ))
  if   (( s >= 3600 )); then printf '%dh%02dm%02ds' $((s/3600)) $((s%3600/60)) $((s%60))
  elif (( s >= 60 ));   then printf '%dm%02ds' $((s/60)) $((s%60))
  else printf '%d.%ds' "$s" $(( us % 1000000 / 100000 ))
  fi
}

# ---- output ---------------------------------------------------------------------
_strip_ansi() { sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g'; }
_out() { # print to console (stdout) and append uncolored copy to run.log
  printf '%s\n' "$*"
  if [[ -n "${XENLAB_RUN_DIR:-}" && -d "$XENLAB_RUN_DIR" ]]; then
    printf '%s\n' "$*" | _strip_ansi >> "$XENLAB_RUN_DIR/run.log"
  fi
}
_ts() { printf '%s%s%s' "$C_GRY" "$(date +%H:%M:%S)" "$C_RST"; }
info()    { _out "$(_ts) ${C_BLU}ℹ${C_RST}  $*"; }
success() { _out "$(_ts) ${C_GRN}✔${C_RST}  $*"; }
warn()    { _out "$(_ts) ${C_YEL}⚠  $*${C_RST}"; }
error()   {
  _out "$(_ts) ${C_RED}${C_BOLD}✘  $*${C_RST}" >&2
  if [[ -n "${XENLAB_RUN_DIR:-}" && -d "$XENLAB_RUN_DIR" ]]; then
    printf '[%s] [%s] ERROR: %s\n' "$(now_human)" "${STAGE_ID:-?}" "$*" >> "$XENLAB_RUN_DIR/errors.log"
  fi
}
die() { error "$*"; exit 1; }

_rule() { # _rule <char> <color> <text>
  local cols=${COLUMNS:-$(tput cols 2>/dev/null || echo 80)} text=" $3 " line
  (( cols > 100 )) && cols=100
  local pad=$(( cols - ${#text} - 4 )); (( pad < 4 )) && pad=4
  printf -v line '%*s' "$pad" ''
  _out "${2}${C_BOLD}${1}${1}${1}${text}${line// /$1}${C_RST}"
}

# ---- event stream (JSON lines) ---------------------------------------------------
_json_str() {
  local s=$1
  s=${s//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/\\n}; s=${s//$'\t'/\\t}; s=${s//$'\r'/}
  printf '"%s"' "$s"
}
_json_arr() { local out='' x; for x in "$@"; do out+="${out:+,}$(_json_str "$x")"; done; printf '[%s]' "$out"; }
# emit <event> key=value ...      (a key starting with '#' is written raw: #n=3, #a=[..])
emit() {
  [[ -n "${XENLAB_RUN_DIR:-}" ]] || return 0
  local ev=$1 kv k v line; shift
  line="{\"t\":${EPOCHREALTIME/,/.},\"ev\":\"$ev\""
  for kv in "$@"; do
    k=${kv%%=*}; v=${kv#*=}
    if [[ $k == \#* ]]; then line+=",\"${k#\#}\":$v"; else line+=",\"$k\":$(_json_str "$v")"; fi
  done
  printf '%s}\n' "$line" >> "$XENLAB_RUN_DIR/events.jsonl"
}

# ---- run handling -----------------------------------------------------------------
# A "run" is one invocation of a top-level command (build-all.sh, or one stage
# script started on its own). Nested stage scripts join the run of their parent.
run_begin() { # run_begin <title> [<stage-id>|<stage-title> ...]
  local title=$1; shift
  if [[ -n "${XENLAB_RUN_DIR:-}" ]]; then XENLAB_TOP=0; return 0; fi
  XENLAB_TOP=1
  XENLAB_RUN_ID=${XENLAB_RUN_ID:-$(date +%Y%m%d-%H%M%S)-$(basename "$0" .sh)}
  XENLAB_RUN_DIR="$LOG_DIR/$XENLAB_RUN_ID"
  mkdir -p "$XENLAB_RUN_DIR/steps"
  : > "$XENLAB_RUN_DIR/run.log"; : > "$XENLAB_RUN_DIR/errors.log"
  ln -sfn "$XENLAB_RUN_ID" "$LOG_DIR/latest"
  export XENLAB_RUN_ID XENLAB_RUN_DIR
  RUN_START_US=$(now_us); RUN_START_HUMAN=$(now_human)
  local stages='' s
  for s in "$@"; do stages+="${stages:+,}{\"id\":$(_json_str "${s%%|*}"),\"title\":$(_json_str "${s#*|}")}"; done
  emit run_start "run=$XENLAB_RUN_ID" "title=$title" "#pid=$$" "cmd=$0"
  emit plan "#stages=[$stages]"
}
run_end() { # run_end <rc>
  [[ "${XENLAB_TOP:-0}" == 1 ]] || return 0
  local rc=$1 st=ok
  (( rc == 0 )) || st=failed
  (( rc == 130 || rc == 143 )) && st=aborted
  emit run_end "status=$st" "#rc=$rc" "#dur=$(( $(now_us) - RUN_START_US ))"
}

# ---- stages & steps ---------------------------------------------------------------
STEP_TITLES=() STEP_STATUS=() STEP_DUR=()
_XL_CHILD='' _XL_RC=0 _XL_INTERRUPTED=0 _XL_IN_STEP=0

stage_begin() { # stage_begin <stage title> <step title>...
  STAGE_TITLE=$1; shift
  STAGE_ID=${STAGE_ID:-$(basename "$0" .sh)}
  STAGE_PLANNED=("$@"); STAGE_TOTAL=$#; STAGE_IDX=0
  run_begin "$STAGE_TITLE" "$STAGE_ID|$STAGE_TITLE"
  STAGE_START_US=$(now_us); STAGE_START_HUMAN=$(now_human)
  mkdir -p "$XENLAB_RUN_DIR/steps/$STAGE_ID"
  emit stage_start "stage=$STAGE_ID" "title=$STAGE_TITLE" "#steps=$(_json_arr "$@")"
  trap '_xl_on_exit' EXIT
  trap '_xl_on_signal INT' INT
  trap '_xl_on_signal TERM' TERM
  trap '_xl_on_err $? $LINENO "$BASH_COMMAND"' ERR
  _out ""
  _rule '━' "$C_MAG" "embedded-learning-lab · $STAGE_TITLE"
  _out "  ${C_DIM}stage  ${C_RST} $STAGE_ID   ${C_DIM}steps${C_RST} $STAGE_TOTAL"
  _out "  ${C_DIM}started${C_RST} $STAGE_START_HUMAN"
  _out "  ${C_DIM}logs   ${C_RST} ${XENLAB_RUN_DIR#"$XENLAB_ROOT"/}/"
  _out ""
}

_slug() { local s=${1,,}; s=${s//[^a-z0-9]/-}; s=$(sed -E 's/-+/-/g; s/^-|-$//g' <<<"$s"); echo "${s:0:40}"; }

step() { # step <title> <command|function> [args...]
  local title=$1; shift
  (( STAGE_IDX += 1 ))
  local idx=$STAGE_IDX n
  printf -v n '%02d' "$idx"
  local rel="steps/$STAGE_ID/$n-$(_slug "$title").log"
  local log="$XENLAB_RUN_DIR/$rel" tag="${C_DIM}[$idx/$STAGE_TOTAL]${C_RST}"
  {
    echo "### step    : $title"
    echo "### stage   : $STAGE_ID"
    echo "### command : $*"
    echo "### started : $(now_human)"
    echo "###"
  } > "$log"
  emit step_start "stage=$STAGE_ID" "#step=$idx" "title=$title" "log=$rel"
  local t0; t0=$(now_us)
  (( XL_TTY )) || _out "$(_ts) $tag ${C_CYN}▶${C_RST} $title"

  # NOTE: no `|| rc=$?` here — that would disable `set -e` inside the step body.
  _xl_run_child "$log" "$tag" "$title" "$t0" "$@"
  local rc=$_XL_RC
  local dur=$(( $(now_us) - t0 )) st
  case $rc in
    0)        st=ok ;;
    "$XL_SKIP") st=skipped; rc=0 ;;
    *)        st=failed ;;
  esac
  (( _XL_INTERRUPTED )) && st=aborted
  { echo "###"; echo "### finished: $(now_human)  status=$st rc=$rc duration=$(fmt_dur "$dur")"; } >> "$log"
  emit step_end "stage=$STAGE_ID" "#step=$idx" "status=$st" "#rc=$rc" "#dur=$dur"
  STEP_TITLES+=("$title") STEP_STATUS+=("$st") STEP_DUR+=("$dur")

  local d="${C_GRY}$(fmt_dur "$dur")${C_RST}"
  case $st in
    ok)      _out "$(_ts) $tag ${C_GRN}✔${C_RST} $title  $d" ;;
    skipped) _out "$(_ts) $tag ${C_YEL}↷${C_RST} $title ${C_DIM}(up to date)${C_RST}  $d" ;;
    aborted) _out "$(_ts) $tag ${C_YEL}■${C_RST} $title ${C_YEL}(aborted)${C_RST}  $d"; exit 130 ;;
    failed)  _out "$(_ts) $tag ${C_RED}${C_BOLD}✘ $title${C_RST} ${C_RED}(exit $rc)${C_RST}  $d"
             _xl_report_failure "$title" "$rc" "$log"
             exit "$rc" ;;
  esac
}

# Run the step body in its own process group (so Ctrl-C / abort can kill the
# whole tree), all output -> step log. On a terminal show a live spinner with
# elapsed time and the newest log line.
_xl_run_child() {
  local log=$1 tag=$2 title=$3 t0=$4; shift 4
  set -m
  ( trap - INT TERM EXIT; _XL_IN_STEP=1; "$@" ) >> "$log" 2>&1 < /dev/null &
  _XL_CHILD=$!
  set +m
  if (( XL_TTY )); then
    local frames='⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏' i=0 last cols
    while kill -0 "$_XL_CHILD" 2>/dev/null; do
      cols=$(tput cols 2>/dev/null || echo 100)
      last=$(tail -n 1 "$log" 2>/dev/null | tr -d '\r' | _strip_ansi | tr -s '\t' ' ')
      last=${last:0:$(( cols - ${#title} - 30 > 10 ? cols - ${#title} - 30 : 10 ))}
      printf '\r\e[K%s %s %s%s %s %s%s%s  %s%s%s' "$(_ts)" "$tag" "$C_CYN" "${frames:i++%10:1}" "$title" \
        "$C_GRY" "$(fmt_dur $(( $(now_us) - t0 )))" "$C_RST" "$C_DIM" "$last" "$C_RST"
      sleep 0.2 || true     # Ctrl-C hits sleep first; the INT trap then kills the step
    done
    printf '\r\e[K'
  fi
  _XL_RC=0
  wait "$_XL_CHILD" || _XL_RC=$?
  _XL_CHILD=''
}

_xl_error_lines() { # print "lineno: text" of suspicious lines (max $2)
  grep -niE "$XL_ERR_RE" "$1" 2>/dev/null | grep -viE -- "$XL_ERR_EXCL_RE" | grep -v '^[0-9]*:###' | tail -n "${2:-15}" || true
}

_xl_report_failure() {
  local title=$1 rc=$2 log=$3 errs tailtxt
  errs=$(_xl_error_lines "$log" 15)
  tailtxt=$(tail -n 20 "$log" | _strip_ansi)
  _out ""
  _out "${C_RED}${C_BOLD}┏━ Step failed: $title (exit $rc)${C_RST}"
  _out "${C_RED}┃${C_RST}  log: ${log#"$XENLAB_ROOT"/}"
  if [[ -n $errs ]]; then
    _out "${C_RED}┣━ error lines${C_RST}"
    while IFS= read -r l; do _out "${C_RED}┃${C_RST}  ${C_YEL}$l${C_RST}"; done <<<"$errs"
  fi
  _out "${C_RED}┣━ last 20 lines${C_RST}"
  while IFS= read -r l; do _out "${C_RED}┃${C_RST}  ${C_DIM}$l${C_RST}"; done <<<"$tailtxt"
  _out "${C_RED}┗━${C_RST} tip: ${C_BOLD}make watch${C_RST} and press ${C_BOLD}e${C_RST} to jump to the errors"
  {
    echo "================================================================================"
    echo "[$(now_human)] stage=$STAGE_ID step=\"$title\" rc=$rc"
    echo "log: $log"
    [[ -n $errs ]] && { echo "--- error lines ---"; echo "$errs"; }
    echo "--- last 20 lines ---"; echo "$tailtxt"
  } >> "$XENLAB_RUN_DIR/errors.log"
}

_xl_on_err() { # failures outside a step body (inside a step the step runner reports)
  local rc=$1 line=$2 cmd=$3
  if [[ "${_XL_IN_STEP:-0}" == 1 ]]; then
    printf '✘ command failed (exit %s) at %s:%s: %s\n' "$rc" "${BASH_SOURCE[1]:-?}" "$line" "$cmd" >&2
  else
    error "command failed (exit $rc) at ${BASH_SOURCE[1]:-$0}:$line: $cmd"
  fi
}

_xl_on_signal() {
  _XL_INTERRUPTED=1
  [[ -n $_XL_CHILD ]] && kill -TERM -- "-$_XL_CHILD" 2>/dev/null
  if [[ -z $_XL_CHILD ]]; then
    warn "interrupted ($1)"; exit 130
  fi
}

_xl_on_exit() {
  local rc=$?
  trap - ERR
  # never leave a step's process tree behind
  [[ -n $_XL_CHILD ]] && kill -TERM -- "-$_XL_CHILD" 2>/dev/null
  (( _XL_INTERRUPTED )) && rc=130
  local dur=$(( $(now_us) - STAGE_START_US )) st=ok i icon c
  (( rc == 0 )) || st=failed
  (( rc == 130 || rc == 143 )) && st=aborted
  emit stage_end "stage=$STAGE_ID" "status=$st" "#rc=$rc" "#dur=$dur"
  _out ""
  _rule '─' "$C_BLU" "Summary · $STAGE_TITLE"
  for i in "${!STEP_TITLES[@]}"; do
    case ${STEP_STATUS[i]} in
      ok) icon="${C_GRN}✔" ;; skipped) icon="${C_YEL}↷" ;; failed) icon="${C_RED}✘" ;; *) icon="${C_YEL}■" ;;
    esac
    printf -v c '  %s%s  %-52s %10s' "$icon" "$C_RST" "${STEP_TITLES[i]}" "$(fmt_dur "${STEP_DUR[i]}")"
    _out "$c"
  done
  for (( i = ${#STEP_TITLES[@]}; i < STAGE_TOTAL; i++ )); do
    _out "  ${C_GRY}○  ${STAGE_PLANNED[i]}  (not run)${C_RST}"
  done
  _out "  ${C_DIM}started ${C_RST} $STAGE_START_HUMAN"
  _out "  ${C_DIM}finished${C_RST} $(now_human)"
  _out "  ${C_DIM}duration${C_RST} ${C_BOLD}$(fmt_dur "$dur")${C_RST}"
  case $st in
    ok)      _out "  ${C_DIM}status  ${C_RST} ${C_GRN}${C_BOLD}SUCCESS${C_RST}" ;;
    aborted) _out "  ${C_DIM}status  ${C_RST} ${C_YEL}${C_BOLD}ABORTED${C_RST}" ;;
    *)       _out "  ${C_DIM}status  ${C_RST} ${C_RED}${C_BOLD}FAILED (exit $rc)${C_RST}  → ${XENLAB_RUN_DIR#"$XENLAB_ROOT"/}/errors.log" ;;
  esac
  _out ""
  run_end "$rc"
  exit "$rc"
}

# ---- small utilities used by several scripts ---------------------------------------
need_cmd() { local c m=(); for c; do command -v "$c" >/dev/null 2>&1 || m+=("$c"); done
  (( ${#m[@]} == 0 )) || { echo "missing host commands: ${m[*]}  (run: make deps)" >&2; return 1; }; }
# download <url> <dest>   (atomic, resumable, cached)
download() {
  local url=$1 dest=$2
  if [[ -s $dest ]]; then echo "cached: $dest"; return 0; fi
  mkdir -p "$(dirname "$dest")"
  echo "GET $url"
  curl -fL --retry 3 --retry-delay 2 -C - --no-progress-meter -o "$dest.part" "$url"
  mv "$dest.part" "$dest"
  echo "saved $(du -h "$dest" | cut -f1) -> $dest"
}

# ---- emulated machine (shared by 50-gen-boot.sh and run-qemu.sh) -------------------
# The device tree handed to Xen is dumped from QEMU with exactly these settings,
# so the run must use the same ones (checked with the stamp file).
qemu_base_args() {
  QEMU_BASE=(-machine "$QEMU_MACHINE" -cpu "$QEMU_CPU" -smp "$QEMU_SMP" -m "${QEMU_MEM_MB}M")
}
machine_stamp() { echo "machine=$QEMU_MACHINE cpu=$QEMU_CPU smp=$QEMU_SMP mem=${QEMU_MEM_MB}M"; }
SD_IMG="$OUT_DIR/sd.img"
SD_FAT="$SD_IMG@@1M"           # mtools address of the FAT partition (starts at 1 MiB)
