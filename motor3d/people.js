// Reparto de todas las series, dibujado en 2D con tinta. Lienzo 800x1320, pies en y=1270, 1 u = 1.52 mm
import {Cut,mix,TAU} from './core.js';
const INK='#120c16',rgb=a=>`rgb(${a.map(v=>Math.max(0,Math.min(255,v|0))).join(',')})`,m3=(a,b,k)=>a.map((v,i)=>mix(v,b[i],k)),dk=(a,k=.28)=>m3(a,[20,8,30],k),lt=(a,k=.4)=>m3(a,[255,244,220],k);
export const STYLES={
 // Tunealo
 leo:{skin:[241,190,140],hair:[70,42,26],top:[246,240,228],pants:[46,92,170],shoes:[60,44,40],hs:'cap_back',cap:[214,48,54],overalls:[46,92,170],freckles:1},
 abuelo:{skin:[232,186,146],hair:[236,236,232],top:[138,104,72],inner:[238,228,206],pants:[96,80,62],shoes:[52,40,32],hs:'flatcap',cap:[104,84,64],mustache:1,glasses:1,open:1},
 bruno:{skin:[226,182,146],hair:[24,22,26],top:[92,98,116],inner:[244,244,246],pants:[76,80,96],shoes:[20,20,22],hs:'neat',open:1,shades:1,tie:[170,36,44]},
 marta:{skin:[214,164,128],hair:[58,34,26],top:[36,122,86],inner:[240,232,214],pants:[40,44,52],shoes:[30,26,26],hs:'bun',female:1,open:1},
 // Reinicio
 daniel:{skin:[238,190,152],hair:[54,36,24],top:[52,92,142],inner:[236,236,230],pants:[38,44,62],shoes:[236,236,236],hs:'daniel',open:1},
 marcos:{skin:[170,114,80],hair:[30,22,20],top:[210,140,48],inner:[240,236,226],pants:[70,62,52],shoes:[62,42,30],hs:'curly',beard:1,glasses:1},
 lucia:{skin:[244,202,170],hair:[146,62,30],top:[52,124,90],inner:[232,226,214],pants:[36,36,46],shoes:[30,30,30],hs:'long',open:1,female:1},
 madre:{skin:[206,156,120],hair:[176,176,180],top:[122,82,132],inner:[230,226,214],pants:[60,56,70],shoes:[40,34,34],hs:'bun',female:1,glasses:1},
 irene:{skin:[236,196,166],hair:[26,22,28],top:[186,40,48],inner:[236,230,220],pants:[34,32,42],shoes:[24,22,26],hs:'long',open:1,female:1},
 cw1:{skin:[226,180,146],hair:[40,40,44],top:[112,118,130],pants:[50,52,60],shoes:[30,30,34],hs:'neat'},
 cw2:{skin:[196,142,106],hair:[70,40,30],top:[132,62,72],pants:[44,44,52],shoes:[30,30,34],hs:'bun',female:1},
 cw3:{skin:[232,192,160],hair:[150,150,150],top:[52,112,112],pants:[48,50,58],shoes:[30,30,34],hs:'bald',glasses:1},
 pax1:{skin:[214,166,132],hair:[30,26,24],top:[90,72,110],pants:[40,40,48],shoes:[30,30,30],hs:'neat'},
 pax2:{skin:[240,206,178],hair:[210,170,90],top:[150,90,50],pants:[40,40,48],shoes:[30,30,30],hs:'long',female:1},
 // Despega
 nico:{skin:[236,184,142],hair:[92,54,30],top:[226,120,40],inner:[244,240,230],pants:[52,66,92],shoes:[232,232,232],hs:'daniel',goggles:1},
 carmen:{skin:[236,194,162],hair:[240,240,238],top:[104,72,130],inner:[240,232,220],pants:[70,62,84],shoes:[60,44,52],hs:'bun',female:1,glasses:1},
 carmenj:{skin:[238,196,162],hair:[96,56,34],top:[58,124,132],inner:[240,232,220],pants:[70,62,84],shoes:[60,44,52],hs:'bun',female:1,glasses:1,headphones:1},
 paco:{skin:[222,170,132],hair:[120,116,112],top:[92,116,72],inner:[230,226,214],pants:[92,78,60],shoes:[50,40,34],hs:'flatcap',cap:[70,80,96],mustache:1},
 // niños del barrio (desde el cap. 8): cabeza más grande; úsalos a escala .6-.75
 nina:{skin:[244,200,166],hair:[122,66,34],top:[250,196,48],pants:[62,104,170],shoes:[214,60,60],hs:'neat',coletas:1,kid:1,female:1,freckles:1},
 nino1:{skin:[168,112,78],hair:[34,24,22],top:[60,150,100],pants:[70,70,96],shoes:[240,240,240],hs:'curly',kid:1},
 nino2:{skin:[240,192,152],hair:[200,150,70],top:[86,120,206],pants:[120,96,70],shoes:[50,50,60],hs:'cap_back',cap:[228,92,60],kid:1},
 nina2:{skin:[222,168,128],hair:[30,24,28],top:[206,92,150],pants:[90,70,130],shoes:[250,220,90],hs:'bun',kid:1,female:1,glasses:1},
 nino3:{skin:[246,208,178],hair:[190,84,40],top:[238,238,232],pants:[52,110,120],shoes:[40,40,50],hs:'daniel',kid:1,freckles:1},
 lola:{skin:[200,146,108],hair:[40,26,24],top:[236,196,40],inner:[240,240,236],pants:[48,56,72],shoes:[40,36,36],hs:'long',female:1,open:1,helmet:[240,238,230]},
};
const A={stand:[[-136,-530],[-140,-402],[136,-530],[140,-402]],coffee:[[-136,-530],[-140,-402],[170,-540],[70,-600]],phone:[[-150,-545],[-44,-560],[150,-545],[44,-560]],strap:[[-136,-530],[-140,-402],[178,-820],[134,-985]],wave:[[-136,-530],[-140,-402],[205,-745],[220,-900]],shrug:[[-195,-565],[-268,-630],[195,-565],[268,-630]],head:[[-215,-770],[-104,-880],[215,-770],[104,-880]],think:[[-135,-525],[30,-505],[160,-545],[52,-680]],hips:[[-210,-560],[-112,-452],[210,-560],[112,-452]],point:[[-136,-530],[-140,-402],[225,-650],[350,-650]],hold:[[-160,-545],[-60,-550],[160,-545],[60,-550]],cheer:[[-205,-780],[-235,-930],[205,-780],[235,-930]],cross:[[-160,-540],[40,-560],[160,-540],[-40,-590]],up:[[-136,-530],[-140,-402],[190,-800],[170,-960]]};
export const POSES=Object.keys(A);
const EX={neutral:['dot','smile',0,0],happy:['dot','big',-8,-8],laugh:['happy','big',-10,-10],sad:['dot','frown',4,-16],worried:['wide','frown',4,-16],surprised:['wide','o',-20,-22],scared:['tiny','wavy',6,-24],thinking:['dot','flat',-14,-10],confused:['dot','side',-16,4],angry:['dot','frown',-14,14],sly:['half','side',-8,10],grimace:['closed','wavy',-2,12],tired:['half','frown',4,-12],sleepy:['half','flat',5,5],sleep:['closed','flat',6,6],proud:['happy','smile',-8,-8]};
export const EXPRS=Object.keys(EX);
const P=f=>{const p=new Path2D();f(p);return p};
function drawPerson(c,q){const st=STYLES[q.who],X=400,Y=1270;c.save();c.translate(X+(q.shake||0),Y);c.lineCap=c.lineJoin='round';
 const w=q.walk,s=w==null?0:Math.sin(w),bob=w==null?0:-Math.abs(Math.cos(w))*10,br=(q.breath||0)*4;
 const fillS=(p,col,o={})=>{c.fillStyle=rgb(col);c.fill(p);c.save();c.clip(p);c.save();c.translate(o.sx??-12,o.sy??-8);c.strokeStyle=rgb(dk(col));c.lineWidth=o.sw??30;c.stroke(p);c.restore();c.save();c.translate(4,5);c.strokeStyle=rgb(lt(col));c.lineWidth=o.rw??7;c.stroke(p);c.restore();c.restore();if(o.lw!==0){c.strokeStyle=INK;c.lineWidth=o.lw??8;c.stroke(p)}};
 const limb=(pts,wd,col)=>{const p=P(p=>{p.moveTo(...pts[0]);for(const a of pts.slice(1))p.lineTo(...a)});c.strokeStyle=INK;c.lineWidth=wd+15;c.stroke(p);c.strokeStyle=rgb(col);c.lineWidth=wd;c.stroke(p);c.save();c.translate(wd*.17,wd*.08);c.strokeStyle=rgb(dk(col,.2));c.lineWidth=wd*.4;c.stroke(p);c.restore()};
 const ell=(x,y,a,b)=>P(p=>p.ellipse(x,y,a,b,0,0,TAU));
 // piernas
 const fa=-55+58*s,fb=55-58*s;for(const[hx,fx,k]of[[-44,fa,-1],[44,fb,1]]){limb([[hx,-410+bob],[fx,-60]],70,st.pants);fillS(P(p=>{const x=fx+k*8;p.moveTo(x-48,2);p.quadraticCurveTo(x-50,-52,x,-52);p.quadraticCurveTo(x+50,-52,x+48,2);p.closePath()}),st.shoes,{sw:16})}
 c.translate(0,bob);c.save();c.translate(0,-400);c.rotate(q.lean||0);c.translate(0,400);
 const tw=st.female?100:114,hs=st.hs,hd=(f)=>{c.save();c.translate(0,-700);c.rotate(q.tilt||0);c.translate(0,700-br);f();c.restore()};
 if(hs=='long')hd(()=>fillS(P(p=>p.roundRect(-122,-915,244,350,95)),st.hair));
 const ar=(q.arms||A[q.pose||'stand']);let a=[[-96,-650],...ar.slice(0,2)],b=[[96,-650],...ar.slice(2)];if(w!=null&&!q.pose){a=[[-96,-650],[-136-20*s,-530],[-140-56*s,-410]];b=[[96,-650],[136+20*s,-530],[140+56*s,-410]]}
 const arm=(p)=>{limb(p,54,st.top);const[hx,hy]=p[2];fillS(ell(hx,hy,31,30),st.skin,{sw:12})};
 if(q.backArms){arm(a);arm(b)}
 const body=P(p=>{p.moveTo(-tw+22,-702-br);p.quadraticCurveTo(-tw-4,-690,-tw,-600);p.lineTo(-tw+4,-400);p.quadraticCurveTo(0,-374,tw-4,-400);p.lineTo(tw,-600);p.quadraticCurveTo(tw+4,-690,tw-22,-702-br);p.closePath()});fillS(body,st.top,{sw:54,sx:-24});
 c.save();c.clip(body);
 if(st.open){c.fillStyle=rgb(st.inner);c.beginPath();c.moveTo(-42,-710);c.lineTo(42,-710);c.lineTo(34,-380);c.lineTo(-34,-380);c.fill();c.strokeStyle=INK;c.lineWidth=6;c.beginPath();c.moveTo(-42,-710);c.lineTo(-30,-380);c.moveTo(42,-710);c.lineTo(30,-380);c.stroke();c.fillStyle=rgb(dk(st.top,.18));for(const k of[-1,1]){c.beginPath();c.moveTo(k*42,-710);c.lineTo(k*10,-630);c.lineTo(k*74,-650);c.closePath();c.fill();c.stroke()}
  if(st.tie){c.fillStyle=rgb(st.tie);c.beginPath();c.moveTo(-14,-700);c.lineTo(14,-700);c.lineTo(8,-670);c.lineTo(20,-520);c.lineTo(0,-490);c.lineTo(-20,-520);c.lineTo(-8,-670);c.closePath();c.fill();c.stroke()}}
 if(st.overalls){const o=st.overalls;fillS(P(p=>{p.roundRect(-72,-640,144,170,18)}),o,{sw:20,lw:6});fillS(P(p=>p.roundRect(-tw,-530,2*tw,160,26)),o,{sw:26,lw:6});c.fillStyle=rgb(o);c.fillRect(-69,-540,138,30);c.strokeStyle=rgb(o);c.lineWidth=24;c.beginPath();c.moveTo(-58,-630);c.lineTo(-82,-712);c.moveTo(58,-630);c.lineTo(82,-712);c.stroke();c.fillStyle='#f2c84c';for(const k of[-1,1]){c.beginPath();c.arc(k*52,-624,11,0,TAU);c.fill();c.strokeStyle=INK;c.lineWidth=4;c.stroke()}c.strokeStyle=rgb(dk(o,.45));c.lineWidth=5;c.strokeRect(-34,-600,68,48);c.fillStyle='rgba(20,10,20,.35)';c.beginPath();c.ellipse(48,-450,20,14,.4,0,TAU);c.fill()}
 c.restore();c.strokeStyle=INK;c.lineWidth=8;c.stroke(body);
 // cabeza (un poco más grande que el cuerpo, para que se lea en el móvil)
 hd(()=>{c.save();c.translate(0,-700);const hz=st.kid?1.6:1.22;c.scale(hz,hz);c.translate(0,700);
  if(st.coletas)for(const k of[-1,1]){fillS(ell(k*122,-800,34,54),st.hair,{sw:14});fillS(ell(k*100,-838,15,15),[228,70,90],{sw:6,lw:6})}
  if(hs=='bun')fillS(ell(0,-948,42,40),st.hair,{sw:14});
  if(hs=='curly')for(let i=0;i<15;i++){const r=(150+i*17.5)*Math.PI/180;fillS(ell(Math.cos(r)*88,-805+Math.sin(r)*104,34,34),st.hair,{sw:12})}
  fillS(P(p=>p.roundRect(-28,-735,56,60,12)),dk(st.skin,.18),{sw:10});
  if(['daniel','neat','bun','long'].includes(hs))fillS(ell(0,-842,98,86),st.hair);
  if(hs=='flatcap'||hs=='bald'||hs=='cap_back')fillS(P(p=>p.roundRect(-94,-850,188,86,26)),st.hair,{lw:6});
  for(const k of[-1,1])fillS(ell(k*86,-786,18,25),st.skin,{sw:10,lw:7});
  const f=P(p=>{p.moveTo(-86,-800);p.bezierCurveTo(-88,-730,-54,-684,0,-684);p.bezierCurveTo(54,-684,88,-730,86,-800);p.bezierCurveTo(84,-926,-84,-926,-86,-800)});fillS(f,st.skin,{sw:30,sx:-11});
  if(st.beard){c.save();c.clip(f);c.fillStyle=rgb(st.hair);c.beginPath();c.moveTo(-95,-800);c.lineTo(-62,-764);c.quadraticCurveTo(0,-776,62,-764);c.lineTo(95,-800);c.lineTo(95,-670);c.lineTo(-95,-670);c.fill();c.restore();c.fillStyle=rgb(st.skin);c.beginPath();c.ellipse(0,-734,27,16,0,0,TAU);c.fill()}
  const e=EX[q.expr||'neutral'],lx=(q.look?.[0]??q.look??0),ly=(q.look?.[1]??0);c.globalAlpha=.4;c.fillStyle='#e0705c';for(const k of[-1,1]){c.beginPath();c.ellipse(k*54,-750,16,10,0,0,TAU);c.fill()}c.globalAlpha=1;
  let ey=e[0];if(q.blink&&ey!='happy')ey='closed';if(!st.shades)for(const k of[-1,1]){const x=k*33,y=-790;if(ey=='closed'||ey=='happy'){c.strokeStyle=INK;c.lineWidth=7;c.beginPath();if(ey=='happy')c.arc(x,y+10,17,Math.PI*1.12,Math.PI*1.88);else c.arc(x,y-6,17,.35,Math.PI-.35);c.stroke()}
   else{const r=ey=='wide'||ey=='tiny'?25:20;const ep=ell(x,y,r*.88,r);c.fillStyle='#fffaf0';c.fill(ep);c.save();c.clip(ep);const pr=ey=='tiny'?6:ey=='wide'?9:11;c.fillStyle='#2a1a22';c.beginPath();c.arc(x+lx*9,y+ly*9+1,pr,0,TAU);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(x+lx*9-pr*.35,y+ly*9-pr*.4,pr*.35,0,TAU);c.fill();if(ey=='half'){c.fillStyle=rgb(dk(st.skin,.12));c.fillRect(x-30,y-30,60,28);c.strokeStyle=INK;c.lineWidth=5;c.beginPath();c.moveTo(x-30,y-2);c.lineTo(x+30,y-2);c.stroke()}c.restore();c.strokeStyle=INK;c.lineWidth=5;c.stroke(ep)}}
  c.strokeStyle=rgb(hs=='bald'?[120,120,120]:dk(st.hair,.2));c.lineWidth=9;for(const k of[-1,1]){const o=e[2],i=e[1]=='side'&&k==1?-6:e[3];c.beginPath();c.moveTo(k*54,-826+o);c.lineTo(k*16,-828+i);c.stroke()}
  c.strokeStyle=rgb(dk(st.skin,.4));c.lineWidth=6;c.beginPath();c.moveTo(-3,-776);c.quadraticCurveTo(13,-758,-3,-754);c.stroke();
  if(st.freckles){c.fillStyle=rgb(m3(st.skin,[150,70,30],.6));for(const x of[-60,-48,-54,48,60,54]){c.beginPath();c.arc(x,-762-(x%5),3.4,0,TAU);c.fill()}}
  if(st.mustache)fillS(P(p=>{p.moveTo(0,-752);p.quadraticCurveTo(26,-768,54,-734);p.quadraticCurveTo(22,-730,0,-740);p.quadraticCurveTo(-22,-730,-54,-734);p.quadraticCurveTo(-26,-768,0,-752)}),st.hair,{sw:8,lw:5});
  const my=st.mustache?-722:-728;c.strokeStyle=INK;c.lineWidth=6;c.beginPath();const talk=q.talk?Math.abs(Math.sin(q.talk*11))*.8+.2:0;
  if(talk){const p=P(p=>p.ellipse(0,my,17,4+13*talk,0,0,TAU));c.fillStyle='#5a1a26';c.fill(p);c.stroke(p)}
  else switch(e[1]){case'smile':c.moveTo(-20,my-3);c.quadraticCurveTo(0,my+13,22,my-5);c.stroke();break;case'big':{const p=P(p=>{p.moveTo(-32,my-9);p.quadraticCurveTo(0,my+2,32,my-9);p.quadraticCurveTo(26,my+26,0,my+26);p.quadraticCurveTo(-26,my+26,-32,my-9)});c.fillStyle='#5a1a26';c.fill(p);c.save();c.clip(p);c.fillStyle='#fffaf0';c.fillRect(-34,my-12,68,13);c.restore();c.stroke(p);break}case'o':{const p=ell(0,my+4,13,17);c.fillStyle='#5a1a26';c.fill(p);c.stroke(p);break}case'frown':c.moveTo(-20,my+7);c.quadraticCurveTo(0,my-10,20,my+7);c.stroke();break;case'wavy':c.moveTo(-24,my+3);for(let i=1;i<=6;i++)c.lineTo(-24+i*8,my+(i%2?-5:4));c.stroke();break;case'side':c.moveTo(-14,my+3);c.quadraticCurveTo(8,my+6,24,my-8);c.stroke();break;default:c.moveTo(-15,my);c.lineTo(15,my);c.stroke()}
  if(hs=='daniel')fillS(P(p=>{p.moveTo(-94,-796);p.lineTo(-98,-856);p.quadraticCurveTo(-70,-940,6,-942);p.quadraticCurveTo(84,-934,98,-850);p.lineTo(92,-796);p.lineTo(74,-842);p.lineTo(50,-862);p.lineTo(24,-842);p.lineTo(0,-868);p.lineTo(-28,-844);p.lineTo(-54,-868);p.lineTo(-76,-838);p.closePath()}),st.hair,{rw:9});
  if(hs=='neat'||hs=='bun')fillS(P(p=>{p.moveTo(-94,-802);p.quadraticCurveTo(-106,-930,0,-932);p.quadraticCurveTo(106,-930,94,-802);p.quadraticCurveTo(78,-858,30,-866);p.quadraticCurveTo(-40,-852,-70,-856);p.closePath()}),st.hair,{rw:9});
  if(hs=='long')fillS(P(p=>{p.moveTo(-98,-760);p.quadraticCurveTo(-114,-934,10,-938);p.quadraticCurveTo(116,-930,100,-756);p.quadraticCurveTo(86,-850,20,-876);p.quadraticCurveTo(-60,-856,-80,-822);p.closePath()}),st.hair,{rw:9});
  if(hs=='curly')for(const x of[-66,-30,6,42,74])fillS(ell(x,-878+Math.abs(x)*.12,28,28),st.hair,{sw:10,lw:6});
  if(hs=='cap_back'){c.fillStyle=rgb(st.hair);c.beginPath();c.moveTo(-34,-872);c.lineTo(-16,-838);c.lineTo(0,-864);c.lineTo(18,-838);c.lineTo(34,-872);c.fill();fillS(P(p=>{p.moveTo(-90,-868);p.lineTo(-166,-862);p.quadraticCurveTo(-176,-880,-150,-892);p.lineTo(-88,-898);p.closePath()}),dk(st.cap,.2),{sw:10,lw:7});fillS(P(p=>{p.moveTo(-98,-862);p.quadraticCurveTo(-106,-972,0,-974);p.quadraticCurveTo(106,-972,98,-862);p.quadraticCurveTo(0,-890,-98,-862)}),st.cap,{sw:30,rw:9});c.strokeStyle=INK;c.lineWidth=5;c.beginPath();c.moveTo(0,-972);c.quadraticCurveTo(-12,-920,0,-880);c.stroke();c.fillStyle=rgb(st.cap);c.beginPath();c.arc(0,-974,9,0,TAU);c.fill();c.stroke()}
  if(hs=='flatcap')fillS(P(p=>{p.moveTo(-104,-862);p.quadraticCurveTo(-112,-944,0,-948);p.quadraticCurveTo(112,-946,118,-872);p.quadraticCurveTo(128,-852,96,-850);p.quadraticCurveTo(0,-880,-104,-862)}),st.cap,{sw:26,rw:9});
  if(st.helmet){fillS(P(p=>{p.moveTo(-104,-858);p.quadraticCurveTo(-108,-972,0,-976);p.quadraticCurveTo(108,-972,104,-858);p.quadraticCurveTo(0,-890,-104,-858)}),st.helmet,{sw:28,rw:9});fillS(P(p=>{p.moveTo(-118,-856);p.quadraticCurveTo(0,-892,118,-856);p.quadraticCurveTo(120,-842,100,-840);p.quadraticCurveTo(0,-872,-100,-840);p.quadraticCurveTo(-120,-842,-118,-856)}),dk(st.helmet,.12),{sw:8,lw:7})}
  if(st.goggles){const gy=96*(q.gafas||0);c.strokeStyle='#4a3626';c.lineWidth=16;c.beginPath();c.moveTo(-94,-872+gy);c.quadraticCurveTo(0,-896+gy,94,-872+gy);c.stroke();for(const k of[-1,1])fillS(ell(k*32,-890+gy,28+4*(q.gafas||0),24+4*(q.gafas||0)),[130,196,220],{sw:12});if(q.gafas){c.fillStyle='rgba(255,255,255,.75)';for(const k of[-1,1]){c.beginPath();c.ellipse(k*32-9,-899+gy,8,5,-.6,0,TAU);c.fill()}}}
  if(st.headphones){c.strokeStyle=INK;c.lineWidth=26;c.beginPath();c.arc(0,-812,112,Math.PI*1.02,Math.PI*1.98);c.stroke();c.strokeStyle='#4a5058';c.lineWidth=13;c.stroke();for(const k of[-1,1])fillS(ell(k*98,-786,24,38),[200,70,50],{sw:14})}
  if(st.glasses){c.strokeStyle='#241c22';c.lineWidth=6;for(const k of[-1,1]){c.beginPath();c.roundRect(k*33-28,-814,56,48,16);c.stroke()}c.beginPath();c.moveTo(-6,-792);c.lineTo(6,-792);c.stroke()}
  if(st.shades){for(const k of[-1,1]){const p=P(p=>p.roundRect(k*33-31,-816,62,46,[8,8,20,20]));c.fillStyle='#14161e';c.fill(p);c.strokeStyle=INK;c.lineWidth=5;c.stroke(p);c.fillStyle='#6f7c92';c.beginPath();c.moveTo(k*33-18,-810);c.lineTo(k*33-4,-810);c.lineTo(k*33-16,-786);c.lineTo(k*33-24,-786);c.fill()}c.lineWidth=7;c.beginPath();c.moveTo(-6,-802);c.lineTo(6,-802);c.stroke()}
  if(['scared'].includes(q.expr)||q.sweat){c.fillStyle='#a8dcf0';c.beginPath();c.moveTo(74,-860);c.quadraticCurveTo(90,-832,75,-826);c.quadraticCurveTo(60,-832,74,-860);c.fill();c.strokeStyle=INK;c.lineWidth=4;c.stroke()}
  c.restore()});
 // brazos y objeto en la mano
 const inHand=o=>{const[hx,hy]=o=='phone'?[0,-585]:b[2];c.save();c.translate(hx,hy);
  if(o=='mug'){fillS(P(p=>p.roundRect(-52,-44,56,78,10)),[236,228,214],{sw:14,lw:7});c.strokeStyle='#b8433f';c.lineWidth=10;c.beginPath();c.moveTo(-47,-6);c.lineTo(-1,-6);c.stroke()}
  if(o=='phone'){fillS(P(p=>p.roundRect(-42,-74,84,150,14)),[30,30,38],{sw:8,lw:7})}
  if(o=='movil'){c.translate(0,-40);fillS(P(p=>p.roundRect(-46,-84,92,160,16)),[44,48,62],{sw:10,lw:7});for(const[y,q]of[[-54,15],[-18,11]]){c.fillStyle='#10121a';c.beginPath();c.arc(-18,y,q,0,TAU);c.fill();c.fillStyle='#6fb4e8';c.beginPath();c.arc(-22,y-4,q*.35,0,TAU);c.fill()}}
  if(o=='wrench'){c.rotate(-.5);fillS(P(p=>{p.roundRect(-10,-120,20,130,8)}),[176,186,198],{sw:6,lw:6});c.strokeStyle=INK;c.lineWidth=34;c.beginPath();c.arc(0,-136,20,.9,Math.PI*2-2.6+.9);c.stroke();c.strokeStyle='#b0bac6';c.lineWidth=20;c.stroke()}
  if(o=='key'){c.rotate(.3);c.strokeStyle=INK;c.lineWidth=26;const k=P(p=>{p.arc(0,-92,24,0,TAU);p.moveTo(0,-66);p.lineTo(0,10);p.moveTo(0,-6);p.lineTo(20,-6);p.moveTo(0,-26);p.lineTo(16,-26)});c.stroke(k);c.strokeStyle='#f2c14e';c.lineWidth=13;c.stroke(k)}
  if(o=='letter'||o=='paper'){c.translate(-b[2][0],-10);c.rotate(-.04);fillS(P(p=>p.roundRect(-78,-108,156,112,4)),[246,236,208],{sw:10,lw:6});c.strokeStyle='rgba(60,50,110,.75)';c.lineWidth=5;for(let i=0;i<4;i++){c.beginPath();c.moveTo(-58,-84+i*22);c.lineTo(i==3?0:58,-84+i*22);c.stroke()}}
  if(o=='hammer'){c.rotate(-.4);fillS(P(p=>p.roundRect(-8,-110,16,120,6)),[150,96,54],{sw:6,lw:6});fillS(P(p=>p.roundRect(-40,-146,80,42,8)),[120,128,140],{sw:10,lw:6})}
  c.restore()};
 if(!q.backArms){if(q.hand=='phone'){arm(a);inHand('phone');arm(b);}else{arm(a);if(q.hand)inHand(q.hand);arm(b)}}
 c.restore();c.restore()}
/** person(grupo,'leo') -> Cut. .pose({pose,expr,look,blink,walk,talk,hand,lean,tilt,shake,arms}).at(x,y,z,escala,flip,giroY) */
export const person=(par,who,res=1,em=.17)=>{const c=new Cut(par,800,1320,1268,.00152,res,(x,o)=>drawPerson(x,{who,...o}),em);c.who=who;return c};
