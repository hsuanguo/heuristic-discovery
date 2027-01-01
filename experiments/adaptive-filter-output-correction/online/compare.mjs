// Additional engine for matched, honest causal online comparisons and two out-of-scope controls.
import {PrefixGuard} from './prefix.mjs';
import {Limited} from './cap.mjs';
import {rng} from '../round2/src/sim.mjs';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
export const suites=[
  // identifier, NLMS mu or RLS, reference correlation, noise SD, actual change, declared variation
  ['ordinary', .35,.6,.15,0,0],
  ['lowRate', .02,.6,.15,0,0],
  ['rls', 'rls',.6,.15,0,0],
  ['quiet',.35,.2,.005,0,0],
  ['coupled',.35,.4,.07,0,0],
  ['small',.35,.4,.15,.06,.06],
  ['declared',.35,.4,.015,.50,.50],
  ['surprise',.35,.4,.015,.50,0],
  ['varying',.35,.3,.18,.08,.08]
];
function dot(x,y){let s=0;for(let i=0;i<x.length;i++)s+=x[i]*y[i];return s;}
function unit(a){const t=Math.sqrt(dot(a,a));return a.map(x=>x/t);}
const clip=(z,a,b)=>Math.min(b,Math.max(a,z));
function learner(center,inv,rule) {
  const w=Float64Array.from(center),m=w.length;
  if(rule!=='rls')return (x,d)=>{
    const b=dot(w,x),r=rule*(d-b)/(.01+dot(x,x));
    for(let j=0;j<m;j++)w[j]+=r*x[j];
    return b;
  };
  // Recursive least squares, unit forgetting factor, same calibration and no clean labels.
  const P=new Float64Array(m*m),v=new Float64Array(m);
  for(let i=0;i<m;i++)for(let j=0;j<m;j++)for(let k=0;k<m;k++)P[i*m+j]+=inv[i*m+k]*inv[j*m+k];
  return (x,d)=>{
    const b=dot(w,x);
    v.fill(0);
    for(let i=0;i<m;i++)for(let j=0;j<m;j++)v[i]+=P[i*m+j]*x[j];
    const f=1/(1+dot(x,v));
    for(let i=0;i<m;i++){
      w[i]+=f*v[i]*(d-b);
      for(let j=0;j<m;j++)P[i*m+j]-=f*v[i]*v[j];
    }
    return b;
  };
}
class Weak {
  constructor(m){this.s=new Float64Array(m);this.credit=0;}
  step(a,e,radius){
    // Same fixed-path robust cumulative test but asks for >=0 gain, with no correction-energy bonus.
    const S=dot(this.s,this.s),P=dot(a,this.s),Q=dot(a,a);
    const ok=t=>this.credit+t*(e-.5*t)>=radius*Math.sqrt(Math.max(0,S+2*t*P+t*t*Q));
    let l=0,r=1;
    if(ok(e))l=1;
    else for(let i=0;i<16;i++){const j=.5*(l+r);if(ok(j*e))l=j;else r=j;}
    const h=l*e;
    for(let j=0;j<a.length;j++)this.s[j]+=h*a[j];
    this.credit+=h*(e-.5*h);
    return h;
  }
}
export function scoreStream(opt,spec,trace,steps=2048,keep=false){
  const {center,inv,radius}=opt,m=center.length;
  const [name,rule,,,,V]=spec;
  const A=new PrefixGuard(center,inv,radius,{variation:V});
  const C=new Limited(center,inv,radius,{variation:V,limit:.05});
  const pred=learner(center,inv,rule),zero=new Weak(m);
  const x=new Float64Array(m);
  let top=0,bot=.01,calls=0,edits=0,inside=0,debit=0,rows=0;
  let error=0,proof=0,limit=0,model=0,burst=0;
  const mse=Array(7).fill(0),lost=Array(7).fill(0),margin=[],path=[];
  for(let t=0;t<steps;t++){
    const [u,d,f]=trace(t);
    x.copyWithin(1);x[0]=u;
    const b=pred(x,d),mid=dot(center,x),z=A.step(u,b),safe=C.step(u,b);
    const r=radius*Math.sqrt(dot(A.a,A.a))+V*Math.sqrt(dot(x,x));
    const mix=b+clip(top/bot,0,1)*(mid-b);
    const weak=V===0?b+zero.step(A.a,mid-b,radius):b;
    const values=[b,clip(b,mid-r,mid+r),mid,mix,z,safe,weak];
    top=.99*top+(mid-b)*(d-b);bot=.99*bot+(mid-b)**2;
    for(let k=0;k<values.length;k++){
      mse[k]+=(values[k]-f)**2;
      lost[k]=Math.max(lost[k],mse[k]-mse[0]);
    }
    const gain=mse[0]-mse[4];
    if(z!==b){edits++;if(Math.abs(mid-b)<=r)inside++;}
    if((z-f)**2>(b-f)**2+1e-12)debit++;
    error=Math.max(error,A.errorLower-Math.sqrt(mse[0]/(t+1)),C.errorLower-Math.sqrt(mse[0]/(t+1)));
    proof=Math.max(proof,A.gainLower-gain,C.gainLower-(mse[0]-mse[5]));
    limit=Math.max(limit,Math.abs(b-safe));
    // This statement needs no data-generating assumptions, including if the calibration is wrong.
    model=Math.max(model,mse[4]-mse[0]-mse[2],mse[5]-mse[0]-mse[2]);
    if(A.errorLower>.05)calls++;
    if(keep&&((t+1)%16===0||t<16))path.push([t+1,Math.sqrt(mse[0]/(t+1)),Math.sqrt(mse[4]/(t+1)),Math.sqrt(mse[5]/(t+1)),A.errorLower,gain,A.gainLower,A.E]);
  }
  assert([...mse,...lost,limit,error,proof,model].every(Number.isFinite));
  return {mse:mse.map(z=>z/steps),lost,extra:inside/steps,rate:edits/steps,worse:debit/steps,
      limit,model,error,proof,alarm:calls>0,bound:A.errorLower,capBound:C.errorLower,effort:A.E/steps,saving:A.gainLower/steps,
      ...(keep?{path}:{})};
}
export function matched(opt,spec,keep=false,steps=2048){
  const [name,,rho,sd,amt]=spec;
  const tag=opt.seed+'|cmp|'+(name==='declared'?'surprise':(['lowRate','rls'].includes(name)?'ordinary':name));
  const U=rng(tag+'|u'),V=rng(tag+'|v'),J=rng(tag+'|drift');
  const h=opt.truth,m=h.length,x=new Float64Array(m);
  const jump=unit(Float64Array.from({length:m},J.normal));
  const alt=unit(Float64Array.from({length:m},J.normal));
  let u=U.normal(),v=V.normal();
  const phi=Math.sqrt(1-rho*rho),eta=.45;
  return scoreStream(opt,spec,t=>{
    u=rho*u+phi*U.normal();
    v=eta*v+Math.sqrt(1-eta*eta)*V.normal();
    x.copyWithin(1);x[0]=u;
    let f=dot(h,x);
    if(name==='varying')f+=amt*(Math.min(t/steps,.5)*dot(jump,x)+Math.max(0,t/steps-.5)*dot(alt,x));
    else if(t>=steps/4)f+=amt*dot(jump,x);
    const d=f+sd*v+(name==='coupled'?.32*x[0]:0);
    return [u,d,f];
  },steps,keep);
}
export function run(row,keep=false){
  return Object.fromEntries(suites.map(s=>[s[0],matched(row,s,keep)]));
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const req=JSON.parse(readFileSync(0,'utf8'));
  console.log(JSON.stringify(req.map(r=>run(r,!!r.keep))));
}
