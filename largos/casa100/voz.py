import sys,json,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(a1="Esta es tu casa, hoy.",a2="Y esta es la misma casa, dentro de cien años.",a3="¿Qué le ha pasado? Vamos a verlo desde el principio.",
b1="Un día cierras la puerta, y no vuelves nunca más.",c1="Primera semana. Se va la luz, la nevera se apaga, y lo que hay dentro empieza a tener vida propia.",
d1="Primer mes. Llegan los nuevos inquilinos: moscas, hormigas... y Manolo.",e1="Primer año. El jardín se come el camino.",
f1="Pero nada de esto puede con tu casa.",f2="Lo que la va a derrumbar es mucho más pequeño.",f3="Una gota.")
D={};k=tts.load()
for n,x in L.items():
    a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
