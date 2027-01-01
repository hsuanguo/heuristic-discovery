// Frozen v2 signals and scores. Algorithms receive only a contiguous
// (newest-first) M+1 sample window and the current scalar target.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
export const N=3072, mid=N/2;
export const core=['white','ar','noise','impulse','jump','gain'];
export const main=[...core,'burst','mixed','overlap','whiteJump'];
export const extra=['negative','long','loud','quiet','small','drift','burst64','coloredBurst','temporary'];
export const split={
  screen:{seed:'r2-search-4107',groups:12},
  dev:{seed:'r2-search-4107',groups:32},
  select:{seed:'r2-select-8214',groups:64}
};
export const avg=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
export const db=x=>10*Math.log10(Math.max(1e-15,x));
export function rng(key){
  let page=0, offset=0, buf=Buffer.alloc(0);
  function uni(){
    if(offset===buf.length){
      buf=createHash('shake256',{outputLength:32768}).update(key+'|'+page++).digest();
      offset=0;
    }
    const v=buf.readUInt32LE(offset);
    offset+=4;
    return (v+.5)*2**-32;
  }
  let other=null;
  function normal(){
    if(other!==null){const v=other; other=null; return v;}
    const r=Math.sqrt(-2*Math.log(uni())),t=2*Math.PI*uni();
    other=r*Math.sin(t);
    return r*Math.cos(t);
  }
  return {uni,normal,choose:xs=>xs[Math.floor(uni()*xs.length)]};
}
function unit(x){
  const s=Math.hypot(...x);
  return x.map(v=>v/s);
}
const lengths=[2,4,8,16,32];
export function generate(seed,g,name){
  assert([...main,...extra].includes(name));
  const {uni,normal,choose}=rng('r2|'+seed+'|'+g+'|'+name);
  const m=name==='long'?64:32;
  const path=()=>unit(Float64Array.from({length:m},normal));
  const a=path(),alt=path();
  const change=['jump','whiteJump','overlap','small'].includes(name);
  const b=name==='small'?unit(a.map((v,i)=>v+.2*alt[i])):change?alt:a;
  const rho=({ar:.9,burst:.8,jump:.8,overlap:.8,negative:-.95,long:.9,loud:.9,
    quiet:.6,small:.8,drift:.8,burst64:.8,coloredBurst:.8,temporary:.8})[name]
    ??(name==='mixed'?choose([0,.6,.9]):0);
  const eta=name==='noise'?.8:0;
  let u=normal(),v=normal();
  const samples=new Float64Array(N+m), d=new Float64Array(N), dry=new Float64Array(N);
  const r=Math.sqrt(1-rho*rho),s=Math.sqrt(1-eta*eta);
  const moving=name==='drift'?new Array(N):null;
  for(let t=-m;t<N;t++){
    u=rho*u+r*normal();
    const gain=name==='gain'&&t>=0?[1,.125,4,1][Math.floor(t/(N/4))]
      :name==='quiet'&&t>=768&&t<1536?1/128:1;
    samples[t+m]=gain*u;
    if(t<0)continue;
    let h=t<mid?a:b;
    if(moving){
      const z=t/(N-1);
      h=moving[t]=unit(a.map((w,i)=>w*(1-z)+alt[i]*z));
    }
    let y=0;
    for(let k=0;k<m;k++)y+=samples[t+m-k]*h[k];
    v=eta*v+s*normal();
    dry[t]=y;
    d[t]=y+(name==='loud'?.3:.03)*v;
  }
  const events=[];
  function event(start,len,sd){
    let noise=normal();
    const end=Math.min(N,start+len);
    for(let t=start;t<end;t++){
      if(name==='temporary'){
        // Mimic an actual path switch for 64 samples, then return.
        let altY=0;
        for(let k=0;k<m;k++)altY+=samples[t+m-k]*alt[k];
        d[t]+=altY-dry[t];
      }else{
        noise=name==='coloredBurst'?.9*noise+Math.sqrt(.19)*normal():normal();
        d[t]+=sd*noise;
      }
    }
    events.push({start,len:end-start,sd});
  }
  if(name==='impulse'||name==='burst'){
    const len=name==='impulse'?1:8;
    for(let j=0;j<N;j++)if(uni()<(len===1?.02:.0025)){event(j,len,4);j+=len-1;}
  }
  if(name==='mixed'){
    for(let i=0;i<6;i++)event(512+448*i+Math.floor(128*uni()),choose(lengths),choose([.5,1,2,4]));
  }
  if(name==='overlap')event(mid,choose(lengths),choose([2,4]));
  if(name==='burst64'||name==='coloredBurst'||name==='temporary'){
    for(let i=0;i<3;i++)event(768+i*768+Math.floor(128*uni()),name==='coloredBurst'?32:64,
      name==='temporary'?1:name==='burst64'?4:2);
  }
  return {samples,d,dry,a,b,moving,m,change,events,name,g};
}
export function initialize(raw){
  const x=new Float64Array(raw.m+1);
  for(let k=0;k<raw.m;k++)x[k]=raw.samples[raw.m-1-k];
  return x;
}
export class Divergence extends Error {}
export function trace(make,raw,adapter=null){
  const {m,samples,d,dry,a,b,moving,change,events}=raw;
  const x=initialize(raw), f=make(m);
  assert(f.w instanceof Float64Array && f.w.length===m && f.w.every(v=>v===0));
  let sum=0,tail=0,peak=0,signal=0,error=0,run=0,start=change?mid+1:N+1,recover=mid+1,post=0;
  let ev=0, restartsNear=0, firstBoost=mid+1, lastRestart=0;
  const diag=f.counters;
  for(let t=0;t<N;t++){
    x.copyWithin(1,0,m);
    x[0]=samples[m+t];
    let y=0;
    if(adapter)y=adapter(f,x,d[t]);
    else {
      for(let k=0;k<m;k++)y+=f.w[k]*x[k];
      const prediction=f.step(x,d[t]);
      if(!Number.isFinite(prediction)||!Number.isFinite(y))throw new Divergence('nonfinite prediction at '+t);
      if(Math.abs(prediction-y)>1e-10*(1+Math.abs(y)))throw Error('prior prediction mismatch at '+t);
    }
    if(!Number.isFinite(y))throw new Divergence('nonfinite output at '+t);
    signal+=dry[t]*dry[t]; error+=(dry[t]-y)**2;
    const h=moving?moving[t]:t<mid?a:b;
    let q=0;
    for(let k=0;k<m;k++)q+=(f.w[k]-h[k])**2;
    if(!(q<=1e6))throw new Divergence('invalid q at '+t);
    sum+=q;
    if(t>=N-512)tail+=q;
    if(t>=mid&&t<mid+128)post+=q;
    if(q>peak)peak=q;
    if(change&&t===mid)run=0;
    run=q<=.01?run+1:0;
    if(run===32){
      if(!change||t<mid)start=Math.min(start,t-30);
      else recover=Math.min(recover,t-mid-30);
    }
    if(diag){
      while(ev<events.length && t>=events[ev].start+events[ev].len+16)ev++;
      const near=ev<events.length && t>=events[ev].start;
      if(diag.restart>lastRestart){
        if(near)restartsNear++;
        if(t>=mid&&firstBoost===mid+1)firstBoost=t-mid+1;
        lastRestart=diag.restart;
      }
    }
  }
  const result={score:db(sum/N),tail:db(tail/512),start,hit:+(start<=(change?mid:N)),out:db(error/signal),peak:db(peak)};
  if(change)Object.assign(result,{recover,recovered:+(recover<=mid),post:db(post/128)});
  if(diag){
    for(const [k,v] of Object.entries(diag)){
      assert(Number.isFinite(v)&&!(k in result));
      result[k]=v;
    }
    if('restart' in diag){
      result.boostNear=restartsNear;
      if(change)result.firstBoost=firstBoost;
    }
  }
  return result;
}
export function collect(seed,groups,names=main){
  return names.map(n=>Array.from({length:groups},(_,g)=>generate(seed,g,n)));
}
export function summarize(rows){
  const regimes={};
  for(const [name,list] of Object.entries(rows)){
    const summary={};
    for(const k of Object.keys(list[0])){
      const v=avg(list.map(row=>row[k]));
      assert(Number.isFinite(v)); summary[k]=v;
    }
    regimes[name]=summary;
  }
  const aggregate=(names,k)=>avg(names.map(n=>regimes[n][k]));
  return {regimes,S6:aggregate(core,'score'),S10:aggregate(main,'score'),tail6:aggregate(core,'tail'),
    tail10:aggregate(main,'tail'),out10:aggregate(main,'out')};
}
export function evaluate(make,panel,adapter=null){
  const rows={},failures=[];
  for (const arr of panel){
    const n=arr[0].name;
    rows[n]=[];
    for (const raw of arr){
      try{rows[n].push(trace(make,raw,adapter));}
      catch(e){
        if(!(e instanceof Divergence))throw e;
        failures.push({name:n,g:raw.g,error:e.message});
        if(main.includes(n))return {failures};
        delete rows[n];
        break;
      }
    }
    if(rows[n])assert.equal(rows[n].length,arr.length);
  }
  return {...summarize(rows),rows,failures};
}
export function criteria(a,b){
  const s=name=>a.regimes[name].score-b.regimes[name].score;
  return {burst:s('burst')+6,mixed:s('mixed')+4,overlap:s('overlap')+1,
    core:a.S6-b.S6-.25,track:a.regimes.jump.recover-1.2*b.regimes.jump.recover};
}
