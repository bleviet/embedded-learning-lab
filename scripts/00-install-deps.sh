#!/usr/bin/env bash
# =============================================================================
#  00-install-deps.sh — install the host packages (Ubuntu/Debian, needs sudo)
#  Run it in your own terminal, because sudo will ask for your password:
#     make deps
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

APT_PKGS=(
  qemu-system-arm          # qemu-system-aarch64: the emulated Arm64 board
  u-boot-qemu              # prebuilt U-Boot for the QEMU "virt" board
  u-boot-tools             # mkimage: turns ImageBuilder's script into boot.scr
  gcc-aarch64-linux-gnu    # cross compiler for Xen and Linux
  binutils-aarch64-linux-gnu
  build-essential bison flex bc libssl-dev libelf-dev python3
  device-tree-compiler     # dtc: inspect/modify device trees
  mtools dosfstools        # build the FAT boot partition without root
  e2fsprogs fakeroot fdisk # build the ext4 root partition without root
  cpio xz-utils gzip curl git ca-certificates
)

missing_pkgs() {
  local p
  for p in "${APT_PKGS[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done
}

check_pkgs() {
  local m; m=$(missing_pkgs)
  if [[ -z $m ]]; then echo "all ${#APT_PKGS[@]} packages already installed"; return "$XL_SKIP"; fi
  echo "missing packages:"; echo "$m" | sed 's/^/  - /'
}

apt_install() {
  local m; mapfile -t m < <(missing_pkgs)
  (( ${#m[@]} )) || { echo "nothing to install"; return "$XL_SKIP"; }
  sudo -n apt-get update
  sudo -n DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${m[@]}"
}

check_uv() {
  if command -v uv >/dev/null; then uv --version; return 0; fi
  echo "uv not found — install it (no root needed):"
  echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
  return 1
}

tui_env() { # Python env for the TUI and the smoke test (no root needed)
  uv sync --project "$XENLAB_ROOT/tui"
}

verify_host() {
  need_cmd "$QEMU_BIN" "${CROSS_COMPILE}gcc" mkimage dtc mcopy mkfs.vfat mkfs.ext4 fakeroot sfdisk
  "$QEMU_BIN" --version | head -1
  "${CROSS_COMPILE}gcc" --version | head -1
  [[ -f $UBOOT_BIN ]] || { echo "U-Boot not found at $UBOOT_BIN"; return 1; }
  echo "U-Boot: $UBOOT_BIN"
  echo "QEMU machines of interest:"
  "$QEMU_BIN" -machine help | grep -Ei '^(virt |xlnx|amd)' | sed 's/^/  /'
}

stage_begin "Install host dependencies" \
  "Check host packages" "Install missing packages (apt)" "Check uv" \
  "Create Python env for the TUI" "Verify host tools"

step "Check host packages" check_pkgs
if [[ -n $(missing_pkgs) ]]; then
  info "sudo needs your password (asked once, in the foreground):"
  sudo -v || die "sudo authentication failed"
fi
step "Install missing packages (apt)" apt_install
step "Check uv" check_uv
step "Create Python env for the TUI" tui_env
step "Verify host tools" verify_host
