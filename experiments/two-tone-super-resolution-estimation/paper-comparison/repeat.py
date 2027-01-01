"""Boundary verification with 3 fresh batches of 10,000 at each locked SoftBox threshold."""
from experiment import *
from summarize import boundary
if __name__=='__main__':
    cut=boundary('main')
    assert len(cut)==6
    tasks=[(a,round(1000*s),round(1000*v['SoftBox'][0]),'disk',288,rep,False) for (a,s),v in cut.items() for rep in (1,2,3)]
    run('repeat',tasks)
