// Node.js. A physically known uncertainty interval [-1,1] for a one-tap channel.
import {PrefixGuard} from './prefix.mjs';
import assert from 'node:assert/strict';
const guard=new PrefixGuard([0],[[1]],1);
for(const b of [2,-.5]){
  const z=guard.step(1,b);
  assert(guard.gainLower>=guard.E-1e-12);
  console.log({base:b,output:z,cumulativeSavingsAtLeast:guard.gainLower,baselineRmsAtLeast:guard.errorLower});
}
assert(Math.abs(guard.gainLower-2.25)<1e-7 && Math.abs(guard.E-1.25)<.001);
