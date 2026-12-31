"""python3 plan.py pNN LANG → pNN/plan_LANG.json (tiempos de cada frase y palabra). guion: [clip, frase, pausa, palabra que cambia (opcional)]."""
import json,re,sys,os
R=os.path.dirname(os.path.abspath(__file__));ep,lg=sys.argv[1:3];DR=f"{R}/{ep}";C=json.load(open(f"{DR}/guion_{lg}.json"));D=json.load(open(f"{DR}/voz_{lg}/dur.json"));AL=json.load(open(f"{DR}/voz_{lg}/ali.json"));V=1.06  # la voz va un 6 % más rápida y aguda
t=.05;cl=[];pal=[]
for n,x,pa,*q in C:
    q=q[0] if q else None
    d=D[n]/V;w=re.findall(r"[¿¡]?[\w'’-]+[.,?!:]*",x);pes=[len(re.sub(r'\W','',a))+1.6+(2.5 if a[-1] in '.,?!:' and i<len(w)-1 else 0) for i,a in enumerate(w)];s=sum(pes);u=t;L=[]
    for a,p in zip(w,pes):L.append([a,u]);u+=d*p/s
    m={int(i):t+v/V for i,v in AL.get(n,{}).items()}
    if m:  # tiempos reales; lo que falte, interpolado
        for i in range(len(L)):
            if i in m:L[i][1]=m[i];continue
            a=max([j for j in m if j<i],default=None);b=min([j for j in m if j>i],default=None)
            x0=m[a] if a is not None else t;x1=m[b] if b is not None else t+d;i0=a if a is not None else -1;i1=b if b is not None else len(L)
            L[i][1]=x0+(x1-x0)*(i-i0)/(i1-i0)
    k=L[-1][1]
    for i,(a,b) in enumerate(L):
        f=L[i+1][1] if i<len(L)-1 else t+d+min(pa,.9 if q else .25)
        last=i==len(L)-1;pal.append(dict(t=round(b,3),f=round(f,3),w=(q if (q and last) else re.sub(r'[.,:]','',a).upper()),k=1 if (q and last) else 0))
    cl.append(dict(n=n,a=round(t,3),b=round(t+d,3),d=round(d,3),k=round(L[-1][1],3),p=[round(b,3) for _,b in L]));t+=d+pa
json.dump(dict(DUR=round(t,2),clips=cl,pal=pal,V=V),open(f'{DR}/plan_{lg}.json','w'));print(round(t,2),[(c['n'],c['a'],c['k']) for c in cl])
