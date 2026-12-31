import sherpa_onnx as so,soundfile as sf,json,re,difflib
import glob
r=so.OfflineRecognizer.from_nemo_ctc(model=[x for x in glob.glob('asr/model*.onnx') if 'int8' not in x][0],tokens='asr/tokens.txt')
W={}
for n,x,q in json.load(open('guion.json')):
    if n in('g2','g3','g4'):continue
    a,sr=sf.read(f'voz/{n}.wav');s=r.create_stream();s.accept_waveform(sr,a);r.decode_stream(s);R=s.result
    H=[]
    for k,t in zip(R.tokens,R.timestamps):
        if k[0] in' ▁' or not H:H.append([k.strip(' ▁'),t])
        else:H[-1][1:]=[H[-1][1]];H[-1][0]+=k
    G=[re.sub(r"[^\w']",'',w).lower() for w in x.split()]
    m={}
    for b in difflib.SequenceMatcher(None,G,[h[0] for h in H]).get_matching_blocks():
        for i in range(b.size):m[b.a+i]=round(H[b.b+i][1],2)
    W[n]=m;print(n,len(m),'/',len(G),' '.join(f'{h[0]}@{h[1]:.2f}' for h in H))
json.dump(W,open('ali.json','w'))
