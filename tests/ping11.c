// SPDX-License-Identifier: GPL-3.0-or-later
// Included by sema11.py in an isolated, single-module test.
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <time.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
enum {Clients=8,Completed=3000};
static uint32_t sendID[Clients],recvID[Clients];
static int data[Clients];
static int ok;
static int turn;
static void *chatter(void *h) {
    int k=(int)(uintptr_t)h;
    for(int j=0;j<Completed;j++) {
        uint32_t t=10000000;
        assert(sem_wait(sendID[k],1,(j%11==6)?&t:NULL)==0);
        assert(data[k]==2*j+1);data[k]++;
        assert(sem_signal(recvID[k],1)==0);
    }
    return NULL;
}
static int mk(uint32_t *id,int n) { return sem_create(id,"p",1,0,n,NULL); }
static void *many(void *id){
    int rc=sem_wait(*(uint32_t*)id,1,NULL);
    if (rc==-2147352563||rc==ERR(13)||rc==ERR(85)) __atomic_fetch_add(&ok,1,__ATOMIC_RELAXED);
    assert(rc==ERR(85)||rc==ERR(13));
    return NULL;
}
int main(void) {
    uint32_t extra[384];for(int j=0;j<384;++j)assert(!mk(extra+j,2));
    for(int j=0;j<384;j+=2)assert(!sem_delete(extra[j]));
    for(int j=1;j<384;j+=2) {
        assert(!sem_signal(extra[j],2));assert(!sem_poll(extra[j],2));
        assert(!sem_delete(extra[j]));
        assert(sem_poll(extra[j],1)==ERR(3));
    }
    pthread_t a[Clients];
    for(int j=0;j<Clients;j++){
        assert(!mk(sendID+j,1)&&!mk(recvID+j,1));
        assert(!pthread_create(a+j,NULL,chatter,(void*)(uintptr_t)j));
    }
    uint64_t time0=now_ns();
    for(int k=0;k<Completed;k++) {
        for(int j=0;j<Clients;j++) {data[j]=k*2+1;assert(!sem_signal(sendID[j],1));}
        for(int j=0;j<Clients;j++) {assert(!sem_wait(recvID[j],1,NULL));assert(data[j]==k*2+2);}
    }
    uint64_t time1=now_ns();
    for(int j=0;j<Clients;j++){
        assert(!pthread_join(a[j],NULL));assert(!sem_delete(sendID[j]));assert(!sem_delete(recvID[j]));
    }
    for(turn=0;turn<48;turn++) {
        uint32_t id;assert(!mk(&id,2));
        for(int j=0;j<Clients;j++)assert(!pthread_create(a+j,NULL,many,&id));
        while(runtime_sema_waiters(id)!=Clients) sched_yield();
        if(turn%2){int32_t n=0;assert(!sem_cancel(id,-1,&n)&&n==Clients);}
        assert(!sem_delete(id));
        for(int j=0;j<Clients;j++)assert(!pthread_join(a[j],NULL));
    }
    assert(ok==Clients*turn);
    printf("Passed %d transfers and %d cancel/delete waits. Burst time %.4f ms\n",Clients*Completed*2,ok,(time1-time0)/1e6);
}
