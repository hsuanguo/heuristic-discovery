"""Secondary operating point with an explicit per-class tradeoff. Only thresholds change."""
from pathlib import Path
from common import np, table, literal as L, export, finish, validate
from combine import signal


def search():
    y,p,q,r = table('fit',signal)
    active = (p<=.5)&((r*r).std(1)<=2.7*r.std(1)-.256)
    cuts = np.arange(-100,21)*.00025
    low = np.sinc(3.5*r).mean(1)[:,None]<cuts
    mid = np.sinc(6.9*r).mean(1)[:,None]<cuts
    t = (low.T@((y==3)&active).astype(float))[:,None]
    u = (~low).T.astype(float)@(mid & ((y==4)&active)[:,None])
    v = (~low).T.astype(float)@(~mid & ((y==5)&active)[:,None])
    worst = np.minimum(np.minimum(t,u),v)
    total = t+u+v
    body = Path('src/sinc.py').read_text(encoding='ascii')
    options = []
    for i,j in np.ndindex(total.shape):
        code = body.replace('<-.015','<'+L(cuts[i])).replace('<-.004)','<'+L(cuts[j])+')')
        if len(code)<=256:
            options.append((int(worst[i,j]),int(total[i,j]),-len(code),code))
    low, combined, _, code = max(options)
    print(low,combined,code)
    export('balanced',code)
    validate('balance_dev',['sinc','balanced'],'sinc')
    finish('balance_fit.json',dict(eligible=len(options),tested=total.size,worst=low,qam_correct=combined,code=code))


if __name__=='__main__':
    search()
