// Liftoff, episodio 3: los planos de shots.js en inglés.
import base from './shots.js';import {doblar} from '/motor3d/doblar.js';
const chapas=['EPISODE 3/30','RECORD 4 M'];
const doblado=doblar(base,{
hud:['LIFTOFF',chapas],
hl:['satellites','antenna','notebook','Nico','Carmen','space','hundred','kilometers','thirty','you','nose','fins','everything','seven','colander','meters','record','twice','clouds','paint','math'],
palabras:{'0:satélites':'satellites','1:antenas':'antenna','1:y':'and','2:prometió':'promised','2:al':5,'2:cien':'hundred','3:treinta':'thirty','3:capítulos':'episodes','3:vosotros':'you','4:primera':'first','4:una':'one','4:frase':'sentence','4:punta':'nose','4:aletas':'fins','4:lo':'are','5:CONE':'CONE','5:elegisteis':'viewers','5:aletas':'fins','5:aguantan':'strong','5:punta':'nose','5:Y':'And','5:siete':'seven','5:uno':'one','6:colador':'colander','6:por':'case','7:dos':'two','7:uno':'one','7:despega':'liftoff','8:metros':'meters','8:casi':'almost','8:doble':'high','9:nubes':'clouds','9:cohete':'even','9:se':'see','9:ve':'rocket','10:RED':'RED','10:pintarlo':'paint','10:WHITE':'WHITE','10:o':'or','11:RED':'RED','11:WHITE':'WHITE','12:tu':'your','12:puede':'can','13:Nico':'Nico','13:hace':'does','13:cuentas':'math','13:que':6,'13:gustar':'answer'},
textos:Object.fromEntries([['¡CONE!','CONE!'],...['BEEP… BEEP…','CARMEN, back then','NICO, 19','100 KM','EPISODE 3 OF 30','YOU ARE IN CHARGE!','LIFTOFF!','7 METERS!','NEW RECORD!','WHERE IS IT?','Write it in the comments!','YOUR VOTE DECIDES!','TOMORROW'].map(t=>[t,t])])});
export default K=>{const v=doblado(K),t7=K.P(8,'meters');v.shots.forEach(s=>{const f=s.f;s.f=(t,k,d)=>{chapas[1]=t>t7?'RECORD 7 M':'RECORD 4 M';return f(t,k,d)}});v.shots.at(-1).capY=1590;v.shots[19].capY=1598;return v};
