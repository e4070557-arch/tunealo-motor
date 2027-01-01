// Leo, el presentador: busto de animación esculpido por código. crear() devuelve {scene,cam,mueve(estado)}.
import * as T from 'three';
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k,sm=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
let sem=7;const rnd=()=>{sem=(sem*16807)%2147483647;return sem/2147483647},az=(a,b)=>a+rnd()*(b-a);
const PIEL=new T.Color('#e2a27b'),PELO=new T.Color('#2b1911'),PELO2=new T.Color('#7d4a2a');
// ---------- forma de la cabeza: radio según la dirección (giro, altura) ----------
const G=(a,p,a0,p0,sa,sp,k)=>{let q=0;for(const s of a0?[-1,1]:[1])q+=k*Math.exp(-(((a-s*a0)/sa)**2)-(((p-p0)/sp)**2));return q};
const radio=(a,p)=>{const x=Math.sin(a)*Math.cos(p),y=Math.sin(p),z=Math.cos(a)*Math.cos(p);let r=1/Math.sqrt((x/.8)**2+(y/1.04)**2+(z/.88)**2);
 return r+G(a,p,0,.1,.085,.2,.085)+G(a,p,0,-.1,.125,.095,.25)+G(a,p,.14,-.13,.07,.06,.085)-G(a,p,0,-.235,.2,.05,.035)+G(a,p,.3,.36,.2,.075,.055)-G(a,p,.35,.13,.2,.16,.1)+G(a,p,.56,-.14,.22,.18,.07)+G(a,p,0,-.4,.34,.15,.05)+G(a,p,0,-.8,.24,.13,.1)-G(a,p,0,-.6,.25,.05,.03)+G(a,p,0,.62,.6,.2,.02)};
const punto=(a,p,o=0)=>{const r=radio(a,p)+o,x=Math.sin(a)*Math.cos(p)*r,y=Math.sin(p)*r,z=Math.cos(a)*Math.cos(p)*r;return new T.Vector3(x*(1-.2*sm(-.15,-1,y)),y,z)};
const jaw=(a,p)=>sm(-.44,-.62,p)*(1-.75*sm(.7,1.7,Math.abs(a)));
const pelada=(a,p)=>{const q=Math.abs(a);return p>mix(.62,.5,sm(0,.5,q))-sm(.75,1.15,q)*.62-sm(1.7,2.3,q)*.6};
// ---------- mechones: tubos que se afinan ----------
class Pelos{constructor(){this.p=[];this.n=[];this.c=[];this.i=[]}
 mecha(P,r0,r1,c0,c1,L=5){const b=this.p.length/3,N=P.length,v=new T.Vector3(),u=new T.Vector3(),w=new T.Vector3(),t=new T.Vector3(),c=new T.Color();let ref=new T.Vector3(.3,.2,1).normalize();
  for(let i=0;i<N;i++){t.subVectors(P[Math.min(N-1,i+1)],P[Math.max(0,i-1)]).normalize();u.crossVectors(t,ref);if(u.lengthSq()<1e-4)u.set(1,0,0);u.normalize();w.crossVectors(u,t);ref=w.clone();const k=i/(N-1),r=mix(r0,r1,k)*(i==0?.8:1);c.copy(c0).lerp(c1,k);
   for(let j=0;j<L;j++){const a=j/L*6.2832;v.copy(u).multiplyScalar(Math.cos(a)).addScaledVector(w,Math.sin(a));this.n.push(v.x,v.y,v.z);v.multiplyScalar(r).add(P[i]);this.p.push(v.x,v.y,v.z);const s=.82+.18*Math.sin(a);this.c.push(c.r*s,c.g*s,c.b*s);if(i<N-1){const A=b+i*L+j,B=b+i*L+(j+1)%L;this.i.push(A,A+L,B,B,A+L,B+L)}}}}
 malla(mat){const g=new T.BufferGeometry();for(const[k,a]of[['position',this.p],['normal',this.n],['color',this.c]])g.setAttribute(k,new T.Float32BufferAttribute(a,3));g.setIndex(this.i);return new T.Mesh(g,mat)}}
export default function crear(ligero){
 const LD=ligero?4:5;
 const S=new T.Scene(),cam=new T.PerspectiveCamera(26,1,.1,40);cam.position.set(0,-.02,7.6);cam.lookAt(0,-.06,0);
 const luz=(c,i,...p)=>{const l=new T.DirectionalLight(c,i);l.position.set(...p);S.add(l)};S.add(new T.HemisphereLight('#fff1e2','#5a3a6a',1.15));luz('#fff0d8',2.5,-3,3.4,5);luz('#8fb4ff',1.2,4.5,.6,2.5);luz('#ff9a5a',3.2,3.6,2.4,-3.6);luz('#b08cff',1.5,-4,1.5,-4.4);
 const M=(o)=>new T.MeshStandardMaterial({roughness:.6,...o}),add=(g,m,p=[0,0,0],par=S,s=[1,1,1],r=[0,0,0])=>{const o=new T.Mesh(g,m);o.position.set(...p);o.scale.set(...s);o.rotation.set(...r);par.add(o);return o};
 // fondo de estudio: degradado con focos desenfocados
 {const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d',{willReadFrequently:true}),g=x.createRadialGradient(256,210,40,256,256,400);g.addColorStop(0,'#3f8f8a');g.addColorStop(.5,'#1f4a5c');g.addColorStop(1,'#131a33');x.fillStyle=g;x.fillRect(0,0,512,512);for(let i=0;i<26;i++){const X=rnd()*512,Y=rnd()*400,r=az(12,42),h=x.createRadialGradient(X,Y,r*.2,X,Y,r),q=['255,190,90','120,230,210','255,120,150'][i%3];h.addColorStop(0,`rgba(${q},.34)`);h.addColorStop(.8,`rgba(${q},.24)`);h.addColorStop(1,`rgba(${q},0)`);x.fillStyle=h;x.fillRect(X-r,Y-r,2*r,2*r)}const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.generateMipmaps=false;t.minFilter=T.LinearFilter;S.background=t}
 const torso=new T.Group(),cab=new T.Group();S.add(torso,cab);
 // ---------- cabeza ----------
 {const W=ligero?100:124,H=ligero?84:104,p=[],c=[],mo=[],ix=[],q=new T.Color(),rojo=new T.Color('#e0705a'),osc=new T.Color('#b06a4e'),som=new T.Color('#8a5644');
  for(let j=0;j<=H;j++)for(let i=0;i<=W;i++){const a=(i/W*2-1)*Math.PI,b=(j/H-.5)*Math.PI*.998,v=punto(a,b);p.push(v.x,v.y,v.z);const J=jaw(a,b);mo.push(0,-.2*J,-.05*J);
   q.copy(PIEL);q.lerp(rojo,.42*cl(G(a,b,.55,-.13,.2,.13,1))+.36*cl(G(a,b,0,-.1,.14,.09,1)));q.lerp(osc,.5*cl(G(a,b,.35,.15,.19,.13,1))+.55*cl(G(a,b,.13,-.19,.06,.035,1))+.35*cl(G(a,b,0,-.235,.12,.04,1))+.45*sm(-.95,-1.3,b));
   q.lerp(som,.45*cl(G(a,b,0,-.27,.27,.07,1))+.62*cl(G(a,b,0,-.82,.34,.2,1)));if(pelada(a,b))q.copy(PELO).multiplyScalar(.8);else q.lerp(som,.35*sm(.12,0,Math.abs(b-(mix(.62,.5,sm(0,.5,Math.abs(a)))-sm(.75,1.15,Math.abs(a))*.62))));
   const n=1+.035*(rnd()-.5);c.push(q.r*n,q.g*n,q.b*n);if(i<W&&j<H){const A=j*(W+1)+i;ix.push(A,A+1,A+W+1,A+1,A+W+2,A+W+1)}}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('color',new T.Float32BufferAttribute(c,3));g.setIndex(ix);g.computeVertexNormals();g.morphAttributes.position=[new T.Float32BufferAttribute(mo,3)];g.morphTargetsRelative=true;
  cab.cara=new T.Mesh(g,M({vertexColors:true,roughness:.52}));cab.add(cab.cara)}
 const piel=M({color:PIEL,roughness:.5}),parp=M({color:PIEL.clone().lerp(new T.Color('#b8745a'),.32),roughness:.5});
 for(const s of[-1,1]){const p=punto(s*.2,-.155,-.012);add(new T.SphereGeometry(1,14,10),M({color:'#6a2f26'}),[p.x*.62,p.y-.035,p.z+.055],cab,[.034,.019,.03],[0,0,s*.35])}
 // pecas
 for(let i=0;i<26;i++){const s=i%2?1:-1,v=punto(s*az(.25,.62),az(-.16,.0),.002);const o=add(new T.CircleGeometry(az(.007,.013),8),M({color:'#b8684a',transparent:true,opacity:.6}),[v.x,v.y,v.z],cab);o.lookAt(v.clone().multiplyScalar(3))}
 // ---------- ojos ----------
 const iris=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d',{willReadFrequently:true});let g=x.createRadialGradient(128,128,20,128,128,126);g.addColorStop(0,'#d8a24a');g.addColorStop(.45,'#7c9a4c');g.addColorStop(.85,'#3a6a4a');g.addColorStop(1,'#16301f');x.fillStyle=g;x.beginPath();x.arc(128,128,126,0,7);x.fill();for(let i=0;i<150;i++){const a=rnd()*6.283,r=az(60,116);x.strokeStyle=i%2?'rgba(255,232,150,.3)':'rgba(20,50,30,.35)';x.lineWidth=az(1,3);x.beginPath();x.moveTo(128+Math.cos(a)*48,128+Math.sin(a)*48);x.lineTo(128+Math.cos(a+.06)*r,128+Math.sin(a+.06)*r);x.stroke()}x.fillStyle='#0c0810';x.beginPath();x.arc(128,128,54,0,7);x.fill();const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.generateMipmaps=false;t.minFilter=T.LinearFilter;return t})();
 const RO=.235,ojos=[-1,1].map(s=>{const o=new T.Group();o.position.set(s*.292,.115,.56);cab.add(o);const b=new T.Group();o.add(b);add(new T.SphereGeometry(RO,28,20),M({color:'#fbf6f0',roughness:.25}),[0,0,0],b);
  const ir=new T.SphereGeometry(RO*1.012,24,10,0,6.2832,0,.56);{const u=ir.attributes.uv,q=ir.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,.5+q.getX(i)/(RO*1.012*Math.sin(.56))*.5,.5-q.getZ(i)/(RO*1.012*Math.sin(.56))*.5)}add(ir,M({map:iris,roughness:.15}),[0,0,0],b,[1,1,1],[1.5708,0,0]);
  const br=[[-.062,.075,.036],[.052,-.05,.016]].map(([x,y,r])=>add(new T.SphereGeometry(r,10,8),new T.MeshBasicMaterial({color:'#fff'}),[x,y,RO*.955],o,[1,1,.25]));
  const pp=(up)=>{const g=new T.Group();o.add(g);add(new T.SphereGeometry(RO*1.075,28,14,0,6.2832,0,1.5708),parp,[0,0,0],g,[1,up,1]);add(new T.TorusGeometry(RO*1.08,up>0?.0155:.007,6,30,Math.PI),M({color:up>0?'#1c100c':'#a8664c'}),[0,0,0],g,[1,1,1],[1.5708,0,0]);return g};
  return{o,b,br,su:pp(1),inf:pp(-1),s}});
 // ---------- pelo ----------
 const mPelo=M({vertexColors:true,roughness:.42,metalness:.05}),pl=new Pelos(),esp=(a,p)=>{const r=punto(a,p),n=r.clone().setY(r.y*.9).normalize();return[r,n]};
 const rizo=(a,p,l,R,v,ro,cae=.35)=>{const[r,n]=esp(a,p),e=n.clone().add(new T.Vector3(az(-.35,.35),az(-.2,.25)-cae,az(-.1,.35))).normalize(),u=new T.Vector3().crossVectors(e,new T.Vector3(.2,1,.3)).normalize(),w=new T.Vector3().crossVectors(e,u),f=rnd()*6.28,sg=rnd()<.5?-1:1,N=Math.round((ligero?6:8)*v)+4,P=[];for(let i=0;i<=N;i++){const k=i/N,A=f+sg*k*v*6.283,q=R*(.35+.65*Math.sin(Math.min(1,k*1.6)*1.57))*(1-.35*k);P.push(r.clone().addScaledVector(n,-.03).addScaledVector(e,l*k).addScaledVector(n,.07*Math.sin(k*3.14)).addScaledVector(u,Math.cos(A)*q).addScaledVector(w,Math.sin(A)*q))}
  const t=rnd();pl.mecha(P,ro,ro*.42,PELO.clone().lerp(PELO2,.1*t),PELO.clone().lerp(PELO2,.35+.55*t),LD)};
 let n=0;for(let i=0;i<4000&&n<(ligero?330:430);i++){const a=az(-2.6,2.6),p=Math.asin(az(-.35,1));if(!pelada(a,p-.03))continue;n++;const lado=sm(.9,1.35,Math.abs(a))*(1-sm(.55,.95,p));rizo(a,p,mix(az(.3,.48)+.12*sm(.7,1.3,p),az(.12,.19),lado),mix(az(.07,.105),.045,lado),mix(az(1.3,2.3),1.3,lado),mix(az(.036,.05),.03,lado),p<.95?.25:-.1)}
 for(const [a,p] of[[-.5,.6],[-.3,.66],[-.1,.69],[.12,.69],[.34,.65],[.55,.59],[-.02,.66],[.22,.67],[-.42,.63]])rizo(a,p,az(.24,.34),az(.06,.085),az(1.4,2),.038,.95);
 cab.add(pl.malla(mPelo));
 // cejas
 const cejas=[-1,1].map(s=>{const q=new Pelos();for(let i=0;i<95;i++){const k=rnd(),a=mix(.1,.62,k),p=.375+.075*Math.sin(k*2.5)-.06*k+az(-.032,.032)*(1-.55*k),P=[0,1,2,3].map(j=>punto(s*(a+j*.032),p+j*.012*(1-1.9*k),.018+.022*Math.sin(j/3*3.14)));q.mecha(P,.0125,.003,PELO,PELO.clone().lerp(PELO2,az(0,.5)),4)}const g=new T.Group();g.add(q.malla(mPelo));cab.add(g);return g});
 // bigote: nace bajo la nariz, sale hacia los lados y se riza en la punta
 const big=new T.Group();cab.add(big);{const q=new Pelos();for(const s of[-1,1])for(let i=0;i<(ligero?100:150);i++){const a0=az(.01,.24),p0=-.262+az(-.036,.03)*(1-a0),sub=az(.2,1),P=[];for(let j=0;j<=7;j++){const k=j/7,a=mix(a0,.47+.03*sub,1-(1-k)**1.3),cu=-.305-.05*Math.sin(cl(a/.33)*2.6)+.135*sm(.3,.5,a),p=mix(p0,cu+(p0+.262)*.9,sm(0,.35,k))+(cu-mix(p0,cu+(p0+.262)*.9,1))*sm(.3,1,k)*.93;P.push(punto(s*a,p,.022+.055*Math.sin(Math.min(1,k*1.15)*2.7+.3)))}q.mecha(P,.0145,.0025,PELO,PELO.clone().lerp(PELO2,az(.1,.75)),4)}big.add(q.malla(mPelo))}
 // perilla: mosca bajo el labio y mechón en punta en la barbilla
 const per=new T.Group();cab.add(per);{const q=new Pelos();for(let i=0;i<46;i++){const a=az(-.07,.07),p=-.6+az(-.03,.02);q.mecha([0,1,2,3].map(j=>punto(a*(1-.15*j),p-.045*j,.012+.02*Math.sin(j))),.0125,.003,PELO,PELO.clone().lerp(PELO2,.4),4)}
  for(let i=0;i<(ligero?210:330);i++){const t=rnd()*6.283,r=Math.sqrt(rnd()),a=.3*r*Math.cos(t),p=-.83+.15*r*Math.sin(t),b=punto(a,p,-.005),l=az(.2,.36)*(1-.35*r),P=[];for(let j=0;j<=6;j++){const k=j/6;P.push(new T.Vector3(mix(b.x,b.x*.28,k*k)+.018*Math.sin(k*7+i),b.y-l*k-.02*Math.sin(k*3),b.z+.1*Math.sin(k*2)*(1-.3*r)))}q.mecha(P,.0165,.0028,PELO,PELO.clone().lerp(PELO2,az(.1,.8)),4)}per.add(q.malla(mPelo))}
 // ---------- boca: labios, dientes y lengua que se recalculan en cada imagen ----------
 const NX=22,boca=(filas,mat,lado=T.DoubleSide)=>{const g=new T.BufferGeometry(),p=new Float32Array((NX+1)*filas*3),ix=[];for(let j=0;j<filas-1;j++)for(let i=0;i<NX;i++){const A=j*(NX+1)+i;ix.push(A,A+NX+1,A+1,A+1,A+NX+1,A+NX+2)}g.setAttribute('position',new T.BufferAttribute(p,3).setUsage(T.DynamicDrawUsage));g.setIndex(ix);mat.side=lado;const m=new T.Mesh(g,mat);m.frustumCulled=false;cab.add(m);return{g,p,filas}};
 const dentro=boca(4,new T.MeshBasicMaterial({color:'#43101a'})),lengua=boca(5,M({color:'#d8606a',roughness:.35})),dien=boca(3,M({color:'#fff8ee',roughness:.25})),dien2=boca(2,M({color:'#efe4d6',roughness:.3})),labS=boca(6,M({color:'#c66a58',roughness:.36})),labI=boca(6,M({color:'#d0705e',roughness:.32}));
 const pon=(m,f,normales=true)=>{let k=0;for(let j=0;j<m.filas;j++)for(let i=0;i<=NX;i++){const u=i/NX*2-1,[x,y,o]=f(u,j/(m.filas-1)),v=punto(x*1.32,-.44+y*1.12,o+.03);m.p[k++]=v.x;m.p[k++]=v.y;m.p[k++]=v.z}m.g.attributes.position.needsUpdate=true;if(normales)m.g.computeVertexNormals()};
 const ponBoca=(h,w,c)=>{const t=u=>Math.sqrt(Math.max(0,1-u*u)),yT=u=>c*(u*u-.35)+h*.16*t(u),yB=u=>c*(u*u-.35)-h*.95*t(u)**.62;
  pon(dentro,(u,v)=>[u*w,mix(yT(u),yB(u),v),.004],false);const q=u=>Math.min(.075,h*.5)*t(u)**.5;pon(dien,(u,v)=>[u*w*.9,yT(u)-q(u)*v,.011+.01*Math.sin(v*3.14)]);pon(dien2,(u,v)=>[u*w*.62,yB(u)+Math.max(0,h-.13)*.35*t(u)*v+.004,.009]);
  const L=Math.max(0,h-.05);pon(lengua,(u,v)=>[u*w*.66,yB(u*.66)+L*.62*t(u)*v,.008+.022*Math.sin(v*3.14)*t(u)]);
  const lab=(m,y,s,r)=>pon(m,(u,v)=>{const a=v*3.1416,g=r*(.25+.75*t(u));return[u*w*1.06,y(u)+s*(g*1.15*(.5-.5*Math.cos(a))*1.5-.006),-.03*v+g*1.25*Math.sin(a)]});lab(labS,yT,1,.03);lab(labI,yB,-1,.038)};
 // ---------- orejas, auriculares y micro ----------
 const neg=M({color:'#23252f',roughness:.35,metalness:.3}),crema=M({color:'#f4ead8',roughness:.5}),cobre=M({color:'#e08a4a',roughness:.28,metalness:.85});
 {const c=new T.CatmullRomCurve3([...Array(15)].map((_,i)=>{const a=mix(-.12,Math.PI+.12,i/14);return new T.Vector3(Math.cos(a)*.99,Math.sin(a)*1.3+.05,-.02)}));add(new T.TubeGeometry(c,48,.062,10),crema,[0,0,0],cab,[1,1,1.7]);add(new T.TubeGeometry(c,48,.028,8),cobre,[0,.046,0],cab,[1,1,1.5]);
  for(const s of[-1,1]){const g=new T.Group();g.position.set(s*.93,-.02,-.02);g.rotation.y=s*.12;cab.add(g);add(new T.TorusGeometry(.2,.095,14,32),neg,[0,0,0],g,[1,1.18,1],[0,1.5708,0]);add(new T.CylinderGeometry(.27,.25,.13,36),crema,[s*.1,0,0],g,[1.18,1,1],[0,0,1.5708]);add(new T.TorusGeometry(.235,.02,10,36),cobre,[s*.168,0,0],g,[1,1.18,1],[0,1.5708,0]);add(new T.CylinderGeometry(.13,.15,.05,28),neg,[s*.18,0,0],g,[1,1,1],[0,0,1.5708]);add(new T.SphereGeometry(.035,12,8),new T.MeshBasicMaterial({color:'#6affd0'}),[s*.205,0,0],g,[.5,1,1])}
  const k=new T.CatmullRomCurve3([[.98,-.16,.06],[.99,-.38,.34],[.8,-.58,.72],[.52,-.6,.96]].map(p=>new T.Vector3(...p)));add(new T.TubeGeometry(k,24,.02,8),neg,[0,0,0],cab);add(new T.SphereGeometry(.085,18,14),M({color:'#17181f',roughness:.95}),[.47,-.595,.99],cab,[1.15,.9,.9]);add(new T.TorusGeometry(.06,.013,8,20),cobre,[.55,-.6,.95],cab,[1,1,1],[0,1,0])}
 // ---------- cuello y ropa ----------
 add(new T.CylinderGeometry(.36,.45,.75,28),M({color:PIEL.clone().multiplyScalar(.82),roughness:.6}),[0,-1.12,-.12],torso);const verde=M({color:'#1f7a5c',roughness:.72}),verdeO=M({color:'#155541',roughness:.85});
 add(new T.SphereGeometry(1,40,28),crema,[0,-2.16,-.14],torso,[1.16,.97,.72]);add(new T.TorusGeometry(.4,.055,10,36),crema,[0,-1.33,-.06],torso,[1.05,.9,1],[1.42,0,0]);
 for(const s of[-1,1]){const g=new T.SphereGeometry(1,40,28,s>0?-1.2:Math.PI-1.95+.0,3.15,0,2.4);const m=add(g,verde,[0,-2.2,-.16],torso,[1.38,1.02,.84]);m.rotation.y=s>0?1.2-1.17+3.1416:-.0;m.visible=false}
 {const P=(u,v)=>{const a=mix(.34,2.9,v),y=mix(-1.22,-2.9,u),q=Math.sqrt(Math.max(.02,1-((y+2.3)/1.12)**2)),an=a;return[Math.sin(an)*1.36*q,y+.02*Math.sin(v*30)*u,Math.cos(an)*.86*q-.14]};for(const s of[-1,1]){const g=new T.PlaneGeometry(1,1,34,26),p=g.attributes.position,uv=g.attributes.uv;for(let i=0;i<p.count;i++){const[x,y,z]=P(1-uv.getY(i),uv.getX(i));p.setXYZ(i,x*s,y,z)}g.computeVertexNormals();const m=verde.clone();m.side=T.DoubleSide;add(g,m,[0,0,0],torso);
  const b=new T.CatmullRomCurve3([...Array(9)].map((_,i)=>{const[x,y,z]=P(i/8,0);return new T.Vector3(x*s,y,z+.015)}));add(new T.TubeGeometry(b,30,.028,8),cobre,[0,0,0],torso);
  const k=new T.CatmullRomCurve3([[.36,-1.5,.46],[.5,-1.26,.24],[.52,-1.13,-.12],[.34,-1.06,-.44],[0,-1.03,-.52]].map(q=>new T.Vector3(q[0]*s,q[1],q[2])));add(new T.TubeGeometry(k,30,.105,12),verdeO,[0,0,0],torso);
  for(let i=0;i<3;i++)add(new T.TorusGeometry(.5,.016,6,24,2.2),i==1?crema:cobre,[s*1.1,-2.1-i*.075,.06],torso,[.5,.3,1],[0,s*.9,.45])}}
 for(let i=0;i<23;i++){const a=mix(-1.15,1.15,i/22);add(new T.SphereGeometry(.021,10,8),cobre,[Math.sin(a)*.44,-1.44-.22*Math.cos(a)**2,Math.cos(a)*.42+.06+.07*Math.cos(a)],torso)}
 add(new T.CylinderGeometry(.065,.065,.02,24),cobre,[0,-1.72,.585],torso,[1,1,1],[1.35,0,0]);
 // ---------- movimiento ----------
 const e={h:0,w:.2,c:.05,l:0,ce:0};
 const mueve=({t,dt,boca:b=0,ancho=1,habla=false,susto=0,feliz=0,parpadeo=0})=>{const k=Math.min(1,dt*16),vib=habla?1:0;e.h+=(b*.165-e.h)*Math.min(1,dt*30);e.w+=((ancho?.215:.17)+.03*feliz-e.w)*k;e.c+=((.05+.075*feliz-.09*susto)-e.c)*k;e.ce+=((susto*.07+feliz*.04+(habla?.045*Math.max(0,Math.sin(t*2.7)):0))-e.ce)*k;e.l+=((parpadeo?1:feliz>.5?.24:0)-e.l)*Math.min(1,dt*34);
  ponBoca(Math.max(.004,e.h),e.w,e.c);cab.cara.morphTargetInfluences[0]=e.h*4.6;per.position.set(0,-.92*e.h,-.2*e.h);big.position.y=.05*e.h;big.scale.x=1+.25*(e.w-.2);cejas.forEach((g,i)=>{g.position.set(0,e.ce,.02*e.ce);g.rotation.z=(i?-1:1)*(.18*susto*.5)});
  const mx=.16*Math.sin(t*.53)+.1*Math.sin(t*1.37),my=.06*Math.sin(t*.71);ojos.forEach(o=>{o.b.rotation.set(-my,mx*(susto?.2:1)*.8-o.s*.11,0);o.br.forEach(q=>q.visible=e.l<.55);o.su.rotation.x=mix(-.62-.3*susto,.34,e.l);o.inf.rotation.x=mix(.66,.28,e.l*.8)-.18*feliz});
  cab.rotation.set(.04*Math.sin(t*1.1)+vib*(.07*b-.02+.03*Math.sin(t*5.3)),.2*Math.sin(t*.47)+vib*.09*Math.sin(t*2.3),.05*Math.sin(t*.83)+vib*.045*Math.sin(t*3.1)+.06*feliz*Math.sin(t*9));cab.position.set(0,.05+.018*Math.sin(t*1.9)+.05*feliz*Math.abs(Math.sin(t*7)),.02-.1*susto);torso.position.y=.012*Math.sin(t*1.9)+.03*feliz*Math.abs(Math.sin(t*7));torso.rotation.set(0,.06*Math.sin(t*.47),.02*Math.sin(t*1.3)*(1+vib))};
 return{scene:S,cam,mueve}}
