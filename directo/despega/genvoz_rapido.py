"""Graba en lotes: python lote_worker.py TAMANO SEMILLA lista.json  (lista: [{text,out}])"""
import json,os,sys,time,torch,numpy as np,soundfile as sf
torch.set_num_threads(2)
from qwen_tts import Qwen3TTSModel
ref='/home/claude/tunealo-motor/engine/voces/f_joven'
m=Qwen3TTSModel.from_pretrained('/home/claude/qwen/base',dtype=torch.bfloat16,device_map='cpu',attn_implementation='sdpa')
import torch.ao.nn.quantized.dynamic as qd
from torch.ao.quantization import per_channel_dynamic_qconfig
class FL(torch.nn.Module):
    def __init__(s,l):
        super().__init__();s.w=l.weight.detach().float();s.b=l.bias.detach().float() if l.bias is not None else None;s.weight=torch.empty(0,dtype=torch.bfloat16)
    def forward(s,x):return torch.nn.functional.linear(x.float(),s.w,s.b).to(x.dtype)
class QL(torch.nn.Module):
    def __init__(s,l):
        super().__init__();f=torch.nn.Linear(l.in_features,l.out_features,l.bias is not None);f.weight=torch.nn.Parameter(l.weight.float());f.bias=torch.nn.Parameter(l.bias.float()) if l.bias is not None else None
        f.qconfig=per_channel_dynamic_qconfig;s.q=qd.Linear.from_float(f);s.weight=torch.empty(0,dtype=torch.bfloat16)
    def forward(s,x):return s.q(x.float()).to(x.dtype)
def cambia(mod,ruta=''):
    n=0
    for k,c in list(mod.named_children()):
        if isinstance(c,torch.nn.Linear) and '.layers.' in ruta+'.'+k:setattr(mod,k,(FL if k=='down_proj' or 'predictor' in ruta else QL)(c));n+=1
        else:n+=cambia(c,ruta+'.'+k)
    return n
if os.environ.get('INT8','1')=='1':print('comprimidas',cambia(m.model.talker,'talker'),flush=True)
pr=m.create_voice_clone_prompt(ref_audio=ref+'.flac',ref_text=open(ref+'.txt',encoding='utf-8').read().strip())
N,KEEP=int(pr[0].ref_code.shape[0]),25
tk=m.model.speech_tokenizer;d0=tk.decode
def decode(items,*a,**k):
    w=[];sr=None
    for x in items:
        c=x['audio_codes'];y,sr=d0([{'audio_codes':c[N-KEEP:]}],*a,**k);y=y[0];w.append(np.concatenate([np.zeros(round(len(y)/(c.shape[0]-N+KEEP)*(N-KEEP)),y.dtype),y]))
    return w,sr
tk.decode=decode
B,S=int(sys.argv[1]),int(sys.argv[2]);Q=[q for q in json.load(open(sys.argv[3])) if not os.path.exists(q['out'])];Q.sort(key=lambda q:len(q['text']));L0=int(sys.argv[4]) if len(sys.argv)>4 else 10**9
for i in range(0,min(len(Q),L0),B):
    q=Q[i:i+B];t=time.time();torch.manual_seed(S+i)
    w,sr=m.generate_voice_clone(text=[x['text'] for x in q],language=['Spanish']*len(q),voice_clone_prompt=pr*len(q) if len(pr)==1 else pr,max_new_tokens=int(60+max(len(x['text']) for x in q)*2.2))
    for x,a in zip(q,w):sf.write(x['out']+'.part.wav',a,sr);os.replace(x['out']+'.part.wav',x['out'])
    print(i+len(q),'/',len(Q),round(time.time()-t),'s',[round(len(a)/sr,1) for a in w],flush=True)
print('FIN',flush=True)
