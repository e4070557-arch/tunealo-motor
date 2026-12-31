import sys,json,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(q1="¿Qué prefieres? ¿Cabeza gigante, o brazos de tres metros?",q2="¿Que llueva pizza, o que nieve helado?",q3="¿Volar a un palmo del suelo, o correr rapidísimo, pero solo hacia atrás?",q4="¿Ser diminuto, o ser gigante?",q5="¿Un millón de euros, pero una gallina te sigue siempre… o nada?",cta="¡Escribe tus cinco letras!")
D={};k=tts.load()
for n,x in L.items():
    if n in D and os.path.exists(f'voz/{n}.wav'):continue
    a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
