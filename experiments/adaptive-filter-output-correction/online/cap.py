"""Optional physical limit on how much one sample may be changed."""
import math
from prefix import PrefixGuard
class Limited(PrefixGuard):
    def __init__(self,*a,limit=.05,**kw):
        super().__init__(*a,**kw)
        if not math.isfinite(limit) or limit<0:raise ValueError('finite nonnegative limit')
        self.limit=limit
    def row(self,x,baseline,proposal=None):
        value=float(self.center@x) if proposal is None else float(proposal)
        if not math.isfinite(value):raise ValueError('invalid candidate')
        return super().row(x,baseline,baseline+max(-self.limit,min(self.limit,value-baseline)))
