#!/usr/bin/env bash
# =============================================================================
#  30-build-linux.sh — cross-compile one arm64 Linux kernel used for BOTH dom0
#  and the domUs. config = arm64 defconfig + kernel's xen.config + lab fragment
#  result: work/out/Image
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

LX_SRC="$SRC_DIR/linux-$LINUX_VERSION"
LX_OBJ="$BUILD_DIR/linux"
FRAG="$XENLAB_ROOT/config/kernel/xen-lab.config"
LMAKE=(make -C "$LX_SRC" O="$LX_OBJ" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE")

preflight() {
  need_cmd "${CROSS_COMPILE}gcc" make bc flex bison perl
  [[ -f $LX_SRC/Makefile ]] || { echo "Linux source missing at $LX_SRC — run: make fetch"; return 1; }
}

configure() {
  mkdir -p "$LX_OBJ"
  "${LMAKE[@]}" defconfig
  # merge_config.sh: later fragments win; -m = merge only, olddefconfig resolves deps
  (cd "$LX_OBJ" && "$LX_SRC/scripts/kconfig/merge_config.sh" -m -O "$LX_OBJ" \
      "$LX_OBJ/.config" "$LX_SRC/kernel/configs/xen.config" "$FRAG")
  "${LMAKE[@]}" olddefconfig
}

verify_config() {
  local opt want got bad=0
  while read -r opt; do
    want=${opt#*=}; opt=${opt%%=*}
    got=$(grep -E "^$opt=" "$LX_OBJ/.config" | cut -d= -f2- || true)
    if [[ $got == "$want" ]]; then echo "ok   $opt=$got"; else echo "FAILED $opt: want $want, got ${got:-<unset>}"; bad=1; fi
  done < <(grep -E '^CONFIG_[A-Z0-9_]+=y' "$FRAG")
  return $bad
}

compile() { "${LMAKE[@]}" -j"$JOBS" Image; }

install_kernel() {
  mkdir -p "$OUT_DIR"
  cp -v "$LX_OBJ/arch/arm64/boot/Image" "$OUT_DIR/Image"
  cp -v "$LX_OBJ/.config" "$OUT_DIR/linux.config"
  cp -v "$LX_OBJ/System.map" "$OUT_DIR/System.map"
  ls -lh "$OUT_DIR/Image"
}

stage_begin "Build Linux kernel $LINUX_VERSION" \
  "Preflight checks" "Configure (defconfig + xen.config + lab fragment)" \
  "Verify Xen kernel options" "Compile Image" "Install to out/"

step "Preflight checks"                                   preflight
step "Configure (defconfig + xen.config + lab fragment)"  configure
step "Verify Xen kernel options"                          verify_config
step "Compile Image"                                      compile
step "Install to out/"                                    install_kernel
