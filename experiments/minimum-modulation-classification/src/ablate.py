"""Three one-change diagnostics on the selected source, no threshold re-fitting."""
from pathlib import Path
from common import export

CHANGES = {
    'dc': ('abs(fft.fft(exp(k*angle(x))*r*r,512)).max()', 'abs(sum(exp(k*angle(x))*r*r))'),
    'spread': ('std(r*r)-2.7*std(r)>-.256','std(r)<.266'),
    'fixed': ('/len(x)**.5\n return 0 if h(2j)>6 else 1+(h(4j)<3.5)',
              '/len(x)\n return 0 if h(2j)>.5 else 1+(h(4j)<.29)'),
}


if __name__=='__main__':
    code = Path('src/rmsn.py').read_text(encoding='ascii')
    for name,(old,new) in CHANGES.items():
        assert code.count(old)==1
        size = export(name,code.replace(old,new))
        print(name,size)
        assert size<=256
