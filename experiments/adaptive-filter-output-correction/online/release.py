"""Build reproducible local ZIPs without raw recordings or proprietary runtime files."""
import zipfile,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'runs'
SLUG='adaptive-filter-output-correction'
KIT='closed.py tube.py direction.py prefix.py prefix.mjs cap.mjs cap.py integer.py lattice.py test_lattice.py precision.py PRECISION.md queries.py variation.py switches.py delay.py frontier.py demo.py demo.mjs GUIDE.md THEORY.md CALIBRATION.md BOUNDARY.md DYNAMIC.md PRIOR_ART.md bridge.py stack.py folds.py history.py results/accounting.json'.split()
def needed():
    files={f for f in HERE.rglob('*') if f.is_file() and f.suffix in
            {'.py','.mjs','.md','.sha256','.json','.jsonl','.gz','.txt','.log','.png','.html'} and
            (f.parent==HERE or f.relative_to(HERE).parts[0] in ('figures','results','output'))}
    files.add(HERE/'output/pdf'/f'{SLUG}-en.pdf')
    for lock in (HERE/'results').glob('*.lock.json'):
        for rec in json.loads(lock.read_text('utf8'))['files']:
            if rec['path']=='online/closed_dev.py':continue
            files.add(HERE.parent/rec['path'])
    files.add(HERE.parent/'mismatch/certificate/REPORT.md')
    for name in ('check_run.py','freeze.py'):
        files.add(ROOT/'skills/heuristic-discovery/scripts'/name)
    return {p.relative_to(ROOT).as_posix():p for p in files}
def write(filename,items):
    OUT.mkdir(exist_ok=True)
    sha=[]
    with zipfile.ZipFile(filename,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for k in sorted(items):
            data=items[k].read_bytes()
            sha.append(hashlib.sha256(data).hexdigest()+'  '+k)
            info=zipfile.ZipInfo(k)
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
        z.writestr(zipfile.ZipInfo('SHA256SUMS.txt'),('\n'.join(sha)+'\n').encode())
    verify(filename)
    print(filename.name,len(items),filename.stat().st_size,hashlib.sha256(filename.read_bytes()).hexdigest())
def verify(filename,extract=None):
    with zipfile.ZipFile(filename) as z:
        entries={s[66:]:s[:64] for s in z.read('SHA256SUMS.txt').decode().splitlines()}
        assert len(entries)+1==len(z.namelist())
        for k,v in entries.items():
            assert '..' not in Path(k).parts and not Path(k).is_absolute()
            assert hashlib.sha256(z.read(k)).hexdigest()==v
        if extract:
            extract.mkdir(parents=True,exist_ok=False)
            z.extractall(extract)
if __name__=='__main__':
    if '--stage' in sys.argv:
        archive=OUT/'online-proof-audit-only.zip'
        write(archive,needed());verify(archive,OUT/'online-proof-audit-only')
    else:
        write(OUT/f'{SLUG}-evidence.zip',needed())
        write(OUT/f'{SLUG}-kit.zip',{name:HERE/name for name in KIT})
        if '--unpack' in sys.argv:
            for label in ('kit','evidence'):
                arch=OUT/f'{SLUG}-{label}.zip'
                verify(arch,arch.with_suffix(''))
