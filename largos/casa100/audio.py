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

B=.5;
def cuad(m,d=.16):t=T(d);x=np.sin(6.283*mf(m)*t);return (np.tanh(5*x))*np.exp(-t*9)*np.minimum(1,t*400)*.5
def camp(m,d=.8):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.4*np.sin(6.283*f*2.76*t)*np.exp(-t*9)+.2*np.sin(6.283*f*5.4*t)*np.exp(-t*18))*np.exp(-t*4.5)*np.minimum(1,t*500)
def sint(m,d=.2):t=T(d);x=sum(np.sin(6.283*mf(m)*k*t*(1+.004*(k%2)))/k for k in range(1,10));return lp(x,2600)*np.exp(-t*6)*np.minimum(1,t*300)
def pad(ch,d):t=T(d);return sum(np.sin(6.283*mf(m)*t+.8*np.sin(6.283*4.5*t)*.15)+.3*np.sin(12.566*mf(m)*t) for m in ch)*np.minimum(1,t*1.2)*np.minimum(1,(d-t)*1.2)
# efectos
def rum(d):x=lp(rg.standard_normal(int(d*SR)),130);t=T(d);return x/abs(x).max()*np.minimum(1,t*4)*np.minimum(1,(d-t)*2)
def boing(f=230,d=.36):t=T(d);return np.sin(6.283*np.cumsum(f*(1+1.6*t/d))/SR)*np.exp(-t*6)*np.minimum(1,t*200)
def who(d=.45,a=400,b=3000):t=T(d);x=bp(rg.standard_normal(len(t)),a,b);return x*np.sin(np.pi*t/d)**2
def coin(k):t=T(.32);f=mf(88+[0,2,4,7,9][k%5]);return (np.sin(6.283*f*t)*(t<.06)+np.sin(6.283*f*1.335*t)*(t>=.06))*np.exp(-t*11)
def pum(d=.8):t=T(d);return (np.sin(6.283*(38*t+18*(1-np.exp(-t*18))))+lp(rg.standard_normal(len(t)),700)*1.6)*np.exp(-t*7)
def paso():t=T(.07);return lp(rg.standard_normal(len(t)),900)*np.exp(-t*60)

def rio(d):t=T(d);x=np.zeros(len(t));[x.__iadd__(np.sin(6.283*(300+rg.random()*700)*(t-a)*(1+(t-a)*4))*np.exp(-(t-a).clip(0)*30)*(t>=a)) for a in rg.random(int(d*9))*d];return x

P=json.load(open('plan.json'));VO=P['VO'];Q={p['n']:p for p in P['P']};A=lambda n:Q[n]['a']
def pz(m,d=.4):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.5*np.sin(12.566*f*t)*np.exp(-t*9)+.25*np.sin(18.85*f*t)*np.exp(-t*16))*np.exp(-t*8)*np.minimum(1,t*700)
CH=[(45,[57,60,64]),(41,[57,60,65]),(48,[60,64,67]),(43,[59,62,67])];CM=[(45,[57,60,64]),(44,[56,59,64]),(43,[55,60,64]),(42,[57,60,62])]
ml=[69,None,72,76,None,74,72,None,71,None,72,69,None,None,64,None]
fin=A('puede');i=0;at=A('adios')+.0
# intro alegre / año 100 / rebobinado
for q,(m) in enumerate([60,64,67,72]):put(mus,camp(m+12),.05+q*.12,.12);put(mus,pz(m),.05+q*.12,.2)
put(mus,pad([48,60,64,67],2.2),0,.09)
put(mus,bas(33,1.6),A('cien')+.92,.5);put(mus,pad([45,52,57,60],2.7),A('cien')+.9,.11)
while at<fin-.05:
    ch=(CH if at<A('nevera') or at>=A('jardin') else CM)[(i//4)%4];sil=Q['nevera']['a']+1.6<at<Q['nevera']['a']+2.9
    if not sil:
        put(mus,bas(ch[0],.3),at,.26);put(mus,tom(150),at,.10)
        for m in ch[1]:put(mus,pz(m),at+.25,.085,-.25)
        put(mus,hat,at+.25,.10,.3);put(mus,snare,at,.13*(i%2))
        for k in range(2):
            m=ml[(i*2+k)%16]
            if m:put(mus,pz(m+12),at+k*.25,.15,.2);put(mus,camp(m+12,.4),at+k*.25,.035,-.3)
    at+=.5;i+=1
put(mus,pad([33,45,52,57],A('gota')-fin+1.2),fin,.13);
for q in range(int((A('gota')-fin)/.5)):put(mus,bas(33,.2),fin+q*.5,.18+.03*q)
# efectos
c=A('cien');put(fx,who(1.1,300,5000),c-.05,1.);put(fx,rum(1.2),c,.9);put(fx,pum(1.3),c+.95,.9)
for q in range(14):put(fx,camp(96-(q%2)*3,.12),c+q*.068,.12)
for q in range(9):put(fx,pum(.35),c+.45+q*.06,.25,(-1)**q*.4)
b=A('rebob');put(fx,who(1.4,400,7000)[::-1],b+.1,.9)
for q in range(20):put(fx,camp(84+q,.12),b+.1+q*.07,.08)
u=T(1.3);put(fx,np.sin(6.283*np.cumsum(150+90*u+12*np.sin(6.283*11*u))/SR)*.25*np.sin(np.pi*u/1.3),b+1.6,.5);put(fx,pum(.5),b+2.9,.45)
a=A('adios');put(fx,pum(.5),a+.55,.8)
for q in range(8):put(fx,paso(),a+.6+q*.449,.5,.2*(-1)**q)
def paj(t,p):
    for k in range(3):u=T(.09);put(fx,np.sin(6.283*np.cumsum(3300+900*np.sin(np.pi*u/.09)+k*200)/SR)*np.sin(np.pi*u/.09),t+k*.12,.06,p)
for t,p in((.4,.5),(1.3,-.5),(a+.9,.6),(a+2.3,-.4),(A('jardin')+.8,.5),(A('jardin')+2,-.5)):paj(t,p)
n=A('nevera');u=T(1.8);put(fx,(np.sin(6.283*50*u)+.5*np.sin(6.283*100*u))*np.minimum(1,(1.8-u)*30),n,.13);put(fx,pum(.3),n+1.77,.8);u=T(.5);put(fx,np.sin(6.283*np.cumsum(120*np.exp(-u*5))/SR)*np.exp(-u*5),n+1.8,.5)
u=T(.75);put(fx,np.sin(6.283*np.cumsum(260+120*u+25*np.sin(6.283*17*u))/SR)*.22*np.sin(np.pi*u/.75),n+3.7,.6)
for q in range(4):put(fx,boing(170+45*q,.3),n+4+q*.28,.5,(-1)**q*.3)
for q in range(12):t=n+5.2+q*.22+rg.random()*.1;put(fx,np.sin(6.283*np.cumsum(np.linspace(240,520,int(.07*SR)))/SR)*np.hanning(int(.07*SR)),t,.16,(-1)**q*.4)
m=A('manolo');L=Q['manolo']['b']-m;u=T(L);z=sum(np.sin(6.283*np.cumsum(f+14*np.sin(6.283*(.7+g)*u+g*9))/SR)*(.5+.5*np.sin(6.283*(.4+g*.5)*u+g*5)) for f,g in((172,.1),(196,.35),(221,.6)));zz=np.tanh(2*z)*np.minimum(1,u*3)*np.minimum(1,(L-u)*3);zz*=np.where(u<Q['manolo']['m'],1,.35);put(fx,zz,m,.045)
s=m+Q['manolo']['m'];put(fx,boing(300,.3),s,.5)
for k in range(2):u=T(.12);put(fx,np.sin(6.283*np.cumsum(1900+700*np.sin(np.pi*u/.12))/SR)*np.sin(np.pi*u/.12),s+.12+k*.17,.22)
j=A('jardin');put(fx,who(3,200,1400),j,.5)
for q in range(16):put(fx,bp(rg.standard_normal(int(.12*SR)),1500,6000)*np.hanning(int(.12*SR)),j+.2+q*.17,.25,(-1)**q*.4)
p=A('puede');LL=A('gota')-p;u=T(LL);ra=bp(rg.standard_normal(len(u)),900,9000)*np.minimum(1,u*.8)*np.minimum(1,(LL-u)*6);put(fx,ra,p,.20);tr=rum(2.6);put(fx,tr,p+.5,.9)
te=A('teja');u=T(1.1);put(fx,bp(rg.standard_normal(len(u)),500,2600)*(.4+.6*(np.sin(6.283*23*u)>0))*np.minimum(1,u*8)*np.minimum(1,(1.1-u)*5),te+.95,.6);put(fx,pum(.25),te+.4,.4);put(fx,pum(.4),te+2.35,.7)
g=A('gota');put(fx,lp(rg.standard_normal(int(2.7*SR)),500)*1.,g,.05)
u=T(1.2);pl=np.sin(6.283*np.cumsum(620+900*np.exp(-u*0)*np.minimum(1,u*9))/SR)*np.exp(-u*9);put(fx,pl,g+1.62,.8);put(fx,pl,g+1.8,.22,.4);put(fx,pl,g+1.98,.09,-.4)
put(fx,pum(1.3),g+2.72,.9)
# voz
for n,at in VO:
    x,sr=sf.read(f'voz/{n}.wav',dtype='float32');i=int(at*SR);x=x/abs(x).max()*.9;vo[i:i+len(x)]+=x[:N-i]
env=np.convolve(np.abs(vo[::441]),np.ones(18)/18,'same');env=np.clip(np.interp(np.arange(N),np.arange(len(env))*441,env)*9,0,1)
mix=mus*(.62*(1-.5*env))[:,None]+fx*(.75*(1-.35*env))[:,None]+vo[:,None]*.95;mix=np.tanh(mix*.95);sf.write('mix.wav',mix,SR);print('rms',*[round(float(np.sqrt((x**2).mean())),3) for x in(vo,mus*.62,fx*.75)])
