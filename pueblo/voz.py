"""python3 voz.py pNN es|en [clips a rehacer…] → pNN/voz_LANG/*.wav, dur.json y ali.json (instante real de cada palabra)."""
import sys,json,os,re,glob,difflib,subprocess;R=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,R+'/../engine')
import numpy as np,soundfile as sf,sherpa_onnx as so
ep,lg=sys.argv[1:3];only=sys.argv[3:];d=f'{R}/{ep}/voz_{lg}';os.makedirs(d,exist_ok=True);G=json.load(open(f'{R}/{ep}/guion_{lg}.json'))
M={'es':'sherpa-onnx-nemo-fast-conformer-ctc-es-1424','en':'sherpa-onnx-nemo-ctc-en-conformer-small'}[lg];md=f'{R}/../models/{M}'
if not glob.glob(md+'/**/model*.onnx',recursive=True):
    os.makedirs(md,exist_ok=True);subprocess.run(f'curl -sSL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{M}.tar.bz2 | tar xj -C {md} --strip-components=1',shell=True,check=True)
mf=sorted(glob.glob(md+'/**/model*.onnx',recursive=True),key=lambda f:'int8' in f)[0];rec=so.OfflineRecognizer.from_nemo_ctc(model=mf,tokens=glob.glob(md+'/**/tokens.txt',recursive=True)[0])
lee=lambda f:json.load(open(f)) if os.path.exists(f) else {}
D=lee(d+'/dur.json');A=lee(d+'/ali.json');k=None
for n,x,_ in G:
    f=f'{d}/{n}.wav'
    if not os.path.exists(f) or n in only:
        if k is None:import tts;k=tts.load()
        a,sr=k.create(x,voice='JOVEN',lang=lg);s=k._score(a,x,lg);i=np.where(abs(a)>.01)[0];a=a[max(0,i[0]-300):i[-1]+900];sf.write(f,a,sr)
        if s<.8:print('REVISA',n,round(s,2))
    a,sr=sf.read(f);D[n]=round(len(a)/sr,3);s=rec.create_stream();s.accept_waveform(sr,a);rec.decode_stream(s);H=[]
    for q,t in zip(s.result.tokens,s.result.timestamps):
        if q[0] in ' ▁' or not H:H.append([q.strip(' ▁'),t])
        else:H[-1][0]+=q
    lim=lambda w:re.sub(r"[^\w']",'',w).lower();P=[lim(w) for w in x.split()];Hh=[lim(h[0]) for h in H];m={}
    if len(P)==len(H):m={i:round(h[1],2) for i,h in enumerate(H)}
    else:
        for b in difflib.SequenceMatcher(None,P,Hh).get_matching_blocks():
            for i in range(b.size):m[b.a+i]=round(H[b.b+i][1],2)
    A[n]=m;print(n,D[n],f'{len(m)}/{len(P)}',s.result.text,flush=True)
    json.dump(D,open(d+'/dur.json','w'));json.dump(A,open(d+'/ali.json','w'))
print('FIN')
