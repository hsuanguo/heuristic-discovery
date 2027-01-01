import {PrefixGuard} from './prefix.mjs';
import {Filter} from '../mismatch/deploy/dcs.mjs';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
function simulate(v,truncate=false) {
  const {h,R,radius,options,raw}=v;
  const guard=new PrefixGuard(h,R,radius,options);
  const f=new Filter(h.length);
  const result=[];
  for(let i=0;i<(truncate?Math.floor(raw.length/2):raw.length);i++){
    const [x,d,s]=raw[i];
    const b=f.step(x,d);
    const z=guard.step(x,b,s??undefined);
    result.push([b,z,guard.H,guard.E,guard.gainLower,guard.errorLower]);
  }
  return result;
}
let bad=0;
const v=new PrefixGuard([0,0],[[1,1],[0,1]],.1);
for(const fn of [()=>v.step(NaN,0),()=>v.row([0],1),()=>v.step(1,NaN),()=>v.step(0,0,Infinity),
  ()=>new PrefixGuard([1],[1],-1),()=>new PrefixGuard([1],[],.1),()=>new PrefixGuard([1],[1],NaN),
  ()=>new PrefixGuard([0],[1e300],1).step(1e300,1)]){assert.throws(fn);bad++;}
assert.equal(v.count,0);
const scenarios=JSON.parse(readFileSync(0,'utf8'));
const answers=scenarios.map(v=>{
  const a=simulate(v),p=simulate(v,true);
  assert.deepEqual(p,a.slice(0,p.length));
  const t=structuredClone(v);
  for(let i=p.length;i<v.raw.length;i++)t.raw[i]=[-v.raw[i][0],v.raw[i][1]*3,33];
  assert.deepEqual(simulate(t).slice(0,p.length),p);
  return a;
});
console.log(JSON.stringify({answers,bad}));
