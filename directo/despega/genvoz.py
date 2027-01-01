import sys,json,os,subprocess
sys.path.insert(0,'/home/claude/tunealo-motor/engine');os.chdir('/home/claude/tunealo-motor/engine')
import tts,numpy as np,soundfile as sf;k=tts.load();O='/home/claude/live/voz/'
for c,L in json.load(open('/home/claude/live/frases.json')).items():
    for i,x in enumerate(L):
        f=f'{O}{c}_{i}'
        if os.path.exists(f+'.mp3'):continue
        a,sr=k.create(x,voice='JOVEN',lang='es');s=k._score(a,x,'es');j=np.where(abs(a)>.01)[0];a=a[max(0,j[0]-300):j[-1]+900];sf.write(f+'.wav',a,sr)
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f+'.wav','-af','loudnorm=I=-16:TP=-1.5,aresample=44100','-ac','1','-b:a','96k',f+'.mp3'],check=True);print(c,i,round(len(a)/sr,1),round(s,2),'REVISA' if s<.8 else '',flush=True)
print('FIN',flush=True)
