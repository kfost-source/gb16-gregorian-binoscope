/* clock.js part: a clock of its own, so that a night takes seconds and every run with the same seed is the same */
window.CLOCK=(()=>{let now=0,n=0,q=[],on=true;const ch=new MessageChannel();window.performance.now=()=>now;const D=Date.now();Date.now=()=>(CLOCK.base===undefined?D:CLOCK.base)+now;
window.setTimeout=(f,ms)=>{q.push({t:now+Math.max(1,ms||0),n:++n,f});return n;};window.clearTimeout=i=>{q=q.filter(e=>e.n!==i);};window.requestAnimationFrame=f=>setTimeout(f,500);
window.setInterval=(f,ms)=>{const o={dead:false},g=()=>{if(!o.dead){setTimeout(g,ms);f();}};setTimeout(g,ms);return o;};window.clearInterval=o=>{o.dead=true;};
ch.port1.onmessage=()=>{if(!on)return;let b=0;for(let i=1;i<q.length;i++)if(q[i].t<q[b].t||(q[i].t===q[b].t&&q[i].n<q[b].n))b=i;const e=q.splice(b,1)[0];if(e){now=Math.max(now,e.t);try{e.f();}catch(x){window.starAlignTest&&(starAlignTest.error=String(x.stack||x));}}ch.port2.postMessage(0);};
return{start(){ch.port2.postMessage(0);},stop(){on=false;}};})();
//SPLIT
/* robot.js -- plays the observer in the finished page: looks, answers, taps with a human reaction time.  hash: seed,scenario
 * scenario 0: first night, then a second night after a move; 1: then one star without a move; 2: says "not moved" although it was */
(()=>{const [seed,sc]=(location.hash.slice(1)||"1,0").split(",").map(Number);let s=seed*7919;Math.random=()=>{s=(s+0x6D2B79F5)|0;let t=Math.imul(s^(s>>>15),s|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296;};
CLOCK.base=Date.UTC(2027,(seed*5)%12,3+seed,3);
const T=starAlignTest,S=StarAlign,{AM,D2R}=S,R=8.8*AM,cat=GB16_CATALOG,$=i=>document.getElementById(i),log=[],pre=document.createElement("pre");pre.id="out";pre.style.display="none";document.body.prepend(pre);
const vis=e=>!e.hidden,btn=v=>[...document.querySelectorAll("#btns button")].find(b=>b.dataset.v===String(v)),go=()=>document.querySelector("#btns button.go");
let G=null,last="",night=0,busy=0,nights=[],taps=0,was=false;const sky=()=>S.skyNow(cat,T.mount.ms,T.mount.site);
const NB=cat.stars.findIndex(s=>s[4]>=3.1),seen=()=>{const at=T.mount.pointing();let b=null;if(!cat._app)sky();const jd=S.jdFromMs(T.mount.ms),th=S.lst(jd,T.mount.site.lon);cat._app.slice(0,NB).forEach((a,i)=>{const q=S.horizontal(a[0],a[1],jd,T.mount.site,th),d=S.separation(q,at);if(d<4*R&&(!b||d<b.d))b={i,d,x:S.wrap(q[0]-at[0])*Math.cos(q[1]),y:q[1]-at[1]};});return b;};
const later=(ms,f)=>{busy=1;setTimeout(()=>{busy=0;f();},ms);};
const errs=()=>{const M=T.mount,e=[];const p=JSON.parse(M.record).fit.p;for(let k=0;k<400;k++){const az=Math.random()*S.TAU,alt=(15+65*Math.random())*D2R,c=S.toEncoders(p,az,alt),t=S.azalt(S.pointing(M.truth,M.axis(c[0],M.unit.pa),M.axis(c[1],M.unit.pe)));e.push(S.separation(t,[az,alt])/AM);}e.sort((a,b)=>a-b);return e[380];};
const finish=()=>{const bad=T.error||nights.length<2||nights.some(n=>n.p95>(n.stars.length<4?1.2:.8)||n.wrong);pre.textContent=(bad?"FAIL ":"PASS ")+JSON.stringify({seed,sc,edges:bad?T.edges.slice(0,3):0,cand:bad?T.candidates:0,nights,taps,error:T.error,last})+(bad?"\n"+log.slice(-30).join(" | "):"");clearInterval(iv);CLOCK.stop();fetch('/'+seed+','+sc,{method:'POST',body:pre.textContent+' virtual minutes '+(performance.now()/6e4).toFixed(0)});};
const iv=setInterval(()=>{if(busy)return;const ti=$("ti").textContent;if(ti!==last){last=ti;log.push(ti);was=false;}if(T.error||performance.now()>2.7e6||log.length>90)return finish();
 if(vis($("tap"))){const t=$("tap").textContent,b=seen();
  if(t==="I see it"){if(b&&b.d<.9*R&&cat.stars[b.i][4]<2.6)later(280+140*Math.random(),()=>{if(vis($("tap"))){taps++;$("tap").onpointerdown(new Event("x"));}});}
  else if(b&&b.d<R)was=true;else if(was){was=false;later(280+140*Math.random(),()=>{if(vis($("tap"))){taps++;$("tap").onpointerdown(new Event("x"));}});}return;}
 if(vis($("list"))){const b=[...$("list").children].find(b=>+b.dataset.g===G.i);later(300,()=>b.click());return;}
 if(ti==="Tap where the tube points"){if(btn(1)){btn(1).click();return;}const at=T.mount.pointing(),q=T.pr&&T.pr([at[0]+(Math.random()+Math.random()-1)*4*D2R,at[1]]);if(q){const r=$("cv").getBoundingClientRect();$("cv").onpointerdown({clientX:r.left+q[0],clientY:r.top+q[1]});}return;}
 if(!document.querySelector("#btns button"))return;
 if(ti.startsWith("Point the tube")){const g=S.groupsUp(cat,sky(),null).filter(g=>g.centre[1]>25*D2R&&g.centre[1]<62*D2R&&g.bright<2.8);G=g[Math.floor(Math.random()*g.length)];T.aim(...G.centre);later(200,()=>go().click());return;}
 if(ti.startsWith("Is ")){const b=seen();if(b&&b.d<.6*R)return btn(1).click();if(b&&b.d<2.6*R){const k=Math.abs(b.x)>Math.abs(b.y)?(b.x>0?"1,0":"-1,0"):(b.y>0?"0,1":"0,-1"),e=document.querySelector(`#pad [data-d="${k}"]`);e.onpointerdown({preventDefault(){},pointerId:1});later(Math.max(60,Math.max(Math.abs(b.x),Math.abs(b.y))/(3*AM)*1000*.8),()=>e.onpointerup());return;}return btn(0).click();}
 if(ti.startsWith("Has the telescope been moved"))return btn(0).click();
 if(ti.startsWith("Aligned with")){const M=T.mount,rec={stars:T.result.stars,says:+T.result.p95.toFixed(2),p95:+errs().toFixed(2),landed:T.landed&&+T.landed.toFixed(2)};
  const d=document.querySelector("#btns button.go");if(d&&T.landed===undefined&&d.dataset.v.length<2)return d.click();
  const b0=T.night0=(T.night0||0)+1;rec.wrong=false;nights.push(rec);T.landed=undefined;if(nights.length>=2)return finish();
  if(sc===1)M.place=()=>{};btn("move").click();if(sc)setTimeout(()=>{},0);return;}
 (go()||document.querySelector("#btns button")).click();},25);
if(sc)Object.defineProperty(T,"moved",{get:()=>false,set(){}});
CLOCK.start();
})();
