import sys,os;sys.path[0]=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from sonido import *
voz();es=lg=='es';w=lambda n,a,b:W(n,a if es else b)
c1=w('a1',8,7)+.24;cb1=W('b1',5)+.26;cb2=W('b2',5)+.26;cb5=w('b5',5,3)+.26;cc=A('c2')-.08;ce=Z('e1')+.22;cf=W('e5',0)+.27
CT=[c1,cb1,cb2,cb5,cc,ce,cf];s0=A('b3')+.35;sD=(Z('b3')-.15-s0)/5;SB=[s0+i*sD for i in range(6)];t0=A('d1')-.06
def modo(t):
    if cb1-.1<t<A('b2')-.1 or cb5-.05<t<w('b5',8,7)-.1 or cc-.3<t<A('c3')-.1:return None
    if W('b2',5)-.1<t<cb2+.5:return None
    if A('c3')-.1<=t<t0:return 'dulce'
    if t0<=t<A('d4')-.1:return 'galope'
    if A('d4')-.1<=t<A('d5')-.1:return 'final'
    if A('d5')-.1<=t<A('e1')-.1:return 'dulce'
    if A('e1')-.1<=t<ce:return 'noche'
    if ce<=t<A('e3')-.05:return 'final'
    if A('e3')-.05<=t<A('e4')-.1:return None
    return 'n'
musica(modo)
def hoja(d,a,b):t=T(d);return bp(rg.standard_normal(len(t)),a,b)*np.sin(np.pi*t/d)**1.5
def tijera(c,g=1):
    for q in(0,.13):put(fx,hoja(.09,3000,11000),c-.28+q,.13*g);put(fx,camp(105+int(q*20),.08),c-.24+q,.02*g)
    put(fx,hoja(.07,2000,9000),c-.03,.5*g);put(fx,camp(100,.16),c-.01,.09*g);put(fx,pum(.35),c,.3*g);put(fx,who(.3,500,5000),c-.02,.28*g)
for c in CT:tijera(c,.3 if c==cc and not es else .85)
put(fx,boing(300,.3),c1+.1,.14)
# padre: brillo y caída
[put(fx,camp(88+[0,4,7,12][i],.5),A('b1')+.35+i*.16,.07) for i in range(4)];t=T(.55);put(fx,np.sin(6.283*np.cumsum(900*.3**(t/.55))/SR)*np.minimum(1,t*20)*np.minimum(1,(.55-t)*12),Z('b1')-.02,.11)
def guau(f=900):t=T(.13);p=f*(1.5-1.1*t/.13);return bp(np.tanh(3*np.sin(6.283*np.cumsum(p)/SR))+.3*rg.standard_normal(len(t)),500,4500)*np.sin(np.pi*t/.13)
def muu(d=.85):t=T(d);p=150*(1+.25*np.sin(np.pi*t/d));x=np.tanh(2.5*sum(np.sin(6.283*np.cumsum(p*k)/SR)/k for k in range(1,8)));return (bp(x,250,900)+.35*bp(x,1100,1900))*np.sin(np.pi*t/d).clip(0)**.5
put(fx,guau(820),W('b2',2)+.5,.16);put(fx,guau(900),W('b2',2)+.67,.14);put(fx,muu(.8),Z('b2')+.06,.34)
# seis cortes
for i,s in enumerate(SB):put(fx,hoja(.06,2500,10000),s-.02,.42);put(fx,camp(84+2*i,.18),s,.11);put(fx,pum(.25),s,.22)
put(fx,rio(.7),SB[2],.03);d=max(.3,A('b5')-SB[5]-.1);t=T(d);put(fx,np.sin(6.283*88*t)*.5*(.6+.4*np.sin(6.283*5*t))*np.minimum(1,t*9)*np.minimum(1,(d-t)*5),SB[5]+.05,.03)
put(fx,aplau(1.5),W('b4',2)-.02,.13)
# Paco
j=w('b5',4,2)-.1;put(fx,boing(260,.45),j,.3);put(fx,who(.4,500,4000),j,.25);[put(fx,bp(rg.standard_normal(400),800,2500)*np.exp(-np.arange(400)/90),cb5+.35+i*.17,.14) for i in range(3)]
m=W('b5',-1);[put(fx,camp(96+[0,3,0][i],.1),m+.35+i*.14,.06) for i in range(3)]
# hermana y cactus
[put(fx,boing(330,.16),A('c1')+.3+i*.449,.07) for i in range(5)];put(fx,bra(50,.55),Z('c2')+.03,.22)
[put(fx,camp(86,.12),A('c3')+.5+i*.52,.06) for i in range(4)]
# la toma larga: un tic por segundo, pasos, y vaca y lavadora al pasar
i=1
while t0+i<ce-.2:put(fx,camp(91 if i%2 else 86,.1),t0+i,.055);i+=1
t=t0
while t<A('d5')-.3:put(fx,paso(),t,.28);t+=.349
put(fx,muu(.6),A('d2')-.32,.1,.4);fanf(A('d4')+.25);put(fx,aplau(1.2),A('d4')+.3,.1);put(fx,bra(50,.5),Z('d5')+.05,.2)
[put(fx,tom(95+25*i),W('e1',6+i),.3) for i in range(3)]
fanf(ce+.22);put(fx,aplau(1),ce+.3,.1)
put(fx,bra(47,.7),Z('e3')+.05,.26);[put(fx,camp(86,.12),Z('e3')+.3+i*.4,.05) for i in range(2)]
for s in(w('e4',3,2)-.04,w('e4',6,4)-.04):put(fx,hoja(.06,2500,10000),s-.02,.3);put(fx,boing(280,.25),s+.02,.12)
mezcla()
