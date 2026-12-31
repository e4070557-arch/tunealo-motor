import sys,os;sys.path[0]=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from sonido import *
voz();es=lg=='es'
tg=W('d2',-1)-.02;ts=A('d4')+.55
def modo(t):
    if A('a3')+.9<t<A('b1')-.1 or W('c2',-1)-.1<t<A('c3')+.5 or tg<t<ts+.6 or W('b5',-1)-.1<t<A('c1')-.05:return None
    if A('e3')-.1<t:return None
    if A('c1')-.05<=t<A('c3'):return 'dulce'
    if A('d1')<=t<tg:return 'final'
    if A('e1')-.1<=t<A('e2')-.1:return 'galope'
    return 'n'
musica(modo)
put(fx,who(.5,500,5000),A('a2'),.35);put(fx,coin(3),A('a2')+.3,.12)
def desliza(t,d,g=1):put(fx,who(d*.5,250,5000),t,.7*g);put(fx,who(d*.45,250,4000),t+d*.55,.6*g);put(fx,pum(.8),t+d,.6*g)
c=W('a3',-1);put(fx,rum(1.2),c-1,.45);put(fx,pum(.6),c-.12,.35);desliza(c+.15,.95,.9)
put(fx,aplau(2.5),A('b1'),.1)
[put(fx,boing(170+30*i,.3),A('b2')+.3+i*.5,.2) for i in range(3)];put(fx,aplau(1.2),Z('b2')-.1,.12)
t=A('b3');i=0
while t<A('b4')-.1:put(fx,cac(.14+.1*rg.random(),520+260*rg.random()),t,.1,(-1)**i*.5);put(fx,boing(260,.12),t+.1,.07);t+=.37;i+=1
y=W('b4',5 if es else 4);[put(fx,estor(),A('b4')+.5+i*.42,.12,(-1)**i*.3) for i in range(4)];put(fx,camp(88,.7),y,.16);put(fx,aplau(1.4),y+.3,.1)
# el panadero grita (tras decir la palabra)
t0=Z('b5')-.03;d=A('c1')-t0-.12;t=T(d);p=330+190*np.minimum(1,t*5)+22*np.sin(6.283*7*t);g=np.tanh(2.6*sum(np.sin(6.283*np.cumsum(p*k)/SR)/k for k in range(1,9)));g=bp(g,600,1500)+.6*bp(g,2200,3400)+.1*bp(rg.standard_normal(len(t)),1500,6000);put(fx,g*np.minimum(1,t*20)*np.minimum(1,(d-t)*6),t0,.36);put(fx,pum(.5),t0,.4)
[put(fx,pum(.25),A('c1')+.4+i*.55,.12) for i in range(5)]
c=W('c2',-1);put(fx,rum(1.6),A('c2'),.4);desliza(c+.1,1.3,1.2);put(fx,who(.8,200,2500),A('c3')-.35,.4);[put(fx,mar(76-i*3,.4),A('c3')+.05+i*.09,.12) for i in range(6)]
put(fx,estor(),A('c4')+.3,.18);put(fx,bra(52,.4),Z('c4')+.05,.2)
[put(fx,paso(),W('d2',0)+i*.14,.5) for i in range(int((W('d2',4)-W('d2',0))/.14))];put(fx,who(.45,500,4000),W('d2',4),.35)
put(fx,estor(),tg-.05,.3);put(fx,pum(.5),tg+.2,.5)
t=T(ts-tg);put(fx,np.sin(6.283*(150+14*np.sin(6.283*9*t))*t)*.4+.25*lp(rg.standard_normal(len(t)),300),tg,.14)
[put(fx,camp(79,.25),tg+.5+i*.72,.1) for i in range(int((ts-tg-.5)/.72))];put(fx,aplau(1.2),A('d3')-.1,.1)
t=T(.4);put(fx,np.sin(6.283*np.cumsum(300+4200*(t/.4)**2)/SR)*np.exp(-t*3),ts-.02,.2);put(fx,pum(.8),ts+.05,.6);put(fx,boing(420,.5),ts+.1,.3);put(fx,who(.9,300,3500),ts,.4)
t=A('e1')
while t<A('e3')-.1:put(fx,camp(84 if int((t-A('e1'))*2)%2 else 79,.18),t,.08);t+=.5
[put(fx,cac(.2,560+60*i),W('e1',6 if es else 7)+.1+i*.24,.13,(i-2)*.3) for i in range(5)]
for i in range(8):put(fx,coin(i),A('e2')+.5+i*(C['e2']['d']+.2)/8,.08);put(fx,pum(.2),A('e2')+.5+i*(C['e2']['d']+.2)/8,.14)
put(fx,camp(91,.5),A('e3')+.36,.14)
mezcla()
