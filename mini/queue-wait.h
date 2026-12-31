// SPDX-License-Identifier: GPL-3.0-or-later
/* A short bounded hint on only two polling-loop back edges. Keep every
   original test, atomic load and side effect, including the separate flag
   used to deliver more work. Never block indefinitely on just one variable. */
#pragma once
#include <sys/types.h>
#include <sys/sysctl.h>
#include <os/os_sync_wait_on_address.h>
#include <sched.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
enum { MINI_SPIN, MINI_HINT, MINI_YIELD, MINI_T3, MINI_T8, MINI_T1, MINI_TIMEOUT,
       MINI_YIELD8, MINI_TIMEOUT64, MINI_MAX };
static unsigned mini_pause_policy;
static uint64_t mini_wait_hz;
static int mini_allow_tests;
static const char *const mini_variants[MINI_MAX]={
    "off","hint","yield","timed","timed8","timed1","sleep","yield8","sleepfast"};
static unsigned mini_safe_variant(unsigned key){
    if (key>=MINI_MAX) return MINI_SPIN;
    if (key>=MINI_T3 && key<=MINI_T1 && !mini_wait_hz) return MINI_SPIN;
    return key;
}
/* This symbol belongs to the separate local test module only. It cannot
   alter the active mode in a regular launch. */
__attribute__((visibility("default"))) int bb_mini_job_variant(unsigned mode) {
    if(!mini_allow_tests || mode>=MINI_MAX)return -1;
    unsigned key=mini_safe_variant(mode);
    __atomic_store_n(&mini_pause_policy,key,__ATOMIC_RELEASE);
    return (int)key;
}
static __attribute__((constructor)) void mini_load_policy(void) {
    int wfxt=0;
    size_t size=sizeof(wfxt);
    if (sysctlbyname("hw.optional.arm.FEAT_WFxT",&wfxt,&size,NULL,0) || size!=sizeof(wfxt)) wfxt=0;
    if (wfxt==1) {
        uint64_t hz;
        __asm__ volatile("mrs %0,cntfrq_el0" : "=r"(hz));
        if (hz>=1000000ull && hz<=2000000000ull)mini_wait_hz=hz;
    }
    const char *mode=getenv("BB_MINI_JOB_WAIT"),*review=getenv("BB_MINI_VERIFY");
    mini_allow_tests=review && (!strcmp(review,"fast") || !strcmp(review,"performance") ||
                      !strcmp(review,"double") || !strcmp(review,"direct"));
    if (!mode || !mini_allow_tests) mode=mini_wait_hz?"timed":"off";
    unsigned initial=MINI_SPIN;
    for(unsigned i=0;i<MINI_MAX;i++)if (!strcmp(mode,mini_variants[i])) initial=i;
    __atomic_store_n(&mini_pause_policy,mini_safe_variant(initial),__ATOMIC_RELEASE);
    fprintf(stderr,"BB Mini: job wait %s policy %u WFxT %d counter %llu\n",
        mode,mini_safe_variant(initial),wfxt,(unsigned long long)mini_wait_hz);
}
/* Only called when FEAT_WFxT was confirmed by the OS. No reliance on SEV
   or matching stores. A timeout is necessary even with exclusive loads. */
__attribute__((noinline,target("wfxt"))) static void mini_timed_hint(uint64_t ticks) {
    uint64_t t;
    __asm__ volatile("isb\n\tmrs %0,cntvct_el0\n\tadd %0,%0,%1\n\twfet %0"
                     : "=&r"(t) : "r"(ticks) : "memory");
}
static inline void mini_pause(unsigned mode,unsigned *step, uint64_t p, uint32_t value) {
    if (!mode) return;
    if (mode==MINI_HINT) {__asm__ volatile("yield" ::: "memory");return;}
    const unsigned period=mode==MINI_TIMEOUT?512:(mode==MINI_TIMEOUT64?64:(mode==MINI_YIELD8?8:(mode==MINI_YIELD?32:16)));
    if (++*step < period) return;
    *step=0;
    if (mode>=MINI_T3 && mode<=MINI_T1) {
        uint64_t us=mode==MINI_T8?8:(mode==MINI_T1?1:3);
        mini_timed_hint((mini_wait_hz*us+999999ull)/1000000ull);
        return;
    }
    int saved=errno;
    if ((mode==MINI_TIMEOUT||mode==MINI_TIMEOUT64) && (p&3)==0) {
        (void)os_sync_wait_on_address_with_timeout((void *)(uintptr_t)p,value,4,
            OS_SYNC_WAIT_ON_ADDRESS_NONE,OS_CLOCK_MACH_ABSOLUTE_TIME,3000);
    } else {
        sched_yield();
    }
    errno=saved;
}
