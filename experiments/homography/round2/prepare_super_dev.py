"""Regenerate old-data development fixtures for Python-3.11 SupeRANSAC tuning."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'lab'))
from benchmark import dataset
root=Path(__file__).resolve().parent/'super_dev';root.mkdir(exist_ok=True)
for split in ('dev','test'):
    for s,a,b,q,ga,gb in dataset(split):
        shape1=np.maximum(np.ceil(np.max(a,axis=0)+1),16)[::-1]
        shape2=np.maximum(np.ceil(np.max(b,axis=0)+1),16)[::-1]
        np.savez_compressed(root/(s.replace('/','_')+'.npz'),a=a,b=b,ga=ga,gb=gb,shape1=shape1,shape2=shape2)
