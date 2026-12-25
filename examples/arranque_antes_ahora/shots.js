// Arranque «así era / así está» de Tunealo (desde el cap. 24). Mismo encuadre en los dos primeros planos: el cambio se entiende sin sonido.
export default K=>{
const {taller,person,makeCar,look,move,post,label,Puffs,P,E,BASE,spec,sm,out,blink}=K;
const A=taller(),hoy=spec.car.after,v=makeCar(A.s,BASE),h=makeCar(A.s,hoy),leo=person(A.s,'leo',1.4);
// de la chatarra a hoy, pieza a pieza
const pas=[{body:hoy.body,front_door:hoy.front_door,rear_door:hoy.rear_door,rust:false,dents:false,finish:'gloss'},{rims:hoy.rims,hubcap_missing:false,calipers:hoy.calipers},{headlight:hoy.headlight,bumper:hoy.bumper,glass:hoy.glass,fog:hoy.fog},{decal:hoy.decal,number:hoy.number,roof:hoy.roof},{spoiler:hoy.spoiler,stance:hoy.stance,neon:hoy.neon,smoke:false}];
let ac={...BASE};const evo=pas.map(p=>{ac={...ac,...p};return makeCar(A.s,ac)});
const solo=c=>{for(const x of[v,h,...evo])x.hide();c.at(0,0,0,-.95);return c};
const enc=(t,z)=>look([.55,1.5,z],[.3,.62,0],46,t);
const n=evo.length,t0=P(2)-.15,t1=P(3)-.15,paso=t=>Math.min(n-1,Math.floor((t-t0)/(t1-t0)*n*1.12));
return{hud:['TUNEALO',['DÍA 24/30','116 $']],hl:['primer','ahora','elegís','motor'],shots:[
 {a:0,hud:false,f(t,k,d){leo.hide();A.light('dia',t);solo(v).lights(0);v.shake&&v.shake(t,.5);enc(t,8.3-.4*k);post({ex:1.0,sat:.6});return A},over(t,k,d){label('DÍA 1',540,470,190,{k:1,col:'#e8b06a'})}},
 {a:P(1)-.12,hud:false,f(t,k,d){A.light('noche',t);solo(h).lights(1).neon(1);enc(t,8.0-.6*sm(0,1,k));post({ex:1.45,fl:.6*Math.max(0,1-d/.14)});return A},over(t,k,d){label('AHORA',540,470,190,{k:Math.min(1,d/.14),col:'#8fe39a'})}},
 {a:t0,f(t,k,d){A.light('calido',t);const i=paso(t);solo(evo[i]).at(0,0,0,-1.0+.35*k);if(i>2)evo[i].lights(.8);look([.45,1.65,8.2],[.2,.62,0],46,t);post({ex:1.05});return A},over(t){const i=paso(t);label(['PINTURA','LLANTAS','FAROS','FRANJAS','ALERÓN'][i],540,470,130,{k:1,col:'#ffd23f'})}},
 {a:t1,f(t,k,d){A.light('noche',t);solo(h).lights(1).neon(1);leo.pose({pose:'hips',expr:'proud',blink:blink(t)}).at(-1.05,0,1.45);move({p:[-.1,1.35,8.4],q:[.1,.75,0],f:46},{p:[.1,1.35,7.7],q:[.1,.75,0],f:46},sm(0,1,k),t);post({ex:1.4});return A}},
],sfx:[['amb','taller'],['engine',.05,.4],['impact',P(1)-.1],...[0,1,2,3,4].map(i=>['ratchet',t0+i*(t1-t0)/n/1.12,.6]),['riser',P(3)-.4]]}}
