# SPDX-License-Identifier: GPL-3.0-or-later
"""Build an optimized arm64 include overlay from verified upstream headers."""
from pathlib import Path as P
import hashlib

cpu=P(__file__).resolve().parents[1]/'bloodborne-ios/runtime/bbcpu'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def convert(x,k,v,count=1):
    assert x.count(k)==count,k
    return x.replace(k,v)
def prepare(dest):
    inc=dest/'recomp'
    inc.mkdir(parents=True,exist_ok=True)
    hi=cpu/'src/recomp/rc.h'
    hd=cpu/'src/cpu/cpu_internal.h'
    assert digest(hi)=='5ca09c1766bf1e890a3b590e407e196ff5f133743d07922bc09fb487a2bafaad'
    assert digest(hd)=='994b58c11590c9c433110d2eb0a4b6a26e390c6e9cb55812f06e926cd7fd3d52'
    h=convert(hi.read_text(),'#include "../cpu/cpu_internal.h"','#include "cpu/cpu_internal.h"')
    k='    memcpy(v.b, (const void *)address, (size_t)size);'
    h=convert(h,k,'''#if defined(__aarch64__)
    if (size==4 || size==8) {
        v.q[0]=bb_load(address,size);
        return v;
    }
#endif
'''+k)
    k='    bb_fence_store();'
    h=convert(h,k,'''#if defined(__aarch64__)
    if (size==4 || size==8) {
        bb_store(address,size,v.q[0]);
        return;
    }
#endif
'''+k)
    assert hashlib.sha256(h.encode()).hexdigest()=='fb92fca2dbd7469b0ba9e368fa04d0095160dce8656bef59abd0d320002b3ef2'
    h=convert(h,'static inline int rc_cond(', 'static inline __attribute__((always_inline)) int rc_cond(')
    # CC=4/5 (Z/NZ) needs just the zero test. The live CPU flag register
    # only supplies ZF for FK_CPU, the arithmetic forms overwrite it.
    k='    const uint64_t f = rc_flags(kind, a, b, r, size, saved_cf, cpu_flags);'
    h=convert(h,k,'''    if ((cc >> 1)==2) {
        int z=kind==FK_CPU ? !!(cpu_flags & F_ZF) : !(r & rc_mask(size));
        return z ^ (cc & 1);
    }
'''+k)
    p=inc/'rc.h'
    if p.exists():assert p.read_text()==h
    else:p.write_text(h)
    return p
