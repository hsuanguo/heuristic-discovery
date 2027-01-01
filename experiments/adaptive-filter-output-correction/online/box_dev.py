from arena import *
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    seed=read(D/(id+'.seed.json'))['seed']
    args=[cal(seed,g)[0] for g in range(groups)]
    before=simulate(args)
    after=json.loads(subprocess.check_output(['node','competition.mjs'],input=json.dumps(args).encode('utf8')))
    pre=collect(before);post=collect(after)
    for b,a in zip(before,after):
        for name in b:
            # All variants evaluated at the same realized target, identify their matching branches.
            assert b[name]['mse'][0]==a[name]['mse'][0]
            if name!='drift':assert b[name]['mse']==a[name]['mse']
    metrics={'preGain':pre['drift']['gain'],'postGain':post['drift']['gain'],
             'preEdit':pre['drift']['rate'],'postEdit':post['drift']['rate'],
             'bad':post['bad']['worsePrefix'],
             'ordinary':post['same']['gain'],'driftVsClip':post['drift']['clip'],
             'ever':np.mean([any(r['wrongBound']>1.e-8 or r['miss']>1.e-8 for k,r in item.items() if k!='bad') for item in after])}
    output(id,{'metrics':metrics,'groups':groups,'before':pre,'after':post},list(zip(before,after)))
