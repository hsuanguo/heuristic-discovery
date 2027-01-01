import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
m=json.loads((root/'results/match_manifest.json').read_text())
h=json.loads((root/'results/match_hashes.json').read_text())
assert {x['path'] for x in h}=={rel for files in m['scenes'].values() for rel,n in files}
for x in h:
 assert hashlib.sha256((root/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
print('Verified',len(h),'match files')
