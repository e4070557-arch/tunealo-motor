import * as T from 'three';
// ---------- curva del mundo (estilo "runner") ----------
const ORIG=T.ShaderChunk.project_vertex;
T.ShaderLib.depth.vertexShader=T.ShaderLib.depth.vertexShader.replace('#include <project_vertex>',ORIG);
T.ShaderChunk.project_vertex=ORIG.replace('gl_Position = projectionMatrix * mvPosition;','float bz=clamp(mvPosition.z+8.,-72.,0.);mvPosition.y-=bz*bz*.0021;gl_Position = projectionMatrix * mvPosition;');
const W=1920,H=1080,cv=document.createElement('canvas');cv.width=W;cv.height=H;const cx=cv.getContext('2d');
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.25;
const S=new T.Scene(),cam=new T.PerspectiveCamera(52,W/H,.1,420);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sm=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k,rnd=i=>{const x=Math.sin(i*127.1+3.7)*43758.5453;return x-Math.floor(x)};
// ---------- guion ----------
export const DUR=61,V=10.5,T0=3.4,CAVE=35.6,FIN=54.2;
export const EV=[['J',8.5],['J',11],['D',13.5],['J',16],['L',18.5],['R',21],['J',26],['D',28.2],['P',35.4],['J',40],['J',41.2],['J',42.4],['D',45],['L',47.3],['R',49.6],['X',53]].map(([k,t],i)=>({k,t,i}));
const dist=t=>{const a=t-T0,x=a<=0?0:a<1.2?V*a*a/2.4:V*(a-.6);const b=t-55.3;return b<=0?x:x-V*(b<1.3?b*b/2.6:b-.65)};
const zAt=t=>-dist(t);
// ---------- materiales ----------
const mat=(c,o={})=>new T.MeshLambertMaterial({color:c,...o}),glow=(c,k=1)=>new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k)});
const add=(g,m,p=[0,0,0],par=S,s=[1,1,1],r=[0,0,0])=>{const o=new T.Mesh(g,m);o.position.set(...p);o.scale.set(...s);o.rotation.set(...r);o.castShadow=!m.isMeshBasicMaterial;o.receiveShadow=!m.isMeshBasicMaterial;par.add(o);return o};
const sph=new T.SphereGeometry(1,22,16),ico=new T.IcosahedronGeometry(1,0),ico1=new T.IcosahedronGeometry(1,1),cone=new T.ConeGeometry(1,1,7),cyl=new T.CylinderGeometry(1,1,1,16),box=new T.BoxGeometry(1,1,1);
const inst=(g,m,list,sh=true)=>{const o=new T.InstancedMesh(g,m,list.length),d=new T.Object3D(),c=new T.Color();list.forEach((l,i)=>{d.position.set(...l.p);d.scale.set(...l.s);d.rotation.set(...(l.r||[0,0,0]));d.updateMatrix();o.setMatrixAt(i,d.matrix);if(l.c)o.setColorAt(i,c.set(l.c))});o.castShadow=sh;o.receiveShadow=true;o.frustumCulled=false;S.add(o);return o};
const grad=(stops,w=8,h=512)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),g=x.createLinearGradient(0,0,0,h);stops.forEach(([a,b])=>g.addColorStop(a,b));x.fillStyle=g;x.fillRect(0,0,w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;return t};
const soft=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.35,'rgba(255,255,255,.45)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,128,128);return new T.CanvasTexture(c)})();
const spr=(c,s,o=1,add_=true)=>{const m=new T.Sprite(new T.SpriteMaterial({map:soft,color:c,opacity:o,transparent:true,depthWrite:false,fog:false,blending:add_?T.AdditiveBlending:T.NormalBlending}));m.scale.set(s,s,1);S.add(m);return m};
// ---------- luz y cielo ----------
const sun=new T.DirectionalLight('#fff0d0',2.6);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-16,right:16,top:22,bottom:-22,near:1,far:70});sun.shadow.bias=-.0015;S.add(sun,sun.target);
const hemi=new T.HemisphereLight('#ffe2c0','#7a4a6a',1.7);S.add(hemi);
const skyA=grad([[0,'#3a2a86'],[.3,'#c24a8c'],[.44,'#ff8a4e'],[.52,'#ffd27a'],[1,'#ffd27a']]),skyB=grad([[0,'#0d1550'],[.32,'#2a4fc0'],[.46,'#58b8f0'],[.52,'#c8f4ff'],[1,'#c8f4ff']]);
const sky=add(new T.SphereGeometry(300,24,24),new T.MeshBasicMaterial({map:skyA,side:T.BackSide,fog:false,toneMapped:false}));
S.fog=new T.Fog('#ffb56e',45,150);
// ---------- suelo ----------
const LEN=640,zc=zAt(CAVE);
const ground=(z0,z1,cP,cP2,cG,cE)=>{const L=z0-z1,m=(z0+z1)/2;const seg=Math.ceil(L/3);
 const strip=(w,x,y,c)=>{const g=new T.PlaneGeometry(w,L,1,seg);const o=add(g,mat(c),[x,y,m],S,[1,1,1],[-Math.PI/2,0,0]);o.castShadow=false;return o};
 strip(9,0,0,cP);strip(16,-14,-.12,cG);strip(16,14,-.12,cG);
 const st=[];for(let z=z0;z>z1;z-=6)st.push({p:[0,.012,z-1.5],s:[8.4,.02,3]});inst(box,mat(cP2),st,false);
 const ed=[];for(let z=z0;z>z1;z-=2.2)for(const s of[-1,1])ed.push({p:[s*4.75,.12,z+rnd(z*s)*.6],s:[.55+rnd(z)*.25,.42+rnd(z*3+s)*.25,.95],r:[0,rnd(z*7+s)*3,0],c:cE[Math.floor(rnd(z+s*9)*cE.length)]});inst(ico1,mat('#fff'),ed)};
ground(60,zc,'#c98a52','#d99a5e','#4fae4a',['#8a5a48','#a06a50','#76493e']);ground(zc,-LEN,'#d8f1ff','#bfe4fb','#eefaff',['#7fd0ff','#a98cff','#5fb4ff']);
// lava a los lados (mundo 1)
const lavaT=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');x.fillStyle='#ff5a14';x.fillRect(0,0,256,256);for(let i=0;i<70;i++)for(const ox of[-256,0,256])for(const oy of[-256,0,256]){x.fillStyle=['#ffb02a','#ffdd55','#d8330c','#ff7a1c'][i%4];x.beginPath();x.ellipse(rnd(i)*256+ox,rnd(i+99)*256+oy,10+rnd(i+5)*26,6+rnd(i+8)*12,0,0,7);x.fill()}const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;return t})();
const lavas=[-1,1].map(s=>{const t=lavaT.clone();t.repeat.set(1,60);const L=60-zc;const o=add(new T.PlaneGeometry(5,L,1,Math.ceil(L/3)),new T.MeshBasicMaterial({map:t}),[s*9.6,-.02,(60+zc)/2],S,[1,1,1],[-Math.PI/2,0,0]);o.t=t;return o});
// ---------- decorado mundo 1 ----------
{const tr=[],le=[],ro=[],bu=[],fl=[];for(let i=0;i<110;i++){const s=i%2?1:-1,z=40-i*3.6+rnd(i)*2;if(z<zc+4)continue;const x=s*(13.6+rnd(i+20)*7),h=5+rnd(i+3)*4;tr.push({p:[x,h/2,z],s:[.34,h,.34],r:[0,0,s*.08]});
  for(let k=0;k<7;k++){const a=k/7*6.283;le.push({p:[x-s*h*.04+Math.cos(a)*1.25,h+.05,z+Math.sin(a)*1.25],s:[1.7,.12,.5],r:[0,-a,-.42],c:['#2f9e4f','#48b84f','#1f8a55'][k%3]})}
  ro.push({p:[s*(6.5+rnd(i+9)*.5),.1,z+1.5],s:[.7+rnd(i)*.5,.6+rnd(i+1)*.7,.8],r:[rnd(i),rnd(i+2)*3,0],c:['#6b4a5e','#7d5668','#59405a'][i%3]});
  for(let k=0;k<2;k++)bu.push({p:[s*(12.4+rnd(i*3+k)*9),.2,z+rnd(i*5+k)*4],s:[1+rnd(i+k)*.7,.8,1],c:['#3aa652','#5cc34e','#2c9360'][(i+k)%3]});
  fl.push({p:[s*(5.7+rnd(i*7)*.5),.35,z],s:[.16,.16,.16],c:['#ff5fa8','#ffe14d','#ffffff'][i%3]})}
 inst(cyl,mat('#8d5a3a'),tr);inst(sph,mat('#fff'),le);inst(ico,mat('#fff',{flatShading:true}),ro);inst(ico1,mat('#fff',{flatShading:true}),bu);inst(sph,mat('#fff'),fl,false)}
// ---------- decorado mundo 2 ----------
{const cr=[],tr=[],sn=[],pi=[];for(let i=0;i<110;i++){const s=i%2?1:-1,z=zc-4-i*2.6;const x=s*(7+rnd(i+4)*9),h=1.6+rnd(i+6)*4.6;for(let k=0;k<3;k++)cr.push({p:[x+(k-1)*.75,h*(k==1?.42:.24),z+rnd(i+k)*.6],s:[.55,h*(k==1?1:.6),.55],r:[(rnd(i+k)-.5)*.3,0,(k-1)*-.32],c:['#6fd6ff','#b08cff','#ff8fe0','#7af0e0'][i%4]});
  const X=s*(15+rnd(i+31)*7);[[1.9,1.6],[1.45,2.9],[.95,4.1]].forEach(([w,y],k)=>{tr.push({p:[X,y,z],s:[w,1.9,w],c:k%2?'#ffffff':'#7cc6e8'})});sn.push({p:[s*(6+rnd(i)*2),.05,z+1],s:[1.1,.5,1.1]})}
 inst(new T.OctahedronGeometry(1,0),mat('#fff',{flatShading:true,emissive:'#2a3a88',emissiveIntensity:.55}),cr);inst(cone,mat('#fff',{flatShading:true}),tr);inst(sph,mat('#ffffff'),sn)}
// ---------- volcán ----------
const vol=new T.Group();S.add(vol);{const pts=[[60,0],[44,9],[30,22],[19,37],[12,48],[9,51],[7,48]].map(p=>new T.Vector2(...p));add(new T.LatheGeometry(pts,18),mat('#6a3f58',{flatShading:true,fog:false}),[0,0,0],vol).castShadow=false;
 for(let i=0;i<6;i++){const a=-1.1+i*.44,g=new T.TubeGeometry(new T.CatmullRomCurve3([[9.4,51],[13,48],[20.5,37],[31.5,22],[45,9.5],[60,1]].map(([r,y],k)=>new T.Vector3(Math.sin(a+Math.sin(k*2+i)*.09)*r,y,Math.cos(a+Math.sin(k*2+i)*.09)*r))),24,1+rnd(i)*.9,6);add(g,new T.MeshBasicMaterial({color:i%2?'#ff7a1e':'#ffb52e',fog:false}),[0,0,0],vol)}
 add(cyl,new T.MeshBasicMaterial({color:'#ffd860',fog:false}),[0,49.6,0],vol,[8,1,8])}
const volG=spr('#ff7a20',70,.9),chor=[...Array(46)].map((_,i)=>add(ico1,new T.MeshBasicMaterial({color:['#ffd34a','#ff8a1e','#ff5414'][i%3],fog:false}))),humo=[...Array(16)].map((_,i)=>{const s=spr(i%2?'#6a4a70':'#8a5a78',20,.7,false);return s});
// ola de lava que persigue
const ola=new T.Group();S.add(ola);const olB=[...Array(30)].map((_,i)=>add(sph,glow(['#ff6a14','#ff9a20','#ffcf3e'][i%3],1.1),[0,0,0],ola));const olaG=spr('#ff6a10',34,.6);
// ---------- Chispa, el dinosaurio ----------
const D=new T.Group();S.add(D);const O='#ff8a2a',O2='#ffd08a',G='#2fc98f',cu=new T.Group();D.add(cu);
const cuerpo=add(sph,mat(O),[0,1.02,0],cu,[.56,.66,.6]);add(sph,mat(O2),[0,.98,.17],cu,[.45,.54,.5]);
const cab=new T.Group();cab.position.set(0,1.82,.12);cu.add(cab);add(sph,mat(O),[0,.1,0],cab,[.55,.5,.52]);add(sph,mat(O),[0,-.06,.42],cab,[.4,.28,.34]);add(sph,mat(O2),[0,-.17,.42],cab,[.36,.19,.32]);
const boca=add(sph,mat('#8c1f3c'),[0,-.2,.62],cab,[.27,.09,.14]);add(sph,mat('#ff7d95'),[0,-.25,.69],cab,[.15,.045,.07]);for(const s of[-1,1])add(sph,mat('#c45a10'),[s*.13,.08,.73],cab,[.035,.03,.02]);
const ojos=[];for(const s of[-1,1]){const e=new T.Group();e.position.set(s*.27,.27,.33);cab.add(e);add(sph,mat('#ffffff',{emissive:'#555'}),[0,0,0],e,[.18,.21,.13]);add(sph,glow('#1b1430'),[-s*.02,0,.1],e,[.095,.12,.05]);add(sph,glow('#fff'),[.03,.05,.145],e,[.035,.04,.015]);ojos.push(e)}for(const s of[-1,1])add(sph,mat('#ff6f6f'),[s*.4,-.02,.36],cab,[.09,.06,.05]);
[[0,.62,-.06,.2,.34],[0,.5,-.36,.2,.34],[0,.2,-.55,.17,.3]].forEach(([x,y,z,w,h],i)=>add(cone,mat(G,{flatShading:true}),[x,y,z],cab,[.09,h,w],[-.35-i*.65,0,0]));
[[1.52,-.5,-1],[1.18,-.66,-1.35],[.84,-.7,-1.6]].forEach(([y,z,r])=>add(cone,mat(G,{flatShading:true}),[0,y,z],cu,[.09,.36,.2],[r,0,0]));
const cola=[];{let p=cu,z=-.42,y=.72;for(let i=0;i<5;i++){const g=new T.Group();g.position.set(0,i?.02:y,i?-.26:z);p.add(g);add(sph,mat(O),[0,0,-.12],g,[.36-i*.06,.34-i*.055,.27]);if(i<4)add(cone,mat(G,{flatShading:true}),[0,.33-i*.05,-.12],g,[.07,.24,.14],[-.4,0,0]);cola.push(g);p=g}}
const pat=[],bra=[];for(const s of[-1,1]){const l=new T.Group();l.position.set(s*.3,.62,0);D.add(l);add(sph,mat(O),[0,-.12,0],l,[.24,.32,.27]);add(sph,mat('#e8741a'),[0,-.5,.1],l,[.22,.13,.32]);for(const k of[-1,0,1])add(sph,mat('#fff4dc'),[k*.11,-.53,.38],l,[.05,.05,.06]);pat.push(l);const b=new T.Group();b.position.set(s*.5,1.28,.12);cu.add(b);add(sph,mat(O),[s*.05,-.17,.05],b,[.11,.24,.11]);add(sph,mat('#e8741a'),[s*.06,-.38,.1],b,[.12,.11,.12]);bra.push(b)}
// pañuelo azul
add(new T.TorusGeometry(.4,.09,8,20),mat('#2f7bff'),[0,1.45,.06],cu,[1,1.05,1],[Math.PI/2,0,0]);add(cone,mat('#2f7bff'),[0,1.32,-.52],cu,[.2,.36,.06],[.5,0,0]);
// ---------- obstáculos ----------
const obs=EV.map(e=>{const g=new T.Group(),ice=e.t>CAVE,z=zAt(e.t);g.position.z=z;S.add(g);
 if(e.k=='J'){if(!ice){add(cyl,mat('#9a5f38'),[0,.42,0],g,[.42,7.4,.42],[0,0,Math.PI/2]);for(const s of[-1,1]){add(cyl,mat('#f0c88e'),[s*3.71,.42,0],g,[.36,.04,.36],[0,0,Math.PI/2]);add(cyl,mat('#c98a52'),[s*3.735,.42,0],g,[.2,.04,.2],[0,0,Math.PI/2])}for(let i=0;i<5;i++)add(sph,mat('#54b848'),[-2.8+i*1.4,.78,.1],g,[.5,.12,.3]);add(cyl,mat('#9a5f38'),[1.6,.95,0],g,[.1,.5,.1],[0,0,-.4])}
  else{for(let i=0;i<9;i++)add(new T.OctahedronGeometry(1,0),mat(['#6fd6ff','#b08cff','#ff8fe0'][i%3],{flatShading:true,emissive:'#2a3a88',emissiveIntensity:.5}),[-3.4+i*.85,.32,rnd(i)*.3],g,[.45,.6+rnd(i+e.i)*.32,.45],[0,i,0])}}
 if(e.k=='D'){for(const s of[-1,1])add(ice?cone:cyl,mat(ice?'#8fdcff':'#8d5a3a',{flatShading:ice}),[s*4.1,1.7,0],g,ice?[.8,3.6,.8]:[.4,3.6,.4]);add(cyl,mat(ice?'#a9e6ff':'#7a4c30'),[0,2.62,0],g,[.34,8.6,.34],[0,0,Math.PI/2]);
  for(let i=0;i<15;i++){const x=-3.5+i*.5,h=.5+rnd(i+e.i)*.42;add(cone,mat(ice?['#d8f6ff','#8fdcff','#b9a2ff'][i%3]:['#3aa652','#5cc34e','#2c9360'][i%3],{flatShading:true}),[x,2.35-h/2,.05],g,[ice?.17:.27,h,ice?.17:.2],[Math.PI,0,0])}}
 if(e.k=='L'||e.k=='R'){const s=e.k=='L'?1:-1;g.bola=new T.Group();g.bola.position.set(s*1.95,1.55,0);g.add(g.bola);add(ico1,mat(ice?'#f4fcff':'#5b3c50',{flatShading:true}),[0,0,0],g.bola,[1.62,1.62,1.62]);if(!ice)for(let i=0;i<7;i++){const v=new T.Vector3(rnd(i)-.5,rnd(i+9)-.5,rnd(i+17)-.5).normalize();add(sph,glow('#ff8a1e',1.3),v.clone().multiplyScalar(1.36).toArray(),g.bola,[.42,.42,.42])}else for(let i=0;i<6;i++){const v=new T.Vector3(rnd(i)-.5,rnd(i+9)-.5,rnd(i+17)-.5).normalize();add(sph,mat('#a9dcff'),v.multiplyScalar(1.34).toArray(),g.bola,[.4,.4,.4])}g.s=s}
 return g});
// puertas
const pu=obs[EV.findIndex(e=>e.k=='P')],hoj=[];{const m=mat('#7d5b8c',{flatShading:true});for(let i=0;i<26;i++){const x=-7.8+(i%13)*1.3;add(box,mat(['#7d5b8c','#8d6a9c','#6d4d7c'][i%3]),[x,i<13?5.7:6.9,0],pu,[1.24,1.14,1.3])}for(const x of[-6.4,0,6.4])for(let i=0;i<5;i++)add(box,mat(['#7d5b8c','#8d6a9c','#6d4d7c'][(i+Math.abs(x|0))%3]),[x,.55+i*1.1,0],pu,[x?4.6:1.5,1.05,1.35]);
 [[-2.42,'#f0364a','#ffd34a'],[2.42,'#2f7bff','#d6f0ff']].forEach(([x,c,c2],k)=>{const h=new T.Group();h.position.set(x-(k?-1.65:1.65),0,.2);pu.add(h);const q=k?-1.65:1.65;add(box,mat(c),[q,2.55,0],h,[3.3,5.1,.3]);add(box,mat(c2),[q,2.55,.13],h,[2.7,4.5,.12]);add(box,mat(c),[q,2.55,.2],h,[2.4,4.2,.1]);add(sph,mat('#ffd34a',{emissive:'#7a5200'}),[q*1.75,2.3,.42],h,[.2,.2,.2]);hoj.push(h);
  const st=new T.Shape();for(let i=0;i<10;i++){const a=i/10*6.283+Math.PI/2,r=i%2?.34:.78;st[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r)}if(!k)add(new T.ExtrudeGeometry(st,{depth:.12,bevelEnabled:false}),mat(c2),[q,3.1,.25],h);else{const r=add(new T.TorusGeometry(.55,.17,10,26),mat(c2),[q,3.1,.32],h)}})}
const luzP=[spr('#ff5020',9,.0),spr('#9fe8ff',9,.0)];
const baba=new T.Group();pu.add(baba);baba.position.set(-2.42,0,-2.2);add(sph,mat('#7be04a',{emissive:'#1d4a10'}),[0,1.15,0],baba,[1.35,1.2,1.1]);for(const s of[-1,1]){add(sph,mat('#fff',{emissive:'#444'}),[s*.45,1.65,.85],baba,[.34,.38,.2]);add(sph,glow('#1b1430'),[s*.42,1.65,1.03],baba,[.15,.18,.06])}add(sph,mat('#2a6a1c'),[0,1,1.03],baba,[.4,.14,.1]);
// huevos dorados
const hv=[];EV.forEach(e=>{if('JX'.includes(e.k))[-.32,0,.32].forEach((d,i)=>hv.push({t:e.t+d,x:0,y:i==1?3.05:2.45}));if(e.k=='L'||e.k=='R')[-.28,0,.28].forEach(d=>hv.push({t:e.t+d,x:e.k=='L'?-1.9:1.9,y:1.2}))});for(const t0 of[5.2,30,37.6])for(let i=0;i<4;i++)hv.push({t:t0+i*.3,x:0,y:1.15});hv.sort((a,b)=>a.t-b.t);
hv.forEach(h=>{h.o=add(sph,mat('#ffcc2e',{emissive:'#a86a00',emissiveIntensity:.7}),[h.x,h.y,zAt(h.t)],S,[.27,.36,.27]);add(sph,mat('#fff3b0',{emissive:'#a86a00'}),[0,.1,0],h.o,[1.03,.22,1.03])});
export const HV=hv.map(h=>h.t);
// meta
const meta=new T.Group();meta.position.z=zAt(FIN);S.add(meta);for(const s of[-1,1]){add(cyl,mat('#ff4f8b'),[s*4.4,2.9,0],meta,[.36,5.8,.36]);for(let i=0;i<4;i++)add(cyl,mat('#fff'),[s*4.4,.7+i*1.4,0],meta,[.37,.5,.37]);add(sph,mat('#ffd34a',{emissive:'#7a5200'}),[s*4.4,6.1,0],meta,[.6,.6,.6])}{const c=document.createElement('canvas');c.width=1024;c.height=200;const x=c.getContext('2d');x.fillStyle='#2f7bff';x.fillRect(0,0,1024,200);for(let i=0;i<32;i++)for(let j=0;j<2;j++){x.fillStyle=(i+j)%2?'#fff':'#1b1430';x.fillRect(i*32,j?180:0,32,20)}x.fillStyle='#fff';x.font='130px Lilita';x.textAlign='center';x.fillText('¡META!',512,148);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;add(box,new T.MeshBasicMaterial({map:t}),[0,5.1,0],meta,[8.8,1.7,.2])}
const conf=[...Array(130)].map((_,i)=>add(box,glow(['#ff4f8b','#ffd34a','#2f7bff','#3fd98a','#b08cff'][i%5]),[0,0,0],S,[.16,.22,.03]));
const brasas=[...Array(70)].map((_,i)=>add(sph,glow('#fff'),[0,0,0],S,[.05,.05,.05]));const bM=[glow('#ffb040',1.4),glow('#ffffff')];
const met=[...Array(5)].map((_,i)=>{const g=new T.Group();S.add(g);add(ico1,mat('#4a2e40',{flatShading:true}),[0,0,0],g,[.9,.9,.9]);const h=spr('#ff7a20',6,.9);const e=[...Array(6)].map((_,k)=>spr(k<3?'#ffb040':'#ff6a20',3.2-k*.35,.6));return{g,h,e,t:6.6+i*5.1+(i>3?1.4:0),s:i%2?1:-1}});
const pol=[...Array(12)].map(()=>spr('#ffffff',1,.4,false));
// ---------- pose ----------
const lane=t=>{let x=0;for(const e of EV){if(e.k=='L')x+=-1.9*(sm(e.t-.75,e.t-.25,t)-sm(e.t+.4,e.t+.95,t));if(e.k=='R')x+=1.9*(sm(e.t-.75,e.t-.25,t)-sm(e.t+.4,e.t+.95,t));if(e.k=='P')x+=2.42*(sm(e.t-1.6,e.t-.7,t)-sm(e.t+.6,e.t+1.5,t))}return x};
const salto=t=>{let y=0;for(const e of EV){const w=e.k=='X'?.62:.48,h=e.k=='X'?2.5:1.5;if('JX'.includes(e.k)){const u=(t-e.t)/w;if(Math.abs(u)<1)y=Math.max(y,h*(1-u*u))}}if(t>56.4&&t<60.9){const u=((t-56.4)%.75)/.75;y=Math.max(y,1.1*3.*u*(1-u))}return y};
const agach=t=>{let k=0;for(const e of EV)if(e.k=='D')k=Math.max(k,sm(e.t-.5,e.t-.2,t)-sm(e.t+.25,e.t+.6,t));return k};
// ---------- HUD ----------
const txt=(s,x,y,z,{col='#fff',st='#2a1550',w=.16,al='center',sh=.07}={})=>{cx.font=`${z}px Lilita`;cx.textAlign=al;cx.textBaseline='middle';cx.lineJoin='round';cx.lineWidth=z*w;cx.strokeStyle=st;cx.strokeText(s,x,y+z*sh);cx.strokeText(s,x,y);cx.fillStyle=col;cx.fillText(s,x,y)};
const rr=(x,y,w,h,r,c)=>{cx.beginPath();cx.roundRect(x,y,w,h,r);cx.fillStyle=c;cx.fill()};
const flecha=(x,y,s,rot,c)=>{cx.save();cx.translate(x,y);cx.rotate(rot);cx.scale(s,s);cx.beginPath();[[0,-1],[.85,-.05],[.36,-.05],[.36,.85],[-.36,.85],[-.36,-.05],[-.85,-.05]].forEach((p,i)=>cx[i?'lineTo':'moveTo'](...p));cx.closePath();cx.lineJoin='round';cx.lineWidth=.34;cx.strokeStyle='#2a1550';cx.stroke();cx.fillStyle=c;cx.fill();cx.restore()};
const pop=u=>u<0?0:u>1?1:1+2.7*Math.pow(u-1,3)+1.7*Math.pow(u-1,2);
const CUE={J:['¡SALTA!',0,'#ffd93b'],X:['¡SALTO GIGANTE!',0,'#ff6fae'],D:['¡AGÁCHATE!',Math.PI,'#7be0ff'],L:['¡IZQUIERDA!',-Math.PI/2,'#8dff7a'],R:['¡DERECHA!',Math.PI/2,'#8dff7a']};
function hud(t){
 if(t<3.3){const k=pop((t-.5)/.5);if(k>0){cx.save();const ko=1-sm(2.75,3.05,t);cx.translate(690,850);cx.scale(k*ko,k*ko);cx.rotate(-.03+Math.sin(t*5)*.012);txt('¡ESCAPA DEL',0,-118,120,{col:'#fff'});txt('VOLCÁN!',0,55,230,{col:'#ffd93b',st:'#a01c10'});cx.restore()}return}
 if(t<54.2){ // progreso
  const p=cl((t-T0)/(FIN-T0));rr(460,38,1000,44,22,'rgba(30,14,60,.62)');rr(468,46,984,28,14,'rgba(255,255,255,.22)');const g=cx.createLinearGradient(468,0,1452,0);g.addColorStop(0,'#ff6a2a');g.addColorStop(.63,'#ffd93b');g.addColorStop(.66,'#6fd6ff');g.addColorStop(1,'#a98cff');cx.save();cx.beginPath();cx.roundRect(468,46,Math.max(28,984*p),28,14);cx.clip();cx.fillStyle=g;cx.fillRect(468,46,984,28);cx.restore();
  cx.beginPath();cx.arc(468+984*p,60,31,0,7);cx.fillStyle='#ff8a2a';cx.fill();cx.lineWidth=7;cx.strokeStyle='#fff';cx.stroke();for(const s of[-1,1]){cx.beginPath();cx.arc(468+984*p+s*10,55,7,0,7);cx.fillStyle='#fff';cx.fill();cx.beginPath();cx.arc(468+984*p+s*9,56,3.6,0,7);cx.fillStyle='#1b1430';cx.fill()}
  const n=hv.filter(h=>h.t<t-.02).length,l=hv.filter(h=>h.t<t-.02).at(-1),b=l?1+.22*cl(1-(t-l.t)/.2):1;rr(1600,28,250,78,39,'rgba(30,14,60,.62)');cx.save();cx.translate(1652,66);cx.scale(b,b);cx.beginPath();cx.ellipse(0,0,21,28,0,0,7);cx.fillStyle='#ffcc2e';cx.fill();cx.lineWidth=5;cx.strokeStyle='#fff';cx.stroke();cx.restore();txt('× '+n,1700,69,58,{al:'left'});
  rr(70,28,300,78,39,t<CAVE?'#e8431f':'#2f7bff');txt('MUNDO '+(t<CAVE?1:2),220,69,52)}
 if(t>3.7&&t<6.9){const k=pop((t-3.7)/.35)*(1-sm(6.6,6.9,t));cx.save();cx.translate(960,900);cx.scale(k,k);txt('¡CORRE EN TU SITIO!',0,85,112,{col:'#ffd93b'});cx.restore()}
 for(const e of EV){const c=CUE[e.k];if(!c)continue;const j=EV[e.i-1],pre=e.i&&e.t-j.t<1.5?.62:1.45,u=(t-(e.t-pre));if(u<0||t>e.t+.34)continue;
  const k=pop(u/.28)*(1-sm(e.t+.12,e.t+.34,t)),q=cl(u/pre),side=e.k=='L'?-1:e.k=='R'?1:0,x=e.k=='X'?330:960+side*560,y=side||e.k=='X'?470:258,pulse=1+.07*Math.sin(u*14);
  cx.save();cx.translate(x,y);cx.scale(k*pulse,k*pulse);cx.beginPath();cx.arc(0,0,128,0,7);cx.fillStyle='rgba(30,14,60,.5)';cx.fill();cx.lineWidth=20;cx.strokeStyle='rgba(255,255,255,.3)';cx.stroke();cx.beginPath();cx.arc(0,0,128,-Math.PI/2,-Math.PI/2+q*Math.PI*2);cx.strokeStyle=c[2];cx.stroke();const m=e.k=='J'||e.k=='X'?[0,-1]:e.k=='D'?[0,1]:[side,0],w=9*Math.sin(u*12);flecha(m[0]*w,m[1]*w,82,c[1],c[2]);cx.restore();
  cx.save();cx.translate(side?x:960,side?690:985);cx.scale(k,k);txt(c[0],0,0,side?104:150,{col:c[2]});cx.restore()}
 for(const e of EV)if(CUE[e.k]&&t>e.t+.3&&t<e.t+.95&&!(EV[e.i+1]&&EV[e.i+1].t-e.t<1.5)&&e.k!='X'){const u=(t-e.t-.3)/.65;cx.globalAlpha=1-sm(.6,1,u);cx.save();cx.translate(960,430-60*u);cx.scale(pop(u/.35),pop(u/.35));txt(['¡GENIAL!','¡BIEN!','¡SÚPER!','¡TOMA!'][e.i%4],0,0,120,{col:'#fff',st:'#ff4f8b'});cx.restore();cx.globalAlpha=1}
 if(t>29&&t<34.9){const k=pop((t-29)/.4)*(1-sm(34.6,34.9,t));if(t<31.7){cx.save();cx.translate(960,900);cx.scale(k,k);txt('¿ROJA O AZUL?',0,70,150,{col:'#fff'});cx.restore()}
  else{const a=1+.08*Math.sin(t*12);flecha(330,560,130*a,-Math.PI/2,'#ff4f5e');flecha(1590,560,130*a,Math.PI/2,'#4b95ff');txt('ROJA',330,770,110,{col:'#ff6b78'});txt('AZUL',1590,770,110,{col:'#7cb4ff'});const n=N321.find(([a,b])=>t>=a&&t<a+.5);if(n){const u=(t-n[0])/.5;cx.save();cx.translate(960,270);const s=pop(u/.4);cx.scale(s,s);cx.globalAlpha=1-sm(.75,1,u);txt(n[1],0,0,270,{col:'#ffd93b',st:'#a01c10'});cx.restore();cx.globalAlpha=1}}}
 if(t>35.9&&t<38.4){const k=pop((t-35.9)/.4)*(1-sm(38.1,38.4,t));cx.save();cx.translate(960,330);cx.scale(k,k);txt('MUNDO DE HIELO',0,0,150,{col:'#c8f4ff',st:'#1d3fa0'});cx.restore()}
 if(t>54.4&&t<57.6){const k=pop((t-54.4)/.45)*(1-sm(57.3,57.6,t));cx.save();cx.translate(960,220);cx.scale(k,k);cx.rotate(Math.sin(t*6)*.02);txt('¡LO HAS CONSEGUIDO!',0,0,165,{col:'#ffd93b',st:'#a01c10'});cx.restore()}
 if(t>57.7){const k=pop((t-57.7)/.45);cx.save();cx.translate(960,170);cx.scale(k,k);txt('¿TE ATREVES CON',0,-75,90);txt('LOS 5 MUNDOS?',0,48,150,{col:'#ffd93b',st:'#a01c10'});cx.restore()}
}
export let N321=[[33.24,'3'],[33.94,'2'],[34.45,'1']];
// ---------- fotograma ----------
const v=new T.Vector3(),q=new T.Vector3();
export function frame(t){
 const z=zAt(t),x=lane(t),y=salto(t),dk=agach(t),cave=t>=CAVE,run=sm(T0-.2,T0+.5,t)*(1-sm(56,56.4,t)),ph=t*Math.PI*2*2;
 // Chispa
 D.position.set(x,y,z);const air=y>.05;const ry=Math.PI+(t<T0?.22*Math.sin(t*3)*(1-sm(T0-.8,T0-.3,t)):0);const vx=(lane(t+.04)-lane(t-.04))/.08;
 D.rotation.set(0,ry-cl(vx*.07,-.5,.5),cl(vx*.05,-.3,.3)*(ry>1.6?-1:1));
 const bob=run*(air?0:Math.abs(Math.sin(ph))*.13),land=1-.16*[...EV].reduce((m,e)=>'JX'.includes(e.k)?Math.max(m,cl(1-Math.abs(t-e.t-.56)/.1)):m,0);
 cu.scale.set(1+.14*dk+(1-land)*.5,(1-.42*dk)*land*(air?1.05:1),1+.14*dk);cu.position.y=bob;cu.rotation.x=run*.13+dk*.35;cab.rotation.set(-run*.1-dk*.3+(air?-.15:0),t<T0?.2*Math.sin(t*2.3):0,.07*Math.sin(ph));
 pat.forEach((l,i)=>{const s=i?1:-1;l.rotation.x=air?(i?-.7:.5):run*Math.sin(ph)*s*1.05;l.position.y=.62+(air?.08:run*Math.max(0,Math.cos(ph)*s)*.18);l.scale.y=1-.3*dk});
 const feliz=t>56;bra.forEach((b,i)=>{const s=i?1:-1;b.rotation.set(feliz||air?-2.6:t<T0?-1.1+.5*Math.sin(t*16+i):-.9+run*Math.sin(ph)*-s*.8,0,s*(feliz||air?.45:.2))});
 cola.forEach((g,i)=>g.rotation.set(.1-(i?.03:0)+(air?.12:0),.17*Math.sin(ph*.5-i*.6),0));const bl=(t%2.7)<.12?.12:1;ojos.forEach(e=>e.scale.y=bl);boca.scale.y=(t<T0||feliz)?.12+.04*Math.sin(t*20):.07;
 // obstáculos
 obs.forEach((g,i)=>{const e=EV[i];g.visible=g.position.z>z-120&&g.position.z<z+14;if(g.bola){const u=cl(t-(e.t-2.2),0,3.2),w=(e.t-t);g.bola.position.z=-cl(w,0,2.2)*3.2;g.bola.position.y=1.55+Math.abs(Math.sin(t*5))*.22;g.bola.rotation.x=t*5;}});
 const ab=sm(34.85,35.25,t);hoj[0].rotation.y=ab*1.9;hoj[1].rotation.y=-ab*1.9;baba.scale.setScalar(1);baba.position.y=.25*Math.abs(Math.sin(t*7));baba.visible=ab>0;luzP.forEach((l,i)=>{l.position.set(i?2.42:-2.42,2.5,pu.position.z-2.5);l.material.opacity=ab*(i?.95:.35)*(t<36.4?1:0)});
 hv.forEach((h,i)=>{const got=t>=h.t-.02;h.o.visible=!got&&h.o.position.z>z-75;h.o.rotation.y=t*3+i;h.o.position.y=h.y+.1*Math.sin(t*5+i)});
 meta.visible=t>46;
 // volcán: detrás de Chispa
 const vz=z+150;vol.position.set(0,6,vz);vol.visible=t<CAVE;vol.rotation.y=Math.PI;volG.position.set(0,58,vz-9);volG.visible=t<CAVE;volG.scale.setScalar(66+9*Math.sin(t*9));
 chor.forEach((c,i)=>{const T_=1.7+rnd(i),u=((t+rnd(i+50)*T_)%T_)/T_,a=rnd(i+7)*6.283,w=7+rnd(i+3)*18;c.visible=t<CAVE;c.position.set(Math.cos(a)*w*u,56+58*u-62*u*u,vz-9+Math.sin(a)*w*u);const s=(1.5+rnd(i+1)*1.4)*(1-u*.6);c.scale.setScalar(s)});
 humo.forEach((h,i)=>{const u=((t*.12+i/16)%1);h.visible=t<CAVE;h.position.set(Math.sin(i*2.4)*9*u*2+10*u,62+58*u,vz-4);h.scale.setScalar(14+38*u);h.material.opacity=.75*(1-u)*sm(0,.12,u)});
 // ola
 const oz=z+mix(26,10.5,sm(6,23.6,t))+(t>24.6?sm(24.6,27,t)*14:0);ola.visible=t<CAVE;olB.forEach((o,i)=>{const a=(i%10)/9*2-1,f=Math.floor(i/10);o.position.set(a*8.2,.7+f*.95+.45*Math.sin(t*5+i*1.7),oz+f*1.5+Math.sin(i*3)*.5);o.scale.setScalar(1.45+.3*Math.sin(t*6+i*2.1))});olaG.position.set(0,3,oz);olaG.visible=ola.visible;
 // meteoritos a los lados
 met.forEach((m,i)=>{const u=(t-m.t)/1.35,on=u>0&&u<1&&t<CAVE;m.g.visible=m.h.visible=on;m.e.forEach(e=>e.visible=on);if(on){const zz=zAt(m.t+3.1),px=m.s*mix(24,11,u),py=mix(34,.5,u);m.g.position.set(px,py,zz);m.g.rotation.set(t*6,t*4,0);m.h.position.copy(m.g.position);m.e.forEach((e,k)=>e.position.set(px+m.s*(k+1)*.72,py+(k+1)*1.7,zz))}});
 // partículas
 brasas.forEach((b,i)=>{b.material=bM[cave?1:0];const T_=4+rnd(i)*3,u=((t+rnd(i+9)*T_)%T_)/T_;const zz=Math.round((z-4-rnd(i+2)*0)/36)*36-(rnd(i+31)-.5)*0;let bz=-rnd(i+5)*40;const base=Math.floor((z-6)/40)*40;bz=base+rnd(i+5)*40;while(bz>z+1.5)bz-=40;b.position.set((rnd(i+3)-.5)*26+Math.sin(t+i)*.8,cave?11*(1-u):11*u,bz);b.scale.setScalar(cave?.075:.055+.04*Math.sin(t*9+i))});
 conf.forEach((c,i)=>{const u=t-54.3-rnd(i)*.35;c.visible=u>0;if(u>0){const s=i%2?1:-1;c.position.set(s*(4.6-Math.min(u*3.2,2.2)*(rnd(i+3)*1.9))+Math.sin(u*3+i)*.4,Math.max(.05,5+rnd(i+1)*9-u*(1.9+rnd(i+6)*1.4)+Math.min(u,1)*3),zAt(58)-3+rnd(i+2)*8);c.rotation.set(u*5+i,u*4,i)}});
 pol.forEach((p,i)=>{const T_=.5,u=((t+i/12*T_)%T_)/T_,tt=t-u*T_;p.visible=run>.5&&salto(tt)<.05&&tt>T0;p.position.set(lane(tt)+(i%2?.35:-.35),.18+u*.55,zAt(tt)+.35);p.scale.setScalar(.35+u*1.1);p.material.opacity=.36*(1-u);p.material.color.set(cave?'#ffffff':'#ffd9a8')});
 lavas.forEach((l,i)=>{l.t.offset.set(.03*Math.sin(t+i),t*.35)});
 // cámara
 let cp,cq,f=54,sh=t<3.4?.05:0;const bx=x*.55;const A=[[bx,3.5+y*.22,z+6.6],[bx*.9,1.75+y*.3,z-7]];
 if(t<T0+.6){const k=sm(T0-.85,T0+.55,t),a=mix(0,Math.PI,k),r=mix(5.4-1.1*sm(0,2.4,t),6.6,k);cp=[Math.sin(a)*r,mix(1.35,3.5,k),z+Math.cos(a)*r*-1*-1];const ox=1.75*(1-k);cp=[Math.sin(a)*r*-1+ox,mix(1.25,3.5,k),z-Math.cos(a)*r];cq=[ox*1.1,mix(2.0,1.75,k),z+mix(3,-7,k)];f=mix(50,54,k)}
 else if(t>22.1&&t<24.75){const k=sm(22.1,24.75,t);cp=[mix(2.6,-2.2,k),1.15,z-5.4];cq=[0,1.9,z+4];f=52;sh=.05}
 else if(t>55.3){const k=sm(55.3,56.6,t);const a=mix(Math.PI,0,k),r=mix(6.6,5.6,k);cp=[Math.sin(a)*r,mix(3.5,1.7,k),z-Math.cos(a)*r];cq=[0,mix(1.75,2.75,k),z+mix(-7,1,k)];f=mix(54,50,k)}
 else[cp,cq]=A;
 for(const e of EV)if(e.k=='L'||e.k=='R')sh=Math.max(sh,.05*cl(1-Math.abs(t-e.t)/.3));
 v.set(...cp);v.x+=sh*Math.sin(t*61);v.y+=sh*Math.cos(t*53)+run*.03*Math.sin(ph);cam.position.copy(v);cam.fov=f;cam.updateProjectionMatrix();cam.lookAt(q.set(...cq));
 // ambiente
 const front=t<T0-.2||(t>22.1&&t<24.75);sky.material.map=cave?skyB:skyA;sky.position.set(0,-30,z);S.fog.color.set(cave?'#bfeaff':'#ffb56e');S.fog.near=front?60:42;S.fog.far=front?260:135;sun.color.set(cave?'#ffffff':'#ffe6bd');sun.intensity=cave?2.1:2.7;hemi.color.set(cave?'#fff6ea':'#ffe2c0');hemi.groundColor.set(cave?'#7a86d8':'#a05a5a');hemi.intensity=cave?1.75:1.75;
 const fr=t<T0||t>55.9||(t>22.1&&t<24.75);sun.position.set(-8,16,z+(fr?-9:7));sun.target.position.set(0,0,z-(fr?-3:9));
 R.render(S,cam);cx.drawImage(R.domElement,0,0);hud(t);
 const fl=Math.max(cl(1-Math.abs(t-CAVE)/.22),cl(1-(t-22.1)/.1)*(t>=22.1?.5:0),cl(1-(t-24.75)/.1)*(t>=24.75?.5:0));if(fl>0){cx.fillStyle=`rgba(255,255,255,${fl})`;cx.fillRect(0,0,W,H)}
 return cv.toDataURL('image/jpeg',.93)}
