// Paired source and frozen old methods. Only the evaluator can see the clean output.
import {Filter} from '../mismatch/deploy/dcs.mjs';
import {Certificate} from '../mismatch/deploy/certificate.mjs';
import {displays} from '../mismatch/certificate/score.mjs';
import {rng} from '../round2/src/sim.mjs';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';

export const M=32,N=4096;
const vec=n=>new Float64Array(n);
function unit(gen,m=M) {
  const a=Float64Array.from({length:m},gen.normal);
  let r=0;for(const v of a)r+=v*v;
  r=Math.sqrt(r);return a.map(v=>v/r);
}
function dot(a,b){
  let s=0;for(let j=0;j<a.length;j++)s+=a[j]*b[j];return s;
}
export const motion={key:'motion',rho:.6,eta:.7,sigma:.15,period:2048};
export function source(seed,g,opt=motion,frames=8) {
  const {key,rho,eta,sigma,period}=opt;
  const prefix='online|'+seed+'|'+g+'|'+key;
  const U=rng(prefix+'|u'),V=rng(prefix+'|v'),A=rng(prefix+'|system'),T=rng(prefix+'|time');
  const h=unit(A),other=unit(A),f=new Filter(M),x=vec(M);
  let u=U.normal(),v=V.normal(),b=false;
  const s=Math.sqrt(1-rho*rho),r=Math.sqrt(1-eta*eta);
  const n=frames*N,z=vec(n),d=vec(n),y=vec(n),clean=vec(n),switches=[];
  let next=opt.jitter?Math.floor(period*(.5+T.uni())):period;
  for(let t=0;t<n;t++){
    u=rho*u+s*U.normal();v=eta*v+r*V.normal();
    if(t===next){
      switches.push(t);
      b=!b;
      next+=opt.jitter?Math.floor(period*(.55+.9*T.uni())):period;
    }
    x.copyWithin(1);x[0]=z[t]=u;
    clean[t]=dot(b?other:h,x);
    d[t]=clean[t]+sigma*v;
    y[t]=f.step(u,d[t]);
  }
  return {u:z,d,y,clean,switches};
}
export function old({u,d,y},spans=[4096,1024,512,256],lastOnly=false){
  const n=u.length,frames=n/N,t0=lastOnly?n-N:0;
  assert.equal(n%N,0);const zero=vec(M),answer={};
  for(const span of spans) {
    const c=new Certificate(M,{span}),o=vec(frames);
    // All four baselines run as standalone comparisons. Advancing the clock
    // between disjoint reports only changes the pre-budgeted q and k.
    if(lastOnly){c.total=t0;c.q=t0/span;c._reset();}
    let seen=0;
    for(let i=t0;i<n+2*M;i++){
      const out=c.step(i<n?u[i]:0,i<n?d[i]:0,i<n?y[i]:0,zero);
      if(!out)continue;
      ++seen;
      const x=displays(out).live[0];assert(Number.isFinite(x));
      o[Math.floor((out.through-1)/N)]+=x*x*(span-M+1);
    }
    assert.equal(seen,(n-t0)/span);
    answer[span]=Array.from(o,h=>Math.sqrt(h/(N-M+1)));
  }
  return answer;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const [,,seed,n]=process.argv;
  for(let g=0;g<Number(n);g++){
    const samples=source(seed,g),prior=old(samples,undefined,true);
    const values=Float64Array.from([4096,1024,512,256].map(b=>prior[b].at(-1)));
    for(const a of [samples.u,samples.d,samples.y,samples.clean,values]){
      process.stdout.write(Buffer.from(a.slice(-N).buffer));
    }
  }
}
