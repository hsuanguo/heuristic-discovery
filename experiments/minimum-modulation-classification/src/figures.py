"""Plot the frozen results with Pillow. No simulator or training needed."""
from pathlib import Path
from functools import lru_cache
import json
import os
from PIL import Image, ImageDraw, ImageFont, ImageColor

OUT = Path('figures')
DATA = json.loads(Path('results/main.json').read_text(encoding='utf-8'))
BASE = '#17324a'
QUIET = '#506379'
TEAL = '#007468'
BLUE = '#395caa'
RUST = '#a83e1d'
GRID = '#d6e1e9'
LABELS = ['BPSK','QPSK','8PSK','16QAM','64QAM','256QAM']
S = 2


@lru_cache(None)
def font(size,bold):
    override = os.getenv('IQ_FONT_BOLD' if bold else 'IQ_FONT')
    if override:
        return ImageFont.truetype(override, size*S)
    for regular, heavy in [('segoeui.ttf', 'segoeuib.ttf'),
                           ('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf'),
                           ('Arial.ttf', 'Arial Bold.ttf')]:
        try:
            return ImageFont.truetype(heavy if bold else regular, size*S)
        except OSError:
            continue
    raise OSError('Set IQ_FONT and IQ_FONT_BOLD to TrueType font paths.')


def point(x,y):
    return (round(x*S),round(y*S))


class Plot:
    def __init__(self,h,title,note):
        self.im = Image.new('RGB',point(1060,h),'white')
        self.d = ImageDraw.Draw(self.im)
        self.text(42,41,title,29,BASE,True)
        self.text(42,84,note,18,QUIET)
        self.line((42,115),(1018,115))

    def text(self,x,y,s,size=18,color=BASE,bold=False,anchor='lm'):
        xy = point(x,y)
        ft = font(size,bold)
        left,top,right,bottom = self.d.textbbox(xy,s,font=ft,anchor=anchor)
        assert left>=0 and top>=0 and right<=self.im.width and bottom<=self.im.height, s
        self.d.text(xy,s,fill=color,font=ft,anchor=anchor)

    def line(self,p,q,color=GRID,w=1):
        self.d.line([point(*p),point(*q)],fill=color,width=round(S*w))

    def rect(self,x,y,w,h,fill):
        self.d.rectangle([point(x,y),point(x+w,y+h)],fill=fill)

    def dot(self,x,y,c,r=6,open=False):
        self.d.ellipse([point(x-r,y-r),point(x+r,y+r)],fill='white' if open else c,
                       outline=c,width=2*S)

    def save(self,name):
        self.im.resize((1590,round(self.im.height*.75)),Image.Resampling.LANCZOS).save(OUT/name)


def performance():
    d = DATA['rmsn']
    p = Plot(637,'The largest accuracy gain came at 5 dB',
             'Simulated IQ frames  ·  12,288 per SNR level  ·  Equal weight for both lengths and channels')
    y = lambda v: 430-2.8*v
    xx = [168+156*i for i in range(6)]
    keys = [str(v) for v in range(5,31,5)]
    for tick in range(0,101,20):
        p.line((107,y(tick)),(992,y(tick)))
        p.text(91,y(tick),str(tick)+'%',16,QUIET,anchor='rm')
    for x,k in zip(xx,keys):
        p.text(x,456,k+' dB',17,BASE,True,'mm')
    for name,color in [('radial',BLUE),('rmsn',TEAL)]:
        values = [DATA[name][k]['accuracy'] for k in keys]
        points = [(xx[i],y(v[0])) for i,v in enumerate(values)]
        for a,b in zip(points,points[1:]):
            p.line(a,b,color,3 if name=='rmsn' else 2)
        for (x,v),(_,lo,hi) in zip(points,values):
            p.line((x,y(lo)),(x,y(hi)),color,2)
            p.dot(x,v,color,7 if name=='radial' else 4,name=='radial')
    p.text(252,345,f"+{d['5']['delta'][0]:.2f} percentage points at 5 dB",18,TEAL,True)
    p.line((xx[0],286),(xx[0],369),TEAL,1)
    p.line((xx[0],345),(240,345),TEAL,1)
    for row,(label,name,col) in enumerate([('Primary','rmsn',TEAL),('Baseline','radial',BLUE)]):
        v = 495+row*32
        p.dot(43,v,col,5,name=='radial')
        p.text(55,v,label,16,col,True)
        for x,k in zip(xx,keys):
            p.text(x,v,f"{DATA[name][k]['accuracy'][0]:.2f}%",18,col,True,'mm')
    p.text(55,560,'Gain',16,BASE,True)
    for x,k in zip(xx,keys):
        p.text(x,560,f"{d[k]['delta'][0]:+.2f}",17,BASE,False,'mm')
    p.line((42,584),(1018,584))
    lo,hi = d['5']['delta'][1:]
    p.text(42,609,f'Gains are in percentage points relative to the radial baseline. The paired 95% interval at 5 dB is [{lo:+.2f}, {hi:+.2f}].',16,QUIET)
    p.save('accuracy.png')


def tint(color,ratio):
    a = ImageColor.getrgb(color)
    return tuple(round(246+(c-246)*ratio) for c in a)


def confusion():
    p = Plot(665,'The classifier often mistakes 64QAM for 256QAM',
             'Primary classifier  ·  12,288 frames per row  ·  Columns show predictions  ·  Diagonal entries show recall')
    p.text(42,154,'True class',17,QUIET,True)
    for j,label in enumerate(LABELS):
        p.text(273+j*133,154,label,17,BASE,True,'mm')
    for i,row in enumerate(DATA['rmsn']['confusion']):
        yc = 210+64*i
        p.text(42,yc,LABELS[i],20,BASE,True)
        for j,c in enumerate(row):
            x = 273+j*133
            rate = c/sum(row)
            scale = rate**.62
            off = i!=j
            p.rect(x-65,yc-30,130,60,tint(RUST if off else TEAL,scale))
            s = f'{rate*100:.2f}%' if c else '—'
            p.text(x,yc,s,18,'white' if scale>.76 else '#0b2132',not off or scale>.4,'mm')
    p.line((42,630),(1018,630))
    a = DATA['rmsn']['confusion'][4]
    b = DATA['balanced']['confusion'][4]
    p.text(42,598,f"The 251-byte variant cuts 64QAM frames labeled as 256QAM from {a[5]:,} to {b[5]:,}.",19,BASE,True)
    p.text(42,648,'Teal indicates correct predictions. Orange indicates errors. A dash means zero frames. Percentages use the row total.',15,QUIET)
    p.save('confusion.png')


def ablation():
    p = Plot(557,'Searching all frequency bins matters most',
             'Each variant classified the same 73,728 frames. Changes are in percentage points relative to the primary rule.')
    names = [('Primary','rmsn'),('Fixed thresholds','fixed'),('Amplitude SD','spread'),('DC only','dc')]
    xx = lambda value: 225+4.6*value
    for t in range(0,101,20):
        p.line((xx(t),184),(xx(t),433))
        p.text(xx(t),154,str(t)+'%',16,QUIET,anchor='mm')
    p.text(42,154,'Decision rule',17,BASE,True)
    p.text(824,154,'Accuracy',17,BASE,True,'rm')
    p.text(1012,154,'Paired change',16,BASE,True,'rm')
    for i,(label,k) in enumerate(names):
        yc = 210+65*i
        v = DATA[k]['all']
        color = TEAL if i==0 else BLUE
        p.text(42,yc,label,18,color,True)
        p.rect(225,yc-10,4.6*v['accuracy'][0],20,color)
        p.text(824,yc,f"{v['accuracy'][0]:.2f}%",20,color,True,'rm')
        p.text(1012,yc,'Reference' if not i else f"{v['vs_chosen'][0]:+.2f}",18,BASE if not i else RUST,True,'rm')
    p.line((42,455),(1018,455))
    delta = DATA['dc']['all']['vs_chosen']
    p.text(42,489,f"Using only the zero-frequency bin changes accuracy by {delta[0]:.2f} points (paired 95% CI [{delta[1]:.2f}, {delta[2]:.2f}]).",17,BASE)
    p.text(42,524,'Each variant replaces one rule. Fixed thresholds also change how the spectral peaks are normalized.',16,QUIET)
    p.save('ablation.png')


def last_stage():
    rows = json.loads(Path('results/last_stage.json').read_text(encoding='utf-8'))
    p = Plot(720,'Higher SNR separates 64QAM and 256QAM at the last step',
             'Only true 64QAM and 256QAM frames reaching the final decision are shown. Smaller C(7) favors 64QAM.')
    x = lambda v: 140+(v+.03)*14000
    for i,(label,col) in enumerate([('64QAM',TEAL),('256QAM',BLUE)]):
        p.rect(42+i*140,146,22,9,col)
        p.text(76+i*140,150,label,17,col,True)
    p.text(347,150,'Thick lines span the middle 50%, thin lines the middle 80%. Dots mark medians.',16,QUIET)
    for v in (-.03,-.02,-.01,0,.01):
        p.line((x(v),222),(x(v),625))
        p.text(x(v),652,f'{v:.2f}',16,QUIET,False,'mm')
    p.line((x(-.0035),222),(x(-.0035),625),RUST,1.5)
    p.text(x(-.0035),197,'Threshold −0.0035',16,RUST,True,'mm')
    p.text(42,197,'SNR',16,QUIET,True)
    p.text(850,197,'Frames',16,QUIET,True,'rm')
    p.text(1014,197,'AUC',16,QUIET,True,'rm')
    for i,db in enumerate(range(5,31,5)):
        row = rows[str(db)]
        y = 254+67*i
        p.text(42,y,f'{db} dB',18,BASE,True)
        for label,col,offset in [('64QAM',TEAL,-12),('256QAM',BLUE,12)]:
            lo,q,m,r,hi = map(x,row[label]['quantiles'])
            p.line((lo,y+offset),(hi,y+offset),col,2)
            p.line((q,y+offset),(r,y+offset),col,10)
            p.dot(m,y+offset,col,6,True)
            p.text(850,y+offset,f"{row[label]['n']:,}",16,col,False,'rm')
        p.text(1014,y,f"{row['auc']:.3f}",19,BASE,True,'rm')
    p.text(42,692,'AUC is the probability that a random 64QAM frame has lower C(7) than a random 256QAM frame. Ties count as half.',16,QUIET)
    p.save('last-stage.png')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    performance()
    confusion()
    ablation()
    last_stage()
