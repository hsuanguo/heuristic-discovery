// Physical output-displacement limit. The inner guard consumes any proposal.
import {PrefixGuard} from './prefix.mjs';
export class Limited extends PrefixGuard {
  constructor(center,inverse,radius,{limit=.05,...options}={}){
    super(center,inverse,radius,options);
    if(!Number.isFinite(limit)||limit<0)throw RangeError('finite nonnegative limit');
    this.limit=limit;
  }
  row(x,b,proposal){
    if(proposal===undefined){
      proposal=0;for(let i=0;i<this.m;i++)proposal+=x[i]*this.h[i];
    }
    if(!Number.isFinite(proposal)||!Number.isFinite(b))throw RangeError('invalid candidate');
    const d=proposal-b;
    return super.row(x,b,b+Math.max(-this.limit,Math.min(this.limit,d)));
  }
}
