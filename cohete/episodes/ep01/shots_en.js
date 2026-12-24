// Liftoff, episodio 1: los planos de shots.js en inglés.
import base from './shots.js';import {doblar} from '/motor3d/doblar.js';
const v=doblar(base,{
hud:['LIFTOFF',['EPISODE 1/30','GOAL 100 KM']],
hl:['space','promise','Carmen','stars','drawing','face','hundred','kilometers','thirty','you','bottle','cardboard','paper','Paco','liftoff','four','meters','garden','fins'],
palabras:{'1:promesa':'promise','2:diecinueve':'nineteen','2:abuela':'grandma','2:estrellas':'stars','3:dibujo':'drawing','3:niña':'girl','5:tu':'your','5:cien':'hundred','5:kilómetros':'kilometers','6:capítulos':'episodes','6:vosotros':'you','6:cada':'every','7:botella':'bottle','7:cartón':'cardboard','7:cartulina':'craft','8:ríe':'laughs','8:eso':'that','8:Paco':'Paco','9:Tres':'three','9:dos':'two','9:uno':'one','9:despega':'liftoff','10:metros':'meters','10:aterriza':'lands','11:aletas':'fins','11:doblado':'folded','12:MADERA':'WOOD','12:PLÁSTICO':'PLASTIC','14:tu':'your','15:Paco':'Paco'},
textos:{'NICO, 19 años':'NICO, 19','100 KM':'100 KM','TÚ ELIGES LAS PIEZAS':'YOU PICK EVERY PART','¡DESPEGA!':'LIFTOFF!','¡4 METROS!':'4 METERS!','¡Escríbelo en comentarios!':'Write it in the comments!','¡TU VOTO DECIDE!':'YOUR VOTE DECIDES!','MAÑANA':'TOMORROW'}})
export default K=>{const o=v(K);o.shots[12].caps=false;return o}; // el «3» ya está en pantalla: sin subtítulo sobre la boca de Nico
