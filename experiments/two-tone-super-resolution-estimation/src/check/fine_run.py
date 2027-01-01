from bound import *
import bound, subprocess
def prepare():
    subprocess.run([sys.executable,'fine/make_nested.py'],check=True)
def tasks2():
    return [(k,739050000+k*10000+j,25,262144) for k,n in enumerate([96,40,24]) for j in range(n)]
def calc(job):
    if not hasattr(calc,'fine'):
        dll=ct.CDLL(str(Path('fine/nested.so').resolve()))
        dll.bound.argtypes=lib.bound.argtypes; dll.bound.restype=None
        calc.fine=dll;bound.lib=dll
    return bound.run(job)
if __name__=='__main__':
    prepare()
    jobs=tasks2()
    ts=time.time()
    with ProcessPoolExecutor(int(os.getenv('FINE_WORKERS',4))) as pool:
        data=[]
        for j,x in enumerate(pool.map(calc,jobs)):
            data.append(x)
            if j%20==0:print(j,time.time()-ts,flush=True)
    np.savez_compressed('fine/results.npz',records=data,jobs=jobs)
