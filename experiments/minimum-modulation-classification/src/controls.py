"""Negative controls and independent direct-DFT verification on development data."""
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from channel import constellation, cells, simulate, pulse
from evaluate import run, load, summarize
from final import models, CHOSEN
from readable import explain, tiny_reference


def rejected(fn):
    try:
        fn()
    except (ValueError, RuntimeError, FloatingPointError):
        return
    raise AssertionError('negative control unexpectedly accepted')


def main():
    assert len(list(cells()))==144 and len(list(cells(True)))==156
    for j,n in enumerate((2,4,8,16,64,256)):
        c = constellation(j)
        assert len(set(c))==n and abs(c.mean())<1e-12
        assert abs(np.mean(abs(c)**2)-1)<1e-12
    assert np.allclose(pulse(np.arange(-5.,6.)),np.eye(11)[5])
    x = np.ones(128,complex)
    for p in [-1,6,True,1.,None,np.nan,np.inf,np.array([1]),np.array(0),np.bool_(1)]:
        rejected(lambda: run(lambda z:p,x))
    rejected(lambda: run(lambda z:z.fill(0),x))
    def crash(z):
        raise RuntimeError('deliberate')
    rejected(lambda: run(crash,x))
    for p in (np.zeros((1,143,4),int),np.zeros((1,144,1),int),np.full((1,144,4),-1),
              np.full((1,144,4),np.nan)):
        rejected(lambda: summarize(p,['bad'],'bad'))
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'over.py'
        path.write_bytes(b' '*257)
        rejected(lambda:load(path))
    print('negative controls passed: 10 labels, write, crash, four bad panels, oversize')
    m = models()
    assert Path('src/rmsn.py').stat().st_size==256 and Path('src/tiny.py').stat().st_size==154
    for n in (128,256):
        for raw in (np.eye(1,n,dtype=complex).ravel(),np.ones(n,complex)):
            for f in m.values():
                run(f,raw)
        for bad in (np.zeros(n),np.ones(n+1),np.full(n,np.nan),np.full(n,np.inf)):
            rejected(lambda:explain(bad))

    total = 0
    for key in cells():
        # Same dev cell RNG and batch size as the development panel.
        for x in simulate(21811,128,*key)[:2]:
            pred = {k:run(f,x) for k,f in m.items()}
            assert pred=={k:run(m[k],x) for k in reversed(m)}
            assert pred[CHOSEN]==explain(x,direct=True)[0]==explain(x)[0]
            assert pred['tiny']==tiny_reference(x)
            for z in (x*2.5*np.exp(1.07j),x.conj(),x[::-1]):
                for k in (CHOSEN,'tiny'):
                    assert pred[k]==run(m[k],z)
            # Modulating by an integer bin permutes the entire spectrum.
            z = x*np.exp(2j*np.pi*37*np.arange(len(x))/512)
            assert run(m[CHOSEN],z)==pred[CHOSEN]
            total += 1
    print(f'passed {total} frames: direct DFT vs FFT, tiny scores, order, gain/phase, conjugate, reverse, bin shift')
    for n in (128,256):
        # Clean BPSK with a nonzero frequency. A DC-only test must fail.
        x = (-1.)**np.arange(n)*np.exp(2j*np.pi*np.arange(n)/16)
        assert run(m[CHOSEN],x)==0 and run(m['dc'],x)!=0
    print('CFO regression passed for both lengths')


if __name__=='__main__':
    main()
