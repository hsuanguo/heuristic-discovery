// Offline display and baselines only. The deployed threshold test uses neither root nor ratio.
export function bounds(z,energy,frame){
  const {p,c,l,g}=z;
  const a=Math.sqrt(1.4*frame.k)*l, root=Math.sqrt(energy), m=Math.sqrt(frame.rows);
  const gap=Math.max(0,c-a*root);
  const cone=p>a*a && gap>0 ?
    Math.max(0,c*Math.sqrt(p-a*a)-a*Math.sqrt(Math.max(0,p*energy-c*c)))/(p*m):0;
  const triangle=gap>0?gap/((Math.sqrt(p)+a)*m):0;
  const weights=gap>0 ? gap/(Math.sqrt(g)+a*Math.sqrt(frame.D)):0;
  const indirect=frame.D>0 ? cone*m/Math.sqrt(frame.D):0;
  return {cone,triangle,weights,indirect};
}
export function displays(frame){
  const result={};
  for(const field of ['live','frozen']){
    const E=field==='live'?frame.E:frame.V;
    const arr=frame.lanes.flatMap(a=>a[field].map(z=>bounds(z,E,frame)));
    const peak=k=>Math.max(arr[0][k],arr[2][k]);
    const fine=k=>Math.max(arr[0][k],arr[1][k]);
    const all=k=>Math.max(arr[2][k],arr[3][k]);
    const best=k=>Math.max(fine(k),all(k));
    const label=field==='live'?'live':'frozen';
    result[label]=[best('cone'),best('triangle'),peak('cone'),fine('cone'),all('cone')];
    if(field==='frozen')result.weights=[best('weights'),best('indirect'),peak('weights'),fine('weights'),all('weights')];
  }
  return result;
}
