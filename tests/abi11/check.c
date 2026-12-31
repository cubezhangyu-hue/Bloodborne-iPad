// SPDX-License-Identifier: GPL-3.0-or-later
#include "cpu_internal.h"
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>
#include <unistd.h>
#include <time.h>
#include <sys/mman.h>
extern void mini_fixture(void),mini_empty(void);
#include "call-test.inc"
static unsigned char captured[304], prior[304];
static uint64_t seed=1193;
static void fill(void* data,size_t size){
    char *d=data;
    for(size_t i=0;i<size;++i) {
        seed=6364136223846793005ull*seed+1;
        d[i]=seed>>56;
    }
}
static void check(unsigned char *st,size_t n,int known){
    BbCpu cpu;fill(&cpu,sizeof(cpu));
    cpu.r[RDI]=(uint64_t)captured;
    cpu.stack_top=known?(uint64_t)(st+n):0;
    BbCpu copy=cpu;
    memset(captured,0xcd,sizeof(captured));
    mini_host_enabled=0;
    call_host(&cpu,(uint64_t)mini_fixture,(uint64_t)st);
    memcpy(prior,captured,sizeof(captured));
    memset(captured,0x34,sizeof(captured));
    mini_host_enabled=1;
    call_host(&copy,(uint64_t)mini_fixture,(uint64_t)st);
    assert(!memcmp(&cpu,&copy,sizeof(cpu)));
    assert(!memcmp(captured,prior,sizeof(captured)));
}
static void speed(unsigned char *st,int fast){
    BbCpu cpu;fill(&cpu,sizeof(cpu));cpu.stack_top=(uintptr_t)st+128;
    mini_host_enabled=fast;
    uint64_t t=clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW);
    unsigned n=5000000;
    for(unsigned i=0;i<n;i++)call_host(&cpu,(uintptr_t)mini_empty,(uintptr_t)st);
    t=clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW)-t;
    printf("arm64 %d %.2f ns/call (Mac, empty receiver)\n",fast,t/(double)n);
}
int main(int argc,char**argv){
    if(argc>1){
        unsigned char st[128];fill(st,sizeof(st));
        speed(st,0);speed(st,1);speed(st,1);speed(st,0);
        return 0;
    }
    const size_t page=getpagesize();
    unsigned char *p=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_ANON|MAP_PRIVATE,-1,0);
    assert(p!=MAP_FAILED && mprotect(p+page,page,PROT_NONE)==0);
    for(size_t i=1;i<=256;i++){
        fill(p+page-i,i);
        check(p+page-i,i,0);
        check(p+page-i,i,1);
    }
    for(size_t i=0;i<40000;i++){
        fill(p,256);check(p+(i&127),128+(i%100),(i&4)!=0);
    }
    assert(!munmap(p,page*2));puts("All 40512 paired ABI tests passed");
}
