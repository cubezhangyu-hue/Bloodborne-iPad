// SPDX-License-Identifier: GPL-3.0-or-later
// Local deterministic tests of changing a setting after startup.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
typedef void (*RcFn)(void*);
typedef struct { uint64_t offset, size, hash; RcFn fn; RcFn *direct; } RcFunction;
static struct {uint64_t start,end;}excluded[8];
static int excluded_count;
static uint64_t expected;
static uint64_t bbcpu_recomp_hash(uint64_t p,uint64_t n) {assert(p&&n);return expected;}
#include "mini-effects.inc"
static void go(void *p) {assert(p);}
int main(void){
 uint8_t *v=calloc(1,0x2300000);
 uint64_t base=(uint64_t)(uintptr_t)v;
 uint64_t offset[]={0x21d72f0,0x21d7bbc,0x229faa8};
 RcFn direct=NULL;
 RcFunction f[]={{0x21d5f80,15969,9,go,&direct},{0x229e990,8349,9,go,NULL}};
 excluded_count=3;
 for(unsigned i=0;i<3;i++){
    excluded[i].start=base+offset[i];
    excluded[i].end=excluded[i].start+(i==2?12:6);
    for(uint64_t p=excluded[i].start;p<excluded[i].end;p++)*(uint8_t*)(uintptr_t)p=(uint8_t)p;
 }
 setenv("BB_MINI_EFFECT_CALLS","1",1);
 for(unsigned j=0;j<2;j++){
    uint64_t head=base+f[j].offset;
    assert(!mini_effect_current(head));expected=3;
    mini_effect_offer(&f[j],base,0);
    assert(!mini_effect_current(head));expected=9;
    mini_effect_offer(&f[j],base,1);
    assert(!mini_effect_current(head));
    excluded[3].start=head+88;excluded[3].end=head+92;excluded_count=4;
    mini_effect_offer(&f[j],base,0);
    assert(!mini_effect_current(head));excluded_count=3;
    mini_effect_offer(&f[j],base,0);assert(mini_effect_current(head)==go);
    assert(!mini_effect_current(head+1));
    for(unsigned i=0;i<3;i++) {
       for(uint64_t p=excluded[i].start;p<excluded[i].end;p++){
          if((i==2)!=j)continue;
          uint8_t *addr=(uint8_t*)(uintptr_t)p;
          for(unsigned t=1;t<=255;t++){
            *addr^=t;assert(!mini_effect_current(head));*addr^=t;
            assert(mini_effect_current(head)==go);
          }
       }
    }
 }
 assert(!direct);
 free(v);puts("Effects guard: all 6,120 setting byte variants and revert paths OK");
}
