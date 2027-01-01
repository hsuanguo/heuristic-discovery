"""Sensitivity of the published zero-miss decision to additional random draws."""
from experiment import *
from summarize import boundary
if __name__=='__main__':
    cut=boundary('main'); pending=[]
    for a,s,gaps in primary:
        m=cut[a,s/1000]
        locked=round(1000*m['SoftBox'][0])
        peak=round(1000*max(m['ML'][0],m['UE'][0]))
        for d in gaps:
            if locked-2*gaps.step<=d<=peak+2*gaps.step and d!=locked:
                for rep in (1,2,3):
                    pending.append((a,s,d,'disk',288,rep,False))
    print('extra cells',len(pending),flush=True)
    run('near',pending)
