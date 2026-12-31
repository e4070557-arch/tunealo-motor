import sys,os;sys.path[0]=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from sonido import *
voz();es=lg=='es';w=lambda n,a,b:W(n,a if es else b)
splat=w('c4',6,6)-.06;grande=A('c2')-.1
def modo(t):
    if grande<t<A('c3')-.05 or splat-.8<t<A('d1')-.05:return None
    if A('c3')-.05<=t<w('c3',5,7)-.06:return 'dulce'
    if W('d2',-1)-.05<t<W('d3',-1)-.05:return None
    if W('d3',-1)<=t<W('d4',-1)-.05:return 'final'
    if W('d4',-1)-.05<=t<A('e1')-.1:return None
    if A('e1')-.1<=t<A('e3')-.05:return 'dulce'
    if A('d1')-.05<=t<=W('d2',-1):return 'galope' if t>A('d2') else 'n'
    return 'n'
musica(modo)
# motor del zoom: sube al acercar, baja al alejar
def zum(d,a,b):t=T(d);p=a*(b/a)**(t/d);x=np.sin(6.283*np.cumsum(p)/SR)+.4*np.sin(6.283*np.cumsum(p*2.01)/SR);return x*(.75+.25*np.sin(6.283*34*t))*np.minimum(1,t*30)*np.minimum(1,(d-t)*30)
def bip(t,g=.08):put(fx,camp(98,.09),t,g);put(fx,camp(98,.12),t+.11,g)
def crece(t,g=1):put(fx,boing(150,.45),t,.32*g);put(fx,pum(.7),t+.06,.45*g);put(fx,mar(88,.4),t+.03,.1*g)
def encoge(t,g=1):put(fx,zum(.4,1500,260),t,.13*g);put(fx,mar(93,.25),t+.38,.13*g)
def cucu(f,d=.9):t=T(d);p=f*(1+.14*np.sin(np.pi*t/d*2)+.03*np.sin(6.283*24*t));return np.tanh(2*np.sin(6.283*np.cumsum(p)/SR)+.5*np.sin(12.566*np.cumsum(p)/SR))*np.sin(np.pi*t/d).clip(0)**.7*(.7+.3*np.sin(6.283*24*t))
def guau(f=900):t=T(.13);p=f*(1.5-1.1*t/.13);return bp(np.tanh(3*np.sin(6.283*np.cumsum(p)/SR))+.3*rg.standard_normal(len(t)),500,4500)*np.sin(np.pi*t/.13)
bip(.02,.1);g0=W('a1',-1)-.03;put(fx,zum(max(.3,g0-.3),260,900),.3,.05);crece(g0)
c=W('a2',3);encoge(c-.05);[put(fx,mar(96+4*i,.15),W('a2',-1)+.3+i*.12,.07) for i in range(2)];put(fx,pum(.7),W('a2',-1)+.55,.5)
c=w('b1',7,5);bip(c-.5);crece(c-.02)
a=w('b1',8,7);z=A('b2')-.25;[(put(fx,coin(i),a+i*(z-a)/7,.09),put(fx,bp(rg.standard_normal(int(.09*SR)),900,5000)*np.exp(-T(.09)*35),a+.12+i*(z-a)/7,.12)) for i in range(7)]
e=W('b2',2);[(put(fx,boing(170+45*i,.25),e+i*.33,.2),put(fx,hat,e+i*.33,.2)) for i in range(3)]
p=w('b2',5,4)-.06;put(fx,pum(1),p,.6);put(fx,lp(rg.standard_normal(int(.7*SR)),1400)*np.exp(-T(.7)*6),p,.5);t=p+.55
while t<A('b3')-.15:put(fx,pum(.4),t,.32);t+=.571
c=W('b3',5 if es else 4)+.12;put(fx,guau(1100),c-.5,.1);crece(c);t=w('b3',6,5);i=0
while t<A('b4')-.1:put(fx,pum(.25),t,.22);i+=1;t+=.2856;(i%4==1) and [put(fx,guau(620),t+.02,.12,-.3)]
c=w('b4',4,5);bip(c-.3);encoge(c+.05,1.1);[put(fx,cac(.12,1500+200*rg.random()),c+.65+i*.17,.05,.2) for i in range(int((A('c1')-c-.8)/.17))];put(fx,aplau(1.2),W('b4',-1)+.35,.06)
# paloma
put(fx,cucu(470,.6),A('c1')+.05,.06);f=W('c1',4);bip(f)
d=A('c3')-.3-A('c2');put(fx,zum(d,200,1500),A('c2'),.07);put(fx,rum(d+.4),A('c2')+.2,.55);[put(fx,pum(.5),A('c2')+.75+i*.33,.3+.1*i) for i in range(4)];put(fx,cucu(150,1),Z('c2')+.2,.42)
[put(fx,cucu(500,.5),A('c3')+.2+i*.8,.04) for i in range(2)]
q=w('c3',5,7);[put(fx,who(.4,900,4000),q+i*.24,.1,(-1)**i*.5) for i in range(6)];[put(fx,pum(.35),q+.25+i*.3,.28,(-1)**i*.4) for i in range(5)];put(fx,cucu(165,.7),Z('c3')+.03,.28)
t=T(.72);put(fx,np.sin(6.283*np.cumsum(1700*(.35**(t/.72)))/SR)*np.minimum(1,t*8),splat-.74,.07)
t=T(.6);put(fx,(lp(rg.standard_normal(len(t)),900)*2+bp(rg.standard_normal(len(t)),300,1800))*np.exp(-t*9),splat,.55);put(fx,pum(.7),splat,.6);[put(fx,bp(rg.standard_normal(int(.07*SR)),400,2500)*np.exp(-T(.07)*50),splat+.35+i*.23,.25) for i in range(4)]
put(fx,cucu(150,.6),Z('c4')+.12,.2)
# plan
put(fx,cucu(170,.6),Z('d1')-.1,.12);c=w('d2',2,3)-.12;[put(fx,paso(),A('d2')+i*.12,.6) for i in range(int((c-A('d2'))/.12))];put(fx,pum(.6),c,.65);put(fx,camp(60,.3),c,.12)
e=W('d2',-1);t=T(max(.5,A('d3')-e));put(fx,np.sin(6.283*(120+18*np.sin(6.283*8*t))*t)*.4+.35*lp(rg.standard_normal(len(t)),350),e+.25,.18)
c=W('d3',-1);encoge(c,1.3);put(fx,cucu(520,.4),c+.5,.08);fanf(c+.42);put(fx,aplau(1.3),c+.45,.12)
c=W('d4',-1);encoge(c,1.5);put(fx,pum(.8),c+.38,.3)
d=A('e1')-A('d5')-.2;t=T(d);put(fx,np.sin(6.283*np.cumsum(900*(.13**(t/d)))/SR)*np.minimum(1,t*10)*np.minimum(1,(d-t)*8),A('d5'),.11);put(fx,who(d,150,2200),A('d5'),.6);put(fx,pum(1),A('e1')-.2,.5)
[put(fx,cac(.1,1700),A('d5')+.2+i*.21,.03) for i in range(5)]
put(fx,mar(84,.5),W('e1',2 if es else 2),.14);[put(fx,casco(),A('e2')+i*.075,.09,(-1)**i*.4) for i in range(12)];put(fx,pum(.7),w('e2',2,2)+.7,.55);put(fx,aplau(.7),w('e2',2,2)+.85,.05)
put(fx,who(.7,250,2500),w('e3',5,5)-.1,.3);put(fx,camp(91,.6),W('e3',-1)+.1,.12)
[put(fx,camp(96,.1),w('e4',2,1)+i*.667,.07) for i in range(3)]
put(fx,zum(.56,300,1300),DUR-.62,.1);put(fx,who(.6,400,4000),DUR-.62,.5)
mezcla()
