// SPDX-License-Identifier: GPL-3.0-or-later
#import <Foundation/Foundation.h>
#include <stdatomic.h>
#include "FaceLayout.h"
#include <SDL3/SDL.h>
_Static_assert(SDL_GAMEPAD_BUTTON_SOUTH==0 && SDL_GAMEPAD_BUTTON_EAST==1 &&
               SDL_GAMEPAD_BUTTON_WEST==2 && SDL_GAMEPAD_BUTTON_NORTH==3,"SDL3 face layout changed");
// iPad: game reads, SDL events and the render thread share only the selected
// controller ID, mode and correction. String ownership stays behind the lock.
static _Atomic uint64_t miniState;
static NSString *miniDevice,*miniKey;
static int miniChoice;
static BOOL miniTrial;
static NSObject *padLock(void){
    static NSObject *guard;
    static dispatch_once_t once;
    dispatch_once(&once, ^{guard=[NSObject new];});
    return guard;
}
static void publishPad(uint32_t joy) {
    int pairs=bb_face_pairs(miniChoice,miniDevice.UTF8String);
    atomic_store(&miniState,((uint64_t)joy<<16)|((unsigned)miniChoice<<8)|(unsigned)pairs);
}
void bb_mini_pad_connect(uint32_t joy,const char *name,unsigned vendor,unsigned product,int type){
    @autoreleasepool {
        @synchronized(padLock()){
            if(!joy){miniDevice=nil;miniKey=nil;miniChoice=0;atomic_store(&miniState,0);return;}
            miniDevice=(name?[NSString stringWithUTF8String:name]:nil)?:@"Gamepad";
            miniKey=[NSString stringWithFormat:@"mini.pad.v1.%04x.%04x.%d.%@",vendor,product,type,miniDevice];
            miniTrial=getenv("BB_MINI_VERIFY")!=NULL;
            NSInteger choice=miniTrial?0:[NSUserDefaults.standardUserDefaults integerForKey:miniKey];
            miniChoice=choice>=0 && choice<MiniPadCount?(int)choice:0;
            publishPad(joy);
            if(miniTrial)fprintf(stderr,"BB Mini: pad SDL type %d id %04x %04x mode %d pairs %d\n",type,vendor,product,miniChoice,(int)(atomic_load(&miniState)&3));
        }
    }
}
int bb_mini_pad_map(uint32_t joy,int button){
    uint64_t state=atomic_load_explicit(&miniState,memory_order_acquire);
    return joy && (uint32_t)(state>>16)==joy?bb_face_button(state&3,button):button;
}
uint64_t bb_mini_pad_state(void){return atomic_load(&miniState);}
int bb_mini_pad_info(uint32_t joy,char *buf,int n,int requested){
    @autoreleasepool {
        @synchronized(padLock()){
            if(!joy || (uint32_t)(atomic_load(&miniState)>>16)!=joy)return -1;
            if(requested>=0 && requested<MiniPadCount && requested!=miniChoice){
                miniChoice=requested;
                publishPad(joy);
                if(!miniTrial)[NSUserDefaults.standardUserDefaults setInteger:miniChoice forKey:miniKey];
            }
            if(buf && n>0) {
                if(![miniDevice getCString:buf maxLength:n encoding:NSUTF8StringEncoding])snprintf(buf,n,"Gamepad");
            }
            return miniChoice;
        }
    }
}

#include <mach/mach.h>
// Sample our own resident footprint in the iPad menu. Do not ask the desktop
// renderer to size its VRAM pool from the platform's host-RAM estimate.
int bb_mini_memory_read(uint64_t *used,uint64_t *physical) {
    task_vm_info_data_t info;
    integer_t values[TASK_VM_INFO_COUNT]={};
    mach_msg_type_number_t count=TASK_VM_INFO_COUNT;
    if(task_info(mach_task_self(),TASK_VM_INFO,values,&count)!=KERN_SUCCESS ||
       count<TASK_VM_INFO_REV1_COUNT)return 0;
    memcpy(&info,values,sizeof(info));
    *used=info.phys_footprint;
    *physical=NSProcessInfo.processInfo.physicalMemory;
    if(getenv("BB_MINI_VERIFY"))fprintf(stderr,"BB Mini: menu memory %llu %llu\n",
        (unsigned long long)*used,(unsigned long long)*physical);
    return *used>0 && *physical>=*used;
}
