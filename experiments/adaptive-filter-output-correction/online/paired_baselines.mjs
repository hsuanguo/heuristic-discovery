// Retrospective accounting of fixed-path decisions on the streams in compare.mjs.
// Reconstruct only the already-scored predictions. Python verifies every final MSE.
import {readFileSync} from 'node:fs';
import {rng} from '../round2/src/sim.mjs';
import {PrefixGuard} from './prefix.mjs';
import {Limited} from './cap.mjs';

function dot(x,y) {
  let a = 0;
  for (let i=0; i<x.length; i++) a += x[i]*y[i];
  return a;
}

// The frozen compare.mjs keeps this class private. Preserve its arithmetic.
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

function trace({seed, truth, center, inv, radius}) {
  const m = center.length, n = 2048;
  const U = rng(seed+'|cmp|ordinary|u'), V = rng(seed+'|cmp|ordinary|v');
  const x = new Float64Array(m), px = new Float64Array(m);
  const w = [center.slice(), center.slice(), center.slice()];
  const p = Array.from({length:m}, () => new Float64Array(m));
  for (let i=0; i<m; i++) for (let j=0; j<m; j++) {
    for (let k=0; k<m; k++) p[i][j] += inv[i*m+k]*inv[j*m+k];
  }
  let u = U.normal(), v = V.normal();
  const guard = new PrefixGuard(center,inv,radius), weak = new Weak(m);
  const cap = new Limited(center,inv,radius,{limit:.05});
  const zeros = () => Array(9).fill(0);
  const sse = zeros(), peak = zeros(), last = zeros(), count = zeros();
  const energy = zeros(), shortfall = zeros(), final = zeros();
  let top = 0, bot = .01, midpoint = 0;
  for (let t=0; t<n; t++) {
    u = .6*u + Math.sqrt(1-.6*.6)*U.normal();
    v = .45*v + Math.sqrt(1-.45*.45)*V.normal();
    x.copyWithin(1); x[0] = u;
    const f = dot(truth,x), d = f + .15*v;
    const y = [dot(w[0],x),dot(w[1],x),dot(w[2],x),dot(center,x)];
    const b = y[0], mid = y[3], z = guard.step(u,b);
    const r = radius*Math.sqrt(dot(guard.a,guard.a));
    y.push(Math.min(mid+r,Math.max(mid-r,b)),
           b+Math.min(1,Math.max(0,top/bot))*(mid-b),
           z, cap.step(u,b), b+weak.step(guard.a,mid-b,radius));
    midpoint += ((b+y[8])/2-f)**2;
    top = .99*top+(mid-b)*(d-b);
    bot = .99*bot+(mid-b)**2;
    for (let j=0; j<y.length; j++) {
      sse[j] += (y[j]-f)**2;
      energy[j] += (y[j]-b)**2;
      const excess = sse[j]-sse[0];
      if (excess > 1e-8) { last[j] = t+1; count[j]++; }
      peak[j] = Math.max(peak[j],excess);
      final[j] = excess+energy[j];
      shortfall[j] = Math.max(shortfall[j],final[j]);
    }
    for (let j=0; j<2; j++) {
      const step = (j ? .02 : .35)*(d-y[j])/(.01+dot(x,x));
      for (let i=0; i<m; i++) w[j][i] += step*x[i];
    }
    for (let i=0; i<m; i++) px[i] = dot(p[i],x);
    const h = 1/(1+dot(x,px));
    for (let i=0; i<m; i++) {
      w[2][i] += h*px[i]*(d-y[2]);
      for (let j=0; j<m; j++) p[i][j] -= h*px[i]*px[j];
    }
  }
  return {mse:sse.map(s=>s/n), peak, last, count, shortfall, final, midpoint:midpoint/n};
}
console.log(JSON.stringify(JSON.parse(readFileSync(0,'utf8')).map(trace)));
