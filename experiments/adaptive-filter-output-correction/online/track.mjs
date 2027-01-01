// Evaluation-only sources. Every controller sees contiguous samples; truth and switch data stay here.
import {rng} from '../round2/src/sim.mjs';
import {Filter} from '../mismatch/deploy/dcs.mjs';
import {M,N,source,old} from './bench.mjs';
import {readFileSync} from 'node:fs';
function unit(p){const u=Float64Array.from({length:M},p.normal);return u.map(v=>v/Math.hypot(...u));}
function shifted(seed,g,key){
  const stem='fresh|'+key+'|'+g+'|'+seed;
  const A=rng(stem+'|U'),B=rng(stem+'|V'),H=rng(stem+'|H'),T=rng(stem+'|T');
  const h=unit(H),alt=unit(H);
  const t0=key==='two'?256+Math.floor(T.uni()*1300):256+Math.floor(T.uni()*3300);
  const t1=2450+Math.floor(T.uni()*1350);
  const ramp=Math.min(N-t0,128+Math.floor(T.uni()*900));
  const f=new Filter(M),x=new Float64Array(M);
  let a=A.normal(),b=B.normal();
  const [u,d,y,clean]=Array.from({length:4},()=>new Float64Array(N));
  for(let t=-N;t<N;t++){
    a=.6*a+.8*A.normal();b=.7*b+Math.sqrt(.51)*B.normal();
    x.copyWithin(1);x[0]=a;
    const q=key==='zero'?0:key==='two'?+(t>=t0&&t<t1)*.5:key==='ramp'?
      Math.min(1,Math.max(0,(t-t0)/ramp)):+(t>=t0);
    let s=0;
    for(let j=0;j<M;j++)s+=x[j]*(h[j]+q*(alt[j]-h[j]));
    const val=s+.15*b+(key==='shared'?.35*x[0]:0);
    const p=f.step(a,val);
    if(t>=0){
      u[t]=a;d[t]=val;clean[t]=s;y[t]=key==='zero'?s:p;
    }
  }
  return {u,d,y,clean};
}
function write(a){process.stdout.write(Buffer.from(a.buffer,a.byteOffset,a.length*8));}
const [seed,begin,end]=JSON.parse(readFileSync(0,'utf8'));
for(let g=begin;g<end;g++){
  const root=source(seed,g);
  const C=old(root);
  for(const item of [root,...['random','two','ramp','shared','zero'].map(k=>shifted(seed,g,k))]){
    for(const key of ['u','d','y','clean'])write(item[key]);
  }
  for(const s of [4096,1024,512,256])write(Float64Array.from(C[s]));
}
