# limpia, mide la dicción y convierte; lo que no se entienda va a repetir.json
import sys,json,os
sys.path.insert(0,'/home/claude/tunealo-motor/engine');os.chdir('/home/claude/tunealo-motor/engine')
import tts,numpy as np,soundfile as sf,subprocess
k=tts.load();L='/home/claude/live/';mal=[];ok=0;H=json.load(open(L+'notas.json')) if os.path.exists(L+'notas.json') else {}
for q in json.load(open(L+'lista.json')):
    n=os.path.basename(q['out'])[:-4]
    if not os.path.exists(q['out']):continue
    t=os.path.getmtime(q['out'])
    if H.get(n,{}).get('t')!=t:
        a,sr=sf.read(q['out'],dtype='float32');on=np.where(abs(a)>.01)[0]
        if not len(on):H[n]=dict(t=t,s=0,r=0,o='',x=q['text'])
        else:
            a=a[max(0,on[0]-sr//50):on[-1]+sr//25];b=tts._resample(a,sr,tts.SR);s=k._score(b,q['text'],'es');H[n]=dict(t=t,s=round(s,3),r=round(len(a)/sr/len(q['text']),3),o=k.heard,x=q['text'])
            f=L+'voz/'+n;sf.write(f+'.wav',a,sr);subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f+'.wav','-af','loudnorm=I=-16:TP=-1.5,aresample=44100','-ac','1','-b:a','64k',f+'.mp3'],check=True)
    h=H[n]
    if h['s']<.86 or not .04<h['r']<.13:mal.append(q);print('REVISA',n,h['s'],h['r'],h['x'],'|',h['o'])
    else:ok+=1
json.dump(H,open(L+'notas.json','w'),ensure_ascii=False);json.dump(mal,open(L+'repetir.json','w'));print('bien',ok,'mal',len(mal))
