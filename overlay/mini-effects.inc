// SPDX-License-Identifier: GPL-3.0-or-later
// Two settings-sensitive functions are normally never dispatched directly.
// Register only the unchanged version of each. Direct pointers remain null,
// so every call goes through the live-byte checks, as it would in the
// interpreter. A toggle falls back to the normal implementation.
typedef struct {
    RcFn fn;
    uint64_t start;
    unsigned n;
    const uint8_t *code[12];
    uint8_t saved[12];
} MiniEffectEntry;
static MiniEffectEntry mini_effects[2];

static void mini_effect_offer(const RcFunction *f, uint64_t base, int checked) {
    const char *flag=getenv("BB_MINI_EFFECT_CALLS");
    if (!flag || flag[0]!='1' || flag[1] || checked || !f->fn || (f->direct && *f->direct)) return;
    unsigned which;
    if (f->offset==0x21d5f80ull && f->size==15969) which=0;
    else if (f->offset==0x229e990ull && f->size==8349) which=1;
    else return;
    const uint64_t entry=base+f->offset;
    MiniEffectEntry value={.fn=f->fn,.start=entry};
    for (int i=0; i<excluded_count; ++i) {
        uint64_t a=excluded[i].start,b=excluded[i].end;
        if (b<=entry || a>=entry+f->size) continue;
        if (b<=a || a<entry || b>entry+f->size || b-a>sizeof(value.saved)-value.n) return;
        if (which==0 && !((a-base==0x21d72f0ull||a-base==0x21d7bbCull) && b-a==6)) return;
        if (which==1 && !(a-base==0x229faa8ull && b-a==12)) return;
        for (;a<b;++a) {
            unsigned j=value.n++;
            value.code[j]=(const uint8_t*)(uintptr_t)a;
            value.saved[j]=*value.code[j];
        }
    }
    // Match the complete generated function, not just one setting or entry.
    if (value.n!=sizeof(value.saved) || bbcpu_recomp_hash(entry,f->size)!=f->hash) return;
    mini_effects[which]=value;
    if (getenv("BB_MINI_VERIFY")) printf("BB Mini: live effect guard %u armed\n",which);
}
static RcFn mini_effect_current(uint64_t address) {
    if (!address) return NULL;
    const MiniEffectEntry *v;
    if (mini_effects[0].start==address) v=&mini_effects[0];
    else if (mini_effects[1].start==address) v=&mini_effects[1];
    else return NULL;
    for (unsigned i=0; i<v->n; ++i)
        if (__atomic_load_n(v->code[i],__ATOMIC_ACQUIRE)!=v->saved[i]) return NULL;
    return v->fn;
}
