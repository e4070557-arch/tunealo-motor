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
w=0
for i in range(int((FIN+.2-3)/B)):
    at=3+i*B;w=max(q for q,x in enumerate(WS) if at>=x-.05);md=modo(at);ch=CH[w][(i//4)%4];r=ch[0]
    if md in 'RF' and md:continue
    if md in 'CS' and md:
        put(mus,bas(37+(i%4==3),.45),at,.5);put(mus,bra(49+(i%2),.4),at,.05)
        for k in range(4):put(mus,tom(95+20*(k%2)),at+k*B/4,.45)
        if md=='S':put(mus,hat,at+B/2,.15);put(mus,bra(61+(i%4),.12),at+B/2,.05)
        continue
    if md=='P':
        for k in range(4):put(mus,snare,at+k*B/4,.2)
        put(mus,bas(43,.45),at,.4);continue
    suave=md in('N','V') and md!='';g=.45 if suave else 1
    put(mus,kick,at,.85*g)
    if i%2:put(mus,snare,at,.4*g)
    # relleno cada 8 compases
    if i%32==31:
        for k in range(4):put(mus,tom(170-25*k),at+k*B/4,.35)
    for k in (0,.5):put(mus,hat,at+k*B,.13 if k else .08,.3)
    if w==4:
        for k in range(4):put(mus,bas(r+(12 if k%2 else 0),.11),at+k*B/4,.24)
    else:put(mus,bas(r),at,.36);put(mus,bas(r+(12 if i%2 else 7)),at+B/2,.3)
    for m in ch[1]:put(mus,bra(m,.13) if w!=3 else mar(m,.3),at+B/2,.035 if w!=3 else .06,-.3)
    if suave and i%4==0:put(mus,pad([m for m in ch[1]],2.2),at,.07)
    alt=(i//64)%2 # segunda vuelta: melodía una octava arriba y con respuesta
    for k in range(2):
        m=mel[w][(i*2+k)%32]
        if m:
            put(mus,INS[w](m+(12 if alt and (i//8)%2 else 0)),at+k*B/2,.21,.15)
            if alt:put(mus,camp(m+12,.5),at+k*B/2+B/4,.04,-.4)
for n,r in enumerate(R): # respiro: acorde suave
    c=CH[n+1]
    for q in range(4):put(mus,pad([m for m in c[q][1]]+[c[q][0]],2.9),r+.2+q*2.55,.085)
    for q in range(20):put(mus,camp(c[(q//5)%4][1][q%3]+12,.9),r+.6+q*.5,.06,.4*(-1)**q)
for e in EV:
    if e['k']=='F':
        for q in range(int(e['d']/.5)):put(mus,camp(88+(q%2)*3,.25),e['t']+q*.5,.10)
for a in np.arange(FIN+.7,DUR-1.2,B):
    i=int(round((a-FIN-.7)/B))
    if a<F or a>F+.6:
        ch=CH[1][(i//4)%4] if a<F else CH[0][(i//4)%4];g=1 if a<F else .6
        put(mus,kick,a,.7*g);put(mus,bas(ch[0]),a,.32*g);put(mus,hat,a+B/2,.12);put(mus,snare,a,.3*g*(i%2))
        for k in range(2):
            m=mel[1 if a<F else 0][(i*2+k)%32]
            if m:put(mus,mar(m),a+k*B/2,.2);put(mus,camp(m+12),a+k*B/2,.05)
for i,m in enumerate([50,62,66,69,74,78,81]):put(mus,mar(m,1.4),FIN+i*.07,.24)
for m in(48,60,64,67,72,76):put(mus,mar(m,1.8),DUR-1.1,.16)
# efectos
def rum(d):x=lp(rg.standard_normal(int(d*SR)),130);t=T(d);return x/abs(x).max()*np.minimum(1,t*4)*np.minimum(1,(d-t)*2)
def boing(f=230,d=.36):t=T(d);return np.sin(6.283*np.cumsum(f*(1+1.6*t/d))/SR)*np.exp(-t*6)*np.minimum(1,t*200)
def who(d=.45,a=400,b=3000):t=T(d);x=bp(rg.standard_normal(len(t)),a,b);return x*np.sin(np.pi*t/d)**2
def coin(k):t=T(.32);f=mf(88+[0,2,4,7,9][k%5]);return (np.sin(6.283*f*t)*(t<.06)+np.sin(6.283*f*1.335*t)*(t>=.06))*np.exp(-t*11)
def pum(d=.8):t=T(d);return (np.sin(6.283*(38*t+18*(1-np.exp(-t*18))))+lp(rg.standard_normal(len(t)),700)*1.6)*np.exp(-t*7)
def paso():t=T(.07);return lp(rg.standard_normal(len(t)),900)*np.exp(-t*60)

put(fx,rum(3.4),0,.75);put(fx,pum(1.4),.1,.8);put(fx,who(.6),T0-.4,.5)
def rio(d):t=T(d);x=np.zeros(len(t));[x.__iadd__(np.sin(6.283*(300+rg.random()*700)*(t-a)*(1+(t-a)*4))*np.exp(-(t-a).clip(0)*30)*(t>=a)) for a in rg.random(int(d*9))*d];return x
def fanf(t):
    for q,m in enumerate([72,76,79,84]):put(fx,bra(m,.16 if q<3 else .6),t+q*.13,.13);put(fx,camp(m+12,.6),t+q*.13,.14)
for i,e in enumerate(EV):
    t,k,w=e['t'],e['k'],e['w'];cerca=i and t-EV[i-1]['t']<1.5
    if k in'JDLRX':u=T(.12);put(fx,np.sin(6.283*1250*u)*np.exp(-u*40),t-(.62 if cerca else 1.45),.16)
    if k in'JX':q=.62 if k=='X' else .48;put(fx,boing(190 if k=='X' else 240+12*(i%3),.5 if k=='X' else .36),t-q,.42);put(fx,pum(.35),t+q,.3 if k=='J' else .6)
    if k=='D':put(fx,who(.5,300,1500),t-.35,.8)
    if k in'LR':put(fx,who(.4),t-.8,.6);put(fx,rum(1.8) if w!=3 else rio(1.4)*.3,t-1.2,.7,.5 if k=='L' else -.5);put(fx,pum(.6),t+.05,.35)
    if k=='S':put(fx,rum(e['d']+1),t-.2,.9);put(fx,pum(1.2),t,.7)
    if k=='F':
        x=bp(rg.standard_normal(int(.5*SR)),2500,9000)*np.exp(-T(.5)*9);put(fx,x,t,.7);put(fx,camp(96,.8),t,.3);a=t+e['d']
        for q in range(7):put(fx,bp(rg.standard_normal(int(.12*SR)),2500,9000)*np.exp(-T(.12)*40),a+q*.03,.6);put(fx,camp(90+q*2,.3),a+q*.03,.08)
    if k=='G':
        for q in range(3):put(fx,who(1.4,400,2600),t+.2+q*1.35,.6,.5*(-1)**q)
    if k=='N':put(fx,rio(e['d']),t,.10);[put(fx,who(.6,250,1200),t+q*.52,.5,.4*(-1)**q) for q in range(int(e['d']/.52))]
    if k=='V':put(fx,who(e['d'],300,1600),t,.6);put(fx,boing(160,.9),t-.1,.3)
    if k=='P':put(fx,bp(rg.standard_normal(int(.5*SR)),200,900)*np.linspace(1,0,int(.5*SR)),t-.6,.5);put(fx,who(.7,1000,8000),t,.5);[put(fx,mar(86+[0,3,7,10][q%4]+q//4,.6),t+.1+q*.05,.09) for q in range(16)]
for r in R:
    fanf(r+.4);put(fx,camp(98,1.2),r+3.95,.2);put(fx,who(2.4,300,1100),r+4.75,.35);put(fx,who(2.4,200,800),r+7.4,.35)
fanf(FIN+.1);fanf(FIN+3.5);fanf(F+.3)
quieta=[(r-.1,r+10.8) for r in R]+[(a-.1,b+.2) for k,a,b in esp if k in'FNV']+[(FIN+2.4,DUR)]
t=T0+.3;n=0
while t<FIN+2.4:
    s=any(k=='S' and a<=t<b for k,a,b in esp)
    if not any(a<=t<b for a,b in quieta) and not any(e['k'] in'JX' and abs(t-e['t'])<.5 for e in EV):put(fx,paso(),t,.28,.2*(-1)**n)
    t+=.167 if s else .25;n+=1
HV=json.load(open('hv.json'))
for i,h in enumerate(HV):put(fx,coin(i),h,.15)
fw=WS[1]
for n in range(9):
    for i in range(5):
        a=9+i*2.6+n*13
        if a<fw-6 and not any(x-1.5<=a<y for k,x,y in esp):put(fx,who(1.3,300,2200),a,.22,.5*(-1)**(i+n+1));put(fx,pum(.9),a+1.33,.22,.5*(-1)**(i+n+1))
cr=bp(rg.standard_normal(4*SR),500,3500);ct=T(4)
for a in(FIN+.1,F+.4):put(fx,cr*(.6+.4*np.sin(6.283*6*ct))*np.minimum(1,ct*3)*np.minimum(1,(4-ct)),a,.16)
for a in(FIN+.2,FIN+1,FIN+3.6,FIN+4.4,F+.6):put(fx,who(.5,1500,9000),a,.4);put(fx,pum(.4),a,.35)
amb=lp(rg.standard_normal(int((WS[4]-WS[3])*SR)),380);put(fx,amb/abs(amb).max(),WS[3],.10)
# voz
V=P['VO']
for n,at in V:
    a,sr=sf.read(f'voz/{n}.wav',dtype='float32');i=int(at*SR);a=a/abs(a).max()*.9;vo[i:i+len(a)]+=a[:N-i]
env=np.convolve(np.abs(vo[::441]),np.ones(18)/18,'same');env=np.clip(np.interp(np.arange(N),np.arange(len(env))*441,env)*9,0,1)
mix=mus*(.62*(1-.55*env))[:,None]+fx*(.8*(1-.35*env))[:,None]+vo[:,None]*.95
mix=np.tanh(mix*.95);mix[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None];sf.write('mix2.wav',mix,SR)
print('rms voz/mus/fx',*[round(float(np.sqrt((x**2).mean())),3) for x in(vo,mus*.62,fx*.8)])
