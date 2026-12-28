// Tendencia 2 en inglés: los planos de shots.js.
import base from './shots.js';import {doblar} from '/motor3d/doblar.js';
const id=o=>Object.fromEntries(o.map(x=>[x,x]));
export default doblar(base,{hud:['THEORY',['HOME ALONE','SPOILERS']],
hl:['Kevin\'s','ticket','trash','milk','napkins','extra','power','alarm','clocks','eleven','neighbor\'s','airport','purpose','theory','accident'],
palabras:{'1:nadie':'nobody','2:derrama':'spills','3:tira':'throws','4:Kevin':"Kevin's",'5:segundo':'second','6:luz':'power','6:despertadores':'alarm','6:suenan':'go','7:cuentan':'count','7:once':'eleven','8:vecino':"neighbor's",'9:nadie':'nobody','9:ningún':'spare','9:billete':'ticket','10:aposta':'purpose','11:teoría':'theory','12:ACCIDENTE':'ACCIDENT','12:APOSTA':'PURPOSE','13:mira':'keep'},
textos:id(['HOME ALONE','DID YOU SEE IT?','+1 second','Zzz...','THE NEIGHBOR','NONE LEFT OVER','ON PURPOSE?','JUST A THEORY','Write it in the comments!'])});
