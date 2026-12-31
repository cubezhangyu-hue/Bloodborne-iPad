# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the enhanced 504p policy to all existing mode choices."""
from pathlib import Path
import re
import subprocess as sp
import tempfile

root = Path(__file__).resolve().parents[1]
path = root / "mini/GraphicsPolicy.h"
text = path.read_text()
policy = text.split("static void bbDrawPolicy(",1)[1].split("\n}",1)[0]
keys = dict(re.findall(r'setenv\("(BB_MINI_[A-Z0-9_]+)","([0-9]+)",0\);',policy))
expected = {"BB_MINI_FIXED30":"1", "BB_MINI_EARLY_WAIT":"1","BB_MINI_CONST":"3",
            "BB_MINI_QUICK_CALLS":"1", "BB_MINI_504_NATIVE":"1",
            "BB_MINI_EFFECT_CALLS":"1","BB_MINI_WIDE":"1","BB_MINI_INDEX_READS":"1",
            "BB_MINI_SEMA":"3","BB_MINI_LANES":"3","BB_MINI_DEADLINE":"3",
            "BB_MINI_COMMANDS":"2","BB_MINI_VECTOR":"1"}
assert keys == expected, (keys, expected)
assert 'setenv("BB_MINI_HOST_WAIT","target",0)' in policy
assert "BB_MINI_VERIFY" not in policy
spec = ",\n".join(f'    {{"{k}","{v}"}}' for k,v in keys.items())
code = r'''#include "GraphicsPolicy.h"
#include <assert.h>
static const struct {const char *name, *value;} settings[] = {
@LIST@
};
int main(void) {
    int cases=0;
    for(int i=0;i<BBHybridCount;i++) {
        MiniPlan p=bbPlan(2316,1512,BBMiniHybrid,1,4100,0,true,1,3);
        assert(bbHybridPlan(&p,i,4100,0,1,3));
        if(i==BBHybridDetail){
            assert(p.width==772 && p.height==504 && p.outWidth==1544 && p.outHeight==1008);
            assert(p.temporal && p.spatial && !p.nearest);
            assert(bbEnhanced504(p,BBFramesHybrid,i));
            assert(!strcmp(bbSceneFilter(BBFramesHybrid,true),"4"));
        }
        for(int option=0;option<=5;option++)for(int lean=0;lean<=1;lean++)
        for(int other=0;other<4;other++)for(int override=0;override<2;override++){
            MiniPlan r=p;
            if(other==1)r.spatial=0;
            if(other==2)r.height=756;
            if(other==3)r.outHeight=1080;
            bool enabled=option==BBFramesHybrid && i==BBHybridDetail && !other;
            unsetenv("BB_MINI_HOST_WAIT");
            if(override)setenv("BB_MINI_HOST_WAIT","test",1);
            for(int k=0;k<sizeof(settings)/sizeof(*settings);k++){
                unsetenv(settings[k].name);
                if(override)setenv(settings[k].name,"0",1);
            }
            bbDrawPolicy(r,option,i,lean);
            const char *wait=getenv("BB_MINI_HOST_WAIT");
            if(override)assert(wait && !strcmp(wait,"test"));
            else if(enabled)assert(wait && !strcmp(wait,"target"));
            else assert(!wait);
            for(int k=0;k<sizeof(settings)/sizeof(*settings);k++){
                const char *got=getenv(settings[k].name);
                if(override)assert(got && !strcmp(got,"0"));
                else if(enabled)assert(got && !strcmp(got,settings[k].value));
                else assert(!got);
            }
            cases++;
        }
    }
    printf("Validated %d mode, size and override combinations\n",cases);
}
'''.replace("@LIST@", spec)
with tempfile.TemporaryDirectory(dir=root/"tests") as temp:
    c = Path(temp)/"policy.c"
    c.write_text(code)
    sp.run(["xcrun","clang","-I",root/"mini","-O1","-fsanitize=undefined,address",
            c,"-o",c.with_suffix("")],check=True)
    sp.run([c.with_suffix("")],check=True)
