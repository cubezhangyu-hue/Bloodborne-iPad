# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate variants of a single static game function for the user's local LOD settings.
An alternative is usable only when the runtime verifies the *whole* function
against the corresponding unmodified compiler-produced entry. Inputs stay private."""
from pathlib import Path
import re,os,hashlib,subprocess as sp,struct,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1];rt=root/'bloodborne-ios/runtime'
offset=0x1d6f9d0
def clone_image(src,out):
    if out.exists():out.unlink()
    import shutil
    shutil.copyfile(src,out)
def patch(elf,where,buf):
    with elf.open('r+b') as f:
        assert f.read(6)==b'\x7fELF\x02\x01'
        f.seek(32);phoff=struct.unpack('<Q',f.read(8))[0]
        f.seek(54);size,n=struct.unpack('<HH',f.read(4))
        for i in range(n):
            f.seek(phoff+size*i)
            typ,flags,off,va,pa,length,mem,align=struct.unpack('<IIQQQQQQ',f.read(56))
            if typ==1 and va<=where and where+len(buf)<=va+length:
                f.seek(off+where-va);src=f.read(len(buf))
                assert src!=buf and flags&1
                f.seek(off+where-va);f.write(buf);return
    raise ValueError('not in the expected segment')
def parts(build,stage,name,values):
    base=build/'image.elf'
    image=stage/(name+'.elf')
    clone_image(base,image)
    target=stage/(name+'.c')
    try:
        for pos,data in values:patch(image,pos,data)
        sp.run([rt/'recomp/out/recomp/bbrecomp',image,build/'scan/functions.tsv',target,hex(offset)],
            env={**os.environ,'BB_JIT':'0','BB_RECOMP_ANNOTATIONS':str(rt/'recomp/annotations/functions.tsv')},check=True)
    finally:
        image.unlink(missing_ok=True)
    return target
def prepare_images(build,stage):
    table=ET.parse(rt/'patches/Bloodborne.xml')
    modes={}
    for k in [2,1,-2]:
        matches=[x for x in table.iter('Metadata') if x.get('Name','').startswith('Model LOD '+str(k)+' (')]
        assert len(matches)==1
        lines=list(matches[0].iter('Line'))
        assert len(lines)==1 and lines[0].get('Type')=='bytes'
        p=lines[0]
        pos=int(p.get('Address'),0)-0x400000
        data=bytes.fromhex(p.get('Value'))
        assert offset<=pos and pos+len(data)<=offset+1805 and len(data)==6
        modes[k]=(pos,data)
        name='local_lod_'+('m2' if k==-2 else str(k))
        parts(build,stage,name,[(pos,data)])
    return modes
def compile_variants(build,stage,objects,args,flags):
    # The stock entry and addresses always remain available. The ordinary
    # loader still has final say on the full function, including any part
    # changed independently by another setting.
    stage.mkdir(exist_ok=True)
    modes=prepare_images(build,stage)
    table=(build/'gen/recomp.c').read_text()
    marker='static const RcFunction table[] = {'
    assert table.count(marker)==1
    literal='    {0x'+format(offset,'x')+','
    start=table.index(marker)
    i=table.index(literal,start)
    assert table.count(literal)==1
    index=table.count('\n',start,i)-1
    original=table[i:].splitlines()[0].strip()[:-1]
    assert f'f_{offset:x}, &d_{offset:x}' in original
    print('Static entries, LOD slot',index)
    extra=[]
    selectors=[]
    for k,(pos,code) in modes.items():
        name='local_lod_'+('m2' if k==-2 else str(k))
        decl=(stage/(name+'.c')).read_text()
        entry=next(x.strip()[:-1] for x in decl.splitlines() if x.startswith(literal))
        assert ('0x%x, 1805,' % offset) in entry and entry!=original and f'f_{offset:x}, &d_{offset:x}' in entry
        func=f'{name}_submit'
        variant=entry.replace('f_'+format(offset,'x')+',',func+',')
        assert func in variant
        source=next(stage.glob(name+'_*.c'))
        out=stage/(name+'.o')
        sp.run(args+flags+['-Df_'+format(offset,'x')+'='+func,'-c',source,'-o',out],check=True)
        objects.append(out)
        extra.append('void '+func+'(BbCpu *);')
        line='static const unsigned char '+name+'_pattern[]={' + ','.join(str(x) for x in code) + '};'
        extra.append(line)
        selectors.append('if (memcmp((const void *)(uintptr_t)(api->image_base+'+hex(pos)+'ull),'+name+'_pattern,sizeof('+name+'_pattern))==0) { table['+str(index)+']=(RcFunction)'+variant+'; fprintf(stderr,"BB Mini: native model entry LOD '+str(k)+'\\n"); }')
    lead='#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n'+'\n'.join(extra)+'\n'
    table=table.replace(marker,lead+'static RcFunction table[] = {')
    assert table.count('    return table;')==1
    init='\n    table['+str(index)+']=(RcFunction)'+original+';\n'
    init+='    if(api && api->version == BB_RECOMP_API_VERSION && api->image_base && !(getenv("BB_MINI_VERIFY") && getenv("BB_MINI_LOD_INTERP") && *getenv("BB_MINI_LOD_INTERP")==\'1\')) {\n        '
    init+='\n        '.join(selectors)+'\n    }\n'
    table=table.replace('    return table;',init+'    return table;')
    source=stage/'dispatch.c';dest=stage/'dispatch.o'
    source.write_text(table)
    sp.run(args+flags+['-c',source,'-o',dest],check=True)
    idx=next(i for i,k in enumerate(objects) if k.name=='recomp.c.o')
    objects[idx]=dest
    return dict(lod_settings=sorted(modes),entry_offset=hex(offset),entry_slot=index,table_source=hashlib.sha256(source.read_bytes()).hexdigest())
