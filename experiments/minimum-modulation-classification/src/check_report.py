"""Compare published text, tables, frozen code and links with the numerical evidence."""
from pathlib import Path
import json
import re
import hashlib
from evaluate import digest
from final import verify, CHOSEN

def read(path):
    return Path(path).read_text(encoding='utf-8')


def check_translation():
    """Trace this release back to the original seed, manifests and trial ledger."""
    original = Path('results/original')
    seed = original / 'seed.json'
    assert digest(seed) == 'a99d73170e9a54aa0109745cbc56b96557e376673451e5f6c10c41d04fa068bb'
    lock = json.loads(read(seed))
    assert lock['manifest'] == digest(original / 'manifest.json')
    lock['manifest'] = digest('results/manifest.json')
    assert lock == json.loads(read('results/seed.json'))

    # The English contract changes its own record and two nested manifest hashes.
    # verify() checks the working files. Compare all other records without edits.
    for name in ('protocol.json', 'shortlist.json', 'manifest.json'):
        before = json.loads(read(original / name))
        for row in before['files']:
            path = Path(row['path'])
            if row['path'] in ('results/protocol.json', 'results/shortlist.json'):
                archived = original / path.name
                assert row['sha256'] == digest(archived) and row['size'] == archived.stat().st_size
            elif row['path'] != 'CONTRACT.md':
                continue
            row.update(size=path.stat().st_size, sha256=digest(path))
        assert before == json.loads(read(Path('results') / name)), name
    print('verified original seed, frozen records and English contract references')


def check():
    verify()
    check_translation()
    report = read('REPORT.md')
    readme = read('README.md')
    guide = read('REPRODUCTION.md')
    main = json.loads(read('results/main.json'))
    stress = json.loads(read('results/stress.json'))
    timing = json.loads(read('results/interleaved.json'))
    peaks = json.loads(read('results/timing.json'))
    links = 0
    for doc in Path('.').glob('*.md'):
        markdown = read(doc)
        # GitHub rejects this macro even if a local TeX preview accepts it.
        assert r'\operatorname' not in markdown, f'{doc} uses an unsupported GitHub math macro'
        # Markdown unescapes a thin-space command into a literal comma.
        assert r'\,' not in markdown, f'{doc} uses spacing that changes the rendered formula'
        for href in re.findall(r'\]\(([^)]+)\)',markdown):
            if not href.startswith(('http://','https://')):
                assert Path(href.split('#')[0]).is_file(),(doc,href)
                links += 1
    code = report.split('```python\n')[1].split('```')[0]
    assert code.encode()==Path('src/rmsn.py').read_bytes()
    assert report.count('\n## ')==12
    assert 'Independently Tested' in report and 'Independently Tested' in readme
    for filename in ('main.json','main.npz','stress.json','stress.npz'):
        assert digest('results/'+filename) in guide,filename
    for p in Path('figures').glob('*.png'):
        assert p.as_posix() in report and p.stat().st_size>10000

    pct = lambda x:f"{x:.2f}%"
    for name in ('rmsn','tiny','lag','balanced','sinc','radial','moment','rings'):
        row = main[name]
        b = Path('src',name+'.py').stat().st_size
        assert b<=256
        a,l,h = row['all']['accuracy']
        r = pct(row['64QAM']['accuracy'][0])
        string = f'| {b} | {a:.2f}% [{l:.2f}, {h:.2f}] | {r} |'
        assert string in report.replace('**',''),(name,string)
        if name in ('rmsn','tiny','balanced','lag'):
            assert f'| {b} | {pct(a)} | {r} |' in readme
        if name in ('rmsn','balanced','tiny','lag','radial'):
            parts = [f"{timing[n][name]['q_us'][1]:.2f}" for n in ('128','256')]
            parts += [f"{peaks[n][name]['max_traced_bytes']:,}" for n in ('128','256')]
            assert ' | '.join(parts) in report,(name,parts)
    row = main[CHOSEN]
    for level in (5,10,15,20,25,30):
        k = str(level)
        v = [row[key]['accuracy'][0] for key in ['128/'+k,'256/'+k,k]]
        v += [main['radial'][k]['accuracy'][0]]
        a,l,h = row[k]['delta']
        fields = [f'{k} dB',*map(pct,v),f'{a:+.2f} [{l:.2f}, {h:.2f}]'.replace('-','−')]
        assert ' | '.join(fields) in report,fields
    for key in ('twice','aligned','floor','shift','severe','phase'):
        v = stress[CHOSEN][key]
        assert f"| {v['n']:,} | {pct(v['accuracy'][0])} |" in report
    for field in ('n','hits','wins','losses'):
        assert f"{row['all'][field]:,}" in report
    for x in (row['confusion'][4][4],row['confusion'][4][5],row['all']['wins']-row['all']['losses']):
        assert f'{x:,}' in report
    ledger = [json.loads(line) for line in read('experiments.jsonl').splitlines()]
    for v in ledger:
        if v['status']=='planned':
            assert v['evaluator_revision']==digest('results/original/protocol.json')
            script = Path(v['command'].split()[1])
            src = script.read_bytes()
            if v['trial_id']=='B':
                src = src.replace(b'else 1+(h(4)<={l(-v)})',b'else 1 if h(4)>{l(-v)} else 2')
            assert hashlib.sha256(src).hexdigest()==v['candidate_revision'],v['trial_id']
        else:
            assert all(Path(p).is_file() for p in v['evidence'])
    print(f'checked {links} relative links, tables, code, replay hashes and {len(ledger)//2} trial file identities')


if __name__=='__main__':
    check()
