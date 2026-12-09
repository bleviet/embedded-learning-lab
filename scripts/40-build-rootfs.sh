#!/usr/bin/env bash
# =============================================================================
#  40-build-rootfs.sh — root filesystems, built without root and without
#  emulation: Alpine aarch64 minirootfs + apk.static (x86_64 binary that
#  installs aarch64 packages into a directory).
#    work/out/domu-rootfs.cpio.gz   initramfs for guests (xl and dom0less)
#    work/out/dom0-rootfs.ext4      dom0 root partition (Alpine + Xen tools)
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

RFS="$BUILD_DIR/rootfs"
APK="$BUILD_DIR/apk-static/sbin/apk.static"
ALPINE_TAR="$DL_DIR/alpine-minirootfs-$ALPINE_VERSION-aarch64.tar.gz"
OVL="$XENLAB_ROOT/config/rootfs"

# The trees are built as your normal user. Ownership is set to root:root only
# when packing them (cpio --owner, or one fresh fakeroot session for mkfs).
# Note: fakeroot cannot track apk.static (statically linked, LD_PRELOAD has no
# effect), so it must not span the apk step.

preflight() {
  need_cmd fakeroot cpio gzip mkfs.ext4 tar
  [[ -f $ALPINE_TAR ]] || { echo "missing $ALPINE_TAR — run: make fetch"; return 1; }
  [[ -f $OUT_DIR/Image ]] || { echo "missing $OUT_DIR/Image — run: make linux"; return 1; }
}

prepare_apk() {
  rm -rf "$BUILD_DIR/apk-static"; mkdir -p "$BUILD_DIR/apk-static"
  tar -xzf "$DL_DIR/apk-tools-static.apk" -C "$BUILD_DIR/apk-static" sbin/apk.static 2>&1 \
    | grep -v 'unknown extended header' || true
  "$APK" --version
}

unpack_base() { # unpack_base <dir>
  chmod -R u+w "$1" 2>/dev/null || true
  rm -rf "$1"; mkdir -p "$1"
  tar -xpzf "$ALPINE_TAR" -C "$1"
  echo "unpacked Alpine $ALPINE_VERSION base into $1 ($(du -sh "$1" | cut -f1))"
}

overlay() { # overlay <src> <rootfs>
  cp -rv --no-preserve=ownership "$1/." "$2/"
}

build_domu() {
  unpack_base "$RFS/domu"
  overlay "$OVL/domu" "$RFS/domu"
  mkdir -p "$OUT_DIR"
  (cd "$RFS/domu" && find . -print0 | sort -z | cpio --null -o -H newc --owner 0:0 --quiet) \
    | gzip -9 > "$OUT_DIR/domu-rootfs.cpio.gz"
  ls -lh "$OUT_DIR/domu-rootfs.cpio.gz"
}

dom0_base() { unpack_base "$RFS/dom0"; }

dom0_packages() {
  # --no-scripts: package scripts are aarch64 programs we cannot run here;
  # what they would do is done by config/rootfs/dom0 instead.
  # shellcheck disable=SC2086
  "$APK" --root "$RFS/dom0" --arch aarch64 --no-scripts --no-cache --no-interactive \
    --no-progress -U add xen $DOM0_EXTRA_PKGS
  # the toolstack must match the hypervisor release (see config/lab.env)
  local v
  v=$(awk -v RS= '/(^|\n)P:xen\n/' "$RFS/dom0/lib/apk/db/installed" | sed -n 's/^V://p')
  echo "Alpine xen package: $v   hypervisor: $XEN_VERSION"
  [[ ${v%-r*} == "$XEN_VERSION" ]] || { echo "version mismatch: set XEN_VERSION=${v%-r*} or pin another Alpine release"; return 1; }
  echo "--- xen tools:"; ls "$RFS/dom0/usr/sbin" | grep -E '^(xen|xl)' | tr '\n' ' '; echo
}

dom0_overlay() {
  local r="$RFS/dom0"
  overlay "$OVL/dom0" "$r"
  mkdir -p "$r/root/guests"
  cp -v "$OUT_DIR/Image" "$OUT_DIR/domu-rootfs.cpio.gz" "$r/root/guests/"
  grep -qx hvc0 "$r/etc/securetty" 2>/dev/null || echo hvc0 >> "$r/etc/securetty"
  printf '/dev/vda2\t/\text4\trw,relatime\t0 1\n' > "$r/etc/fstab"
}

dom0_image() {
  rm -f "$OUT_DIR/dom0-rootfs.ext4"
  # a fresh fakeroot session: everything root-owned inside the image
  fakeroot -- bash -euo pipefail -c '
    chown -hR 0:0 "$1"
    mkfs.ext4 -q -F -L dom0root -d "$1" "$2" "$3"' _ "$RFS/dom0" "$OUT_DIR/dom0-rootfs.ext4" "${SD_ROOT_MB}M"
  echo "rootfs content: $(du -sh "$RFS/dom0" | cut -f1)   image: $(du -h --apparent-size "$OUT_DIR/dom0-rootfs.ext4" | cut -f1) (sparse)"
}

stage_begin "Build root filesystems" \
  "Preflight checks" "Extract apk.static" "Build domU initramfs" \
  "Unpack Alpine base for dom0" "Install Xen $XEN_VERSION toolstack (apk)" \
  "Install lab overlay + guest images" "Create dom0 ext4 image"

step "Preflight checks"                         preflight
step "Extract apk.static"                       prepare_apk
step "Build domU initramfs"                     build_domu
step "Unpack Alpine base for dom0"              dom0_base
step "Install Xen $XEN_VERSION toolstack (apk)" dom0_packages
step "Install lab overlay + guest images"       dom0_overlay
step "Create dom0 ext4 image"                   dom0_image
