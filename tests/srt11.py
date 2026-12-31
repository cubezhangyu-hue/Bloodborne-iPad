# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise iOS descriptor loads separately from the game. Apple Silicon Mac."""
from pathlib import Path as P
import subprocess as sp, tempfile, os,sys
wd=P(__file__).resolve().parent
def extract(src):
    a=src.index("enum SrtOp : u32 {")
    b=src.index("} // namespace",a)
    c=src.index('void RunSrtProgram(const u32* program, const u32* user_data, u32* flat) {')
    d=src.index('} // namespace Shader',c)
    return src[a:b], src[c:d]
base=r'''#include <algorithm>
#include <cstring>
#include <cstdlib>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <csignal>
#include <setjmp.h>
#include <vector>
#include <array>
#include <random>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#define LOG_WARNING(...)
#define UNREACHABLE_MSG(...) std::abort()
#define BB_SRT_TEST 1
using u8=uint8_t;
using u32=uint32_t;
using u64=uint64_t;
static __thread sigjmp_buf *runtime_fault_recover;
static volatile sig_atomic_t marked;
static void takeFault(int sig) {
    if(!runtime_fault_recover)_exit(3);
    auto* buffer=runtime_fault_recover;
    runtime_fault_recover=nullptr;
    sigset_t bits;
    sigemptyset(&bits);
    sigaddset(&bits,sig);
    sigprocmask(SIG_UNBLOCK,&bits,nullptr);
    marked=marked+1;
    siglongjmp(*buffer,1);
}
'''
test=r'''
using Vec=std::vector<u32>;
using A=std::array<u32,256>;
using Fn=void(*)(const u32*,const u32*,u32*);
static void address(u32* words,const u8* bytes){
    auto key=reinterpret_cast<uintptr_t>(bytes);
    assert(key>0 && !(key>>48));
    std::memcpy(words,&key,sizeof(key));
}
static void differential(){
    std::mt19937 gen(7718);
    u8 storage[2056];u32 cursor[12];
    sigjmp_buf outer;
    runtime_fault_recover=&outer;
    for (int k=0;k<6000;k++){
        Vec program={SrtMagic,OpPushImm,1};
        for(auto& q:storage)q=gen();
        address(cursor+1,storage+k%8);
        for(u32 i=0;i<80;i++){
            u32 source=gen()%500;
            u32 target=gen()%256;
            if((gen()&15)==0){
                program.insert(program.end(),{OpImm,source,OpImm,5,OpAdd,OpCopyDyn,target});
            }else{
                u32 flag=(gen()&127)?0:OpZeroed;
                program.insert(program.end(),{flag|OpCopyImm,source,target});
            }
        }
        program.insert(program.end(),{OpPop,OpEnd});
        A x{},y{};
        Vec copy=program;
        Original(copy.data(),cursor,x.data());
        assert(runtime_fault_recover==&outer);
        RunSrtProgram(program.data(),cursor,y.data());
        assert(runtime_fault_recover==&outer);
        assert(x==y && copy==program);
    }
    runtime_fault_recover=nullptr;
    puts("Differential: 480000 mixed loads matched including misalignment and zeroed operands");
}
#ifndef NOFAULT
static void recovery(){
    const size_t pg=sysconf(_SC_PAGESIZE);
    u8 *p=(u8*)mmap(nullptr,pg*3,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);
    assert(p!=MAP_FAILED);
    std::memset(p,0x29,pg);
    std::memset(p+2*pg,0x45,pg);
    assert(!mprotect(p+pg,pg,PROT_NONE));
    signal(SIGBUS,takeFault); signal(SIGSEGV,takeFault);
    u32 u[6]={}; address(u,p);
    A x{},y{};
    u32 step=u32(pg/4);
    Vec orig={SrtMagic,OpPushImm,0,OpCopyImm,0,22,OpCopyImm,step,23,
        OpCopyImm,2*step+4,24,OpCopyImm,step+3,25,OpCopyImm,step-1,26,OpPop,OpEnd};
    Vec a=orig,b=orig;
    sigjmp_buf outer;runtime_fault_recover=&outer;
    for(int rep=0;rep<2;rep++){
        x.fill(3);y.fill(5);
        Original(a.data(),u,x.data()); assert(runtime_fault_recover==&outer);
        RunSrtProgram(b.data(),u,y.data());assert(runtime_fault_recover==&outer);
        assert(marked==4 && a==b);
        for(int i=22;i<=26;++i)assert(x[i]==y[i]);
        assert(x[22]==0x29292929 && x[23]==0 && x[24]==0x45454545 && x[25]==0 && x[26]==0x29292929);
    }
    assert((b[6]&OpZeroed)&&(b[12]&OpZeroed));
    runtime_fault_recover=nullptr;
    assert(!munmap(p,pg*3));
    puts("Recovery: exact faulted words only, previous context restored, retries stable");
}
static double timeit(Fn fn,u32 n){
    A s{},d{}; u32 x[8]={};
    address(x,(u8*)s.data());
    Vec q={SrtMagic,OpPushImm,0};
    for(u32 i=0;i<n;i++)q.insert(q.end(),{OpCopyImm,2*i,i});
    q.insert(q.end(),{OpPop,OpEnd});
    using Timer=std::chrono::steady_clock;
    auto t=Timer::now();
    for(u32 i=0;i<100000;i++){
        s[0]=i;
        fn(q.data(),x,d.data());
        assert(d[0]==i);
    }
    return std::chrono::duration<double,std::nano>(Timer::now()-t).count()/100000.;
}
static void timing(){
    for(u32 n:{4u,16u,48u,96u}){
        std::vector<double> ratios;
        for(int i=0;i<12;i++){
            double a=0,b=0;
            if(i&1){a=timeit(Original,n);b=timeit(RunSrtProgram,n);}
            else {b=timeit(RunSrtProgram,n);a=timeit(Original,n);}
            ratios.push_back(b/a);
        }
        std::sort(ratios.begin(),ratios.end());
        std::printf("%u mixed positions, relative runtime %.3f\n",n,(ratios[5]+ratios[6])/2);
    }
}
#endif
int main(){
    differential();
#ifndef NOFAULT
    recovery();
    timing();
#endif
}
'''
def do(a,b):
    defs,original=extract(a)
    other,changed=extract(b)
    assert defs==other
    with tempfile.TemporaryDirectory(dir=wd) as folder:
        p=P(folder)
        (p/'t.cpp').write_text(base+defs+original.replace('RunSrtProgram','Original')+changed+test)
        for args in [['-O2'],['-O3','-DNOFAULT','-fsanitize=address,undefined']]:
            sp.run(['xcrun','clang++','-std=c++23',*args,p/'t.cpp','-o',p/'t'],check=True)
            sp.run([p/'t'],env={**os.environ,'BB_MINI_COMMANDS':'2','UBSAN_OPTIONS':'halt_on_error=1'},check=True)
if __name__=='__main__':
    import re,hashlib
    f=wd.parent/'bloodborne-next/runtime/gpu/shadps4/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
    base_path=os.environ.get('BB_SRT_CHECK_FILE')
    if base_path:f=P(base_path)
    changed=f.read_text()
    original,n=re.subn(r'(?ms)^#if defined\(__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__\) \|\| defined\(BB_SRT_TEST\)\n.*?^#endif\n','',changed)
    assert n==2 and hashlib.sha256(original.encode()).hexdigest()=='b8f16675db0811fbaf1cf26ca7e13750d06c4320bc0483f6b91f7c7b461a2f5b'
    do(original,changed)
