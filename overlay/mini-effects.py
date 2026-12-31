# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the guarded setting-aware dispatcher without changing the shared CPU submodule."""
from pathlib import Path as P
import sys
def apply(src):
 def repl(k,s):
  nonlocal src
  assert src.count(k)==1,k
  src=src.replace(k,s)
 k='RcFn bbcpu_recomp_at(uint64_t address) {'
 repl(k,'static RcFn mini_effect_current(uint64_t address);\n'+k)
 repl('if (!table[i].address) return NULL;','if (!table[i].address) return mini_effect_current(address);')
 k='size_t bbcpu_recomp_functions(void) {'
 repl(k,'#include "mini-effects.inc"\n\n'+k)
 k='if (is_excluded(image_base + functions[i].offset, functions[i].size)) {'
 repl(k,k+'\n            mini_effect_offer(&functions[i],image_base,checked);')
 return src
if __name__=='__main__':P(sys.argv[2]).write_text(apply(P(sys.argv[1]).read_text()))
