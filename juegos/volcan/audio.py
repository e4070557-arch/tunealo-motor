import numpy as np,soundfile as sf,json,sys
from scipy.signal import resample_poly,butter,sosfilt
SR=44100;DUR=61;N=SR*DUR;rg=np.random.default_rng(5);mus=np.zeros((N,2),'f4');fx=np.zeros((N,2),'f4');vo=np.zeros(N,'f4')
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
B=.5 # 120 ppm
A=[(48,[60,64,67]),(45,[57,60,64]),(41,[57,60,65]),(43,[59,62,67])];C=[(50,[62,66,69]),(47,[59,62,66]),(43,[59,62,67]),(45,[61,64,69])]
mel=[76,None,79,76,81,79,76,72, 74,None,76,74,72,None,69,None, 77,None,76,77,81,79,77,76, 74,76,79,83,79,None,74,None]
t0=3.0;n=int((55-t0)/B)
for i in range(n):
    at=t0+i*B;ice=at>=35.5;ch=(C if ice else A)[(i//4)%4];r=ch[0]
    if 22.0<=at<24.5:   # corte de la lava: tensión
        put(mus,bas(37,.45),at,.55);put(mus,bra(49+(i%2),.4),at,.05);
        for k in range(4):put(mus,tom(95+20*(k%2)),at+k*B/4,.45)
        continue
    if 32.5<=at<35.0:   # redoble de las puertas
        for k in range(4):put(mus,snare,at+k*B/4,.12+.09*(at-32.5))
        put(mus,bas(43,.45),at,.4);continue
    put(mus,kick,at,.85)
    if i%2:put(mus,snare,at,.4)
    for k in (0,.5):put(mus,hat,at+k*B,.13 if k else .08,.3)
    put(mus,bas(r),at,.36);put(mus,bas(r+(12 if i%2 else 7)),at+B/2,.3)
    for m in ch[1]:put(mus,bra(m,.13),at+B/2,.035,-.3)
    for k in range(2):
        m=mel[(i*2+k)%32]
        if m:put(mus,mar(m+(2 if ice else 0)),at+k*B/2,.21,.15);
        if ice and m:put(mus,mar(m+14,.7),at+k*B/2,.055,-.4)
for i,m in enumerate([50,62,66,69,74,78,81]):put(mus,mar(m,1.4),55+i*.07,.24)
for i in range(10):
    at=55.5+i*B;ch=C[(i//2)%4] if i<8 else C[0];put(mus,kick,at,.6);put(mus,bas(ch[0]),at,.3);[put(mus,mar(m+12,.5),at+B/2*(k%2),.1) for k,m in enumerate(ch[1])];put(mus,hat,at+B/2,.1)
for m in (38,50,62,66,69,74):put(mus,mar(m,1.6),60,.16)
# efectos
def rum(d):x=lp(rg.standard_normal(int(d*SR)),130);t=T(d);return x/abs(x).max()*np.minimum(1,t*4)*np.minimum(1,(d-t)*2)
def boing(f=230,d=.36):t=T(d);return np.sin(6.283*np.cumsum(f*(1+1.6*t/d))/SR)*np.exp(-t*6)*np.minimum(1,t*200)
def who(d=.45,a=400,b=3000):t=T(d);x=bp(rg.standard_normal(len(t)),a,b);return x*np.sin(np.pi*t/d)**2
def coin(k):t=T(.32);f=mf(88+[0,2,4,7,9][k%5]);return (np.sin(6.283*f*t)*(t<.06)+np.sin(6.283*f*1.335*t)*(t>=.06))*np.exp(-t*11)
def pum(d=.8):t=T(d);return (np.sin(6.283*(38*t+18*(1-np.exp(-t*18))))+lp(rg.standard_normal(len(t)),700)*1.6)*np.exp(-t*7)
def paso():t=T(.07);return lp(rg.standard_normal(len(t)),900)*np.exp(-t*60)
put(fx,rum(3.4),0,.75);put(fx,pum(1.4),.1,.8);put(fx,rum(3),21.8,.8);put(fx,pum(),22.1,.6);put(fx,who(.6),3.0,.5)
EV=json.load(open('ev.json'));HV=EV['hv'];EV=EV['ev']
for e in EV:
    t,k=e['t'],e['k']
    if k!='P':u=T(.12);put(fx,np.sin(6.283*1250*u)*np.exp(-u*40),t-(1.45 if k in'DLRX' or t not in(41.2,42.4) else .62),.16)
    if k in'JX':w=.62 if k=='X' else .48;put(fx,boing(190 if k=='X' else 240,.5 if k=='X' else .36),t-w,.42);put(fx,pum(.35),t+w,.3 if k=='J' else .6)
    if k=='D':put(fx,who(.5,300,1500),t-.35,.8)
    if k in'LR':put(fx,who(.4),t-.8,.6);put(fx,rum(1.8),t-1.2,.7,.5 if k=='L' else -.5);put(fx,pum(.6),t+.05,.35)
for i in range(0,int((56-3.6)/.25)):
    t=3.6+i*.25
    if not any(e['k'] in'JX' and abs(t-e['t'])<.5 for e in EV):put(fx,paso(),t,.28,.2*(-1)**i)
for i,h in enumerate(HV):put(fx,coin(i),h,.15)
for i in range(5):u=6.6+i*5.1+(1.4 if i>3 else 0);put(fx,who(1.3,300,2200),u,.35,.5*(-1)**(i+1));put(fx,pum(.9),u+1.33,.4,.5*(-1)**(i+1))
sw=T(.9);put(fx,sum(np.sin(6.283*f*sw) for f in(784,988,1175,1568))*np.exp(-sw*4)*.25,34.9,.6);put(fx,bp(rg.standard_normal(int(.5*SR)),200,900)*np.linspace(1,0,int(.5*SR)),34.8,.5)
for i in range(16):put(fx,mar(86+[0,3,7,10][i%4]+i//4,.6),35.5+i*.05,.09)
for t in(54.3,54.8,55.4,56.5,57.8):x=who(.5,1500,9000);put(fx,x,t,.4);put(fx,pum(.4),t,.35)
cr=bp(rg.standard_normal(4*SR),500,3500);ct=T(4);put(fx,cr*(.6+.4*np.sin(6.283*6*ct+rg.random()*3))*np.minimum(1,ct*3)*np.minimum(1,(4-ct)),54.3,.16)
# voz
V=json.load(open('voces.json'))
for n,at in V:
    a,sr=sf.read(f'voz/{n}.wav',dtype='float32');i=int(at*SR);a=a/abs(a).max()*.9;vo[i:i+len(a)]+=a[:N-i]
env=np.convolve(np.abs(vo[::441]),np.ones(18)/18,'same');env=np.clip(np.interp(np.arange(N),np.arange(len(env))*441,env)*9,0,1)
mix=mus*(.62*(1-.55*env))[:,None]+fx*(.8*(1-.35*env))[:,None]+vo[:,None]*.95
mix=np.tanh(mix*.95);mix[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None];sf.write('mix.wav',mix,SR)
print('rms voz/mus/fx',*[round(float(np.sqrt((x**2).mean())),3) for x in(vo,mus*.62,fx*.8)])
