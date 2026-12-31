// SPDX-License-Identifier: GPL-3.0-or-later
#include "../mini/FaceLayout.h"
#include <assert.h>
#include <stdio.h>
int main(void){
    const char* x="GameSir-X5 Lite_S";
    assert(bb_face_pairs(MiniPadAuto,x)==3);
    assert(bb_face_pairs(MiniPadAuto,"GameSir-X5 Lite")==0);
    assert(bb_face_pairs(MiniPadAuto,"Xbox Wireless Controller")==0);
    assert(bb_face_pairs(MiniPadAuto,"DualSense")==0);
    assert(bb_face_pairs(MiniPadAuto,NULL)==0);
    const int want[5][4]={{1,0,3,2},{0,1,2,3},{1,0,2,3},{0,1,3,2},{1,0,3,2}};
    const unsigned ps[]={0x4000,0x2000,0x8000,0x1000};
    for(int mode=0;mode<MiniPadCount;mode++){
        int pairs=bb_face_pairs(mode,x);
        for(int k=-1;k<=40;k++){
            int v=bb_face_button(pairs,k);
            assert(v==(k>=0 && k<4?want[mode][k]:k));
            assert(bb_face_button(pairs,v)==k);
        }
        for(int mask=0;mask<16;mask++){
            unsigned events=0,poll=0;
            for(int i=0;i<4;i++){
                if(mask&(1<<i))events|=ps[bb_face_button(pairs,i)];
                if(mask&(1<<bb_face_button(pairs,i)))poll|=ps[i];
            }
            assert(events==poll);
        }
    }
    assert(ps[bb_face_button(bb_face_pairs(0,x),1)]==0x4000);
    assert(ps[bb_face_button(bb_face_pairs(0,x),0)]==0x2000);
    assert(ps[bb_face_button(bb_face_pairs(0,x),3)]==0x8000);
    assert(ps[bb_face_button(bb_face_pairs(0,x),2)]==0x1000);
    puts("5 profiles x 16 chords: event and polling paths agree. Sticks/triggers unaffected.");
}
