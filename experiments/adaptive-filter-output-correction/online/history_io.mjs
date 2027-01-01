import {source,motion} from './bench.mjs';
const [,,seed,n,setting]=process.argv;
const cfg=setting==='jitter'?{...motion,jitter:true,key:'jitter'}:motion;
for(let g=0;g<Number(n);g++){
  const trace=source(seed,g,cfg);
  for(const a of [trace.u,trace.d,trace.y,trace.clean]){
    process.stdout.write(Buffer.from(a.slice(-5*4096).buffer));
  }
}
