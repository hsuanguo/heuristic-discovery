"""Independent single follow-up. The same blind algorithm and thresholds are used."""
from study import *
def more():
    for j in range(1000):
        yield '200',54,5000,2062850000+j
if __name__=='__main__':
    if 'stats' in sys.argv:
        with open('n54.csv') as inp:
            reader=csv.reader(inp);next(reader)
            total=np.zeros(15,dtype=np.int64)
            for job,row in zip(more(),reader,strict=True):
                assert list(map(str,job))==row[:4]
                total+=np.array([row[2],*row[4:]],dtype=np.int64)
        n,a,b,w,l,*other=total;assert b-a==w-l
        assert other[-4]==other[-2]==0
        print('N,n,prev,new,wins,losses,rate,lo95,hi95,lo975,hi975')
        print(54,n,a,b,w,l,b/n,*(x for r in (.025,.0125) for x in (beta.ppf(r,b,n-b+1),beta.isf(r,b+1,n-b))),sep=',')
    else:
        print('case,N,n,seed,prev,new,wins,losses,prev_quarter,new_quarter,prev_tenth,new_tenth,prev_twentieth,new_twentieth,invalid,refine,unordered,initial',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',6))) as pool:
            for row in pool.map(run,more()):print(*row,sep=',',flush=True)
