"""Process CPU timing, batch throughput. Keep this diagnostic separate from sample count."""
from study import *
import adaptive,calibrate,proposed
from time import process_time
names=['previous','blind','calibrated','variable']
calls=[proposed.estimate,diskq.estimate,calibrate.estimate,adaptive.estimate]
r=np.random.default_rng(7740062)
y=generate(r,5120,64,'200')[0]
def run(k,records):
    return calls[k](records if k==3 else records[:,:48])
for k in range(4):run(k,y[:64])
print('round,method,us_cpu')
for j in range(3):
    for t in range(4):
        k=(t+j)%4
        start=process_time()
        for i in range(0,len(y),512):run(k,y[i:i+512])
        print(j+1,names[k],round(1.e6*(process_time()-start)/len(y),3),sep=',',flush=True)
