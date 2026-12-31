import sys;sys.path.insert(0,'/home/claude/tunealo-motor/engine')
import soundfile as sf,tts
k=tts.load()
for i in range(3):
    a,sr=k.create(['Hustle! Hustle! Hustle!','Hustle! Hustle!','Hustle, hustle, hustle!'][i],voice='JOVEN',lang='en');sf.write(f'voz/hustle{i}.wav',a,sr)
print('FIN')
