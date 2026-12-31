// SPDX-License-Identifier: GPL-3.0-or-later
_Static_assert(offsetof(BbCpu,r)==0 && sizeof(((BbCpu*)0)->r[0])==8 &&
               RAX==0 && RDX==2 && RCX==1 && RSI==6 && RDI==7 && R8==8 && R9==9,
               "Host integer layout changed");
_Static_assert(offsetof(BbCpu,v)==144 && sizeof(BbVec)==32 &&
               sizeof(((BbHostArgs*)0)->stack)==128, "Host vector or stack layout changed");
extern void bb_mini_host(BbCpu *, uint64_t target, uint64_t stack_args);
static int mini_host_enabled;
void bb_mini_select_abi(void) {
    // Called by the app immediately before it starts any guest threads.
    const char *flag=getenv("BB_MINI_QUICK_CALLS");
    mini_host_enabled=flag && flag[0]=='1' && !flag[1];
    if(getenv("BB_MINI_VERIFY"))
        printf("BB Mini: direct host arguments %d\n",mini_host_enabled);
}
