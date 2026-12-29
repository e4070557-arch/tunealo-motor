import sys,json,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(p_hook="¡Pon la postura, o te aplasta el muro!",p_estrella="¡Estrella!",p_avion="¡Avión!",p_coja="¡A la pata coja!",p_maria="Si tu nombre es María, ¡comenta!",p_bolita="¡Hazte bolita!",p_lado="¡Inclínate!",p_rapido="¡Y ahora, más rápido!",p_raton="¿Y por esta? ¿Cómo pasas tú?")
D=json.load(open('voz/dur.json'));k=tts.load()
for n,x in L.items():
    if n in D and os.path.exists(f'voz/{n}.wav'):continue
    a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
