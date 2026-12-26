import numpy as np,soundfile as sf,json,sys
from scipy.signal import resample_poly,butter,sosfilt
SR=44100;P=json.load(open('plan.json'));DUR=json.load(open('corto.json'))['DUR'];N=int(SR*DUR);rg=np.random.default_rng(5);mus=np.zeros((N,2),'f4');fx=np.zeros((N,2),'f4');vo=np.zeros(N,'f4')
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

Q=json.load(open('corto.json'));SG=Q['seg'];D=json.load(open('voz/dur.json'))
pd=SG[6]['a'];sl=SG[7]['a'];en=SG[8]['a']
for i in range(int(pd/B)+1):
    at=i*B
    if at>=pd-.05:break
    w=[0,0,0,0,0,0,1,1,2,2,2,2,2,2,2,3,3,4,4,4,4][min(20,i)];w=next(q for q,s in enumerate([(0,4.2,0),(4.2,5.7,1),(5.7,7.2,2),(7.2,8.7,3),(8.7,99,4)]) if s[0]<=at+.01<s[1])
    ch=CH[w][(i//4)%4];put(mus,kick,at,.9);put(mus,snare,at,.42*(i%2))
    for k in(0,.5):put(mus,hat,at+k*B,.14,.3)
    put(mus,bas(ch[0]),at,.38);put(mus,bas(ch[0]+(12 if i%2 else 7)),at+B/2,.32)
    for m in ch[1]:put(mus,bra(m,.13),at+B/2,.045,-.3)
    for k in range(2):
        m=mel[w][(i*2+k)%32]
        if m:put(mus,INS[w](m),at+k*B/2,.23,.15);put(mus,camp(m+12,.5),at+k*B/2,.05,-.4)
n=int((sl-pd)/(B/2))
for q in range(n):
    at=pd+q*B/2;put(mus,snare,at,.08+.26*q/n)
    if q%2==0:put(mus,bas(43+q//4,.4),at,.38);put(mus,kick,at,.5)
put(mus,pad([55,59,62,65],1.5),sl,.07)
for q in range(4):put(mus,kick,sl+q*.3,.6)
for i,m in enumerate([48,60,64,67,72,76,79]):put(mus,mar(m,1.4),en+i*.05,.24)
for i in range(6):
    at=en+.5+i*B;ch=CH[0][i//2%4] if i<4 else CH[0][0];put(mus,kick,at,.7);put(mus,bas(ch[0]),at,.32);put(mus,snare,at,.32*(i%2));put(mus,hat,at+B/2,.12)
    for k in range(2):
        m=mel[0][(i*2+k)%32]
        if m:put(mus,mar(m),at+k*B/2,.2)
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

put(fx,rum(2.9),0,.9);put(fx,pum(1.2),0,.9);put(fx,who(.6,300,2200),0,.5)
for i,s in enumerate(SG):
    if i:put(fx,who(.32,900,8000),s['a']-.12,.5)
    if s.get('k')=='J':t=s['a']+1;put(fx,boing(),t-.48,.5);[put(fx,coin(q),t-.32+q*.32,.2) for q in range(3)]
    if s.get('k')=='D':put(fx,who(.5,300,1500),s['a']+.65,.9)
    if s.get('k')=='L':put(fx,who(.4),s['a']+.3,.6);put(fx,rum(1.3),s['a']+.2,.8,.5);[put(fx,coin(q),s['a']+.77+q*.28,.2) for q in range(3)]
put(fx,rio(1.5),SG[4]['a'],.12);[put(fx,coin(q),SG[4]['a']+.2+q*.42,.18) for q in range(3)]
put(fx,boing(160,.9),SG[5]['a'],.35);[put(fx,coin(q),SG[5]['a']+.2+q*.42,.18) for q in range(3)]
for n in SG[6]['n']:put(fx,camp(84,.5),n,.25);put(fx,pum(.4),n,.5)
sw=T(1.2);put(fx,np.sin(6.283*np.cumsum(120+170*(sw/1.2)**2+6*np.sin(6.283*9*sw))/SR)*.35*np.minimum(1,sw*8),sl+.05,.35)
for q in range(20):put(fx,camp(80+q,.5),sl+.75+q*.026,.05)
put(fx,pum(1.3),en,1.);put(fx,who(.6,1500,9000),en,.6);put(fx,rum(2.6),en,.5)
el,_=sf.read('voz/elige.wav',dtype='float32');sf.write('voz/cuenta.wav',el[int(1.8*SR):],SR)
VV=[['pille',.12],['salta',SG[1]['a']+.22],['agacha',SG[2]['a']+.1],['izq2',SG[3]['a']+.15],['podras',SG[4]['a']+.1],['puertas',pd+.1],['cuenta',SG[6]['n'][0]-.03],['detras',sl+.1],['descubre',en+.45]]
for x in VV:print(x,D.get(x[0]))
P['VO']=VV
# voz
V=P['VO']
for n,at in V:
    a,sr=sf.read(f'voz/{n}.wav',dtype='float32');i=int(at*SR);a=a/abs(a).max()*.9;vo[i:i+len(a)]+=a[:N-i]
env=np.convolve(np.abs(vo[::441]),np.ones(18)/18,'same');env=np.clip(np.interp(np.arange(N),np.arange(len(env))*441,env)*9,0,1)
mix=mus*(.62*(1-.55*env))[:,None]+fx*(.8*(1-.35*env))[:,None]+vo[:,None]*.95
mix=np.tanh(mix*.95);mix[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None];sf.write('mixc.wav',mix,SR)
print('rms voz/mus/fx',*[round(float(np.sqrt((x**2).mean())),3) for x in(vo,mus*.62,fx*.8)])
