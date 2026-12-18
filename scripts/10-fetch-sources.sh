#!/usr/bin/env bash
# =============================================================================
#  10-fetch-sources.sh: download and verify all sources (cached in work/)
#    Xen hypervisor (git tag), Linux LTS (tarball + sha256), ImageBuilder (git
#    commit), Alpine aarch64 minirootfs (+ sha256) and the static apk tool.
# =============================================================================
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

LINUX_TAR="$DL_DIR/linux-$LINUX_VERSION.tar.xz"
ALPINE_TAR="$DL_DIR/alpine-minirootfs-$ALPINE_VERSION-aarch64.tar.gz"
ALPINE_REL="$ALPINE_MIRROR/$ALPINE_BRANCH/releases/aarch64"

fetch_xen() {
  local d="$SRC_DIR/xen"
  if [[ -d $d/.git ]] && [[ $(git -C "$d" describe --tags --exact-match 2>/dev/null) == "$XEN_GIT_REF" ]]; then
    echo "xen already at $XEN_GIT_REF"; return "$XL_SKIP"
  fi
  rm -rf "$d"; mkdir -p "$SRC_DIR"
  git clone --depth 1 --branch "$XEN_GIT_REF" "$XEN_GIT_URL" "$d"
  git -C "$d" log -1 --format='%H %s'
}

fetch_imagebuilder() {
  local d="$SRC_DIR/imagebuilder"
  if [[ -d $d/.git ]] && [[ $(git -C "$d" rev-parse HEAD) == "$IMAGEBUILDER_REF" ]]; then
    echo "imagebuilder already at $IMAGEBUILDER_REF"; return "$XL_SKIP"
  fi
  rm -rf "$d"
  git clone "$IMAGEBUILDER_GIT_URL" "$d"
  git -C "$d" -c advice.detachedHead=false checkout "$IMAGEBUILDER_REF"
  git -C "$d" log -1 --format='%H %s'
}

fetch_linux() {
  download "$LINUX_MIRROR/linux-$LINUX_VERSION.tar.xz" "$LINUX_TAR"
  rm -f "$DL_DIR/linux-sha256sums.asc"
  download "$LINUX_MIRROR/sha256sums.asc" "$DL_DIR/linux-sha256sums.asc"
}

verify_linux() {
  local want have
  want=$(awk -v f="linux-$LINUX_VERSION.tar.xz" '$2 == f {print $1}' "$DL_DIR/linux-sha256sums.asc")
  [[ -n $want ]] || { echo "linux-$LINUX_VERSION.tar.xz not listed in sha256sums.asc"; return 1; }
  have=$(sha256sum "$LINUX_TAR" | cut -d' ' -f1)
  echo "expected $want"; echo "actual   $have"
  if [[ $want != "$have" ]]; then rm -f "$LINUX_TAR"; echo "checksum mismatch. Deleted the file, re-run to download it again"; return 1; fi
  echo "OK"
}

extract_linux() {
  local d="$SRC_DIR/linux-$LINUX_VERSION"
  [[ -f $d/.xenlab-extracted ]] && { echo "already extracted: $d"; return "$XL_SKIP"; }
  rm -rf "$d"; mkdir -p "$SRC_DIR"
  tar -xf "$LINUX_TAR" -C "$SRC_DIR"
  touch "$d/.xenlab-extracted"
  echo "extracted to $d ($(du -sh "$d" | cut -f1))"
}

fetch_alpine() {
  download "$ALPINE_REL/alpine-minirootfs-$ALPINE_VERSION-aarch64.tar.gz" "$ALPINE_TAR"
  rm -f "$ALPINE_TAR.sha256"
  download "$ALPINE_REL/alpine-minirootfs-$ALPINE_VERSION-aarch64.tar.gz.sha256" "$ALPINE_TAR.sha256"
}

verify_alpine() {
  local want have
  want=$(cut -d' ' -f1 "$ALPINE_TAR.sha256"); have=$(sha256sum "$ALPINE_TAR" | cut -d' ' -f1)
  echo "expected $want"; echo "actual   $have"
  if [[ $want != "$have" ]]; then rm -f "$ALPINE_TAR"; echo "checksum mismatch. Deleted the file"; return 1; fi
  echo "OK"
}

# apk.static runs on the x86_64 host and installs aarch64 packages into a
# directory. It needs no emulation and no root (we run it under fakeroot later).
fetch_apk_static() {
  local idx="$DL_DIR/APKINDEX-x86_64-main.tar.gz" ver
  rm -f "$idx"
  download "$ALPINE_MIRROR/$ALPINE_BRANCH/main/x86_64/APKINDEX.tar.gz" "$idx"
  ver=$(tar -xzOf "$idx" APKINDEX | awk -v RS= '/(^|\n)P:apk-tools-static\n/' | sed -n 's/^V://p')
  [[ -n $ver ]] || { echo "apk-tools-static not found in index"; return 1; }
  echo "apk-tools-static version: $ver"
  download "$ALPINE_MIRROR/$ALPINE_BRANCH/main/x86_64/apk-tools-static-$ver.apk" "$DL_DIR/apk-tools-static-$ver.apk"
  ln -sfn "apk-tools-static-$ver.apk" "$DL_DIR/apk-tools-static.apk"
}

stage_begin "Fetch sources" \
  "Clone Xen $XEN_VERSION" "Clone ImageBuilder" \
  "Download Linux $LINUX_VERSION" "Verify Linux checksum" "Extract Linux" \
  "Download Alpine $ALPINE_VERSION minirootfs" "Verify Alpine checksum" "Download apk.static"

mkdir -p "$DL_DIR" "$SRC_DIR"
step "Clone Xen $XEN_VERSION"                    fetch_xen
step "Clone ImageBuilder"                        fetch_imagebuilder
step "Download Linux $LINUX_VERSION"             fetch_linux
step "Verify Linux checksum"                     verify_linux
step "Extract Linux"                             extract_linux
step "Download Alpine $ALPINE_VERSION minirootfs" fetch_alpine
step "Verify Alpine checksum"                    verify_alpine
step "Download apk.static"                       fetch_apk_static
