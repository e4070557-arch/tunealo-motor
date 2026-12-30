// Tendencia 3 en inglés: los planos de shots.js.
import base from './shots.js';import {doblar} from '/motor3d/doblar.js';
const id=o=>Object.fromEntries(o.map(x=>[x,x]));
export default doblar(base,{hud:['THEORY',['STRANGER THINGS','SPOILERS']],
hl:['powers','switched','off','mystery','gate','gone','speakers','blasting','mind','goodbye','illusion','fake','real','believe','hole','hurt','creators','you'],
palabras:{'0:apagados':'off','1:misterio':'mystery','1:cumple':'turned','2:desaparece':'vanishes','2:todos':'everybody','3:altavoces':'speakers','3:apagaban':'shut','4:sonando':'blasting','5:entra':'gets','5:mente':'mind','5:despide':'says','6:cómo':'how','7:versión':'version','8:ilusión':'illusion','8:desapareció':'vanished','8:falsa':'fake','8:verdad':'real','8:escapó':'escaped','9:sabe':'know','9:elige':'chooses','10:fallo':'hole','10:herida':'hurt','11:creadores':'creators','11:aclaran':'clear','11:manos':'you','12:VIVA':'ALIVE','12:NO':'NOT','13:fíjate':'mind'},
textos:id(['THE FINALE','1 YEAR LATER','SPEAKERS','SWITCHED ON!','IN HIS MIND','18 MONTHS LATER','THE ILLUSION','FAKE!','SHE ESCAPED?','HE BELIEVES','THE HOLE','YOU DECIDE','Write it in the comments!'])});
