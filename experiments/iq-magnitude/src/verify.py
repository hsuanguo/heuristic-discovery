"""IQ 幅度估计。浮点搜索仅产生候选。最优性证书只用整数，不依赖浮点搜索。
运行 python verify.py 即可复现。需要 Python 3.10+，无需第三方包。
"""
from math import hypot, isqrt, sqrt, acos, atan2, pi, tan, sin, cos
from itertools import combinations
from fractions import Fraction

S = 128
D = 16493
REF = ((128,13), (120,45), (108,69), (96,85))
OPT = ((128,8), (124,33), (114,59), (98,83))
POINTS = [(1,0),(32,1),(16,1),(5,1),(4,1),(16,5),(5,2),(2,1),
          (16,11),(98,83),(32,31)]
WEIGHTS = [2]*8 + [3]*3


def check(truth, msg):
    if not truth:
        raise ArithmeticError(msg)


def iq_magnitude(i, q):
    """整数 IQ 输入，返回保留 7 位小数的幅度分子。实际幅度 = 返回值/128。"""
    y, x = sorted((abs(int(i)), abs(int(q))))
    r, s, t, u = (x<<4)+y, (x<<2)+y, (x<<2)-y, x+y
    z = r+(u<<1)+(u<<6)
    return max(r<<3, (s<<5)-t, z+(t<<3), z+(u<<4))


def search(k=4, scale=128):
    """最大包络搜索。单位圆上，每个允许的系数向量对应一个可用角区间。"""
    vec = [(hypot(a,b)/scale, atan2(b,a), (a,b))
           for a in range(1, int(1.02*scale)+1) for b in range(a+1)]
    def intervals(e):
        for r,phi,p in vec:
            if 1-e <= r <= 1+e:
                w = acos(min(1,(1-e)/r))
                yield phi-w, phi+w, p
    def feasible(e):
        cover = list(intervals(e))
        end = 0.
        for _ in range(k):
            end = max((v for u,v,p in cover if u <= end),default=end)
        return end >= pi/4
    lo, hi = 0., .02
    check(feasible(hi), '搜索上限太小')
    for _ in range(48):
        mid = (lo+hi)/2
        if feasible(mid):
            hi = mid
        else:
            lo = mid
    # 列出浮点容差内的并列解，用最少的有符号二进制非零项打破平局。
    regions = list(intervals(hi+1e-13))
    def extend(end, seq):
        if end >= pi/4:
            yield seq
        elif len(seq) < k:
            for l,r,p in regions:
                if l <= end < r:
                    yield from extend(r, seq+(p,))
    def weight(seq):
        return sum(((3*v)^v).bit_count() for p in seq for v in p)
    return hi, sorted(set(extend(0., ())),key=lambda seq:(weight(seq),seq))


def limits(x, y, strict=True):
    """误差小于 E* 时允许的整数分子区间。strict=False 时容许等号。
    T=(x²+y²)。正下界的平方为 (256²+D)T - sqrt(D*(512T)²)，是无理数。
    """
    n = x*x+y*y
    lower_floor = (256**2+D)*n - isqrt(D*(512*n)**2) - 1
    return isqrt(lower_floor)+1, isqrt(D*n-int(strict))


def upper():
    # 上包络的相邻交点。角区间内每条正线性形式在单位圆上是凹函数，
    # 因而最小值只在端点出现。上界由 Cauchy-Schwarz 给出。
    junctions = [(1,0)]+[(d-b,a-c) for (a,b),(c,d) in zip(OPT,OPT[1:])]+[(1,1)]
    check([Fraction(y,x) for x,y in junctions]==
          [0,Fraction(4,25),Fraction(5,13),Fraction(2,3),1], '交点')
    check(max(a*a+b*b for a,b in OPT)==D, '上界系数范数')
    for i,(a,b) in enumerate(OPT):
        for x,y in junctions[i:i+2]:
            v = a*x+b*y
            check(v==max(c*x+d*y for c,d in OPT), '非主导线')
            lo,hi = limits(x,y,False)
            check(lo<=v<=hi, '分段端点')
    check(iq_magnitude(98,83)==D, '正峰取等')
    print('Upper certificate OK. Peak at (98,83), squared length',D)


def lower():
    # 若线性式在两个不同斜率上符合要求，则两点分子唯一确定它。
    # 枚举所有整数分子对再反解，不限制系数大小、符号或选择器规则。
    lines = set()
    for (x,y),(u,v) in combinations(POINTS,2):
        det = x*v-y*u
        check(det>0,'输入方向必须严格递增')
        l,h = limits(x,y)
        m,n = limits(u,v)
        for p in range(l,h+1):
            for q in range(m,n+1):
                a,r = divmod(p*v-q*y,det)
                b,s = divmod(q*x-p*u,det)
                if r==s==0:
                    lines.add((a,b))
    best = max(WEIGHTS)  # 单独覆盖一个点的线即使无限多也只能拿到一份权重。
    masks = {1<<i for i in range(len(POINTS))}
    for a,b in lines:
        score = mask = 0
        for j,((x,y),w) in enumerate(zip(POINTS,WEIGHTS)):
            l,h = limits(x,y)
            if l<=a*x+b*y<=h:
                score += w
                mask |= 1<<j
        best = max(best,score)
        masks.add(mask)
    check(len(lines)==153 and best==6 and 4*best<sum(WEIGHTS), '加权下界')
    # 再以覆盖集合的并集独立检查权重论证。
    reachable = {0}
    for _ in range(4):
        reachable = {x|y for x in reachable for y in masks}
    max_hit = max(mask.bit_count() for mask in reachable)
    check(max_hit==10,'覆盖上限')
    print(f'Lower certificate OK. {len(lines)} lines hit >=2 witnesses, '
          f'max weight {best}, 4*{best} < {sum(WEIGHTS)}. Max hits {max_hit}/11.')


def peak(lines):
    # 所有两线交点、驻点及 0 和 45 度构成完整的极值候选集。
    pts = [(1,0),(1,1)]+list(lines)
    pts.extend((d-b,a-c) for (a,b),(c,d) in combinations(lines,2) if d>b and a>=c)
    return max(abs(max(a*x+b*y for a,b in lines)/S/hypot(x,y)-1)
               for x,y in pts if 0<=y<=x and x>0)


if __name__=='__main__':
    upper()
    lower()
    e, candidates = search()
    check(candidates[0]==OPT and abs(e-(sqrt(D)/S-1))<1e-12, '搜索和证书不一致')
    print('Search candidates in the ordered positive max family:')
    for c in candidates:
        print(c)
    e_real = tan(pi/64)**2
    rounded = tuple((round(S*(1+e_real)*cos(phi)), round(S*(1+e_real)*sin(phi)))
                    for phi in ((2*j+1)*pi/32 for j in range(4)))
    print('Rounded real optimum:',rounded)
    for name, value in [('Book',peak(REF)),('Round',peak(rounded)),
                        ('Optimal Q7',peak(OPT)),('Real-valued reference',e_real)]:
        print(f'{name:23s} {100*value:.12f}%')
    print(f'Relative reduction vs book: {100*(1-peak(OPT)/peak(REF)):.8f}%')
