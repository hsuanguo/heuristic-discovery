from probe import *
from delay import *
from switches import xy
def block_check(item):
    u,d,y,f,prior=item
    X,z=xy(u,y,m)
    g=f[m-1:]
    true=norm(z-g)/math.sqrt(L)
    # Two unit tap vectors can be no farther than two apart. One transition in the scored rows.
    v=2.
    r={'truth':true}
    for b in [33,48,64,96,128,192,256,512,1024,2048,4096]:
        a=Blocks(X,z,b)
        shared=a.apply(v);separate=a.apply(v,independent=True)
        online=CausalBlocks(v)
        values=[]
        for i in range(0,L,b):values.extend(online.update(X[i:i+b],z[i:i+b]))
        for key,o,k,w in [('joint',shared.output,shared.rms_lower,shared.gain_lower),
                         ('separate',separate.output,separate.rms_lower,separate.gain_lower),
                         ('stream',np.array(values),online.rms_lower,online.gain_lower)]:
            rem=norm(o-g)/math.sqrt(L)
            diff=z-o
            assert k<=true+1.e-8 and (true**2-rem**2)*L>=w-1.e-7 and w>=diff@diff-1.e-7
            r[key+str(b)]=k
            r['win'+key+str(b)]=int(k>.05)
        r['gain'+str(b)]=20*math.log10(true/(norm(shared.output-g)/math.sqrt(L)))
    return r
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    rows=[block_check(r) for r in load(read(D/(id+'.seed.json'))['seed'],groups)]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
