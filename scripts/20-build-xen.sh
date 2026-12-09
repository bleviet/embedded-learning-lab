#!/usr/bin/env bash
# =============================================================================
#  20-build-xen.sh — cross-compile the Xen hypervisor for arm64
#    out-of-tree build in work/build/xen, result: work/out/xen
#    config = arm64 defconfig + config/xen/xen-lab.config
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

XEN_SRC="$SRC_DIR/xen/xen"
XEN_OBJ="$BUILD_DIR/xen"
FRAG="$XENLAB_ROOT/config/xen/xen-lab.config"
XMAKE=(make -C "$XEN_SRC" O="$XEN_OBJ" XEN_TARGET_ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE")

preflight() {
  need_cmd "${CROSS_COMPILE}gcc" make python3 flex bison
  [[ -d $XEN_SRC ]] || { echo "Xen source missing at $XEN_SRC — run: make fetch"; return 1; }
  "${CROSS_COMPILE}gcc" --version | head -1
}

configure() {
  mkdir -p "$XEN_OBJ"
  "${XMAKE[@]}" defconfig
  echo "--- merging $FRAG"
  grep -E '^(CONFIG_|# CONFIG_)' "$FRAG" | tee -a "$XEN_OBJ/.config"
  "${XMAKE[@]}" olddefconfig
  echo "--- resulting options from the fragment:"
  local opt
  for opt in $(grep -oE '^CONFIG_[A-Z0-9_]+' "$FRAG"); do grep -E "^$opt=|# $opt is not set" "$XEN_OBJ/.config" || echo "$opt: (not available)"; done
}

# Xen renders its boot banner with `figlet` if one is installed. Some distros
# ship TOIlet's figlet, which cannot read Xen's font and breaks the build, so
# put a wrapper first in PATH that falls back to plain text.
figlet_shim() {
  local d="$BUILD_DIR/host-shims" real
  real=$(command -v figlet || true)
  mkdir -p "$d"
  cat > "$d/figlet" <<SHIM
#!/bin/sh
in=\$(cat)
if [ -n "$real" ] && printf '%s\\n' "\$in" | "$real" "\$@" 2>/dev/null; then exit 0; fi
printf '%s\\n' "\$in"
SHIM
  chmod +x "$d/figlet"
  echo "$d"
}

compile() {
  local shims; shims=$(figlet_shim)
  PATH="$shims:$PATH" "${XMAKE[@]}" -j"$JOBS"
}

install_xen() {
  mkdir -p "$OUT_DIR"
  cp -v "$XEN_OBJ/xen" "$OUT_DIR/xen"
  cp -v "$XEN_OBJ/xen-syms" "$OUT_DIR/xen-syms"
  cp -v "$XEN_OBJ/.config" "$OUT_DIR/xen.config"
  file "$OUT_DIR/xen" 2>/dev/null || true
  ls -lh "$OUT_DIR/xen"
}

stage_begin "Build Xen hypervisor $XEN_VERSION" \
  "Preflight checks" "Configure (defconfig + lab fragment)" "Compile hypervisor" "Install to out/"

step "Preflight checks"                       preflight
step "Configure (defconfig + lab fragment)"   configure
step "Compile hypervisor"                     compile
step "Install to out/"                        install_xen
