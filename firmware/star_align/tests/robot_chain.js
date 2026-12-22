/* robot_chain.js -- for test_chain.py: before the page, the web connection (delays, the page's clock); after it, the observer */
(()=>{const real=window.fetch.bind(window),base="/"+location.pathname.split("/")[1],raf=window.setTimeout;let s=(+location.hash.slice(1)||1)*104729;
window.RND=()=>{s=(s+0x6D2B79F5)|0;let t=Math.imul(s^(s>>>15),s|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296;};
// the page's clock stands still while a request is on this PC's own wire; the delay of the telescope's Wi-Fi is added on the page's clock
let hold=0;const post=MessagePort.prototype.postMessage,wait=[];MessagePort.prototype.postMessage=function(m){if(hold)wait.push([this,m]);else post.call(this,m);};
window.TRUTH=null;window.wire=async(u,o)=>{hold++;let r,b,h;try{r=await real(base+u+(u.includes("?")?"&":"?")+"t="+Math.floor(performance.now()),o);b=await r.text();h=r.headers.get("X-Truth");}finally{hold--;if(!hold)wait.splice(0).forEach(([p,m])=>post.call(p,m));}if(h)window.TRUTH=JSON.parse(h);return{ok:r.ok,status:r.status,text:async()=>b,json:async()=>JSON.parse(b)};};
const sleep=t=>new Promise(f=>setTimeout(f,t));window.fetch=async(u,o)=>{await sleep(8+30*RND());const r=await window.wire(u,o);await sleep(8+30*RND()+(RND()<.02?250:0));return r;};})();
//SPLIT
(async()=>{const S=StarAlign,{AM,AS,D2R}=S,R=8.8*AM,cat=GB16_CATALOG,T=starAlignTest,$=i=>document.getElementById(i),log=[];CLOCK.start();Math.random=RND;
const set=await(await wire("/setup")).json(),site={lat:set.site[0]*D2R,lon:set.site[1]*D2R,pressure:850,temp:5},ph=[set.ph.slice(0,3),set.ph.slice(3)];TRUTH=TRUTH||set.state;
const err=(t,q)=>(32*Math.sin(t+q[0])+8*Math.sin(2*t+q[1])+3*Math.sin(360*t+q[2]))*AS,axis=(c,q)=>{let t=c;for(let k=0;k<4;k++)t=c-err(t,q);return t;};
const jdNow=()=>S.jdFromMs(TRUTH.ms+performance.now()-TRUTH.t),at=()=>{const d=Math.min(.6,Math.max(0,(performance.now()-TRUTH.t)/1000));return S.azalt(S.pointing(set.truth,TRUTH.c[0]+TRUTH.r[0]*d,TRUTH.c[1]+TRUTH.r[1]*d));};
const NB=cat.stars.findIndex(s=>s[4]>=3.1),seen=()=>{if(!cat._app)S.skyNow(cat,TRUTH.ms,site);const p=at(),jd=jdNow(),th=S.lst(jd,site.lon);let b=null;cat._app.slice(0,NB).forEach((a,i)=>{const q=S.horizontal(a[0],a[1],jd,site,th),d=S.separation(q,p);if(d<4*R&&(!b||d<b.d))b={i,d,x:S.wrap(q[0]-p[0])*Math.cos(q[1]),y:q[1]-p[1]};});return b;};
// the observer has pushed the tube to a star group before opening the page
let sky=S.skyNow(cat,TRUTH.ms,site);const gs=S.groupsUp(cat,sky,null).filter(g=>g.centre[1]>27*D2R&&g.centre[1]<62*D2R&&g.bright<2.8),G=gs[Math.floor(RND()*gs.length)];
if(set.visit===1){const w=()=>(RND()+RND()-1)*3*D2R,e=S.toEncoders(set.truth,G.centre[0]+w(),G.centre[1]+w());await wire(`/push?a=${e[0]}&e=${e[1]}`);}
let last="",busy=0,was=false,goto=null,ended=false;const vis=e=>!e.hidden,btn=v=>[...document.querySelectorAll("#btns button")].find(b=>b.dataset.v===String(v)),go=()=>document.querySelector("#btns button.go");
const later=(ms,f)=>{busy=1;setTimeout(async()=>{await f();busy=0;},ms);},tap=()=>later(280+140*RND(),()=>{if(vis($("tap")))$("tap").onpointerdown(new Event("x"));});
const end=async()=>{if(ended)return;ended=true;clearInterval(iv);const r={log,edges:(T.edges||[]).slice(-6),st:[TRUTH.r.map(v=>v/AS),seen()&&[seen().d/AM,seen().x/AM,seen().y/AM]],stars:T.result?T.result.stars:[],says:T.result?T.result.p95:99,min:performance.now()/6e4};
 try{if(T.error)throw T.error;if(!T.result)throw"stuck at: "+last;const p=JSON.parse(await(await wire("/gb16/align/record")).text()).fit.p,e=[];
  for(let k=0;k<400;k++){const az=RND()*S.TAU,alt=(15+65*RND())*D2R,c=S.toEncoders(p,az,alt),t=S.azalt(S.pointing(set.truth,axis(c[0],ph[0]),axis(c[1],ph[1])));e.push(S.separation(t,[az,alt])/AM);}e.sort((a,b)=>a-b);r.p95=e[380];
  // three go-tos with the telescope's own code; the farthest from the centre counts
  r.landed=0;const m=new HttpMount(),ups=cat.targets.filter(t=>{const q=S.skyNow(cat,TRUTH.ms,site)[t];return q[1]>25*D2R&&q[1]<70*D2R;});
  for(let k=0;k<3;k++){const t=ups[Math.floor(RND()*ups.length)];await m.track(...cat._app[t]);for(let s=await m.status();s.moving;s=await m.status())await new Promise(f=>setTimeout(f,200));await new Promise(f=>setTimeout(f,20000));await m.status();const q=S.horizontal(...cat._app[t],jdNow(),site);r.landed=Math.max(r.landed,S.separation(q,at())/AM);}
 }catch(e){r.error=String(e.stack||e);}
 await wire("/done",{method:"POST",body:JSON.stringify(r)});};
// Stop pressed in the middle of a movement; or the axis is blocked, and Resume
let step=0,p0=null;const rate=()=>Math.hypot(...TRUTH.r)/AM,special=async ti=>{const q=set.special,say=(ok,said)=>{ended=true;clearInterval(iv);return wire("/done",{method:"POST",body:JSON.stringify({ok,said})});},pos=async()=>{await wire("/truth");return TRUTH.c.slice();},far=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])/D2R*60,rest=t=>new Promise(f=>setTimeout(f,t));
 if(q==="not logged in"){if(step||!T.login)return true;step=1;busy=1;const t=ti,b=$("stop").hidden,m=new HttpMount();let e="";try{await m.track(1,.5);}catch(x){e=x.message;}$("stop").click();await rest(1500);const u=$("ti").textContent;await wire("/truth");await say(t==="Log in to the telescope first"&&!b&&!T.mount&&/403/.test(e)&&u==="Stopped"&&TRUTH.stops>0,`"${t}", go-to: ${e}; Stop: "${u}", stops ${TRUTH.stops}`);return true;}
 if(step===0){const slew=/^(Going to|Checking|Next)/.test(ti)&&p0&&far(TRUTH.c,p0)>20&&!TRUTH.r[0];p0=p0||TRUTH.c.slice();
  if(q==="stop in a go-to"?slew:q==="resume"?slew:q==="stop in a sweep"?ti.startsWith("Tap when a brilliant")&&rate()>20:/vanishes$/.test(ti)&&rate()>.8&&rate()<2){step=1;busy=1;
   if(q!=="resume"){$("stop").click();await rest(1500);const a=await pos();await rest(20000);const b=await pos();await say($("ti").textContent==="Stopped"&&far(a,b)<.1,`"${$("ti").textContent}", moved ${far(a,b).toFixed(2)}' in the 20 s after`);}
   else{await wire("/fault?slip=1");await rest(3000);const t1=$("ti").textContent;await wire("/fault?slip=0");const a=await pos();const g=go();if(!g){await say(false,t1+" / no button");return true;}g.click();await rest(1500);const t2=$("ti").textContent,m=new HttpMount(),b=await pos();let e="";try{await m.status();}catch(x){e=x.message;}
    // and a go-to works again
    const i=cat.targets.find(t=>{const k=S.skyNow(cat,TRUTH.ms,site)[t];return k[1]>30*D2R&&k[1]<60*D2R;});await m.track(...cat._app[i]);await rest(9000);const c=await pos();await say(t1==="The motors switched themselves off"&&t2==="The motors are on"&&!e&&far(a,b)<.1&&far(b,c)>60&&TRUTH.stops<3,`"${t1}", "${t2}" ${e}, moved ${far(a,b).toFixed(2)}' by itself, then a go-to ran ${(far(b,c)/60).toFixed(0)} deg`);}
   return true;}}
 return step>0;};
// what the eye sees is always now: ask the simulated mount when the page has not done so for a tenth of a second
const iv=setInterval(async()=>{if(busy||ended)return;if(performance.now()-TRUTH.t>90){busy=1;await wire("/truth");busy=0;if(ended)return;}const ti=$("ti").textContent;if(ti!==last){last=ti;log.push(ti);was=false;}if(T.error||performance.now()>2.4e6||log.length>90)return end();
 if(set.special&&await special(ti))return;
 if(vis($("tap"))){const t=$("tap").textContent,b=seen();if(t==="I see it"){if(b&&b.d<.9*R&&cat.stars[b.i][4]<2.6)tap();}else if(b&&b.d<R)was=true;else if(was){was=false;tap();}return;}
 if(vis($("list"))){const b=[...$("list").children].find(b=>+b.dataset.g===G.i);if(!b){T.error="group not offered";return;}later(300,()=>b.click());return;}
 if(ti==="Tap where the tube points"){if(btn(1)){btn(1).click();return;}const p=at(),q=T.pr&&T.pr([p[0]+(RND()+RND()-1)*4*D2R,p[1]]);if(q){const r=$("cv").getBoundingClientRect();$("cv").onpointerdown({clientX:r.left+q[0],clientY:r.top+q[1]});}return;}
 if(!document.querySelector("#btns button"))return;
 if(ti.startsWith("Is ")){const b=seen();if(b&&b.d<.6*R)return btn(1).click();if(b&&b.d<2.6*R){const k=Math.abs(b.x)>Math.abs(b.y)?(b.x>0?"1,0":"-1,0"):(b.y>0?"0,1":"0,-1"),e=document.querySelector(`#pad [data-d="${k}"]`);e.onpointerdown({preventDefault(){},pointerId:1});later(Math.max(150,Math.max(Math.abs(b.x),Math.abs(b.y))/(3*AM)*1000*.8),()=>e.onpointerup());return;}return btn(0).click();}
 if(ti.startsWith("Has the telescope been moved"))return btn(0).click();
 if(ti.startsWith("Aligned with"))return end();
 (go()||document.querySelector("#btns button")).click();},25);
})();
