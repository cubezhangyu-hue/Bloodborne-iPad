# SPDX-License-Identifier: GPL-3.0-or-later
"""Build locally verified 504p variants from the owner's prepared 1.09 inputs.

Run after tune-game.py ios --lod. Generated code, patch data, profiles
and linked modules stay in the local build tree. No device access.
"""
from pathlib import Path
from collections import defaultdict
import argparse
import bisect
import hashlib
import json
import os
import re
import struct
import subprocess as sp
import sys
import tempfile

from lodvariants import clone_image

ROOT = Path(__file__).resolve().parents[1]
RT = ROOT / "bloodborne-ios/runtime"
NEXT = ROOT / "bloodborne-next/runtime"
GAME = Path(os.environ["BB_GAME_PATH"])
BUILD = ROOT / "private/build-ios"
CPU, REPO = RT / "bbcpu", RT / "recomp"
BASE = BUILD / "variant-ios"
OLD = RT / "out/ios-lod"
DEST = RT / "out/ios-504"
CC = ["xcrun", "--sdk", "iphoneos", "clang", "-target", "arm64-apple-ios26.0"]
FLAGS = ["-O2", "-ffp-contract=off", "-fno-strict-aliasing", "-fvisibility=hidden",
         "-std=gnu11", "-I", CPU / "src", "-I", REPO / "deps/include", "-I", ROOT / "mini"]
BRANCH_FN = 0x7cc9a0
SCENE_SHA = "a9d93c4ef2d73b60bf488cd312e370e2a0025946d4c7d72bb92aa1ae95dc0735"
WIDE_SHA = "e6859ef199d51c5bb41bdae083ee1a13747c544f4f6bbf02f355035657d698b8"


def sha(f):
    with f.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def entries(f):
    pattern = r"(^    \{0x([0-9a-f]+), (\d+), 0x[0-9a-f]+ull, .+?\},)$"
    data = re.findall(pattern, f.read_text(), re.M)
    table = {int(k, 16): (int(size), full) for full, k, size in data}
    assert len(data) == len(table) and list(table) == sorted(table)
    return table


def locate(elf, address, size, execute=False):
    elf.seek(0)
    assert elf.read(6) == b"\x7fELF\x02\x01"
    elf.seek(32)
    first, = struct.unpack("<Q", elf.read(8))
    elf.seek(54)
    width, count = struct.unpack("<HH", elf.read(4))
    for i in range(count):
        elf.seek(first + i * width)
        typ, flags, offset, va, _, length, _, _ = struct.unpack("<IIQQQQQQ", elf.read(56))
        if typ == 1 and va <= address and address + size <= va + length:
            assert not execute or flags & 1
            elf.seek(offset + address - va)
            return
    raise ValueError("Missing expected image segment")


def generate(tool, image, out, keys):
    env = {**os.environ, "BB_JIT": "0",
           "BB_RECOMP_ANNOTATIONS": str(REPO / "annotations/functions.tsv")}
    sp.run([tool, image, BUILD / "scan/functions.tsv", out, *map(hex, sorted(keys))],
           env=env, check=True)


def prepare_scene(tmp, original):
    src = NEXT / "src"
    tool, blob = tmp / "apply", tmp / "draw.bin"
    sp.run(["xcrun", "clang", "-O2", "-dead_strip", "-I", src, src / "runtime_patches.c",
            src / "runtime_prepare.c", ROOT / "mini/scene-504.c", "-o", tool], check=True)
    sp.run([tool, GAME, NEXT / "patches/Bloodborne.xml", "772x504", blob], check=True)
    assert sha(blob) == SCENE_SHA
    raw = blob.read_bytes()
    magic, base, count = struct.unpack_from("<8sQQ", raw)
    assert (magic, base, count) == (b"BBPATCH2", 0x400000, 70)
    cursor = 24
    keys = list(original)
    writes = defaultdict(list)
    for _ in range(count):
        pos, n = struct.unpack_from("<QQ", raw, cursor)
        cursor += 16
        payload = raw[cursor:cursor+n]
        cursor += n
        assert len(payload) == n and n > 0
        j = bisect.bisect_right(keys, pos) - 1
        if j >= 0 and pos < keys[j] + original[keys[j]][0]:
            assert pos + n <= keys[j] + original[keys[j]][0]
            writes[keys[j]].append((pos, payload))
    assert cursor == len(raw) and len(writes) == 15 and sum(map(len, writes.values())) == 68
    image = tmp / "scene.elf"
    clone_image(BUILD / "image.elf", image)
    with image.open("r+b") as out:
        for subset in writes.values():
            for pos, data in subset:
                locate(out, pos, len(data), execute=True)
                out.write(data)
    generate(REPO / "out/recomp/bbrecomp", image, tmp / "entry.c", writes)
    return writes


def scene_table(tmp, text, original, positions, objects):
    writes = prepare_scene(tmp, original)
    variants = entries(tmp / "entry.c")
    assert set(writes) == set(variants)
    declarations, reset, tests, defines = [], [], [], []
    for addr, (size, entry) in variants.items():
        name = f"bb_504_{addr:x}"
        defines.append(f"-Df_{addr:x}={name}")
        length, original_entry = original[addr]
        if original_entry == entry:
            continue
        assert size == length and text.count(original_entry) == 1
        declarations.append(f"void {name}(BbCpu*);")
        index = positions[addr]
        reset.append(f"    table[{index}]=(RcFunction){original_entry.strip()[:-1]};")
        alternative = entry.strip()[:-1].replace(f"f_{addr:x},", name + ",")
        assert name in alternative and f"&d_{addr:x}" in alternative
        matches = []
        for pos, data in writes[addr]:
            ident = f"{name}_{pos:x}_value"
            values = ",".join(map(str, data))
            declarations.append(f"static const unsigned char {ident}[]={{" + values + "};")
            matches.append(f"memcmp((const void*)(uintptr_t)(api->image_base+0x{pos:x}ull),"
                           f"{ident},sizeof({ident}))==0")
        tests.append("        if(" + " && ".join(matches) +
                     f") {{table[{index}]=(RcFunction){alternative}; ++eligible;}}")
    assert len(tests) == 14
    for path in sorted(tmp.glob("entry_*.c")):
        dest = path.with_suffix(".o")
        sp.run(CC + FLAGS + defines + ["-c", path, "-o", dest], check=True)
        objects.append(dest)
    # This selection does not publish an entry. The runtime verifies the entire
    # recompiled function, including all originally unpatched instructions.
    init = reset + ['    const char* exact=getenv("BB_MINI_504_NATIVE");',
                    '    if(api && api->version==BB_RECOMP_API_VERSION && api->image_base'
                    ' && exact && !strcmp(exact,"1")){',
                    '        unsigned eligible=0;', *tests,
                    '        if(getenv("BB_MINI_VERIFY"))fprintf(stderr,"BB Mini: scene variant candidates %u, full entry verification pending\\n",eligible);',
                    '    }']
    return declarations, init


def wider_switch(tmp, original, positions, objects):
    source = (REPO / "tools/recomp/bbrecomp.c").read_text()
    key = "for (int steps = 0; steps < 24; ++steps)"
    assert source.count(key) == 1
    local = tmp / "gen.c"
    local.write_text(source.replace(key, key.replace("24", "96")))
    tool = tmp / "scan-switch"
    sp.run(["xcrun", "clang", "-O1", "-std=gnu11", "-I", REPO / "deps/include",
            "-I", CPU / "src", local, CPU / "out/libbbcpu.a", REPO / "deps/lib/libZydis.a",
            REPO / "deps/lib/libZycore.a", "-o", tool], check=True)
    generate(tool, BUILD / "image.elf", tmp / "wide.c", [BRANCH_FN])
    assert entries(tmp / "wide.c") == {BRANCH_FN: original[BRANCH_FN]}
    unit, = tmp.glob("wide_*.c")
    assert sha(unit) == WIDE_SHA
    generated = unit.read_text()
    with (BUILD / "image.elf").open("rb") as elf:
        for table in range(0x7d30bc, 0x7d30bc + 240, 60):
            locate(elf, table, 60)
            for disp, in struct.iter_unpack("<i", elf.read(60)):
                addr = table + disp
                assert f"case 0x{addr:x}:" in generated and f"L_{addr:x}:" in generated
    obj = tmp / "wide.o"
    sp.run(CC + FLAGS + ["-Df_7cc9a0=bb_mini_wider", "-c", unit, "-o", obj], check=True)
    objects.append(obj)
    idx = positions[BRANCH_FN]
    return ["void bb_mini_wider(BbCpu*);"], [
        '    const char* wide=getenv("BB_MINI_WIDE");',
        f'    table[{idx}].fn=f_7cc9a0;',
        '    if(api && api->version==BB_RECOMP_API_VERSION && api->image_base'
        ' && wide && !strcmp(wide,"1")) {',
        f'        table[{idx}].fn=bb_mini_wider;',
        '        if(getenv("BB_MINI_VERIFY"))fprintf(stderr,"BB Mini: wide cases requested, full verification pending\\n");',
        '    }']


def scalar_moves(tmp, text, original, positions, objects):
    # Original 4/8-byte transfers on AArch64 can use the CPU layer's
    # acquire/release helpers. They include the unaligned memcpy fallback.
    # Only this compilation unit sees a private copy of the inline header.
    h=(CPU/'src/recomp/rc.h').read_text()
    h=h.replace('#include "../cpu/cpu_internal.h"','#include "cpu/cpu_internal.h"')
    k='    memcpy(v.b, (const void *)address, (size_t)size);'
    assert h.count(k)==1
    h=h.replace(k,'''#if defined(__aarch64__)
    if (size==4 || size==8) {
        v.q[0]=bb_load(address,size);
        return v;
    }
#endif
'''+k)
    k='    bb_fence_store();'
    assert h.count(k)==1
    h=h.replace(k,'''#if defined(__aarch64__)
    if (size==4 || size==8) {
        bb_store(address,size,v.q[0]);
        return;
    }
#endif
'''+k)
    override = tmp / "recomp/rc.h"
    override.parent.mkdir(exist_ok=True)
    override.write_text(h)
    assert sha(override) == "fb92fca2dbd7469b0ba9e368fa04d0095160dce8656bef59abd0d320002b3ef2"
    code = '#include "recomp/rc.h"\nextern const RcApi *rc;\n'
    init, decl, use = [], [], []
    for key in ("e106d0", "d921e0", "d88290", "d82910", "bdbe90", "bb2dc0"):
        pos = int(key, 16)
        slot = positions[pos]
        assert text.count(original[pos][1]) == 1
        raw = (BUILD / "gen" / f"recomp_{pos//0x20000:05x}.c").read_text()
        entry = f"void f_{key}(BbCpu *c) {{"
        assert raw.count(entry) == 1
        z = raw[raw.index(entry):].split('\n/* 0x', 1)[0].strip()
        assert z.count('void f_') == 1 and z.endswith("}") and z.count('rc_vld') >= 10
        name = f"bbmini_m3_{key}"
        code += z.replace('void f_' + key + '(', 'void ' + name + '(') + '\n'
        decl.append(f"void {name}(BbCpu*);")
        init.append(f"    table[{slot}].fn=f_{key};")
        use.append(f"        table[{slot}].fn={name};")
    src, obj = tmp / "moves.c", tmp / "moves.o"
    src.write_text(code)
    assert sha(src) == "87bca436ab0d0498a6609656c2f0cdb989c93c34df3fc12caa93c73ca452b985"
    sp.run(CC + ["-I", tmp] + FLAGS + ["-c", src, "-o", obj], check=True)
    objects.append(obj)
    # The table retains the original lengths and signatures. The usual
    # verification in the runtime still precedes registration of every target.
    init.extend(['    const char *mx=getenv("BB_MINI_LANES");',
                 '    if(api && api->version==BB_RECOMP_API_VERSION && api->image_base'
                 ' && mx && !strcmp(mx,"3")) {', *use, '    }'])
    return decl, init


def make(tmp, verify_only):
    meta = json.loads((OLD / "build-report.json").read_bytes())
    assert meta["sha256"] == sha(OLD / "librecomp.dylib")
    assert meta["source"]["core"]["eboot.bin"] == sha(GAME / "eboot.bin")
    assert meta["source"]["core"] == json.loads((RT / "out/ios/Game.json").read_bytes())["hashes"]
    assert not meta["profiled"] and meta["header"] == sha(BUILD/"tuned/recomp/rc.h")
    assert meta["header_sha256"] == sha(ROOT / "mini/queue-wait.h")
    source = BASE / "model/dispatch.c"
    assert meta["table_source"] == sha(source)
    original = entries(BUILD / "gen/recomp.c")
    assert len(original) == 181570
    text = source.read_text()
    positions = {addr: i for i, addr in enumerate(original)}
    assert list(entries(source)) == list(original)
    objects = sorted((BUILD / "obj-ios").glob("recomp*.c.o"))
    assert len(objects) == meta["files"]
    index = {obj.name: i for i, obj in enumerate(objects)}
    wait_unit = "recomp_0010d.c.o"
    objects[index[wait_unit]] = BASE / wait_unit
    lod = sorted((BASE / "model").glob("local_lod_*.o"))
    assert len(lod) == 3
    objects.extend(lod)
    declarations, init = scene_table(tmp, text, original, positions, objects)
    other, switch = wider_switch(tmp, original, positions, objects)
    declarations.extend(other)
    init.extend(switch)
    moves, setup = scalar_moves(tmp, text, original, positions, objects)
    declarations.extend(moves)
    init.extend(setup)
    marker = "static RcFunction table[] = {"
    ret = "    return table;"
    assert text.count(marker) == text.count(ret) == 1
    text = text.replace(marker, "\n".join(declarations + [marker]))
    text = text.replace(ret, "\n".join(init + [ret]))
    final = tmp / "complete.c"
    final.write_text(text)
    table = tmp / "complete.o"
    sp.run(CC + FLAGS + ["-c", final, "-o", table], check=True)
    objects[index["recomp.c.o"]] = table
    lib = tmp / "librecomp.dylib"
    sp.run(CC + ["-dynamiclib", "-install_name", "@rpath/librecomp.dylib",
                 *objects, "-o", lib], check=True)
    assert "platform IOS" in sp.check_output(["xcrun", "vtool", "-show-build", lib], text=True)
    symbols = sp.check_output(["nm", "-gU", lib], text=True)
    assert "_bb_recomp_init" in symbols and "_bb_mini_case_probe" not in symbols
    assert "_bb_mini_lanes_probe" not in symbols
    meta.update(variant="exact-504-wide", base_lod_sha=meta["sha256"], sha256=sha(lib),
                size=lib.stat().st_size, table_source=sha(final), candidateCount=14,
                scenePatchHash=SCENE_SHA, branches=60, wideSourceHash=WIDE_SHA,
                num_objects=len(objects), scalarMoves=3)
    meta.update(tuned_units=356, tuned_source=sha(ROOT / "mini/compile11.py"))
    report = tmp / "build-report.json"
    report.write_text(json.dumps(meta, indent=2) + "\n")
    print("Verified 14 scene functions and 60 switch targets.", lib.stat().st_size, sha(lib))
    if verify_only:
        return
    DEST.mkdir(exist_ok=True)
    lib.replace(DEST / lib.name)
    report.replace(DEST / report.name)
    print("Ready for local signing", DEST.name)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Use Python without -O for verification")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true",
                        help="Build and check a disposable copy without replacing the local module")
    args = parser.parse_args()
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=BASE, prefix="scene-504-") as folder:
        make(Path(folder), args.verify_only)
