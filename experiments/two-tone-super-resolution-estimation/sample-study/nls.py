"""Post-hoc variable projection control for sample-study/run.py. See nls.md for replay."""
import csv
import ctypes as ct
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from bench import synth
from diskq import estimate as diskq

lib = ct.CDLL(str(Path(__file__).with_name('nls_core.so')))
lib.nls.argtypes = [ct.c_int]*3 + [ct.c_void_p]*3
lib.nls.restype = None


def batches(block):
    """Same data, seed pairs, order and batch sizes as run.py."""
    rng = np.random.default_rng(2210030000 + block)
    gaussian = np.random.default_rng(2210090000 + block)
    for j in range(0, 5000, 512):
        n = min(512, 5000-j)
        state = rng.bit_generator.state
        y, truth, _, ratio, radius = synth(rng, n, 55, '200')
        replay = np.random.default_rng(0)
        replay.bit_generator.state = state
        for _ in range(3):
            replay.random(n)
        amps = np.exp(2j*np.pi*replay.random((n,2)))
        amps[np.arange(n), replay.integers(0,2,n)] *= ratio
        clean = sum(amps[:,k,None] * np.exp(2j*np.pi*truth[:,k,None]*np.arange(55)) for k in (0,1))
        disk = radius[:,None]*np.sqrt(replay.random(y.shape))*np.exp(2j*np.pi*replay.random(y.shape))
        np.testing.assert_array_equal(clean + disk, y)
        noise = .5*radius[:,None]*(gaussian.normal(size=y.shape)+1j*gaussian.normal(size=y.shape))
        yield y, clean+noise, truth


def esprit(y):
    H = np.lib.stride_tricks.sliding_window_view(y,28,axis=1)
    R = H @ H.conj().transpose(0,2,1)
    R += R[:,::-1,::-1].conj()
    U = np.linalg.eigh(R)[1][:,:,-2:]
    L = U[:,:-1]
    A = L.conj().transpose(0,2,1)
    return np.sort(np.angle(np.linalg.eigvals(np.linalg.solve(A@L,A@U[:,1:])))/(2*np.pi),axis=1)


def fft_peak(y):
    K = 8*y.shape[1]
    power = np.abs(np.fft.fft(y,n=K,axis=1))**2
    peak = power.argmax(axis=1)
    a,b,c = power[np.arange(len(y)), (peak+np.arange(-1,2)[:,None])%K]
    return ((peak + .5*(c-a)/(2*b-a-c))/K + .5) % 1 - .5


def estimate(y):
    """Only the observed waveform enters the fit. Frequencies in cycles/sample."""
    y = np.ascontiguousarray(y, dtype=np.complex128)
    n = y.shape[1]
    start = esprit(y)
    peak = fft_peak(y)
    v = np.exp(2j*np.pi*peak[:,None]*np.arange(n))
    second = fft_peak(y - v*np.mean(v.conj()*y, axis=1, keepdims=True))
    init = [start, np.column_stack((peak,second))]
    for offset in (-.25, 0., .25):
        init.append(peak[:,None] + (offset + np.array([-.25,.25]))/n)
    init = np.ascontiguousarray(np.stack(init,axis=1))
    out = np.full((len(y),4), np.nan)
    lib.nls(len(y), n, init.shape[1], y.ctypes.data, init.ctypes.data, out.ctypes.data)
    return start, out


def block_counts(block):
    counts = np.zeros((2,14), dtype=int)
    for disk, gaussian, truth in batches(block):
        for row, y in enumerate((disk,gaussian)):
            start, out = estimate(y)
            valid = np.isfinite(out).all(axis=1) & (out[:,0] < out[:,1])
            e = np.max(np.abs(start-truth),axis=1)
            d = np.max(np.abs(out[:,:2]-truth),axis=1)
            d[~valid] = np.inf
            q = np.max(np.abs(diskq(y) - truth),axis=1)
            discordant = []
            for tol in (.001, .0002):
                win = (q < tol) & (d >= tol)
                loss = (q >= tol) & (d < tol)
                discordant.extend([win.sum(), loss.sum()])
            counts[row] += [(e<.001).sum(), (e<.0002).sum(),
                            (q<.001).sum(), (q<.0002).sum(),
                            (d<.001).sum(), (d<.0002).sum(), (d<.0001).sum(),
                            (~valid).sum(), (out[:,3]==3000).sum(),
                            ((out[:,1]-out[:,0])*55 <= .000200001).sum(), *discordant]
    return counts


if __name__ == '__main__':
    source = Path(__file__).with_name('noise_counts.csv')
    with source.open() as fp:
        previous = list(csv.DictReader(fp))
    print('clean_and_disk_seed,gaussian_seed,noise,trials,esprit100,esprit20,diskq100,diskq20,nls100,nls20,nls10,invalid,iteration_cap,gap_floor,q_win100,q_loss100,q_win20,q_loss20')
    with ProcessPoolExecutor(int(os.getenv('WORKERS', '5'))) as pool:
        for i, result in enumerate(pool.map(block_counts,range(10))):
            for k, label in enumerate(('disk','gaussian')):
                row = previous[2*i+k]
                fields = ['clean_and_disk_seed','gaussian_seed','noise','trials','esprit100','esprit20','diskq100','diskq20']
                actual = [2210030000+i,2210090000+i,label,5000,*result[k]]
                assert list(map(str, actual[:8])) == [row[key] for key in fields]
                print(*actual, sep=',', flush=True)
