// Evaluation only. Baselines compute their a-priori outputs; the guard never sees a desired sample.
// The true target is inaccessible to every predictor and is used to score realized errors.
import {PrefixGuard as Guard} from './prefix.mjs';
import {Filter} from '../mismatch/deploy/dcs.mjs';
import {rng} from '../round2/src/sim.mjs';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
export const suite=[
  // id, reference AR, sensor noise SD, sensor coloring, physical jump, declared TV, base
  ['same',.6,.15,.45,0,0,'nlms'],
  ['blue',-.65,.2,.35,0,0,'nlms'],
  ['leak',.4,.07,.1,0,0,'nlms'],
  ['quiet',.2,.005,0,0,0,'nlms'],
  ['dcs',.6,.25,.4,0,0,'dcs'],
  ['drift',.4,.15,.2,.06,.06,'nlms'],
  ['bad',.4,.015,.1,.5,0,'nlms']
];
function dot(x,y){let s=0;for(let i=0;i<x.length;i++)s+=x[i]*y[i];return s;}
function unit(a){const t=Math.sqrt(dot(a,a));return a.map(x=>x/t);}
function base(m,kind,center){
  if(kind==='dcs'){
    const f=new Filter(m);
    f.w.set(center);
    return (x,d)=>f.step(x[0],d);
  }
  const w=Float64Array.from(center);
  return (x,d)=>{
    const y=dot(w,x),rate=.35*(d-y)/(.01+dot(x,x));
    for(let i=0;i<m;i++)w[i]+=x[i]*rate;
    return y;
  };
}
export function scenario(opt,spec,n=2048,record=false){
  const {truth,center,inv,radius,seed}=opt,m=truth.length;
  const [name,rho,sigma,eta,move,variation,kind]=spec;
  const U=rng(seed+'|'+name+'|u'),V=rng(seed+'|'+name+'|v'),J=rng(seed+'|'+name+'|jump');
  let u=U.normal(),v=V.normal();
  const a=Math.sqrt(1-rho*rho),bb=Math.sqrt(1-eta*eta);
  const direction=unit(Float64Array.from({length:m},J.normal));
  const x=new Float64Array(m),learner=base(m,kind,center);
  const guard=new Guard(center,inv,radius,{variation});
  const other=new Guard(center,inv,radius,{variation});
  const h=new Float64Array(m),w=new Float64Array(m);
  const sums=[0,0,0,0,0];
  let wrongBound=0,energyMax=0,count=0,extra=0,interior=0,worse=0,miss=0,minGain=0,lone=0,driftFail=0,rawLoss=0;
  const hist=[];
  for(let t=0;t<n;t++){
    u=rho*u+a*U.normal();v=eta*v+bb*V.normal();
    x.copyWithin(1);x[0]=u;
    const step=t>=n/4?move:0;
    const f=dot(truth,x)+step*dot(direction,x);
    const d=f+sigma*v+(name==='leak'?.32*x[0]:0);
    const b=learner(x,d),mid=dot(center,x);
    w.fill(0);
    for(let i=0;i<m;i++)for(let j=0;j<m;j++)w[i]+=x[j]*inv[j*m+i];
    const r=radius*Math.sqrt(dot(w,w))+variation*Math.sqrt(dot(x,x));
    const simple=Math.max(mid-r,Math.min(mid+r,b));
    const z=guard.step(u,b);
    // A supplied proposal is allowed to be adversarial. It is not a valid replacement for the baseline.
    const hostile=b+(t%4?2:-2)*(mid-b);
    const alt=other.step(u,b,hostile);
    const obs=[b,simple,z,mid,alt];
    for(let j=0;j<obs.length;j++)sums[j]+=(obs[j]-f)**2;
    const gain=sums[0]-sums[2];
    minGain=Math.min(minGain,gain);
    wrongBound=Math.max(wrongBound,guard.errorLower-Math.sqrt(sums[0]/(t+1)));
    energyMax=Math.max(energyMax,guard.errorLower);
    miss=Math.max(miss,guard.gainLower-gain,guard.E-gain,other.gainLower-(sums[0]-sums[4]));
    rawLoss=Math.max(rawLoss,sums[3]-sums[0]);
    if(Math.abs(z-b)>1.e-10){
      count++;
      if(Math.abs(b-mid)<=r)extra++;
      if(Math.abs(z-mid)>1.e-8)interior++;
    }
    if((z-f)**2>(b-f)**2+1.e-11)worse++;
    if(sums[1]>sums[0]+1.e-8)lone++;
    if(Math.abs(step)>variation)driftFail++;
    if(record)hist.push([u,d,b,z,mid,simple,f,guard.E,guard.gainLower,gain]);
  }
  assert(sums.every(Number.isFinite)&&Number.isFinite(miss));
  return {mse:sums.map(t=>t/n),rate:count/n,certain:guard.gainLower/n,edit:guard.E/n,
          loss:Math.max(0,-minGain),miss,wrongBound,energyMax,finalBound:guard.errorLower,extra:extra/n,worse:worse/n,interior:interior/n,
          instant:rawLoss>1.e-8?1:0,clipMiss:lone,violated:driftFail,...(record?{hist}:{})};
}
export function run(row,n=2048){
  return Object.fromEntries(suite.map(desc=>[desc[0],scenario(row,desc,n)]));
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const requests=JSON.parse(readFileSync(0,'utf8'));
  console.log(JSON.stringify(requests.map(r=>run(r))));
}
