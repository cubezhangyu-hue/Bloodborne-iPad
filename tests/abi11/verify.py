# SPDX-License-Identifier: GPL-3.0-or-later
"""Mac arm64 checks for the argument bridge and live settings guard. No game files."""
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

tests=Path(__file__).resolve().parent
runtime=tests.parents[1]/"bloodborne-next/runtime"
cpu=runtime/"bbcpu/src/cpu"
ios=runtime/"scripts/ios"
inc=runtime/"deps/ios-arm64/include"
cc=["xcrun","clang","-O2","-D_DARWIN_C_SOURCE","-std=c11","-fsanitize=address,undefined",
    "-I",cpu,"-I",inc,"-I",ios,"-Wall","-Wextra","-Werror","-Wno-unused-parameter"]

with TemporaryDirectory() as d:
    tmp=Path(d)
    f=tmp/"interp.c"
    sp.run(["python3",ios/"mini-host.py",cpu/"interp.c",f],check=True)
    code=f.read_text()
    a=code.index('#include "mini-host.inc"')
    b=code.index("/* ---- the interpreter ---- */",a)
    (tmp/"call-test.inc").write_text(code[a:b])
    fixture=[tests/"check.c",cpu/"hostcall.S",ios/"mini-host.S",tests/"fixture.S"]
    sp.run(cc+["-I",tmp,*fixture,"-o",tmp/"bridge"],check=True)
    sp.run([tmp/"bridge"],check=True)
    sp.run(cc+[tests/"effects-test.c","-o",tmp/"settings"],check=True)
    sp.run([tmp/"settings"],check=True)
