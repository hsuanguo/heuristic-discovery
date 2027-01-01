// An input shared by the baseline and guard. Only the scorer and observation generator see f.
import {scoreStream} from './compare.mjs';
import {readFileSync} from 'node:fs';
const data=JSON.parse(readFileSync(0,'utf8'));
const rows=data.map(r=>{
  const {opt,u,v,a,b,c}=r;
  const run=(f,V)=>scoreStream(opt,['voice',.35,0,0,0,V],i=>[u[i],v[i]+f[i],f[i]],u.length);
  return {fixed:run(a,0),jump:run(b,0),declared:run(b,2),tail:run(c,0)};
});
console.log(JSON.stringify(rows));
