import numpy as np,soundfile as sf,json,sys
from scipy.signal import resample_poly,butter,sosfilt
SR=44100;P=json.load(open('plan.json'));DUR=P['DUR'];N=int(SR*DUR);rg=np.random.default_rng(5);mus=np.zeros((N,2),'f4');fx=np.zeros((N,2),'f4');vo=np.zeros(N,'f4')
def put(b,x,t,g=1,p=0):
    i=int(t*SR)
    if i<0 or i>=N:return
    x=x[:N-i]
    b[i:i+len(x),0]+=x*g*min(1,1-p);b[i:i+len(x),1]+=x*g*min(1,1+p)
def T(d):return np.arange(int(d*SR))/SR
def bp(x,a,b):return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a):return sosfilt(butter(2,a,fs=SR,output='sos'),x)
mf=lambda m:440*2**((m-69)/12)
def mar(m,d=.45):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.35*np.sin(6.283*f*3.93*t)*np.exp(-t*22)+.2*np.sin(6.283*f*2*t))*np.exp(-t*7)*np.minimum(1,t*600)
def bas(m,d=.23):t=T(d);f=mf(m);return np.tanh(1.7*(np.sin(6.283*f*t)+.4*np.sin(12.566*f*t)))*np.minimum(1,t*300)*np.minimum(1,(d-t)*60)
def bra(m,d=.2):t=T(d);f=mf(m);x=sum(np.sin(6.283*f*k*t*(1+.002*(k%2)))/k for k in range(1,8));return x*np.minimum(1,t*120)*np.minimum(1,(d-t)*40)
t=T(.3);kick=np.sin(6.283*(46*t+28*(1-np.exp(-t*26))/1.6))*np.exp(-t*11)
t=T(.2);snare=bp(rg.standard_normal(len(t)),900,7000)*np.exp(-t*22)*.9+np.sin(6.283*190*t)*np.exp(-t*28)*.5
t=T(.06);hat=bp(rg.standard_normal(len(t)),7000,14000)*np.exp(-t*70)
t=T(.18);tom=lambda f:np.sin(6.283*(f*t+f*.02*(1-np.exp(-t*30))))*np.exp(-t*14)

# efectos
def rum(d):x=lp(rg.standard_normal(int(d*SR)),130);t=T(d);return x/abs(x).max()*np.minimum(1,t*4)*np.minimum(1,(d-t)*2)
def boing(f=230,d=.36):t=T(d);return np.sin(6.283*np.cumsum(f*(1+1.6*t/d))/SR)*np.exp(-t*6)*np.minimum(1,t*200)
def who(d=.45,a=400,b=3000):t=T(d);x=bp(rg.standard_normal(len(t)),a,b);return x*np.sin(np.pi*t/d)**2
def coin(k):t=T(.32);f=mf(88+[0,2,4,7,9][k%5]);return (np.sin(6.283*f*t)*(t<.06)+np.sin(6.283*f*1.335*t)*(t>=.06))*np.exp(-t*11)
def pum(d=.8):t=T(d);return (np.sin(6.283*(38*t+18*(1-np.exp(-t*18))))+lp(rg.standard_normal(len(t)),700)*1.6)*np.exp(-t*7)
def paso():t=T(.07);return lp(rg.standard_normal(len(t)),900)*np.exp(-t*60)

def rio(d):t=T(d);x=np.zeros(len(t));[x.__iadd__(np.sin(6.283*(300+rg.random()*700)*(t-a)*(1+(t-a)*4))*np.exp(-(t-a).clip(0)*30)*(t>=a)) for a in rg.random(int(d*9))*d];return x
def fanf(t):
    for q,m in enumerate([72,76,79,84]):put(fx,bra(m,.16 if q<3 else .6),t+q*.13,.13);put(fx,camp(m+12,.6),t+q*.13,.14)



def camp(m,d=.8):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.4*np.sin(6.283*f*2.76*t)*np.exp(-t*9)+.2*np.sin(6.283*f*5.4*t)*np.exp(-t*18))*np.exp(-t*4.5)*np.minimum(1,t*500)

C={c['n']:c for c in P['clips']};K=lambda n:C[n]['k'];A=lambda n:C[n]['a'];OFF=K('k2')+.3;V=P['V']
# voz
hu,_=sf.read('voz/hustle0.wav');h=882;e=[np.sqrt((hu[i:i+h]**2).mean()) for i in range(0,len(hu)-h,h)];H=[]
for i0 in(0,45,100):
    p=next(k for k in range(i0,len(e)) if e[k]>.1);a=p
    while a>0 and e[a-1]>.012:a-=1
    z=p
    while e[z]>.006:z+=1
    H.append(hu[a*h:z*h].copy())
print('huss',[round(len(x)/SR,2) for x in H])
for n in C:
    if n in('g2','g3','g4'):
        x=H[int(n[1])-2];x=x/abs(x).max()*.8;s=bp(x,3500,12000);x=x+1.6*s
        aire=who(.3,900,5000);x=np.concatenate([np.zeros(int(.07*SR)),x]);x[:len(aire)]+=.16*aire[:len(x)]
        t0=C[n]['a']-.09
    else:x,_=sf.read(f'voz/{n}.wav');t0=C[n]['a']
    x=resample_poly(x,50,53);x=x*.17/np.sqrt((x[abs(x)>.02]**2).mean());i=int(t0*SR);x=x[:N-i];vo[i:i+len(x)]+=x
# base: pizzicato seco y burlón, 132 bpm
B=60/132;st=B/2
def piz(m,d=.22):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.5*np.sin(12.566*f*t)*np.exp(-t*20)+.25*np.sin(18.85*f*t)*np.exp(-t*30))*np.exp(-t*16)*np.minimum(1,t*700)
clap=bp(rg.standard_normal(int(.14*SR)),1000,5000)*np.exp(-T(.14)*30)
PR=[(45,[57,60,64]),(45,[57,60,64]),(41,[57,60,65]),(40,[56,59,64])]
ME=[[69,None,72,None,71,69,68,None],[69,None,76,None,74,72,71,None],[72,None,77,None,76,74,72,None],[71,None,74,72,71,None,68,None]]
silen=[(K(n)-.1,K(n)+.62) for n in('a1','b1','c1','d1','e1','i1','j1')]+[(K('a2')-.05,K('a2')+.5)]
def modo(t):
    if t>OFF-.02:return None
    for a,b in silen:
        if a<=t<b:return None
    if A('g1')-.1<=t<A('h1')-.2:return 'noche'
    if A('h1')-.2<=t<A('h2')-.1:return 'galope'
    if A('j1')-.1<=t<K('j1'):return 'dulce'
    if t>=A('k1')-.1:return 'final'
    return 'n'
for q in range(int(DUR/st)):
    t=q*st;m=modo(t)
    if not m:continue
    r,ch=PR[(q//8)%4];u=q%8
    if m=='noche':
        if u%4==0:put(mus,bas(r-0,.3),t,.12)
        if u%2:put(mus,hat,t,.05)
        continue
    if m=='dulce':
        put(mus,mar([60,64,67,72,67,64][q%6]+(5 if (q//8)%2 else 0),.7),t,.13,.3*(-1)**q);continue
    if m=='galope':
        put(mus,kick,t,.32);put(mus,snare,t+st/2,.12);put(mus,bra(r+12,.12),t,.09);put(mus,bra(ch[u%3]+12,.09),t+st/2,.06);put(mus,snare,t,.16 if u%4==2 else 0);continue
    k=1.0
    if u%2==0:put(mus,piz(r+(7 if u in(2,6) else 0),.3),t,.32)
    if u%4==0:put(mus,kick,t,.3)
    if u%4==2:put(mus,clap,t,.13);put(mus,snare,t,.1)
    put(mus,hat,t,.05+.03*(u%2))
    if u%2:[put(mus,piz(c+12),t,.055,.35*(-1)**i) for i,c in enumerate(ch)]
    n=ME[(q//8)%4][u]
    if n:put(mus,mar(n+(12 if m=='final' else 0),.4),t,.12,.2)
Zf={C[n]['k']:max(C[n]['b']-.08,C[n]['k']+.15) for n in C}
# efectos
def sorp(t,g=1):  # la palabra equivocada cae
    t1=Zf[t]+.0;put(fx,camp(88,.5),t,.05*g);put(fx,pum(.7),t1,.55*g);put(fx,bra(52,.5),t1,.16*g);put(fx,bra(58,.5),t1,.16*g)
def relin(d=.95,f=880):
    t=T(d);p=f*(1.15-.55*t/d)*(1+.09*np.sin(6.283*13*t));x=np.sin(np.cumsum(p)/SR*6.283);x=np.tanh(3*x+1.5*np.sin(np.cumsum(p*2)/SR*6.283))*(.6+.4*np.sin(6.283*13*t+1));x=bp(x+.25*rg.standard_normal(len(t)),500,4500);return x*np.minimum(1,t*25)*np.exp(-t*1.6)*np.minimum(1,(d-t)*8)
def estor():
    t=T(.34);n=bp(rg.standard_normal(len(t)),1200,6500);return (n*np.sin(np.pi*t/.34)*(.6+.4*np.sign(np.sin(6.283*(9*t+30*t*t)))))
def casco():t=T(.05);return (np.sin(6.283*620*t)+.6*np.sin(6.283*980*t))*np.exp(-t*90)
for i in range(4):put(fx,pum(.5),K('a1')+.02*i,.32,(-.6,-.2,.2,.6)[i])
put(fx,boing(200,.45),C['a2']['b'],.35);put(fx,estor(),C['a2']['b']+.02,.2)
for n in('b1','c1','d1','e1','i1','j1'):sorp(K(n))
for i in range(9):put(fx,mar(72+[0,2,4,7,9,12,14,16,19][i],.35),Zf[K('b1')]+.06+i*.045,.13,(-1)**i*.4)
for i in range(3):put(fx,bp(rg.standard_normal(int(.13*SR)),700,6000)*np.exp(-T(.13)*22),A('b2')+.42+i*.435,.3,(-1)**i*.5)
put(fx,lp(rg.standard_normal(int(.25*SR)),500)*np.exp(-T(.25)*16),Zf[K('c1')]+.08,.9)
c=A('c2')
while c<A('d1')-.15:put(fx,boing(150,.12),c,.16);c+=np.pi/9
for i in range(7):put(fx,camp(91+[0,4,7,12,16,19,24][i]-5,.7),Zf[K('d1')]+.05+i*.06,.08,(-1)**i*.5)
[put(fx,coin(k),A('d2')+1.95+k*.07,.09) for k in range(4)]
put(fx,relin(1.0,820),Zf[K('e1')]+.12,.3)
def aplau(d):
    x=np.zeros(int(d*SR))
    for a in rg.random(int(d*85))*(d-.06):i=int(a*SR);g=bp(rg.standard_normal(900),900+rg.random()*600,4500)*np.exp(-np.arange(900)/200);x[i:i+900]+=g*(.3+.7*rg.random())
    return x*np.minimum(1,T(d)[:len(x)]*4)*np.minimum(1,(d-T(d)[:len(x)])*3)
put(fx,aplau(1.9),A('e1')-.05,.1);put(fx,aplau(2.2),A('e2')-.3,.09);put(fx,aplau(1.7),A('h2'),.12)
t0=A('g1')
for k in range(1,60):
    b=k*np.pi/7.5
    if A('g1')-.05<b<A('g4')+.35:put(fx,np.sin(6.283*(95*T(.12)+20*(1-np.exp(-T(.12)*40))/2))*np.exp(-T(.12)*28),b,.4)
for i,n in enumerate(('g2','g3','g4')):
    put(fx,pum(.45),K(n)+.02,.36,(-.4,.4,0)[i]);put(fx,relin(.55,760+130*i),K(n)+.32,.17+.02*i,(-.5,.5,0)[i])
a,b=A('h1')-.25,A('h2')-.05;put(fx,rum(b-a),a,.4)
c=a
while c<b:
    for j in range(3):put(fx,casco(),c+j*.075+rg.random()*.02,.2+.12*rg.random(),rg.random()*1.4-.7)
    c+=.27
put(fx,relin(.8,900),A('h1')-.1,.2);put(fx,relin(.8,860),K('h2')+.4,.2)
put(fx,rum(1.2)*.6,A('i1')+.2,.3)
for i in range(46):put(fx,boing(120+rg.random()*160,.12),Zf[K('i1')]+.05+i*.024+rg.random()*.03,.14,rg.random()*1.4-.7)
put(fx,who(1.3,300,6000),K('j1')+.02,.5)
t=T(1.4);put(fx,sum(np.sin(6.283*mf(m)*t) for m in(60,64,67,72,76,79))*np.minimum(1,t*3)*np.exp(-t*1.4),K('j1')+.1,.07)
put(fx,rio(1.2),A('j2')+1.75,.05)
# apagado de tele
i=int(OFF*SR);mus[i:]=0;fx[i:]=0
t=T(.5);put(fx,np.sin(6.283*np.cumsum(5200*np.exp(-t*9)+60)/SR)*np.exp(-t*8),OFF,.16);put(fx,pum(.3),OFF,.4)
# mezcla
env=np.convolve(abs(vo),np.ones(3000)/3000,'same');du=1-.5*np.clip(env/.05,0,1);dk=1-.35*np.clip(env/.05,0,1)
m=mus*.62*du[:,None];f=fx*.62*dk[:,None];x=m+f+vo[:,None]*1.5
print('voz/fondo dB en voz',round(20*np.log10(np.sqrt(((vo*1.5)[env>.03]**2).mean())/np.sqrt(((m+f)[env>.03]**2).mean())),1))
x=np.tanh(x*.9);sf.write('mix.wav',x,SR);sf.write('voz_sola.wav',vo,SR)
