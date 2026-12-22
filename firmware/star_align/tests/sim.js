/* sim.js -- Monte Carlo of the whole procedure: a simulated telescope, sky and observer.  See sim.html; hash: mode,seed,mounts;mode,seed,mounts;... */
(function(){const lines=[];(location.hash.slice(1)||"star,1,10").split(";").forEach(job=>{
const S=StarAlign,{AS,AM,D2R,TAU}=S,cat=GB16_CATALOG,[mode,seed0,count,faults]=job.split(","),t0=performance.now(),FIELD=17.6*AM,R=FIELD/2;
let st=(+seed0*2654435761)>>>0;const rnd=()=>{st=(st+0x6D2B79F5)>>>0;let t=st;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296;};
const uni=(a,b)=>a+(b-a)*rnd(),g=(s)=>s*Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(TAU*rnd());
// faults the engine knows nothing about, name=value joined by "+" in the job; none are on in the normal runs (run_stress.py)
//   hyst  arcsec, the tube rests this far to one side or the other, by chance, each time it stops      enc   factor on the encoder errors
//   flex  arcsec, bending in shapes the 14 terms do not have                                           react s, spread of the reaction time
//   creep arcsec a minute, heading and tilt wander while aligning and after                            skew  s, slower on one side than the other
//   jump  arcsec, the mirrors shift once during the alignment                                          clock s, site deg: errors of the phone
//   sight deg, error of the naked-eye answer (normally 2.5)                                            wrong share of nights a wrong group is named
const F={};(faults||"").split("+").filter(Boolean).forEach(q=>{const[k,v]=q.split("=");F[k]=+v;});const SIGHT=(F.sight||2.5)*D2R;
function bend(M,az,alt){if(!F.hyst&&!F.flex&&!F.creep&&!F.jump)return[0,0];const w=M.w;let x=0,y=0;
  if(F.flex){x+=F.flex*AS*(.6*Math.sin(2*az+w[0])*Math.cos(alt)+.8*Math.sin(alt)*Math.sin(alt)*Math.cos(w[1]));y+=F.flex*AS*(.8*Math.sin(3*alt+w[2])+.6*Math.cos(2*az+w[3]));}
  if(F.hyst){x+=F.hyst*AS*(rnd()<.5?-1:1);y+=F.hyst*AS*(rnd()<.5?-1:1);}
  if(F.creep){const m=M.T()/60;x+=F.creep*AS*m*Math.cos(w[4])*Math.cos(alt);y+=F.creep*AS*m*Math.sin(w[4])*Math.cos(az+w[5]);}
  if(F.jump&&M.T()>300){x+=F.jump*AS*Math.cos(w[6]);y+=F.jump*AS*Math.sin(w[6]);}
  return[x,y];}
// the same encoder errors as controls/gb16_sim.py, plus a third harmonic of 4 arcsec that the engine knows nothing about
function encoder(){const p=[0,0,0,0].map(()=>uni(0,TAU)),lsb=TAU/2**20;
  const err=t=>(F.enc||1)*(32*Math.sin(t+p[0])+8*Math.sin(2*t+p[1])+3*Math.sin(360*t+p[2])+4*Math.sin(3*t+p[3]))*AS;
  return{read:t=>Math.round((t+err(t)+g(.6*AS))/lsb)*lsb,axis:c=>{let t=c;for(let k=0;k<4;k++)t=c-err(t);return t;}};}
function instrument(){return{IE:g(600*AS),NPAE:g(60*AS),CA:g(90*AS),TF:g(30*AS),ea:encoder(),ee:encoder()};}
function setUp(I){return[uni(-Math.PI,Math.PI),I.IE,g(500*AS),g(500*AS),I.NPAE,I.CA,I.TF,0,0,0,0,0,0,0];}
function world(){const lat=[40,40,40,-34,52][Math.floor(rnd()*5)]*D2R,lon=uni(-Math.PI,Math.PI),site={lat,lon,pressure:uni(780,1020),temp:uni(-5,20)};
  // the observer's site is typed to a tenth of a degree, the phone's clock is a second or two off, the refraction table 2 % off
  const real={lat:lat+uni(-1,1)*(F.site||.05)*D2R,lon:lon+uni(-1,1)*(F.site||.05)*D2R,pressure:site.pressure*1.02,temp:site.temp};
  let ms;do{ms=Date.UTC(2027,0,1)+uni(0,365*864e5);}while(S.sunPosition(S.jdFromMs(ms),site)[1]>-14*D2R);
  return{site,real,ms,dt:F.clock?(rnd()<.5?-1:1)*F.clock*1000:g(1500)};}
const trueSky=(W,ms)=>{const jd=S.jdFromMs(ms+W.dt);S.skyNow(cat,ms,W.site);return cat._app.map(a=>S.horizontal(a[0],a[1],jd,W.real));};
// where the tube really points for encoder readings
const points=(I,M,e)=>{const p=S.azalt(S.pointing(M,I.ea.axis(e[0]),I.ee.axis(e[1]))),b=bend(M,p[0],p[1]);return[p[0]+b[0]/Math.cos(p[1]),p[1]+b[1]];};
const offs=(p,q)=>[S.wrap(q[0]-p[0])*Math.cos(q[1]),q[1]-p[1]];
function centred(I,M,star,sx,sy){const b=bend(M,star[0],star[1]);sx-=b[0];sy-=b[1];const t=S.toEncoders(M,star[0]+sx/Math.cos(star[1]),star[1]+sy);return{ea:I.ea.read(t[0]),ee:I.ee.read(t[1])};}
function edges(){const v=1*AM,pr=(s)=>v*(.35+(s||0)+g(F.react||.12))+g(2*AS);               // 1 arcmin/s; reaction 0.35 s +- 0.12; soft edge 2 arcsec
  const c=S.centre({left:-R-pr(),right:R+pr(F.skew),up:R+pr(F.skew),down:-R-pr()},FIELD);return[c.x,c.y,c.ok];}
const stats=e=>{e=e.slice().sort((a,b)=>a-b);const q=p=>e[Math.min(e.length-1,Math.floor(p*e.length))];return{n:e.length,rms:Math.sqrt(e.reduce((s,v)=>s+v*v,0)/e.length),p50:q(.5),p95:q(.95),p99:q(.99),worst:e[e.length-1],in176:e.filter(v=>v<8.8).length/e.length,in82:e.filter(v=>v<4.1).length/e.length};};
function errors(W,I,M,f,ms,k,out){let n=0;while(n<k){const ra=uni(0,TAU),de=Math.asin(uni(-1,1)),q=S.horizontal(ra,de,S.jdFromMs(ms),W.site);if(q[1]<15*D2R||q[1]>80*D2R)continue;
  const t=S.horizontal(ra,de,S.jdFromMs(ms+W.dt),W.real),p=points(I,M,S.toEncoders(f.p,q[0],q[1]));out.push(S.separation(p,t)/AM);n++;}}
const out={mode,seed:+seed0,err:{},pred:{},time:{},fails:[],firstOk:0,idOk:0,nights:0,wrongFirst:0,overruled:0,sweeps:0,sweepT:[],missed:0,notseen:0};
let record=true;const put=(o,k,v)=>{if(record||o===out)(o[k]=o[k]||[]).push(v);};

function night(I,learned,maxStars,eye){                                      // eye: centre by eye to 30 arcsec instead of by the edges
  const W=world(),M=setUp(I),prior=S.priorFor(learned);let ms=W.ms,T=0;out.nights++;
  M.w=[0,0,0,0,0,0,0].map(()=>uni(0,TAU));M.T=()=>T;const adv=s=>{T+=s;ms+=s*1000;};
  let sky=S.skyNow(cat,ms,W.site),tru=trueSky(W,ms);const sun=S.sunPosition(S.jdFromMs(ms),W.site);
  const gs=S.groupsUp(cat,sky,null).filter(q=>q.centre[1]>22*D2R&&q.centre[1]<65*D2R);if(!gs.length){out.nights--;return null;}
  let G=gs[Math.floor(rnd()*gs.length)],guess=G,obs=null,f=null,ids=[];
  // the tube is pushed to the group; the observer taps where it points, good to 2.5 degrees; one time in 25 names a wrong group nearby
  const at=S.toEncoders(M,G.centre[0]+g(3*D2R),G.centre[1]+g(3*D2R));let enc=[I.ea.read(at[0]),I.ee.read(at[1])];adv(40);
  let pos=points(I,M,enc),sightAz=pos[0]+g(SIGHT)/Math.cos(pos[1]);
  if(rnd()<(F.wrong||.04)){const o=gs.filter(q=>q!==G);if(o.length){guess=o[Math.floor(rnd()*o.length)];sightAz=guess.centre[0]+g(SIGHT);out.wrongFirst++;}}
  for(let attempt=0;attempt<4&&!obs;attempt++){
    f=S.fromSight(enc,sightAz,prior);const L=S.leadStar(cat,sky,guess,sun,[]);if(!L){out.fails.push("no lead star");guess=G;sightAz=pos[0]+g(SIGHT)/Math.cos(pos[1]);continue;}
    const e0=S.toEncoders(f.p,...sky[L.i]),plan=S.sweepPlan(f,e0,FIELD,attempt>0&&guess===G);out.sweeps++;
    adv(Math.max(Math.abs(S.wrap(e0[0]-enc[0])),Math.abs(e0[1]-enc[1]))/D2R/2+4);
    sky=S.skyNow(cat,ms,W.site);tru=trueSky(W,ms);const p0=points(I,M,S.toEncoders(f.p,...sky[L.i]));
    let found=-1,ts=0,dir=1;const mag=cat.stars[L.i][4];
    for(const row of plan.rows){const hits=[];cat.stars.forEach((s,i)=>{if(s[4]>Math.max(2.2,mag+.9))return;const[dx,dy]=offs(p0,tru[i]);if(Math.abs(dy-row)<.9*R&&Math.abs(dx)<plan.half&&rnd()<.97)hits.push([dir*dx,i]);});
      hits.sort((a,b)=>a[0]-b[0]);if(hits.length){found=hits[0][1];ts+=(hits[0][0]+plan.half)/plan.rate;break;}ts+=plan.passTime+2;dir=-dir;}
    adv(ts);out.sweepT.push(ts);
    if(found<0){out.missed++;guess=G;sightAz=pos[0]+g(SIGHT)/Math.cos(pos[1]);continue;}
    if(found===L.i)out.firstOk++;
    adv(45);sky=S.skyNow(cat,ms,W.site);tru=trueSky(W,ms);const c=eye?[g(30*AS),g(30*AS)]:edges(),r=centred(I,M,tru[found],c[0],c[1]);
    const cand=S.identify(cat,[{...r,ms}],W.site,prior,{ia:f.p[0],sigma:3*D2R/Math.cos(tru[found][1])}).filter(x=>x.prob>1e-4);
    // each name in turn is tested on a second star: only the right one puts it in the eyepiece
    for(const h of cand.slice(0,4)){
      const o1={...r,ms,az:sky[h.ids[0]][0],alt:sky[h.ids[0]][1],sigma:(eye?30:10)*AS},f1=S.fit([o1],prior),nx=S.nextStar(cat,sky,f1,h.ids,{sun,enc:[r.ea,r.ee],sigma:o1.sigma,fieldRadius:R,group:G.ids});if(!nx)continue;
      const d=S.separation(points(I,M,S.toEncoders(f1.p,...sky[nx.i])),tru[nx.i]);adv(12);
      if(d>2.6*R){adv(12);continue;}
      if(d>.95*R){out.notseen++;adv(15);}
      obs=[o1];f=f1;ids=h.ids.slice();if(h!==cand[0])out.overruled++;if(h.ids[0]===found)out.idOk++;else out.fails.push("wrong star accepted "+cat.names[h.ids[0]]+" for "+(cat.names[found]||found));break;}
    if(!obs){out.fails.push("no name fitted");}
  }
  if(!obs){out.fails.push("gave up");return null;}
  let last=[obs[0].ea,obs[0].ee];
  for(let n=1;;n++){
    const key=(eye?"eye":"edge")+(learned?"+learned":"")+" "+n;const e=[];errors(W,I,M,f,ms,40,e);e.forEach(v=>put(out.err,key,v));put(out.pred,key,S.expected(f).p95);put(out.time,key,T);
    if(n>=maxStars)break;
    const nx=S.nextStar(cat,sky,f,ids,{sun,enc:last,sigma:(eye?30:10)*AS,fieldRadius:R,group:n===1?G.ids:null});if(!nx)break;
    const e1=S.toEncoders(f.p,...sky[nx.i]);adv(Math.max(Math.abs(S.wrap(e1[0]-last[0])),Math.abs(e1[1]-last[1]))/D2R/2+4+(eye?12:32));
    sky=S.skyNow(cat,ms,W.site);tru=trueSky(W,ms);const d=S.separation(points(I,M,S.toEncoders(f.p,...sky[nx.i])),tru[nx.i]);if(d>R){out.notseen++;adv(15);}
    const c=eye?[g(30*AS),g(30*AS)]:edges(),r=centred(I,M,tru[nx.i],c[0],c[1]),o={...r,ms,az:sky[nx.i][0],alt:sky[nx.i][1],sigma:(eye?30:10)*AS};
    put(out,"surprise",S.surprise(f,o));obs.push(o);ids.push(nx.i);f=S.solve(obs,prior);last=[r.ea,r.ee];
  }
  return S.learn(f);
}
// the alignment the design has now: three stars a third of a turn apart, centred by eye to 30 arcsec, instrument terms from the factory
function present(I,n){const W=world(),M=setUp(I),obs=[],p=S.priorFor(null);[4,5,6].forEach(j=>{p.mean[j]=M[j]+g(10*AS);p.info[j][j]=1/(1*AS)**2;});for(let j=7;j<14;j++)p.info[j][j]=1/(.01*AS)**2;[1,2,3].forEach(j=>p.info[j][j]=1/(3600*AS)**2);
  W.dt=0;W.real=W.site;for(let k=0;k<n;k++){const s=[k*TAU/Math.max(n,2)+uni(-25,25)*D2R,uni(25,70)*D2R],r=centred(I,M,s,g(30*AS),g(30*AS));obs.push({...r,az:s[0],alt:s[1],sigma:30*AS});}
  const f=S.fit(obs,p),e=[];errors(W,I,M,f,W.ms,40,e);e.forEach(v=>put(out.err,"present "+n,v));}
for(let k=0;k<+count;k++){const I=instrument();
  if(mode==="present"){present(I,2);present(I,3);}
  else if(mode==="eye")night(I,null,8,true);
  else if(mode==="learn"){let L=null;for(let q=0;q<4;q++){record=q===3;const r=night(I,L,record?5:6,false);if(!record)L=r||L;}}
  else night(I,null,10,false);}
out.ms=Math.round(performance.now()-t0);for(const k in out.err)out.err[k]=out.err[k].map(v=>+v.toFixed(4));out.surpriseBig=(out.surprise||[]).filter(v=>v>14).length+" of "+(out.surprise||[]).length;delete out.surprise;
lines.push(JSON.stringify(out));});document.getElementById("out").textContent=lines.join("\n");})();
