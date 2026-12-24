// hook.cpp : the accounting rule of the crack for rounds 10 to 13, linked to the UNCHANGED object code of sim2_before.cpp.
// The drum is chaotic: any change to that file changes the rounding, and with it the first 14 seconds that are kept from the finished film. So the rule hangs on two calls the program makes anyway:
//   fprintf(rl,...)  once per hit, right after the times of the crack have been set  -> apart(): when does the crack reach every ball
//   fwrite(..,fr)    three times per picture                                         -> waiting(): balls that stood apart split only when a ball that has already split really touches them
// Touching chains always come first; a gap of more than 3 mm is used only when there is no other way, and then the ball waits for a real touch.
// build: see build2.sh
#include <cstdio>
#include <cstdarg>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
struct V3{double x,y,z; V3(double a=0,double b=0,double c=0):x(a),y(b),z(c){}}; static V3 operator-(V3 a,V3 b){return V3(a.x-b.x,a.y-b.y,a.z-b.z);} static V3 operator+(V3 a,V3 b){return V3(a.x+b.x,a.y+b.y,a.z+b.z);} static V3 operator*(V3 a,double s){return V3(a.x*s,a.y*s,a.z*s);} static double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;} static double len(V3 a){return sqrt(dot(a,a));}
struct Con{int i,j,key; V3 n,x0,ub,ua; double s0,a0,ln,mu,e,vn0,lm; V3 lt; double mn,mt;};
static const double PI=M_PI,BR=.006,TH_G=-78*PI/180,RAIL_R=.175,RAIL_H=.054,PHI_ROOT=87*PI/180,SPK_L=.006,SPK_Z=.006,INF=1e30; static const int NMAX=8193;
extern std::vector<Con> C asm("_ZL1C"); extern V3 x[] asm("_ZL1x"); extern double ts[] asm("_ZL2ts"),T asm("_ZL1T"),arm asm("_ZL3arm"),TK[] asm("_ZL2TK"),waveT[] asm("_ZL5waveT"); extern bool alive[] asm("_ZL5alive"); extern int n asm("_ZL1n"),nStart asm("_ZL6nStart"),rnd asm("_ZL3rnd"),phase asm("_ZL5phase"); extern FILE*rl asm("_ZL2rl"),*fr asm("_ZL2fr"); extern std::string outDir asm("_ZL6outDir");
static V3 edir(double p){double t=TH_G-p; return V3(cos(t),sin(t),0);} static V3 fdir(double p){double t=TH_G-p; return V3(sin(t),-cos(t),0);}
static bool waitT[NMAX]; static int nWait=0,nForced=0; static double lastTouch=0;
static int apart(double t){ using std::vector; using std::max; using std::min; int m=n,loose=0,first=0; double gapMax=0; vector<double> d(m,1e30); vector<char> done(m,0),out(m),beh(m),ap(m,0); vector<double> ph(m); V3 e=edir(arm),f=fdir(arm); V3 tip=edir(0)*.183-fdir(0)*SPK_L+V3(0,0,SPK_Z); double bd=1e9;
  for(int i=0;i<m;i++){ double r=hypot(x[i].x,x[i].y); out[i]=r>RAIL_R; ph[i]=fmod(TH_G-atan2(x[i].y,x[i].x)+4*PI,2*PI); double a=dot(x[i],e),b=dot(x[i],f); beh[i]=a>0&&b<0&&b>-.05; double l=len(x[i]-tip); if(l<bd){bd=l;first=i;} }
  d[first]=0; for(int k=0;k<m;k++){ int i=-1; double b=1e29; for(int j=0;j<m;j++) if(!done[j]&&d[j]<b){b=d[j];i=j;} if(i<0) break; done[i]=1; if(d[i]>=10){loose++; ap[i]=1;}
    for(int j=0;j<m;j++) if(!done[j]){ double l=len(x[i]-x[j]),g=max(0.,l-2*BR); if(b+l>=d[j]) continue; double w=0; bool rail=out[i]!=out[j]&&ph[i]>PHI_ROOT&&ph[j]>PHI_ROOT&&min(x[i].z,x[j].z)<RAIL_H; if(rail){ g=max(0.,l-.0143); if(g>.004) w+=.25; } if(beh[i]!=beh[j]&&l<.06) w+=.10; double c=b+l+g*4+w+(g>.003?10:0); if(c<d[j]) d[j]=c; } }
  nWait=0; double mx=1e-9; for(int i=0;i<m;i++) if(!ap[i]) mx=max(mx,d[i]); double T_=waveT[rnd]; for(int i=0;i<m;i++){ waitT[i]=ap[i]; if(ap[i]){ts[i]=INF*.4; nWait++;} else ts[i]=t+T_*pow(min(1.,d[i]/mx),.92)+(i==first?0:.004*((i*7919)%1000)*1e-3); } return loose; }
static void waiting(double t){ if(nWait<=0) return; for(const Con&c:C) if(c.j>=0&&c.ln>0) for(int k=0;k<2;k++){ int a=k?c.j:c.i,b=k?c.i:c.j; if(a>=nStart||!waitT[a]) continue; if(b>=nStart||alive[b+nStart]){waitT[a]=false; nWait--; ts[a]=t+.012; lastTouch=t;} }
  if(nWait>0&&phase==0&&t>TK[rnd]-.35) for(int i=0;i<nStart;i++) if(waitT[i]){waitT[i]=false; nWait--; nForced++; ts[i]=t;} }
extern "C" { size_t __real_fwrite(const void*,size_t,size_t,FILE*); size_t __wrap_fwrite(const void*p,size_t s,size_t c,FILE*f){ if(f&&f==fr&&s==4&&c==35) waiting(T); return __real_fwrite(p,s,c,f); }
int __wrap_fprintf(FILE*f,const char*fmt,...){ va_list a; va_start(a,fmt); if(f&&f==rl&&fmt[0]=='%'){ va_list b; va_copy(b,a); int r=va_arg(b,int); double t=va_arg(b,double); va_end(b); int fo=nForced; double lt=lastTouch; int ap=0; nForced=0; lastTouch=t; nWait=0; if(r>=10) ap=apart(t); FILE*o=fopen((outDir+"/apart.txt").c_str(),"a"); if(o){ char q[200]; int k=snprintf(q,200,"%d %.4f before %d apart %d | round before: forced %d last_touch_at %.3f\n",r,t,n,ap,fo,lt); __real_fwrite(q,1,k,o); fclose(o);} } int k=vfprintf(f,fmt,a); va_end(a); return k; } }
