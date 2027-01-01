from lab import *
import score
def single(job):
    k,j=job
    y,f=data(k,j)
    pred,_=estimates(y[:32])
    alone=analytic.estimate(y[0])
    assert np.allclose(alone,pred[0,10],atol=1e-10,rtol=1e-9)
    assert np.allclose(analytic.estimate(y[1]*8),pred[1,10],atol=1e-9,rtol=1e-8)
    return digest(y),f,pred
def main():
    score.check()
    total=0;seen=set()
    with ProcessPoolExecutor(int(os.getenv('WORKERS',4))) as pool:
        for k,n in enumerate(counts):
            z=np.load('out/'+labels[k]+'.npz')
            for j,(h,f,ans) in enumerate(pool.map(single,[(k,j) for j in range(n)])):
                assert z['sha'][j]==h and h not in seen
                seen.add(h)
                assert np.array_equal(z['f'][j*5000:(j+1)*5000],f)
                assert np.allclose(z['audit'][j],ans,atol=1e-9,rtol=1e-8,equal_nan=True),(k,j)
                total+=len(f)
    print(total,'full inputs,',len(seen),'hashes and',32*len(seen),'predictions per rule verified')
if __name__=='__main__':main()
