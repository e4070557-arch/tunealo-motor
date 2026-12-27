// Arranque de Despega (desde el cap. 4): qué es, adónde va, quién decide y por qué, en 13 s. Los dos primeros planos, con el mismo encuadre.
export default K=>{
const {plato,garaje,cielo,person,makeRocket,foto,altimetro,look,move,post,label,Puffs,P,spec,sm,out,mix,blink,T}=K;
const RA=spec.rocket.after,Q=plato(),q1=makeRocket(Q.s,[]),qH=makeRocket(Q.s,RA),pe=Q.peana(0,.7,0,.62,0xffc845);
// una entrada por pieza ya elegida, en orden; la última es la incógnita de hoy
const EVO=[['ALETAS',makeRocket(Q.s,RA.slice(0,1))],['PUNTA',makeRocket(Q.s,RA.slice(0,2))],['COLOR',makeRocket(Q.s,RA)]];
const solo=c=>{for(const r of[q1,qH,...EVO.map(e=>e[1])])r.hide();return c};
const C=cielo(),cR=makeRocket(C.s,RA),G=garaje(),gR=makeRocket(G.s,RA),nG=person(G.s,'nico',1.8),cG=person(G.s,'carmen',1.8),fo=foto(G.s,.36,false,{em:.05});
const tE=P(1,'espacio')-1.15,t2=P(2)-.12,t3=P(3)-.12,t4=P(4)-.12,n=EVO.length+1,pi=t=>Math.min(n-1,Math.floor((t-t2)/(t3-t2)*n));
const enc=(t,z)=>look([0,1.4,z],[0,1.02,0],42,t),pop=d=>Math.min(1,d/.14);
return{hud:['DESPEGA',['CAPÍTULO 4/30','RÉCORD 7 m']],hl:['botella','espacio','elegís','abuela','problema'],shots:[
 {a:0,hud:false,f(t,k,d){solo(q1).at(0,.7,0,2.6,.25*Math.sin(t*.8),.02*Math.sin(t*9)*(1-sm(0,.7,d)));enc(t,4.9-.25*k);post({ex:1.0,sat:.75});return Q},over(){label('DÍA 1',540,430,190,{k:1,col:'#e8b06a'})}},
 {a:P(1)-.12,hud:false,f(t,k,d){solo(qH).at(0,.7,0,2.6,1.1*(1-out(Math.min(1,d/.7)))+.2,0);enc(t,4.65-.2*k);post({ex:1.0,fl:.6*Math.max(0,1-d/.14)});return Q},over(t,k,d){label('AHORA',540,430,190,{k:pop(d),col:'#8fe39a'})}},
 {a:tE,hud:false,f(t,k,d){const h=100000*Math.pow(sm(0,.92,k),2.2);C.alt(h,t*3);cR.at(0,0,0,1.6,t*.6,.06*Math.sin(t*3)).flame(1.1,t);look([.35,mix(-.2,1.25,k),3.7],[.12,.42,0],44,t,.4*(1-k));post({ex:1.1,fl:.4*Math.max(0,1-d/.12)});return C},over(t,k,d){altimetro(100000*Math.pow(sm(0,.92,k),2.2),7.3,pop(d));label('META: 100 KM',540,300,120,{k:pop(d-.12),col:'#ffd23f'})}},
 {a:t2,f(t,k,d){const i=pi(t),r=solo(EVO[Math.min(i,n-2)][1]),e=((t-t2)/(t3-t2)*n)%1;r.at(0,.7,0,2.6*(1+.07*Math.max(0,1-e*5)),.5+t*.9,0);look([0,1.4,4.5],[0,1.02,0],42,t);post({ex:1.0,fl:.22*Math.max(0,1-e*6)});return Q},over(t){const i=pi(t);label(i<n-1?EVO[i][0]:'¿Y HOY?',540,430,i<n-1?160:180,{k:1,col:i<n-1?'#ffd23f':'#8fe39a'})}},
 {a:t3,f(t,k,d){G.light('dia',t);nG.pose({pose:'hips',expr:'proud',blink:blink(t)}).at(.62,0,-2.15,1,-1);cG.pose({pose:'think',expr:k>.55?'laugh':'happy',blink:blink(t+1),look:[.4,0]}).at(-.62,0,-2.15);gR.at(-.02,.9,-1.6,1.3,t*.5,0);fo.visible=true;fo.position.set(-.02,1.72,-1.35);fo.rotation.set(-.05,0,.05*Math.sin(t*2));move({p:[.05,1.55,2.2],q:[0,1.2,-2],f:44},{p:[0,1.52,1.7],q:[0,1.22,-2],f:43},sm(0,1,k),t);post({ex:1.1});return G}},
 {a:t4,f(t,k,d){G.light('noche',t);fo.visible=false;cG.hide();nG.pose({pose:'head',expr:k>.35?'worried':'thinking',blink:blink(t),look:[-.5,-.2]}).at(.1,0,-2.15);gR.at(-.5,.9,-1.6,1.35,.4,.05*Math.sin(t*2));move({p:[.1,1.55,2.2],q:[0,1.2,-2],f:44},{p:[.05,1.52,1.7],q:[-.02,1.22,-2],f:42},sm(0,1,k),t);post({ex:1.4});return G},over(t,k,d){altimetro(7.3,7.3,pop(d-.2))}},
],sfx:[['impact',.02,.4],['whoosh',P(1)-.3],['impact',P(1)-.1],['ignition',tE,.7],['riser',tE-.1,.7],...EVO.map((e,i)=>['pop',t2+i*(t3-t2)/n]),['ding',t2+(n-1)*(t3-t2)/n],['paper',t3,.8],['amb','taller'],['heart',t4+.2,.7]]}}
