// DCS, streaming dyadic conditional signs. No imports.
// new Detector(m).step(u,e) gives a latched alarm. The independent-residual
// requirement concerns the complete path. No feedback is permitted.
// new Filter(m).step(u,d) returns the PRIOR LMS prediction. Its internal
// controller has NO anytime guarantee. See THEORY.md and README.md.

function taps(m){
  if(!Number.isInteger(m)||m<2||m>65536)throw RangeError('2..65536 taps required');
}
function quant(c,p){
  const a=Math.abs(c);
  return Math.sign(c)*(a<.125*p?0:a<.375*p?.25:a<.625*p?.5:a<.8125*p?.75:a<.9375*p?.875:.9375);
}
function multiplier(){
  const b=new DataView(new ArrayBuffer(8));
  return x=>{
    b.setFloat64(0,x);
    const s=Math.max(1,Math.min(2046,2046-(b.getUint32(0)>>>20)));
    b.setUint32(0,s<<20);b.setUint32(4,0);
    return b.getFloat64(0);
  };
}
function forecast(m,closed,visit){
  taps(m);
  const top=1<<(31-Math.clz32(Math.min(m>>1,128)));
  const levels=32-Math.clz32(top),L=m+top,scale=multiplier();
  const u=new Float64Array(L),v=new Float64Array(L),theta=new Float64Array(m),f=new Float64Array(m);
  const coef=new Float64Array(levels),factor=new Float64Array(levels).fill(1);
  const G=new Float64Array(levels),H=new Float64Array(levels),N=new Uint16Array(levels);
  const num=new Float64Array(levels),den=new Float64Array(levels),age=new Uint8Array(levels);
  const eta=(closed?.03125:.0625)*2**-(31-Math.clz32(m)),leak=closed?.9921875:.998046875;
  let t=-1,k=-1,X=0,Y=0,r=0,P=0,C=0,prev=0,mag=0,F=0;
  function select(){
    r=quant(Y,X);
    let a=r,w=1;
    for(let h=0;h<levels;h++){
      w*=1+a*a;
      const g=w*3.515625<4?1:w*2.640625<4?.875:w*1.890625<4?.75:w*1.265625<4?.625:
              w*.765625<4?.5:w*.390625<4?.375:.25;
      coef[h]=a;factor[h]=1+.5*(g-1);a*=a;
    }
  }
  return (input,e)=>{
    if(++k===L)k=0;
    u[k]=input;
    const i=++t-m+1,old=k<m-1?k+L-m+1:k-m+1;
    if(i>0&&i<=256){
      const left=u[old?old-1:L-1];
      X+=left*left;Y+=left*u[old];
      if(i===256)select();
    }
    const sample=e-quant(C,P)*prev;
    C=.984375*C+prev*e;P=.984375*P+prev*prev;prev=e;
    mag=mag?mag+(Math.abs(sample)-mag)*.015625:Math.abs(sample);
    F=r*F+Math.max(-3,Math.min(3,sample*scale(mag)*.5));v[k]=F;
    if(i<1)return;
    const s=(i&-i)&255;
    if(!s||s>top)return;
    const j=31-Math.clz32(s);
    const z=u[old<s?old-s+L:old-s]+u[old+s>=L?old+s-L:old+s];
    if(i===256+s)G[j]=H[j]=N[j]=0;
    const d=G[j]*u[old]-H[j]*z,J=G[j]*(G[j]+z*z);
    G[j]+=z*z;H[j]+=z*u[old];
    if(++N[j]===512)G[j]=H[j]=N[j]=0;
    if(!d||!J)return;
    let amp=1;
    if(!age[j]){num[j]=d*d;den[j]=J;age[j]=1;}
    else{
      const p=d*d*den[j],q=num[j]*J;
      amp=p<.0625*q?.125:p<.25*q?.375:p<.5625*q?.625:p<q?.875:p<2.25*q?1.25:p<4*q?1.75:2.25;
      num[j]*=1+(age[j]<16?.25:.03125)*(amp*amp-1);
      if(age[j]<16)age[j]++;
    }
    // The forecast only uses the residual transform, released past and |contrast|.
    const a=coef[j],g=factor[j];
    let prediction=0,pad=F,b=old;
    for(let h=0;h<m;h++){
      const left=v[b<s?b-s+L:b-s],right=h+s<m?v[b+s>=L?b+s-L:b+s]:(pad*=r);
      f[h]=g*((1+a*a)*v[b]-a*(left+right));
      prediction+=theta[h]*f[h];
      if(++b===L)b=0;
    }
    const stake=Math.max(-.75,Math.min(.75,prediction*amp));
    const sign=Math.sign(d);
    visit(sign,stake);
    const step=eta*(sign*amp-Math.max(-1.5,Math.min(1.5,prediction)));
    for(let h=0;h<m;h++)theta[h]=leak*theta[h]+step*f[h];
  };
}

export class Detector {
  constructor(m=32,{reserve=false}={}){
    this.wealth=1;this.alarm=false;
    let skill=0,cash=reserve?.25:0,active=1-cash,count=1024,left=count,add=cash*(1/2048);
    this._read=forecast(m,false,(sign,stake)=>{
      const w=Math.min(1.25,.125+.25*skill);
      const bet=Math.max(-.875,Math.min(.875,stake*w));
      cash-=add;active=(active+add)*(1+sign*bet);
      if(!--left){count*=2;left=count;add*=.25;}
      this.wealth=active+cash;
      this.alarm=this.wealth>20;
      skill=Math.max(0,skill*.99609375+(sign*stake-.5*(stake*stake)));
    });
  }
  step(input,error){
    if(!Number.isFinite(input)||!Number.isFinite(error))throw RangeError('finite samples required');
    if(!this.alarm)this._read(input,error);
    return this.alarm;
  }
}

export function kernel(m=32){
  let seen=false,hit=false,credit=1,n=0,hold=0;
  const observe=forecast(m,true,(sign,stake)=>{
    hit=true;
    credit=Math.max(0,credit*.9921875+sign*stake-stake*stake*.5);
  });
  function control(x,e,p,b,C,H,P,reg,s,age,held,base,c){
    seen=true;
    if(!age)credit=n=hold=0;
    const ready=age>=4*m;
    hit=false;
    observe(x[0],ready?e:0);
    if(!ready)return base;
    if(hit){
      c.tests++;n++;
      if(n>=m&&credit>(hold?1.5:3)){
        c.fire++;hold=16*m;credit=0;
      }
    }
    if(!hold)return base;
    c.boost++;--hold;
    return Math.max(base,hold<8*m?.1875:.625);
  }
  const core=guided(m,control);
  return {w:core.w,counters:core.counters,step(x,d){
    seen=false;
    const y=core.step(x,d);
    if(!seen)observe(x[0],0);
    return y;
  }};
}
export class Filter {
  constructor(m=32,history=null){
    this.core=kernel(m);this.w=this.core.w;this.counters=this.core.counters;
    this.x=new Float64Array(m+1);
    if(history!==null){
      if(history.length!==m)throw RangeError('history must be M values, oldest first');
      for(let i=0;i<m;i++){
        if(!Number.isFinite(history[i]))throw RangeError('nonfinite history');
        this.x[m-1-i]=history[i];
      }
    }
  }
  step(input,desired){
    if(!Number.isFinite(input)||!Number.isFinite(desired))throw RangeError('finite samples required');
    this.x.copyWithin(1);this.x[0]=input;
    return this.core.step(this.x,desired);
  }
}

// Instrumented PGD-LMS 2 kernel. The callback sees only online state at accepted steps.
function guided(m, control, rolling=true) {
  if (!Number.isInteger(m) || m<1 || m>2**24) throw RangeError('invalid tap count');
  const w=new Float64Array(m);
  const counters={restart:0,rescue:0,reject:0,diff:0,veto:0,raw:0,can:0,up:0,hot:0,zero:0,tests:0,raised:0,fire:0,boost:0,muSum:0};
  const bins=Uint8Array.of(30,27,24,22,20,19,18,17);
  const bits=new DataView(new ArrayBuffer(8));
  const logM=31-Math.clz32(m);
  let P=0,C=0,last=0,n=0,peak=0,scale=0;
  let votes=0,streak=0,age=0,p=0,prevD=0,held=false;

  function inverse(v) {
    bits.setFloat64(0,v);
    const hi=bits.getUint32(0);
    bits.setUint32(0,(2046-(hi>>>20))<<20);
    bits.setUint32(4,0);
    return bits.getFloat64(0)*bins[(hi>>>17)&7]*.03125;
  }
  function step(x,d){
    if(x.length!==m+1)throw RangeError('expected M+1 samples');
    let y=0,H=P;
    for(let j=0;j<m;j++) y+=x[j]*w[j];
    let refresh=!rolling || (n&4095)===0;
    if(!refresh){
      P+=x[0]*x[0]-x[m]*x[m];
      C+=x[0]*x[1]-x[m]*last;
      // Re-sum when subtractive cancellation could matter near silence.
      refresh=P<=peak*2**-32 || H<=peak*2**-32;
    }
    if(refresh){
      P=C=H=0;
      for(let j=0;j<m;j++){
        const a=x[j],b=x[j+1];
        P+=a*a;C+=a*b;H+=b*b;
      }
    }
    last=x[m]; n++;
    const e=d-y, u=Math.abs(e);
    if(P===0){
      counters.zero++; held=true;prevD=d;p=e;
      return y;
    }
    const prior=peak>0;
    if(!prior){
      bits.setFloat64(0,P);
      const f=((bits.getUint32(0)>>>20)-1023-logM)>>1;
      bits.setUint32(0,(1023+f)<<20);bits.setUint32(4,0);
      scale=1.5*bits.getFloat64(0);
    }
    peak=Math.max(P,peak-peak*2**-10);
    const reg=peak*2**-6;
    let reject=u>4*scale;
    if(reject){
      // Compare target and prediction after the SAME first difference.
      const B=prior && 2*Math.abs(C)>H ? Math.sign(C) : 0;
      const D=d-B*prevD, Y=y-B*(prevD-p);
      const ok=Math.abs(D)<=2*Math.abs(Y);
      votes=Math.max(0,votes+(ok?1:-1));
      if(ok)counters.up++;
      // Coherent gain changes can keep |D| arbitrarily larger than |Y|.
      const direction=Math.sign(Y)*Math.sign(D-Y);
      streak=Math.sign(streak)===direction ? streak+direction : direction;
      if(votes>=4 || Math.abs(streak)>=12){
        if(votes<4)counters.rescue++;
        counters.restart++;
        age=votes=streak=0;
        scale=Math.max(scale,Math.min(u,Math.abs(p)));
        reject=false;
      }
    }else{
      votes=Math.max(0,votes-1);
      streak=Math.sign(streak)*Math.max(0,Math.abs(streak)-2);
    }

    if(age<4*m)counters.hot++;
    if(reject){
      counters.reject++; p=e;
    }else{
      let a=age<4*m?1:age<6*m?.5:age<10*m?.25:age<18*m?.125:age<34*m?.0625:.03125;
      const L=H+reg,R=Math.abs(C);
      let b=prior?Math.sign(C)*(R<.125*L?0:R<.375*L?.25:R<.625*L?.5:
            R<.8125*L?.75:R<.9375*L?.875:1):0;
      if(control){
        const trial=control(x,e,p,b,C,H,P,reg,scale,age,held,a,counters,y);
        if(!(trial>0&&trial<=1))throw RangeError('invalid rate');
        if(trial>a)counters.raised++;
        a=trial;
      }
      counters.muSum+=a;
      if(b){
        counters.can++;
        if(held){b=0;counters.veto++;}
        else if(2*Math.abs(e-b*p)<u){b=0;counters.raw++;}
      }
      const energy=Math.max(0,P+b*b*H-2*b*C)+reg;
      const g=a*inverse(energy)*(e-b*p);
      if(b){
        counters.diff++;
        for(let j=0;j<m;j++)w[j]+=g*(x[j]-b*x[j+1]);
      }else{
        for(let j=0;j<m;j++)w[j]+=g*x[j];
      }
      p=e-g*(P-b*C); // posterior at the input that arrived this tick
    }
    scale=Math.max(Number.MIN_VALUE,scale+(Math.min(u,3*scale)-scale)*(reject?2**-7:2**-4));
    prevD=d;held=reject;
    if(age<34*m)age++;
    return y;
  }
  return {w,counters,step};
}
