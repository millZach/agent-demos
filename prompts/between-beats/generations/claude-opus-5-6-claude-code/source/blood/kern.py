"""Fast moving surfaces in C (compiled on the farm the first time, then cached): gradient noise and the skin of the white cell."""
import ctypes, hashlib, os, subprocess
import numpy as np

SRC = r'''
#include <math.h>
#include <stdint.h>
#include <string.h>
#define N3(i) (double*)(i)
static inline double fade(double t){return t*t*t*(t*(t*6-15)+10);}
static inline uint32_t hs(int x,int y,int z,int s){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2246822519u+(uint32_t)s*3266489917u;h=(h^(h>>15))*2246822519u;h=(h^(h>>13))*3266489917u;return h^(h>>16);}
static inline double gr(uint32_t h,double x,double y,double z){h&=15;double u=h<8?x:y,v=h<4?y:(h==12||h==14?x:z);return ((h&1)?-u:u)+((h&2)?-v:v);}
static double noi(double x,double y,double z,int s){double fx=floor(x),fy=floor(y),fz=floor(z);int X=(int)fx,Y=(int)fy,Z=(int)fz;x-=fx;y-=fy;z-=fz;double u=fade(x),v=fade(y),w=fade(z);
#define G(a,b,c) gr(hs(X+a,Y+b,Z+c,s),x-a,y-b,z-c)
#define L(t,a,b) ((a)+(t)*((b)-(a)))
return L(w,L(v,L(u,G(0,0,0),G(1,0,0)),L(u,G(0,1,0),G(1,1,0))),L(v,L(u,G(0,0,1),G(1,0,1)),L(u,G(0,1,1),G(1,1,1))));}
void noise(const double*p,int n,int seed,double*o){
#pragma omp parallel for schedule(static) num_threads(6)
for(int i=0;i<n;i++)o[i]=noi(p[3*i],p[3*i+1],p[3*i+2],seed);}
static inline double ss(double a,double b,double x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
/* one family of thin standing folds: they follow the zero lines of a slowly changing noise. n: normal. Returns height, writes the sideways direction */
static double folds(const double*q,const double*n,double f,double w,double H,double t,double cover,int s,double*side,double*prof){
 double a=.22*t,Q[3]={q[0]+.10*t,q[1]-.05*t,q[2]-a};double wp=.55/f*.5;
 double e=.02/f,v[4];for(int k=0;k<4;k++){double x=Q[0]+(k==1)*e,y=Q[1]+(k==2)*e,z=Q[2]+(k==3)*e;double wx=noi(x*f*1.9,y*f*1.9,z*f*1.9,s+5),wy=noi(x*f*1.9+31,y*f*1.9,z*f*1.9,s+6);v[k]=noi((x+wp*wx)*f,(y+wp*wy)*f,z*f,s);}
 double g[3]={(v[1]-v[0])/e,(v[2]-v[0])/e,(v[3]-v[0])/e};double d=g[0]*n[0]+g[1]*n[1]+g[2]*n[2];for(int k=0;k<3;k++)g[k]-=d*n[k];double m=sqrt(g[0]*g[0]+g[1]*g[1]+g[2]*g[2]);double mm=sqrt(m*m+f*f*.16);
 double D=v[0]/mm;double A=ss(cover-.30,cover+.30,noi(q[0]*f*.62+7,q[1]*f*.62-.06*t,q[2]*f*.62+.11*t,s+9));
 double lip=1+.40*noi(Q[0]*f*2.6,Q[1]*f*3.1,Q[2]*f*3.1,s+3)+.08*noi(Q[0]*f*7,Q[1]*f*7,Q[2]*f*7,s+4);
 double x=fabs(D)/w,p=1/(1+x*x*x*x)*.8+.2*exp(-x*x*.12);double h=H*A*lip*p;double lean=1.5*noi(Q[0]*f*.9+3,Q[1]*f*.9,Q[2]*f*.9,s+7);
 double sh=lean*h*h/(H*1.0+1e-9);for(int k=0;k<3;k++)side[k]=g[k]/mm*sh;*prof=A*p;return h;}
/* the white cell. polar grid round the axis: ring i at angle phi[i] from +z, nt spokes. ax: half axes, c: middle, rot: turn about z. cup: 0..1 */
void wbc(const double*phi,int nr,int nt,const double*ax,const double*c,double rot,double t,double cup,double cupf,double fm,double ho,float*pos,float*at){
#pragma omp parallel for schedule(dynamic,8) num_threads(6)
for(int i=0;i<nr;i++)for(int j=0;j<nt;j++){
 double th=6.283185307179586*j/nt,sp=sin(phi[i]),cp=cos(phi[i]),ct=cos(th),st=sin(th);double cr=cos(rot),sr=sin(rot);
 double lx=ct*cr+st*sr,ly=-ct*sr+st*cr; /* spoke in the cell's own frame */
 double wide=1+.10*lx*sp;double X=ax[0]*sp*lx,Y=ax[1]*sp*ly*wide,Z=ax[2]*cp;
 double nn[3]={X/(ax[0]*ax[0]),Y/(ax[1]*ax[1]),Z/(ax[2]*ax[2])};
 double b[3]={X*cr-Y*sr+c[0],X*sr+Y*cr+c[1],Z+c[2]},n[3]={nn[0]*cr-nn[1]*sr,nn[0]*sr+nn[1]*cr,nn[2]};double l=1/sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);for(int k=0;k<3;k++)n[k]*=l;
 double r=sqrt(b[0]*b[0]+b[1]*b[1]);if(cp<0)r=20;
 double far=ss(.8,3.2,r);double low=(.95*noi(b[0]*.17,b[1]*.17+.05*t,b[2]*.17-.09*t,41)+.42*noi(b[0]*.42+.1*t,b[1]*.42,b[2]*.42-.10*t,42))*far;
 for(int k=0;k<3;k++)b[k]+=n[k]*low*1.1;
 double s1[3],s2[3],s3[3],p1,p2,p3;double keep=ss(.95,1.75,r);
 double h1=folds(b,n,.40,.085,1.55,t,-.17,100,s1,&p1),h2=folds(b,n,.72,.065,.85,t*1.15,-.08,200,s2,&p2),h3=folds(b,n,1.7,.05,.22,t*1.3,.02,300,s3,&p3);
 h1*=keep;h2*=keep;h3*=.35+.65*keep;double mx=h1>h2?h1:h2,h=sqrt(h1*h1+h2*h2);h=mx+.35*(h-mx)+h3;
 if(r<3.3&&cp>0){double s4[3],s5[3],p4,p5;double in=1-ss(1.7,2.9,r);const double Rm=.74;double clear=1-fm*(1-ss(Rm-.16,Rm,r));double h4=folds(b,n,2.4,.026,.15,t*1.2,-.10,400,s4,&p4)*in*clear*(.35+.65*cup);double wd=ss(1.02,1.35,r)*(1-ss(2.2,3.2,r));double h5=folds(b,n,1.2,.036,.46,t*1.1,-.12,500,s5,&p5)*wd;h+=h4+h5;for(int k=0;k<3;k++){s1[k]=s1[k]*keep+s4[k]*in*clear+s5[k]*wd;s2[k]*=keep;}p1=p1*keep+p5*wd*.8+p4*in*clear*.35;p2*=keep;if(p1>1)p1=1;}else{for(int k=0;k<3;k++){s1[k]*=keep;s2[k]*=keep;}p1*=keep;p2*=keep;}
 double fine=.022*noi(b[0]*4.5+.3*t,b[1]*4.5,b[2]*4.5-.2*t,50)+.007*noi(b[0]*11,b[1]*11,b[2]*11-.3*t,51);
 double sd[3];for(int k=0;k<3;k++)sd[k]=s1[k]+s2[k];
 /* the cup: one fold that rises on one side first, bends round and closes */
 double a=atan2(b[1],b[0]);double R=.91*(1+.030*cos(2*a+.3+.12*t)+.05*cos(3*a-1.1-.2*t)+.025*cos(5*a+.4*t)+.012*cos(9*a+1));R+=.030*noi(5*cos(a),5*sin(a),b[2]*2+.3*t,62)+.026*noi(8.3*cos(a),8.3*sin(a),b[2]*1.2+.4*t,63)*ss(-.25,.45,noi(1.7*cos(a),1.7*sin(a),.3*t+9,65));double wrap=(1-cos(a-2.5))*.5;double g=ss(wrap*.62,wrap*.62+.38,cup);
 double x=fabs(r-R)/(.050+.012*sin(3*a+t));double pc=1/(1+x*x*x*x)*.82+.18*exp(-x*x*.10);double lipc=1+.10*sin(2*a+1+.3*t)+.07*sin(5*a-.5*t)+.05*noi(3*cos(a),3*sin(a),.4*t,60)+.09*noi(7*cos(a),7*sin(a),.4*t,61)+.035*noi(12*cos(a),12*sin(a),.4*t,64)*ss(-.3,.4,noi(2.1*cos(a),2.1*sin(a),.3*t+4,66));double hc=(r<3)?1.18*g*lipc*pc:0;
 double fl=(r<3)?-.24*cupf*(1-ss(.35,.9,r)):0;double q=hc/1.18;if(r>1e-6&&r<3){double sh=.15*noi(3.6*cos(a),3.6*sin(a),.45*t,70)*q*q*q*g+.014*noi(15*cos(a),15*sin(a),.3*t,71)*q*g+(.05*sin(a*2+.8+.2*t)+.08*sin(3*a+.3*t)+.07)*q*q*g;sd[0]+=b[0]/r*sh;sd[1]+=b[1]/r*sh;}
 h=(h>hc?h+.3*hc:hc+.3*h)+fl+fine;
 /* the floor of the cup: it thins to a film (fm), then draws back from an uneven hole (ho) and gathers in folds at its edge */
 double film=0;{const double Rm=.74;if(r<Rm&&cp>0){double c1=cos(a),s1_=sin(a);double hr=.60*ho*(1+.17*cos(2*a+1.0)+.12*cos(3*a-.7+.3*t)+.06*cos(5*a+2)+.30*noi(2.6*c1,2.6*s1_,.6*t,80)+.10*noi(7*c1,7*s1_,.5*t,81));if(hr>Rm-.05)hr=Rm-.05;double rn=hr+r*(Rm-hr)/Rm,w=rn-hr,on=ss(.03,.42,ho);
  double c0=r>1e-6?b[0]/r:c1,c2=r>1e-6?b[1]/r:s1_;sd[0]+=c0*(rn-r);sd[1]+=c2*(rn-r);double roll=exp(-w*w/(.040*.040))*on;h+=.050*roll*(1+1.2*noi(6*c1,6*s1_,.5*t,82))+on*ho*.085*noi(9*c1,9*s1_,w*5+.3*t,83)*exp(-w*w/(.17*.17));
  h+=fm*(1-r*r/(Rm*Rm))*(-.10+.030*sin(5.1*t)+.05*noi(b[0]*2,b[1]*2,1.3*t,84));
  double rw=r*(1+.13*(1+noi(1.7*c1,1.7*s1_,.3*t,86)*1.6)+.07*noi(6*c1,6*s1_,.4*t,87));if(rw<r)rw=r;film=ss(0,1,fm*1.75-.55*r/Rm+.45*noi(b[0]*2.6,b[1]*2.6,.4*t,85)*(1-fm)-.05)*(1-ss(Rm-.26,Rm-.02,rw))*(1-.92*exp(-w*w/(.050*.050))*ss(.22,.75,ho));}}
 float*P=pos+3*(i*nt+j);for(int k=0;k<3;k++){double nk=k==2?1:0,m=r<3&&cp>0?1-ss(1.3,2.4,r):0;P[k]=(float)(b[k]+(n[k]*(1-m)+nk*m)*h+sd[k]);}
 if(at){float*A=at+4*(i*nt+j);double tip=p1*(h1/1.55+.5*(r<3.3))+p2*.8*(h2/.85);if(tip>1)tip=1;double tc=pc*g;A[0]=(float)(tip>tc?tip:tc);A[1]=(float)r;A[2]=(float)a;A[3]=(float)film;}
}}
'''


def _load():
    here = os.path.dirname(os.path.abspath(__file__)); key = hashlib.md5(SRC.encode()).hexdigest()[:10]; d = "/root/work/beats/out/blood"; os.makedirs(d, exist_ok=True); so = f"{d}/kern-{key}.so"
    if not os.path.exists(so):
        c = f"{d}/kern-{key}.{os.getpid()}.c"; open(c, "w").write(SRC); subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", c, "-o", so + f".{os.getpid()}", "-lm"], check=True); os.replace(so + f".{os.getpid()}", so)
    return ctypes.CDLL(so)


_L = _load(); _D = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_double)); _F = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


def noise(p, seed=0):
    p = np.ascontiguousarray(np.asarray(p, float).reshape(-1, 3)); o = np.empty(len(p)); _L.noise(_D(p), len(p), int(seed), _D(o)); return o


def wbc(phi, nt, ax, c, rot, t, cup, cupf, attrs=True, film=0.0, hole=0.0):
    nr = len(phi); pos = np.empty((nr * nt, 3), np.float32); at = np.empty((nr * nt, 4), np.float32) if attrs else None; ax = np.asarray(ax, float); c = np.asarray(c, float); d = ctypes.c_double
    _L.wbc(_D(phi), nr, nt, _D(ax), _D(c), d(rot), d(t), d(cup), d(cupf), d(film), d(hole), _F(pos), _F(at) if attrs else None); return pos, at
