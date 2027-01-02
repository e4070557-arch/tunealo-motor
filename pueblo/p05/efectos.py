import sys,os;sys.path[0]=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from sonido import *
voz();es=lg=='es';w=lambda n,a,b:W(n,a if es else b)
wp=W('b1',-1);wz=W('b7',0);wf=W('c1',-1);wc=W('e1',-1);s0=Z('d1')+.4;sm1=s0+1.5;sm3=s0+3.95;f=w('b3',3,4);r1=w('b3',4,5)-.06;bt=W('d1',7)
def modo(t):
    if W('a1',-1)+.25<t<A('a2')-.05:return None
    if wp-.05<t<A('b2')+.45:return None
    if f<t<r1:return None
    if W('b4',-1)+.25<t<A('b5')-.1:return None
    if A('b6')-.1<=t<wz-.3:return 'noche'
    if wz-.3<=t<wz+.85:return None
    if wz+.85<=t<A('c1')-.1:return 'galope'
    if wf+.3<t<A('c3')-.1:return None
    if A('c3')-.1<=t<A('d1')-.1:return 'dulce'
    if bt<=t<A('e1')+.5:return None
    if w('e1',3,3)-.1<t<wc+.1:return None
    if wc+.1<=t<A('e2')-.05:return 'galope'
    if A('e2')-.05<=t<A('e3')-.1:return 'dulce'
    if A('e3')-.1<=t<A('e4')-.1:return 'noche'
    if A('e4')-.1<=t<A('e5')+.25:return None
    return 'galope' if A('e5')+.25<=t<DUR-.35 else 'n'
musica(modo)
def chirr(d=.3,f0=1900):t=T(d);return np.sin(6.283*(f0*t+30*np.sin(6.283*6*t)))*np.minimum(1,t*30)*np.minimum(1,(d-t)*10)   # acople
def eco(a,b,g=.5,k=4):   # la voz, por los altavoces
    i,j=int(a*SR),int(min(b,DUR)*SR);x=np.tanh(3*bp(vo[i:j].astype('f8'),500,3200));x*=.17/max(1e-6,np.sqrt((x[abs(x)>.02]**2).mean()))
    for n in range(1,k):put(fx,x,a+.17*n,g*.5**n,(-1)**n*.45)
put(fx,chirr(.22),W('a1',-1)+.42,.035);put(fx,who(.5,300,2500),W('a1',3)-.1,.25)
[put(fx,boing(300+40*i,.16),W('a2',-1)+.12+i*.2,.1) for i in range(3)];put(fx,camp(88,.5),W('a2',-1)+.12,.1)
# peluca
[put(fx,camp(88+[0,4,7,12][i],.5),A('b1')+.3+i*.15,.05) for i in range(4)];put(fx,estor(),wp+.5,.15)
t=T(.5);put(fx,np.sin(6.283*np.cumsum(800*.35**(t/.5))/SR)*np.minimum(1,t*20)*np.minimum(1,(.5-t)*12),wp+.55,.13)
put(fx,estor(),w('b2',1,1)-.25,.12);[put(fx,camp(91+[0,4,7][i],.5),W('b2',-1)+.3+i*.12,.06) for i in range(3)]
# cantante: trino, silencio y rosas
def trino(d):t=T(d);p=587*(1+.05*np.sin(6.283*6.2*t))*(1+.12*np.minimum(1,t/d));x=sum(np.sin(6.283*np.cumsum(p*k)/SR)/k**1.4 for k in range(1,6));return x*np.minimum(1,t*8)*np.minimum(1,(d-t)*12)
put(fx,trino(max(.4,f-A('b3')-.02)),A('b3')-.05,.06);[put(fx,tom(330-30*i),f+.3+i*.07,.13) for i in range(5)];put(fx,aplau(1.9),r1+.25,.09)
# dieta
[put(fx,bp(rg.standard_normal(900),700,2600)*np.exp(-np.arange(900)/260),w('b4',5,6)+.1+i*.3,.16) for i in range(6)];put(fx,who(.3,500,4000),W('b4',-1)+.1,.3);put(fx,bra(50,.5),Z('b4')+.08,.2)
# buzón
[put(fx,paso(),A('b5')+i*.12,.3) for i in range(int((w('b5',5,8)-A('b5'))/.12))];c=W('b5',-1)+.05;put(fx,boing(250,.45),c+.12,.24);put(fx,pum(.4),c+.1,.25);[put(fx,who(.16,1500,8000),c+.2+i*.1,.16,(-1)**i*.5) for i in range(5)]
# paseo
def guau(f=900):t=T(.13);p=f*(1.5-1.1*t/.13);return bp(np.tanh(3*np.sin(6.283*np.cumsum(p)/SR))+.3*rg.standard_normal(len(t)),500,4500)*np.sin(np.pi*t/.13)
b7=Z('b7');[put(fx,boing(420+90*i,.14),wz+.3+i*.06,.16) for i in range(3)];put(fx,rum(1.5),wz+.55,.5);t=wz+.62
while t<A('c1')-.12:put(fx,guau(560+700*rg.random()),t,.13+.07*rg.random(),rg.random()*1.2-.6);t+=.055+.06*rg.random()
# fiesta
put(fx,aplau(max(.5,wf-A('c1')-.1)),A('c1'),.05);put(fx,bra(74,.28),A('c1')+.25,.05);put(fx,chirr(.25,1700),wf+.55,.03);put(fx,lp(rg.standard_normal(int(.8*SR)),500)*np.sin(np.pi*T(.8)/.8),wf+.95,.05);put(fx,bra(48,.4),Z('c2')+.1,.16)
t=W('c3',3);i=0
while t<A('d1')-.15:put(fx,camp([88,81,91,81][i%4],.16),t,.07);t+=.42;i+=1
# silencio
put(fx,paso(),bt,.9);d=T(.5);put(fx,np.sin(6.283*np.cumsum(700*.12**(d/.5))/SR)*np.exp(-d*3),bt+.03,.16)
def tecla():return bp(rg.standard_normal(500),1800,7000)*np.exp(-np.arange(500)/70)
for a,n in((s0,18 if es else 21),(sm1,22 if es else 20)):[put(fx,tecla(),a+i/34,.3) for i in range(0,n,2)]
t=T(4.9);put(fx,sum(np.sin(6.283*3900*t+k)*.3 for k in(0,1))*(np.sin(6.283*17*t)>.2)*(np.sin(6.283*.9*t)>0),s0+.3,.012)   # grillo
put(fx,boing(180,.3),sm1+.95,.1);put(fx,pum(.5),sm3+.08,.4);put(fx,who(.3,400,3000),sm3-.05,.35)
# plan B: aviso de megafonía y estampida
at=w('e1',3,3);[put(fx,camp([84,88,91][i],.5),at-.42+i*.14,.13) for i in range(3)];eco(at-.02,Z('e1')+.02,.42)
[put(fx,coin(i),(wc if es else W('e1',5))+.05+i*.06,.1) for i in range(5)];put(fx,aplau(.6),wc+.25,.08);put(fx,rum(1.9),wc+.6,.55);t=wc+.65
while t<A('e2')+.1:put(fx,paso(),t,.55*(1-.6*(t-wc)/2),rg.random()-.5);t+=.035
put(fx,pum(.2),wc+1.65,.12)
put(fx,who(1.6,250,1200),A('e2')-.05,.22)
eco(A('e4')-.02,Z('e4')+.02,.75,5);put(fx,chirr(.35,1500),Z('e4')+.02,.03)
g=Z('e4')+.62;put(fx,pum(.7),g+.06,.5);put(fx,bra(43,.75),g+.05,.3);put(fx,bra(44,.75),g+.05,.2)
t=A('e5')+.3;put(fx,rum(DUR-t),t,.5)
while t<DUR-.3:put(fx,paso(),t,.25+.5*(t-A('e5'))/(DUR-A('e5')),rg.random()-.5);t+=.04
put(fx,pum(.4),DUR-.3,.35)
mezcla()
