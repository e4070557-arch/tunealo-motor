import numpy as np,soundfile as sf,json,sys
from scipy.signal import resample_poly,butter,sosfilt
SR=44100;P=json.load(open('/home/claude/volcan/plan.json'));DUR=json.load(open('plan.json'))['DUR'];N=int(SR*DUR);rg=np.random.default_rng(5);mus=np.zeros((N,2),'f4');fx=np.zeros((N,2),'f4');vo=np.zeros(N,'f4')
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

B=.5;EV=P['EV'];WS=P['WS'];R=P['R'];FIN=P['FIN'];F=P['F'];T0=P['T0']
def cuad(m,d=.16):t=T(d);x=np.sin(6.283*mf(m)*t);return (np.tanh(5*x))*np.exp(-t*9)*np.minimum(1,t*400)*.5
def camp(m,d=.8):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.4*np.sin(6.283*f*2.76*t)*np.exp(-t*9)+.2*np.sin(6.283*f*5.4*t)*np.exp(-t*18))*np.exp(-t*4.5)*np.minimum(1,t*500)
def sint(m,d=.2):t=T(d);x=sum(np.sin(6.283*mf(m)*k*t*(1+.004*(k%2)))/k for k in range(1,10));return lp(x,2600)*np.exp(-t*6)*np.minimum(1,t*300)
def pad(ch,d):t=T(d);return sum(np.sin(6.283*mf(m)*t+.8*np.sin(6.283*4.5*t)*.15)+.3*np.sin(12.566*mf(m)*t) for m in ch)*np.minimum(1,t*1.2)*np.minimum(1,(d-t)*1.2)
mel=[[76,None,79,76,81,79,76,72,74,None,76,74,72,None,69,None,77,None,76,77,81,79,77,76,74,76,79,83,79,None,74,None],
[74,78,81,None,78,None,74,71,73,None,74,78,76,None,73,None,74,None,71,74,79,78,74,None,73,76,81,None,85,81,76,None],
[79,79,None,79,76,None,72,None,77,77,None,81,79,None,None,None,76,None,79,None,84,83,81,79,77,79,77,74,72,None,None,None],
[72,None,None,75,79,None,77,None,75,None,72,None,70,None,None,None,68,None,72,75,77,None,79,None,82,None,79,77,74,None,None,None],
[69,76,81,76,69,76,84,76,65,72,77,72,65,72,81,72,72,79,84,79,72,79,88,79,67,74,79,74,71,79,83,79]]
CH=[[(48,[60,64,67]),(45,[57,60,64]),(41,[57,60,65]),(43,[59,62,67])],[(50,[62,66,69]),(47,[59,62,66]),(43,[59,62,67]),(45,[61,64,69])],[(48,[64,67,72]),(41,[65,69,72]),(48,[64,67,72]),(43,[62,67,71])],[(48,[60,63,67]),(44,[60,63,68]),(41,[60,65,68]),(46,[58,62,65])],[(45,[57,60,64]),(41,[57,60,65]),(48,[60,64,67]),(43,[59,62,67])]]
INS=[lambda m:mar(m),lambda m:camp(m)*.8,lambda m:cuad(m),lambda m:lp(mar(m,.7),1800)*1.3,lambda m:sint(m)*.7]
esp=[(e['k'],e['t'],e['t']+e['d']) for e in EV if 'd' in e]
def modo(t):
    for r in R:
        if r-.05<=t<r+10.4:return 'R'
    for n,a,b in P['C']:
        if a<=t<b:return 'C'
    for k,a,b in esp:
        if a-.2<=t<b:return k
    for e in EV:
        if e['k']=='P' and e['t']-2.3<=t<e['t']+.2:return 'P'
    return ''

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



Q=json.load(open('plan.json'));SG=Q['seg'];B=60/126
# pizzicato cómico: bajo que camina, palmas y marimba juguetona
def pizz(m,d=.25):t=T(d);f=mf(m);return (np.sin(6.283*f*t)+.5*np.sin(12.566*f*t)*np.exp(-t*18)+.25*np.sin(18.85*f*t)*np.exp(-t*30))*np.exp(-t*15)*np.minimum(1,t*700)
def pal():t=T(.12);return bp(rg.standard_normal(len(t)),900,3200)*np.exp(-t*38)
mels=[[72,None,76,79,None,76,72,None,74,None,77,81,None,77,74,None],[79,78,79,None,76,None,72,74,76,None,74,None,72,None,67,None]]
ac=[(48,[64,67,72]),(45,[64,69,72]),(50,[65,69,74]),(43,[62,67,71])]
dec=[(s['q'],s['g']) for s in SG if 'g' in s];fin=SG[-1]['a'];i=0;at=0
while at<Q['DUR']-.2:
    tens=any(a<=at<b for a,b in dec);gag=any(b<=at<b+.55 for a,b in dec);tr=[0,2,5,7,0,0][next(j for j,s in enumerate(SG) if at<s['b'])]
    r,c=ac[(i//4)%4]
    if gag:i+=1;at+=B;continue
    if tens:
        put(mus,pizz(r+tr-12+12,.2),at,.4);put(mus,hat,at,.2);put(mus,hat,at+B/2,.12)
    else:
        put(mus,kick,at,.6);put(mus,pal(),at,.45*(i%2));put(mus,pizz(r+tr),at,.5);put(mus,pizz(r+tr+7),at+B/2,.34)
        for m in c:put(mus,pizz(m+tr,.18),at+B/2,.1,-.3)
        for k in range(2):
            m=mels[(i//8)%2][(i*2+k)%16]
            if m:put(mus,mar(m+tr),at+k*B/2,.2,.2)
            if at>=fin and m:put(mus,camp(m+12,.4),at+k*B/2,.06,-.2)
        put(mus,hat,at+B/2,.12)
    i+=1;at+=B
def sil(a,b,d):t=T(d);f=a*(b/a)**(t/d);return np.sin(6.283*np.cumsum(f)/SR)*np.minimum(1,t*80)*np.minimum(1,(d-t)*30)
def splat():t=T(.4);return (lp(rg.standard_normal(len(t)),1100)*2*np.exp(-t*16)+np.sin(6.283*(70*t))*np.exp(-t*12))
def gall(n=4):
    o=np.zeros(int(SR*1.1))
    for j in range(n):
        d=.13 if j<n-1 else .34;t=T(d);f=520*(1+.9*np.sin(np.pi*np.minimum(1,t/d))*(1 if j==n-1 else .35));ph=6.283*np.cumsum(f)/SR;x=sum(np.sin(ph*k)/k**.8*(1 if k in(2,3,4) else .5) for k in range(1,8))*np.sin(np.pi*t/d)**.6;x=bp(x+.2*rg.standard_normal(len(t)),500,4200);p=int(j*.16*SR);o[p:p+len(x)]+=x*.4
    return o
def tic(f):t=T(.07);return np.sin(6.283*f*t)*np.exp(-t*60)
VV=[]
for j,s in enumerate(SG):
    if j:put(fx,who(.35,900,8000),s['a']-.15,.6)
    if 'fin' in s:VV.append(['cta',s['a']+.3]);put(fx,pum(.8),s['a'],.5);[put(fx,camp(m,.8),s['a']+.35+q*.09,.13) for q,m in enumerate([72,76,79,84,88])];put(fx,gall(3),s['a']+2.2,.3);continue
    VV.append([s['v'],s['a']+.12]);g=s['g'];put(fx,boing(300,.25),s['a']+s['t2'],.3)
    for q in range(3):put(fx,tic(1300),s['q']+q*(g-s['q'])/3,.6);put(fx,tic(900),s['q']+(q+.5)*(g-s['q'])/3,.3)
    n=s['n']
    if n=='1':put(fx,boing(180,.4),s['a']+.3,.5);put(fx,sil(900,250,.42),g,.25);put(fx,pum(.7),g+.3,1.);[put(fx,who(.16,300,1800),g+.35+q*.11,.8) for q in range(7)]
    if n=='2':put(fx,sil(1500,500,.22),g,.22);put(fx,splat(),g+.21,1.1);put(fx,boing(140,.4),g+.27,.4)
    if n=='3':[put(fx,paso(),s['a']+s['t2']+q*.1,.5) for q in range(int((g-s['a']-s['t2'])/.1))];put(fx,pum(.5),g+.3,1.);put(fx,boing(260,.5),g+.33,.7);[put(fx,tic(500+60*q),g+.05+q*.09,.3) for q in range(9)]
    if n=='4':put(fx,sil(200,700,.35),s['a']+s['t2'],.2);put(fx,sil(1100,300,.26),g,.2);put(fx,pum(.7),g+.25,.9);put(fx,pum(1.1),g+.5,1.3);[put(fx,splat()*.4,g+.62+q*.09,.5) for q in range(3)]
    if n=='5':[put(fx,coin(q),s['a']+.4+q*.22,.16) for q in range(6)];put(fx,gall(3),s['a']+s['gal']+1.0,.22);put(fx,boing(200,.4),g,.5);put(fx,gall(5),g+.32,.55)
print(VV);P['VO']=VV
# voz
V=P['VO']
for n,at in V:
    a,sr=sf.read(f'voz/{n}.wav',dtype='float32');i=int(at*SR);a=a/abs(a).max()*.9;vo[i:i+len(a)]+=a[:N-i]
env=np.convolve(np.abs(vo[::441]),np.ones(18)/18,'same');env=np.clip(np.interp(np.arange(N),np.arange(len(env))*441,env)*9,0,1)
mix=mus*(.62*(1-.55*env))[:,None]+fx*(.8*(1-.35*env))[:,None]+vo[:,None]*.95
mix=np.tanh(mix*.95);mix[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None];sf.write('mix.wav',mix,SR)
print('rms voz/mus/fx',*[round(float(np.sqrt((x**2).mean())),3) for x in(vo,mus*.62,fx*.8)])
