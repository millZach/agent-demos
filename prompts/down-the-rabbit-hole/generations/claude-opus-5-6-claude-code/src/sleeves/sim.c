// Sleeve cloth: position based dynamics with small steps (XPBD) on a tube grid, around an arm made of elliptical stations.
// sim in.bin out.f32      gcc -fopenmp -O3 -march=native -ffast-math sim.c -lm -o sim
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef float R; typedef struct {R x, y, z;} V;
static inline V vs(V a, V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};} static inline V va(V a, V b){return (V){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V vm(V a, R k){return (V){a.x*k,a.y*k,a.z*k};} static inline R vd(V a, V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V vc(V a, V b){return (V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V vl(V a, V b, R k){return (V){a.x+(b.x-a.x)*k,a.y+(b.y-a.y)*k,a.z+(b.z-a.z)*k};}
enum {MASS, KS, KC, KSH, BU, BV, FRI, THK, SELF, GRAV, VDAMP, EDAMP, WIND, LEE, INNER, SFRI, NPAR};
static void rd(void *p, size_t n, FILE *f){ if (fread(p, 4, n, f) != n){ fprintf(stderr, "short read\n"); exit(2);} }
#define A(T,n) ((T*)calloc((n), sizeof(T)))
typedef struct {int a, b; R l;} E; typedef struct {int a, b, c; R wa, k, o;} B3;   // o: set curl of the cloth, along its outward normal
int main(int ac, char **av){
  FILE *f = fopen(av[1], "rb"); int h[8]; rd(h, 8, f); int NU=h[0], NV=h[1], F=h[2], SUB=h[3], PB=h[4], PT=h[5], K=h[6], NM=h[7], n=NU*NV; R P[NPAR]; rd(P, NPAR, f);
  R *hu=A(R,NV), *hv=A(R,NV), *rs=A(R,NV), *bs=A(R,n), *ss=A(R,K), *cu0=A(R,n), *cv0=A(R,n); rd(hu,NV,f); rd(hv,NV,f); rd(rs,NV,f); rd(ss,K,f); rd(bs,n,f); rd(cu0,n,f); rd(cv0,n,f);
  V *x=A(V,n), *xp=A(V,n), *v=A(V,n), *N=A(V,n); rd(x,3*n,f); int np=(PB+PT)*NU; V *pin=A(V,(size_t)np*F); rd(pin,3*(size_t)np*F,f);
  V *st=A(V,(size_t)K*4*F); rd(st,12*(size_t)K*F,f); R *rr=A(R,2*K); rd(rr,2*K,f); V *up=A(V,F); rd(up,3*F,f); R *wq=A(R,F); rd(wq,F,f); R *puff=A(R,F); rd(puff,F,f); R *md=A(R,NM*9); rd(md,NM*9,f); fclose(f);
  FILE *o = fopen(av[2], "wb"); R dt=1.f/60/SUB; int nf=n; R *w=A(R,n), *m=A(R,n);
  #define I(j,i) ((j)*NU+(((i)+NU)%NU))
  for (int j=0;j<NV;j++) for (int i=0;i<NU;i++){ R dv = .5f*((j?hv[j-1]:0)+(j<NV-1?hv[j]:0)); m[I(j,i)] = P[MASS]*hu[j]*dv; w[I(j,i)] = (j<PB||j>=NV-PT)?0:1/m[I(j,i)]; }
  int ne=0, nb=0; E *e=A(E,4*n); B3 *b=A(B3,2*n); int nst;
  int eb[32], neb=0, bb_[32], nbb=0; eb[0]=0; bb_[0]=0;
  for (int c=0;c<3;c++){ for (int j=0;j<NV;j++) for (int i=0;i<NU;i++) if (j>=PB && j<NV-PT && (i==NU-1?2:i%2)==c) e[ne++]=(E){I(j,i),I(j,i+1),hu[j]}; eb[++neb]=ne; }
  for (int c=0;c<2;c++){ for (int j=c;j<NV-1;j+=2) for (int i=0;i<NU;i++) e[ne++]=(E){I(j,i),I(j+1,i),hv[j]*(i==0?.985f:1.f)}; eb[++neb]=ne; }
  nst=ne;
  for (int c=0;c<4;c++){ for (int j=c&1;j<NV-1;j+=2) for (int i=0;i<NU;i++){ R hh=.5f*(hu[j]+hu[j+1]), l=sqrtf(hh*hh+hv[j]*hv[j]); e[ne++]=(c<2)?(E){I(j,i),I(j+1,i+1),l}:(E){I(j,i+1),I(j+1,i),l}; } eb[++neb]=ne; }
  #define DV(j) (.5f*((j?hv[j-1]:0)+(j<NV-1?hv[j]:0)))
  for (int c=0;c<4;c++){ for (int j=PB;j<NV-PT;j++) for (int i=0;i<NU;i++) if ((i==NU-1?3:i%3)==c) b[nb++]=(B3){I(j,i-1),I(j,i),I(j,i+1),.5f,4*P[BU]*bs[I(j,i)]*hu[j]*DV(j)/powf(hu[j],4),cu0[I(j,i)]}; bb_[++nbb]=nb; }
  for (int c=0;c<3;c++){ for (int j=1+c;j<NV-1;j+=3) for (int i=0;i<NU;i++){ R l0=hv[j-1], l1=hv[j], hm=.5f*(l0+l1); b[nb++]=(B3){I(j-1,i),I(j,i),I(j+1,i),l1/(l0+l1),4*P[BV]*bs[I(j,i)]*hu[j]*DV(j)/powf(hm,4),cv0[I(j,i)]}; } bb_[++nbb]=nb; }
  // neighbours for self collision
  int cap=n*40, npair=0; int *pr=A(int,2*(size_t)cap); R cell=P[SELF]*2.2f; int HS=1<<16; int *hd=A(int,HS), *nx=A(int,n);
  #define HH(a,b_,c) ((unsigned)((a)*73856093u ^ (b_)*19349663u ^ (c)*83492791u) & (HS-1))
  V *s0=A(V,4*K), *s1=A(V,4*K); double emax=0;
  if (getenv("STOP")) F=atoi(getenv("STOP"));
  for (int fr=0; fr<F; fr++){
    int g=fr>0?fr-1:0;
    for (int s=0;s<SUB;s++){
      R k1=(R)(s+1)/SUB, k0=(R)s/SUB; for (int i=0;i<4*K;i++){ s0[i]=vl(st[(size_t)g*4*K+i],st[(size_t)fr*4*K+i],k0); s1[i]=vl(st[(size_t)g*4*K+i],st[(size_t)fr*4*K+i],k1); }
      V u=up[fr]; R W=P[WIND]*wq[fr], tm=(fr-1+k1)/60.f;
      // normals (outward)
      memset(N,0,n*sizeof(V));
      for (int j=0;j<NV-1;j++) for (int i=0;i<NU;i++){ int a=I(j,i),c=I(j,i+1),d=I(j+1,i+1),q=I(j+1,i); V nn=vm(vc(vs(x[q],x[c]),vs(x[d],x[a])),.125f); N[a]=va(N[a],nn); N[c]=va(N[c],nn); N[d]=va(N[d],nn); N[q]=va(N[q],nn); }
      _Pragma("omp parallel for schedule(static)") for (int i=0;i<n;i++){ if (w[i]==0){ xp[i]=x[i]; N[i]=vm(N[i],1/(sqrtf(vd(N[i],N[i]))+1e-12f)); continue; }
        V U=vm(u,W); for (int q=0;q<NM;q++){ R *z=md+9*q; R ph=z[0]*x[i].x+z[1]*x[i].y+z[2]*x[i].z-z[3]*tm+z[4], c=sinf(ph)*z[5]*wq[fr]; U.x+=c*z[6]; U.y+=c*z[7]; U.z+=c*z[8]; }
        V r=vs(U,v[i]); R ar=sqrtf(vd(N[i],N[i]))+1e-12f; V nn=vm(N[i],1/ar); N[i]=nn; R un=vd(r,nn), p; if (un<0) p=-.6f*un*un; else p=.6f*P[LEE]*vd(r,r)+.10f*un; p+=P[INNER]+puff[fr]; if (un<0) p+=.10f*un;
        V a=vm(nn,p*ar*w[i]); a=va(a,vm(u,-P[GRAV])); v[i]=va(v[i],vm(a,dt)); R dm=1-P[VDAMP]*dt; v[i]=vm(v[i],dm); R sp=vd(v[i],v[i]); if (sp>9) v[i]=vm(v[i],3/sqrtf(sp)); xp[i]=x[i]; x[i]=va(x[i],vm(v[i],dt)); }
      V *q0=pin+(size_t)g*np, *q1=pin+(size_t)fr*np; for (int i=0;i<PB*NU;i++) x[i]=vl(q0[i],q1[i],k1); for (int i=0;i<PT*NU;i++) x[(NV-PT)*NU+i]=vl(q0[PB*NU+i],q1[PB*NU+i],k1);
      R id2=1/(dt*dt); 
      for (int it=0;it<2;it++){
        for (int z=0;z<neb;z++){ int zz=((s+it)&1)?neb-1-z:z; _Pragma("omp parallel for schedule(static)") for (int q=eb[zz];q<eb[zz+1];q++){ E *t=e+q; R ws=w[t->a]+w[t->b]; if (ws==0) continue; V d=vs(x[t->b],x[t->a]); R l=sqrtf(vd(d,d))+1e-12f, c=l-t->l; R kk=(t-e)>=nst?P[KSH]:(c>0?P[KS]:P[KC]); R al=id2/kk, la=c/(ws+al)/l; x[t->a]=va(x[t->a],vm(d,la*w[t->a])); x[t->b]=vs(x[t->b],vm(d,la*w[t->b])); } }
        for (int z=0;z<nbb;z++) _Pragma("omp parallel for schedule(static)") for (int q=bb_[z];q<bb_[z+1];q++){ B3 *t=b+q; R wa=t->wa, wc=1-wa, ws=w[t->b]+wa*wa*w[t->a]+wc*wc*w[t->c]; if (ws==0) continue; V d=vs(vs(x[t->b],va(vm(x[t->a],wa),vm(x[t->c],wc))),vm(N[t->b],t->o)); R al=id2/t->k, la=1/(ws+al);
          x[t->b]=vs(x[t->b],vm(d,la*w[t->b])); x[t->a]=va(x[t->a],vm(d,la*wa*w[t->a])); x[t->c]=va(x[t->c],vm(d,la*wc*w[t->c])); } }
      // cloth against cloth
      if (P[SELF]>0){
        if (s%5==0){ memset(hd,-1,HS*sizeof(int)); npair=0;
          for (int i=0;i<n;i++){ int cx=floorf(x[i].x/cell),cy=floorf(x[i].y/cell),cz=floorf(x[i].z/cell); int ji=i/NU, ii=i%NU;
            for (int a=-1;a<2;a++) for (int bb=-1;bb<2;bb++) for (int c=-1;c<2;c++) for (int q=hd[HH(cx+a,cy+bb,cz+c)]; q>=0; q=nx[q]){
              V d=vs(x[i],x[q]); if (vd(d,d)>cell*cell) continue; int dj=abs(ji-q/NU), di=abs(ii-q%NU); if (di>NU/2) di=NU-di; if (di*hu[ji]<P[SELF]*2.2f && dj*.0028f<P[SELF]*2.2f) continue; if (w[i]+w[q]==0) continue; if (npair<cap){ int dup=0; for (int y=npair-1;y>=0&&pr[2*y]==i;y--) if (pr[2*y+1]==q){dup=1;break;} if(!dup){ pr[2*npair]=i; pr[2*npair+1]=q; npair++; } } }
            unsigned hh=HH(cx,cy,cz); nx[i]=hd[hh]; hd[hh]=i; } }
        for (int q=0;q<npair;q++){ int a=pr[2*q], c=pr[2*q+1]; V d=vs(x[a],x[c]); R l2=vd(d,d); if (l2>=P[SELF]*P[SELF]||l2<1e-14f) continue; R l=sqrtf(l2), ws=w[a]+w[c], pn=(P[SELF]-l)/ws/l*.4f; x[a]=va(x[a],vm(d,pn*w[a])); x[c]=vs(x[c],vm(d,pn*w[c])); xp[a]=va(xp[a],vm(d,.85f*pn*w[a])); xp[c]=vs(xp[c],vm(d,.85f*pn*w[c]));
          V r=vs(vs(x[a],xp[a]),vs(x[c],xp[c])); R rn=vd(r,d)/l2; r=vs(r,vm(d,rn)); x[a]=vs(x[a],vm(r,P[SFRI]*w[a]/ws)); x[c]=va(x[c],vm(r,P[SFRI]*w[c]/ws)); } }
      // the arm
      _Pragma("omp parallel for schedule(static,4)") for (int j=PB;j<NV-PT;j++) for (int k=0;k<K-1;k++){ if (rs[j]<ss[k]-.10f || rs[j]>ss[k+1]+.10f) continue; V *a0=s1+4*k, *a1=s1+4*(k+1), *b0=s0+4*k, *b1=s0+4*(k+1); V ax=vs(a1[0],a0[0]); R L2=vd(ax,ax); R rm=fmaxf(rr[2*k],rr[2*k+2])+P[THK];
        for (int i=0;i<NU;i++){ V *p=x+j*NU+i; V d=vs(*p,a0[0]); R t=vd(d,ax)/L2; if (t<-.0f&&k>0) continue; if (t>1&&k<K-2) { if (t>1.6f) continue; } t=t<0?0:t>1?1:t; V c=vl(a0[0],a1[0],t); d=vs(*p,c); if (vd(d,d)>rm*rm) continue;
          V X=vl(a0[1],a1[1],t), Y=vl(a0[2],a1[2],t), Z=vl(a0[3],a1[3],t); R rx=rr[2*k]+(rr[2*k+2]-rr[2*k])*t+P[THK], rz=rr[2*k+1]+(rr[2*k+3]-rr[2*k+1])*t+P[THK]; R q=vd(d,X), y=vd(d,Y), z=vd(d,Z); R M=sqrtf(q*q/(rx*rx)+z*z/(rz*rz)+y*y/(rx*rx)); if (M>=1||M<1e-4f) continue;
          V np_=va(c,vm(d,1+.6f*(1/M-1))); V dn=vs(np_,*p); R pen=sqrtf(vd(dn,dn)); *p=np_;
          V c0=vl(b0[0],b1[0],t), d0=vs(xp[j*NU+i],c0); V X0=vl(b0[1],b1[1],t),Y0=vl(b0[2],b1[2],t),Z0=vl(b0[3],b1[3],t); V mv=va(c,va(vm(X,vd(d0,X0)),va(vm(Y,vd(d0,Y0)),vm(Z,vd(d0,Z0))))); V r=vs(*p,mv); V nn=vm(dn,1/(pen+1e-12f)); r=vs(r,vm(nn,vd(r,nn))); R rl=sqrtf(vd(r,r))+1e-12f, mx=puff[fr]>.05f?0:P[FRI]*pen; R kf=rl<mx?1:mx/rl; *p=vs(*p,vm(r,kf)); if (pen>.0002f) xp[j*NU+i]=va(xp[j*NU+i],vm(dn,1-.0002f/pen)); } }
      for (int i=0;i<n;i++) v[i]=vm(vs(x[i],xp[i]),1/dt);
      for (int z=0;z<neb;z++) _Pragma("omp parallel for schedule(static)") for (int q=eb[z];q<eb[z+1];q++){ E *t=e+q; if (w[t->a]+w[t->b]==0) continue; V d=vm(vs(v[t->b],v[t->a]),P[EDAMP]*.5f); if (w[t->a]>0) v[t->a]=va(v[t->a],d); if (w[t->b]>0) v[t->b]=vs(v[t->b],d); }
    }
    fwrite(x,12,n,o);
    if (fr%60==59||fr==F-1){ double em=0,ea=0; R vmx=0; for (int q=0;q<nst;q++){ V d=vs(x[e[q].b],x[e[q].a]); double s=sqrt(vd(d,d))/e[q].l-1; if (s>em) em=s; ea+=s>0?s:0; } for (int i=0;i<n;i++){ R q=vd(v[i],v[i]); if (q>vmx) vmx=q; } printf("frame %d stretch max %.2f mean %.3f  speed %.2f m/s pairs %d\n",fr+1,em,ea/nst,sqrtf(vmx),npair); fflush(stdout); if (fr>=60 && (em>8 || !(em>-2))){ printf("TORN\n"); return 3; } }
  }
  fclose(o); return 0;
}
