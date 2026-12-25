// Motor «burbujas»: física ligera de bolas blandas que explotan al dividirse + render 3D propio (CPU). Lo maneja burbujas.py.
// burbujas sim  KEY=VAL…                 -> imprime una línea con t1, t_cap, dur
// burbujas log  KEY=VAL… OUT=events.txt  -> igual, y guarda los sucesos (sonido y marcador)
// burbujas draw KEY=VAL… F0= F1= STEP=   -> fotogramas RGB24 1080x1920 por stdout
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define W 1080
#define H 1920
#define FPS 30
#define SUB 10
#define NS 4
#define MAXB 1400
#define MAXD 24000
#define PI 3.14159265358979f
typedef struct{float x,y,z;}V;
static inline V v3(float x,float y,float z){V a={x,y,z};return a;}
static inline V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float k){return v3(a.x*k,a.y*k,a.z*k);}
static inline V mulv(V a,V b){return v3(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V nrm(V a){return mul(a,1.f/sqrtf(dot(a,a)+1e-12f));}
static inline V cross(V a,V b){return v3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float cl(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static inline V mix(V a,V b,float k){return add(mul(a,1-k),mul(b,k));}

// ---------------------------------------------------------------- parámetros
static float CAP=800,BR=14,G=560,DRAG=.12,KICK=560,COOL=4,OMEGA=1.2,RAD=440,HUE0=.5,HSTEP=.13,BREEZE=110,SEED=1;
static float SPAN=.75,NCRUSH=1,NSIDES=6,SPIKED=1,NBLADE=1,NPEG=4,PRING=1,PEGR=32,CPEG=0,NPINZ=1,PER=2,AMAX=1,NHAND=1,GATE=1.2,HOOKR=.5,NSAIL=4,PORTA=2,PORTB=-.6,PORTR=48;
static float F0=0,F1=1e9,STEP=1,TMAX=75,SPP=4;
static float BT[3]={.05,.05,.12},BB[3]={.02,.02,.06},RC[3]={.9,.9,1},OC[3]={.8,.8,.9},HC[3]={1,.25,.3},EA[3]={.5,.6,1},EB[3]={.2,.1,.3},GLOW=.5;
static char ARENA[16]="blade",OUTF[512]="";
enum{RING,POLY,BLADE,PEGS,PINCERS,RELOJ,MOLINO};static int AR;
static struct{const char*k;float*v;int n;}PK[]={{"CAP",&CAP,1},{"BR",&BR,1},{"G",&G,1},{"DRAG",&DRAG,1},{"KICK",&KICK,1},{"COOL",&COOL,1},{"OMEGA",&OMEGA,1},{"RAD",&RAD,1},{"HUE0",&HUE0,1},{"HSTEP",&HSTEP,1},{"BREEZE",&BREEZE,1},{"SEED",&SEED,1},{"SPAN",&SPAN,1},{"NCRUSH",&NCRUSH,1},{"NSIDES",&NSIDES,1},{"SPIKED",&SPIKED,1},{"NBLADE",&NBLADE,1},{"NPEG",&NPEG,1},{"PRING",&PRING,1},{"PEGR",&PEGR,1},{"CPEG",&CPEG,1},{"NPINZ",&NPINZ,1},{"PER",&PER,1},{"AMAX",&AMAX,1},{"NHAND",&NHAND,1},{"GATE",&GATE,1},{"HOOKR",&HOOKR,1},{"NSAIL",&NSAIL,1},{"PORTA",&PORTA,1},{"PORTB",&PORTB,1},{"PORTR",&PORTR,1},{"F0",&F0,1},{"F1",&F1,1},{"STEP",&STEP,1},{"TMAX",&TMAX,1},{"SPP",&SPP,1},{"BT",BT,3},{"BB",BB,3},{"RC",RC,3},{"OC",OC,3},{"HC",HC,3},{"EA",EA,3},{"EB",EB,3},{"GLOW",&GLOW,1}};
static unsigned long long rs=88172645463325252ull;
static float rnd(){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (rs>>11)*(1.f/9007199254740992.f);}
static float ru(float a,float b){return a+(b-a)*rnd();}
#define PORTD (RAD-PORTR-6)
static int rainbow(){return AR==RELOJ||AR==MOLINO;}

// ---------------------------------------------------------------- obstáculos (compartidos por física y dibujo)
typedef struct{float ax,ay,bx,by,r,w,tooth,per;int haz,mat;}Part; // cápsula que gira a w rad/s alrededor del centro
static float wrap(float a){while(a>PI)a-=2*PI;while(a<-PI)a+=2*PI;return a;}
static float R0(){return RAD-(2*BR*1.5f+8);}
static int parts(float t,Part*p){int n=0;
#define CAPS(a,l0,l1,rr,ww,to,pe,hz,mt) {float c_=cosf(a),s_=sinf(a);p[n++]=(Part){c_*(l0),s_*(l0),c_*(l1),s_*(l1),rr,ww,to,pe,hz,mt};}
 if(AR==BLADE)for(int j=0;j<NBLADE;j++)CAPS(OMEGA*t+2*PI*j/NBLADE+.6f,24,RAD-13-1.5f*BR,13,OMEGA,8,26,1,2)
 if(AR==PEGS){for(int j=0;j<NPEG;j++)CAPS(OMEGA*t+2*PI*j/NPEG,PRING*(RAD-PEGR-1.5f*BR),PRING*(RAD-PEGR-1.5f*BR),PEGR,OMEGA,0,1,1,2)if(CPEG)CAPS(0,0,0,PEGR*1.15f,0,0,1,1,2)}
 if(AR==PINCERS){float ph=2*PI*t/PER,a0=.05f,a=a0+(AMAX-a0)*(.5f-.5f*cosf(ph)),da=(AMAX-a0)*.5f*sinf(ph)*2*PI/PER;
  for(int j=0;j<NPINZ;j++)for(int s=-1;s<=1;s+=2)CAPS(OMEGA*t+PI*j-PI/2+s*a/2,24,RAD-14-1.5f*BR,14,OMEGA+s*da/2,8,30,1,2)}
 if(AR==RELOJ)for(int j=0;j<NHAND;j++)CAPS(-PI/2+OMEGA*t+2*PI*j/NHAND,0,RAD-BR-6,10,OMEGA,0,1,0,1)
 if(AR==MOLINO)for(int j=0;j<NSAIL;j++)CAPS(OMEGA*t+2*PI*j/NSAIL,0,RAD-12-1.5f*BR,12,OMEGA,0,1,0,1)
 return n;}
#define NHK 14
static float HK[NHK+1][2];
static void mkhook(){float r0=R0(),h=1.95f;for(int k=0;k<=NHK;k++){float th=h+(PI-h)*k/NHK,f=powf(fmaxf(0,(PI-th)/(PI-h)),1.3f),r=r0-(r0-HOOKR*RAD)*f;HK[k][0]=r*cosf(th);HK[k][1]=r*sinf(th);}}
static inline float capd(float x,float y,float ax,float ay,float bx,float by,float*u){float dx=bx-ax,dy=by-ay,l=dx*dx+dy*dy,k=l>1e-6f?cl(((x-ax)*dx+(y-ay)*dy)/l,0,1):0;*u=k*sqrtf(l);x-=ax+k*dx;y-=ay+k*dy;return sqrtf(x*x+y*y);}
static float POLYRC=462;static float apo(){return POLYRC*cosf(PI/NSIDES);}
static int spk(int k){return k==0||(SPIKED>=2&&((int)NSIDES)%2==0&&k==(int)NSIDES/2);}
#define SPIKE 36.f

// ---------------------------------------------------------------- simulación
typedef struct{float x,y,vx,vy,cool,cmax,fuse,grow,gv,hue,e1,e2,d1,d2,wh;int flag,dead;float popt;}Ball;
static Ball B[MAXB];static int N;
typedef struct{float x,y,z,vx,vy,vz,r,life,max,hue;}Drop;static Drop D[MAXD];static int ND;
typedef struct{float x,y,t,hue,big;}Fx;static Fx FX[4096];static int NFX;
typedef struct{float x,y,hue,a;}Tr;static Tr TRL[4096];static int NTR;
static float simt,vt,t1=-1,tcap=-1,tburst=-1,ringk=0;static float gapmax=0,lastp=0;static int total=1,popn=0;static FILE*ev;
static void drops(float x,float y,float hue,int n,float sp){for(int i=0;i<n&&ND<MAXD;i++){float a=2*PI*(i+rnd()*.7f)/n,s=sp*ru(.45,1.15),z=ru(-.25,.9);D[ND++]=(Drop){x+cosf(a)*BR*.7f,y+sinf(a)*BR*.7f,BR,cosf(a)*s,sinf(a)*s,z*s*.8f,BR*ru(.16,.42),0,ru(.35,.8),hue+ru(-.03,.03)};}}
static void blast(int k,float x,float y,float R,float p){for(int i=0;i<N;i++)if(i!=k){float dx=B[i].x-x,dy=B[i].y-y,d=sqrtf(dx*dx+dy*dy)+1e-3f;if(d<R){float q=p*(1-d/R);dx/=d;dy/=d;B[i].vx+=dx*q;B[i].vy+=dy*q;float c=dx*dx-dy*dy,s=2*dx*dy;B[i].d1-=c*q*.02f;B[i].d2-=s*q*.02f;}}}
static void impact(Ball*b,float nx,float ny,float vn,char wall){ // vn>0
 if(vn<45)return;float k=.0165f*fminf(vn-45,700);b->d1-=(nx*nx-ny*ny)*k;b->d2-=2*nx*ny*k;
 if(ev&&wall&&vn>170&&N<=40)fprintf(ev,"b %.3f %.1f %.0f\n",vt,b->x,vn);}
static void hit(Ball*b,float nx,float ny,float d,float wx,float wy,float rest){ // normal hacia fuera del obstáculo, d<0 = dentro
 b->x-=nx*d;b->y-=ny*d;float vn=(b->vx-wx)*nx+(b->vy-wy)*ny;if(vn<0){b->vx-=(1+rest)*vn*nx;b->vy-=(1+rest)*vn*ny;impact(b,nx,ny,-vn,1);}}
static void touch(Ball*b){if(b->cool<=0&&b->fuse<0&&tcap<0){b->fuse=.075f;}}
// vuelo al lado contrario: la bola explota donde toca y las dos nuevas cruzan como un chispazo y aparecen enfrente
typedef struct{float ax,ay,bx,by,t,h0,h1;}Fly;static Fly FL[MAXB];static int NFL;
#define TFLY .30f
static float clearance(float x,float y,float t){float m=1e9f,u;Part P[16];int n=parts(t,P);for(int i=0;i<n;i++)if(P[i].haz)m=fminf(m,capd(x,y,P[i].ax,P[i].ay,P[i].bx,P[i].by,&u)-P[i].r-BR);
 float d=sqrtf(x*x+y*y);if(AR==POLY){for(int k=0;k<NSIDES;k++){float a=-PI/2+OMEGA*t+2*PI*k/NSIDES;m=fminf(m,apo()-(spk(k)?SPIKE:-40)-BR-(x*cosf(a)+y*sinf(a)));}}
 if(AR==RING){float a=atan2f(y,x);for(int j=0;j<NCRUSH;j++)if(fabsf(wrap(a-(-PI/2+OMEGA*t+2*PI*j/NCRUSH)))<SPAN/2+.12f)m=fminf(m,RAD-SPIKE-BR-d);}
 return m;}
static void across(float x,float y,float*ox,float*oy){float a0=atan2f(-y,-x),d=sqrtf(x*x+y*y),lim=(AR==POLY?apo():RAD)-2.3f*BR,best=-1e9f;d=cl(d,.55f*RAD,lim);
 for(int j=0;j<13;j++)for(int q=0;q<3;q++){float a=a0+(j%2?1:-1)*((j+1)/2)*.12f,rr=d*(1-.16f*q),px=rr*cosf(a),py=rr*sinf(a),c=fminf(clearance(px,py,simt+TFLY),fminf(clearance(px,py,simt+TFLY+.25f),2.6f*BR)),sc=c-6*((j+1)/2)-5*q;if(sc>best){best=sc;*ox=px;*oy=py;}}}
static void arrive(Fly*f){float x=f->bx,y=f->by,d=sqrtf(x*x+y*y)+1e-3f,ix=-x/d,iy=-y/d,tx=-iy,ty=ix;blast(-1,x,y,BR*4.5f,120);
 for(int s=-1;s<=1;s+=2){float sp=KICK*ru(.38,.62);Ball c=(Ball){x+s*tx*BR*.6f,y+s*ty*BR*.6f,(ix*.8f+s*tx*.65f)*sp,(iy*.8f+s*ty*.65f)*sp,.30f,1,-1,.25f,6,f->h1+(s>0?.03f:0),0,0,0,0,.8f,0,0,0};B[N++]=c;}
 if(ev)fprintf(ev,"s %.3f %.1f %d\n",vt,x,total);}
static void split(int k,float ix,float iy){Ball*b=&B[k];float x=b->x,y=b->y;if(total>=CAP){b->fuse=-1;return;}
 if(!rainbow()){drops(x,y,b->hue,N<60?16:9,520);if(NFX<4096)FX[NFX++]=(Fx){x,y,vt,b->hue,N<30?1.6f:1.01f};
  Fly f={x,y,0,0,vt,b->hue,b->hue+HSTEP+ru(-.05,.05)};across(x,y,&f.bx,&f.by);blast(k,x,y,BR*6,N<200?230:150);B[k]=B[--N];FL[NFL++]=f;total++;ringk=1;
  if(ev)fprintf(ev,"p %.3f %.1f %d\n",vt,x,total);gapmax=fmaxf(gapmax,vt-lastp);lastp=vt;if(t1<0)t1=vt;if(total>=CAP)tcap=vt;return;}
 float l=sqrtf(ix*ix+iy*iy)+1e-6f;ix/=l;iy/=l;float tx=-iy,ty=ix,sp=KICK*ru(.8,1.15);
 drops(x,y,b->hue,CAP>0&&N<60?16:9,520);if(NFX<4096)FX[NFX++]=(Fx){x,y,vt,b->hue,N<30?1.6f:1.01f};
 float h=b->hue+(rainbow()?HSTEP:HSTEP+ru(-.05,.05));float cm=COOL*(rainbow()?1:ru(.6,1.4));
 Ball c=*b;c.hue=h;c.cool=c.cmax=cm;c.fuse=-1;c.grow=.35f;c.gv=5;c.wh=1;c.e1=c.e2=c.d1=c.d2=0;c.flag=0;Ball e=c;
 c.x+=tx*BR*.55f;c.y+=ty*BR*.55f;e.x-=tx*BR*.55f;e.y-=ty*BR*.55f;
 c.vx=(ix*.85f+tx*.6f)*sp;c.vy=(iy*.85f+ty*.6f)*sp;e.vx=(ix*.85f-tx*.6f)*sp*ru(.85,1.1);e.vy=(iy*.85f-ty*.6f)*sp*ru(.85,1.1);
 e.cool=e.cmax=COOL*(rainbow()?1:ru(.6,1.4));e.hue=h+(rainbow()?0:.02f);
 blast(k,x,y,BR*6,N<200?230:150);B[k]=c;B[N++]=e;total++;ringk=1;
 if(ev)fprintf(ev,"p %.3f %.1f %d\n",vt,x,total);
 gapmax=fmaxf(gapmax,vt-lastp);lastp=vt;if(t1<0)t1=vt;if(total>=CAP)tcap=vt;}
static int GX[90*90],NX[MAXB];
static void step(float dt){Part P[16];int np=parts(simt,P);float r0=R0();
 float gg=tburst>=0?-60:G;
 for(int i=0;i<N;i++){Ball*b=&B[i];float s=sqrtf(b->vx*b->vx+b->vy*b->vy);
  // brisa suave en remolinos: da sensación de aire
  float bx=sinf(b->y*.011f+simt*.9f)+sinf(b->y*.023f-simt*.6f+i),by=cosf(b->x*.012f-simt*.8f)+sinf(b->x*.021f+simt*.5f+i*2);
  b->vx+=(bx*BREEZE*.6f)*dt;b->vy+=(gg+by*BREEZE*.6f)*dt;float dr=expf(-(DRAG+s*.00025f+(tburst>=0?1.2f:0))*dt);b->vx*=dr;b->vy*=dr;if(s>1350){b->vx*=1350/s;b->vy*=1350/s;}
  b->x+=b->vx*dt;b->y+=b->vy*dt;b->cool-=dt;
  // muelle de tamaño y de forma
  float tg=b->fuse>=0?1.32f:1;float w=b->fuse>=0?60:26;b->gv+=((tg-b->grow)*w*w-2*(b->fuse>=0?.9f:.36f)*w*b->gv)*dt;b->grow+=b->gv*dt;
  float wo=44;b->d1+=(-b->e1*wo*wo-2*.15f*wo*b->d1)*dt;b->d2+=(-b->e2*wo*wo-2*.15f*wo*b->d2)*dt;b->e1+=b->d1*dt;b->e2+=b->d2*dt;
  float m=sqrtf(b->e1*b->e1+b->e2*b->e2);if(m>.27f){float q=.27f/m;b->e1*=q;b->e2*=q;b->d1*=.6f;b->d2*=.6f;}
  b->wh*=expf(-dt*13);}
 // bola contra bola
 float cs=2*BR*1.02f;int gw=(int)(2*(RAD+60)/cs)+2;if(gw>90)gw=90;float off=RAD+60;
 for(int it=0;it<2;it++){memset(GX,-1,sizeof(int)*gw*gw);
  for(int i=0;i<N;i++){int a=cl((B[i].x+off)/cs,0,gw-1),c=cl((B[i].y+off)/cs,0,gw-1);NX[i]=GX[c*gw+a];GX[c*gw+a]=i;}
  for(int i=0;i<N;i++){int a=cl((B[i].x+off)/cs,0,gw-1),c=cl((B[i].y+off)/cs,0,gw-1);
   for(int yy=c-1;yy<=c+1;yy++)for(int xx=a-1;xx<=a+1;xx++)if(xx>=0&&yy>=0&&xx<gw&&yy<gw)for(int j=GX[yy*gw+xx];j>=0;j=NX[j])if(j>i){
    float dx=B[j].x-B[i].x,dy=B[j].y-B[i].y,mn=BR*(fminf(1.05f,B[i].grow)+fminf(1.05f,B[j].grow)),d2=dx*dx+dy*dy;if(d2>=mn*mn)continue;
    float d=sqrtf(d2)+1e-5f;dx/=d;dy/=d;float o=(mn-d)*.42f;B[i].x-=dx*o;B[i].y-=dy*o;B[j].x+=dx*o;B[j].y+=dy*o;
    float vn=(B[j].vx-B[i].vx)*dx+(B[j].vy-B[i].vy)*dy;if(vn<0){float im=-(1+(vn<-60?.86f:.2f))*vn*.5f;B[i].vx-=dx*im;B[i].vy-=dy*im;B[j].vx+=dx*im;B[j].vy+=dy*im;impact(&B[i],dx,dy,-vn,0);impact(&B[j],dx,dy,-vn,0);}}}}
 {int m=0;for(int i=0;i<NFL;i++){if(vt-FL[i].t>=TFLY&&N<MAXB-2)arrive(&FL[i]);else FL[m++]=FL[i];}NFL=m;}
 if(tburst<0)for(int i=0;i<N;i++){Ball*b=&B[i];float rr=BR*fminf(1.05f,b->grow);
  if(AR==POLY){for(int k=0;k<NSIDES;k++){float a=-PI/2+OMEGA*simt+2*PI*k/NSIDES,nx=cosf(a),ny=sinf(a),d=apo()-(spk(k)?SPIKE:0)-rr-(b->x*nx+b->y*ny);if(d<0)hit(b,-nx,-ny,d,-OMEGA*b->y,OMEGA*b->x,.86f);if(spk(k)&&d<1.5f)touch(b);}}
  else{float d=sqrtf(b->x*b->x+b->y*b->y)+1e-5f,nx=b->x/d,ny=b->y/d,lim=RAD-rr;int in=0;
   if(AR==RING)for(int j=0;j<NCRUSH;j++)if(fabsf(wrap(atan2f(ny,nx)-(-PI/2+OMEGA*simt+2*PI*j/NCRUSH)))<SPAN/2){in=1;lim-=SPIKE;}
   if(d>lim)hit(b,-nx,-ny,lim-d,0,0,AR==RELOJ?.6f:.95f);if(in&&d>lim-1.5f)touch(b);}
  for(int k=0;k<np;k++){Part*p=&P[k];float u,d=capd(b->x,b->y,p->ax,p->ay,p->bx,p->by,&u)-p->r-rr;if(d<1.5f){float dx=p->bx-p->ax,dy=p->by-p->ay,l=dx*dx+dy*dy,q=l>1e-6f?cl(((b->x-p->ax)*dx+(b->y-p->ay)*dy)/l,0,1):0,qx=p->ax+q*dx,qy=p->ay+q*dy,nx=b->x-qx,ny=b->y-qy,m=sqrtf(nx*nx+ny*ny)+1e-5f;nx/=m;ny/=m;
    if(d<0)hit(b,nx,ny,d,-p->w*qy,p->w*qx,p->haz?.95f:.35f);if(p->haz)touch(b);}}
  if(AR==MOLINO){float d=sqrtf(b->x*b->x+b->y*b->y)+1e-5f;if(d<32+rr)hit(b,b->x/d,b->y/d,d-32-rr,0,0,.5f);
   float px=PORTD*cosf(PORTA),py=PORTD*sinf(PORTA);if(hypotf(b->x-px,b->y-py)<PORTR-BR*.3f&&b->cool<=0&&tcap<0){if(NFX<4096)FX[NFX++]=(Fx){b->x,b->y,vt,.58f,1};
    float qx=PORTD*cosf(PORTB),qy=PORTD*sinf(PORTB);b->x=qx;b->y=qy;split(i,-qx,-qy-.6f*RAD);}}
  if(AR==RELOJ){float d=sqrtf(b->x*b->x+b->y*b->y)+1e-5f,nx=b->x/d,ny=b->y/d,th=atan2f(ny,nx),lim=rr+4,dd=d-r0;
   if(th<=GATE&&fabsf(dd)<lim){float s=dd>=0?1:-1;hit(b,nx*s,ny*s,fabsf(dd)-lim,0,0,.5f);}
   for(int k=0;k<NHK+1;k++){float ax,ay,bx,by;if(k<NHK){ax=HK[k][0];ay=HK[k][1];bx=HK[k+1][0];by=HK[k+1][1];}else{ax=bx=r0*cosf(GATE);ay=by=r0*sinf(GATE);}
    float u,q=capd(b->x,b->y,ax,ay,bx,by,&u);if(q<lim){float dx=bx-ax,dy=by-ay,l=sqrtf(dx*dx+dy*dy)+1e-6f;float qx=ax+dx/l*u,qy=ay+dy/l*u;hit(b,(b->x-qx)/(q+1e-5f),(b->y-qy)/(q+1e-5f),q-lim,0,0,.5f);}}
   d=sqrtf(b->x*b->x+b->y*b->y)+1e-5f;th=atan2f(b->y,b->x);if(d>r0+4&&th>GATE-.6f&&th<GATE)b->flag=1;
   if(b->flag&&th>=GATE&&th<GATE+.4f&&b->cool<=0&&tcap<0){b->flag=0;split(i,-cosf(th)*.8f-.6f,-sinf(th)*.8f-.2f);}}
  if(b->fuse>=0){b->fuse-=dt;if(b->fuse<0){ // dirección: lejos del obstáculo ≈ velocidad tras el rebote
    float ix=b->vx,iy=b->vy;if(ix*ix+iy*iy<900){ix=-b->x;iy=-b->y-80;}split(i,ix,iy);}}
 }
 simt+=dt;}
static void fx(float dt){int m=0;for(int i=0;i<ND;i++){Drop*d=&D[i];d->life+=dt;if(d->life<d->max){float k=expf(-2.6f*dt);d->vx*=k;d->vy=d->vy*k+520*dt;d->vz*=k;d->x+=d->vx*dt;d->y+=d->vy*dt;d->z=fmaxf(2,d->z+d->vz*dt);D[m++]=*d;}}ND=m;
 m=0;for(int i=0;i<NFX;i++)if(vt-FX[i].t<.6f)FX[m++]=FX[i];NFX=m;ringk*=expf(-dt*6);}
static int cmpf(const void*a,const void*b){float x=((Ball*)a)->popt,y=((Ball*)b)->popt;return x<y?-1:x>y;}

// ---------------------------------------------------------------- dibujo
typedef struct{Ball b[MAXB];int n;float t;}Snap;static Snap SN[NS];
static V PAL[512];static float lin(float c){return c<=0?0:powf(c,2.2f);}
static void mkpal(){for(int i=0;i<512;i++){float h=2*PI*i/512,L=.755f+.115f*cosf(h-1.85f),C=.19f,a=C*cosf(h),b=C*sinf(h),l=L+.3963377774f*a+.2158037573f*b,m=L-.1055613458f*a-.0638541728f*b,s=L-.0894841775f*a-1.2914855480f*b;l=l*l*l;m=m*m*m;s=s*s*s;
 PAL[i]=v3(fmaxf(0.01f,4.0767416621f*l-3.3077115913f*m+.2309699292f*s),fmaxf(0.01f,-1.2684380046f*l+2.6097574011f*m-.3413193965f*s),fmaxf(0.01f,-.0041960863f*l-.7034186147f*m+1.7076147010f*s));}}
static inline V pal(float h){h-=floorf(h);return PAL[((int)(h*512))&511];}
static V cT,cB,cR,cO,cH,eA,eB,LD;
static inline V env(V d){ // estudio: ventana grande arriba a la izquierda, tira a la derecha, suelo de color
 float up=-d.y;V c=mix(eB,eA,ss(-.7f,.9f,up));static const V N1={-.42f,-.66f,.62f},U1={.84f,-.54f,0},V1={.335f,.52f,.785f};
 float w=dot(d,N1);if(w>.1f){float u=dot(d,U1)/w,v=dot(d,V1)/w;float b=ss(.62f,.5f,fabsf(u))*ss(.46f,.36f,fabsf(v));float cr=1-.55f*(ss(.045f,.02f,fabsf(u))+ss(.045f,.02f,fabsf(v)));c=add(c,mul(v3(1,.98f,.95f),5.2f*b*fmaxf(cr,.2f)));}
 float s=ss(.70f,.8f,d.x)*ss(.98f,.9f,d.x)*ss(.75f,.3f,fabsf(d.y));return add(c,mul(eA,2.6f*s));}
#define SG 760
#define SC 1.36f
static float (*SD)[SG];static float *OCC,*TMP;
#define OG 640
#define OS 2.f
// distancia 2D a todo lo sólido + material
static Part DP[16];static int DN;
static inline float tri(float x){x-=floorf(x);return 1-fabsf(2*x-1);}
static float scene(float x,float y,float t,int*mat){float d=1e9f,q,u;int m=0;float r=sqrtf(x*x+y*y);
 if(tburst<0){if(AR==POLY){float best=-1e9f;int bk=0;for(int k=0;k<NSIDES;k++){float a=-PI/2+OMEGA*t+2*PI*k/NSIDES,p=x*cosf(a)+y*sinf(a);if(p>best)best=p,bk=k;}
   d=fabsf(best-(apo()+11))-11;if(spk(bk)){float a=-PI/2+OMEGA*t+2*PI*bk/NSIDES,al=-x*sinf(a)+y*cosf(a),hl=apo()*tanf(PI/NSIDES)*.97f;float in=apo()-SPIKE*tri((al+hl)/(2*hl)*7);q=fmaxf(in-best,best-apo()-4)*.62f;if(fabsf(al)<hl&&q<d){d=q;m=2;}}}
  else{d=fabsf(r-(RAD+11))-11;
   if(AR==RING)for(int j=0;j<NCRUSH;j++){float a=wrap(atan2f(y,x)-(-PI/2+OMEGA*t+2*PI*j/NCRUSH));float in=RAD-SPIKE*tri((a/SPAN+.5f)*6);q=fmaxf(fmaxf(in-r,r-RAD-4)*.6f,(fabsf(a)-SPAN/2)*r);if(q<d){d=q;m=2;}}}
  for(int k=0;k<DN;k++){Part*p=&DP[k];q=capd(x,y,p->ax,p->ay,p->bx,p->by,&u)-p->r;if(p->tooth>0)q=(q-p->tooth*(tri(u/p->per)-.35f))*.75f;if(q<d){d=q;m=p->mat;}}
  if(AR==BLADE||AR==PINCERS){q=r-30;if(q<d){d=q;m=1;}}
  if(AR==RELOJ){q=r-26;if(q<d){d=q;m=1;}float r0=R0(),th=atan2f(y,x);if(th<=GATE){q=fabsf(r-r0)-4;if(q<d){d=q;m=3;}}else{float g=hypotf(x-r0*cosf(GATE),y-r0*sinf(GATE))-7;if(g<d){d=g;m=3;}}
   for(int k=0;k<NHK;k++){q=capd(x,y,HK[k][0],HK[k][1],HK[k+1][0],HK[k+1][1],&u)-4;if(q<d){d=q;m=3;}}}
  if(AR==MOLINO){q=r-34;if(q<d){d=q;m=1;}for(int k=0;k<DN;k++){float a=OMEGA*t+2*PI*k/NSAIL,c=cosf(a),s=sinf(a),al=x*c+y*s,o=(-x*s+y*c)*(OMEGA>=0?1:-1)*-1;q=fmaxf(fabsf(al-RAD*.5f)-RAD*.33f,fabsf(o-20)-20)-3;if(q<d){d=q;m=4;}}}}
 if(mat)*mat=m;return d;}
static inline float sds(float x,float y){x=x/SC+SG*.5f;y=y/SC+SG*.5f;if(x<1||y<1||x>=SG-2||y>=SG-2)return 40;int i=x,j=y;x-=i;y-=j;return (SD[j][i]*(1-x)+SD[j][i+1]*x)*(1-y)+(SD[j+1][i]*(1-x)+SD[j+1][i+1]*x)*y;}
static float HT;static inline float sd3(V p){float d2=sds(p.x,p.y)+5,dz=p.z-HT+5;return fminf(fmaxf(d2,dz),0)+hypotf(fmaxf(d2,0),fmaxf(dz,0))-5;}
static inline void occ(float x,float y,float*o){x=cl(x/OS+OG*.5f,0,OG-2);y=cl(y/OS+OG*.5f,0,OG-2);int i=x,j=y;x-=i;y-=j;float*a=OCC+(j*OG+i)*5,*b=a+OG*5;for(int c=0;c<5;c++)o[c]=(a[c]*(1-x)+a[c+5]*x)*(1-y)+(b[c]*(1-x)+b[c+5]*x)*y;}
static void blur(int r){for(int pass=0;pass<2;pass++){
#pragma omp parallel for
 for(int c=0;c<OG*5;c++){int k=c%5,l=c/5;float*s=OCC+l*OG*5+k,*d=TMP+l*5+k;float a=0;for(int i=-r;i<=r;i++)a+=s[(i<0?0:i)*5];for(int i=0;i<OG;i++){d[(size_t)i*OG*5]=a/(2*r+1);int p=i+r+1,q=i-r;a+=s[(p>=OG?OG-1:p)*5]-s[(q<0?0:q)*5];}}
 float*t=OCC;OCC=TMP;TMP=t;}} // traspone cada vez: tras dos pasadas vuelve a su sitio
static float *DEP;static V*COL,*ACC,*BL,*BL2;
static V O,FW,RT,UP;static float FOC,CYS=905;
static inline V ray(float px,float py){return add(add(mul(RT,(px-W*.5f)/FOC),mul(UP,(py-CYS)/FOC)),FW);}
static int proj(V p,float*x,float*y,float*s){V d=sub(p,O);float z=dot(d,FW);if(z<10)return 0;*s=FOC/z;*x=W*.5f+dot(d,RT)**s;*y=CYS+dot(d,UP)**s;return 1;}
static V shadeMetal(V p,V n,V v,V base,float rough,float glow){V r=sub(v,mul(n,2*dot(v,n)));float nv=fmaxf(0,-dot(n,v)),f=.06f+.94f*powf(1-nv,5),l=fmaxf(0,dot(n,LD));float o[5];occ(p.x+n.x*20,p.y+n.y*20,o);
 V c=mulv(base,add(mul(v3(1,.97f,.92f),.95f*l),add(mul(eA,.38f),v3(.16f,.16f,.17f))));c=add(c,mulv(base,mul(v3(o[0],o[1],o[2]),.55f)));c=add(c,mul(env(r),rough*(.18f+f)));return add(c,mul(base,glow));}
static float ZOOM=1;static void draw(unsigned char*out,int fi){
 static int init=0;if(!init){init=1;SD=malloc(sizeof(float)*SG*SG);OCC=calloc(OG*OG*5,4);TMP=calloc(OG*OG*5,4);DEP=malloc(W*H*4);COL=malloc(W*H*sizeof(V));ACC=malloc(W*H*sizeof(V));BL=malloc(W*H*sizeof(V)/16+99);BL2=malloc(W*H*sizeof(V)/16+99);
  cT=v3(lin(BT[0]),lin(BT[1]),lin(BT[2]));cB=v3(lin(BB[0]),lin(BB[1]),lin(BB[2]));cR=v3(lin(RC[0]),lin(RC[1]),lin(RC[2]));cO=v3(lin(OC[0]),lin(OC[1]),lin(OC[2]));cH=v3(lin(HC[0]),lin(HC[1]),lin(HC[2]));eA=v3(lin(EA[0]),lin(EA[1]),lin(EA[2]));eB=v3(lin(EB[0]),lin(EB[1]),lin(EB[2]));LD=nrm(v3(-.42f,-.62f,.66f));}
 // cámara: balanceo suave y cercana al empezar
 float yaw=.105f*sinf(vt*.42f+.6f),pit=.17f+.04f*sinf(vt*.31f),DD=2300;O=v3(DD*sinf(yaw),-DD*sinf(pit),DD*cosf(yaw)*cosf(pit));FW=nrm(mul(O,-1));RT=nrm(cross(v3(0,-1,0),mul(FW,-1)));if(RT.x<0)RT=mul(RT,-1);UP=cross(FW,RT);if(UP.y<0)UP=mul(UP,-1);FOC=DD*ZOOM;
 HT=2*BR+12;memset(ACC,0,W*H*sizeof(V));int ns=SPP;
 // mapa de ocupación: sombra de contacto (4), sombra proyectada (3) y color que rebota (0-2)
 memset(OCC,0,OG*OG*20);Snap*sl=&SN[NS-1];
 for(int i=0;i<sl->n;i++){Ball*b=&sl->b[i];V c=pal(b->hue);float r=BR*b->grow,ch=1;for(int q=0;q<2;q++){float x=(b->x+(q?r*.62f:0))/OS+OG*.5f,y=(b->y+(q?r*.95f:0))/OS+OG*.5f,R=r/OS;for(int yy=y-R;yy<=y+R+1;yy++)for(int xx=x-R;xx<=x+R+1;xx++)if(xx>=0&&yy>=0&&xx<OG&&yy<OG&&(xx-x)*(xx-x)+(yy-y)*(yy-y)<R*R){float*o=OCC+(yy*OG+xx)*5;if(q)o[3]=.35f+.65f*ch;else{o[4]=1;o[0]=c.x*ch;o[1]=c.y*ch;o[2]=c.z*ch;}}}}
 blur(4);blur(3);
 for(int s=0;s<ns;s++){Snap*S=&SN[ns==1?NS-1:s];float jx=(s==0||s==3?.25f:-.25f)+(s<2?.125f:-.125f),jy=(s<2?.25f:-.25f)+(s==0||s==2?.125f:-.125f);if(ns==1)jx=jy=0;
  DN=parts(S->t,DP);
#pragma omp parallel for schedule(dynamic,16)
  for(int j=0;j<SG;j++)for(int i=0;i<SG;i++)SD[j][i]=scene((i-SG*.5f)*SC,(j-SG*.5f)*SC,S->t,0);
#pragma omp parallel for schedule(dynamic,16)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V rd=ray(x+.5f+jx,y+.5f+jy);float t=(HT-O.z)/rd.z,tb=-O.z/rd.z;V p=add(O,mul(rd,t));int hitm=0;float rl=sqrtf(dot(rd,rd));
   if(fabsf(p.x)<560&&fabsf(p.y)<560){for(int k=0;k<22&&t<tb;k++){float d=sd3(p);if(d<.35f){hitm=1;break;}t+=fmaxf(d*.9f,.4f)/rl;p=add(O,mul(rd,t));}}
   V v=mul(rd,1/rl),c;
   if(hitm&&t<tb){float e=1.3f;V n=nrm(v3(sd3(v3(p.x+e,p.y,p.z))-sd3(v3(p.x-e,p.y,p.z)),sd3(v3(p.x,p.y+e,p.z))-sd3(v3(p.x,p.y-e,p.z)),sd3(v3(p.x,p.y,p.z+e))-sd3(v3(p.x,p.y,p.z-e))));int m;scene(p.x,p.y,S->t,&m);
     V base=m==0?cR:m==1?cO:m==2?cH:m==3?mix(cR,v3(1,1,1),.45f):v3(.86f,.8f,.7f);float g=m==0?GLOW*(.35f+1.3f*ringk):m==2?.12f+.35f*ringk:m==3?GLOW*.4f:0;c=shadeMetal(p,n,v,base,.75f,g);DEP[y*W+x]=t;}
   else{t=tb;p=add(O,mul(rd,t));float r=sqrtf(p.x*p.x+p.y*p.y);V bc=mix(cT,cB,cl((p.y+1000)/2100,0,1));
     float pd=r-RAD;if(AR==POLY){pd=-1e9f;for(int k=0;k<NSIDES;k++){float a=-PI/2+OMEGA*S->t+2*PI*k/NSIDES;pd=fmaxf(pd,p.x*cosf(a)+p.y*sinf(a));}pd-=apo();}float in=tburst<0?ss(8,0,pd):0;float rg=.5f+.5f*cosf(r*.0785f);bc=mul(bc,1+in*(.16f+.05f*ss(.86f,1,rg)));
     float spot=1.35f*expf(-((p.x+90)*(p.x+90)+(p.y+160)*(p.y+160))/(900.f*900.f))+.42f;float sh=ss(20,-12,sds(p.x-HT*.55f,p.y-HT*.8f)),ao=ss(26,-2,sds(p.x,p.y));float o[5]={0,0,0,0,0};if(r<620)occ(p.x,p.y,o);
     c=mul(bc,spot*(1-.62f*fmaxf(sh,fminf(1,o[3]*1.1f)))*(1-.35f*ao)*(1-.35f*o[4]));V cb=v3(o[0],o[1],o[2]);c=add(c,mulv(cb,add(mul(bc,1.1f),v3(.05f,.05f,.05f))));
     float gd=tburst<0?fabsf(pd-11):1e3f;c=add(c,mul(cR,GLOW*(.10f+.40f*ringk)*expf(-gd/34)));
     V f=v3(0,0,-1);float nv=fabsf(v.z),fr=.03f+.5f*powf(1-nv,4);V rf=v3(v.x,v.y,-v.z);c=add(c,mul(env(rf),fr*.10f));(void)f;
     if(AR==MOLINO&&tburst<0)for(int q=0;q<2;q++){float a=q?PORTB:PORTA,px=p.x-PORTD*cosf(a),py=p.y-PORTD*sinf(a),d=sqrtf(px*px+py*py);if(d<PORTR*2.4f){V pc=q?v3(1,.36f,.05f):v3(.05f,.32f,1);float sw=.5f+.5f*sinf(3*atan2f(py,px)+(q?-1:1)*(d*.16f)+(q?-1:1)*S->t*5);float ins=ss(PORTR+2,PORTR-3,d);c=add(mul(c,1-ins*.92f),mul(pc,ins*(.25f+1.5f*sw*sw*(d/PORTR))+2.2f*expf(-(d-PORTR)*(d-PORTR)/30)+.35f*expf(-d*d/(PORTR*PORTR*1.6f))));}}
     DEP[y*W+x]=t;}
   COL[y*W+x]=c;}
  // bolas y gotas
  int tot=S->n+ND;
#pragma omp parallel
  {int id=omp_get_thread_num(),nt=omp_get_num_threads();int Y0=H*(long)id/nt,Y1=H*(long)(id+1)/nt; // reparte por mitades de pantalla en torno al recipiente
   if(nt==2){Y0=id?(int)CYS:0;Y1=id?H:(int)CYS;}
   for(int i=0;i<tot;i++){V c0;float r,e1=0,e2=0,ch=1,wh=0,hue,vx=0,vy=0;int dp=i>=S->n;
    if(!dp){Ball*b=&S->b[i];r=BR*b->grow;c0=v3(b->x,b->y,BR+2);vx=b->vx;vy=b->vy;float vv=vx*vx+vy*vy,sp=sqrtf(vv)+1e-3f,k=fminf(.16f,sp*.00014f);e1=b->e1+k*(vx*vx-vy*vy)/(vv+1e-3f);e2=b->e2+k*2*vx*vy/(vv+1e-3f);hue=b->hue;ch=1;wh=b->fuse>=0?1-b->fuse/.075f:b->wh;}
    else{Drop*d=&D[i-S->n];float q=1-d->life/d->max;r=d->r*sqrtf(q);c0=v3(d->x,d->y,d->z);hue=d->hue;wh=.25f*q;}
    float px,py,sc;if(!proj(c0,&px,&py,&sc))continue;float m=sqrtf(e1*e1+e2*e2);if(m>.3f){e1*=.3f/m;e2*=.3f/m;m=.3f;}float R=r*(1+m)*sc+2;int x0=fmaxf(0,px-R),x1=fminf(W-1,px+R),y0=fmaxf(Y0,py-R),y1=fminf(Y1-1,py+R);if(x0>x1||y0>y1)continue;
    float id2=1/(1-m*m),ir=1/r;V alb=pal(hue);float o[5];occ(c0.x,c0.y,o);V L0=sub(O,c0);float iz=sqrtf(1-m*m);
    V o1=v3(((1-e1)*L0.x-e2*L0.y)*id2*ir,(-e2*L0.x+(1+e1)*L0.y)*id2*ir,L0.z*ir*iz);float sl_=cl(vx*.0006f,-.35f,.35f);
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){V rd=ray(x+.5f+jx,y+.5f+jy);V d=v3(((1-e1)*rd.x-e2*rd.y)*id2*ir,(-e2*rd.x+(1+e1)*rd.y)*id2*ir,rd.z*ir*iz);
     float a=dot(d,d),b=dot(o1,d),cc=dot(o1,o1)-1,dd=b*b-a*cc;if(dd<0)continue;float t=(-b-sqrtf(dd))/a;if(t>DEP[y*W+x])continue;V q=add(o1,mul(d,t));
     V n=nrm(v3((1-e1)*q.x-e2*q.y,-e2*q.x+(1+e1)*q.y,q.z*iz));V v=nrm(rd);float nv=fmaxf(0,-dot(n,v)),f=powf(1-nv,4);V rf=sub(v,mul(n,2*dot(v,n)));V en=env(rf);
     float l=dot(n,LD),df=cl(l*.62f+.38f,0,1);df*=df*1.15f;float oc[5];float qx=c0.x+n.x*r*1.5f,qy=c0.y+n.y*r*1.5f;if(dp)memset(oc,0,20);else occ(qx,qy,oc);float ao=1-.52f*cl(oc[4],0,1)*(1-.75f*fmaxf(0,n.z));
     V amb=add(mul(eA,.34f*(.6f-.4f*n.y)),v3(.13f,.13f,.14f));V bounce=v3(oc[0],oc[1],oc[2]);
     V sol=mulv(alb,add(mul(v3(1.22f,1.17f,1.08f),df*ao),add(mul(amb,ao),mul(bounce,.5f))));sol=add(sol,mul(mulv(alb,alb),.55f*powf(1-fabsf(nv-.35f),3)*ao));sol=add(sol,mul(en,(.075f+.5f*f)*(.45f+.55f*ao)));{float sp=fmaxf(0,dot(rf,LD));sp*=sp;sp*=sp;sp*=sp;sp*=sp;sp*=sp;sol=add(sol,mul(v3(1,.98f,.94f),1.5f*sp*ss(.0f,.4f,l)));}
     V c=sol;if(ch<.999f){ // pompa vacía que se rellena de color al recargarse
      V bg=COL[y*W+x];float ph=nv*5.2f+q.y*1.4f+hue*6;V ir_=v3(.55f+.45f*cosf(ph*2),.55f+.45f*cosf(ph*2+2.1f),.55f+.45f*cosf(ph*2+4.2f));V gl=add(mul(bg,.82f-.55f*powf(1-nv,2.5f)),mul(ir_,.10f+.50f*powf(1-nv,2.2f)));gl=add(gl,mul(en,.05f+.55f*f));gl=add(gl,mul(alb,.16f+.55f*powf(1-nv,1.6f)));
      float lev=1-2*ch*1.02f,sur=q.y+q.x*sl_+.05f*sinf(q.x*7+vt*9+i);float in=ss(lev-.05f,lev+.05f,sur);V rimc=mul(add(alb,v3(.25f,.25f,.25f)),1.2f);c=mix(gl,sol,in);c=add(c,mul(rimc,.5f*ss(.10f,.0f,fabsf(sur-lev))*(1-f)));}
     if(wh>.01f)c=mix(c,add(mul(alb,1.6f),v3(1.1f,1.1f,1.1f)),cl(wh,0,1)*.5f);
     DEP[y*W+x]=t;COL[y*W+x]=c;}}
   }
  // tubo de cristal del reloj
  if(AR==RELOJ&&tburst<0){float r0=R0(),rm=(r0+RAD)*.5f,mr=(RAD-r0)*.5f+7;float px,py,sc;proj(v3(rm*cosf(GATE-.12f),rm*sinf(GATE-.12f),BR),&px,&py,&sc);
#pragma omp parallel for
   for(int y=(int)py-130;y<(int)py+130;y++)for(int x=(int)px-150;x<(int)px+150;x++)if(x>=0&&x<W&&y<H){V rd=ray(x+.5f+jx,y+.5f+jy);float rl=sqrtf(dot(rd,rd)),t=(BR+mr+4-O.z)/rd.z;V v=mul(rd,1/rl);
    for(int k=0;k<40&&t<DEP[y*W+x]+60/rl;k++){V p=add(O,mul(rd,t));float th=atan2f(p.y,p.x),r=hypotf(p.x,p.y),tc=cl(th,GATE-.27f,GATE+.02f),d;float al=(th-tc)*rm;d=sqrtf((r-rm)*(r-rm)+(p.z-BR)*(p.z-BR))-mr;d=fmaxf(d,fabsf(al)-1);
     if(d<.5f){V n=nrm(v3((r-rm)*p.x/r,(r-rm)*p.y/r,p.z-BR));float nv=fabsf(dot(n,v)),f=powf(1-nv,2);V rf=sub(v,mul(n,2*dot(v,n)));V g=mul(add(cR,v3(.5f,.5f,.5f)),.10f+.9f*f+.35f*ringk);float edge=ss(.03f,.0f,fminf(fabsf(th-GATE-.02f),fabsf(th-GATE+.27f)));COL[y*W+x]=add(add(mul(COL[y*W+x],1-.35f*f),g),add(mul(env(rf),.12f),mul(cR,edge*1.6f)));break;}
     t+=fmaxf(d*.8f,.6f)/rl;}}}
#pragma omp parallel for
  for(int i=0;i<W*H;i++){V q=COL[i];ACC[i]=add(ACC[i],v3(cl(q.x,0,14),cl(q.y,0,14),cl(q.z,0,14)));}}
 // luz aditiva: estela, destellos y ondas
 float px,py,sc;
#define SPLAT(R_,EXPR) {int x0=fmaxf(0,px-(R_)),x1=fminf(W-1,px+(R_)),y0=fmaxf(0,py-(R_)),y1=fminf(H-1,py+(R_));for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float d=hypotf(x-px,y-py);V q=EXPR;ACC[y*W+x]=add(ACC[y*W+x],mul(q,ns));}}
 for(int i=0;i<NTR;i++){Tr*q=&TRL[i];if(proj(v3(q->x,q->y,BR),&px,&py,&sc)){float R=BR*sc*(.35f+.55f*q->a);V c=mul(pal(q->hue),.20f*q->a*q->a);SPLAT(R*1.6f,mul(c,ss(R*1.6f,0,d)))}}
 // explosión: corona de gotas y anillo del color de la bola (se mezclan, no se suman: se ven también sobre fondos claros)
 for(int i=0;i<NFX;i++){Fx*q=&FX[i];float k=fmaxf(0,(vt-q->t)/.40f);if(k>1||!proj(v3(q->x,q->y,BR*1.5f),&px,&py,&sc))continue;V pc=pal(q->hue),lc=mix(pc,v3(1,1,1),.45f);float e=1-(1-k)*(1-k)*(1-k),U=BR*sc*(q->big>1.3f?1.75f:q->big>1.005f?1.2f:1),R=U*(1+2.5f*e),w=1.2f+U*.30f*(1-k)*(1-k),r1=U*(1.1f+2.7f*e),r2=U*(1.5f+3.5f*sqrtf(e)),GR=U*2.6f,m=fmaxf(r2,fmaxf(R+3*w,GR))+3;int ns_=q->big>1.3f?13:9;float a0=q->x*.37f+q->y*.21f;
  int x0=fmaxf(0,px-m),x1=fminf(W-1,px+m),y0=fmaxf(0,py-m),y1=fminf(H-1,py+m);for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float dx=x-px,dy=y-py,d=sqrtf(dx*dx+dy*dy)+1e-3f;if(d>m)continue;V*o=&ACC[y*W+x];
   float A=.85f*(1-k*k)*expf(-(d-R)*(d-R)/(w*w));*o=mix(*o,mul(lc,1.15f*ns),A);
   float an=(atan2f(dy,dx)+a0)*ns_/(2*PI);an=(an-floorf(an+.5f))*2*PI/ns_*d;float u=(d-r1)/(r2-r1);if(u>-.1f&&u<1.1f){float hw=U*.17f*(1-k)*sqrtf(fmaxf(0,4*u*(1-u)))*(.5f+.9f*u);float B_=ss(hw+.9f,hw-.7f,fabsf(an))*(hw>.2f);*o=mix(*o,mul(mix(pc,v3(1,1,1),.18f),1.2f*ns),B_);}
   float g=.85f*powf(1-k,6)*expf(-d*d/(GR*GR*.22f));*o=mix(*o,mul(add(pc,v3(.75f,.75f,.75f)),1.2f*ns),g);}}
 int nj=NFL<5?80:36;float al=NFL<5?.8f:NFL<12?.45f:.28f;for(int i=0;i<NFL;i++){Fly*f=&FL[i];float dx=f->bx-f->ax,dy=f->by-f->ay,L=sqrtf(dx*dx+dy*dy)+1e-3f,k0=cl((vt-f->t)/TFLY,0,1.05f);
  for(int s=-1;s<=1;s+=2)for(int j=nj-1;j>=0;j--){float u=k0-j*.46f/nj;if(u<0||u>1)continue;u=u*u*(3-2*u);float c=s*sinf(PI*u)*.16f*L,q=1-j/(float)nj;V p3=v3(f->ax+dx*u-dy/L*c,f->ay+dy*u+dx/L*c,BR+150*sinf(PI*u));if(!proj(p3,&px,&py,&sc))continue;
   float R=BR*sc*(.16f+.66f*q*q);V col=mix(pal(f->h0+(f->h1-f->h0)*u),v3(1,1,1),.12f+.45f*q*q*q);int x0=fmaxf(0,px-R-1),x1=fminf(W-1,px+R+1),y0=fmaxf(0,py-R-1),y1=fminf(H-1,py+R+1);
   for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float d=hypotf(x+.5f-px,y+.5f-py),a=ss(R+.8f,R*.45f,d)*al*(.12f+.88f*q*q);ACC[y*W+x]=mix(ACC[y*W+x],mul(col,1.45f*ns),a);}}}
 // resplandor a 1/4 y revelado
 int w4=W/4,h4=H/4;
#pragma omp parallel for
 for(int y=0;y<h4;y++)for(int x=0;x<w4;x++){V a={0,0,0};for(int j=0;j<4;j++)for(int i=0;i<4;i++){V c=mul(ACC[(y*4+j)*W+x*4+i],1.f/ns);float m=fmaxf(c.x,fmaxf(c.y,c.z)),k=fmaxf(0,m-.85f)/(m+1e-4f);a=add(a,mul(c,fminf(k,2)));}BL[y*w4+x]=mul(a,1/16.f);}
 for(int ps=0;ps<3;ps++){int r=ps==0?4:ps==1?7:11;
#pragma omp parallel for
  for(int y=0;y<h4;y++){V a={0,0,0};for(int i=-r;i<=r;i++)a=add(a,BL[y*w4+(int)cl(i,0,w4-1)]);for(int x=0;x<w4;x++){BL2[y*w4+x]=mul(a,1.f/(2*r+1));a=add(a,sub(BL[y*w4+(x+r+1<w4?x+r+1:w4-1)],BL[y*w4+(x-r>0?x-r:0)]));}}
#pragma omp parallel for
  for(int x=0;x<w4;x++){V a={0,0,0};for(int i=-r;i<=r;i++)a=add(a,BL2[(int)cl(i,0,h4-1)*w4+x]);for(int y=0;y<h4;y++){BL[y*w4+x]=mul(a,1.f/(2*r+1));a=add(a,sub(BL2[(y+r+1<h4?y+r+1:h4-1)*w4+x],BL2[(y-r>0?y-r:0)*w4+x]));}}}
 float fl=tburst>=0?.22f*expf(-(vt-tburst)*9):0;
#pragma omp parallel for
 for(int y=0;y<H;y++){unsigned s=y*7919u+fi*104729u+1;for(int x=0;x<W;x++){V c=mul(ACC[y*W+x],1.f/ns);float bx=cl((x-1.5f)/4,0,w4-1.001f),by=cl((y-1.5f)/4,0,h4-1.001f);int i=bx,j=by;bx-=i;by-=j;int i1=i+1<w4?i+1:i,j1=j+1<h4?j+1:j;V g=mix(mix(BL[j*w4+i],BL[j*w4+i1],bx),mix(BL[j1*w4+i],BL[j1*w4+i1],bx),by);c=add(c,mul(g,.95f));c=add(c,v3(fl,fl,fl));
  float dx=(x-W*.5f)/W,dy=(y-CYS)/H,vg=1-.55f*(dx*dx*.9f+dy*dy*1.1f);unsigned char*o=out+(y*W+x)*3;float lu=.25f*c.x+.65f*c.y+.1f*c.z;c=add(v3(lu,lu,lu),mul(sub(c,v3(lu,lu,lu)),1.14f));float C[3]={fmaxf(0,c.x*vg),fmaxf(0,c.y*vg),fmaxf(0,c.z*vg)};s=s*1664525u+1013904223u;float no=((s>>16)&255)/255.f-.5f;
  for(int k=0;k<3;k++){float q=C[k]*.92f;q=q*(1+q/9)/(1+q*.62f);q=q<0?0:powf(q,1/2.2f);q=q+.06f*(q-.5f)*(1-fabsf(2*q-1))*2;o[k]=cl(q*255+no*1.6f+.5f,0,255);}}}
}

int main(int c,char**a){char*mode=a[1];for(int i=2;i<c;i++){char*e=strchr(a[i],'=');if(!e)continue;*e=0;if(!strcmp(a[i],"ARENA"))strncpy(ARENA,e+1,15);else if(!strcmp(a[i],"OUT"))strncpy(OUTF,e+1,500);else{int ok=0;for(unsigned k=0;k<sizeof PK/sizeof*PK;k++)if(!strcmp(PK[k].k,a[i])){ok=1;char*q=e+1;for(int j=0;j<PK[k].n;j++){PK[k].v[j]=strtof(q,&q);if(*q==',')q++;}}if(!ok){fprintf(stderr,"parámetro desconocido: %s\n",a[i]);return 2;}}}
 const char*nm[]={"ring","poly","blade","pegs","pincers","reloj","molino"};AR=-1;for(int i=0;i<7;i++)if(!strcmp(ARENA,nm[i]))AR=i;if(AR<0){fprintf(stderr,"escenario desconocido: %s\n",ARENA);return 2;}
 rs=88172645463325252ull^((unsigned long long)(SEED+1)*0x9E3779B97F4A7C15ull);for(int i=0;i<20;i++)rnd();mkhook();mkpal();int dr=!strcmp(mode,"draw");if(!strcmp(mode,"log"))ev=fopen(OUTF,"w");
 if(MAXB<CAP+10){fprintf(stderr,"CAP demasiado grande\n");return 2;}
 float sx=AR==BLADE||AR==PINCERS?(rnd()<.5f?-1:1)*ru(110,210):ru(-120,120);
 B[0]=(Ball){sx,AR==MOLINO?-300:-190,ru(-160,160),-120,0,COOL,-1,1,0,HUE0,0,0,0,0,0,0,0,0};N=1;if(AR==RELOJ){float q=GATE-ru(1.0,1.5),m=(R0()+RAD)*.5f;B[0].x=m*cosf(q);B[0].y=m*sinf(q);B[0].vx=-sinf(q)*150;B[0].vy=cosf(q)*150;B[0].cool=0;}else if(AR!=MOLINO)B[0].cool=0;
 unsigned char*fb=dr?malloc(W*H*3):0;float slow=1,slowt=-9;int nf=TMAX*FPS,fi,bn=0;ZOOM=1.42f;
 for(fi=0;fi<nf;fi++){vt=fi/(float)FPS;
  // cámara lenta en la primera división y justo antes del final
  float tg=1;int fz=0;for(int i=0;i<N&&N<3;i++)if(B[i].fuse>=0)fz=1;if(fz&&t1<0)slowt=vt;if(vt-slowt<.55f)tg=.22f;if(tcap>=0&&tburst<0)tg=.25f;slow+=(tg-slow)*(tg<slow?.65f:.14f);
  if(tcap>=0&&tburst<0&&vt>tcap+1.1f){tburst=vt;ringk=1;if(ev)fprintf(ev,"x %.3f 0 %d\n",vt,total);
   for(int i=0;i<N;i++){float d=hypotf(B[i].x,B[i].y)+1;B[i].vx=B[i].vx*.3f+B[i].x/d*ru(120,330)*(.4f+d/RAD);B[i].vy=B[i].vy*.3f+B[i].y/d*ru(120,330)*(.4f+d/RAD);B[i].fuse=-1;B[i].cool=0;B[i].popt=d/RAD*1.15f+ru(0,.5f);}
   qsort(B,N,sizeof(Ball),cmpf);bn=N;
   for(int i=0;i<150;i++){float an=2*PI*i/150,q=RAD+11;if(ND<MAXD)D[ND++]=(Drop){q*cosf(an),q*sinf(an),20,cosf(an)*ru(250,700),sinf(an)*ru(250,700),ru(0,300),ru(5,11),0,ru(.7,1.5),HUE0+an/(2*PI)};}}
  float slowv=tburst>=0?1:slow;
  for(int s=0;s<SUB;s++){vt=fi/(float)FPS+s/(float)(FPS*SUB);step(slowv/(FPS*SUB));fx((tburst>=0?1:fmaxf(slowv,.45f))/(FPS*SUB));
   if(tburst>=0){float k=(vt-tburst-.75f)/1.0f;int p=0;for(int i=0;i<N;i++){Ball*b=&B[i];float u=(b->popt)/1.65f;if(k>u&&!b->dead){b->dead=1;drops(b->x,b->y,b->hue,bn>600?6:8,420);if(NFX<4096)FX[NFX++]=(Fx){b->x,b->y,vt,b->hue,1};if(ev)fprintf(ev,"f %.3f %.1f %d\n",vt,b->x,++popn);}if(!b->dead)B[p++]=*b;}N=p;}
   if(dr&&s>=SUB-NS){Snap*q=&SN[s-(SUB-NS)];memcpy(q->b,B,sizeof(Ball)*N);q->n=N;q->t=simt;}}
  vt=fi/(float)FPS;
  int m=0;for(int i=0;i<NTR;i++){TRL[i].a-=.055f*fmaxf(slowv,.3f);if(TRL[i].a>0)TRL[m++]=TRL[i];}NTR=m;if(N<=40&&tburst<0)for(int i=0;i<N&&NTR<4000;i++)TRL[NTR++]=(Tr){B[i].x,B[i].y,B[i].hue,1};
  float zt=tburst>=0?1.0f:total<3?1.42f:total<12?1.24f:total<60?1.12f:1.02f;zt=1+(zt-1)*.25f;ZOOM=fi==0?1.1f:ZOOM+(zt-ZOOM)*.03f;
  if(ev)fprintf(ev,"n %d %d\n",fi,total);
  if(dr&&fi>=F0&&fi<F1&&((int)(fi-F0))%(int)STEP==0){draw(fb,fi);fwrite(fb,1,W*H*3,stdout);}
  if(dr&&fi>=F1)break;
  if(tburst>=0&&vt>tburst+5.3f)break;if(!strcmp(mode,"sim")&&vt>66&&tcap<0)break;}
 if(ev)fclose(ev);
 if(!dr)printf("%.3f %.3f %.3f %d %.2f\n",t1,tcap,fi/(float)FPS,total,gapmax);return 0;}
