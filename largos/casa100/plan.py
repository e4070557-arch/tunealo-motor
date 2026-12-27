import json,os
D=json.load(open('voz/dur.json')) if os.path.exists('voz/dur.json') else {}
E=dict(a1=1.6,a2=2.9,a3=3.2,b1=3,c1=6.6,d1=5,e1=3.1,f1=2.2,f2=2.9,f3=.8);d=lambda n:D.get(n,E[n])
P=[];VO=[];t=0
def pl(n,dur,**k):
    global t
    P.append(dict(n=n,a=round(t,3),b=round(t+dur,3),**k));t+=dur
def vo(n,x):VO.append([n,round(x,3)])
vo('a1',t+.25);pl('hoy',d('a1')+.4)
vo('a2',t+.05);pl('cien',d('a2')+.65)
vo('a3',t+.05);pl('rebob',max(3.5,d('a3')+.35))
vo('b1',t+.15);pl('adios',d('b1')+.6,fl=.5)
vo('c1',t+.2);pl('nevera',d('c1')+.9,fl=.5)
m=.2+d('d1')*.87;vo('d1',t+.2);pl('manolo',d('d1')+1.3,fl=.5,m=round(m,2))
vo('e1',t+.2);pl('jardin',d('e1')+.6,fl=.5)
vo('f1',t+.15);pl('puede',d('f1')+.35)
vo('f2',t+.1);pl('teja',d('f2')+.35)
pl('gota',3.3,neg=2.7);vo('f3',P[-1]['a']+1.72)
json.dump(dict(DUR=round(t,2),P=P,VO=VO),open('plan.json','w'));print(round(t,2),[(p['n'],p['a']) for p in P],VO)
