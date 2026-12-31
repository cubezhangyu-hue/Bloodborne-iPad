# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import hashlib,json,time,os
os.umask(0o077)
w=Path(__file__).resolve().parents[1]; g=Path(os.environ['BB_GAME_PATH'])
out=w/'bloodborne-ios/runtime/out/ios'
manifest=json.loads((out/'Game.json').read_bytes())
files=manifest['sizes']
assert len(files)>22000
sha={}
start=time.monotonic()
n=0
for i,(name,size) in enumerate(sorted(files.items())):
 f=g/name
 assert f.is_file() and not f.is_symlink() and f.stat().st_size==size
 with f.open('rb') as s: sha[name]=hashlib.file_digest(s,'sha256').hexdigest()
 n+=size
 if i%3000==0:print('Hashed',i,'files,',round(n/1e9,1),'GB',int(time.monotonic()-start),'s')
for k,v in manifest['hashes'].items():assert v==sha[k]
(out/'CheckFiles.json').write_text(json.dumps(sha,separators=(',',':'),ensure_ascii=False))
print('Local game content SHA-256 complete:',len(sha),n)
