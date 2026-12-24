// cloth.c - small-step XPBD cloth: one thread, one piece of film. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f; typedef double d;
static inline void cr(const f*a,const f*b,const f*c,const f*e,d u,d*o){ // catmull-rom
  d u2=u*u,u3=u2*u; d w0=-.5*u3+u2-.5*u,w1=1.5*u3-2.5*u2+1,w2=-1.5*u3+2*u2+.5*u,w3=.5*u3-.5*u2;
  for(int k=0;k<3;k++)o[k]=w0*a[k]+w1*b[k]+w2*c[k]+w3*e[k]; }
// T targets F*n*3, pin n (1 = fixed), ks spring to target, D tether, grp bit of the cloth, off extra distance
// con: m pairs, rest, comp; caps: A,B F*nc*3, ra, rb, cm mask; quads for normals; layer: ln robe points li over grid lr x lc starting at l0, gap lg
void run(int F,int n,const f*T,const f*pin,const f*ks,const f*D,const int*grp,const f*off,
  int m,const int*con,const f*rest,const f*comp,int nc,const f*A,const f*B,const f*ra,const f*rb,const int*cm,const f*CW,const f*out,
  int nq,const int*Q,int no,const int*ord,const f*omin,int lcap,int ln,const int*li,int l0,int lr,int lc,int*lg0,const f*lgap,
  const f*floorz,const f*wind,const f*par,int S,int hold,f*X){
  d dt=1./24/S; d g=par[0],cd=par[1],damp=par[2],fric=par[3],vmax=par[4],kv=par[5];
  d*x=malloc(24*n),*p=malloc(24*n),*v=calloc(3*n,8),*N=calloc(3*n,8),*t=malloc(24*n),*to=malloc(24*n),*a=malloc(24*nc),*b=malloc(24*nc),*a0=malloc(24*nc),*b0=malloc(24*nc);
  int*lg=malloc(4*ln+4); memcpy(lg,lg0,4*ln);
  for(int i=0;i<3*n;i++)x[i]=T[i];
  for(int i=0;i<3*n;i++)to[i]=T[i];
  for(int i=0;i<3*nc;i++)a0[i]=A[i],b0[i]=B[i];
  long step=0;
  for(int fr=-hold;fr<F;fr++){
    int f1=fr<0?0:fr-1,f2=fr<0?0:fr; if(f1<0)f1=0; int f0=f1>0?f1-1:0,f3=f2<F-1?f2+1:F-1; if(fr<=0)f0=f3=0;
    int n3=n*3;
    for(int s=0;s<S;s++,step++){
      d u=(s+1.)/S;
      #define P4(M,i,w) &M[(size_t)f0*w+3*(i)],&M[(size_t)f1*w+3*(i)],&M[(size_t)f2*w+3*(i)],&M[(size_t)f3*w+3*(i)],u
      for(int i=0;i<n;i++)cr(P4(T,i,n3),t+3*i);
      for(int i=0;i<nc;i++){cr(P4(A,i,nc*3),a+3*i);cr(P4(B,i,nc*3),b+3*i);}
      d fl=floorz[f1]*(1-u)+floorz[f2]*u;
      const f*w1=wind+3*f1,*w2=wind+3*f2; d wd[3]; for(int k=0;k<3;k++)wd[k]=w1[k]*(1-u)+w2[k]*u;
      if(step%3==0){ // normals
        memset(N,0,24*n);
        for(int q=0;q<nq;q++){const int*e=Q+4*q; d*c0=x+3*e[0],*c1=x+3*e[1],*c2=x+3*e[2],*c3=x+3*e[3];
          d ux=c2[0]-c0[0],uy=c2[1]-c0[1],uz=c2[2]-c0[2],vx=c3[0]-c1[0],vy=c3[1]-c1[1],vz=c3[2]-c1[2];
          d nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;
          for(int k=0;k<4;k++){d*o=N+3*e[k];o[0]+=nx;o[1]+=ny;o[2]+=nz;}}
        for(int i=0;i<n;i++){d*o=N+3*i,l=1/(sqrt(o[0]*o[0]+o[1]*o[1]+o[2]*o[2])+1e-12);o[0]*=l;o[1]*=l;o[2]*=l;}
      }
      d dm=exp(-damp*dt);
      for(int i=0;i<n;i++){ d*xi=x+3*i,*vi=v+3*i,*pi=p+3*i,*ti=t+3*i,*ni=N+3*i;
        { d*ui=to+3*i,m0=ti[0]-ui[0],m1=ti[1]-ui[1],m2=ti[2]-ui[2],w=(sqrt(m0*m0+m1*m1+m2*m2)/dt-3)/8; // a limb that whips takes its cloth along in shape
          if(w>0&&pin[i]<.999){ w=w>1?1:w; w=.85*w*w*(3-2*w); xi[0]+=w*m0;xi[1]+=w*m1;xi[2]+=w*m2; } ui[0]=ti[0];ui[1]=ti[1];ui[2]=ti[2]; }
        pi[0]=xi[0];pi[1]=xi[1];pi[2]=xi[2];
        if(pin[i]>=.999){xi[0]=ti[0];xi[1]=ti[1];xi[2]=ti[2];continue;}
        vi[2]-=g*dt; for(int k=0;k<3;k++)vi[k]+=dt*ks[i]*(ti[k]-xi[k]);
        d rn=0; for(int k=0;k<3;k++)rn+=(vi[k]-wd[k])*ni[k];
        d q=cd*dt*(1+.5*fabs(rn)); q=q/(1+q)*rn; for(int k=0;k<3;k++)vi[k]=(vi[k]-q*ni[k])*dm;
        d l=sqrt(vi[0]*vi[0]+vi[1]*vi[1]+vi[2]*vi[2]); d c=l>vmax?vmax/l:1;
        for(int k=0;k<3;k++){vi[k]*=c;xi[k]+=vi[k]*dt;}
      }
      d id=1/(dt*dt);
      for(int h=0;h<m;h++){ int c=(step&1)?m-1-h:h; int i=con[2*c],j=con[2*c+1]; d wi=pin[i]>=.999?0:1,wj=pin[j]>=.999?0:1; if(wi+wj==0)continue;
        d*xi=x+3*i,*xj=x+3*j; d e0=xi[0]-xj[0],e1=xi[1]-xj[1],e2=xi[2]-xj[2]; d l=sqrt(e0*e0+e1*e1+e2*e2)+1e-9;
        d k=(l-rest[c])/(l*(wi+wj+comp[c]*id)); e0*=k;e1*=k;e2*=k;
        xi[0]-=wi*e0;xi[1]-=wi*e1;xi[2]-=wi*e2;xj[0]+=wj*e0;xj[1]+=wj*e1;xj[2]+=wj*e2; }
      for(int i=0;i<n;i++){ if(pin[i]>=.999)continue; d*xi=x+3*i,*ti=t+3*i; d w=pin[i];
        if(w>0){ d k=1-exp(-dt*300*w*w/(1.001-w)); for(int q=0;q<3;q++)xi[q]+=k*(ti[q]-xi[q]); }
        d e0=xi[0]-ti[0],e1=xi[1]-ti[1],e2=xi[2]-ti[2],l=sqrt(e0*e0+e1*e1+e2*e2),L=D[i];
        if(l>L){ d k=(L+(l-L)*exp(-dt*60))/l; if(l>1.6*L)k=1.6*L/l; xi[0]=ti[0]+e0*k;xi[1]=ti[1]+e1*k;xi[2]=ti[2]+e2*k; }
      }
      // threads keep their order round the body: a pleat cannot cross itself
      for(int h=0;h<no;h++){ const int*o=ord+4*h; int i=o[0],j=o[1]; d*ta=t+3*o[2],*tb=t+3*o[3],*xi=x+3*i,*xj=x+3*j;
        d q0=tb[0]-ta[0],q1=tb[1]-ta[1],q2=tb[2]-ta[2],l=1/(sqrt(q0*q0+q1*q1+q2*q2)+1e-9); q0*=l;q1*=l;q2*=l;
        d e=(xj[0]-xi[0])*q0+(xj[1]-xi[1])*q1+(xj[2]-xi[2])*q2; if(e>=omin[h])continue;
        d wi=pin[i]>=.999?0:1,wj=pin[j]>=.999?0:1; if(wi+wj==0)continue; d k=.5*(omin[h]-e)/(wi+wj);
        d*pi=p+3*i,*pj=p+3*j; q0*=k;q1*=k;q2*=k; xi[0]-=wi*q0;xi[1]-=wi*q1;xi[2]-=wi*q2; xj[0]+=wj*q0;xj[1]+=wj*q1;xj[2]+=wj*q2; q0*=.8;q1*=.8;q2*=.8; pi[0]-=wi*q0;pi[1]-=wi*q1;pi[2]-=wi*q2; pj[0]+=wj*q0;pj[1]+=wj*q1;pj[2]+=wj*q2; }
      // robe outside the under-robe
      if(step%2==0)for(int h=0;h<ln;h++){ int i=li[h]; if(pin[i]>=.999)continue; d*xi=x+3*i; int r=lg[h]/lc,c=lg[h]%lc,br=r,bc=c; d bd=1e9;
        for(int dr=-1;dr<=1;dr++)for(int q=-1;q<=1;q++){int rr=r+dr,cc=(c+q+lc)%lc; if(rr<0||rr>=lr)continue; { int r0=lg0[h]/lc,c0=lg0[h]%lc,dc=abs(cc-c0); if(dc>lc/2)dc=lc-dc; if(abs(rr-r0)>lcap||dc>lcap)continue; } d*y=x+3*(l0+rr*lc+cc); d e=(xi[0]-y[0])*(xi[0]-y[0])+(xi[1]-y[1])*(xi[1]-y[1])+(xi[2]-y[2])*(xi[2]-y[2]); if(e<bd){bd=e;br=rr;bc=cc;}}
        lg[h]=br*lc+bc; int j=l0+lg[h]; d*y=x+3*j,*ny=N+3*j; d e=(xi[0]-y[0])*ny[0]+(xi[1]-y[1])*ny[1]+(xi[2]-y[2])*ny[2];
        if(e<lgap[h]&&(e>0||bd<.09)){ d k=(lgap[h]-e)*.35; if(k>.006)k=.006; for(int q=0;q<3;q++){xi[q]+=k*ny[q];p[3*i+q]+=.8*k*ny[q];} } }
      for(int i=0;i<n;i++){ if(pin[i]>=.999)continue; d*xi=x+3*i,*pi=p+3*i;
        for(int c=0;c<nc;c++){ if(!(cm[c]&grp[i]))continue; d*ca=a+3*c,*cb=b+3*c; d ux=cb[0]-ca[0],uy=cb[1]-ca[1],uz=cb[2]-ca[2],qx=xi[0]-ca[0],qy=xi[1]-ca[1],qz=xi[2]-ca[2];
          d h=(ux*qx+uy*qy+uz*qz)/(ux*ux+uy*uy+uz*uz+1e-12); h=h<0?0:h>1?1:h; d r=ra[c]+(rb[c]-ra[c])*h+off[i];
          d ex=qx-h*ux,ey=qy-h*uy,ez=qz-h*uz,l2=ex*ex+ey*ey+ez*ez; if(l2>=r*r)continue; d l=sqrt(l2)+1e-9,dep=r-l; if(dep>.02)dep=.02;
          const f*M=CW+((size_t)f2*nc+c)*9,*gr=out+3*((size_t)i*nc+c); d gx=M[0]*gr[0]+M[1]*gr[1]+M[2]*gr[2],gy=M[3]*gr[0]+M[4]*gr[1]+M[5]*gr[2],gz=M[6]*gr[0]+M[7]*gr[1]+M[8]*gr[2];
          d gl=sqrt(gx*gx+gy*gy+gz*gz)+1e-9; ex/=l;ey/=l;ez/=l; gx/=gl;gy/=gl;gz/=gl; d ag=ex*gx+ey*gy+ez*gz;
          if(ag<.5){ d m_=(.5-ag)*.8; ex+=m_*gx;ey+=m_*gy;ez+=m_*gz; d q=1/(sqrt(ex*ex+ey*ey+ez*ez)+1e-6); ex*=q;ey*=q;ez*=q; }
          xi[0]+=dep*ex;xi[1]+=dep*ey;xi[2]+=dep*ez; { d w_=.5*dep; p[3*i]+=w_*ex;p[3*i+1]+=w_*ey;p[3*i+2]+=w_*ez; }
          // rub along the body
          d*A0=a0+3*c,*B0=b0+3*c; for(int q=0;q<3;q++){ d mv=(ca[q]-A0[q])*(1-h)+(cb[q]-B0[q])*h; xi[q]-=fric*((xi[q]-pi[q])-mv)*(1-0); } }
        if(xi[2]<fl){xi[2]=fl;xi[0]-=.3*(xi[0]-pi[0]);xi[1]-=.3*(xi[1]-pi[1]);}
        }
      for(int i=0;i<3*n;i++)v[i]=(x[i]-p[i])/dt;
      { d c=1-exp(-kv*dt); c*=.5; for(int h=0;h<m;h++){ if(comp[h]>1e-4)continue; int i=con[2*h],j=con[2*h+1]; if(pin[i]>=.999||pin[j]>=.999)continue;
          for(int q=0;q<3;q++){d e=c*(v[3*j+q]-v[3*i+q]); v[3*i+q]+=e; v[3*j+q]-=e;} } }   // neighbours move together: no fine tremble
      memcpy(a0,a,24*nc);memcpy(b0,b,24*nc);
    }
    if(fr>=0)for(int i=0;i<3*n;i++)X[(size_t)fr*3*n+i]=x[i];
  }
  free(x);free(p);free(v);free(N);free(t);free(to);free(a);free(b);free(a0);free(b0);free(lg);
}
