#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Based on bloodborne-native/bloodborne-runtime (GPL-2.0-or-later).
# iPad changes on 2026-12-31, GPL-3.0-or-later.
# Build the iPad Metal backend as a static library.
set -euo pipefail
cd "$(dirname "$0")/../.."
export DEVELOPER_DIR=${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}
prefix=$PWD/deps/ios-arm64
export PKG_CONFIG_LIBDIR=$prefix/lib/pkgconfig PKG_CONFIG_SYSROOT_DIR=
variant=${BB_MINI_CORE:-ios}
case "$variant" in
 ios) flags=() ;;
 ios-a20) flags=()
   for lang in C CXX OBJC OBJCXX; do
      flags+=("-DCMAKE_${lang}_FLAGS_RELWITHDEBINFO=-O3 -mcpu=apple-a20 -gline-tables-only -DNDEBUG")
   done ;;
 *) echo Invalid variant; exit 2 ;;
esac
cmake -S gpu -B out/$variant/gpu ${flags[@]+"${flags[@]}"} -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_SYSTEM_NAME=iOS \
    -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
    -DCMAKE_PREFIX_PATH="$prefix" -DCMAKE_FIND_ROOT_PATH="$prefix" -DBB_LTO=OFF -DBB_NET=OFF \
    -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER
ninja -j "${BB_MINI_JOBS:-3}" -C out/$variant/gpu bbgpu > out/$variant/gpu-build.log 2>&1 ||
    { grep -m 5 -B 3 -A 6 'error:' out/$variant/gpu-build.log >&2; echo "GPU library failed (out/$variant/gpu-build.log)" >&2; exit 1; }
echo out/$variant/gpu/libbbgpu.a
