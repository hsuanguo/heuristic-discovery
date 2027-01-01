"""Interleave warm batches to spread timing fluctuations across algorithms."""
import time
import numpy as np
from channel import panel
from final import verify, models
from evaluate import dump


def main():
    verify()
    frames = {128:[],256:[]}
    for (n,*_),batch in panel(48225,6):
        frames[n].extend(batch)
    methods = models()
    order = [(n,m) for n in frames for m in ('rmsn','radial','balanced','lag','tiny','sinc')]
    elapsed = {n:{m:[] for k,m in order if k==n} for n in frames}
    rng = np.random.default_rng(7103)
    for round_id in range(22):
        rng.shuffle(order)
        for n,k in order:
            f = methods[k]
            start = time.perf_counter_ns()
            for x in frames[n]:
                f(x)
            us = (time.perf_counter_ns()-start)/len(frames[n])/1000
            if round_id:
                elapsed[n][k].append(round(us,3))
    for n in elapsed:
        for k,batches in elapsed[n].items():
            q = np.round(np.quantile(batches,[.25,.5,.75]),3).tolist()
            print(n,k,q)
            elapsed[n][k] = dict(q_us=q,batch_size=len(frames[n]),us=batches)
    dump('interleaved.json',elapsed)


if __name__=='__main__':
    main()
