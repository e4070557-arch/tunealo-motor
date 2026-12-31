import re
s=open('/home/claude/prefieres/main.js').read()
def r(a,b,n=1):
    global s
    assert n==0 or s.count(a)==n,(a[:80],s.count(a)); assert a in s,a[:80]; s=s.replace(a,b)
# --- materiales de cómic con contorno de tinta
r("R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.25;","R.toneMapping=T.NoToneMapping;")
r("const mat=(c,o={})=>new T.MeshLambertMaterial({color:c,...o})","const GM=new T.DataTexture(new Uint8Array([150,205,255]),3,1,T.RedFormat);GM.minFilter=GM.magFilter=T.NearestFilter;GM.needsUpdate=true;const mat=(c,{flatShading,...o}={})=>new T.MeshToonMaterial({color:c,gradientMap:GM,...o})")
r("const add=(g,m,p=[0,0,0],par=S,s=[1,1,1],r=[0,0,0])=>{","""const TIN=[0,1].map(q=>{const m=new T.MeshBasicMaterial({color:'#15121c',side:T.BackSide});m.onBeforeCompile=h=>{h.vertexShader=h.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\\nvec2 nn=(projectionMatrix*vec4((modelViewMatrix*vec4('+(q?'normal':'position')+',0.)).xyz,0.)).xy;float ln=length(nn);if(ln>1e-5)gl_Position.xy+=nn/ln*vec2(.0089,.01)*gl_Position.w;')};m.customProgramCacheKey=()=>'t'+q;return m});let sinTinta=false;
const add=(g,m,p=[0,0,0],par=S,s=[1,1,1],r=[0,0,0])=>{""")
r("par.add(o);return o};\nconst sph=","par.add(o);if(!m.isMeshBasicMaterial&&!sinTinta&&!m.isShadowMaterial){const h=new T.Mesh(g,TIN[g.type=='ExtrudeGeometry'||g.type=='TorusGeometry'?1:0]);h.castShadow=h.receiveShadow=false;o.add(h)}return o};\nconst sph=")
r("new T.DirectionalLight('#fff2dc',2.5)","new T.DirectionalLight('#ffffff',2.1)");r("new T.HemisphereLight('#ffffff','#b09ac8',1.75)","new T.HemisphereLight('#ffffff','#d8d8e8',1.35)")
# --- Stickman (misma interfaz que el muñeco anterior)
i=s.index("const D=new T.Group()");j=s.index("const reset=t=>")
s=s[:i]+r'''const HY=1.02,NY=1.72,D=new T.Group(),cu=new T.Group(),NEG=new T.MeshToonMaterial({color:'#23202c',gradientMap:GM});S.add(D);D.add(cu);
const cap=(l,r)=>{const g=new T.CapsuleGeometry(r,l,8,16);return g},palo=(l,par,r=.075)=>{const o=new T.Mesh(cap(l,r),NEG);o.position.y=-l/2;o.castShadow=true;par.add(o);return o};
{const o=palo(.74,cu,.085);o.position.set(0,1.38,0)}
const cab=new T.Group();cab.position.set(0,NY,0);cu.add(cab);const cola=[];
add(sph,mat('#ffffff',{emissive:'#ffffff',emissiveIntensity:.3}),[0,.47,0],cab,[.5,.5,.5]);
const ojos=[];for(const q of[-1,1]){const e=new T.Group();e.position.set(q*.17,.54,.44);e.rotation.y=q*.3;cab.add(e);add(sph,glow('#15121c'),[0,0,0],e,[.075,.125,.05]);add(sph,glow('#ffffff'),[.022,.045,.045],e,[.026,.036,.015]);ojos.push(e)}
const cej=[-1,1].map(q=>{const o=new T.Mesh(cap(.13,.022),new T.MeshBasicMaterial({color:'#15121c'}));o.position.set(q*.18,.755,.4);o.rotation.set(-.4,q*.3,Math.PI/2+q*.18);cab.add(o);return o});
const boca=add(sph,glow('#15121c'),[0,.27,.44],cab,[.19,.09,.07]);add(sph,glow('#ff5f72'),[0,-.35,.35],boca,[.62,.5,.8]);
const pat=[],bra=[],rod=[],cod=[];for(const q of[-1,1]){const l=new T.Group();l.position.set(q*.07,HY,0);D.add(l);palo(.46,l);const k=new T.Group();k.position.y=-.47;l.add(k);palo(.44,k);const p=new T.Mesh(cap(.16,.085),NEG);p.position.set(0,-.47,.09);p.rotation.x=Math.PI/2;p.castShadow=true;k.add(p);pat.push(l);rod.push(k);
 const b=new T.Group();b.position.set(q*.05,1.58,0);cu.add(b);palo(.36,b,.065);const c=new T.Group();c.position.y=-.37;b.add(c);palo(.34,c,.065);const m=new T.Mesh(sph,NEG);m.position.y=-.4;m.scale.setScalar(.115);m.castShadow=true;c.add(m);bra.push(b);cod.push(c)}
const brazos=L=>bra.forEach((b,i)=>{b.children[0].scale.y=L;b.children[0].position.y=-.18*L;cod[i].position.y=-.37*L;cod[i].children[0].scale.y=L;cod[i].children[0].position.y=-.17*L;cod[i].children[1].position.y=-.4*L+(L-1)*.03;cod[i].children[1].scale.setScalar(.115*(1+.16*(L-1)))});
'''+s[j:]
k=s.index("const brazos=(L)=>AR");s=s[:k]+s[s.index("const corre=",k):]
r("AR.forEach(({a,h})=>{a.scale.y=.24;a.position.y=-.17;h.position.y=-.38;h.scale.set(.12,.11,.12)});","brazos(1);rod.forEach(k=>k.rotation.set(0,0,0));cod.forEach((c,i)=>c.rotation.set(-.35,0,(i?1:-1)*.25));cej.forEach((c,i)=>c.position.y=.755+.02*Math.sin(t*3));")
r("cab.position.y=1.82;","cab.position.y=NY;"); r("cab.position.y=1.72;",""); r("b.scale.set(1.15,1.25,1.15)","b.scale.setScalar(1)")
r("l.position.y=.62","l.position.y=HY",0); r("l.position.y=.55","l.position.y=HY",0)
r("l.position.y=HY+Math.max(0,Math.cos(t*f)*s)*.16*k})","l.position.y=HY;rod[i].rotation.x=(.25+1.15*Math.max(0,Math.cos(t*f)*s))*k});cod.forEach(c=>c.rotation.x=-1.3)")
r("D.position.y=-.3;pat","D.position.y=-.92;rod.forEach((k,i)=>k.rotation.set(1.5,0,0));cod.forEach(c=>c.rotation.set(-.8,0,0));pat")
r("l.rotation.set(-1.45,0,(i?1:-1)*.55)","l.rotation.set(-1.75,(i?1:-1)*.0,(i?1:-1)*.75)")
r("1+1.55*pop","1+1.2*pop"); r("cola[0].rotation.x=-1.25;",""); r("cola.forEach(g=>g.rotation.y=.1);",""); r("cola.forEach((g,i)=>g.rotation.set(.1,.18*Math.sin(t*6-i*.6),0));","")
r("[0,1.05,-.72],cu,[.85,1.1,.05],[.35,0,0]","[0,1.25,-.2],cu,[.62,.95,.05],[.2,0,0]"); r("e.capa.rotation.x=.25","e.capa.rotation.x=.2")
r("2.45*a+.12","2.78*a+.1"); r("2.55*a","2.72*a"); r("mix(0,2.36,f)","mix(0,2.68,f)"); r("1.15-.27*cl","1.15-.35*cl"); r("2.42+cu.position.y","2.68+cu.position.y")
r("D.position.set(-1.1,.62+","D.position.set(-1.25,.42+")
# --- cuaderno en lugar de paisaje
i=s.index("const E={};const esc=");j=s.index("const colinas=")
s=s[:i]+r'''const E={};let nE=0;
const hoja=(w,h,B,sem)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.fillStyle=B?'#eef6ff':'#fffdf4';x.fillRect(0,0,w,h);x.strokeStyle=B?'#b4d2f2':'#cfe0ee';x.lineWidth=3;for(let i=0;i<=w;i+=64){x.beginPath();x.moveTo(i,0);x.lineTo(i,h);x.stroke()}for(let i=0;i<=h;i+=64){x.beginPath();x.moveTo(0,i);x.lineTo(w,i);x.stroke()}
 if(sem!=null){x.lineCap=x.lineJoin='round';x.lineWidth=9;const tin=B?'#6f9fe0':'#f0909c',P=(ps)=>{x.beginPath();ps.forEach(([a,b],i)=>x[i?'lineTo':'moveTo'](a+rnd(a+b+sem)*5,b+rnd(a*3+b+sem)*5));x.stroke()},arc=(a,b,q,m=0,n=6.4)=>{x.beginPath();for(let t=m;t<=n;t+=.2){const e=q*(1+.05*Math.sin(t*5+sem));x[t==m?'moveTo':'lineTo'](a+Math.cos(t)*e,b+Math.sin(t)*e)}x.stroke()};
  const DO=[()=>{arc(0,0,62);for(let i=0;i<10;i++){const a=i*.628;P([[Math.cos(a)*85,Math.sin(a)*85],[Math.cos(a)*118,Math.sin(a)*118]])}},()=>{arc(-60,0,48,1.6,5.2);arc(0,-38,62,3.3,6.1);arc(68,0,48,4.4,7.8);P([[-62,48],[70,48]])},()=>P([...Array(11)].map((_,i)=>{const a=i*2.513-1.57;return[Math.cos(a)*85,Math.sin(a)*85]}).slice(0,6)),()=>{x.beginPath();for(let t=0;t<19;t+=.2)x[t?'lineTo':'moveTo'](Math.cos(t)*t*4.6,Math.sin(t)*t*4.6);x.stroke()},()=>P([[10,-95],[-45,10],[5,10],[-20,95],[60,-20],[8,-20],[40,-95],[10,-95]]),()=>{P([[-70,80],[-70,-20],[0,-90],[70,-20],[70,80],[-70,80]]);P([[-18,80],[-18,25],[22,25],[22,80]])},()=>{x.font='190px Lilita';x.textAlign='center';x.lineWidth=7;x.strokeText('?',0,60)},()=>{x.beginPath();x.moveTo(0,70);x.bezierCurveTo(-130,-20,-60,-110,0,-40);x.bezierCurveTo(60,-110,130,-20,0,70);x.stroke()},()=>{P([[-100,30],[60,-30]]);P([[10,-60],[65,-32],[35,25]])}];
  x.strokeStyle=tin;x.globalAlpha=.75;[[.1,.6],[.27,.32],[.4,.62],[.6,.6],[.74,.3],[.9,.58],[.17,.88],[.83,.88],[.5,.26]].forEach(([a,b],i)=>{x.save();x.translate(a*w,b*h);x.rotate((rnd(i+sem*7)-.5)*.5);DO[(i*2+sem*3)%9]();x.restore()});x.globalAlpha=1}
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t};
const sueloT=[0,1].map(B=>{const t=hoja(512,512,B);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(9,4);return t}),somb=new T.ShadowMaterial({opacity:.2,color:'#1a1440'});
const esc=(n,cielo,suelo,f)=>{const g=new T.Group();g.visible=false;S.add(g);const B=n[1]=='B'?1:0,e=E[n]={g,bg:new T.Color(B?'#eef6ff':'#fffdf4'),cam:[[0,2.1,8.6],[0,1.45,0],38]};
 add(new T.PlaneGeometry(36,16),new T.MeshBasicMaterial({map:sueloT[B]}),[0,-.01,0],g,[1,1,1],[-Math.PI/2,0,0]);const p=new T.Mesh(new T.PlaneGeometry(36,16),somb);p.rotation.x=-Math.PI/2;p.receiveShadow=true;g.add(p);add(new T.PlaneGeometry(18,9),new T.MeshBasicMaterial({map:hoja(2304,1152,B,nE++)}),[0,4.5,-5],g);const li=new T.Mesh(box,glow('#23202c'));li.position.set(0,.02,-4.97);li.scale.set(18,.06,.03);g.add(li);f(g,e);return e};
'''+s[j:]
s=re.sub(r"colinas\(g,\[[^\]]*\](,\d+)?\);","",s)
s=s.replace("flores(g);const h=","const h=").replace("flores(g);arbol(g,-3.9,-3);arbol(g,4.1,-4,'#2fae6a',1.2);","")
i=s.index("for(const [x,z,k] of[[-4.2,-4,1.1]");j=s.index("e.cam=[[0,2.3,10]");s=s[:i]+s[j:]
r("M('#9a5f38'),[x,.7*k,z],g,[.2*k,1.5*k,.2*k]","M('#23202c'),[x,.7*k,z],g,[.07*k,1.5*k,.07*k]"); r("add(ico1,M(c,fs),[x,2.1*k,z],g,[1.05*k,1.15*k,1.05*k])","add(sph,M('#ffffff'),[x,2.1*k,z],g,[.85*k,.9*k,.85*k])")
r("arbol(o,0,-4.5-rnd(i)*2,","arbol(o,0,-3.4-rnd(i)*.8,"); r("M('#a8a0b0',fs)","M('#ffffff')"); r("M('#c98a52',fs),[0,.15,","M('#ffffff'),[0,.15,")
r("M(['#3aa652','#5cc34e','#2c9360'][i%3]),[x,2.1,z]","M('#ffffff'),[x,2.1,z]")
r("add(box,M(C[i%6]),[0,h/2,0],o,[.8,h,.8])","add(box,M(i%4==1?C[i%6]:'#ffffff'),[0,h/2,0],o,[.8,h,.8])"); r("(a+b+i)%3?'#fff2b0':'#3a3468'","(a+b+i)%3?'#23202c':'#ffd23f'")
i=s.index("add(cyl,glow('#ffe08a'),[0,2.6,-18]");j=s.index("for(const [x,z,s] of[[-3.3,-2.4,1]");s=s[:i]+s[j:]
r("M('#9a6a42'),[x+s*i*i*.022","M('#ffffff'),[x+s*i*i*.022"); r("M(['#2f9e4f','#48b84f'][i%2])","M('#3fc46a')")
r("z=(rnd(i)-.5)*17","z=0",0) if "z=(rnd(i)-.5)*17" in s else None
r("(rnd(i)-.5)*17,z=fr?1.9:-3.2-rnd(i+3)*3","(rnd(i)-.5)*13,z=fr?1.9:-2.2-rnd(i+3)*2")
r("glow('#ffffff'),[0,0,0],g,[.06,.06,.06]","glow('#9cc4f0'),[0,0,0],g,[.05,.05,.05]")
# --- rótulos
r("`rgba(24,10,54,${.62*","`rgba(255,255,255,${.8*"); r("cx.fillStyle='#fff';cx.fillRect(0,951,W,18);","cx.fillStyle='#23202c';cx.fillRect(0,951,W,18);")
s=s.replace("st='#2a1550'","st='#15121c'").replace("st:'#a01c6a'","st:'#15121c'").replace("'rgba(30,14,60,.45)'","'rgba(20,16,30,.28)'").replace("j==i?'#fff'","j==i?'#ff3f5e'")
r("j<i?'#ffd93b'","j<i?'#23202c'")
r("'#ffd93b'],['B',s.B,1112,e2,'#7be0ff']","'#ff5a6e'],['B',s.B,1112,e2,'#5aa8ff']")
r("pat.forEach(l=>{l.rotation.set(0,0,0);l.position.y=HY;","pat.forEach((l,i)=>{l.rotation.set(0,0,(i?1:-1)*.2);l.position.y=HY;")
r("(i?1:-1)*(2.5+","(i?1:-1)*(2.0+",0); r("(i?1:-1)*2.6","(i?1:-1)*2.05",0); r("bra[0].rotation.set(0,0,-2.4-.3","bra[0].rotation.set(0,0,-1.95-.3")
r("const reset=t=>{","const reset=t=>{brazos(1.22);"); r("NY;brazos(1);","NY;",0) if "NY;brazos(1);" in s else r("brazos(1);rod","rod")
r("M('#ffffff'),[x,2.1,z],g,[.2,","M(['#8be07a','#6fd06a','#a8ec90'][i%3]),[x,2.1,z],g,[.2,"); r("add(sph,M('#ffffff'),[x,2.1*k,z]","add(sph,M('#7be08a'),[x,2.1*k,z]")
r("cab.rotation.set(-1.05,-.35,0)","cab.rotation.set(-1.15,-.95,0)"); r("if(k>.35)cab.rotation.y=-.7","if(k>.35)cab.rotation.y=-.35")
open('main.js','w').write(s)
