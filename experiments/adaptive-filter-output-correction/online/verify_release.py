"""Read-only checks of the reported arithmetic, links, file manifest and executable examples."""
from study import *
from audit_locks import verify
from accounting import account,data
from scale_check import compute
from release import KIT
import math,re,ast
import numpy as np

def checks():
    verify()
    assert account()==read(D/'accounting.json')
    assert compute()==read(D/'midpoint.json')
    dyn=read(D/'dynamic.json');pre=read(D/'prefix-final.json')
    text=(HERE/'REPORT.md').read_text('utf8')
    assert re.findall(r'^## (.*)$',text,flags=re.M)==['Abstract','Problem','Related Work','Method','Experimental Setup','Results','Ablation Study','Limitations','Discovery Process','Human–AI Collaboration','Reproducibility','Conclusion']
    from paired_baselines import get_rows, get_diagnostics, summarize, RESULT
    result=read(RESULT)
    assert result==summarize(get_rows(),get_diagnostics())
    first=text.split('## Problem')[0]
    results=text.split('## Results')[1].split('## Ablation Study')[0]
    for key in ('guard','clip','center','nlms002','mix','weak','cap','rls','mid'):
        m=key=='mid'
        row=result['weak_midpoint'] if m else result
        rms=row['mean_group_rms'] if m else row['mean_group_rms'][key]
        g=row['gain_db'] if m else row['gain_db'][key]
        missed=0 if m else row['prefix_details'][key]['any_energy_shortfall']
        lost=0 if m else row['any_losing_prefix'][key]['count']
        n=3 if m else 2
        cell=f"| {rms:.5f} | {g['mean']:.{n}f} [{g['low']:.{n}f}, {g['high']:.{n}f}] | {lost} / 512 | {missed} / 512 |"
        assert cell in results.replace('**',''),(key,cell)
        if key in ('guard','rls','weak','mid','clip'):
            assert cell in first.replace('**',''),(key,cell)
        if key!='guard':
            diff=row['guard_minus_db'] if m else row['guard_minus_method_db'][key]
            if key not in ('mix','cap'):
                assert f"{diff['mean']:+.2f} dB [{diff['low']:.2f}, {diff['high']:.2f}]" in results
    rls=result['prefix_details']['rls']
    assert result['guard_higher_mse_count']['rls']==512
    assert (rls['losing_prefixes'],rls['last_losing_prefix'])==(47,4)
    assert f"{rls['peak_excess_max']:.8f}"=='0.00004321'
    assert f"{rls['peak_excess_median_if_lost']:.8f}"=='0.00000264'
    assert result['prefix_details']['weak']['final_energy_shortfall']==503
    assert result['any_losing_prefix']['weak']['count']==0
    assert result['prefix_details']['guard']['any_energy_shortfall']==0
    assert 5.1166<result['weak_midpoint']['gain_db']['mean']<7.0325
    assert all(s in first for s in ('3.23 dB','2.71 dB','10.61 dB','14.41 dB','14.13 dB','retrospective reanalysis'))
    links=0
    for f in HERE.glob('*.md'):
        source=f.read_text('utf8')
        assert source.count('```')%2==0 and source.count('$$')%2==0 and '\ufffd' not in source
        for target in re.findall(r'\]\(([^)]*)\)',source):
            if target.startswith(('https://','http://','#')):continue
            real=(f.parent/target.partition('#')[0]).resolve()
            assert real.is_file(),(f.name,target)
            if f.name in KIT:assert real.relative_to(HERE).as_posix() in KIT,(f.name,target)
            links+=1
    print('Existing Markdown targets',links)
    for f in HERE.glob('*.py'):ast.parse(f.read_text('utf8'),filename=str(f))
    for f in HERE.glob('*.mjs'):subprocess.run(['node','--check',str(f)],check=True)
    Drows=data('dynamic');Prows=data('prefix-final')
    assert len(Drows)==len(Prows)==512
    assert all(not row['bad'] for row in Prows)
    assert sum(bool(row['integer']) for row in Prows)==128
    for name in dyn['rates']:
        for key,report in dyn['rates'][name].items():
            assert sum(r[name][key]>.05 for r in Drows)==report['count']
            if name=='motion' and key!='true':
                token=f"{report['count']} / 512 · {report['mean']*100:.2f}% | [{report['low']*100:.2f}, {report['high']*100:.2f}] | {dyn['panel'][name][key]['mean']:.5f}"
                assert token in text,token
        assert all(t[name]['tv']<=t[name]['true']+1e-8 for t in Drows)
        assert all(t[name]['after']**2+t[name]['tv']**2<=t[name]['true']**2+1e-8 for t in Drows)
        assert all(t[name]['true']>.05 for t in Drows) if name!='zero' else all(t[name]['true']==0 for t in Drows)
    for name in Prows[0]['full']:
        vals=[r['full'][name] for r in Prows]
        group=pre['panel']['full.'+name]
        for i,key in enumerate(('base','clip','center','mix','guard','cap','weak')):
            if i==0 or key not in group:continue
            m=math.fsum(10*math.log10(v['mse'][0]/v['mse'][i]) for v in vals)/512
            assert abs(m-group[key]['mean'])<1e-10
            if name=='ordinary' or key=='guard':
                token=f"{m:.2f} [{group[key]['low']:.2f}, {group[key]['high']:.2f}]"
                assert token in text,(name,key,token)
        if name!='surprise':
            for v in vals:
                assert v['bound']<=math.sqrt(v['mse'][0])+1e-8
                assert v['effort']-1e-8<=v['saving']<=v['mse'][0]-v['mse'][4]+1e-8
                assert v['lost'][4]<=1e-8 and v['lost'][5]<=1e-8
        assert all(v['limit']<=.05+1e-12 and v['model']<=1e-8 for v in vals)
    for r in Prows:
        left,right=(r['full'][j] for j in ('declared','surprise'))
        assert left['mse'][0]==right['mse'][0] and left['mse'][2:4]==right['mse'][2:4]
    for k,s in pre['adc'].items():
        v=s['avg']['gain']
        token=f"| {k} | {v['mean']:.2f} [{v['low']:.2f}, {v['high']:.2f}] | {s['avg']['rate']['mean']*100:.2f}% | {s['bits']} | {s['bad']['count']} / 128 |"
        assert token in text,token
    voice=read(D/'voice.accounting.json')
    assert voice['origin']==hashlib.sha256((D/'voice.jsonl.gz').read_bytes()).hexdigest()
    assert voice['audit']==hashlib.sha256((HERE/'audit_voice.py').read_bytes()).hexdigest()
    for r in voice['cases'].values():
        token=f"| {r['guard']:.2f} | {r['worse']} | {r['negative']} | {r['bad']} | {r['overshoot']} |"
        assert token in text,token
    for n in ('prefix.mjs','cap.mjs','integer.py'):assert f'{(HERE/n).stat().st_size:,} bytes' in text
    for k,metric in read(D/'timing.json').items():
        if isinstance(metric,dict):
            for i in ('median','p90'):assert f'{metric[i]:.2f}' in text
    for n in ('dynamic','prefix-final'):
        h=hashlib.sha256((D/(n+'.lock.json')).read_bytes()).hexdigest()
        assert h in (HERE/'REPRODUCTION.md').read_text('utf8')
    print('Raw counts, paired log ratios, switch and variation bounds, calibration and ADC, exposure and scope checks passed.')

def demos():
    # Check the two source examples shipped in GUIDE.md on matched and degenerate fixtures.
    from arena import cal
    from prefix import PrefixGuard
    from cap import Limited
    from closed import tube2
    from switches import single,xy
    from variation import correct
    snippets=re.findall(r'```python\n(.*?)```',(HERE/'GUIDE.md').read_text('utf8'),re.S)
    assert len(snippets)==2
    # Inspect that the printed examples are the selected functions and have no top-level calls.
    funcs={}
    for snippet in snippets:
        parsed=ast.parse(snippet)
        assert all(isinstance(k,(ast.Import,ast.ImportFrom,ast.FunctionDef)) for k in parsed.body)
        assert all(k.name in ('protect','inspect_window') for k in parsed.body if isinstance(k,ast.FunctionDef))
        exec(compile(parsed,'GUIDE.md','exec'),funcs)
    run=funcs['protect']
    null=np.zeros(128)
    assert list(run(null,null,[(0.,1.)],0.,0.))==[(1.,0.,0.)]
    assert list(run(null,null,[(0.,1.)],None,None))==[(1.,0.,0.)]
    f=funcs['inspect_window']([1,1,1],[0,1,0],2,m=1)
    assert abs(f[0]-math.sqrt(1/6))<1.e-12 and f[1].energy<1.e-18
    r,reg,u,v,d=cal(read(D/'prefix-final.seed.json')['seed'],0)
    stream=list(zip(u[:16],d[:16]))
    s1=list(run(u,d,stream,0,0))
    s2=list(run(u,d,stream[:7]+[(999.,-99.)]*9,0,0))
    s3=list(run(u,d,stream[:7],0,0))
    assert s1[:7]==s2[:7]==s3
    for name,cmd in [('demo.py',[sys.executable,'-B','-X','utf8']),('demo.mjs',['node']),('precision.py',[sys.executable,'-B','-X','utf8']),('test_lattice.py',[sys.executable,'-B','-X','utf8'])]:
        subprocess.run(cmd+[name],check=True,stdout=subprocess.PIPE,cwd=HERE)
    print('Guide and example assertions passed, including the raw continuation and abstention.')
def document():
    from pypdf import PdfReader
    from PIL import Image
    figs=set(re.findall(r'!\[.*?\]\((figures/.*?)\)', (HERE/'REPORT.md').read_text('utf8')))
    assert len(figs)==7 and len(list((HERE/'figures').glob('*.png')))==7
    for name in figs:
        with Image.open(HERE/name) as f:
            assert f.width==1600 and f.height>0
    urls=(
        'https://www.lamda.nju.edu.cn/liyf/paper/aaai17-safer-supplemental-materials.pdf',
        'https://proceedings.mlr.press/v130/sabag21a.html',
        'https://arxiv.org/abs/2409.16041',
        'https://marco-campi.unibs.it/pdf-pszip/TAC-confidence%20set-TF.pdf',
    )

    english=HERE/'output/pdf/adaptive-filter-output-correction-en.pdf'
    report=PdfReader(english)
    assert report.root_object.get('/Lang')=='en'
    assert len(report.pages)==10 and len(report.outline)==10
    anchors=('cumulative squared-error guarantee', 'm + K + 1', 'G ≥ E + 2(H - C)',
             '47 losing prefixes', '1.51 dB', '0.01789', '1.87 dB', '337',
             '20201 / 65536', '22 synthetic records and one speech record')
    links=[]
    for i,page in enumerate(report.pages):
        txt=' '.join(page.extract_text().split())
        assert f'{i+1:02d} / 10' in txt and anchors[i] in txt,(i,anchors[i])
        assert not re.search(r'[\ufffd\u4e00-\u9fff]',txt)
        links.extend(r.get_object()['/A']['/URI'] for r in page.get('/Annots',[]))
        if i==0:
            check_front_table(txt)
    assert sorted(links)==sorted(urls)
    print('English PDF checked.',hashlib.sha256(english.read_bytes()).hexdigest())


def check_front_table(text):
    stats=read(D/'paired-baselines.json')
    methods={'rls':'Recursive least squares (RLS)', 'weak':'Weaker constraint',
             'guard':'Proposed correction', 'mid':'Midpoint of weak rule and NLMS',
             'clip':'Pointwise projection'}
    for key,label in methods.items():
        if key=='mid':
            mid=stats['weak_midpoint']
            gain,rms=mid['gain_db'],mid['mean_group_rms']
            # Halving a displacement with G >= 0 guarantees G >= E.
            assert stats['any_losing_prefix']['weak']['count']==0
            lost=short=0
            n=3
        else:
            gain,rms=stats['gain_db'][key],stats['mean_group_rms'][key]
            lost=stats['any_losing_prefix'][key]['count']
            short=stats['prefix_details'][key]['any_energy_shortfall']
            n=2
        cell=(f"{label} {rms:.5f} {gain['mean']:.{n}f} "
              f"[{gain['low']:.{n}f}, {gain['high']:.{n}f}] {lost} {short}")
        assert cell in text,cell
    assert all(s in text for s in ('3.23 dB','2.71 dB','10.61 dB','14.41 dB','14.13 dB'))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    checks();demos();document()
