# junta los clips en voz.mp3 y escribe voces.js
import json,os,re
V=json.load(open('frases2.json'));b=b'';T={}
for c,l in V.items():
    for i in range(len(l)):
        d=open(f'voz/{c}_{i}.mp3','rb').read();T[f'{c}_{i}']=[len(b),len(b)+len(d)];b+=d
open('juego/voz.mp3','wb').write(b)
open('juego/voces.js','w').write('// Frases por tema y dónde empieza y acaba cada una dentro de voz.mp3.\nexport default '+json.dumps({c:len(l) for c,l in V.items()})+';\nexport const TROZO='+json.dumps(T)+';\n')
print(len(T),'frases',round(len(b)/1e6,1),'MB')
