# SPDX-License-Identifier: GPL-3.0-or-later
"""Build Apple ARM64 game modules from a locally supplied, readable game directory. Offline."""
from pathlib import Path
import hashlib, json, re, os, sys, types, subprocess as sp, concurrent.futures as cf, time, argparse
ROOT=Path(__file__).resolve().parents[1]
RT=ROOT/'bloodborne-ios'/'runtime'
RE=RT/'recomp'
sys.path[:0]=[str(RT/'scripts'),str(RE/'tools/recomp')]
import game_check as gc,build_library as bl
os.environ.pop('BB_SKIP_GAME_CHECK',None)
os.environ['BB_JIT']='0'
CORE=('eboot.bin','sce_module/libc.prx','sce_module/libSceFios2.prx','sce_sys/param.sfo')
commit='bc2b17231420353f8727bf94353ec3b0e62dd5cf'
kit=types.SimpleNamespace(bin=RE/'out/recomp',include=[RT/'bbcpu/src',RE/'deps/include'],annotations=RE/'annotations/functions.tsv',version=commit,api=4)
def cmd(*a):return sp.check_output(list(map(str,a)),text=True).strip()
def write(p,data):
    p=p.resolve()
    tmp=p.with_suffix(p.suffix+'.partial')
    tmp.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n');os.replace(tmp,p)
def verify(game):
    for c in CORE:
        f=game/c
        if not f.is_file() or f.is_symlink():raise SystemExit('缺少可读的程序文件 '+c)
    d=gc.describe(game)
    if not d:raise SystemExit('无法读取游戏信息')
    if d['title_id'] != 'CUSA03023' or d['version']!=gc.SUPPORTED_VERSION:raise SystemExit(f'需要已合并 1.09 更新的游戏，当前为 {d}')
    if not any((game/gc.CHECKED_FOLDER).glob('*.dcx')) and not any((game/gc.CHECKED_FOLDER).rglob('*.dcx')):raise SystemExit('缺少着色器')
    bad=gc.problem(game)
    if bad:raise SystemExit(gc.explain(*bad))
    print('Compatible:',d['title_id'],d['version'],d['region'],'Old Hunters:',d['old_hunters'],flush=True)
    return d,{c:bl.sha256(game/c) for c in CORE}
def prepare(game,build,hashes):
    build.mkdir(parents=True,exist_ok=True)
    assert re.search(r'#define\s+BB_RECOMP_API_VERSION\s+4u', (RT/'bbcpu/src/recomp/rc.h').read_text())
    key={'format':bl.FORMAT,'recomp':kit.version,'core':hashes,
         'annotations_sha256':bl.sha256(kit.annotations),'scan':bl.sha256(kit.bin/'scan'),'generator':bl.sha256(kit.bin/'bbrecomp')}
    bl.prepare(kit,game,build,key)
    return key
def buildlib(p,build,jobs,key):
    stamp=time.monotonic()
    sdk,platform,target='iphoneos','IOS','arm64-apple-ios26.0'
    clang=cmd('xcrun','--sdk',sdk,'--find','clang')
    args=[clang,'-target',target,'-isysroot',cmd('xcrun','--sdk',sdk,'--show-sdk-path')]
    flags=args+['-O2','-std=gnu11','-ffp-contract=off','-fno-strict-aliasing','-fvisibility=hidden','-w','-I'+str(RT/'bbcpu/src'),'-I'+str(RE/'deps/include')]
    from compile11 import prepare as headers
    header=headers(build/'tuned')
    optkey=bl.sha256(header)
    flags=flags[:len(args)]+['-O3','-I'+str(header.parent.parent)]+flags[len(args)+1:]
    if os.environ.get('BB_TUNE_A20')=='1':
        flags.append('-mtune=apple-a20')
    salt=cmd(clang,'--version')+'\n'+repr(flags)+json.dumps(key,sort_keys=True)+''.join(bl.sha256(h) for h in sorted((RT/'bbcpu/src').rglob('*.h')))+optkey
    obj=build/('obj-'+p);obj.mkdir(exist_ok=True)
    src=sorted((build/'gen').glob('recomp*.c'),key=lambda f:-f.stat().st_size)
    if p == 'ios':
        # Long LLVM register allocation passes would otherwise leave idle cores at the end.
        heavy=['recomp_0003e.c','recomp_00058.c','recomp_0003c.c']
        src.sort(key=lambda f:heavy.index(f.name) if f.name in heavy else len(heavy))
    if len(src)!=358:raise RuntimeError('Unexpected local module count')
    if not src:raise RuntimeError('no C modules')
    print('Compile',p,len(src),'files',sum(f.stat().st_size for f in src)//10**6,'MB',jobs,'workers',flush=True)
    def one(s):
        dest=obj/(s.name+'.o')
        tag=dest.with_suffix('.fp')
        fp=hashlib.sha256((salt+bl.sha256(s)).encode()).hexdigest()
        if dest.is_file() and tag.is_file() and tag.read_text()==fp:return dest
        tmp=dest.with_suffix('.tmp')
        sp.run(flags+['-c',str(s),'-o',str(tmp)],check=True)
        tmp.replace(dest);tag.write_text(fp)
        return dest
    objects=[]
    with cf.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures=[pool.submit(one,f) for f in src]
        try:
            for done in cf.as_completed(futures):
                objects.append(done.result())
                n=len(objects)
                if n%5==0 or n in (1,len(src)):print(p,n,'/',len(src),'elapsed',round(time.monotonic()-stamp),'s',flush=True)
        except BaseException:
            for future in futures:future.cancel()
            raise
    out=RT/'out'/p
    out.mkdir(parents=True,exist_ok=True)
    dest=out/'librecomp.dylib';part=out/'librecomp.partial.dylib'
    sp.run(args+['-dynamiclib','-install_name','@rpath/librecomp.dylib',*sorted(objects),'-o',part],check=True)
    info=cmd('xcrun','vtool','-show-build',part)
    if not re.search(r'platform\s+'+platform+r'\b',info) or not re.search(r'\b_bb_recomp_init\b',cmd('nm','-gU',part)):raise RuntimeError('Invalid module')
    part.replace(dest)
    report={'api':kit.api,'functions':len((build/'scan/all.txt').read_text().split()),'platform':platform,'target':target,'compiler':cmd(clang,'--version').splitlines()[0],'files':len(objects),'size':dest.stat().st_size,'seconds':round(time.monotonic()-stamp),'sha256':bl.sha256(dest),'source':key}
    report.update(optimization=[x for x in flags if x.startswith(('-O','-mtune=','-ffp','-fno-'))],
                  header=optkey, profiled=False)
    write(out/'build-report.json',report)
    print('Library ready',p,info,report['size'],'bytes',report['functions'],'function entries',flush=True)
def manifest(game,d,h):
    files={}
    for f in sorted(game.rglob('*')):
        if f.is_symlink():raise SystemExit('请移除游戏目录内的链接')
        if f.is_file() and not any(x.startswith('.') for x in f.relative_to(game).parts):
           files[str(f.relative_to(game))]=f.stat().st_size
    if not (len(files)>22000 and sum(files.values())>25*10**9):raise SystemExit('游戏目录尚未复制完整')
    lang='1'
    for k,l in [('zhocn','11'),('zhotw','10')]:
        if any(f.startswith('dvdroot_ps4/msg/'+k+'/') and v>0 for f,v in files.items()):lang=l;break
    broken=gc.broken_files(game,'dvdroot_ps4')
    if broken:raise SystemExit('损坏的 DCX 文件 '+str(broken[:5]))
    meta={'title_id':d['title_id'],'version':d['version'],'api':kit.api,'language':lang,'sizes':files,'hashes':h}
    write(RT/'out/ios/Game.json',meta)
    print('Ready: game files',len(files),sum(files.values()),'bytes, language',lang,'DCX check passed')
def main():
    if not __debug__:
        raise SystemExit("Do not disable checks (-O)")
    a=argparse.ArgumentParser()
    a.add_argument("game",type=Path)
    a.add_argument("--target",choices=["ios","gen","manifest","check"],default="check")
    a.add_argument("-j",type=int,choices=range(1,13),default=3)
    args=a.parse_args()
    game=args.game.expanduser().resolve()
    d,h=verify(game)
    build=ROOT/"private/build-ios"
    if args.target in ("gen", "ios"):
        key=prepare(game,build,h)
        if args.target=="ios":
            buildlib("ios",build,args.j,key)
    if args.target=="manifest":
        manifest(game,d,h)
if __name__=="__main__":
    main()
