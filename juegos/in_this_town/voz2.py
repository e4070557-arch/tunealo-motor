import sys;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
k=tts.load()
for n,x in [('huss_a','Huss, huss, huss!'),('huss_b','Husss!'),('huss_c','Huss. Huss. Huss. Huss.'),('k1n','Please. Somebody. Turn the captions off!'),('k1m','Please! Somebody! Turn the captions... off!')]:
    a,sr=k.create(x,voice='JOVEN',lang='en');sf.write(f'voz/{n}.wav',a,sr);print(n,round(len(a)/sr,2),round(k._score(a,x,'en'),2),flush=True)
print('FIN')
