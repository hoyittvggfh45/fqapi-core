#!/usr/bin/env bash
# 编 Android 三 ABI 核心（arm64 / armv7 / x86_64），产物落到 core/。
#
# 用法：
#   ./scripts/build-core.sh 2026.12.21 "这版改了什么"
#   ANDROID_NDK_HOME=/path/to/ndk ./scripts/build-core.sh 2026.12.21
#
# 需要：rustup 装好 aarch64-linux-android / armv7-linux-androideabi /
# x86_64-linux-android 三个 target；NDK 用 r28（28.2 已验证）。
set -euo pipefail

VERSION="${1:-}"
if [ -z "$VERSION" ]; then
  echo "用法: ./scripts/build-core.sh <版本号>  例：./scripts/build-core.sh 2026.12.21" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NDK="${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}"
if [ -z "$NDK" ] || [ ! -d "$NDK" ]; then
  echo "错误：没找到 NDK。设 ANDROID_NDK_HOME 指过去再跑。" >&2
  exit 2
fi

HOST_TAG="linux-x86_64"
if [ "$(uname -s)" = "Darwin" ]; then
  HOST_TAG="darwin-x86_64"
fi
TOOLCHAIN="$NDK/toolchains/llvm/prebuilt/$HOST_TAG"
if [ ! -d "$TOOLCHAIN" ]; then
  echo "错误：NDK toolchain 不在 $TOOLCHAIN" >&2
  exit 2
fi

export PATH="$TOOLCHAIN/bin:$PATH"
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$TOOLCHAIN/bin/aarch64-linux-android26-clang"
export CARGO_TARGET_ARMV7_LINUX_ANDROIDEABI_LINKER="$TOOLCHAIN/bin/armv7a-linux-androideabi26-clang"
export CARGO_TARGET_X86_64_LINUX_ANDROID_LINKER="$TOOLCHAIN/bin/x86_64-linux-android26-clang"

mkdir -p "$ROOT/core"

build_one() {
  local target="$1" arch="$2"
  echo "==> $target"
  ( cd "$ROOT/rust" && cargo build --locked --release --target "$target" )
  local built="$ROOT/rust/target/$target/release/libfqapi_core.so"
  if [ ! -f "$built" ]; then
    echo "错误：没编出 $built" >&2
    exit 1
  fi
  local out="$ROOT/core/fqapi_core-$VERSION-android-$arch.so"
  cp "$built" "$out"
  echo "    → ${out#$ROOT/}  ($(du -h "$out" | cut -f1))"
}

build_one aarch64-linux-android arm64
build_one armv7-linux-androideabi armv7
build_one x86_64-linux-android x86_64

echo
echo "==> 校验产物"
python3 "$ROOT/scripts/verify-core.py"

echo
echo "==> 写进 manifest.json（版本 $VERSION）"
NOTES="${2:-}"
if [ -n "$NOTES" ]; then
  python3 "$ROOT/scripts/make-manifest.py" "$VERSION" --notes "$NOTES"
else
  python3 "$ROOT/scripts/make-manifest.py" "$VERSION"
fi
echo
echo "完成。把 core/ 和 manifest.json 一起提交，市场就能看到 v$VERSION。"
