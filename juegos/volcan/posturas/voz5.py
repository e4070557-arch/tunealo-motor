import sys,json,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(p_hook="¡Pon la postura, o te aplasta!",p_bolita="¡Bolita!",p_otro="¡Al otro lado!")
D=json.load(open('voz/dur.json'));k=tts.load()
for n,x in L.items():
    pass
    a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
