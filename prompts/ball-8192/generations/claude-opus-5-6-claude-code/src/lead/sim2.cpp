// Ball 8,192: ball solver, part 1 (intact drum). Sub-stepped sequential impulses with soft contacts and a relax pass,
// Coulomb friction with real spin, warm starting. The arm is a real body with one turning axis and a motor with limited torque.
// g++ -O3 -march=native -ffast-math -fno-finite-math-only -std=c++17 sim.cpp -o sim
// sim2 (2026-12-23 night, Zach: "not all the balls are actually doubling each round because some of them dont actually go down the guided track"): from the fifth round on every ball that fits is led into the track before the pin is hit, and the crack starts at the pin and runs from ball to ball.
// usage: sim2 <outdir> <t_end> [table.txt] [lock second] [name=value ...]
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <string>
#include <random>
#include <chrono>
#include <sys/stat.h>
#include <map>
#include <queue>
#include <fstream>
#include <sstream>
#include <unistd.h>
#include <sys/wait.h>
using std::vector; using std::max; using std::min;
struct V3{double x,y,z; V3(double a=0,double b=0,double c=0):x(a),y(b),z(c){}};
static inline V3 operator+(V3 a,V3 b){return V3(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V3 operator-(V3 a,V3 b){return V3(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V3 operator*(V3 a,double s){return V3(a.x*s,a.y*s,a.z*s);} static inline V3 operator-(V3 a){return V3(-a.x,-a.y,-a.z);}
static inline void operator+=(V3&a,V3 b){a.x+=b.x;a.y+=b.y;a.z+=b.z;} static inline void operator-=(V3&a,V3 b){a.x-=b.x;a.y-=b.y;a.z-=b.z;}
static inline double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V3 cross(V3 a,V3 b){return V3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline double len(V3 a){return std::sqrt(dot(a,a));} static inline V3 norm(V3 a){double l=len(a); return l>1e-15?a*(1/l):V3(0,0,1);}
struct Q{double w,x,y,z;}; static inline Q qmul(Q a,Q b){return {a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z,a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w};}
static inline Q qnorm(Q q){double l=1/std::sqrt(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z); return {q.w*l,q.x*l,q.y*l,q.z*l};} static inline Q qconj(Q q){return {q.w,-q.x,-q.y,-q.z};}
static inline V3 qrot(Q q,V3 v){V3 u(q.x,q.y,q.z); V3 t=cross(u,v)*2; return v+t*q.w+cross(u,t);}
static Q qbetween(V3 a,V3 b){double d=dot(a,b); if(d<-0.999999){V3 o=fabs(a.x)<.9?V3(1,0,0):V3(0,1,0); V3 c=norm(cross(a,o)); return {0,c.x,c.y,c.z};} V3 c=cross(a,b); return qnorm({1+d,c.x,c.y,c.z});}
static double smooth(double x){x=min(1.,max(0.,x)); return x*x*(3-2*x);}

static std::map<std::string,double> SP; static double sp_(const std::string&k,double d){auto it=SP.find(k); return it==SP.end()?d:it->second;}
// ---------------------------------------------------------------- geometry (same numbers as geo.py)
static const double PI=M_PI, BR=.006, MB=1.6e-3, IB=.4*MB*BR*BR, IMB=1/MB, IIB=1/IB;
static const double R_IN=.190, DEPTH=.063, TH_G=-78*PI/180, HUB_R=.016;
static const double RAIL_R=.175, RAIL_HT=.001, RAIL_H=.054, PHI_ROOT=87*PI/180;
static const int NS=26; static const double LIP_C=.092, LIP_R=.083, LIP_B=110*PI/180, SLAT_W=.0058, SLAT_H=.054, DROP=.055;
static const double GATE_T=.005, GR0=.1765, GR1=.1895, SPK_L=.006, SPK_Z=.006;
static const double BZ0=.0555,BZ1=.0615,BW=.007,BR1=.187, PR0=.016,PR1=.1725,PT=.002,PZ0=.0008, FR0=.1805,FR1=.1855;
static V3 edir(double p){double t=TH_G-p; return V3(cos(t),sin(t),0);} static V3 fdir(double p){double t=TH_G-p; return V3(sin(t),-cos(t),0);}
static const int NMAX=8193;

// ---------------------------------------------------------------- state
static V3 x[NMAX],v[NMAX],w[NMAX],ax[NMAX]; static Q q[NMAX],tq[NMAX]; static int n=1,sib[NMAX]; static double g0[NMAX],gd[NMAX],ts[NMAX],born[NMAX],gu[NMAX];
static double T=0, arm=0, warm=0, IIA=1/.03, motorMax=6; static double gateH=1,gateV=0,slatH[NS],slatV[NS],bow=0,bowV=0; static V3 slatP[NS],slatD[NS];
static double wTarget=0; static double fSpike=0,fFinger=0,fPaddle=0,fLid=0,torque=0; static std::mt19937 rng(8192);
static double U(){return std::uniform_real_distribution<double>(0,1)(rng);}
static V3 rdir(){double z=2*U()-1,a=2*PI*U(),r=sqrt(max(0.,1-z*z)); return V3(r*cos(a),r*sin(a),z);}
static const double INF=1e30; static bool alive[NMAX]; static double fresh[NMAX]; static FILE*ev=nullptr;
static void event(int kind,double t,double val,V3 p){ if(!ev) return; float a[6]={(float)kind,(float)t,(float)val,(float)p.x,(float)p.y,(float)p.z}; fwrite(a,4,6,ev);} 

static std::string outDir;
struct Con{int i,j,key; V3 n,x0,ub,ua; double s0,a0,ln,mu,e,vn0,lm; V3 lt; double mn,mt;};
static vector<Con> C; struct Mem{int key; double ln; V3 lt;}; static Mem mem[NMAX][28]; static int nm[NMAX];
static double hPrev=1e-3;
static void warmstart(Con&c,double sc){for(int k=0;k<nm[c.i];k++) if(mem[c.i][k].key==c.key){c.ln=mem[c.i][k].ln*sc; V3 t=mem[c.i][k].lt*sc; c.lt=t-c.n*dot(t,c.n); return;} c.ln=0;c.lt=V3();}

// growth curve of a splitting pair: S = half distance / BR. First a hair crack, then the halves part.
static double S_of(double u){return .03*min(1.,u*8)+.97*smooth((u-.06)/.94);} static double H_of(double u){return max(0.,S_of(u)-.03*(1-u));}

// ---------------------------------------------------------------- contacts with the machine
static void addB(int i,int key,V3 nn,double s,V3 ub,double mu,double e,double sc,bool isArm=false,V3 ua=V3()){
  Con c; c.i=i;c.j=isArm?-2:-1;c.key=key;c.n=nn;c.x0=x[i];c.ub=ub;c.ua=ua;c.s0=s;c.a0=arm;c.mu=mu;c.e=e;c.lm=0; double k=IMB,kt=3.5*IMB; if(isArm){double jn=dot(nn,ua); k+=jn*jn*IIA; kt+=dot(ua,ua)*IIA;}
  c.mn=1/k;c.mt=1/kt; V3 rv=v[i]-(isArm?ua*warm:ub); c.vn0=dot(rv,nn); warmstart(c,sc); C.push_back(c);}
static double lidZ(double r2){double b=1-r2/(R_IN*R_IN); return DEPTH+bow*b*b;}
// closest point helper for a box standing in a local frame (o along e, along f), rounded by rr
static bool boxCon(V3 p,double lo0,double hi0,double lo1,double hi1,double lo2,double hi2,double rr,double marg,V3&nl,double&s,V3&cp){
  double a=min(max(p.x,lo0+rr),hi0-rr),b=min(max(p.y,lo1+rr),hi1-rr),c=min(max(p.z,lo2+rr),hi2-rr); V3 d(p.x-a,p.y-b,p.z-c); double l=len(d);
  if(l-rr-BR>marg) return false; if(l<1e-9){d=V3(0,1,0);l=1;} nl=d*(1/l); s=l-rr-BR; cp=V3(a,b,c)+nl*rr; return true;}
static double muCh=.03, muFl=.18, muArm=.06; static double ahead=.030; // how far before the paddle the slats start to drop
static void boundaries(int i,double marg,double sc){
  V3 p=x[i]; double r2=p.x*p.x+p.y*p.y,r=sqrt(r2); bool chn=r>RAIL_R; double mf=chn?muCh*1.5:muFl, mw=chn?muCh:.12;
  if(p.z-BR<marg) addB(i,1,V3(0,0,1),p.z-BR,V3(),mf,.45,sc);
  double lz=lidZ(r2); if(lz-p.z-BR<marg) addB(i,2,V3(0,0,-1),lz-p.z-BR,V3(0,0,bowV),mf*.7,.45,sc);
  if(R_IN-r-BR<marg) addB(i,3,V3(-p.x/r,-p.y/r,0),R_IN-r-BR,V3(),muCh,.45,sc);
  if(r-HUB_R-BR<marg) addB(i,4,V3(p.x/r,p.y/r,0),r-HUB_R-BR,V3(),.2,.4,sc);
  double phi=fmod(TH_G-atan2(p.y,p.x)+4*PI,2*PI);
  if(fabs(r-RAIL_R)<BR+RAIL_HT+marg){ // rail
    if(phi>=PHI_ROOT){ if(p.z<=RAIL_H-RAIL_HT){double sg=r>RAIL_R?1:-1; addB(i,5,V3(sg*p.x/r,sg*p.y/r,0),fabs(r-RAIL_R)-RAIL_HT-BR,V3(),mw,.4,sc);}
      else{double dr=r-RAIL_R,dz=p.z-(RAIL_H-RAIL_HT),l=sqrt(dr*dr+dz*dz); if(l-RAIL_HT-BR<marg&&l>1e-9) addB(i,5,V3(dr/l*p.x/r,dr/l*p.y/r,dz/l),l-RAIL_HT-BR,V3(),.2,.4,sc);}}
    else for(int k=0;k<2;k++){V3 o=edir(k?PHI_ROOT:0.)*RAIL_R; V3 d(p.x-o.x,p.y-o.y,max(0.,p.z-(RAIL_H-RAIL_HT))); double l=len(d); if(l-RAIL_HT-BR<marg&&l>1e-9) addB(i,6+20*k,d*(1/l),l-RAIL_HT-BR,V3(),.2,.4,sc);}}
  if(phi<1.7||phi>6.1){ // lip slats and gate live here
    V3 lc=edir(PHI_ROOT)*LIP_C; double dl=sqrt((p.x-lc.x)*(p.x-lc.x)+(p.y-lc.y)*(p.y-lc.y));
    if(fabs(dl-LIP_R)<BR+.004+marg) for(int k=0;k<NS;k++){ V3 d(p.x-slatP[k].x,p.y-slatP[k].y,0); if(d.x*d.x+d.y*d.y>1.6e-4) continue; double zt=-DROP+.054+slatH[k]*DROP-.001; if(p.z-zt>BR+.001+marg) continue;
      double a=d.x*slatD[k].x+d.y*slatD[k].y; a=min(max(a,-SLAT_W/2),SLAT_W/2); V3 e(d.x-a*slatD[k].x,d.y-a*slatD[k].y,max(0.,p.z-zt)); double l=len(e); if(l-.001-BR<marg&&l>1e-9) addB(i,100+k,e*(1/l),l-.001-BR,V3(0,0,slatV[k]*DROP),.18,.3,sc);}
    V3 e0=edir(0),f0=fdir(0); V3 pl(dot(p,e0),dot(p,f0),p.z); double top=-DROP+.054+gateH*DROP; V3 nl,cp; double s;
    if(fabs(pl.y)<.03&&fabs(pl.x-.183)<.03){
      if(boxCon(pl,GR0,GR1,0,GATE_T,-.1,top,.0005,marg,nl,s,cp)) addB(i,7,e0*nl.x+f0*nl.y+V3(0,0,nl.z),s,V3(0,0,gateV*DROP),.18,.3,sc);
      double sz=top-.054+SPK_Z; double a=min(max(pl.y,-(SPK_L-.0014)),0.),rad=.0014+(.0036-.0014)*(1+a/(SPK_L-.0014)); V3 d(pl.x-.183,pl.y-a,pl.z-sz); double l=len(d); // spike
      if(l-rad-BR<marg&&l>1e-9&&sz>-.004){V3 m=d*(1/l); addB(i,8,e0*m.x+f0*m.y+V3(0,0,m.z),l-rad-BR,V3(0,0,gateV*DROP),.18,.2,sc);}}}
  // arm: local frame e (outward), f (travel)
  V3 e=edir(arm),f=fdir(arm); V3 pl(dot(p,e),dot(p,f),p.z); if(pl.x>-.02&&fabs(pl.y)<BR+BW+marg+.001){ V3 nl,cp; double s;
    auto add=[&](int key,double mu){V3 nw=e*nl.x+f*nl.y+V3(0,0,nl.z),cw=e*cp.x+f*cp.y+V3(0,0,cp.z); addB(i,key,nw,s,V3(),mu,.2,sc,true,V3(cw.y,-cw.x,0));};
    if(boxCon(pl,PR0,PR1,-PT,PT,PZ0,BZ0,.0005,marg,nl,s,cp)) add(9,muArm);
    if(boxCon(pl,FR0,FR1,-PT,PT,PZ0,BZ0,.0012,marg,nl,s,cp)) add(10,muArm);
    if(p.z>BZ0-BR-marg&&boxCon(pl,0,BR1,-BW,BW,BZ0,BZ1,.0008,marg,nl,s,cp)) add(11,.18);}}

// ---------------------------------------------------------------- grid for ball pairs
static const double CS=2*BR+.0016; static vector<int> cellStart,cellItem; static int cellOf[NMAX]; static int GX=30,GY=30,GZ=7;
static inline int cl(int a,int m){return a<0?0:a>=m?m-1:a;}
static void grid(){int nc=GX*GY*GZ; cellStart.assign(nc+1,0); cellItem.resize(n); for(int i=0;i<n;i++) if(alive[i]){int a=cl(int((x[i].x+.2)/CS),GX),b=cl(int((x[i].y+.2)/CS),GY),c=cl(int((x[i].z+.002)/CS),GZ); cellOf[i]=(c*GY+b)*GX+a; cellStart[cellOf[i]+1]++;}
  for(int c=0;c<nc;c++) cellStart[c+1]+=cellStart[c]; vector<int> o(cellStart.begin(),cellStart.end()-1); for(int i=0;i<n;i++) if(alive[i]) cellItem[o[cellOf[i]]++]=i;}
template<class F> static void near(V3 p,F fn){int a=cl(int((p.x+.2)/CS),GX),b=cl(int((p.y+.2)/CS),GY),c=cl(int((p.z+.002)/CS),GZ);
  for(int cc=max(0,c-1);cc<=min(GZ-1,c+1);cc++) for(int bb=max(0,b-1);bb<=min(GY-1,b+1);bb++) for(int aa=max(0,a-1);aa<=min(GX-1,a+1);aa++){int id=(cc*GY+bb)*GX+aa; for(int k=cellStart[id];k<cellStart[id+1];k++) fn(cellItem[k]);}}
static double muBB=.08,eBB=.5;
static void collide(double h,double marg){double sc=h/hPrev; C.clear(); grid();
  for(int i=0;i<n;i++) if(alive[i]) near(x[i],[&](int j){ if(j<=i||sib[i]==j) return; V3 d=x[i]-x[j]; double l2=dot(d,d),m=2*BR+marg; if(l2>m*m) return; double l=sqrt(l2); if(l<1e-6){d=V3(0,0,1e-6);l=1e-6;}
    Con c; c.i=i;c.j=j;c.key=1000+j;c.n=d*(1/l);c.s0=l-2*BR;c.mu=muBB;c.e=eBB;c.mn=.5*MB;c.mt=MB/7;c.lm=0;c.vn0=dot(v[i]-v[j],c.n); warmstart(c,sc); C.push_back(c);});
  for(int i=0;i<n;i++) if(alive[i]) boundaries(i,marg,sc);
  std::sort(C.begin(),C.end(),[](const Con&a,const Con&b){return x[a.i].z<x[b.i].z;}); hPrev=h;}

static double bR,mS,iS; static void softness(double hertz,double zeta,double h){double o=2*PI*hertz,a1=2*zeta+h*o,a2=h*o*a1,a3=1/(1+a2); bR=o/a1;mS=a2*a3;iS=a3;}
static double maxPush=2.0, rodMax=60, slop=.00002;
// the drive is a worm gear: from LOCKT on nothing can push the arm backwards (Zach, 2026-12-23: "make sure on the explosion the arm doesnt snap back"). gj: what the gear has to hold in this small step
static double LOCKT=1e30, gj=0; static inline void gear(){ if(T>=LOCKT){ double g=max(0.,gj-warm/IIA); warm+=(g-gj)*IIA; gj=g; } }
static inline void applyN(Con&c,V3 n,double d){ v[c.i]+=n*(d*IMB); if(c.j>=0) v[c.j]-=n*(d*IMB); else if(c.j==-2){ warm-=d*dot(n,c.ua)*IIA; gear(); } }
static inline void applyT(Con&c,V3 n,V3 d){ v[c.i]+=d*IMB; w[c.i]+=cross(n*(-BR),d)*IIB; if(c.j>=0){v[c.j]-=d*IMB; w[c.j]-=cross(n*BR,d)*IIB;} else if(c.j==-2){ warm-=dot(d,c.ua)*IIA; gear(); } }
static void warmAll(){for(Con&c:C) if(c.ln>0||c.lt.x!=0||c.lt.y!=0||c.lt.z!=0){ if(c.j>=0){V3 d=x[c.i]-x[c.j]; c.n=d*(1/max(1e-9,len(d))); c.lt-=c.n*dot(c.lt,c.n);} applyN(c,c.n,c.ln); applyT(c,c.n,c.lt);} }
static double tEl=0; // time since collision detection
static void solve(double h,bool bias){
  for(Con&c:C){ double s; V3 rv; if(c.j>=0){V3 d=x[c.i]-x[c.j]; double l=len(d); c.n=d*(1/max(1e-9,l)); s=l-2*BR; rv=v[c.i]-v[c.j];} else if(c.j==-2){s=c.s0+dot(c.n,x[c.i]-c.x0)-dot(c.n,c.ua)*(arm-c.a0); rv=v[c.i]-c.ua*warm;} else {s=c.s0+dot(c.n,x[c.i]-c.x0-c.ub*tEl); rv=v[c.i]-c.ub;}
    // friction first (uses the normal impulse so far)
    V3 r=c.n*(-BR); V3 vt=rv+cross(w[c.i],r); if(c.j>=0) vt-=cross(w[c.j],c.n*BR); vt-=c.n*dot(vt,c.n); V3 old=c.lt; V3 lt=c.lt-vt*c.mt; double lim=c.mu*c.ln,l=len(lt); if(l>lim) lt=l>1e-18?lt*(lim/l):V3(); c.lt=lt; applyT(c,c.n,lt-old);
    if(c.j>=0) rv=v[c.i]-v[c.j]; else if(c.j==-2) rv=v[c.i]-c.ua*warm; else rv=v[c.i]-c.ub;
    double vn=dot(rv,c.n),b=0,ms=1,is=0; if(s>0) b=s/h; else if(bias){b=s+slop<0?max(.22*(s+slop)/h,-maxPush):0;}
    double d=-c.mn*ms*(vn+b)-is*c.ln; double nl=max(0.,c.ln+d); d=nl-c.ln; c.ln=nl; c.lm=max(c.lm,nl); applyN(c,c.n,d);}}
struct Rod{int a,b; V3 l; };
static vector<Rod> rods; static vector<double> rodL;
static void solveRods(double h,bool bias,double t){ // the two halves of a splitting ball push each other apart along their axis
  for(size_t k=0;k<rods.size();k++){int a=rods[k].a,b=rods[k].b; double u=gu[a],L=2*BR*S_of(u),Ld=2*BR*(S_of(u+1e-3)-S_of(u))/(1e-3*gd[a]); if(u>=1){L=2*BR;Ld=0;} V3 d=x[a]-x[b]; V3 rv=v[a]-v[b];
    if(L<.004){ V3 er=d-ax[a]*L; V3 want=ax[a]*Ld; if(bias) want-=er*min(200.,.3/h); V3 j=(want-rv)*(.5*MB); v[a]+=j*IMB; v[b]-=j*IMB; rods[k].l+=j; }
    else { double l=len(d); V3 m=d*(1/l); double want=Ld; if(bias) want+=(L-l)*min(200.,.3/h); double j=(want-dot(rv,m))*.5*MB; double acc=dot(rods[k].l,m); double na=min(max(acc+j,-rodMax*h),rodMax*h); j=na-acc; v[a]+=m*(j*IMB); v[b]-=m*(j*IMB); rods[k].l=m*na; }}}
static double wPrevSpike=0;
static double gravity=9.81, rollB=2e-5, dish=0, feed=0;
static void step(double dt,int nsub){ double h=dt/nsub; double vmax=0; for(int i=0;i<n;i++) if(alive[i]) vmax=max(vmax,dot(v[i],v[i])); double marg=min(.004,.0008+2*sqrt(vmax)*dt); collide(h,marg); softness(min(240.,.25/h),8,h);
  rods.clear(); for(int i=0;i<n;i++) if(alive[i]&&sib[i]>i) rods.push_back({i,sib[i],V3()});
  tEl=0; double fs=0,ff=0,fp=0,fl=0; double motor=0;
  for(int k=0;k<nsub;k++){ double t=T+k*h;
    for(int i=0;i<n;i++) if(alive[i]) v[i].z-=gravity*h; if(dish>0) for(int i=0;i<n;i++) if(alive[i]){ double r=hypot(x[i].x,x[i].y); if(r>1e-6&&r<RAIL_R+.012){ double a=dish*h*min(1.,r/.04)/r; v[i].x+=x[i].x*a; v[i].y+=x[i].y*a; } } if(feed>0&&gateH>.5) for(int i=0;i<n;i++) if(alive[i]){ double r=hypot(x[i].x,x[i].y); if(r>RAIL_R){ v[i].x+=x[i].y/r*feed*h; v[i].y-=x[i].x/r*feed*h; } } { gj=0; if(T>=LOCKT) wTarget=max(wTarget,0.); double want=(wTarget-warm)/IIA; double lim=motorMax*h; want=min(max(want,-lim),lim); warm+=want*IIA; motor+=want; }
    warmAll(); for(auto&r:rods) r.l=V3(); solveRods(h,true,t+h); solve(h,true); solveRods(h,true,t+h);
    for(int i=0;i<n;i++) if(alive[i]){x[i]+=v[i]*h; Q o={0,w[i].x,w[i].y,w[i].z}; Q dq=qmul(o,q[i]); q[i]=qnorm({q[i].w+.5*h*dq.w,q[i].x+.5*h*dq.x,q[i].y+.5*h*dq.y,q[i].z+.5*h*dq.z});} arm+=warm*h; tEl+=h;
    solveRods(h,false,t+h); solve(h,false);
    for(Con&c:C) if(c.j<0){ if(c.key==8) fs+=c.ln; else if(c.key==10) ff+=c.ln*fabs(dot(c.n,c.ua))/.183; else if(c.key==9) fp+=c.ln*fabs(dot(c.n,c.ua))/.1; else if(c.key==2) fl+=c.ln;
        if(c.key==1){double wl=len(w[c.i]); if(wl>0){double dw=min(wl,rollB*c.ln*IIB); w[c.i]=w[c.i]*(1-dw/wl);}} } }
  for(Con&c:C) if(c.vn0<-.04&&c.lm>0){V3 rv=c.j>=0?v[c.i]-v[c.j]:c.j==-2?v[c.i]-c.ua*warm:v[c.i]-c.ub; double vn=dot(rv,c.n); double d=-c.mn*(vn+c.e*c.vn0); d=max(0.,c.ln+d)-c.ln; if(d>0) applyN(c,c.n,d);}
  fSpike=fs/dt;fFinger=ff/dt;fPaddle=fp/dt;fLid=fl/dt;torque=motor/dt;
  for(int i=0;i<n;i++) nm[i]=0; for(Con&c:C) if(c.ln>0&&nm[c.i]<28) mem[c.i][nm[c.i]++]={c.key,c.ln,c.lt};
  T+=dt;
  // splitting pairs: keep the drawing axis on the line between the centres; finish when fully grown
  for(size_t k=0;k<rods.size();k++){int a=rods[k].a,b=rods[k].b; V3 d=x[a]-x[b]; double l=len(d); double lag=2*BR*S_of(gu[a])-l; gu[a]=gu[b]=min(1.,gu[a]+dt/gd[a]*min(1.,max(0.,1.4-lag/.0004))); double u=gu[a]; if(l>.003){V3 m=d*(1/l); Q r=qbetween(ax[a],m); ax[a]=m; ax[b]=-m; q[a]=qnorm(qmul(r,q[a])); q[b]=qnorm(qmul(r,q[b])); V3 wv=cross(m,v[a]-v[b])*(1/l); w[a]=wv; w[b]=wv;} else {w[a]=w[b]=V3();}
    if(u>=1&&l>2*BR*.985){sib[a]=sib[b]=-1;} }
}
// ---------------------------------------------------------------- splitting
static double room(V3 p,int i){double m=.02;  near(p,[&](int j){if(j==i||sib[i]==j) return; m=min(m,len(p-x[j])-2*BR);}); double r=sqrt(p.x*p.x+p.y*p.y); m=min(m,p.z-BR); m=min(m,lidZ(r*r)-p.z-BR); m=min(m,R_IN-r-BR); double phi=fmod(TH_G-atan2(p.y,p.x)+4*PI,2*PI); if(phi>=PHI_ROOT&&p.z<RAIL_H+BR) m=min(m,fabs(r-RAIL_R)-RAIL_HT-BR);
  V3 e=edir(arm),f=fdir(arm); double a=dot(p,e),b=dot(p,f); if(a>0&&p.z<BZ0+BR) m=min(m,fabs(b)-PT-BR); if(phi>6.0){m=min(m,-(dot(p,fdir(0))+SPK_L)-BR);} return m;}
static double growT=.10;
static void split(int i,int nb,double t){ // ball i becomes i and nb, axis where there is most room
  V3 best(0,0,1); double bs=-1e9; if(nb==1) best=norm(V3(0,0,1)+fdir(arm)*.10+edir(arm)*.03); else for(int k=0;k<14;k++){V3 a=k==0?V3(0,0,1):rdir(); if(k>0&&k<7){a.z*=.25; a=norm(a);} double s=min(room(x[i]+a*BR,i),room(x[i]-a*BR,i))+.0012*U(); if(s>bs){bs=s;best=a;}}
  if(best.z<0) best=-best; Q wq=qmul(q[i],tq[i]); Q nq=qbetween(V3(0,0,1),best); { double an=2*PI*U(); nq=qmul(nq,{cos(an/2),0,0,sin(an/2)}); }
  // the old ball keeps its colour. The half that carries the old colour is the lower one on even ids, so both appear
  V3 a=(nb&1)?-best:best; if(nb==1) a=-best; Q qa=a.z*best.z+a.x*best.x+a.y*best.y>0?nq:qmul(nq,{0,1,0,0}); Q qb=qmul(qa,{0,1,0,0});
  x[nb]=x[i]; v[nb]=v[i]; w[nb]=w[i]; q[i]=qa; q[nb]=qb; tq[i]=qnorm(qmul(qconj(qa),wq)); tq[nb]=qnorm(qmul(qconj(qb),wq)); ax[i]=a; ax[nb]=-a; sib[i]=nb; sib[nb]=i; g0[i]=g0[nb]=t; gu[i]=gu[nb]=0; gd[i]=gd[nb]=growT; born[nb]=t; alive[nb]=true; fresh[i]=fresh[nb]=T; ts[i]=ts[nb]=INF; nm[nb]=0; event(1,t,nb,x[i]);
  V3 e=a*1e-6; x[i]+=e; x[nb]-=e; }

// ---------------------------------------------------------------- the rounds
static const int NR=13; static double TK[NR+2]={0,3.5,7,10.5,14,17,20,23,25.5,28,30.5,33,36,39,99}; static double gapK[NR+2]={0,.10,.17,.30,.55,1.0,1.4,1.6,1.7,1.8,1.9,2.0,2.0,2.0,2.0};
static int rnd=1; static int phase=0; static double tStrike=-9,gateFall=INF,resume=INF; static int nStart=1; static FILE*lg;
struct Wh{double a=0,b=0,t0=-9,d=1;} wh[4]; static double wheelA(int k,double t){return wh[k].a+(wh[k].b-wh[k].a)*smooth((t-wh[k].t0)/wh[k].d);}
static void setCounter(int to,double t){int d=1000; for(int k=0;k<4;k++,d/=10){int dg=(to/d)%10; double cur=wheelA(k,t); double tgt=cur; int c=int(floor(cur/(2*PI/10)+.5))%10; int df=(dg-c+10)%10; tgt=(floor(cur/(2*PI/10)+.5)+df)*(2*PI/10); wh[k].a=cur; wh[k].b=tgt; wh[k].t0=t+.02*(3-k); wh[k].d=.10+.035*df;}}
static double inChannelS(V3 p){ // arc distance back from the gate if the ball is in the channel, else -1
  double r=hypot(p.x,p.y),phi=fmod(TH_G-atan2(p.y,p.x)+4*PI,2*PI); if(r<RAIL_R||phi<PHI_ROOT*.8) return -1; return (2*PI-phi)*.183;}
// is a ball in the track, between the finger and the pin
static bool inTrack(V3 p){ double r=hypot(p.x,p.y); if(r<RAIL_R) return false; double phi=fmod(TH_G-atan2(p.y,p.x)+4*PI,2*PI),a=fmod(arm,2*PI); return phi>a-.03; }
static FILE*rl=nullptr; static double waveT[NR+2]={0,0,0,0,0,.40,.50,.62,.74,.86,.96,1.04,1.10,1.10,1.10};
// when the crack reaches every ball: it starts at the ball on the pin and runs from ball to ball. Touching balls pass it on at once; a gap must first be closed by the growing halves; through the rail only at its slots, where the balls on both sides nearly touch
static double crackTimes(double t,int&first,double&gapMax,int&loose){ int m=n; vector<double> d(m,1e30); vector<char> done(m,0); vector<char> out(m),beh(m); vector<double> ph(m); V3 e=edir(arm),f=fdir(arm); V3 tip=edir(0)*.183-fdir(0)*SPK_L+V3(0,0,SPK_Z); double bd=1e9; first=0;
  for(int i=0;i<m;i++){ double r=hypot(x[i].x,x[i].y); out[i]=r>RAIL_R; ph[i]=fmod(TH_G-atan2(x[i].y,x[i].x)+4*PI,2*PI); double a=dot(x[i],e),b=dot(x[i],f); beh[i]=a>0&&b<0&&b>-.05; double l=len(x[i]-tip); if(l<bd){bd=l;first=i;} }
  d[first]=0; gapMax=0; loose=0; vector<double> via(m,0);
  for(int k=0;k<m;k++){ int i=-1; double b=1e29; for(int j=0;j<m;j++) if(!done[j]&&d[j]<b){b=d[j];i=j;} if(i<0) break; done[i]=1; if(via[i]>.003){loose++; } gapMax=max(gapMax,via[i]);
    for(int j=0;j<m;j++) if(!done[j]){ double l=len(x[i]-x[j]),g=max(0.,l-2*BR); if(b+l>=d[j]) continue; double w=0; bool rail=out[i]!=out[j]&&ph[i]>PHI_ROOT&&ph[j]>PHI_ROOT&&min(x[i].z,x[j].z)<RAIL_H; if(rail){ g=max(0.,l-.0143); if(g>.004) w+=.25; } if(beh[i]!=beh[j]&&l<.06) w+=.10; double c=b+l+g*4+w; if(c<d[j]){d[j]=c;via[j]=g;} } }
  double mx=1e-9; for(int i=0;i<m;i++) mx=max(mx,d[i]); double T_=waveT[rnd]; for(int i=0;i<m;i++) ts[i]=t+T_*pow(d[i]/mx,.92)+(i==first?0:.004*U()); return T_; }
// a ball that stands apart (a gap of more than 3 mm on its way to the pin) waits: it splits only when a ball that has already split in this round really touches it
static bool waitT[NMAX]; static int nWait=0,nForced=0; static double lastTouch=0;
__attribute__((noinline,noclone,cold)) static void touches(double t){ if(nWait<=0) return; for(const Con&c:C) if(c.j>=0&&c.ln>0) for(int k=0;k<2;k++){ int a=k?c.j:c.i,b=k?c.i:c.j; if(a>=nStart||!waitT[a]) continue; bool done=b>=nStart||alive[b+nStart]; if(done){waitT[a]=false; nWait--; ts[a]=t+.015; lastTouch=t;} } }
// (functions of their own, so that the arithmetic of the rest stays bit for bit what it was: the drum is chaotic, and the good settings of the early rounds depend on it)
__attribute__((noinline,noclone,cold)) static void waiting(double t){ if(nWait<=0) return; touches(t); if(nWait>0&&phase==0&&t>TK[rnd]-.35) for(int i=0;i<nStart;i++) if(waitT[i]){waitT[i]=false; nWait--; nForced++; ts[i]=t;} }
static FILE*al=nullptr;
__attribute__((noinline,noclone,cold)) static int apart(double t){ int first=0,loose=0; double gapMax=0; int m=n; vector<double> d(m,1e30); vector<char> done(m,0); vector<char> out(m),beh(m); vector<double> ph(m); V3 e=edir(arm),f=fdir(arm); V3 tip=edir(0)*.183-fdir(0)*SPK_L+V3(0,0,SPK_Z); double bd=1e9; first=0;
  for(int i=0;i<m;i++){ double r=hypot(x[i].x,x[i].y); out[i]=r>RAIL_R; ph[i]=fmod(TH_G-atan2(x[i].y,x[i].x)+4*PI,2*PI); double a=dot(x[i],e),b=dot(x[i],f); beh[i]=a>0&&b<0&&b>-.05; double l=len(x[i]-tip); if(l<bd){bd=l;first=i;} }
  d[first]=0; gapMax=0; loose=0; vector<double> via(m,0); vector<char> ap(m,0);
  for(int k=0;k<m;k++){ int i=-1; double b=1e29; for(int j=0;j<m;j++) if(!done[j]&&d[j]<b){b=d[j];i=j;} if(i<0) break; done[i]=1; if(d[i]>=10){loose++; ap[i]=1;} gapMax=max(gapMax,via[i]);
    for(int j=0;j<m;j++) if(!done[j]){ double l=len(x[i]-x[j]),g=max(0.,l-2*BR); if(b+l>=d[j]) continue; double w=0; bool rail=out[i]!=out[j]&&ph[i]>PHI_ROOT&&ph[j]>PHI_ROOT&&min(x[i].z,x[j].z)<RAIL_H; if(rail){ g=max(0.,l-.0143); if(g>.004) w+=.25; } if(beh[i]!=beh[j]&&l<.06) w+=.10; double c=b+l+g*4+w+(g>.003?10:0); if(c<d[j]){d[j]=c;via[j]=g;} } }
  nWait=0; if(rnd<10&&!loose) return 0; double mx=1e-9; for(int i=0;i<m;i++) if(!ap[i]) mx=max(mx,d[i]); double T_=waveT[rnd]; for(int i=0;i<m;i++){ ts[i]=t+T_*pow(min(1.,d[i]/mx),.92)+(i==first?0:.004*((i*7919)%1000)*1e-3); waitT[i]=ap[i]; if(ap[i]){ts[i]=INF*.4; nWait++;} } return loose; }
__attribute__((noinline,noclone,cold)) static void apartLog(double t){ int fo=nForced; double lt=lastTouch; int nb=n; nForced=0; lastTouch=t; int k=apart(t); if(!al) al=fopen((outDir+"/apart.txt").c_str(),"a"); fprintf(al,"%d %.4f before %d apart %d | round before: forced %d last_touch_at %.3f\n",rnd,t,nb,k,fo,lt); fflush(al); }
static double AH[NR+2]={0,.03,.03,.03,.03,.03,.03,.045,.07,.10,.13,.15,.16,.16,.16}, MT[NR+2]={0,6,6,6,6,6,6,8,10,14,18,24,30,30,30};
static void strike(double t){ tStrike=t; nStart=n; int nc=0; growT=n==1?.20:n<=4?.16:n<=16?.13:.10; event(2,t,rnd,edir(0)*.183); double smax=0; vector<std::pair<double,int>> ch; for(int i=0;i<n;i++){double s=inChannelS(x[i]); if(s>=0){ch.push_back({s,i}); smax=max(smax,s);} } std::sort(ch.begin(),ch.end()); nc=ch.size();
  double tc=nc<=1?0:min(.030*(nc-1),.10+.05*log2((double)nc)); // wave runs back along the queue
  for(int k=0;k<nc;k++){int i=ch[k].second; double u=nc>1?double(k)/(nc-1):0; ts[i]=t+tc*u*(n>64?1:1)+(n>8?.008*U():0);} V3 mouth=edir(PHI_ROOT*.75)*.15; double tr=n<=16?.10:min(.55,.12+.045*log2((double)n)); double dmax=1e-6; for(int i=0;i<n;i++) if(inChannelS(x[i])<0) dmax=max(dmax,len(x[i]-mouth));
  double t1=n<=16?tc+.03:tc*.45; for(int i=0;i<n;i++) if(inChannelS(x[i])<0) ts[i]=t+t1+tr*len(x[i]-mouth)/dmax+(n>32?.03:.004)*U();
  if(rnd>=5){ int fi,lo; double gm; crackTimes(t,fi,gm,lo); int q=0; for(int i=0;i<n;i++) q+=inTrack(x[i]); if(!rl) rl=fopen((outDir+"/rounds.txt").c_str(),"a"); fprintf(rl,"%d %.4f before %d track %d rest %d first %d tipgap_mm %.3f loose %d gapmax_mm %.1f after %d\n",rnd,t,n,q,n-q,fi,(len(x[fi]-(edir(0)*.183-fdir(0)*SPK_L+V3(0,0,SPK_Z)))-BR)*1e3,lo,gm*1e3,2*n); fflush(rl); }
  if(rnd>=5) apartLog(t); double last=0; for(int i=0;i<n;i++) last=max(last,ts[i]-t); gateFall=t+(n<=2?.13:.10); resume=t+(n==1?.30:n<=16?.26:.22); setCounter(2*n,t+.04);
  fprintf(lg,"strike %d t=%.4f arm=%.4f gap=%.4f n=%d inchannel=%d queue=%.3f wave=%.3f Fspike=%.2f Ffinger=%.2f\n",rnd,t,arm,2*PI*rnd-arm,n,nc,smax,last,fSpike,fFinger); fflush(lg); phase=1; for(int i=nStart;i<2*nStart&&i<NMAX;i++){alive[i]=false;ts[i]=INF;born[i]=-1;} n=2*nStart; }
static double DS[NR+2]={0},SLO[NR+2]={0,1,1,1,1,1,1,1,1,1,1,1,1,1,1};   // outward pull (m/s2) and the pace of the arm while it crosses the opening, per round
static bool atFrame=false; static double GU[NR+2],TH[NR+2],GXL[NR+2],EF[NR+2];   // from round 10 on: how far the finger is past the gate when that comes up again, the force on the pin that counts as a hit, how far the arm may still be from the gate, gentle feed towards the pin
static std::string treeFile; static FILE*fr=nullptr; static void settings(int from){ for(int k=from;k<=NR;k++){ std::string q=std::to_string(k); AH[k]=sp_("AH"+q,AH[k]); MT[k]=sp_("MT"+q,MT[k]); TK[k]=sp_("TK"+q,TK[k]); gapK[k]=sp_("G"+q,gapK[k]); waveT[k]=sp_("W"+q,waveT[k]); GU[k]=sp_("GU"+q,.100); TH[k]=sp_("TH"+q,k<3?.6:k<8?1.2:3); GXL[k]=sp_("GX"+q,4.6); EF[k]=0; if(k>=5){DS[k]=sp_("D"+q,0);SLO[k]=sp_("S"+q,1);EF[k]=sp_("E"+q,0);} } }
// tree=<file> from=<round>: when this round starts the program copies itself, one copy per line of the file (<outdir> name=value ...). Every copy goes on exactly as a whole run with these settings would
static void tree(){ if(treeFile.empty()||rnd!=int(sp_("from",0))) return; std::ifstream f(treeFile); std::string l; int jobs=int(sp_("jobs",8)),run=0; fflush(nullptr); while(std::getline(f,l)){ std::istringstream g(l); std::string d,a; if(!(g>>d)) continue; while(run>=jobs){int st; wait(&st); run--;} pid_t p=fork(); if(p==0){ while(g>>a){size_t k=a.find('='); if(k!=std::string::npos) SP[a.substr(0,k)]=atof(a.c_str()+k+1);} settings(rnd); treeFile.clear(); outDir=d; mkdir(d.c_str(),0755); lg=fopen((d+"/log.txt").c_str(),"w"); ev=fopen("/dev/null","wb"); fr=fopen("/dev/null","wb"); rl=nullptr; al=nullptr; return; } run++; } int st; while(wait(&st)>0); fflush(nullptr); _exit(0); }
static void dump(){ // state at the thirteenth strike, start of the burst solver
  FILE*f=fopen((outDir+"/state.bin").c_str(),"wb"); double hd[8]={T,arm,warm,gateH,(double)nStart,bow,0,0}; fwrite(hd,8,8,f); fwrite(slatH,8,NS,f); double wa[4]; for(int k=0;k<4;k++) wa[k]=wheelA(k,T); fwrite(wa,8,4,f);
  for(int i=0;i<nStart;i++){double a[17]={x[i].x,x[i].y,x[i].z,v[i].x,v[i].y,v[i].z,w[i].x,w[i].y,w[i].z,q[i].w,q[i].x,q[i].y,q[i].z,tq[i].w,tq[i].x,tq[i].y,tq[i].z}; fwrite(a,8,17,f);} fclose(f); }
static void control(double dt){ // called before every step
  double t=T; // motor
  if(phase==0){ double left=2*PI*rnd-gapK[rnd]-arm,tl=TK[rnd]-t; double want=tl>.02?left/tl:4; if(SLO[rnd]!=1&&tl>.02){ double a0=2*PI*(rnd-1),a1=a0+PHI_ROOT+.12; double in=max(0.,a1-max(arm,a0)),rest=max(0.,left-in); if(arm<a1){ double w0=(rest+in/SLO[rnd])/tl; want=arm>a0?w0*SLO[rnd]:w0; } } want=min(max(want,.5),3.4); double acc=9; double dw=min(max(want-wTarget,-acc*dt),acc*dt); wTarget+=dw;
    double thr=TH[rnd]; if(fSpike>thr&&(fFinger>thr*.6||GXL[rnd]!=4.6)&&t>TK[rnd]-.012&&2*PI*rnd-arm<GXL[rnd]&&(rnd<13||atFrame)) strike(t); else if(t>TK[rnd]+.3&&(rnd<13||atFrame)){ fprintf(lg,"late, forced: "); strike(t);} }
  if(phase==1){ double dts=t-tStrike; wTarget=-.35*exp(-dts/.03)*cos(dts*70); if(t>=resume){phase=0; rnd++; wTarget=0; ahead=AH[rnd]; dish=DS[rnd]; tree(); ahead=AH[rnd]; dish=DS[rnd]; feed=EF[rnd]; motorMax=MT[rnd]; rodMax=n>=512?12:60; } }
  waiting(t);
  // splits
  for(int i=0;i<nStart;i++) if(alive[i]&&ts[i]<=t&&sib[i]<0) split(i,i+nStart,t);
  // gate
  double gh=gateH; if(t>=gateFall){gateH=max(0.,gateH-dt/.055); double past=arm-2*PI*(phase==1?rnd:rnd-1); if(past*.183>GU[rnd]&&phase==0){gateFall=INF;}} else if(gateH<1) gateH=min(1.,gateH+dt/.05); gateV=(gateH-gh)/dt;
  double A=arm; V3 e=edir(A),f=fdir(A); for(int k=0;k<NS;k++){double s=dot(slatP[k],f),h=1; if(dot(slatP[k],e)>0) h=s>0?smooth((s-.007)/(ahead-.007)):smooth((-s-.007)/(.026-.007)); double o=slatH[k]; double mv=dt/.05; slatH[k]=o+min(max(h-o,-mv*1.5),mv); slatV[k]=(slatH[k]-o)/dt;}
}
// n must count balls that exist: during a wave ids i+nStart are handed out in split order, so new ids can appear out of order.

int main(int argc,char**argv){ std::string out=argc>1?argv[1]:"out"; double tEnd=argc>2?atof(argv[2]):14; mkdir(out.c_str(),0755); mkdir((out+"/balls").c_str(),0755); lg=fopen((out+"/log.txt").c_str(),"w");
  if(argc>3){FILE*f=fopen(argv[3],"r"); int k; double g; while(f&&fscanf(f,"%d %lf",&k,&g)==2) if(k>=1&&k<=NR) gapK[k]=g; if(f) fclose(f);}
  if(argc>4) LOCKT=atof(argv[4]);
  for(int i=5;i<argc;i++){std::string a=argv[i]; size_t k=a.find('='); if(k!=std::string::npos){ if(a.substr(0,k)=="tree") treeFile=a.substr(k+1); else SP[a.substr(0,k)]=atof(a.c_str()+k+1);} }
  settings(1);
  for(int k=0;k<NS;k++){double b=LIP_B*(k+.5)/NS; V3 c=edir(PHI_ROOT)*LIP_C,d=edir(PHI_ROOT-b); slatP[k]=c+d*LIP_R; slatD[k]=fdir(PHI_ROOT-b); slatH[k]=1;}
  for(int i=0;i<NMAX;i++){sib[i]=-1;ts[i]=INF;born[i]=-1;q[i]=tq[i]={1,0,0,0};}
  setCounter(1,-9); double phi0=97*PI/180; x[0]=edir(phi0)*.183+V3(0,0,BR); arm=phi0-(BR+PT)/.183; wTarget=warm=(2*PI-gapK[1]-arm)/3.5; v[0]=fdir(phi0)*(warm*.183); w[0]=edir(phi0)*(-warm*.183/BR); born[0]=0; alive[0]=true; ev=fopen((out+"/events.bin").c_str(),"wb");
  outDir=out;
  { // rolling: velocity v = w x (r up): w = up x v / r
    w[0]=cross(V3(0,0,1),v[0])*(1/BR);}
  const double dtq=1./240; auto t0=std::chrono::steady_clock::now(); long nq=lround(tEnd*240); fr=fopen((out+"/rigid.bin").c_str(),"wb"); vector<float> buf[3]; int nn[3]; double tt[3];
  auto snap=[&](int s){ buf[s].assign(n*14,0.f); tt[s]=T; for(int i=0;i<n;i++){ if(!alive[i]) continue; float*o=&buf[s][i*14]; double u=sib[i]>=0?gu[i]:1; o[0]=x[i].x;o[1]=x[i].y;o[2]=x[i].z;o[3]=q[i].w;o[4]=q[i].x;o[5]=q[i].y;o[6]=q[i].z;o[7]=sib[i]>=0?H_of(u):1; o[8]=sib[i]>=0&&i>sib[i]?smooth((u-.15)/.8):1; o[9]=tq[i].w;o[10]=tq[i].x;o[11]=tq[i].y;o[12]=tq[i].z;o[13]=1;} nn[s]=n;
    float r[40]; int k=0; r[k++]=arm; r[k++]=gateH; for(int j=0;j<NS;j++) r[k++]=slatH[j]; for(int j=0;j<4;j++) r[k++]=wheelA(j,T); r[k++]=bow; r[k++]=0; r[k++]=n; fwrite(r,4,35,fr); };
  // samples at f-.25, f, f+.25 (240 per second): the last sample of frame f and the first of f+1 are half a frame apart
  double worst=0; double tl=0;
  for(long k=-1;k<nq;k++){ // k counts quarter frames from -1 (f=0, open)
    int s=((k+1)%4+4)%4; if(s<3) snap(s); if(s==2&&sp_("nodump",0)<.5){ long f=(k-1)/4; char nm_[300]; snprintf(nm_,300,"%s/balls/%05ld.bin",out.c_str(),f); FILE*fo=fopen(nm_,"wb"); int N=nn[2]; fwrite(&N,4,1,fo);
        for(int j=1;j>=0;j--){ buf[j].resize(N*14,0.f); for(int i=0;i<N;i++){ float*o=&buf[j][i*14],*z=&buf[j+1][i*14]; if(z[13]<.5f) continue; bool had=o[13]>.5f; if(!had||(fresh[i]>tt[j]&&fresh[i]<=tt[j+1])){ // split between the samples: show the cut from the start of the frame
              float px=o[0],py=o[1],pz=o[2]; if(!had){int p=i; int hb=1; while(hb*2<=i) hb*=2; p=i-hb; px=buf[j][p*14];py=buf[j][p*14+1];pz=buf[j][p*14+2];} memcpy(o,z,14*4); o[0]=px;o[1]=py;o[2]=pz;o[7]=0;if(i>=nStart)o[8]=0;} } }
        for(int j=0;j<3;j++) fwrite(buf[j].data(),4,N*14,fo); fclose(fo); }
    int ns=n>=1024?3:2; for(int a=0;a<2;a++){ atFrame=a==0&&s==3; if(rnd==13&&phase==1) break; control(dtq/2); if(rnd==13&&phase==1){ dump(); fprintf(lg,"state written at T=%.5f, next frame %ld\n",T,(k+2)/4); break; } // two solver steps per quarter frame = 480 per second
      step(dtq/2,ns); }
    if(rnd==13&&phase==1) break;
    if(k%240==239){double el=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count(); double mo=0,so=0; int c=0; for(Con&cc:C) if(cc.j>=0){double s=2*BR-len(x[cc.i]-x[cc.j]); if(s>0){mo=max(mo,s);so+=s;c++;}} else if(cc.j==-1){double s=-(cc.s0); mo=max(mo,s);} int ch=0; for(int i=0;i<n;i++) if(alive[i]&&inChannelS(x[i])>=0) ch++; double ke=0; for(int i=0;i<n;i++) if(alive[i]) ke+=dot(v[i],v[i]);
      fprintf(lg,"t=%.2f n=%d arm=%.3f w=%.2f/%.2f torque=%.2f contacts=%zu overlap max %.3f mm mean %.3f mm inchannel=%d vrms=%.3f lid=%.1fN wall %.1fs (+%.1f)\n",T,n,arm,warm,wTarget,torque,C.size(),mo*1e3,c?so/c*1e3:0,ch,sqrt(ke/n),fLid,el,el-tl); tl=el; fflush(lg);} }
  fclose(fr); fclose(ev); fprintf(lg,"end n=%d\n",n); fclose(lg); }
