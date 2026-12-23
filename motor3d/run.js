// Carga el vídeo (?dir=/episodes/ep21&lang=es): spec, timing y shots_LANG.js (o shots.js) y expone window.frame(t).
import * as K from './motor.js';
const q=new URLSearchParams(location.search),dir=q.get('dir'),lang=q.get('lang')||'es',J=f=>fetch(f).then(r=>r.ok?r.json():null);
const spec=await J(`${dir}/spec_${lang}.json`),tm=await J(`${dir}/timing_${lang}.json`)||{phrases:[],words:[],duration:10};
const nk=s=>s.toLowerCase().normalize('NFD').replace(/[^\p{L}\p{N}]/gu,'');
/** P(i) inicio de la frase i; P(i,'palabra') o P(i,n) inicio de esa palabra; E(i) final de la frase */
const P=(i,w)=>{const ph=tm.phrases[i];if(w===undefined)return ph[0];const tk=ph[2].split(/\s+/);let n=w;if(typeof w=='string'){n=tk.findIndex(x=>nk(x)==nk(w));if(n<0)throw new Error(`frase ${i}: no está la palabra «${w}» en «${ph[2]}»`)}const base=tm.phrases.slice(0,i).reduce((a,p)=>a+p[2].split(/\s+/).length,0);return tm.words[base+n][1]},E=i=>tm.phrases[i][1];
let mod;try{mod=await import(`${dir}/shots_${lang}.js`)}catch(e){if(!/fetch|import/i.test(e.message))throw e;mod=await import(`${dir}/shots.js`)}
const V=mod.default({...K,spec,tm,P,E,D:tm.duration});const S=V.shots;S.forEach((s,i)=>{if(i&&!(s.a>S[i-1].a))throw new Error(`plano ${i}: empieza en ${s.a}, antes que el anterior (${S[i-1].a})`)});if(S[0].a!==0)throw new Error('el primer plano tiene que empezar en 0');
K.buildCaps(tm,V.hl||[],V.capY||{});window.cuts=S.map(s=>s.a);window.sfx=V.sfx||[];window.dur=tm.duration;window.phrases=tm.phrases;
window.frame=(t,qual=.93,clean=false)=>{let i=S.length-1;while(S[i].a>t+1e-6)i--;const s=S[i],b=S[i+1]?.a??tm.duration;K.post({});const sc=s.f(t,(t-s.a)/(b-s.a),t-s.a);K.draw(sc.s||sc,t);const g=K.g2;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.drawImage(K.rd.domElement,0,0);if(!clean){if(s.over)s.over(t,(t-s.a)/(b-s.a),t-s.a);if(V.hud&&s.hud!==false)K.hud(...V.hud);if(s.caps!==false)K.captions(t,s.capY||V.capYdef||1500)}return K.o2.toDataURL('image/jpeg',qual)};
window.ready=true;
