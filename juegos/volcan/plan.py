"""Línea de tiempo del vídeo completo -> plan.json (la usan completo.js y audio2.py)."""
import json,os
D=json.load(open('voz/dur.json')) if os.path.exists('voz/dur.json') else {}
d=lambda n:D.get(n,2.2)
W=["J J D J L R C J D bJ L D R S J b3 D L bJ R J",
   "J D L J R bD J L F J J D bR L J 3 D R bJ L D",
   "J L D R bJ D J G L J R bD 3 J L D bR J J L D R",
   "D J R L bJ D N J L D J bR 3 L D J bR D J L J D",
   "J D L R bJ 3 D V L J R bD J L J D bR 3 J L D R J"]
GAP=[2.5,2.45,2.4,2.4,2.3];LADO=[1,-1,-1,1];ESP=dict(S=6.4,F=5.6,G=4.6,N=6.6,V=6.8)
EV=[];VO=[];R=[];cnt=dict(J=0,D=0,L=0,R=0,b=0);cuts=[]
def vo(n,t):VO.append([n,round(t,2)])
vo('v0',.35);vo('sitio',2.15);T0=4.9;vo('v1',T0+.1)
ws=[0];t=T0+4.6
var=dict(J=['salta','salta2','salta','otra','salta3'],D=['agacha','agacha2','agacha','agacha3'],L=['izq','izq2'],R=['der','der2'])
for w,seq in enumerate(W):
    for tok in seq.split():
        if tok[0]=='b':   # hueco con ánimo
            vo(f"bien{cnt['b']%3+1}",t-GAP[w]+.55);cnt['b']+=1;t+=.95;tok=tok[1:]
        if tok=='C':cuts.append(['C',round(t-1.2,2),round(t+1.4,2)]);vo('lava',t-1.15);t+=GAP[w]+1.35;continue
        if tok in ESP:
            s=t+.3;e=s+ESP[tok];EV.append(dict(k=tok,t=round(s,2),d=ESP[tok],w=w));n=dict(S='sprint',F='quieto',G='gira',N='nada',V='vuela')[tok]
            vo(n,s-(.2 if tok=='S' else .9));
            if tok=='F':vo('mueve',e-.35)
            else:vo(f"bien{cnt['b']%3+1}",e+.1);cnt['b']+=1
            t=e+3.1;continue
        ks=['J']*3 if tok=='3' else [tok]
        for i,k in enumerate(ks):
            EV.append(dict(k=k,t=round(t+i*1.2,2),w=w,tri=i))
        if tok=='3':vo('tres',t-.3-d('tres'));t+=2.4+GAP[w]+.5
        else:
            n=var[tok][cnt[tok]%len(var[tok])]
            if d(n)>1.35 and EV[-2]['t']>t-2.8:n=var[tok][0]
            cnt[tok]+=1;vo(n,t-.33-d(n));t+=GAP[w]
    if w<4:
        tp=t+6.1;a=tp-6.45;vo('puertas',a);vo('elige',a+2.45);x=a+2.45;EV.append(dict(k='P',t=round(tp,2),w=w,s=LADO[w],n=[round(x+1.8,2),round(x+2.5,2),round(x+3.01,2)],q=round(a,2)))
        r=tp+.2;R.append(round(r,2));ws.append(round(r,2));vo(f'g{w+1}',r+.75);b=r+4.6;vo('respira',max(b,r+.85+d(f'g{w+1}')));vo('suelta',b+2.75);m=r+10.3;vo(f'm{w+2}',m);t=m+d(f'm{w+2}')+2.4
    else:
        t+=.7;EV.append(dict(k='X',t=round(t,2),w=w));vo('ultimo',t-.35-d('ultimo'));X=t
fin=X+1.2;vo('fin',fin+.5);vo('g5',fin+3.4);F=round(fin+3.4+d('g5')+.7,2);vo('duerme',F+.7);vo('adios',F+.7+d('duerme')+1.2);DUR=round(F+.7+d('duerme')+1.2+d('adios')+2.6,1)
VO.sort(key=lambda v:v[1]);sol=[(a,b) for a,b in zip(VO,VO[1:]) if a[1]+d(a[0])>b[1]+.06]
for i,e in enumerate(EV):e['i']=i
json.dump(dict(DUR=DUR,T0=T0,WS=ws,R=R,FIN=round(fin,2),F=F,C=cuts,EV=EV,VO=VO),open('plan.json','w'))
print('dur',DUR,'eventos',len(EV),'mundos',ws,'fin',fin,F,'solapes de voz',[(a[0],round(a[1]+d(a[0])-b[1],2),b[0],b[1]) for a,b in sol])
