"""Static scientific illustrations. Regenerates from saved observations, no simulation or fitting."""
import json,gzip,os
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import reportlab
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'figures'
OUT.mkdir(exist_ok=True)
def read(name):return json.loads((ROOT/'results'/(name+'.json')).read_text('utf8'))
D=read('dynamic');P=read('prefix-final');Q=read('accounting')
A=read('voice.accounting')
ink='#172F43';tint='#F1F5F6';gray='#4D6372';grid='#D5E0E3';teal='#00766C';green2='#D9F1EA'
blue='#335A99';rose='#AD4028';rust='#B95831';paper='white';ochre='#DCA65E'
W=1600
@lru_cache(None)
def font(size,bold):
    bundled=Path(reportlab.__file__).resolve().parent/'fonts'/('VeraBd.ttf' if bold else 'Vera.ttf')
    f=os.environ.get('DCS_FONT_BOLD' if bold else 'DCS_FONT',str(bundled))
    return ImageFont.truetype(f,size)
class Canvas:
    def __init__(self,h,title,sub):
        self.h=h
        self.im=Image.new('RGB',(W,h),paper);self.d=ImageDraw.Draw(self.im)
        self.text(14,39,title,43,ink,True)
        self.text(16,101,sub,28,gray)
        self.line(16,146,W-16,146,ink,3)
    def text(self,x,y,t,size=30,col=ink,b=False,align='l'):
        face=font(size,b);a=self.d.textbbox((0,0),str(t),font=face)
        w,h=a[2]-a[0],a[3]-a[1]
        x=round(x-{'l':0,'r':w,'c':w/2}[align]);y=round(y-h/2)
        assert 0<=x<=W-w and 0<=y<=self.h-h,(t,w,h,x,y)
        self.d.text((x-a[0],y-a[1]),str(t),font=face,fill=col)
    def line(self,x,y,u,v,c=grid,size=2):self.d.line((x,y,u,v),fill=c,width=size)
    def rect(self,x,y,w,h,c):self.d.rectangle((x,y,x+w,y+h),fill=c)
    def dot(self,x,y,c,r=9):self.d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def ci(self,f,y,t,c):
        lo=f(t['low']);hi=f(t['high'])
        self.line(lo,y,hi,y,c,5)
        for xx in (lo,hi):self.line(xx,y-10,xx,y+10,c,3)
        self.dot(f(t['mean']),y,c,9)
    def save(self,name):
        self.im.save(OUT/(name+'.png'),optimize=True)
        print(name,self.im.size)
    def ticks(self,f,vals,y1,y2,unit=''):
        for j in vals:
            self.line(f(j),y1,f(j),y2,grid if j!=0 else '#9AADBA',2 if j!=0 else 3)
            self.text(f(j),y1-36,f'{j:g}'+unit,25,gray,False,'c')
def range95(t,fac=1):
    return f"{fac*t['low']:.2f}   -   {fac*t['high']:.2f}"
def motion():
    c=Canvas(1030,'Detection rates under dynamic channels','Panel D  /  512 paired systems per row  /  Final-window RMS lower bound > 0.05; higher is better')
    f=lambda t:610+t*470
    c.ticks(lambda t:f(t/100),range(0,101,20),231,998,'%')
    c.text(18,194,'Assumptions',28,gray);c.text(1285,194,'Detection',27,gray,False,'r');c.text(1573,194,'Wilson 95% CI',27,gray,False,'r')
    rows=[
     ('Original','C4096','Original, full window',gray),('','C256','Original, 256 samples',gray),('','agnostic','Spherical projection',blue),
     ('More info','fold','Finite memory, both sides',blue),('','history','Three-window history',blue),
     ('TV ≤ 2','local','256-row joint shrinkage',gray),('','tv16','16 exchanges',blue),('','tv','64 exchanges',teal),
     ('Piecewise','trim','Drop one block',gray),('','one','At most 1 switch',teal),('','k4','At most 4 switches',teal)]
    for i,(group,k,label,color) in enumerate(rows):
        y=258+i*70;rec=D['rates']['motion'][k]
        if group:
            if i:c.line(16,y-35,1584,y-35)
            c.text(18,y,group,27,ink,True)
        c.text(193,y,label,27,color,True if color==teal else False)
        c.line(f(0),y,f(rec['mean']),y, '#DDEBE9' if color==teal else '#E8EEF2',13)
        c.ci(f,y,rec,color)
        c.text(1285,y,f"{100*rec['mean']:.2f}%",29,color,True,'r')
        c.text(1573,y,range95(rec,100),26,gray,False,'r')
    c.save('motion')
def room():
    c=Canvas(712,'Detection, ambiguity and feasible explanations','Panel D  /  512 systems per row  /  TV ≤ 2; 64 exchanges  /  Classification by model-set distance')
    data=Q['TV']
    colors=[teal,ochre,'#C9D7E3']
    for i,(k,l) in enumerate([('trigger','Lower bound > 0.05'),('gap','Bounds straddle threshold'),('blocked','Feasible error ≤ 0.05')]):
        x=[20,445,955][i]
        c.rect(x,185,28,24,colors[i]);c.text(x+47,197,l,28,ink)
    for i,(k,l) in enumerate([('motion','Periodic switches'),('random','Random switch'),('two','Two half jumps'),('ramp','Linear ramp'),('shared','Switch + coupling')]):
        row=data[k];y=282+79*i
        c.text(18,y,l,29,ink,True)
        cnt=[row[j]['count'] for j in ('trigger','gap','blocked')]
        assert sum(cnt)==512
        prev=0
        for j,num in enumerate(cnt):
            if num:c.rect(380+prev*1.70,y-21,num*1.70,42,colors[j])
            prev+=num
        for j,n in enumerate(cnt):c.text(1360+j*104,y,n,30,[teal,'#895818',ink][j],True,'r')
    c.line(16,643,1584,643)
    c.text(18,682,'Counts follow the legend. In the last class, even the exact minimum cannot certify an alarm under TV alone.',27,gray)
    c.save('ambiguity')
def ordinary():
    q=read('paired-baselines')
    c=Canvas(881,'Mean gain and cumulative error on fixed channels',
             'Panel P  /  512 systems, 2,048 samples each  /  Relative to NLMS (step 0.35); higher gain is better')
    f=lambda t:341+27.3*t
    c.ticks(f,range(0,21,5),231,799,'')
    c.text(16,194,'Method',28,gray)
    c.text(1046,194,'Mean dB',27,gray,False,'r')
    c.text(1360,194,'95% CI',27,gray,False,'r')
    c.text(1570,194,'Loss groups',27,gray,False,'r')
    methods=[('rls','RLS, factor 1',blue),('center','Fixed center',gray),
             ('weak','Weak constraint',blue),('guard','Proposed guard',teal),
             ('nlms002','NLMS (0.02)',gray),('mix','Weighted mix',gray),
             ('mid','Weak midpoint',blue),('cap','Guard, cap 0.05',gray),
             ('clip','Point projection',gray)]
    for i,(k,label,col) in enumerate(methods):
        y=265+62*i
        if k=='mid':
            t=q['weak_midpoint']['gain_db']
            # G(u/2)-E(u/2) = G(u)/2 on each prefix.
            assert q['any_losing_prefix']['weak']['count']==0
            n=0
        else:
            t=q['gain_db'][k]
            n=q['any_losing_prefix'][k]['count']
        c.text(17,y,label,28,ink,k=='guard')
        c.rect(f(0),y-12,f(t['mean'])-f(0),24,col)
        c.ci(f,y,t,ink)
        c.text(1046,y,f"{t['mean']:.2f}",31,col,True,'r')
        ci=range95(t) if k!='mid' else f"{t['low']:.3f}   -   {t['high']:.3f}"
        c.text(1360,y,ci,27,gray,False,'r')
        c.text(1565,y,n,32,rose if n else gray,True,'r')
    c.line(16,806,1584,806)
    c.text(16,845,'Loss groups: any prefix exceeded NLMS by >1e-8. CIs: 10,000 paired system resamples.',26,gray)
    c.save('ordinary')
def shifts():
    c=Canvas(966,'Effect of baseline and operating conditions','Panel P  /  512 per case  /  Mean gain against each own baseline (dB), higher is better')
    f=lambda t:352+(t+15)*15.25
    c.ticks(f,range(-15,26,5),231,875)
    c.text(16,193,'Baseline or case',27,gray)
    for x,t in [(1134,'Strong'),(1352,'Cap 0.05'),(1575,'Center')]:c.text(x,193,t,27,gray,False,'r')
    rows=[('ordinary','NLMS (0.35)'),('lowRate','NLMS (0.02)'),('rls','RLS, no forgetting'),('quiet','Quiet'),('coupled','Coupled input'),('small','Small jump (known)'),('varying','Drift (known)'),('declared','Large jump (known)'),('surprise','Undeclared jump')]
    for i,(k,label) in enumerate(rows):
        t=P['panel']['full.'+k];y=264+70*i
        if k=='surprise':c.line(14,y-33,1582,y-33,rose,2)
        col=rose if k=='surprise' else ink
        c.text(15,y,label,28,col,k in ('ordinary','surprise'))
        point=t['guard']['mean']
        color=teal if point>=.005 else rose if point<=-.005 else gray
        c.line(f(0),y,f(point),y,color,9)
        c.ci(f,y,t['guard'],color)
        for x,z in ((1134,'guard'),(1352,'cap'),(1575,'center')):
            value=t[z]['mean'];color=teal if value>=.005 else rose if value<=-.005 else gray
            c.text(x,y,f'{value:+.2f}' if abs(value)>=.005 else '0.00',31,color,z=='guard','r')
    c.line(16,884,1584,884)
    c.text(16,926,'Means and 95% resampling CIs. Last two rows share signal and jump; only the declared bound differs.',26,gray)
    c.save('shifts')
def trajectory():
    arr=json.loads(next(gzip.open(ROOT/'results/prefix-final.jsonl.gz')))['full']['ordinary']['path']
    c=Canvas(765,'One online trajectory: error and savings bounds','Panel P  /  Preselected first fixed channel  /  Every 16th sample, 16 to 2,048')
    assert arr[-1][0]==2048
    p=[v for v in arr if v[0]>=16]
    for i,(start,end,scale,ticks,caption,legends) in enumerate([
        (118,755,.15,[0,.03,.06,.09,.12,.15],'Cumulative RMS (lower is better)',[(1,ink,'Baseline'),(4,teal,'RMS bound'),(2,blue,'Corrected')]),
        (910,1547,16,[0,4,8,12,16],'Cumulative savings (higher is better)',[(5,ink,'Actual savings'),(6,teal,'Guaranteed lower bound')])]):
        c.text(start-69,199,caption,31,ink,True)
        f=lambda x:start+(end-start)*x/2048
        g=lambda v:623-310*v/scale
        for j,y in enumerate(ticks):
            c.line(start,g(y),end,g(y))
            c.text(start-20,g(y),f'{y:g}',24,gray,False,'r')
        for a in [0,512,1024,1536,2048]:
            c.text(f(a),662,a,24,gray,False,'c')
        c.text((start+end)/2,721,'Committed samples',27,gray,False,'c')
        for j,(q,col,label) in enumerate(legends):
            x=start-65+j*(209 if not i else 277)
            c.line(x,259,x+44,259,col,7);c.text(x+57,259,label,26,col)
            points=[(f(t[0]),g(t[q])) for t in p]
            assert all(302<y<630 for x,y in points)
            c.d.line(points,fill=col,width=6,joint='curve')
            c.dot(*points[-1],col,r=8)
    c.save('trajectory')
def discrete():
    c=Canvas(631,'Integer interface: gain and accumulator needs','First 128 panel P systems  /  1,024 new samples each  /  Float calibration and baseline')
    f=lambda t:260+t*37
    c.ticks(f,range(0,16,5),239,509)
    c.text(18,201,'I/O width',28,gray)
    for x,t in ((992,'Gain dB'),(1280,'Edited samples'),(1570,'Max product bits')):c.text(x,201,t,27,gray,False,'r')
    for i,k in enumerate(('8','12','16')):
        r=P['adc'][k];q=r['avg']['gain'];y=292+88*i
        c.text(18,y,k+' bits',32,ink,True)
        c.rect(f(0),y-12,f(q['mean'])-f(0),24,green2)
        c.ci(f,y,q,teal)
        for x,t in ((992,f"{q['mean']:.2f}"),(1280,f"{100*r['avg']['rate']['mean']:.2f}%"),(1570,str(r['bits'])+' bits')):
            c.text(x,y,t,32,ink,True,'r')
    c.line(16,534,1584,534)
    c.text(18,579,'Paired gain and 95% CI. Widths are measured maxima of two comparison products, not overflow guarantees.',26,gray)
    c.save('integer')
def geometry():
    c=Canvas(710,'Detection versus correction in a nonconvex model','Analytic example  /  One tap, constant input 1, at most one switch, TV ≤ 2  /  No fitting')
    c.text(30,201,'Two feasible paths and midpoint baseline',31,ink,True)
    c.text(811,201,'Third-sample correction vs. savings',31,ink,True)
    for i,(txt,col) in enumerate((('Truth A',teal),('Truth B',blue),('Baseline',ink))):
        x=36+216*i;c.line(x,263,x+44,263,col,7);c.text(x+60,263,txt,26,col)
    for i,(txt,col) in enumerate((('Savings vs. A',teal),('Savings vs. B',blue))):
        x=816+340*i;c.line(x,263,x+44,263,col,7);c.text(x+60,263,txt,26,col)
    f=lambda x:128+260*x;g=lambda y:465-72*y
    for y in (-2,-1,0,1,2):
        c.line(103,g(y),695,g(y),grid if y else gray,2)
        c.text(70,g(y),y,24,gray,False,'r')
    for j in range(3):c.text(f(j),662,f'Sample {j+1}',27,gray,False,'c')
    for pts,col in [([0,2,2],teal),([0,0,-2],blue),([0,1,0],ink)]:
        q=[(f(i),g(y)) for i,y in enumerate(pts)]
        c.d.line(q,fill=col,width=6,joint='curve')
        for x,y in q:c.dot(x,y,col,10)
    F=lambda x:1200+314*x;G=lambda y:451-y*32
    for y in (4,2,0,-2,-4):
        c.line(F(-1),G(y),F(1),G(y),grid if y else gray,2)
        c.text(854,G(y),y,23,gray,False,'r')
    c.line(F(0),G(4),F(0),G(-5),grid,2)
    for sign,col in [(1,teal),(-1,blue)]:
        q=[(F(t/100),G(sign*4*t/100-(t/100)**2)) for t in range(-100,101)]
        c.d.line(q,fill=col,width=6,joint='curve')
    c.dot(F(0),G(0),ink,9)
    for j in (-1,0,1):c.text(F(j),640,j,24,gray,False,'c')
    c.text(F(0),686,'Third-sample correction',25,gray,False,'c')
    c.save('separation')
if __name__=='__main__':
    for fn in [geometry,motion,room,ordinary,shifts,trajectory,discrete]:fn()
