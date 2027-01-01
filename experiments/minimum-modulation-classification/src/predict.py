"""Optional file I/O and label display. Each classifier accepts a complex128 frame directly."""
import argparse
from pathlib import Path
import numpy as np
from channel import NAMES
from rmsn import f as rmsn
from tiny import f as tiny
from lag import f as lag
from balanced import f as balanced
from readable import explain

MODELS = dict(rmsn=rmsn,tiny=tiny,lag=lag,balanced=balanced)

# Conservative binary64 range: with up to 256 samples, squaring magnitudes,
# summing them, and dividing by frame length remain safely within range.
# This is a numerical guard, not an extension of the tested signal distribution.
MIN_COMPONENT_PEAK = 2.0**-450
MAX_COMPONENT_PEAK = 2.0**450


def frame(x):
    if not isinstance(x,np.ndarray) or x.shape not in ((128,),(256,)) or not np.iscomplexobj(x):
        raise ValueError('Supply a complex NumPy vector of length 128 or 256')
    if not np.isfinite(x).all() or not x.any():
        raise ValueError('Frame must be finite and nonzero')
    # Inspect components before complex128 conversion; accepted extended-precision
    # input cannot overflow the conversion or the compact RMS normalization.
    peak = np.longdouble(max(np.max(np.abs(x.real)), np.max(np.abs(x.imag))))
    if not MIN_COMPONENT_PEAK <= peak <= MAX_COMPONENT_PEAK:
        raise ValueError(
            'Frame magnitude outside safe numerical range: '
            'max absolute real or imaginary component must be in [2**-450, 2**450]'
        )
    return np.asarray(x,dtype=np.complex128)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path,nargs='?',help='one complex64/complex128 .npy frame')
    parser.add_argument('--model',choices=list(MODELS),default='rmsn')
    parser.add_argument('--explain',action='store_true',help='show the five rmsn statistics')
    args = parser.parse_args()
    if args.file is None:
        # Demonstration with random QPSK symbols and carrier drift.
        phase = np.random.default_rng(7).integers(0,4,256)*np.pi/2
        x = np.exp(1j*(phase + .74 + .09*np.arange(256)))
        print('demo: QPSK, 256 symbols')
    else:
        try:
            x = frame(np.load(args.file,allow_pickle=False))
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    idx = int(MODELS[args.model](x))
    print(args.model,idx,NAMES[idx])
    if args.explain and args.model=='rmsn':
        print(explain(x)[1])
