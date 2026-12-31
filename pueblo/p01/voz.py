import sys,json;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
C=json.load(open('guion.json'));k=tts.load();D={}
for n,x,q in C:
    if n in('g3','g4'):continue
    a,sr=k.create(x,voice='JOVEN',lang='en');s=k._score(a,x,'en');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
