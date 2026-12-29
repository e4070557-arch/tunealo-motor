import * as T from 'three';
const Q=await(await fetch('poses.json')).json(),MA=Q.maria;
// ---------- curva del mundo (estilo "runner") ----------
const ORIG=T.ShaderChunk.project_vertex;
T.ShaderLib.depth.vertexShader=T.ShaderLib.depth.vertexShader.replace('#include <project_vertex>',ORIG);
T.ShaderChunk.project_vertex=ORIG.replace('gl_Position = projectionMatrix * mvPosition;','float bz=clamp(mvPosition.z+8.,-72.,0.);mvPosition.y-=bz*bz*.0021;gl_Position = projectionMatrix * mvPosition;');
const W=1080,H=1920,cv=document.createElement('canvas');cv.width=W;cv.height=H;const cx=cv.getContext('2d');
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.25;
const S=new T.Scene(),cam=new T.PerspectiveCamera(52,W/H,.1,420);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sm=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k,rnd=i=>{const x=Math.sin(i*127.1+3.7)*43758.5453;return x-Math.floor(x)};
// ---------- guion ----------

const P=await(await fetch('plan_p.json')).json();export const DUR=P.DUR,EV=P.EV,V=10.5,T0=P.T0,FIN=P.FIN,F=P.F,WS=P.WS;
const evt=k=>EV.filter(e=>e.k==k),dentro=(k,t)=>{for(const e of EV)if(e.k==k&&t>=e.t&&t<e.t+e.d)return e};
export const mundo=t=>{if(t>=F)return 5;let w=0;WS.forEach((x,i)=>{if(t>=x)w=i});return w};
const vel=t=>{if(t<T0||t>FIN+2.6)return 0;let k=Math.min(1,(t-T0)/1.2);if(t>FIN+1.4)k*=1-(t-FIN-1.4)/1.2;k*=1-sm(29.1,30.1,t);for(const e of EV){if(e.k=='F')k*=1-sm(e.t-.25,e.t,t)*(1-sm(e.t+e.d,e.t+e.d+.6,t));if(e.k=='S')k*=1+.4*sm(e.t,e.t+.5,t)*(1-sm(e.t+e.d-.5,e.t+e.d,t))}return k};
const SALTO=170,TB=new Float64Array(Math.ceil(DUR*200)+400);{let x=0;for(let i=1;i<TB.length;i++){const t=i/200;x+=V*vel(t)/200;for(const r of[...P.R,F])if(Math.abs(t-r)<.0024&&!TB['r'+r]){TB['r'+r]=1;x+=SALTO}TB[i]=x}}
const zAt=t=>{const u=Math.max(0,t*200),i=Math.floor(u),a=TB[i],b=TB[i+1]??a;return-(b-a>50?a:a+(b-a)*(u-i))};
const ZW=[];for(let w=0;w<6;w++){const a=w?zAt((w<5?WS[w]:F)-.02)+(w<5?-3.2:0):70,b=w<4?zAt(WS[w+1]-.2)+.2:w==4?zAt(F-.1)-130:zAt(F+.1)-160;ZW.push([a,b])}ZW[5][0]=zAt(F+.1)+75;
// ---------- materiales ----------
const mat=(c,o={})=>new T.MeshLambertMaterial({color:c,...o}),glow=(c,k=1)=>new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k)});
const add=(g,m,p=[0,0,0],par=S,s=[1,1,1],r=[0,0,0])=>{const o=new T.Mesh(g,m);o.position.set(...p);o.scale.set(...s);o.rotation.set(...r);o.castShadow=!m.isMeshBasicMaterial;o.receiveShadow=!m.isMeshBasicMaterial;par.add(o);return o};
const sph=new T.SphereGeometry(1,22,16),sph8=new T.SphereGeometry(1,12,8),ico=new T.IcosahedronGeometry(1,0),ico1=new T.IcosahedronGeometry(1,1),cone=new T.ConeGeometry(1,1,7),cyl=new T.CylinderGeometry(1,1,1,16),box=new T.BoxGeometry(1,1,1);
const trozos=[];let cW=0;const inst=(g,m,L0,sh=true)=>{const cu={};L0.forEach(l=>(cu[Math.floor(l.p[2]/60)]??=[]).push(l));for(const k in cu){const o=inst1(g,m,cu[k],sh);trozos.push([o,+k*60,+k*60+60,cW])}};const inst1=(g,m,list,sh=true)=>{const o=new T.InstancedMesh(g,m,list.length),d=new T.Object3D(),c=new T.Color();list.forEach((l,i)=>{d.position.set(...l.p);d.scale.set(...l.s);d.rotation.set(...(l.r||[0,0,0]));d.updateMatrix();o.setMatrixAt(i,d.matrix);if(l.c)o.setColorAt(i,c.set(l.c))});o.castShadow=sh;o.receiveShadow=true;o.frustumCulled=false;S.add(o);return o};
const grad=(stops,w=8,h=512)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),g=x.createLinearGradient(0,0,0,h);stops.forEach(([a,b])=>g.addColorStop(a,b));x.fillStyle=g;x.fillRect(0,0,w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;return t};
const soft=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.35,'rgba(255,255,255,.45)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,128,128);return new T.CanvasTexture(c)})();
const spr=(c,s,o=1,add_=true)=>{const m=new T.Sprite(new T.SpriteMaterial({map:soft,color:c,opacity:o,transparent:true,depthWrite:false,fog:false,blending:add_?T.AdditiveBlending:T.NormalBlending}));m.scale.set(s,s,1);S.add(m);return m};
// ---------- luz y cielo ----------
const sun=new T.DirectionalLight('#fff0d0',2.6);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-16,right:16,top:22,bottom:-22,near:1,far:70});sun.shadow.bias=-.0015;S.add(sun,sun.target);
const hemi=new T.HemisphereLight('#ffe2c0','#7a4a6a',1.7);S.add(hemi);

const CI=[[[0,'#3a2a86'],[.3,'#c24a8c'],[.44,'#ff8a4e'],[.52,'#ffd27a'],[1,'#ffd27a']],[[0,'#0d1550'],[.32,'#2a4fc0'],[.46,'#58b8f0'],[.52,'#c8f4ff'],[1,'#c8f4ff']],[[0,'#6a5cff'],[.3,'#c08cff'],[.44,'#ffb0e0'],[.52,'#fff0d8'],[1,'#fff0d8']],[[0,'#9af0ff'],[.12,'#38b8e8'],[.4,'#0f6fb8'],[.52,'#1289b8'],[1,'#1289b8']],[[0,'#05031c'],[.3,'#1b0d52'],[.45,'#5a1f8c'],[.52,'#9a3aa8'],[1,'#1b0d52']],[[0,'#2a7be8'],[.32,'#5ab4ff'],[.46,'#aee4ff'],[.52,'#fff3cf'],[1,'#fff3cf']]].map(x=>grad(x));
const NIEBLA=['#ffb56e','#bfeaff','#ffdcec','#1c8fc0','#6a2a98','#d8f0f4'],AMB=[['#ffe6bd',2.7,'#ffe2c0','#a05a5a',1.75],['#ffffff',2.1,'#fff6ea','#7a86d8',1.75],['#fff4e0',2.4,'#fff0f6','#d88ac0',1.6],['#dffaff',1.9,'#d8fbff','#3a78b0',1.7],['#ffe8ff',2.3,'#e6d8ff','#6a4ac8',1.7],['#fff2d0',2.6,'#ffffff','#78b878',1.6]];
const sky=add(new T.SphereGeometry(300,24,24),new T.MeshBasicMaterial({map:CI[0],side:T.BackSide,fog:false,toneMapped:false}));
S.fog=new T.Fog('#ffb56e',45,150);
// ---------- suelo ----------

const zc=ZW[0][1];const PAL=[['#c98a52','#d99a5e','#4fae4a',['#8a5a48','#a06a50','#76493e']],['#d8f1ff','#bfe4fb','#eefaff',['#7fd0ff','#a98cff','#5fb4ff']],['#ffb3d4','#ffd0e4','#a8f0d0',['#ff5f9e','#ffd84a','#6fd0ff','#9be86a','#c08cff']],['#ecd9a0','#dcc588','#d8c48a',['#ff8f6a','#ffc2a8','#c79cff','#7fe0d0']],['#7a4ad8','#8d5cf0',null,['#ffd84a','#6fe8ff','#ff7ad0']],['#c98a52','#d99a5e','#5cc050',['#a8a0a0','#c0b8b0','#908888']]];
ZW.forEach(([z0,z1],w)=>{cW=w;const [cP,cP2,cG,cE]=PAL[w],L=z0-z1,m=(z0+z1)/2,seg=Math.ceil(L/3);
 const strip=(wd,x,y,c,M=mat(c))=>{const g=new T.PlaneGeometry(wd,L,1,seg);const o=add(g,M,[x,y,m],S,[1,1,1],[-Math.PI/2,0,0]);o.castShadow=false;trozos.push([o,z1,z0,w]);return o};
 if(w==4){['#ff5a7a','#ff9a3c','#ffe04a','#5fe08a','#4ab8ff','#a070ff'].forEach((c,i)=>strip(1.5,-3.75+i*1.5,0,c,mat(c,{emissive:c,emissiveIntensity:.18})))}
 else{strip(9,0,0,cP);const y=w==3?-.05:-.12;strip(w==3?34:16,w==3?-21.5:-14,y,cG);strip(w==3?34:16,w==3?21.5:14,y,cG);if(w)for(const s of[-1,1])strip(6,s*7,-.14,cG)}
 const st=[];for(let z=z0;z>z1+3;z-=6)st.push({p:[0,.012,z-1.5],s:[8.4,.02,w==4?.35:3]});inst(box,w==4?mat('#ffffff',{emissive:'#ffffff',emissiveIntensity:.4}):mat(cP2),st,false);
 const ed=[];for(let z=z0;z>z1;z-=2.2)for(const s of[-1,1])ed.push({p:[s*4.75,.12,z+rnd(z*s)*.6],s:w==2?[.52,.5,.52]:w==4?[.24,.24,.24]:[.55+rnd(z)*.25,.42+rnd(z*3+s)*.25,.95],r:[0,rnd(z*7+s)*3,0],c:cE[Math.floor(rnd(z+s*9)*cE.length)]});inst(w==2||w==4?sph8:ico1,w==4?mat('#fff',{emissive:'#666'}):mat('#fff'),ed)});
// lava a los lados (mundo 1)
const lavaT=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');x.fillStyle='#ff5a14';x.fillRect(0,0,256,256);for(let i=0;i<70;i++)for(const ox of[-256,0,256])for(const oy of[-256,0,256]){x.fillStyle=['#ffb02a','#ffdd55','#d8330c','#ff7a1c'][i%4];x.beginPath();x.ellipse(rnd(i)*256+ox,rnd(i+99)*256+oy,10+rnd(i+5)*26,6+rnd(i+8)*12,0,0,7);x.fill()}const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;return t})();
const lavas=[-1,1].map(s=>{const t=lavaT.clone();t.repeat.set(1,60);const L=70-zc;t.repeat.set(1,L/10);const o=add(new T.PlaneGeometry(5,L,1,Math.ceil(L/3)),new T.MeshBasicMaterial({map:t}),[s*9.6,-.02,(70+zc)/2],S,[1,1,1],[-Math.PI/2,0,0]);o.t=t;return o});

const jungla=(za,zb,sd=0)=>{const tr=[],le=[],ro=[],bu=[],fl=[];for(let i=0;;i++){const s=i%2?1:-1,z=za-i*3.6+rnd(i+sd)*2;if(z<zb+4)break;const x=s*(13.6+rnd(i+20)*7),h=5+rnd(i+3)*4;tr.push({p:[x,h/2,z],s:[.34,h,.34],r:[0,0,s*.08]});
  for(let k=0;k<7;k++){const a=k/7*6.283;le.push({p:[x-s*h*.04+Math.cos(a)*1.25,h+.05,z+Math.sin(a)*1.25],s:[1.7,.12,.5],r:[0,-a,-.42],c:['#2f9e4f','#48b84f','#1f8a55'][k%3]})}
  ro.push({p:[s*(6.5+rnd(i+9)*.5),.1,z+1.5],s:[.7+rnd(i)*.5,.6+rnd(i+1)*.7,.8],r:[rnd(i),rnd(i+2)*3,0],c:(sd?['#c0b8b0','#a8a0a0','#d0c8c0']:['#6b4a5e','#7d5668','#59405a'])[i%3]});
  for(let k=0;k<2;k++)bu.push({p:[s*(12.4+rnd(i*3+k)*9),.2,z+rnd(i*5+k)*4],s:[1+rnd(i+k)*.7,.8,1],c:['#3aa652','#5cc34e','#2c9360'][(i+k)%3]});
  for(let k=0;k<(sd?4:1);k++)fl.push({p:[s*(5.7+rnd(i*7+k)*(sd?8:.5)),.35,z+k],s:[.16,.16,.16],c:['#ff5fa8','#ffe14d','#ffffff'][(i+k)%3]})}
 inst(cyl,mat('#8d5a3a'),tr);inst(sph8,mat('#fff'),le);inst(ico,mat('#fff',{flatShading:true}),ro);inst(ico1,mat('#fff',{flatShading:true}),bu);inst(sph8,mat('#fff'),fl,false)};
cW=0;jungla(66,ZW[0][1]);cW=5;jungla(ZW[5][0],ZW[5][1],77);
{cW=1;const [za,zb]=ZW[1],cr=[],tr=[],sn=[];for(let i=0;;i++){const s=i%2?1:-1,z=za-4-i*2.6;if(z<zb+3)break;const x=s*(7+rnd(i+4)*9),h=1.6+rnd(i+6)*4.6;for(let k=0;k<3;k++)cr.push({p:[x+(k-1)*.75,h*(k==1?.42:.24),z+rnd(i+k)*.6],s:[.55,h*(k==1?1:.6),.55],r:[(rnd(i+k)-.5)*.3,0,(k-1)*-.32],c:['#6fd6ff','#b08cff','#ff8fe0','#7af0e0'][i%4]});
  const X=s*(15+rnd(i+31)*7);[[1.9,1.6],[1.45,2.9],[.95,4.1]].forEach(([w,y],k)=>{tr.push({p:[X,y,z],s:[w,1.9,w],c:k%2?'#ffffff':'#7cc6e8'})});sn.push({p:[s*(6+rnd(i)*2),.05,z+1],s:[1.1,.5,1.1]})}
 inst(new T.OctahedronGeometry(1,0),mat('#fff',{flatShading:true,emissive:'#2a3a88',emissiveIntensity:.55}),cr);inst(cone,mat('#fff',{flatShading:true}),tr);inst(sph8,mat('#ffffff'),sn);
 // muñecos de nieve
 const m=[],n=[];for(let z=za-14,i=0;z>zb+8;z-=23,i++){const s=i%2?1:-1,x=s*7.4;m.push({p:[x,.8,z],s:[1,.95,1]},{p:[x,2.1,z],s:[.7,.68,.7]});n.push({p:[x-.24,2.25,z+.62],s:[.09,.1,.06],c:'#1b1430'},{p:[x+.24,2.25,z+.62],s:[.09,.1,.06],c:'#1b1430'},{p:[x,2.05,z+.8],s:[.09,.09,.3],c:'#ff8a2a'},{p:[x,1.62,z],s:[.62,.14,.62],c:i%2?'#ff4f6e':'#3f8cff'},{p:[x,2.8,z],s:[.5,.32,.5],c:i%2?'#ff4f6e':'#3f8cff'})}inst(sph,mat('#fbfdff'),m);inst(sph8,mat('#fff'),n)}
{cW=2;const [za,zb]=ZW[2],pa=[],pi=[],es=[],ba=[],he=[],bo=[],gl=[];const C=['#ff5f9e','#ffd84a','#6fd0ff','#9be86a','#c08cff','#ff8a4a'];for(let i=0;;i++){const s=i%2?1:-1,z=za-4-i*4.2;if(z<zb+3)break;const x=s*(8.2+rnd(i+4)*2),h=3.2+rnd(i+6)*2.6,c=C[i%6],c2=C[(i+2)%6];pa.push({p:[x,h/2,z],s:[.14,h,.14]});pi.push({p:[x,h+.9,z],s:[1.35,1.35,.32],c});
  for(let k=0;k<11;k++){const a=k*.62,r=.12+k*.095;es.push({p:[x+Math.cos(a)*r,h+.9+Math.sin(a)*r,z+.27],s:[.16,.16,.1],c:'#ffffff'})}
  const X=s*(14+rnd(i+31)*7),H=2.6+rnd(i+8)*2;ba.push({p:[X,H/2,z-1],s:[1.05,H,1.05],r:[Math.PI,0,0]});[[1.35,0,c2],[1.1,1.05,'#fff4e0'],[.75,1.9,c]].forEach(([w,y,cc])=>he.push({p:[X,H+.35+y,z-1],s:[w,w*.85,w],c:cc}));he.push({p:[X,H+3.05,z-1],s:[.28,.28,.28],c:'#ff2f4e'});
  for(let k=0;k<3;k++)bo.push({p:[s*(6+rnd(i*3+k)*12),.25,z+rnd(i+k)*4],s:[.5,.55,.5],c:C[(i+k*2)%6]})}
 inst(cyl,mat('#ffffff'),pa);inst(sph,mat('#fff'),pi);inst(sph8,mat('#fff'),es,false);inst(cone,mat('#e0a050',{flatShading:true}),ba);inst(sph,mat('#fff'),he);inst(sph8,mat('#fff'),bo)}
{cW=3;const [za,zb]=ZW[3],al=[],co=[],br=[],pe=[],er=[];const C=['#ff6f7a','#ff9a4a','#ffcf4a','#d07aff','#ff7ac8'];for(let i=0;;i++){const s=i%2?1:-1,z=za-3-i*2.5;if(z<zb+3)break;const x=s*(6.6+rnd(i+4)*4),c=C[i%5];
  if(i%3<2)for(let k=0;k<6;k++){const a=k/6*6.283,h=1.2+rnd(i+k)*1.7;br.push({p:[x+Math.cos(a)*.45,h/2,z+Math.sin(a)*.45],s:[.2,h,.2],r:[Math.sin(a)*.3,0,-Math.cos(a)*.3],c},{p:[x+Math.cos(a)*(.45+h*.16),h,z+Math.sin(a)*(.45+h*.16)],s:[.3,.3,.3],c})}
  else er.push({p:[x,.35,z],s:[.65,.55,.65],c:'#7a4ad0'});
  for(let k=0;k<3;k++){const X=s*(10+rnd(i*2+k)*13),H=3+rnd(i+k*7)*5;for(let j=0;j<5;j++)al.push({p:[X+Math.sin(j*1.2+i)*.4,H*(j+.5)/5,z+k],s:[.42-.05*j,H/8,.14],r:[0,rnd(i+k)*3,Math.sin(j*1.2+i+1.5)*.35],c:['#2fc98f','#1fae9a','#6ad86a'][k]})}
  pe.push({p:[s*(13+rnd(i+3)*10),.3,z],s:[1.6+rnd(i)*1.4,1+rnd(i+2)*1.6,1.5],r:[0,rnd(i)*3,0],c:['#4a7a98','#5a90a8','#3e6a8c'][i%3]})}
 inst(sph8,mat('#fff'),br);inst(sph8,mat('#fff'),al);inst(ico1,mat('#fff',{flatShading:true}),pe);inst(ico1,mat('#fff',{flatShading:true}),er)}
{cW=4;const [za,zb]=ZW[4],as=[],pl=[],an=[],es=[];for(let i=0;;i++){const s=i%2?1:-1,z=za-6-i*5;if(z<zb+3)break;as.push({p:[s*(7+rnd(i+4)*12),-2+rnd(i+7)*9,z],s:[.5+rnd(i)*1,.5+rnd(i+1)*.8,.6],r:[i,i*2,0],c:['#a890d8','#8a78c0','#c8a8f0'][i%3]});
  if(i%3==0){const r=2+rnd(i+9)*3.2,x=s*(17+rnd(i)*13),y=3+rnd(i+5)*13,c=['#ff9a5a','#6fe0d0','#ff7ab8','#ffd84a','#8ab0ff'][(i/3)%5];pl.push({p:[x,y,z],s:[r,r,r],c});for(let k=0;k<3;k++)pl.push({p:[x-s*r*.5+k*.5,y+r*(.45-k*.35),z+r*.66],s:[r*.3,r*.22,r*.22],c:'#ffffff'});if(i%2)an.push({p:[x,y,z],s:[r*1.6,r*1.6,r*.5],r:[1.25,.3,0],c:'#fff0b0'})}}
 inst(ico1,mat('#fff',{flatShading:true,emissive:'#221144'}),as,false);inst(sph,mat('#fff',{emissive:'#222'}),pl,false);inst(new T.TorusGeometry(1,.12,6,36),mat('#fff',{emissive:'#554420'}),an,false)}
const estr=(()=>{const a=[];for(let i=0;i<700;i++){const u=rnd(i)*6.283,h=rnd(i+400)*1.5-.35,c=Math.sqrt(Math.max(0,1-h*h*.4));a.push(Math.cos(u)*c*230,h*170,Math.sin(u)*c*230)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(a,3));const o=new T.Points(g,new T.PointsMaterial({color:'#ffffff',size:4,sizeAttenuation:false,fog:false}));o.frustumCulled=false;S.add(o);return o})();
const peces=[...Array(16)].map((_,i)=>{const g=new T.Group(),c=['#ff8a2a','#ffd84a','#ff6fae','#6fe8ff','#b08cff'][i%5];S.add(g);add(sph,mat(c),[0,0,0],g,[.75,.5,.28]);add(cone,mat('#ffffff'),[.92,0,0],g,[.42,.55,.12],[0,0,Math.PI/2]);add(sph,mat('#ffffff'),[-.05,0,0],g,[.16,.515,.3]);for(const s of[-1,1]){add(sph8,mat('#fff',{emissive:'#444'}),[-.42,.12,s*.2],g,[.14,.15,.1]);add(sph8,glow('#1b1430'),[-.47,.12,s*.27],g,[.07,.08,.05])}return g});
const rayos=[...Array(5)].map((_,i)=>{const m=new T.Mesh(new T.PlaneGeometry(5,60),new T.MeshBasicMaterial({color:'#d8fbff',transparent:true,opacity:.09,blending:T.AdditiveBlending,depthWrite:false,fog:false}));m.rotation.z=.35;S.add(m);return m});
// ---------- volcán ----------
const vol=new T.Group(),rios=[],cara=new T.Group();S.add(vol);vol.add(cara);{const o_=(x,y,z,r,th,arc,rz)=>{const m=new T.Mesh(new T.TorusGeometry(r,th,8,20,arc),new T.MeshBasicMaterial({color:'#2a1550',fog:false}));m.position.set(x,y,z);m.rotation.set(-.62,0,rz);cara.add(m)};o_(-9,31,26.5,3.6,.85,Math.PI,Math.PI);o_(9,31,26.5,3.6,.85,Math.PI,Math.PI);o_(0,24,32.5,3,.8,Math.PI,Math.PI);for(const s of[-1,1]){const c=new T.Mesh(sph,new T.MeshBasicMaterial({color:'#ff8a9a',fog:false}));c.position.set(s*15,25,29);c.scale.set(3.2,2,1.4);cara.add(c)}const pts=[[60,0],[44,9],[30,22],[19,37],[12,48],[9,51],[7,48]].map(p=>new T.Vector2(...p));add(new T.LatheGeometry(pts,18),mat('#6a3f58',{flatShading:true,fog:false}),[0,0,0],vol).castShadow=false;
 for(let i=0;i<6;i++){const a=-1.1+i*.44,g=new T.TubeGeometry(new T.CatmullRomCurve3([[9.4,51],[13,48],[20.5,37],[31.5,22],[45,9.5],[60,1]].map(([r,y],k)=>new T.Vector3(Math.sin(a+Math.sin(k*2+i)*.09)*r,y,Math.cos(a+Math.sin(k*2+i)*.09)*r))),24,1+rnd(i)*.9,6);rios.push(add(g,new T.MeshBasicMaterial({color:i%2?'#ff7a1e':'#ffb52e',fog:false}),[0,0,0],vol))}
 rios.push(add(cyl,new T.MeshBasicMaterial({color:'#ffd860',fog:false}),[0,49.6,0],vol,[8,1,8]))}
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

const ray=(a,b)=>{const c=document.createElement('canvas');c.width=512;c.height=64;const x=c.getContext('2d');x.fillStyle=a;x.fillRect(0,0,512,64);x.fillStyle=b;for(let i=-1;i<10;i++){x.beginPath();x.moveTo(i*64,0);x.lineTo(i*64+32,0);x.lineTo(i*64+64,64);x.lineTo(i*64+32,64);x.fill()}const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;t.center.set(.5,.5);t.rotation=Math.PI/2;return t};
const mR=new T.MeshLambertMaterial({map:ray('#ffffff','#ff3f6e')}),mR2=new T.MeshLambertMaterial({map:ray('#ffffff','#38b878')}),mc={},M=(c,o={})=>mc[c+JSON.stringify(o)]??=mat(c,o),GL={},Gl=(c,k=1)=>GL[c+k]??=glow(c,k),oct=new T.OctahedronGeometry(1,0),HR=[0,0,Math.PI/2],fs={flatShading:true},cri={flatShading:true,emissive:'#2a3a88',emissiveIntensity:.5};
const ojo=(g,x,y,z,k=1)=>{for(const s of[-1,1]){add(sph8,M('#ffffff',{emissive:'#444'}),[x+s*.5*k,y,z],g,[.34*k,.38*k,.2*k]);add(sph8,Gl('#1b1430'),[x+s*.47*k,y,z+.17*k],g,[.15*k,.19*k,.07*k])}};

const PC=[['#7d5b8c','#8d6a9c','#6d4d7c'],['#8fc8f0','#a8d8f8','#78b4e4'],['#8a5234','#9a6040','#7a4428'],['#d8a878','#e4b888','#c89868']];
function puerta(pu,e){const hoj=pu.hoj=[],Q=PC[e.w];for(let i=0;i<26;i++){const x=-7.8+(i%13)*1.3;add(box,M(Q[i%3]),[x,i<13?5.7:6.9,0],pu,[1.24,1.14,1.3])}for(const x of[-6.4,0,6.4])for(let i=0;i<5;i++)add(box,M(Q[(i+Math.abs(x|0))%3]),[x,.55+i*1.1,0],pu,[x?4.6:1.5,1.05,1.35]);
 [[-2.42,'#f0364a','#ffd34a'],[2.42,'#2f7bff','#d6f0ff']].forEach(([x,c,c2],k)=>{const h=new T.Group();h.position.set(x-(k?-1.65:1.65),0,.2);pu.add(h);const q=k?-1.65:1.65;add(box,M(c),[q,2.55,0],h,[3.3,5.1,.3]);add(box,M(c2),[q,2.55,.13],h,[2.7,4.5,.12]);add(box,M(c),[q,2.55,.2],h,[2.4,4.2,.1]);add(sph,M('#ffd34a',{emissive:'#7a5200'}),[q*1.75,2.3,.42],h,[.2,.2,.2]);hoj.push(h);
  const st=new T.Shape();for(let i=0;i<10;i++){const a=i/10*6.283+Math.PI/2,r=i%2?.34:.78;st[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r)}if(!k)add(new T.ExtrudeGeometry(st,{depth:.12,bevelEnabled:false}),M(c2),[q,3.1,.25],h);else add(new T.TorusGeometry(.55,.17,10,26),M(c2),[q,3.1,.32],h)});
 pu.luz=[spr('#ff5020',9,0),spr('#fff4c0',10,0)];const b=pu.baba=new T.Group();pu.add(b);b.position.set(-e.s*2.42,0,-2.2);const c=['#7be04a','#c08cff','#ff9ac8','#ff9a4a'][e.w];add(sph,M(c,{emissive:'#1d2a10'}),[0,1.15,0],b,[1.35,1.2,1.1]);ojo(b,0,1.65,.88,.95);add(sph,M('#5a1f3c'),[0,.95,1.03],b,[.42,.2,.1]);
 add(box,M('#fff8e0',{emissive:'#fff0c0',emissiveIntensity:.9}),[e.s*2.42,2.6,-3],pu,[4.4,5.2,.1]);add(box,M('#4a2a5e'),[-e.s*2.42,2.6,-3.6],pu,[4.4,5.2,.1])}
const obs=EV.map(e=>{const g=new T.Group(),w=e.w,z=zAt(e.t),i0=e.i;g.position.z=z;S.add(g);
 if(e.k=='J'){
  if(w==0){const alt=i0%3==1;if(!alt){add(cyl,M('#9a5f38'),[0,.42,0],g,[.42,7.4,.42],HR);for(const s of[-1,1]){add(cyl,M('#f0c88e'),[s*3.71,.42,0],g,[.36,.04,.36],HR);add(cyl,M('#c98a52'),[s*3.735,.42,0],g,[.2,.04,.2],HR)}for(let i=0;i<5;i++)add(sph8,M('#54b848'),[-2.8+i*1.4,.78,.1],g,[.5,.12,.3]);add(cyl,M('#9a5f38'),[1.6,.95,0],g,[.1,.5,.1],[0,0,-.4])}
   else{add(box,new T.MeshBasicMaterial({color:'#ff7a1e'}),[0,.03,0],g,[8.2,.06,1.5]);add(box,new T.MeshBasicMaterial({color:'#ffd04a'}),[0,.05,0],g,[8,.06,.7]);for(let i=0;i<9;i++)for(const s of[-1,1])add(ico1,M(['#6b4a5e','#7d5668'][i%2],fs),[-4+i,.12,s*.85],g,[.55,.34,.3])}}
  if(w==1)for(let i=0;i<9;i++)add(oct,M(['#6fd6ff','#b08cff','#ff8fe0'][i%3],cri),[-3.4+i*.85,.32,rnd(i)*.3],g,[.45,.6+rnd(i+e.i)*.32,.45],[0,i,0]);
  if(w==2){if(i0%2){add(cyl,mR,[0,.45,0],g,[.42,7.6,.42],HR);for(const s of[-1,1])add(sph,M('#ffffff'),[s*3.8,.45,0],g,[.5,.5,.5])}else for(let i=0;i<7;i++){const c=['#ff5f9e','#ffd84a','#6fd0ff','#9be86a','#c08cff'][i%5];add(sph,M(c),[-3.3+i*1.1,.42,0],g,[.56,.6,.5])}}
  if(w==3){if(i0%2)for(let i=0;i<4;i++){const c=['#ff6f7a','#ffcf4a','#ff9a4a','#d07aff'][i],x=-3+i*2;for(let k=0;k<5;k++){const a=k/5*6.283+Math.PI/2;add(sph8,M(c),[x+Math.cos(a)*.42,.62+Math.sin(a)*.42,0],g,[.46,.2,.18],[0,0,a])}ojo(g,x,.68,.17,.36)}else{add(box,M('#a8683a'),[0,.35,0],g,[7.4,.7,.8]);for(const x of[-2.4,0,2.4]){add(box,M('#ffd04a',{emissive:'#6a4a00'}),[x,.36,.02],g,[.3,.74,.84])}for(let i=0;i<14;i++)add(sph8,M('#ffd84a',{emissive:'#8a6000'}),[-3.3+i*.5,.76,rnd(i)*.3-.1],g,[.24,.17,.24])}}
  if(w==4){for(const s of[-1,1]){add(cyl,M('#d8d0ff'),[s*4,.5,0],g,[.34,1,.34]);add(sph,Gl('#ff5fb0',1.2),[s*4,1.1,0],g,[.3,.3,.3])}for(const y of[.35,.78])add(cyl,Gl(i0%2?'#ff5fb0':'#5ff0ff',1.3),[0,y,0],g,[.1,8,.1],HR)}}
 if(e.k=='D'){const c1=['#8d5a3a','#8fdcff','#ffffff','#ff8f6a','#d8d0ff'][w];for(const s of[-1,1]){if(w==2)add(cyl,mR2,[s*4.1,1.7,0],g,[.4,3.6,.4]);else add(w==1?cone:cyl,M(c1,w==1?fs:{}),[s*4.1,1.7,0],g,w==1?[.8,3.6,.8]:[.4,3.6,.4])}
  if(w!=4)add(cyl,w==2?M('#7a4426'):M(['#7a4c30','#a9e6ff','','#e8745a'][w]),[0,2.62,0],g,[.36,8.6,.36],HR);
  if(w<2)for(let i=0;i<15;i++){const x=-3.5+i*.5,h=.5+rnd(i+e.i)*.42;add(cone,M(w?['#d8f6ff','#8fdcff','#b9a2ff'][i%3]:['#3aa652','#5cc34e','#2c9360'][i%3],fs),[x,2.35-h/2,.05],g,[w?.17:.27,h,w?.17:.2],[Math.PI,0,0])}
  if(w==2)for(let i=0;i<13;i++){const h=.35+rnd(i+e.i)*.5;add(sph8,M(['#ff9ac8','#fff4e0'][i%2]),[-3.6+i*.6,2.45-h*.4,.06],g,[.32,h,.34])}
  if(w==3){for(let i=0;i<13;i++){const h=.6+rnd(i+e.i)*.45;add(sph8,M(['#2fc98f','#6ad86a','#1fae9a'][i%3]),[-3.6+i*.6,2.35-h*.35,.05],g,[.17,h*.62,.1],[0,0,Math.sin(i)*.2])}add(sph,M('#a06ae8'),[0,3.15,0],g,[.85,.75,.7]);ojo(g,0,3.3,.6,.62)}
  if(w==4){for(const y of[2.15,2.62])add(cyl,Gl(i0%2?'#ffe04a':'#5fff9a',1.3),[0,y,0],g,[.1,8,.1],HR);for(const s of[-1,1])add(sph,Gl('#ffe04a',1.2),[s*4.1,3.7,0],g,[.4,.4,.4])}}
 if(e.k=='L'||e.k=='R'){const s=e.k=='L'?1:-1,b=g.bola=new T.Group();b.position.set(s*1.95,1.55,0);g.add(b);g.s=s;g.gira=w!=3;const V3=i=>new T.Vector3(rnd(i)-.5,rnd(i+9)-.5,rnd(i+17)-.5).normalize();
  if(w==0){add(ico1,M('#5b3c50',fs),[0,0,0],b,[1.62,1.62,1.62]);for(let i=0;i<7;i++)add(sph8,Gl('#ff8a1e',1.3),V3(i).multiplyScalar(1.36).toArray(),b,[.42,.42,.42])}
  if(w==1){add(ico1,M('#f4fcff',fs),[0,0,0],b,[1.62,1.62,1.62]);for(let i=0;i<6;i++)add(sph8,M('#a9dcff'),V3(i).multiplyScalar(1.34).toArray(),b,[.4,.4,.4])}
  if(w==2){add(sph,M(i0%2?'#ff7ab8':'#6fd0ff'),[0,0,0],b,[1.6,1.6,1.6]);for(let i=0;i<14;i++)add(sph8,M(['#ffd84a','#ffffff','#9be86a','#c08cff'][i%4]),V3(i).multiplyScalar(1.42).toArray(),b,[.34,.34,.34])}
  if(w==3){add(sph,M('#ffd23f'),[0,0,0],b,[1.5,1.42,1.45]);add(sph,M('#fff4d0'),[0,-.35,.15],b,[1.3,1.1,1.36]);for(let i=0;i<22;i++){const v=V3(i*3);if(v.z>.55)v.z*=-1;const p=v.clone().multiplyScalar(1.55),c=add(cone,M('#ff9a2a',fs),p.toArray(),b,[.14,.42,.14]);c.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v)}ojo(b,0,.35,1.32,1);add(sph8,M('#c8502a'),[0,-.28,1.5],b,[.2,.16,.1]);for(const q of[-1,1])add(cone,M('#ff9a2a'),[q*1.55,0,0],b,[.4,.7,.14],[0,0,q*-1.57])}
  if(w==4){add(ico1,M('#8a78c0',{flatShading:true,emissive:'#2a1a50'}),[0,0,0],b,[1.6,1.6,1.6]);for(let i=0;i<8;i++)add(sph8,M('#5f4f98',{emissive:'#1a1040'}),V3(i).multiplyScalar(1.38).toArray(),b,[.42,.42,.3])}}
 if(e.k=='P')puerta(g,e);
 return g});
// puertas
// huevos dorados
const serp=(e,t)=>1.5*Math.sin((t-e.t)*1.7)*sm(e.t,e.t+.8,t)*(1-sm(e.t+e.d-.8,e.t+e.d,t));const hv=[];EV.forEach(e=>{if('JX'.includes(e.k))[-.32,0,.32].forEach((d,i)=>hv.push({t:e.t+d,x:0,y:i==1?3.05:2.45}));if(e.k=='L'||e.k=='R')[-.28,0,.28].forEach(d=>hv.push({t:e.t+d,x:e.k=='L'?-1.9:1.9,y:1.2}));if(e.k=='P')for(let i=0;i<4;i++)hv.push({t:e.q+.6+i*.3,x:0,y:1.15});if(e.k=='N'||e.k=='V')for(let i=0;i<12;i++){const t=e.t+1+i*.42;hv.push({t,x:serp(e,t),y:3.7})}if(e.k=='G')for(let i=0;i<8;i++)hv.push({t:e.t+.6+i*.45,x:0,y:1.3})});for(let i=0;i<4;i++)hv.push({t:T0+1.5+i*.3,x:0,y:1.15});hv.sort((a,b)=>a.t-b.t);
hv.forEach(h=>{h.o=add(sph8,M('#ffcc2e',{emissive:'#a86a00',emissiveIntensity:.7}),[h.x,h.y,zAt(h.t)],S,[.27,.36,.27]);add(sph8,M('#fff3b0',{emissive:'#a86a00'}),[0,.1,0],h.o,[1.03,.22,1.03])});
export const HV=hv.map(h=>h.t);
// meta
const meta=new T.Group();meta.position.z=zAt(FIN);S.add(meta);for(const s of[-1,1]){add(cyl,mat('#ff4f8b'),[s*4.4,2.9,0],meta,[.36,5.8,.36]);for(let i=0;i<4;i++)add(cyl,mat('#fff'),[s*4.4,.7+i*1.4,0],meta,[.37,.5,.37]);add(sph,mat('#ffd34a',{emissive:'#7a5200'}),[s*4.4,6.1,0],meta,[.6,.6,.6])}{const c=document.createElement('canvas');c.width=1024;c.height=200;const x=c.getContext('2d');x.fillStyle='#2f7bff';x.fillRect(0,0,1024,200);for(let i=0;i<32;i++)for(let j=0;j<2;j++){x.fillStyle=(i+j)%2?'#fff':'#1b1430';x.fillRect(i*32,j?180:0,32,20)}x.fillStyle='#fff';x.font='130px Lilita';x.textAlign='center';x.fillText('¡META!',512,148);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;add(box,new T.MeshBasicMaterial({map:t}),[0,5.1,0],meta,[8.8,1.7,.2])}
const conf=[...Array(130)].map((_,i)=>add(box,glow(['#ff4f8b','#ffd34a','#2f7bff','#3fd98a','#b08cff'][i%5]),[0,0,0],S,[.16,.22,.03]));
const brasas=[...Array(70)].map((_,i)=>add(sph,glow('#fff'),[0,0,0],S,[.05,.05,.05]));const bM=[glow('#ffb040',1.4),glow('#ffffff')];
const pMC=new T.MeshBasicMaterial({color:'#ff9ad0'});const met=[...Array(5)].map((_,i)=>{const g=new T.Group();S.add(g);add(ico1,mat('#4a2e40',{flatShading:true}),[0,0,0],g,[.9,.9,.9]);const h=spr('#ff7a20',6,.9);const e=[...Array(6)].map((_,k)=>spr(k<3?'#ffb040':'#ff6a20',3.2-k*.35,.6));return{g,h,e,t:6.6+i*5.1+(i>3?1.4:0),s:i%2?1:-1}});
const pol=[...Array(12)].map(()=>spr('#ffffff',1,.4,false));

const GC=['#ff5a2a','#5fd0ff','#ff6fb8','#2fe0b0','#b07aff'],gemas=GC.map(c=>{const g=new T.Group();S.add(g);add(oct,mat(c,{flatShading:true,emissive:c,emissiveIntensity:.35}),[0,0,0],g,[.62,.85,.62]);add(oct,new T.MeshBasicMaterial({color:'#ffffff',transparent:true,opacity:.35}),[-.14,.2,.3],g,[.2,.34,.2]);return g}),gemaG=[...Array(5)].map(()=>spr('#fff0a0',5,.8));
const cubo=new T.Group();S.add(cubo);{const m=new T.MeshLambertMaterial({color:'#9fe4ff',transparent:true,opacity:.36,emissive:'#2a70a0',emissiveIntensity:.5});add(box,m,[0,1.4,0],cubo,[2.1,2.9,2.1]).castShadow=false;for(const [x,y] of[[-.6,2.2],[.5,.8],[.65,2.35]])add(box,Gl('#ffffff'),[x,y,1.07],cubo,[.12,.5,.02],[0,0,-.5])}
// ---------- pose ----------
const lane=t=>{let x=0;for(const e of EV){if(Math.abs(e.t-t)>9)continue;if(e.k=='L')x+=-1.9*(sm(e.t-.75,e.t-.25,t)-sm(e.t+.4,e.t+.95,t));if(e.k=='R')x+=1.9*(sm(e.t-.75,e.t-.25,t)-sm(e.t+.4,e.t+.95,t));if(e.k=='P'&&t<e.t+.2)x+=e.s*2.42*sm(e.t-1.6,e.t-.7,t);if('NV'.includes(e.k))x+=serp(e,t)}return x};
const flota=t=>{let k=0;for(const e of EV)if('NV'.includes(e.k))k=Math.max(k,sm(e.t-.1,e.t+.8,t)*(1-sm(e.t+e.d-.7,e.t+e.d+.1,t)));return k};
const salto=t=>{let y=0;for(const e of EV){if(Math.abs(e.t-t)>1)continue;const w=e.k=='X'?.62:.48,h=e.k=='X'?2.5:1.5;if('JX'.includes(e.k)){const u=(t-e.t)/w;if(Math.abs(u)<1)y=Math.max(y,h*(1-u*u))}}if((t>FIN+3.9&&t<F-.2)||t>F+1){const u=((t-FIN)%.75)/.75;y=Math.max(y,1.1*3*u*(1-u))}return y+2.5*flota(t)};
const agach=t=>{let k=0;for(const e of EV)if(e.k=='D'&&Math.abs(e.t-t)<1)k=Math.max(k,sm(e.t-.5,e.t-.2,t)-sm(e.t+.25,e.t+.6,t));return k};
// ---------- HUD ----------
const txt=(s,x,y,z,{col='#fff',st='#2a1550',w=.16,al='center',sh=.07}={})=>{cx.font=`${z}px Lilita`;cx.textAlign=al;cx.textBaseline='middle';cx.lineJoin='round';cx.lineWidth=z*w;cx.strokeStyle=st;cx.strokeText(s,x,y+z*sh);cx.strokeText(s,x,y);cx.fillStyle=col;cx.fillText(s,x,y)};
const rr=(x,y,w,h,r,c)=>{cx.beginPath();cx.roundRect(x,y,w,h,r);cx.fillStyle=c;cx.fill()};
const flecha=(x,y,s,rot,c)=>{cx.save();cx.translate(x,y);cx.rotate(rot);cx.scale(s,s);cx.beginPath();[[0,-1],[.85,-.05],[.36,-.05],[.36,.85],[-.36,.85],[-.36,-.05],[-.85,-.05]].forEach((p,i)=>cx[i?'lineTo':'moveTo'](...p));cx.closePath();cx.lineJoin='round';cx.lineWidth=.34;cx.strokeStyle='#2a1550';cx.stroke();cx.fillStyle=c;cx.fill();cx.restore()};
const pop=u=>u<0?0:u>1?1:1+2.7*Math.pow(u-1,3)+1.7*Math.pow(u-1,2);
const CUE={J:['¡SALTA!',0,'#ffd93b'],X:['¡SALTO GIGANTE!',0,'#ff6fae'],D:['¡AGÁCHATE!',Math.PI,'#7be0ff'],L:['¡IZQUIERDA!',-Math.PI/2,'#8dff7a'],R:['¡DERECHA!',Math.PI/2,'#8dff7a']};

const NOM=['MUNDO VOLCÁN','MUNDO DE HIELO','MUNDO DE CHUCHES','FONDO DEL MAR','ESPACIO'],TC=['#e8431f','#2f7bff','#ff4f9a','#0a8fa8','#7a3ae0'],TS=['#a01c10','#1d3fa0','#a01c6a','#0a4a78','#3a1a90'];
const chip=t=>0;
const letrero=(a,z,col,st,x,y,t,t0,t1,rot=.012)=>{if(t<t0||t>t1)return;const k=pop((t-t0)/.4)*(1-sm(t1-.3,t1,t));cx.save();cx.translate(x,y);cx.scale(k,k);cx.rotate(Math.sin(t*5)*rot);txt(a,0,0,z,{col,st});cx.restore()};
const gemaH=(x,y,c,on,s=1)=>{cx.save();cx.translate(x,y);cx.scale(s,s);cx.beginPath();cx.moveTo(0,-26);cx.lineTo(20,-6);cx.lineTo(0,28);cx.lineTo(-20,-6);cx.closePath();cx.fillStyle=on?c:'rgba(255,255,255,.2)';cx.fill();cx.lineWidth=5;cx.strokeStyle=on?'#fff':'rgba(255,255,255,.4)';cx.lineJoin='round';cx.stroke();cx.restore()};
function hud(t){const w=mundo(t);
 if(t<T0){const k=pop((t-.5)/.5);if(k>0){cx.save();const ko=1-sm(T0-.75,T0-.4,t);cx.translate(690,850);cx.scale(k*ko,k*ko);cx.rotate(-.03+Math.sin(t*5)*.012);txt('¡ESCAPA DEL',0,-118,120,{col:'#fff'});txt('VOLCÁN!',0,55,230,{col:'#ffd93b',st:'#a01c10'});cx.restore()}return}
 const fin=t>FIN;if(!fin){
  const a=w?WS[w]+10.6:T0,b=(EV.find(e=>e.w==w&&'PX'.includes(e.k))).t,p=cl((t-a)/(b-a));rr(460,38,1000,44,22,'rgba(30,14,60,.62)');rr(468,46,984,28,14,'rgba(255,255,255,.22)');cx.save();cx.beginPath();cx.roundRect(468,46,Math.max(28,984*p),28,14);cx.fillStyle=['#ff7a2a','#5fb8ff','#ff6fb8','#2fd8c0','#b07aff'][w];cx.fill();cx.restore();
  gemaH(1452,60,GC[w],true,1.05);cx.beginPath();cx.arc(468+930*p,60,31,0,7);cx.fillStyle='#ff8a2a';cx.fill();cx.lineWidth=7;cx.strokeStyle='#fff';cx.stroke();for(const s of[-1,1]){cx.beginPath();cx.arc(468+930*p+s*10,55,7,0,7);cx.fillStyle='#fff';cx.fill();cx.beginPath();cx.arc(468+930*p+s*9,56,3.6,0,7);cx.fillStyle='#1b1430';cx.fill()}
  let n=0,l=null;for(const h of hv){if(h.t>=t-.02)break;n++;l=h}const g=l?1+.22*cl(1-(t-l.t)/.2):1;rr(1580,28,270,78,39,'rgba(30,14,60,.62)');cx.save();cx.translate(1632,66);cx.scale(g,g);cx.beginPath();cx.ellipse(0,0,21,28,0,0,7);cx.fillStyle='#ffcc2e';cx.fill();cx.lineWidth=5;cx.strokeStyle='#fff';cx.stroke();cx.restore();txt('× '+n,1678,69,58,{al:'left'});
  rr(70,28,300,78,39,TC[w]);txt('MUNDO '+(w+1),220,69,52);
  rr(1580,120,270,70,35,'rgba(30,14,60,.62)');GC.forEach((c,i)=>{const on=i<w&&(i<w-1||t>WS[w]+3.9),pp=i==w-1&&on?1+.5*cl(1-(t-WS[w]-3.9)/.5):1;gemaH(1622+i*47,154,c,on,.8*pp)})}
 letrero('¡CORRE EN TU SITIO!',112,'#ffd93b','#2a1550',960,985,t,T0+.3,T0+3.3);
 for(const e of EV){if(Math.abs(e.t-t)>9)continue;const c=CUE[e.k];if(!c)continue;const j=EV[e.i-1],pre=e.i&&e.t-j.t<1.5?.62:1.45,u=(t-(e.t-pre));if(u<0||t>e.t+.34)continue;
  const k=pop(u/.28)*(1-sm(e.t+.12,e.t+.34,t)),q=cl(u/pre),side=e.k=='L'?-1:e.k=='R'?1:0,x=e.k=='X'?330:960+side*560,y=side||e.k=='X'?470:258,pulse=1+.07*Math.sin(u*14);
  cx.save();cx.translate(x,y);cx.scale(k*pulse,k*pulse);cx.beginPath();cx.arc(0,0,128,0,7);cx.fillStyle='rgba(30,14,60,.5)';cx.fill();cx.lineWidth=20;cx.strokeStyle='rgba(255,255,255,.3)';cx.stroke();cx.beginPath();cx.arc(0,0,128,-Math.PI/2,-Math.PI/2+q*Math.PI*2);cx.strokeStyle=c[2];cx.stroke();const m=e.k=='J'||e.k=='X'?[0,-1]:e.k=='D'?[0,1]:[side,0],wv=9*Math.sin(u*12);flecha(m[0]*wv,m[1]*wv,82,c[1],c[2]);cx.restore();
  cx.save();cx.translate(side?x:960,side?690:985);cx.scale(k,k);txt(c[0],0,0,side?104:150,{col:c[2]});cx.restore()}
 for(const e of EV){if(Math.abs(e.t-t)>9)continue;const sig=EV[e.i+1];if(CUE[e.k]&&t>e.t+.3&&t<e.t+.95&&!(sig&&sig.t-e.t<1.5)&&e.k!='X'){const u=(t-e.t-.3)/.65;cx.globalAlpha=1-sm(.6,1,u);cx.save();cx.translate(960,430-60*u);cx.scale(pop(u/.35),pop(u/.35));txt(['¡GENIAL!','¡BIEN!','¡SÚPER!','¡TOMA!','¡BRAVO!'][e.i%5],0,0,120,{col:'#fff',st:'#ff4f8b'});cx.restore();cx.globalAlpha=1}
  const E={S:['¡MÁS RÁPIDO!','#ffd93b','#a01c10'],F:['¡QUIETO!','#c8f4ff','#1d3fa0'],G:['¡GIRA!','#ffe04a','#a01c6a'],N:['¡NADA!','#b8fff0','#0a4a78'],V:['¡VUELA!','#ffe04a','#3a1a90']}[e.k];
  if(E&&t>e.t-.9&&t<e.t+e.d){const k=pop((t-e.t+.9)/.35)*(1-sm(e.t+e.d-.25,e.t+e.d,t)),q=cl((t-e.t)/e.d),n=Math.ceil(e.d-(t-e.t));cx.save();cx.translate(960,985);cx.scale(k,k);txt(E[0],0,0,165,{col:E[1],st:E[2]});cx.restore();cx.save();cx.translate(300,430);cx.scale(k,k);cx.beginPath();cx.arc(0,0,140,0,7);cx.fillStyle='rgba(30,14,60,.6)';cx.fill();cx.lineWidth=24;cx.strokeStyle='rgba(255,255,255,.3)';cx.stroke();cx.beginPath();cx.arc(0,0,140,-Math.PI/2+q*Math.PI*2,Math.PI*1.5);cx.strokeStyle=E[1];cx.stroke();if(t>=e.t)txt(''+Math.min(n,Math.floor(e.d)),0,8,170,{col:'#fff'});else txt('¡YA!',0,8,100);cx.restore()}
  if(e.k=='P'&&t<e.t+.2){letrero('¿ROJA O AZUL?',150,'#fff','#2a1550',960,985,t,e.q,e.q+2.6);if(t>e.q+2.6&&t<e.t-.1){const a=1+.08*Math.sin(t*12);flecha(330,560,130*a,-Math.PI/2,'#ff4f5e');flecha(1590,560,130*a,Math.PI/2,'#4b95ff');txt('ROJA',330,770,110,{col:'#ff6b78'});txt('AZUL',1590,770,110,{col:'#7cb4ff'});e.n.forEach((a,i)=>{if(t>=a&&t<a+.5){const u=(t-a)/.5;cx.save();cx.translate(960,270);const s=pop(u/.4);cx.scale(s,s);cx.globalAlpha=1-sm(.75,1,u);txt(''+(3-i),0,0,270,{col:'#ffd93b',st:'#a01c10'});cx.restore();cx.globalAlpha=1}})}}}
 P.R.forEach((r,i)=>{if(t<r||t>r+14)return;letrero(['¡GEMA DE FUEGO!','¡GEMA DE HIELO!','¡GEMA DE CARAMELO!','¡GEMA DEL MAR!'][i],140,'#ffd93b',TS[i],960,960,t,r+.9,r+4.3);letrero('COGE AIRE',150,'#fff',TS[i+1],960,960,t,r+4.7,r+7.2,0);letrero('SUELTA',150,'#fff',TS[i+1],960,960,t,r+7.4,r+9.9,0);letrero(NOM[i+1],150,'#fff',TS[i+1],960,320,t,r+10.7,r+13.2)});
 letrero('¡LO HAS CONSEGUIDO!',165,'#ffd93b','#a01c10',960,200,t,FIN+.2,FIN+3.3);
 if(t>FIN+3.5&&t<F-.1){letrero('¡LAS CINCO GEMAS!',150,'#ffd93b','#3a1a90',960,190,t,FIN+3.6,F-.1)}
 if(t>F){letrero('¡EL VOLCÁN DUERME!',140,'#ffd93b','#a01c10',960,960,t,F+.6,F+4.2);for(let i=0;i<3;i++){const u=((t*.35+i/3)%1);cx.globalAlpha=Math.sin(u*Math.PI);txt('Z',1010+i*18+u*170,330-u*210,70+u*70,{col:'#fff',st:'#5a6ab0'});cx.globalAlpha=1}letrero('¡HASTA PRONTO!',170,'#ffd93b','#a01c10',960,960,t,F+4.3,DUR+1)}
}
// ---------- fotograma ----------

const v=new T.Vector3(),q=new T.Vector3();
const frente=t=>{let k=t<T0+.8?1-sm(T0-.85,T0+.55,t):0;if(t>=MA[0]&&t<MA[1]+1)k=1-sm(MA[1]-.15,MA[1]+.75,t);for(const [n,a,b] of P.C)if(t>=a&&t<b)k=1;const e=dentro('S',t);if(e)k=1;if(t>FIN+2)k=sm(FIN+2.2,FIN+3.6,t);return k};
const cortes=[...P.R,F].map(x=>[x,1]).concat(P.C.flatMap(([n,a,b])=>[[a,.5],[b,.5]]),evt('S').flatMap(e=>[[e.t,.5],[e.t+e.d,.5]]));
export function frame(t){
 const z=zAt(t),x=lane(t),y=salto(t),dk=agach(t),w=mundo(t),fk=frente(t),fl=flota(t),fr=fk>.5,hielo=dentro('F',t),spr_=dentro('S',t),gi=EV.find(e=>e.k=='G'&&t>=e.t&&t<e.t+e.d),nad=EV.find(e=>e.k=='N'&&t>e.t-.2&&t<e.t+e.d+.2),vol_=EV.find(e=>e.k=='V'&&t>e.t-.2&&t<e.t+e.d+.2),R0=chip(t);
 const run=hielo?1:cl(vel(t))*(1-fl),ph=(hielo?hielo.t+.12:t)*Math.PI*2*(spr_?3:2);
 D.position.set(x,y,z);const suelo=y<.05,air=!suelo&&fl<.2;let ry=Math.PI+(t<T0?.22*Math.sin(t*3)*(1-sm(T0-.8,T0-.3,t)):0);if(gi){const u=(t-gi.t)/gi.d;ry+=Math.PI*2*3*(u*u*(3-2*u))}
 const vx=(lane(t+.04)-lane(t-.04))/.08;D.rotation.set(-1.12*fl,ry-(gi||fl>.1?0:cl(vx*.07,-.5,.5)),fl>.1?0:cl(-vx*.05,-.3,.3));if(fl>.05){D.position.z=z+.9*fl;D.rotation.z=cl(-vx*.16,-.5,.5)}
 let land=0;for(const e of EV)if('JX'.includes(e.k)&&Math.abs(e.t-t)<1)land=Math.max(land,cl(1-Math.abs(t-e.t-.56)/.1));land=1-.16*land;
 let inh=0;if(R0){inh=sm(R0+4.8,R0+7,t)*(1-sm(R0+7.5,R0+9.7,t))}
 cu.scale.set((1+.14*dk+(1-land)*.5)*(1+.1*inh),(1-.42*dk)*land*(air?1.05:1)*(1+.05*inh),(1+.14*dk)*(1+.12*inh));cu.position.y=run*(air?0:Math.abs(Math.sin(ph))*.13);cu.rotation.x=run*(spr_?.24:.13)+dk*.35;cab.rotation.set(-run*.1-dk*.3+(air?-.15:0)+(fl*1.0)-inh*.25,t<T0?.2*Math.sin(t*2.3):0,.07*Math.sin(ph)*(1-inh));
 pat.forEach((l,i)=>{const s=i?1:-1;l.rotation.x=fl>.2?.5+.45*Math.sin(t*14)*s*(nad?1:.35):air?(i?-.7:.5):run*Math.sin(ph)*s*1.05;l.position.y=.62+(air?.08:run*Math.max(0,Math.cos(ph)*s)*.18);l.scale.y=1-.3*dk});
 const celebra=t>FIN+2.4||(R0&&t<R0+4.3);bra.forEach((b,i)=>{const s=i?1:-1;if(nad)b.rotation.set(-1.6+Math.sin(t*6+(i?Math.PI:0))*1.5,0,s*.5);else if(vol_)b.rotation.set(0,0,s*(1.65+.12*Math.sin(t*6)));else if(gi)b.rotation.set(0,0,s*1.6);else if(R0&&t>=R0+4.3)b.rotation.set(-.2-2.5*inh,0,s*(.3+.35*inh));else b.rotation.set(celebra||air||spr_&&0?-2.6+.25*Math.sin(t*12+i):t<T0?-1.1+.5*Math.sin(t*16+i):-.9+run*Math.sin(ph)*-s*(spr_?1.2:.8),0,s*(celebra||air?.45:.2))});
 cola.forEach((g,i)=>g.rotation.set(.1-(i?.03:0)+(air?.12:0)-.36*fl,(hielo?0:.17)*Math.sin(t*6.283-i*.6),0));const bl=(t%2.7)<.12&&!hielo?.12:1;ojos.forEach(e=>e.scale.y=inh>.3?.25:bl);boca.scale.y=(t<T0||celebra||t>F)?.12+.04*Math.sin(t*20):spr_?.15:inh>.2?.03:.07;
 {const pz=cual(t);if(pz){aplica(pz.n,pz.k);D.position.y+=pz.h}else aplica('avion',0);if(t>MA[0]&&t<MA[1]+.4){bra[1].rotation.set(-.2,0,2.5+.45*Math.sin(t*13));bra[1].scale.set(1.2,1.6,1.2);boca.scale.y=.12+.05*Math.sin(t*20)}if(t>28.4){const gi_=sm(30.5,30.95,t);D.position.x-=.75*sm(28.6,29.6,t);cab.rotation.y=-.75*sm(29.2,29.6,t)*(1-gi_)+.22*Math.sin((t-30.9)*9)*gi_;D.rotation.y=mix(Math.PI,Math.PI*2-.25,gi_);boca.scale.y=mix(boca.scale.y,.13,gi_);bra.forEach((b,i)=>b.rotation.set(0,0,(i?1:-1)*mix(.2,1.9,sm(29.6,30.1,t))))}}
 // visibilidad por trozos
 const za=z+(fk>0?170:16),zb=z-(fk>.99?16:140),[W0,W1]=ZW[w];trozos.forEach(([o,a,b,c])=>{o.visible=b>zb&&a<za&&(c==w||(c==w+1&&w<4))});
 obs.forEach((g,i)=>{const e=EV[i];g.visible=g.position.z>zb&&g.position.z<Math.min(za,z+30)&&e.w==w;const ps=z+0-g.position.z;const at=g.position.z-z;if(g.visible&&at>1.3){const m=(at-1.3)*1.6;if(e.k=='J'||e.k=='X')g.position.y=-m;else if(e.k=='D')g.position.y=m*1.2;else if(g.bola){g.position.x=g.s*m*.9}if(at>4.6)g.visible=false}else{g.position.y=0;g.position.x=0}if(!g.visible){if(g.luz)g.luz.forEach(l=>l.material.opacity=0);return}
  if(g.bola){const u=e.t-t;g.bola.position.z=-cl(u,0,2.2)*3.2;g.bola.position.y=1.55+Math.abs(Math.sin(t*5))*.22+(w==4?.2:0);if(g.gira)g.bola.rotation.x=t*5;else g.bola.rotation.z=.12*Math.sin(t*5)}
  if(g.hoj){const ab=sm(e.t-.55,e.t-.15,t);g.hoj[0].rotation.y=ab*1.9;g.hoj[1].rotation.y=-ab*1.9;g.baba.position.y=.25*Math.abs(Math.sin(t*7));g.luz.forEach((l,k)=>{l.position.set((k?e.s:-e.s)*2.42,2.5,g.position.z-2.3);l.material.opacity=ab*(k?.8:0)})}});
 hv.forEach((h,i)=>{const got=t>=h.t-.02,zz=h.o.position.z;h.o.visible=!got&&zz>z-75&&zz<z+3&&zz>W1-2&&!(fk>.5);if(h.o.visible){h.o.rotation.y=t*3+i;h.o.position.y=h.y+.1*Math.sin(t*5+i)}});
 meta.visible=w==4&&t>FIN-14;
 muros.forEach(m=>{const at=m.g.position.z-z;m.g.visible=m.g.position.z>zb&&at<5&&m.w==w&&!(t>=MA[0]&&t<MA[1]-.2)&&at>-80;m.g.position.y=at>.42?-(at-.42)*8:0});
 // gemas
 gemas.forEach((g,i)=>{let on=false;const r=P.R[i];if(0){on=true;const u=sm(r+3.55,r+4.1,t);g.position.set(1.95-u*4.6,1.9+.15*Math.sin(t*4)+u*3.4,z-1.1-u*1);g.scale.setScalar(pop((t-r-.3)/.5)*(1-.7*u))}
  if(t>FIN+3.4){const a=Math.PI*(.1+.2*i),k=pop((t-FIN-3.4-i*.12)/.5);on=k>0;g.position.set(Math.cos(a)*(t>F?1.75:2.1),1.75+Math.sin(a)*(t>F?1.6:1.75)+.08*Math.sin(t*3+i),z+.9);g.scale.setScalar(k*.44)}
  g.visible=on;g.rotation.y=t*2.2+i;gemaG[i].visible=on;if(on){gemaG[i].position.copy(g.position);gemaG[i].scale.setScalar(g.scale.x*4.2);gemaG[i].material.opacity=t>FIN?.3:.6}});
 // cubo de hielo
 cubo.visible=!!hielo;if(hielo){const k=pop((t-hielo.t)/.3);cubo.position.set(x,0,z);cubo.scale.setScalar(k*(1+(t>hielo.t+hielo.d-.5?.03*Math.sin(t*70):0)))}
 // volcán
 const V0=w==0,VF=w==5,vz=z+150;vol.position.set(0,6,vz);vol.visible=V0||VF;vol.rotation.y=Math.PI;rios.forEach(o=>o.visible=V0);cara.visible=VF;cara.scale.setScalar(1+.012*Math.sin(t*2));volG.position.set(0,58,vz-9);volG.visible=V0;volG.scale.setScalar(66+9*Math.sin(t*9));
 chor.forEach((c,i)=>{c.visible=V0;if(!V0)return;const T_=1.7+rnd(i),u=((t+rnd(i+50)*T_)%T_)/T_,a=rnd(i+7)*6.283,wd=7+rnd(i+3)*18;c.position.set(Math.cos(a)*wd*u,56+58*u-62*u*u,vz-9+Math.sin(a)*wd*u);c.scale.setScalar((1.5+rnd(i+1)*1.4)*(1-u*.6))});
 humo.forEach((h,i)=>{const u=((t*.12+i/16)%1);h.visible=V0;h.position.set(Math.sin(i*2.4)*9*u*2+10*u,62+58*u,vz-4);h.scale.setScalar(14+38*u);h.material.opacity=.75*(1-u)*sm(0,.12,u)});
 let oz=28;for(const [n,a,b] of P.C)oz=Math.min(oz,mix(28,10.5,sm(a-6,b,t)*(1-sm(b,b+3,t))));for(const e of evt('S'))oz=Math.min(oz,mix(28,9.3,sm(e.t-3,e.t+1.5,t)*(1-sm(e.t+e.d-1.6,e.t+e.d+1,t))));oz+=z;ola.visible=V0;if(V0)olB.forEach((o,i)=>{const a=(i%10)/9*2-1,f=Math.floor(i/10);o.position.set(a*8.2,.7+f*.95+.45*Math.sin(t*5+i*1.7),oz+f*1.5+Math.sin(i*3)*.5);o.scale.setScalar(1.45+.3*Math.sin(t*6+i*2.1))});olaG.position.set(0,3,oz);olaG.visible=V0;
 lavas.forEach((l,i)=>{l.visible=V0;l.t.offset.set(.03*Math.sin(t+i),t*.35)});
 met.forEach((m,i)=>{const T_=13,c=(t-9-i*2.6)/T_,n=Math.floor(c),mt=9+i*2.6+n*T_,u=(t-mt)/1.35,sd=(i+n)%2?1:-1,on=V0&&n>=0&&u>0&&u<1&&fk<.01&&zAt(mt+3.1)>W1+8;m.g.visible=m.h.visible=on;m.e.forEach(e=>e.visible=on);if(on){const zz=zAt(mt+3.1),px=sd*mix(24,11,u),py=mix(34,.5,u);m.g.position.set(px,py,zz);m.g.rotation.set(t*6,t*4,0);m.h.position.copy(m.g.position);m.e.forEach((e,k)=>e.position.set(px+sd*(k+1)*.72,py+(k+1)*1.7,zz))}});
 // mar y espacio
 peces.forEach((g,i)=>{g.visible=w==3&&!sinPeces;if(!g.visible)return;const s=i%2?1:-1,sp=(2+rnd(i)*2),L=46,u=(((t*sp+rnd(i+3)*L)%L)/L),zz=z+(fk>.5?1:-1)*(5+rnd(i+5)*34);g.position.set(s*(u*L-L/2),1.4+rnd(i+8)*7+.3*Math.sin(t*2+i)+(Math.abs(u-.5)<.16&&rnd(i+8)<.4?2.6:0),zz);g.rotation.y=(s>0?Math.PI:0)+.18*Math.sin(t*9+i);g.scale.setScalar(.8+rnd(i+2)*.9)});
 rayos.forEach((r,i)=>{r.visible=w==3;r.position.set(-24+i*12+3*Math.sin(t*.3+i),18,z+(fk>.5?46:-46));r.material.opacity=.05+.035*Math.sin(t*.9+i*2)});estr.visible=w==4;estr.position.set(0,20,z);
 // partículas
 const pm=[bM[0],bM[1],pMC,bM[1],bM[1],bM[1]][w];brasas.forEach((b,i)=>{b.material=pm;const T_=4+rnd(i)*3,u=((t+rnd(i+9)*T_)%T_)/T_;const dl=fk>.5?z-3:z-36.5;let bz=Math.floor(dl/40)*40+rnd(i+5)*40;while(bz>dl+38)bz-=40;while(bz<dl-2)bz+=40;const baja=w==1||w==2;b.position.set((rnd(i+3)-.5)*26+Math.sin(t+i)*.8,baja?11*(1-u):11*u,bz);b.scale.setScalar(w==0?.055+.04*Math.sin(t*9+i):w==3?.06+rnd(i)*.12:w==2?.09:.075);b.visible=w<4&&Math.abs(bz-z)>4.5});
 const cT=P.R.map(r=>r+.3).concat([FIN+.1,FIN+3.4,F+.3]).filter(c=>t>=c&&t<c+2.4).pop();conf.forEach((c,i)=>{const u=cT==null?-1:t-cT-rnd(i)*.35;c.visible=u>0;if(u>0){const s=i%2?1:-1,zc_=t<FIN+3.4&&t>FIN?zAt(FIN+2.6):z;c.position.set(s*(4.6-Math.min(u*3.2,2.2)*(rnd(i+3)*1.9))+Math.sin(u*3+i)*.4,Math.max(.05,5+rnd(i+1)*9-u*(1.9+rnd(i+6)*1.4)+Math.min(u,1)*3),zc_-2.6+rnd(i+2)*7);c.rotation.set(u*5+i,u*4,i);if(c.position.y<.06)c.rotation.set(1.57,0,i)}});
 pol.forEach((p,i)=>{const T_=.5,u=((t+i/12*T_)%T_)/T_,tt=t-u*T_;p.visible=run>.5&&!hielo&&salto(tt)<.05&&tt>T0&&Math.abs(zAt(tt)-z)<20;p.position.set(lane(tt)+(i%2?.35:-.35),.18+u*.55,zAt(tt)+.35);p.scale.setScalar(.35+u*1.1);p.material.opacity=.36*(1-u);p.material.color.set(['#ffd9a8','#ffffff','#fff0f8','#e8f8ff','#ffe8ff','#ffd9a8'][w])});
 // cámara
 const s_=dentro('S',t),c_=P.C.find(([n,a,b])=>t>=a&&t<b),bx=x*.55;let sh=t<3.4?.05:0,cp,cq,f=54;
 if(s_||c_){const k=s_?(t-s_.t)/s_.d:(t-c_[1])/(c_[2]-c_[1]);cp=[mix(2.4,-2.4,k),1.2+(s_?.5*Math.sin(k*3):0),z-5.4];cq=[0,1.9,z+4];f=52;sh=.05}
 else{const a=Math.PI*(1-fk),intro=t<T0+1,ox=0,rf=intro?mix(5.4,4.3,sm(0,2.4,t)):t>F?mix(6.2,5.6,sm(F,F+3,t)):5.3,r=mix(6.6,rf,fk);cp=[Math.sin(a)*r*(intro?-1:1)+ox+bx*(1-fk),mix(5.3+y*.1,intro?1.25:1.6,fk),z-Math.cos(a)*r];cq=[ox*1.1+bx*.9*(1-fk),mix(1.55+y*.12,intro?2.0:t>F?2.5:R0?1.75:2.6,fk),z+mix(-7,intro?3:1,fk)];f=mix(54,50,fk)}
 for(const e of EV)if((e.k=='L'||e.k=='R')&&Math.abs(e.t-t)<.3)sh=Math.max(sh,.05*cl(1-Math.abs(t-e.t)/.3));
 v.set(...cp);v.x+=sh*Math.sin(t*61);v.y+=sh*Math.cos(t*53)+(hielo?0:run*.03*Math.sin(ph));cam.position.copy(v);cam.fov=fk>.5?66:80;cam.updateProjectionMatrix();cam.lookAt(q.set(cq[0],cq[1]+(intro_(t)?1.6:s_||c_?1.0:.55),cq[2]));
 // ambiente
 const A=AMB[w];sky.material.map=CI[w];sky.position.set(0,-30,z);S.fog.color.set(NIEBLA[w]);S.fog.near=fr&&(V0||VF)?60:w==3?22:42;S.fog.far=fr&&(V0||VF)?260:w==3?92:w==4?170:135;sun.color.set(A[0]);sun.intensity=A[1];hemi.color.set(A[2]);hemi.groundColor.set(A[3]);hemi.intensity=A[4];
 sun.position.set(-8,16,z+(fr?-9:7));sun.target.position.set(0,0,z-(fr?-3:9));
 R.render(S,cam);cx.drawImage(R.domElement,0,0);
 let fz=0;for(const [c,k] of cortes)if(Math.abs(t-c)<.3)fz=Math.max(fz,k==1?cl(1-Math.abs(t-c)/.22):t>=c?.5*cl(1-(t-c)/.1):0);if(fz>0){cx.fillStyle=`rgba(255,255,255,${fz})`;cx.fillRect(0,0,W,H)}
 return cv.toDataURL('image/jpeg',.93)}


const intro_=t=>false;var sinPeces=true;export const CD=Q.DUR;
// ---------- posturas: brazos [izq,der], piernas [izq,der], giro, agachado ----------
const PO={estrella:{b:[2.25,2.25],l:[.62,.62],y:-.06},avion:{b:[1.57,1.57],l:[0,0]},coja:{b:[2.85,2.85],l:[0,1.5],r:.1},bolita:{b:[.5,.5],l:[.2,.2],q:1},lado:{b:[2.7,1.5],l:[0,.75],r:.62,x:.75},lado2:{b:[1.5,2.7],l:[.75,0],r:-.62,x:-.75},};
const NOMB={estrella:['¡ESTRELLA!','#ffd93b'],avion:['¡AVIÓN!','#7be0ff'],coja:['¡PATA COJA!','#ff8fd0'],bolita:['¡BOLITA!','#8dff7a'],lado:['¡INCLÍNATE!','#ffb04a'],lado2:['¡AL OTRO LADO!','#ffb04a']};
// el dinosaurio está de espaldas: su izquierda (i=0) queda a la derecha de la pantalla
function aplica(n,k){const p=PO[n],K=(a,b)=>mix(a,b,k);
 bra.forEach((b,i)=>{const s=i?1:-1;b.rotation.set(K(b.rotation.x,0),K(b.rotation.y,0),K(b.rotation.z,s*p.b[i]));b.scale.set(1+.3*k,1+(p.q?.1:.95)*k,1+.3*k)});
 pat.forEach((l,i)=>{const s=i?1:-1;l.rotation.set(K(l.rotation.x,0),0,s*p.l[i]*k);l.position.y=K(l.position.y,p.q?.42:.62);l.scale.set(1,K(l.scale.y,p.q?.62:p.l[i]?1.35:1),1)});
 cu.position.y=K(cu.position.y,p.q?-.1:0);cu.rotation.x=K(cu.rotation.x,0);if(p.q)cu.scale.set(1+.16*k,1-.42*k,1+.16*k);else cu.scale.set(K(cu.scale.x,1),K(cu.scale.y,1),K(cu.scale.z,1));cab.rotation.set(K(cab.rotation.x,0),K(cab.rotation.y,0),K(cab.rotation.z,0));
 D.rotation.x=K(D.rotation.x,0);D.rotation.y=K(D.rotation.y,Math.PI);D.rotation.z=K(D.rotation.z,-(p.r||0));D.position.x+=k*-(p.x||0);D.position.y+=k*(p.y||0)}
const cual=t=>{for(const [tm,n,av] of Q.M){const e=Math.min(1.15,av-.5);if(t>tm-e&&t<tm+.42){const u=t-tm+e;return{n,k:cl(pop(u/.24),0,1.15)*(1-sm(tm+.2,tm+.42,t)),h:u<.3?.45*Math.sin(Math.PI*u/.3):0}}}};
// ---------- siluetas y muros ----------
const PX=128,AW=9,AH=6.3,cvs=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c},S2=new T.Scene(),oc=new T.OrthographicCamera(-AW/2,AW/2,AH,0,.1,30);oc.position.set(0,0,7);S2.overrideMaterial=new T.MeshBasicMaterial({color:'#fff'});
const SIL={};{const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setSize(AW*PX,Math.round(AH*PX),false);R.setClearColor(0,0);S2.add(D);
 for(const n in PO){D.position.set(0,0,0);D.rotation.set(0,Math.PI,0);bra.forEach(b=>b.rotation.set(0,0,0));pat.forEach(l=>{l.rotation.set(0,0,0);l.position.y=.62;l.scale.y=1});cu.position.y=0;cu.rotation.set(0,0,0);cu.scale.set(1,1,1);cab.rotation.set(0,0,0);aplica(n,1);
  R.render(S2,oc);const c=cvs(AW*PX,Math.round(AH*PX)),x=c.getContext('2d');x.drawImage(R.domElement,0,0);const d=x.getImageData(0,0,c.width,c.height);for(let i=0;i<d.data.length;i+=4){const a=d.data[i]>90?255:0;d.data[i]=d.data[i+1]=d.data[i+2]=255;d.data[i+3]=a}x.putImageData(d,0,0);SIL[n]=c}
 R.setSize(W,H,false);R.toneMapping=tm;S.add(D)}
{const c=cvs(AW*PX,Math.round(AH*PX)),x=c.getContext('2d');x.fillStyle='#fff';x.beginPath();x.arc(c.width/2+200,c.height-52,54,Math.PI,0);x.rect(c.width/2+146,c.height-53,108,70);x.fill();SIL.raton=c}
const gorda=(c,r,col)=>{const o=cvs(c.width,c.height),x=o.getContext('2d');for(let i=0;i<40;i++){const a=i/40*6.283;x.drawImage(c,Math.cos(a)*r,Math.sin(a)*r)}for(let i=0;i<20;i++){const a=i/20*6.283;x.drawImage(c,Math.cos(a)*r*.5,Math.sin(a)*r*.5)}x.drawImage(c,0,0);x.globalCompositeOperation='source-in';x.fillStyle=col;x.fillRect(0,0,o.width,o.height);return o};
const LAD=[['#8a4a6e','#a05a80','#74405e'],['#5a9ae8','#74b0f4','#4a86d4'],['#ff7ab8','#ff94c8','#f0609f'],['#e8a05a','#f4b470','#d48c48'],['#6a4ae0','#8264f0','#563ac4']];
const muros=[...Q.M.map(([t,n])=>({t,n,z:zAt(t)})),{t:Q.raton,n:'raton',z:zAt(31.5)-3.1}].map(m=>{const w=m.w=mundo(m.t),g=m.g=new T.Group();g.position.z=m.z;S.add(g);const fu=m.n=='raton'?0:19,hueco=fu?gorda(SIL[m.n],fu,'#000'):SIL.raton,aro=gorda(SIL[m.n],fu+15,'#fff');
 const tex=(front)=>{const c=cvs(AW*PX,Math.round(AH*PX)),x=c.getContext('2d'),C=LAD[w];if(front){x.fillStyle='rgba(20,8,40,1)';x.fillRect(0,0,c.width,c.height);const h=66,b=132;for(let j=0;j*h<c.height;j++)for(let i=-1;i*b<c.width+b;i++){x.fillStyle=C[Math.floor(rnd(i*3+j*17)*3)];x.beginPath();x.roundRect(i*b+(j%2?b/2:0)+3,j*h+3,b-6,h-6,10);x.fill();x.fillStyle='rgba(255,255,255,.16)';x.fillRect(i*b+(j%2?b/2:0)+10,j*h+7,b-24,7)}x.drawImage(aro,0,0)}else{x.fillStyle=C[2];x.fillRect(0,0,c.width,c.height);x.fillStyle='rgba(20,8,40,.35)';x.fillRect(0,0,c.width,c.height)}
  x.globalCompositeOperation='destination-out';x.drawImage(hueco,0,0);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t};
 const f=new T.MeshLambertMaterial({map:tex(1),alphaTest:.5,emissive:'#ffffff',emissiveMap:null,emissiveIntensity:.06}),d=new T.MeshLambertMaterial({map:tex(0),alphaTest:.5}),geo=new T.PlaneGeometry(AW,AH,1,1);for(let i=0;i<9;i++){const o=add(geo,i?d:f,[0,AH/2,.36-i*.075],g);o.castShadow=i==4}
 for(const s of[-1,1])add(box,M(LAD[w][1]),[s*(AW/2+.25),AH/2+.1,0],g,[.6,AH+.2,.9]);add(box,M(LAD[w][1]),[0,AH+.25,0],g,[AW+1.1,.5,.95]);return m});
// ---------- rótulos ----------
const cartel=(a,x,y,z,col,st,u,rot=0,fin=9)=>{const k=pop(u/.28)*(1-sm(fin-.18,fin,u));if(k<=0)return;cx.save();cx.translate(x,y);cx.scale(k,k);cx.rotate(rot);txt(a,0,0,z,{col,st});cx.restore()};
const ICO={};for(const n in PO){const c=SIL[n],x=c.getContext('2d'),d=x.getImageData(0,0,c.width,c.height).data;let a=1e4,b=0,e=1e4,f=0;for(let j=0;j<c.height;j+=2)for(let i=0;i<c.width;i+=2)if(d[(j*c.width+i)*4+3]){a=Math.min(a,i);b=Math.max(b,i);e=Math.min(e,j);f=Math.max(f,j)}ICO[n]=[a,e,b-a,f-e]}
const FEL=['¡BIEN!','¡GENIAL!','¡SÚPER!','¡TOMA!','¡BRAVO!','¡BIEN!','¡TOMA!','¡CRACK!'];
export function corto(t){t=Math.min(t,Q.DUR-.001);frame(t);
 if(t<2.35){cartel('¡PON LA POSTURA',540,250,116,'#fff','#2a1550',t+.4,0,2.75);cartel('O TE APLASTA!',540,405,150,'#ffd93b','#a01c10',t+.4,Math.sin(t*7)*.02,2.75)}
 Q.M.forEach(([tm,n,av],i)=>{const ini=i?tm-av:2.3-.02,u=t-Math.max(ini,i?ini:.0);const a=i?tm-av:tm-1.3;const uu=t-a,D_=tm-a;if(uu>0&&t<tm+.1){const q=cl(uu/D_),k=pop(uu/.25)*(1-sm(tm-.05,tm+.1,t))*(1+.04*Math.sin(uu*14)),c=NOMB[n];cx.save();cx.translate(540,395);cx.scale(k,k);cx.beginPath();cx.arc(0,0,190,0,7);cx.fillStyle='rgba(30,14,60,.62)';cx.fill();cx.lineWidth=26;cx.strokeStyle='rgba(255,255,255,.3)';cx.stroke();cx.beginPath();cx.arc(0,0,190,-Math.PI/2,-Math.PI/2+q*Math.PI*2);cx.strokeStyle=c[1];cx.stroke();const [x,y,w,h]=ICO[n],e=Math.min(250/w,270/h);cx.drawImage(SIL[n],x,y,w,h,-w*e/2,-h*e/2,w*e,h*e);cx.restore();cartel(c[0],540,690,n=='lado2'?128:160,c[1],'#2a1550',uu,0,D_+.1)}
  const v=t-tm-.08;if(v>0&&v<.62&&i!=5&&i!=6){cx.globalAlpha=1-sm(.4,.62,v);cartel(FEL[i],540,560-90*v,190,'#fff','#ff4f8b',v,-.04);cx.globalAlpha=1}});
 if(t>=MA[0]&&t<MA[1]+.1){const u=t-MA[0]-.1,f=MA[1]-MA[0]-.1;cartel('SI TU NOMBRE ES',540,235,112,'#fff','#0a4a78',u,0,f);cartel('¡MARÍA!',540,450,226,'#ffd93b','#a01c6a',u-.55,Math.sin(t*6)*.025,f);const k=pop((u-1.5)/.3)*(1-sm(f-.18,f,u));if(k>0){cx.save();cx.translate(540,1560);const e=k*(1+.03*Math.sin(t*9));cx.scale(e,e);cx.beginPath();cx.moveTo(-150,70);cx.lineTo(-215,185);cx.lineTo(-20,80);cx.fillStyle='#fff';cx.fill();rr(-400,-105,800,200,90,'#fff');rr(-384,-89,768,168,76,'#ff2f6e');txt('¡COMENTA!',0,-2,130);cx.restore()}}
 if(t>21.55&&t<22.75)cartel('¡MÁS RÁPIDO!',540,400,146,'#ffe04a','#3a1a90',t-21.6,Math.sin(t*20)*.02,1.1);
 if(t>28){cartel('¿Y POR ESTA?',540,290,150,'#ffd93b','#a01c10',t-28.05);cartel('¿CÓMO PASAS TÚ?',540,445,112,'#fff','#2a1550',t-29.6)}
 return cv.toDataURL('image/jpeg',.94)}
