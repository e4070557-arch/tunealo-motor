// Versión en inglés de un vídeo a partir de su shots.js: mismos planos, otras palabras. Ver OPERACION_COHETE.md §6.
// export default doblar(base,{palabras:{'9:tres':'three'},textos:{'MAÑANA':'TOMORROW'},hud:[...],hl:[...]})
// palabras: «frase:palabra española» -> palabra inglesa de esa misma frase. textos: rótulos de label(). Si falta algo, error.
const nk=s=>s.toLowerCase().normalize('NFD').replace(/[^\p{L}\p{N}]/gu,'');
export const doblar=(base,o)=>K=>{
const pal={},txt=o.textos||{};for(const[k,v]of Object.entries(o.palabras||{})){const[i,w]=k.split(':');pal[i+':'+nk(w)]=v}
const P=(i,w)=>{if(typeof w!='string')return K.P(i,w);const v=pal[i+':'+nk(w)];if(v===undefined)throw new Error(`doblar: falta la palabra '${i}:${w}'`);return K.P(i,v)};
const label=(t,...a)=>{const v=txt[t]??(/[\p{L}]/u.test(t)?undefined:t);if(v===undefined)throw new Error(`doblar: falta el texto '${t}'`);return K.label(v,...a)};
return{...base({...K,P,label}),hud:o.hud,hl:o.hl}};
