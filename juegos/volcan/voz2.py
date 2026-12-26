import sys,json,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(sitio="¡Haz sitio, que vamos a correr!",salta2="¡Salta, salta!",salta3="¡Arriba!",agacha2="¡Cuidado con la cabeza!",agacha3="¡Abajo, abajo!",izq2="¡Izquierda!",der2="¡Derecha!",
bien1="¡Muy bien!",bien2="¡Eres genial!",bien3="¡Qué rápido!",
sprint="¡La lava! ¡Corre más rápido! ¡Más, más, más!",quieto="¡Quieto como una estatua!",mueve="¡Ya! ¡A correr!",gira="¡Gira como un tornado!",nada="¡Nada, nada! ¡Mueve los brazos!",vuela="¡Abre los brazos y vuela!",
g1="¡Era la azul! ¡La gema de fuego es tuya!",g2="¡Era la roja! ¡La gema de hielo es tuya!",g3="¡Era la roja! ¡La gema de caramelo es tuya!",g4="¡Era la azul! ¡La gema del mar es tuya!",
respira="Ahora, respira hondo.",suelta="Y suelta el aire.",
m2="¡Mundo de hielo! ¡Cuidado, que resbala!",m3="¡Mundo de chuches! ¡Qué hambre!",m4="¡Al fondo del mar! ¡Vamos con los peces!",m5="¡El último mundo! ¡Nos vamos al espacio!",
g5="¡Y la gema del espacio! ¡Ya tienes las cinco!",duerme="¡Mira! ¡El volcán se ha dormido!",adios="¿Jugamos otra vez? ¡Hasta pronto!")
D=json.load(open('voz/dur.json'));k=tts.load()
for n,x in L.items():
    if n in D and os.path.exists(f'voz/{n}.wav'):continue
    a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],round(s,2),flush=True);json.dump(D,open('voz/dur.json','w'))
print('FIN')
