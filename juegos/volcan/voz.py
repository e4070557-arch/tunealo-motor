import sys,json,re,os;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import numpy as np,soundfile as sf,tts
L=dict(v0="¡El volcán ha despertado!",v1="¡Corre con Chispa! ¡Corre, corre, corre!",salta="¡Salta!",otra="¡Otra vez! ¡Salta!",agacha="¡Agáchate!",izq="¡A la izquierda!",der="¡A la derecha!",lava="¡Uy! ¡La lava está muy cerca!",puertas="¡Dos puertas! ¿La roja o la azul?",elige="¡Salta hacia la tuya! ¡Tres, dos, uno!",azul="¡Era la azul! ¡Bienvenido al mundo de hielo!",tres="¡Tres saltos seguidos!",ultimo="¡Último salto! ¡El más grande!",fin="¡Lo has conseguido! ¡Choca esos cinco!",cierre="¿Te atreves con los cinco mundos?")
k=tts.load();D={}
for n,x in L.items():
    a,sr=k.create(x,voice='JOVEN',lang='es');i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f'voz/{n}.wav',a,sr);D[n]=round(len(a)/sr,2);print(n,D[n],flush=True);json.dump(D,open('voz/dur.json','w'))
