# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate an isolated iOS object. Do not edit the shared CPU submodule."""
from pathlib import Path as P
import sys
def apply(t):
 start='static void call_host(BbCpu *cpu, uint64_t target, uint64_t stack_args) {'
 check='    memset(a.stack, 0, sizeof(a.stack));'
 assert t.count(start)==1 and t.count(check)==1
 assert t.index(start)<t.index('uint64_t bytes = sizeof(a.stack);')<t.index(check)<t.index('bbcpu_hostcall(')
 return t.replace(start,'#include "mini-host.inc"\n'+start).replace(check,'''    if (mini_host_enabled && bytes == sizeof(a.stack)) {
        bb_mini_host(cpu, target, stack_args);
        return;
    }
'''+check)
if __name__=='__main__':P(sys.argv[2]).write_text(apply(P(sys.argv[1]).read_text()))
