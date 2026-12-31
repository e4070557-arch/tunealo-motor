"""python3 oye.py pNN LANG → qué se entiende de cada frase con música y efectos encima."""
import sherpa_onnx as so,soundfile as sf,json,sys,glob,os
R=os.path.dirname(os.path.abspath(__file__));ep,lg=sys.argv[1:3];md=R+'/../models/'+{'es':'sherpa-onnx-nemo-fast-conformer-ctc-es-1424','en':'sherpa-onnx-nemo-ctc-en-conformer-small'}[lg]
f=sorted(glob.glob(md+'/**/model*.onnx',recursive=True),key=lambda f:'int8' in f)[0]
r=so.OfflineRecognizer.from_nemo_ctc(model=f,tokens=glob.glob(md+'/**/tokens.txt',recursive=True)[0]);x,sr=sf.read(f'{R}/{ep}/mix_{lg}.wav');x=x.mean(1)
for c in json.load(open(f'{R}/{ep}/plan_{lg}.json'))['clips']:
    s=r.create_stream();s.accept_waveform(sr,x[max(0,int((c['a']-.1)*sr)):int((c['b']+.05)*sr)]);r.decode_stream(s);print(c['n'],s.result.text)
