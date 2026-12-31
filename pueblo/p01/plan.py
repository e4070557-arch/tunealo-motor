import json,re
C=json.load(open('guion.json'));D=json.load(open('voz/dur.json'));D['g3']=D['g4']=D['g2'];AL=json.load(open('ali.json'));V=1.06  # velocidad de la voz
# pausa tras cada frase
P=dict(a1=.55,a2=.8,b1=.75,b2=.3,c1=.75,c2=.3,d1=.8,d2=.35,e1=.85,e2=.35,f1=.3,f2=.35,g1=.25,g2=.32,g3=.3,g4=1.0,h1=.25,h2=.45,i1=1.0,i2=.45,j1=1.15,j2=.5,k1=.05,k2=.85)
t=.05;cl=[];pal=[]
for n,x,q in C:
    d=D[n]/V;w=re.findall(r"[\w'’-]+[.,?!]*",x);pes=[len(re.sub(r'\W','',a))+1.6+(2.5 if a[-1] in '.,?!' and i<len(w)-1 else 0) for i,a in enumerate(w)];s=sum(pes);u=t;L=[]
    for a,p in zip(w,pes):L.append([a,u]);u+=d*p/s
    m={int(i):t+v/V for i,v in AL.get(n,{}).items()}
    if m:  # tiempos reales; lo que falte, interpolado
        for i in range(len(L)):
            if i in m:L[i][1]=m[i];continue
            a=max([j for j in m if j<i],default=None);b=min([j for j in m if j>i],default=None)
            x0=m[a] if a is not None else t;x1=m[b] if b is not None else t+d;i0=a if a is not None else -1;i1=b if b is not None else len(L)
            L[i][1]=x0+(x1-x0)*(i-i0)/(i1-i0)
    k=L[-1][1]
    if n=='j2':k=None
    for i,(a,b) in enumerate(L):
        f=L[i+1][1] if i<len(L)-1 else t+d+min(P[n],.9 if q else .25)
        last=i==len(L)-1;pal.append(dict(t=round(b,3),f=round(f,3),w=(q if (q and last) else re.sub(r'[.,]','',a).upper()),k=1 if (q and last) else 0))
    cl.append(dict(n=n,a=round(t,3),b=round(t+d,3),d=round(d,3),k=round(L[-1][1],3)));t+=d+P[n]
json.dump(dict(DUR=round(t,2),clips=cl,pal=pal,V=V),open('plan.json','w'));print(round(t,2),[(c['n'],c['a'],c['k']) for c in cl])
