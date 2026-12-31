# SPDX-License-Identifier: GPL-3.0-or-later
"""Make an isolated local A/B variant, with exact checks on both input polling loops.
Never changes the installed application's executable or the user's original inputs."""
from pathlib import Path
import hashlib,subprocess as sp,json,sys,os,re,time,shutil
root=Path(__file__).resolve().parents[1]
rt=root/'bloodborne-ios/runtime'
def sha(data):return hashlib.sha256(data).hexdigest()
def sha_file(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def command(*a):return sp.check_output(a,text=True).strip()
def tune(s):
    lines=s.splitlines(keepends=True)
    def locate(start,count,digest):
        i=next(i for i,x in enumerate(lines) if x.startswith('L_'+start+':'))
        if sha(''.join(lines[i:i+count]).encode())!=digest:raise ValueError('Unsupported generated source at '+start)
        return i
    first=locate('21b8890',4,'d125b58f3c2d1085a01de7709ec2a971c7bb58437df2a9ad3dd97d6ff1c5f02e')
    second=locate('21b8960',3,'d27cb16c233accf519aa46fa11f0dd17f8b0449766e379178c31fc5c08dd0387')
    a=next(i for i,x in enumerate(lines) if 'void f_21b8710(BbCpu *c) {' in x)
    assert a<first<second<a+250
    lines[a]+='    unsigned mini_wait_count=0; uint32_t mini_observed=0; const unsigned mini_mode=__atomic_load_n(&mini_pause_policy,__ATOMIC_ACQUIRE);\n'
    lines[first]=lines[first].replace('fk = FK_SUB;', 'mini_observed=(uint32_t)b; fk = FK_SUB;')
    assert 'mini_observed' in lines[first]
    for i,label,params in [(first+3,'21b8890','r[15],mini_observed'),(second+2,'21b8960','r[6],(uint32_t)r[7]')]:
        literal='goto L_'+label+';'
        assert lines[i].count(literal)==1
        lines[i]=lines[i].replace(literal,'{ mini_pause(mini_mode,&mini_wait_count,'+params+'); '+literal+' }')
    return '#include "queue-wait.h"\n'+''.join(lines)
def main(base,lod=False):
    assert base in ('ios',)
    stamp=time.monotonic()
    report=json.loads((rt/'out'/base/'build-report.json').read_text())
    manifest=json.loads((rt/'out/ios/Game.json').read_text())
    h=sha_file(Path(os.environ['BB_GAME_PATH'])/'eboot.bin')
    assert h==manifest['hashes']['eboot.bin']
    build=root/'private'/'build-ios'
    gen=build/'gen'
    obj=build/('obj-'+base)
    scratch=build/('variant-'+base)
    scratch.mkdir(exist_ok=True)
    affected='recomp_0010d.c'
    newsource=scratch/affected
    newsource.write_text(tune((gen/affected).read_text()))
    objects=sorted(obj.glob('recomp*.c.o'))
    assert len(objects)==report['files'] and len(objects)==len(list(gen.glob('recomp*.c')))
    module=scratch/(affected+'.o')
    clang=command('xcrun','--sdk','iphoneos','--find','clang')
    args=[clang,'-target','arm64-apple-ios26.0','-isysroot',command('xcrun','--sdk','iphoneos','--show-sdk-path')]
    flags=['-O2','-std=gnu11','-ffp-contract=off','-fno-strict-aliasing','-fvisibility=hidden',
           '-Werror=ignored-attributes','-Werror=unknown-attributes','-I'+str(rt/'bbcpu/src'),
           '-I'+str(rt/'recomp/deps/include'),'-I'+str(root/'mini')]
    sp.run(args+flags+['-c',newsource,'-o',module],check=True)
    idx=objects.index(obj/module.name)
    objects[idx]=module
    if lod:
        from lodvariants import compile_variants
        extra=compile_variants(build,scratch/'model',objects,args,flags)
        report.update(extra)
    out=rt/'out'/(base+('-lod' if lod else '-tune'))
    out.mkdir(exist_ok=True)
    part=out/'librecomp.partial.dylib'
    dest=out/'librecomp.dylib'
    sp.run(args+['-dynamiclib','-install_name','@rpath/librecomp.dylib',*objects,'-o',part],check=True)
    assert 'platform IOS' in command('xcrun','vtool','-show-build',part)
    assert '_bb_recomp_init' in command('nm','-gU',part)
    part.replace(dest)
    report.update(size=dest.stat().st_size,sha256=sha_file(dest),seconds=round(time.monotonic()-stamp),
                  variant='bounded-job-wait',changed_file=module.name,changed_file_optimization='-O2',
                  base_sha256=report['sha256'],header_sha256=sha_file(root/'mini/queue-wait.h'))
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Variant',base,len(objects),report['size'],report['seconds'],report['sha256'][:12])
if __name__=='__main__':main(sys.argv[1],'--lod' in sys.argv[2:])
