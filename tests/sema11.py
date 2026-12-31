# SPDX-License-Identifier: GPL-3.0-or-later
"""Manual Mac tests for the iOS semaphore path. Uses no game resources."""
from pathlib import Path
from tempfile import TemporaryDirectory
tests=Path(__file__).resolve().parent

import subprocess as sp,sys,os
rt=tests.parent/'bloodborne-next/runtime'
def build(folder,kind='asan'):
 platform=(rt/'src/platform.c').read_text()
 i=platform.rindex('int bb_cond_init_monotonic(')
 j=platform.index('void bb_sleep_until(',i)
 t=r'''#include "runtime_sema.c"
#undef calloc
#undef free
void *bb_low_calloc(size_t count,size_t size){return calloc(count,size);}
void bb_low_free(void *p){free(p);}
uintptr_t runtime_resolve(const char *name,int data) {return data?0:runtime_sema_resolve(name);}
void runtime_start(uint64_t capabilities) {}
void runtime_wait_note(int k,uint64_t ns){}
'''+platform[i:j]
 if kind in ['stress','speed','thread']: t+='\n#include "ping11.c"\n'
 else:t+='\n#include "test_sema.c"\n'
 f=folder/('runner-'+kind+'.c')
 f.write_text(t)
 exe=folder/('q-'+kind)
 sp.run(['xcrun','clang','-std=gnu11','-O2',*(['-DBB_TEST_TIMINGS=1'] if os.getenv('USE_WAIT','1')=='1' else []),'-I',tests,'-I',rt/'src','-I',rt/'tests','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unused-but-set-variable',*(['-fsanitize=address,undefined'] if kind in ['asan','stress'] else ['-fsanitize=thread']if kind=='thread' else []),f,'-o',exe],check=True)
 return exe
def run(folder,kind):
 assert kind in ('asan','stress','thread','speed')
 exe=build(folder,kind)
 for v in [0,1,2,3]:
  for op in (['','--priority','--concurrency','--cancel-delete']if kind=='asan'else ['']):
   p=sp.run([exe]+([op]if op else []),capture_output=True,text=True,env={**os.environ,'BB_MINI_SEMA':str(v)},timeout=45)
   if p.returncode or p.stderr:
    print(p.stderr[:560])
   assert p.returncode==0 and 'Sanitizer' not in p.stderr
   if kind!='asan':print(v,p.stdout.strip().splitlines()[-1][:144],flush=True)
  print(kind,v,'ok',flush=True)
if __name__=='__main__':
 if not __debug__:raise SystemExit('Run with verification enabled')
 with TemporaryDirectory() as tmp:
  for name in sys.argv[1:] or ['asan','stress','thread']:
   run(Path(tmp),name)
