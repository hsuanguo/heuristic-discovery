import {source} from './bench.mjs';
const [,,seed,n]=process.argv;
for(let g=0;g<Number(n);g++){
  const samples=source(seed,g);
  for(const a of [samples.u,samples.d,samples.y,samples.clean]){
    process.stdout.write(Buffer.from(a.slice(-5120).buffer));
  }
}
