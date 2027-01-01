// Runtime accounting. Replay the first existing stationary trace, without scoring a new group.
import {PrefixGuard} from './prefix.mjs';
import {rng} from '../round2/src/sim.mjs';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
const row=JSON.parse(readFileSync(0,'utf8'));
const tag=row.seed+'|cmp|ordinary',U=rng(tag+'|u'),V=rng(tag+'|v');
const count=2048,m=row.center.length;
let u=U.normal(),v=V.normal();
const s=[],b=[],x=new Float64Array(m),w=Float64Array.from(row.center);
for(let t=0;t<count;t++){
  u=.6*u+.8*U.normal();v=.45*v+Math.sqrt(1-.45*.45)*V.normal();
  x.copyWithin(1);x[0]=u;
  let f=0,a=0,e=0;
  for(let j=0;j<m;j++){f+=x[j]*row.truth[j];a+=x[j]*w[j];e+=x[j]*x[j];}
  s.push(u);b.push(a);
  const rate=.35*((f+.15*v)-a)/(.01+e);
  for(let j=0;j<m;j++)w[j]+=rate*x[j];
}
const times=[];let anchor=0,bytes=0;
for(let j=0;j<31;j++){
  const p=new PrefixGuard(row.center,row.inv,row.radius);
  const t0=performance.now();
  for(let t=0;t<count;t++)p.step(s[t],b[t]);
  const d=(performance.now()-t0)*1000/count;
  if(j>=10)times.push(d);
  anchor=p.errorLower;
  bytes=Object.values(p).reduce((n,v)=>n+(v instanceof Float64Array?v.byteLength:0),0);
}
console.log(JSON.stringify({times,anchor,bytes,node:process.version}));
