#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Based on bloodborne-native/bloodborne-runtime (GPL-2.0-or-later).
# iPad changes on 2026-12-31, GPL-3.0-or-later.
# Build the iPad runtime and the ARM64 host-call adapters.
set -eo pipefail
cd "$(dirname "$0")/../.."
export DEVELOPER_DIR=${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}
variant=${BB_MINI_CORE:-ios}
case "$variant" in
 # Tune for the owner's device, keeping the same baseline arm64 ISA.
 ios) cc=(xcrun -sdk iphoneos clang -target arm64-apple-ios18.0); optim=(-O3 -gline-tables-only -flto=thin)
   if [[ "$BB_TUNE_A20" == 1 ]]; then optim+=(-mtune=apple-a20); fi ;;
 ios-a20) cc=(xcrun -sdk iphoneos clang -target arm64-apple-ios26.0 -mcpu=apple-a20); optim=(-O3 -gline-tables-only) ;;
 *) echo Invalid variant; exit 2 ;;
esac
deps=deps/ios-arm64
obj=out/$variant/core
rm -rf "$obj" && mkdir -p "$obj"
compile() { # compile SOURCE FLAGS...: one object in $obj
    local source=$1; shift
    "${cc[@]}" "$@" -c "$source" -o "$obj/$(basename "$source").o"
}
stub=(); [[ ${BB_IOS_GPU:-1} == 0 ]] && stub=(ios/bbgpu_stub.c)
for source in src/probe.c src/runtime*.c src/platform.c src/vulkan_smoke.c "${stub[@]}"; do
    compile "$source" -std=c11 "${optim[@]}" -Wall -Wextra -Werror -Wno-unknown-warning-option \
        -Wno-unused-but-set-global -pthread -Dmain=bb_probe_main -DBB_MINI_HOST=1 -I"$deps/include" -I. -Isrc -Ibbcpu/src -Irecomp/src
done
python3 scripts/ios/mini-host.py bbcpu/src/cpu/interp.c "$obj/interp.c"
python3 scripts/ios/mini-effects.py bbcpu/src/cpu/recomp.c "$obj/recomp.c"
for source in bbcpu/src/cpu/*.c bbcpu/src/cpu/hostcall.S scripts/ios/mini-host.S; do
    if [[ "$source" == bbcpu/src/cpu/interp.c ]]; then source="$obj/interp.c"; fi
    if [[ "$source" == bbcpu/src/cpu/recomp.c ]]; then source="$obj/recomp.c"; fi
    compile "$source" -Iscripts/ios -Ibbcpu/src/cpu -std=gnu11 "${optim[@]}" -Wall -Wextra -Werror -Wno-unused-parameter -I"$deps/include"
done
for source in third_party/LibAtrac9/C/src/*.c; do compile "$source" -std=c99 "${optim[@]}" -w; done
rm -f out/$variant/libbbios.a
libtool -static -o out/$variant/libbbios.a "$obj"/*.o "$deps/lib/libZydis.a" "$deps/lib/libZycore.a"
echo out/$variant/libbbios.a
