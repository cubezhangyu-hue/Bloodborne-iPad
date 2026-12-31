# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the offline menu font from Google Fonts Noto Sans SC, SIL OFL 1.1.
Requires fontTools 4.69.1. Supply the upstream font directory, not a platform
font. Output is the shared, static-weight 450 simplified/traditional subset.
"""
from pathlib import Path
import hashlib,sys,json,shutil
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
mini=Path(__file__).resolve().parent
if not (mini.parent/'.prepared').is_file():
    raise SystemExit('Run from the private source tree after bb.py native.')
rt=mini.parent/'bloodborne-next/runtime'
locales=rt/'gpu/shim/locales'
compiled=rt/'out/ios/gpu/generated'
def coverage():
    text='手柄位置映射校准确认取消右侧按下实体按钮复原默认互换自动标准收到底部输入游戏测试上左右下按键重置连接选择角色调整退出返回高级正方形三角形圆圈按住显示帧率灵敏度横纵向暗影操作滚动恢复选择检测到南东西北→·×□△○✕'
    for k in ['zh-CN','zh-TW']:
        text+=''.join(json.loads((locales/(k+'.json')).read_text()).values())
    for k in ['bbport_text_data.inc','bbport_trophy_data.inc']:
        f=compiled/k
        assert f.is_file()
        text+=''.join(x for x in f.read_text().splitlines() if '"zh-CN"' in x or '"zh-TW"' in x)
    for f in (rt/'gpu/shim').glob('bbport_overlay*cpp'):text+=f.read_text()
    # Include the main simplified Chinese repertoire and the punctuation used
    # by both localizations, plus traditional UI and trophy text.
    text+=''.join(bytes([h,l]).decode('gb2312','ignore') for h in range(0xb0,0xf8) for l in range(0xa1,0xff))
    return {ord(c) for c in text if 0x3000<=ord(c)<=0x9fff or 0xff01<=ord(c)<=0xffee},set(map(ord,'。，“”：、！？（）《》…·×□△○→'))
def main():
    inp=Path(sys.argv[1]); dest=mini.parent/'private'/'font-rebuild'
    dest.mkdir(exist_ok=True)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    src=inp/'noto.ttf'; license=inp/'OFL.txt'
    assert sha(src)=='a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da'
    assert sha(license)=='1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9'
    need,extra=coverage()
    source=TTFont(src,recalcTimestamp=False);cmap=set(source.getBestCmap())
    assert need<=cmap,sorted(map(chr,need-cmap))
    opts=subset.Options()
    opts.layout_features=[];opts.hinting=False;opts.recalc_timestamp=False;opts.name_IDs=[0,1,2,3,4,5,6,13,14]
    s=subset.Subsetter(options=opts)
    s.populate(unicodes=sorted((need|extra)&cmap));s.subset(source)
    f=instantiateVariableFont(source,{'wght':450},inplace=True,optimize=True)
    for r in f['name'].names:
        new={1:'Mini Menu Han',2:'Regular',3:'BBMini-MenuHan-1',4:'Mini Menu Han Regular',6:'MiniMenuHan-Regular'}.get(r.nameID)
        if new:r.string=new.encode(r.getEncoding())
    p=dest/'MenuHan.ttf'
    f.save(p)
    final=TTFont(p)
    assert need<=set(final.getBestCmap()) and 'fvar' not in final
    shutil.copyfile(license,dest/'OFL.txt')
    (dest/'FontOrigin.txt').write_text('Mini Menu Han is a weight-450 subset of Noto Sans SC, licensed under the SIL Open Font License 1.1. See OFL.txt.\nUpstream https://github.com/google/fonts/tree/main/ofl/notosanssc\nSource file NotoSansSC[wght].ttf\nSHA-256 '+sha(src)+'\n')
    print('CJK characters verified',len(need),'glyphs',len(final.getGlyphOrder()),'bytes',p.stat().st_size,'SHA256',sha(p))
if __name__=='__main__':main()
