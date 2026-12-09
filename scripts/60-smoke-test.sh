#!/usr/bin/env bash
# =============================================================================
#  60-smoke-test.sh — boot both scenarios unattended and check they work
#  (tests/smoke_test.py drives the serial console with pexpect)
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

smoke() { NO_COLOR=1 uv run --quiet --project "$XENLAB_ROOT/tui" python -u "$XENLAB_ROOT/tests/smoke_test.py" "$1"; }

stage_begin "Smoke test (boot in QEMU)" \
  "Prepare Python env" "dom0: xl create / console / shutdown a domU" "dom0less: guest started by Xen"

step "Prepare Python env"                          uv sync --quiet --project "$XENLAB_ROOT/tui"
step "dom0: xl create / console / shutdown a domU" smoke dom0
step "dom0less: guest started by Xen"              smoke dom0less
