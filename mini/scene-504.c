// SPDX-License-Identifier: GPL-3.0-or-later
#include <stdio.h>
#include <stdlib.h>
#include "runtime_patches.h"
int main(int argc,char **argv) {
    if(argc!=5) return 1;
    BbPatchOptions o = {.game_dir=argv[1], .xml=argv[2], .fps="60",.render_res=argv[3], .app_version="01.09"};
    char err[512]={}; uint8_t *buf=NULL;size_t size=0;
    int e=bb_patches_build(&o,&buf,&size,err,sizeof(err));
    if(e || !size || !buf){fprintf(stderr,"failed %s\n",err);return 2;}
    FILE *out=fopen(argv[4],"wb"); if(!out)return 3;
    e=fwrite(buf,1,size,out)!=size; free(buf);
    if(fclose(out))e=1;
    printf("local bytes %zu\n",size);
    return e;
}
