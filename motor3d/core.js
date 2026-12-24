// Núcleo del motor 3D (Three.js + acabado de cine). Ver ../DIRECCION_3D.md
import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
export {T};
/** Textos del decorado según el idioma del vídeo: tx('LUNA','MOON') */
export const LG=new URLSearchParams(location.search).get('lang')||'es',tx=(es,en)=>LG=='en'?en:es;
export const W=1080,H=1920,FPS=30,TAU=Math.PI*2;
export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sm=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k;
export const back=x=>{x=cl(x)-1;return 1+2.7*x*x*x+1.7*x*x},out=x=>1-Math.pow(1-cl(x),3),lerp3=(a,b,k)=>a.map((v,i)=>mix(v,b[i],k));
let _s=7;export const seed=s=>{_s=s},R=()=>{_s=(_s*16807)%2147483647;return _s/2147483647};
export const n1=t=>Math.sin(t*1.7)+.6*Math.sin(t*2.9+1)+.35*Math.sin(t*5.3+2);
export const blink=t=>((t*.43)%1)<.05;
// ---------- renderer
export const rd=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});rd.setSize(W,H,false);
rd.shadowMap.enabled=true;rd.shadowMap.type=T.PCFSoftShadowMap;rd.toneMapping=T.NoToneMapping;rd.outputColorSpace=T.LinearSRGBColorSpace;
const rt=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType,samples:4}),b1=new T.WebGLRenderTarget(W/4,H/4,{type:T.HalfFloatType}),b2=b1.clone();
const qs=new T.Scene(),qc=new T.OrthographicCamera(-1,1,1,-1,0,1),qm=new T.Mesh(new T.PlaneGeometry(2,2));qs.add(qm);qm.frustumCulled=false;
const pass=(fs,u)=>new T.ShaderMaterial({uniforms:u,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 v;'+fs,depthTest:false,depthWrite:false});
const mBr=pass('uniform sampler2D a;void main(){vec3 c=min(texture2D(a,v).rgb,vec3(6.));float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.8,1.7,l),1.);}',{a:{value:rt.texture}});
const mBl=pass('uniform sampler2D a;uniform vec2 d;void main(){vec3 c=vec3(0.);float s=0.;for(int i=-8;i<=8;i++){float w=exp(-float(i*i)/26.);c+=texture2D(a,v+d*float(i)).rgb*w;s+=w;}gl_FragColor=vec4(c/s,1.);}',{a:{value:null},d:{value:new T.Vector2()}});
const mF=pass(`uniform sampler2D a,b;uniform float t,ex,vig,fl,sat;uniform vec3 tint;
float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.54);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 q=v-.5;float r=dot(q,q);vec2 ca=q*r*.01;
vec3 c=vec3(texture2D(a,v+ca).r,texture2D(a,v).g,texture2D(a,v-ca).b);
c+=texture2D(b,v).rgb*.7;c*=ex*tint;c*=1.-vig*smoothstep(.06,.42,r);c+=fl*vec3(1.,.97,.9);
c=aces(c);c=pow(c,vec3(1./2.2));float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,sat);
c=mix(c,c*vec3(.94,1.,1.08),1.-smoothstep(0.,.5,l));
c+=(h(v*vec2(1080.,1920.)+t*61.)-.5)*.022;gl_FragColor=vec4(c,1.);}`,{a:{value:rt.texture},b:{value:b1.texture},t:{value:0},ex:{value:1},vig:{value:.7},fl:{value:0},sat:{value:1},tint:{value:new T.Vector3(1,1,1)}});
export const cam=new T.PerspectiveCamera(50,W/H,.05,160);
export function draw(sc,t){const u=[rt,b1];rd.setRenderTarget(rt);rd.render(sc,cam);qm.material=mBr;rd.setRenderTarget(b1);rd.render(qs,qc);
  for(const s of[1,2.6]){qm.material=mBl;mBl.uniforms.a.value=b1.texture;mBl.uniforms.d.value.set(s*4/W,0);rd.setRenderTarget(b2);rd.render(qs,qc);mBl.uniforms.a.value=b2.texture;mBl.uniforms.d.value.set(0,s*4/H);rd.setRenderTarget(b1);rd.render(qs,qc)}
  mF.uniforms.t.value=t%7;qm.material=mF;rd.setRenderTarget(null);rd.render(qs,qc)}
/** Acabado del plano: ex exposición, vig viñeta, fl destello blanco 0-1, tint [r,g,b], sat saturación (0 = blanco y negro). */
export const post=({ex=1,vig=.7,fl=0,tint=[1,1,1],sat=1}={})=>{const u=mF.uniforms;u.ex.value=ex;u.vig.value=vig;u.fl.value=fl;u.sat.value=sat;u.tint.value.set(...tint)};
/** Cámara en p mirando a q con fov f. amp = pulso de cámara en mano (0 = trípode). */
export const look=(p,q,f=46,t=0,amp=1)=>{cam.fov=f;cam.position.set(p[0]+.012*amp*n1(t*.8),p[1]+.012*amp*n1(t*.9+4),p[2]);cam.lookAt(q[0]+.008*amp*n1(t*.7+9),q[1]+.008*amp*n1(t*.75+2),q[2]);cam.rotation.z+=.0035*amp*n1(t*.6+3);cam.updateProjectionMatrix();cam.updateMatrixWorld()};
/** Movimiento de cámara: de A={p,q,f} a B={p,q,f}, k 0-1. */
export const move=(A,B,k,t,amp=1)=>look(lerp3(A.p,B.p,k),lerp3(A.q,B.q,k),mix(A.f??46,B.f??A.f??46,k),t,amp);
// ---------- reflejos de estudio para pintura y cromados
export const env=(()=>{const s=new T.Scene();s.background=new T.Color(0x0b0f16);const q=(c,i,w,h,p)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i),side:T.DoubleSide}));m.position.set(...p);m.lookAt(0,0,0);s.add(m)};
 q(0xfff0d8,7,9,1.6,[0,6,3]);q(0xcfe2ff,5,9,1.2,[0,6,-4]);q(0xffd9a8,3.2,1.2,5,[8,2,3]);q(0x9fc4ff,3.2,1.2,5,[-8,2,2]);q(0x9fc4ff,1.6,8,1,[0,1.4,-9]);q(0xffe2b8,1.6,8,1,[0,1.2,9]);const f=new T.Mesh(new T.CircleGeometry(12,24),new T.MeshBasicMaterial({color:0x1a1613}));f.rotation.x=-Math.PI/2;f.position.y=-2;s.add(f);
 const g=new T.PMREMGenerator(rd),r=g.fromScene(s,.03);return r.texture})();
// ---------- texturas y materiales
export const cv=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f&&f(c.getContext('2d'),w,h);return c};
export const tex=(w,h,f,o={})=>{const t=new T.CanvasTexture(cv(w,h,f));t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;if(o.rep){t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(...o.rep)}return t};
export const speck=(c,w,h,n,a,s=2)=>{for(let i=0;i<n;i++){c.fillStyle=R()<.5?`rgba(0,0,0,${a*R()})`:`rgba(255,240,215,${a*.6*R()})`;c.fillRect(R()*w,R()*h,s+R()*s*3,s+R()*s)}};
export const mat=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:.85,...o});
export const glossy=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:.28,metalness:.1,envMap:env,envMapIntensity:.9,...o});
export const chrome=(o={})=>new T.MeshStandardMaterial({color:0xe6ebf0,metalness:1,roughness:.12,envMap:env,envMapIntensity:1.25,...o});
export const M=(g,m,p=[0,0,0],par,o={})=>{const x=new T.Mesh(g,m);x.position.set(...p);if(o.r)x.rotation.set(...o.r);if(o.s)x.scale.set(...o.s);x.castShadow=o.cast!==false;x.receiveShadow=o.recv!==false;par&&par.add(x);return x};
export const box=(w,h,d,r=.02)=>new RoundedBoxGeometry(w,h,d,3,Math.min(r,w/2.1,h/2.1,d/2.1));
export const planks=(base,n=6,rep)=>tex(1024,1024,(c,w,h)=>{seed(11);for(let i=0;i<n;i++){const y=i*h/n;c.fillStyle=base[i%base.length];c.fillRect(0,y,w,h/n);for(let k=0;k<46;k++){c.strokeStyle=`rgba(20,8,4,${.05+R()*.16})`;c.lineWidth=1+R()*3;c.beginPath();let yy=y+R()*h/n;c.moveTo(0,yy);for(let x=0;x<=w;x+=128)c.lineTo(x,yy+=(R()-.5)*7);c.stroke()}
  c.fillStyle='rgba(8,4,4,.85)';c.fillRect(0,y,w,6);c.fillStyle='rgba(255,220,170,.13)';c.fillRect(0,y+6,w,4);const jx=R()*w;c.fillStyle='rgba(8,4,4,.8)';c.fillRect(jx,y,6,h/n)}},{rep});
export const bricks=(base,rep,mortar='#12151c')=>tex(1024,1024,(c,w,h)=>{seed(21);c.fillStyle=mortar;c.fillRect(0,0,w,h);const q=new T.Color(base),bh=64;for(let r=0;r<16;r++)for(let k=-1;k<9;k++){const x=k*128+(r%2)*64,v=.78+R()*.42;c.fillStyle=`rgb(${q.r**(1/2.2)*255*v|0},${q.g**(1/2.2)*255*v|0},${q.b**(1/2.2)*255*v|0})`;c.beginPath();c.roundRect(x+3,r*bh+3,122,bh-6,7);c.fill();c.fillStyle='rgba(255,255,255,.07)';c.fillRect(x+8,r*bh+5,112,5)}speck(c,w,h,9000,.16,2)},{rep});
const rad=(st)=>tex(128,128,c=>{const g=c.createRadialGradient(64,64,1,64,64,63);st.forEach(([o,k])=>g.addColorStop(o,k));c.fillStyle=g;c.fillRect(0,0,128,128)});
export const blobT=rad([[0,'rgba(0,0,0,.85)'],[.5,'rgba(0,0,0,.5)'],[1,'rgba(0,0,0,0)']]),glowT=rad([[0,'rgba(255,255,255,1)'],[.3,'rgba(255,255,255,.35)'],[1,'rgba(255,255,255,0)']]);
/** Sombra de contacto (ponla bajo todo lo que toque el suelo). */
export const blob=(w,d,p,par,o=.8)=>{const m=M(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:blobT,transparent:true,opacity:o,depthWrite:false}),p,par,{r:[-Math.PI/2,0,0],cast:false,recv:false});m.renderOrder=1;return m};
export const spr=(map,col,s,p,par,o=1,add=true)=>{const x=new T.Sprite(new T.SpriteMaterial({map,color:col,transparent:true,opacity:o,depthWrite:false,blending:add?T.AdditiveBlending:T.NormalBlending}));x.scale.set(s,s,1);x.position.set(...p);par.add(x);return x};
export const spot=(par,col,I,p,q,ang=.6,pen=.6,sh=1024)=>{const l=new T.SpotLight(col,I,0,ang,pen,2);l.position.set(...p);l.target.position.set(...q);par.add(l,l.target);if(sh){l.castShadow=true;l.shadow.mapSize.set(sh,sh);l.shadow.bias=-.0006;l.shadow.normalBias=.02;l.shadow.radius=4;l.shadow.camera.near=.3;l.shadow.camera.far=30}return l};
export const pt=(par,col,I,p)=>{const l=new T.PointLight(col,I,0,2);l.position.set(...p);par.add(l);return l};
export const dust=(par,n,b,col,s)=>{seed(5);const a=new Float32Array(n*3);for(let i=0;i<n;i++){a[i*3]=(R()-.5)*b[0];a[i*3+1]=R()*b[1];a[i*3+2]=(R()-.5)*b[2]}const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(a,3));const p=new T.Points(g,new T.PointsMaterial({map:glowT,color:col,size:s,transparent:true,opacity:.5,depthWrite:false,blending:T.AdditiveBlending}));par.add(p);return p};
/** Haz de luz volumétrico (plano aditivo). col = 'r,g,b' */
export const beam=(par,p,w,h,rot,o,col='255,214,150')=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:tex(128,256,(c,a,b)=>{const g=c.createLinearGradient(0,0,0,b);g.addColorStop(0,`rgba(${col},0)`);g.addColorStop(.12,`rgba(${col},.85)`);g.addColorStop(1,`rgba(${col},0)`);c.fillStyle=g;c.fillRect(0,0,a,b);c.globalCompositeOperation='destination-in';const k=c.createLinearGradient(0,0,a,0);k.addColorStop(0,'rgba(0,0,0,0)');k.addColorStop(.5,'#000');k.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=k;c.fillRect(0,0,a,b)}),transparent:true,opacity:o,depthWrite:false,blending:T.AdditiveBlending,side:T.DoubleSide}));m.position.set(...p);m.rotation.set(...rot);par.add(m);return m};
/** Humo / polvo: n nubes; .set(i=>[x,y,z,tamaño,opacidad]|null) */
export class Puffs{constructor(par,n,col=0x555560,add=false){this.s=[];for(let i=0;i<n;i++)this.s.push(spr(glowT,col,1,[0,0,0],par,0,add))}
  set(f){this.s.forEach((s,i)=>{const r=f(i);s.visible=!!r;if(r){s.position.set(r[0],r[1],r[2]);s.scale.setScalar(Math.max(.001,r[3]));s.material.opacity=r[4]}})} hide(){this.set(()=>null)}}
/** Cartel plano con textura propia (papeles, pantallas, rótulos). fn(ctx,w,h) */
export const card=(par,w,h,px,fn,o={})=>{const t=tex(px,Math.round(px*h/w),fn);const m=M(new T.PlaneGeometry(w,h),o.glow?new T.MeshBasicMaterial({map:t,transparent:true,color:new T.Color(o.glow,o.glow,o.glow),side:T.DoubleSide}):new T.MeshStandardMaterial({map:t,transparent:!!o.alpha,alphaTest:o.alpha?.1:0,roughness:.9,side:T.DoubleSide,emissive:0xffffff,emissiveMap:t,emissiveIntensity:o.em??.12}),o.p||[0,0,0],par,{r:o.r});return m};
// ---------- personaje 2D recortado dentro de la escena 3D
export class Cut{constructor(par,w,h,foot,u,res,fn,em=.16,gl=false){this.w=w;this.h=h;this.res=res;this.fn=fn;this.g=new T.Group();par.add(this.g);
  const mk=()=>{const c=cv(w*res,h*res);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=4;return[c,t]};
  [this.c,this.t]=mk();const geo=new T.PlaneGeometry(w*u,h*u);geo.translate(0,(foot-h/2)*u,0);
  this.m=new T.Mesh(geo,new T.MeshStandardMaterial({map:this.t,emissiveMap:this.t,emissive:0xffffff,emissiveIntensity:em,transparent:true,alphaTest:.35,roughness:1,side:T.DoubleSide}));this.m.castShadow=true;this.g.add(this.m);this.m.renderOrder=3;
  this.sh=blob(w*u*.62,.42,[0,.012,.02],this.g,.75);
  if(gl){[this.c2,this.t2]=mk();this.m2=new T.Mesh(geo,new T.MeshBasicMaterial({map:this.t2,transparent:true,depthWrite:false,blending:T.AdditiveBlending,color:new T.Color(1.25,1.05,.8)}));this.m2.position.z=.004;this.m2.renderOrder=4;this.g.add(this.m2)}this.hide()}
  pose(o){const k=JSON.stringify(o);if(k===this.k)return this;this.k=k;const d=(c,g)=>{const x=c.getContext('2d');x.setTransform(1,0,0,1,0,0);x.clearRect(0,0,c.width,c.height);x.scale(this.res,this.res);this.fn(x,o,g)};d(this.c,false);this.t.needsUpdate=true;if(this.c2){d(this.c2,true);this.t2.needsUpdate=true}return this}
  at(x,y,z,s=1,flip=1,ry=0){this.g.visible=true;this.g.position.set(x,y,z);this.g.scale.set(s*flip,s,s);this.g.rotation.y=ry;return this}
  hide(){this.g.visible=false;return this}}
// ---------- textos sobre el vídeo
export const o2=cv(W,H),g2=o2.getContext('2d');
const INK='#120c16',AMB='#ffc845',CRE='#fff6e4';
export function label(txt,x,y,size=84,o={}){const p=o.k===undefined?1:back(o.k);if(p<=0.01)return;g2.save();g2.globalAlpha=o.a??1;g2.translate(x,y);g2.scale(p,p);g2.rotate(o.rot||0);g2.textAlign='center';g2.textBaseline='alphabetic';g2.lineJoin='round';g2.font=`${size}px ${o.font||'Lilita'}`;
  const max=o.max||900;const w=g2.measureText(txt).width;if(w>max)g2.scale(max/w,max/w);if(o.bg){const ww=Math.min(w,w);g2.fillStyle=INK;g2.beginPath();g2.roundRect(-ww/2-34,-size*.92,ww+68,size*1.28,18);g2.fill();g2.fillStyle=o.bg;g2.beginPath();g2.roundRect(-ww/2-26,-size*.92+8,ww+52,size*1.28-16,12);g2.fill()}else{g2.strokeStyle=INK;g2.lineWidth=size*.24;g2.strokeText(txt,0,size*.05)}
  g2.fillStyle=o.col||(o.bg?CRE:AMB);g2.fillText(txt,0,0);g2.restore()}
let CAPS=[];
export function buildCaps(tm,hl=[],off={}){CAPS=[];let wi=0;const key=s=>s.toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');const H_=new Set(hl.map(key));
  tm.phrases.forEach(([a,b,txt],i)=>{const toks=txt.split(/\s+/),ws=toks.map((s,j)=>({s,t:tm.words[wi+j][1],hl:H_.has(key(s))||/^[^\p{L}]*\p{Lu}{2,}/u.test(s)}));wi+=toks.length;const nxt=tm.phrases[i+1]?tm.phrases[i+1][0]:tm.duration;if(off[i]===false)return;
    g2.font='80px Lilita';let g=[],len=0;const groups=[];for(const w of ws){const l=g2.measureText(w.s+' ').width;if(g.length&&len+l>1500){groups.push(g);g=[];len=0}g.push(w);len+=l;if(/[.:!?…]$/.test(w.s)&&len>500){groups.push(g);g=[];len=0}}if(g.length)groups.push(g);
    groups.forEach((g,j)=>CAPS.push({a:g[0].t-.05,b:groups[j+1]?groups[j+1][0].t-.05:Math.min(nxt-.03,b+.55),ws:g,y:typeof off[i]=='number'?off[i]:undefined}))})}
export function captions(t,y=1500){g2.textBaseline='alphabetic';g2.lineJoin='round';for(const c of CAPS)if(t>=c.a&&t<c.b){g2.font='80px Lilita';const sp=g2.measureText(' ').width,L=[[]];let w=0;const tot=c.ws.reduce((n,k)=>n+g2.measureText(k.s).width+sp,0),lim=tot<=860?860:Math.min(860,Math.max(tot*.56,500));for(const k of c.ws){const m=g2.measureText(k.s).width;if(w+m>lim&&L.at(-1).length){L.push([]);w=0}L.at(-1).push({...k,w:m});w+=m+sp}
   const Y=(c.y??y)-(L.length-1)*92;L.forEach((l,i)=>{let x=W/2-(l.reduce((q,k)=>q+k.w,0)+sp*(l.length-1))/2;for(const k of l){if(t>=k.t-.05){const p=back((t-k.t+.05)/.15);g2.save();g2.translate(x+k.w/2,Y+i*92);g2.scale(p,p);g2.textAlign='center';g2.strokeStyle=INK;g2.lineWidth=20;g2.strokeText(k.s,0,4);g2.fillStyle=k.hl?AMB:CRE;g2.fillText(k.s,0,0);g2.restore()}x+=k.w+sp}})}}
/** Cabecera fija de la serie: título a la izquierda y chapas (día, dinero...). */
export function hud(title,chips=[]){g2.textBaseline='middle';g2.save();g2.translate(W/2,215);g2.font='46px Rye';const tw=g2.measureText(title).width;g2.font='38px Lilita';const cw=chips.map(c=>g2.measureText(c).width+40);const tot=tw+44+cw.reduce((a,b)=>a+b+12,0);let x=-tot/2;const pill=(w,bg)=>{g2.fillStyle=INK;g2.beginPath();g2.roundRect(x,-36,w,72,18);g2.fill();g2.fillStyle=bg;g2.beginPath();g2.roundRect(x+5,-31,w-10,62,13);g2.fill()};
  g2.textAlign='center';pill(tw+44,'#7d1f2b');g2.font='46px Rye';g2.fillStyle='#f4e3b6';g2.fillText(title,x+(tw+44)/2,3);x+=tw+44+12;g2.font='38px Lilita';chips.forEach((c,i)=>{pill(cw[i],i==chips.length-1?'#1f6b4a':'#22344a');g2.fillStyle=CRE;g2.fillText(c,x+cw[i]/2,2);x+=cw[i]+12});g2.restore()}
/** Tarjeta de voto A / B (letra, palabra). side -1 izquierda, 1 derecha; k 0-1 aparición. */
export function voteCard(letter,word,side,y,k,o={}){const p=back(k);if(k<=0)return;const col=letter=='A'?'#e08a1e':'#2f7fd6';g2.save();g2.translate(W/2+side*262,y);g2.scale(p*(o.s||1),p*(o.s||1));g2.rotate(side*.02);g2.fillStyle=INK;g2.beginPath();g2.roundRect(-245,-78,490,156,30);g2.fill();g2.fillStyle=col;g2.beginPath();g2.roundRect(-234,-67,468,134,22);g2.fill();g2.fillStyle=CRE;g2.beginPath();g2.arc(-172,0,46,0,TAU);g2.fill();g2.fillStyle=col;g2.font='64px Lilita';g2.textAlign='center';g2.textBaseline='middle';g2.fillText(letter,-172,4);g2.fillStyle=CRE;let f=70;do{g2.font=`${--f}px Lilita`}while(g2.measureText(word).width>300);g2.fillText(word,50,4);g2.restore()}
