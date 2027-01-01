"""Deployment microbenchmark. Input already delivered. No loading, data copies or scoring."""
import time
import tracemalloc
import numpy as np
from channel import panel
from final import models, verify
from evaluate import dump


def measure(f,frames):
    for x in frames[:50]:
        f(x)
    times = []
    for _ in range(7):
        start = time.perf_counter_ns()
        for x in frames:
            f(x)
        times.append((time.perf_counter_ns()-start)/len(frames)/1000)
    peaks = []
    for x in frames[::6]:
        tracemalloc.start()
        f(x)
        peaks.append(tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
    return dict(median_us=round(float(np.median(times)),3),max_traced_bytes=max(peaks),
                batch_us=[round(v,3) for v in times],batch_size=len(frames),peak_trials=len(peaks))


if __name__=='__main__':
    verify()
    stats = {}
    for n in (128,256):
        frames = [x for k,b in panel(48225,6) if k[0]==n for x in b]
        stats[n] = {}
        for name,f in models().items():
            res = measure(f,frames)
            stats[n][name] = res
            print(n,name,res['median_us'],res['max_traced_bytes'])
    dump('timing.json',stats)
