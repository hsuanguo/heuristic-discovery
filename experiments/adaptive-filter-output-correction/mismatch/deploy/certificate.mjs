// See certificate/THEORY.md. Two questions share ONE simultaneous noise event.
// Finite, ordinarily scaled real data. No division or root in the streaming tests.
const vec = n => new Float64Array(n);
function lane(m) {
  return {h: new Int8Array(m), Q: vec(m), live: vec(m), d: vec(m), C: vec(2*m-1)};
}
function stats(m) {
  return {T:vec(m), B:vec(m), energy:0, live:0, lanes:[lane(m),lane(m)]};
}
function copy(data) {
  return {T:data.T.slice(), B:data.B.slice(), energy:data.energy, live:data.live,
    lanes:data.lanes.map(a=>({Q:a.Q.slice(), live:a.live.slice(), d:a.d.slice(), C:a.C.slice()}))};
}
function add(a,s,u,d,e,m) {
  a.h.copyWithin(1); a.h[0]=s;
  if (!s) return;
  for (let j=0;j<m;j++) {
    a.Q[j]+=s*a.h[j];
    a.live[j]+=s*e[j];
    a.d[j]+=s*d[j];
  }
  for (let j=0;j<2*m-1;j++) a.C[j]+=s*u[j];
}
function terms() {
  return {at:0,peak:0,peakG:0,sq:0,l1:0,P:0,G:0};
}
function save(b,j,r,G) {
  if (Math.abs(r)>b.peak) { b.peak=Math.abs(r); b.peakG=G; b.at=j; }
  b.l1+=Math.abs(r); b.sq+=r*r;
}
function applyRow(T,w,j) {
  let r=0;
  for(let k=0;k<w.length;k++) r+=T[Math.abs(j-k)]*w[k];
  return r;
}
function pack(b,count) {
  return [{c:b.peak, p:count, l:1, g:b.peakG, j:b.at},
          {c:b.sq, p:Math.max(0,b.P), l:b.l1, g:b.G, j:-1}];
}
// A scaled comparison with sqrt(R) > sqrt(X) + sqrt(Y) + sqrt(Z).
function beyond(R,X,Y,Z) {
  if (!(R>X)) return false;
  const b=R+X-Y-Z;
  if (!(b>0)) return false;
  const d=b*b-4*(R*X+Y*Z);
  return d>0 && d*d>64*(R*X)*(Y*Z);
}
function distance(z,E,N,k,eps) {
  // r is the squared radius of the error ball. Scale by five throughout.
  const r=eps*eps*N, q=7*k*z.l*z.l;
  if (!(5*z.p>q)) return false;
  const h=5*z.c*z.c-q*E-5*r*z.p;
  return h>0 && h*h>20*r*q*Math.max(0,z.p*E-z.c*z.c);
}
function coefficient(z,V,D,k,eps) {
  const q=7*k*z.l*z.l;
  return beyond(5*z.c*z.c,5*eps*eps*z.g,q*V,q*eps*eps*D);
}
function tolerance(eps) {
  if (!Number.isFinite(eps)||eps<0) throw RangeError('finite nonnegative tolerance required');
}
export class Result {
  constructor(first,through,q,k,E,V,D,lanes,m) {
    Object.assign(this,{first,through,at:through+2*m,q,k,E,V,D,lanes,rows:through-first-m+1});
  }
  exceedsRms(eps,field='live') {
    tolerance(eps);
    if (field!=='live' && field!=='frozen') throw RangeError('live or frozen required');
    const energy=field==='live'?this.E:this.V;
    return this.lanes.some(a=>a[field].some(z=>distance(z,energy,this.rows,this.k,eps)));
  }
  exceedsWeights(eps) {
    tolerance(eps);
    return this.lanes.some(a=>a.frozen.some(z=>coefficient(z,this.V,this.D,this.k,eps)));
  }
}

// Exposed separately for algebra checks or additional queries on a saved snapshot.
// Passing a reference to mutable streaming state instead of a snapshot is invalid.
export class Review {
  constructor(data,weights,first,through,q,k) {
    const w=Float64Array.from(weights), m=data.T.length;
    if (w.length!==m || !w.every(Number.isFinite)) throw RangeError('M finite weights required');
    this.jobs=data.lanes.map(a=>({a,live:terms(),frozen:terms(),r:vec(m)}));
    Object.assign(this,{m,w,data,first,through,q,k,row:0,D:data.T[0],V:data.energy});
    for(let j=1;j<m;j++) this.D+=2*Math.abs(data.T[j]);
  }
  next() {
    const {m,w,data,jobs}=this, j=this.row++;
    if (j>=2*m) throw Error('review is complete');
    if (j<m) {
      this.V+=w[j]*(applyRow(data.T,w,j)-2*data.B[j]);
      for (const b of jobs) {
        const {a,live,frozen}=b;
        let value=a.d[j],norm=0;
        for (let k=0;k<m;k++) {
          const c=a.C[m-1+j-k];
          value-=c*w[k]; norm+=c*c;
        }
        b.r[j]=value;
        save(live,j,a.live[j],0); save(frozen,j,value,norm);
        live.P+=a.live[j]*applyRow(a.Q,a.live,j);
      }
      return null;
    }
    const col=j-m;
    for (const b of jobs) {
      let g=0;
      for (let k=0;k<m;k++) g+=b.r[k]*b.a.C[m-1+k-col];
      b.frozen.G+=g*g;
      b.frozen.P+=b.r[col]*applyRow(b.a.Q,b.r,col);
    }
    if (j+1<2*m) return null;
    const lanes=jobs.map(b=>({live:pack(b.live,b.a.Q[0]),frozen:pack(b.frozen,b.a.Q[0])}));
    const result=new Result(this.first,this.through,this.q,this.k,data.live,Math.max(0,this.V),
                            this.D,lanes,m);
    for(const v of [result.E,result.V,result.D,...lanes.flatMap(a=>[...a.live,...a.frozen])
        .flatMap(z=>[z.c,z.p,z.l,z.g])])
      if(!Number.isFinite(v)) throw RangeError('numerical overflow in certificate');
    return result;
  }
}

// first is a zero-based index. through and at are exclusive sample counts.
// A span of zero selects growing prefixes, otherwise disjoint fixed frames.
export class Certificate {
  constructor(taps=32,{span=0}={}) {
    if (!Number.isInteger(taps)||taps<2||taps>65536) throw RangeError('2 to 65536 taps required');
    if (!Number.isSafeInteger(span)||span<0||(span!==0&&span<4*taps))
      throw RangeError('span must be zero or at least 4*M');
    this.m=taps; this.span=span; this.total=0; this.q=0; this.k=0; this.power=1;
    this.limit=Math.min(taps>>1,128);
    this.review=null;
    this._reset();
  }
  _reset() {
    const m=this.m;
    this.first=this.total; this.end=this.span||8*m; this.data=stats(m);
    this.u=vec(2*m-1); this.d=vec(m); this.e=vec(m);
    this.G=vec(8); this.H=vec(8);
  }
  step(sample,desired,prediction,weights) {
    if (!Number.isFinite(sample)||!Number.isFinite(desired)||!Number.isFinite(prediction))
      throw RangeError('finite samples required');
    const {m,data,u,d,e,G,H}=this;
    const t=this.total-this.first;
    if (t+1===this.end && (weights?.length!==m || !Array.from(weights).every(Number.isFinite)))
      throw RangeError('M finite weights required at checkpoint');
    let out=null;
    if (this.review) {
      out=this.review.next();
      if (out) this.review=null;
    }
    u.copyWithin(0,1); u[2*m-2]=sample;
    d.copyWithin(0,1); d[m-1]=desired;
    e.copyWithin(0,1); e[m-1]=desired-prediction;
    for (let j=0;j<m;j++) data.T[j]+=sample*u[2*m-2-j];
    if (t>=m-1) {
      for(let j=0;j<m;j++) data.B[j]+=desired*u[2*m-2-j];
      data.energy+=desired*desired; data.live+=e[m-1]*e[m-1];
    }
    const i=t-m+1,s=i&-i;
    let sign=0;
    // A zero low 32-bit word also means that the true spacing exceeds the cap.
    if (i>=1 && s>0 && s<=this.limit) {
      const j=31-Math.clz32(s), z=u[m-1-s]+u[m-1+s], center=u[m-1];
      sign=Math.sign(G[j]*center-z*H[j]);
      G[j]+=z*z; H[j]+=z*center;
    }
    if (i>=m-1) {
      add(data.lanes[0],s===1?sign:0,u,d,e,m);
      add(data.lanes[1],sign,u,d,e,m);
    }
    this.total++;
    if (t+1===this.end) {
      this.q++;
      const target=80*m*this.q*(this.q+1);
      while(this.power<=target) { this.k++; this.power*=2; }
      if (this.review) throw Error('overlapping review');
      this.review=new Review(copy(data),weights,this.first,this.total,this.q,this.k);
      if (this.span) this._reset(); else this.end*=2;
    }
    return out;
  }
}
