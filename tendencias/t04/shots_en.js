// Tendencia 4 en inglés: los planos de shots.js.
import base from './shots.js';import {doblar} from '/motor3d/doblar.js';
const id=o=>Object.fromEntries(o.map(x=>[x,x]));
export default doblar(base,{hud:['THEORY',['DOOMSDAY','SPOILERS']],
hl:["nobody's",'Latveria','army','neighbor','everybody','destroyed','extras',"Namor's",'Fantastic',"Four's",'people','defend','hiding','mistake','tyrant','boss','creepiest','empty','purpose','Doom','comments'],
palabras:{'0:nadie':"nobody's",'2:Latveria':'Latveria','3:ejército':'army','4:vecino':'neighbor','4:Dónde':'So','6:destruidos':'destroyed','6:otro':'another','6:Spider-Man':"Spider-Man's",'6:tampoco':'you','7:pueblo':"Namor's",'7:submarino':'underwater','7:mundo':'Fantastic','7:Cuatro':"Four's",'8:dañados':'damaged','8:gente':'people','9:fallo':'mistake','9:tirano':'tyrant','9:quién':'nobody','10:idea':'idea','10:vacío':'empty','11:Secret':'Secret','12:FALLO':'MISTAKE','12:APOSTA':'ON','13:busca':'look','13:vuelves':'watch'},
textos:id(['NEIGHBORS: 0','WHERE ARE THEY?',"THE X-MEN'S WORLD","ANOTHER SPIDER-MAN'S",'PEOPLE!','HERE TOO','WHO DOES HE RULE?',"IT'S ALL FAKE!",'Tell me in the comments!'])});
