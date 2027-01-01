"""Record the numerical environment used by the locked run."""
import os
import sys
import platform
from pathlib import Path
import numpy as np
from evaluate import digest, dump
import numpy._core._multiarray_umath as ma
import numpy.fft._pocketfft_umath as pf
import numpy.random._generator as rng


def main():
    cpu = platform.processor()
    if sys.platform=='win32':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as h:
            cpu = winreg.QueryValueEx(h,'ProcessorNameString')[0]
    files = [sys.executable,ma.__file__,pf.__file__,rng.__file__,np.__file__]
    dump('environment.json', dict(host=platform.platform(),cpu=cpu,python=sys.version,
         numpy=np.__version__,openblas_threads=os.getenv('OPENBLAS_NUM_THREADS'),
         sha256={Path(p).name:digest(p) for p in files}))


if __name__=='__main__':
    main()
