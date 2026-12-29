const E=(f,a)=>p.evaluate(f,a);
await E(()=>{demo.eyeShow(false);demo.setCover(true);window.b64=a=>{let s='';const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)};
window.geoOf=(root,skip)=>{const inv=demo.world.matrixWorld.clone().invert(),R=[];for(const k of Object.keys(demo.G)){if(!root(k))continue;for(const o of demo.G[k].children){if(!o.isMesh||!o.userData.t)continue;if(k==='bd')continue;const M=inv.clone().multiply(o.matrixWorld),q=o.geometry.attributes.position,V=new Float32Array(q.count*3),v=new demo.THREE.Vector3();for(let j=0;j<q.count;j++){v.fromBufferAttribute(q,j).applyMatrix4(M);V.set([v.x,v.y,v.z],j*3)}R.push([k,o.material.name||Object.entries(DATA.materials).length&&o.userData.m||'',b64(V),b64(new Uint32Array(o.geometry.index.array))])}}return R};
window.matOf=k=>demo.world.matrixWorld.clone().invert().multiply(demo.G[k].matrixWorld).elements.slice()});
const out={};
const MV=['cx','cv'];
for(const alt of ([0,32,58])){
 await E(a=>{demo.m.alt=a;demo.m.va=0;demo.pose();demo.cover.u=0.0001;demo.coverPose();demo.world.updateMatrixWorld(true)},alt);
 const fixed=await E(()=>geoOf(k=>!/^(cv|cx|e\d|kn\d|mains)/.test(k)));
 const mv=await E(()=>['cx','cv'].map(k=>[k,geoOf(q=>q===k),matOf(k)]));
 const eyes=[];for(const f of [0,1,2,3,4])for(const d of [54,65,76]){eyes.push([f,d,await E(([f,d])=>{demo.setFit(f);demo.setIpdNow(d);demo.pose();demo.world.updateMatrixWorld(true);return geoOf(k=>new RegExp('^(e'+Eye.EP[f].f+'[AB]|iL|iR)$').test(k))},[f,d])])}
 await E(()=>{demo.setFit(2);demo.setIpdNow(65);demo.pose()});
 const fr=[];for(let t=1.2;t<9.6;t+=.12){fr.push([t,await E(t=>{demo.cover.u=t/9.6;demo.coverPose();demo.world.updateMatrixWorld(true);return ['cx','cv'].map(matOf)},t)])}
 out[alt]={fixed,mv,eyes,fr};
}
fs.writeFileSync('cdump.json',JSON.stringify(out));
