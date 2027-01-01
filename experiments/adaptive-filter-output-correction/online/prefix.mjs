// Causal prefix guard. Inputs are the center h, R^{-1} (row-major or square),
// and the calibration radius U. step consumes NO current noisy label.
// A fixed baseline must keep its own state, independent of this output.
const finite=Number.isFinite;
export class PrefixGuard {
  constructor(center,inverse,radius,{variation=0,energy=0,bits=14}={}){
    const m=center.length;
    if(!Number.isSafeInteger(m)||m<1||m>4096||!Number.isInteger(bits)||bits<1||bits>30)
      throw RangeError('invalid size or depth');
    this.h=Float64Array.from(center);
    if(inverse.length===m&&typeof inverse[0]!=='number'){
      if(!Array.from(inverse).every(row=>row.length===m))throw RangeError('inverse must be square');
      inverse=Array.from(inverse,row=>Array.from(row)).flat();
    }
    this.inv=Float64Array.from(inverse);
    if(!this.h.every(finite)||this.inv.length!==m*m||!this.inv.every(finite)||
       ![variation,energy,radius].every(x=>finite(x)&&x>=0))throw RangeError('invalid calibration');
    Object.assign(this,{m,radius,variation,energy,bits,H:0,E:0,width:0,support:0,count:0});
    for (const key of ['x','a','p','w','scratch','low','high'])this[key]=new Float64Array(m);
  }
  get gainLower(){return this.E+2*(this.H-this.support);}
  get errorLower(){
    return this.E>0?(this.E+this.H-this.support)/Math.sqrt(this.E*this.count):0;
  }
  get allowedVariation(){
    return this.width>0?this.variation+.5*this.gainLower/this.width:Infinity;
  }
  step(sample,baseline,proposal){
    if(!finite(sample))throw RangeError('nonfinite reference');
    this.scratch.set(this.x.subarray(0,this.m-1),1);this.scratch[0]=sample;
    return this.row(this.scratch,baseline,proposal);
  }
  row(x,b,proposal){
    const {m,h,a,p,w,inv,radius,energy,variation}=this;
    if(x.length!==m||!finite(b))throw RangeError('invalid FIR row');
    a.fill(0);
    let mid=0;
    for(let i=0;i<m;i++){
      const s=x[i];if(!finite(s))throw RangeError('invalid input');
      mid+=s*h[i];
      for(let j=0;j<m;j++)a[j]+=s*inv[i*m+j];
    }
    for(let j=0;j<m;j++)if(!finite(a[j]))throw RangeError('numeric overflow');
    const e=mid-b,move=proposal===undefined?e:proposal-b;
    if((proposal!==undefined&&!finite(proposal))||!finite(e)||!finite(move))throw RangeError('invalid proposal');
    let zstar=b,Hstar=this.H,Estar=this.E,maxstar=this.width,Cstar=this.support;
    const test=k=>{
      const z=b+k*move,t=z-b,H=this.H+t*(e-t),E=this.E+t*t;
      if(!finite(H)||!finite(E))throw RangeError('numeric overflow');
      if(H<0)return false;
      let P=0,W=0;
      for(let j=0;j<m;j++){
        const y=p[j]+t*x[j],u=w[j]+t*a[j];const far=Math.max(this.high[j]-y,y-this.low[j]);
        P+=far*far;W+=u*u;
      }
      const peak=Math.sqrt(P);
      const c=radius*Math.sqrt(W)+variation*peak+energy*Math.sqrt(E);
      if(!finite(c))throw RangeError('numeric overflow');
      if(H<c||H-c<2e-13*(Math.abs(H)+E+c))return false;
      zstar=z;Hstar=H;Estar=E;maxstar=peak;Cstar=c;
      return true;
    };
    if(!test(1)&&move!==0){
      let lo=0,hi=1;
      for(let j=0;j<this.bits;j++){
        const k=.5*(lo+hi);
        if(test(k))lo=k;else hi=k;
      }
    }
    for(let j=0;j<m;j++){
      p[j]+=(zstar-b)*x[j];w[j]+=(zstar-b)*a[j];
      this.low[j]=Math.min(this.low[j],p[j]);this.high[j]=Math.max(this.high[j],p[j]);
    }
    this.x.set(x);
    this.H=Hstar;this.E=Estar;this.width=maxstar;this.support=Cstar;this.count++;
    return zstar;
  }
}
