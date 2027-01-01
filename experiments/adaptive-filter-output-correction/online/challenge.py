from arena import *
def sim(args):
    return json.loads(subprocess.check_output(['node','compare.mjs'],input=json.dumps(args).encode()))
def metrics(rows):
    out={}
    for k in rows[0]:
        rs=[r[k] for r in rows]
        A=np.array([r['mse'] for r in rs])
        for i,key in enumerate(('base','clip','center','mix','prefix','cap','weak')):
            if i:
                out[k+'-'+key]=float(np.mean(10*np.log10(A[:,0]/A[:,i])))
        out[k+'-bad']=float(np.mean([max(t['proof'],t['error'])>1.e-8 for t in rs]))
        out[k+'-raw']=float(np.mean([t['lost'][2]>1.e-8 for t in rs]))
        out[k+'-excess']=float(np.max(np.sqrt(A[:,5])-np.sqrt(A[:,0])))
    out['largest']=max(t['limit'] for r in rows for t in r.values())
    out['oracle']=max(t['model'] for r in rows for t in r.values())
    return out
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    seed=read(D/(id+'.seed.json'))['seed']
    rows=sim([cal(seed,g)[0] for g in range(groups)])
    output(id,{'metrics':metrics(rows),'groups':groups},rows)
