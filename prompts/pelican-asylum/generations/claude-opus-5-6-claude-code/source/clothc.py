"""The cloth solver sew.py uses: extended position-based dynamics in many small steps, in C, one thread."""
SOURCE = r'''
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } V;
static inline V v3(float x, float y, float z){ V a = {x,y,z}; return a; }
static inline V add(V a, V b){ return v3(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline V sub(V a, V b){ return v3(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline V mul(V a, float k){ return v3(a.x*k, a.y*k, a.z*k); }
static inline float dot(V a, V b){ return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline V cross(V a, V b){ return v3(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); }
static inline float len(V a){ return sqrtf(dot(a,a)); }
static inline V xf(const float *m, V p){ return v3(m[0]*p.x+m[1]*p.y+m[2]*p.z+m[3], m[4]*p.x+m[5]*p.y+m[6]*p.z+m[7], m[8]*p.x+m[9]*p.y+m[10]*p.z+m[11]); }

typedef struct {
  int n; float *X, *Vel; const float *w, *mass, *pin; const float *area;
  int ne; const int *E; const float *EL, *EA;          /* distance constraints, compliance */
  int nb; const int *B; const float *BL, *BA;          /* bends (i, middle, k): size of the second difference */
  int nt; const int *T; const float *TL;               /* tethers (vertex, anchor) */
  int ntri; const int *Tri;
  int nf; const float *W, *Wi;                         /* body: bind to world and back, 12 per frame */
  int ncap; const float *Cap;                          /* 8 per capsule per frame: a, b, ra, rb (ra <= 0: not there) */
  const float *sdf; int gx, gy, gz; float ox, oy, oz, h, scale, gap;
  const float *wind;                                   /* per frame */
  const float *floorz;                                 /* per frame: height of the ground */
  float wall_x, wall_y0, wall_y1, wall_gap0, wall_gap1;
  int subs; float thick; float fric, floorfric; float smooth; float damp; float dt_frame; int nself; const float *Rest; int arm0, arm1; float armstep;
} Job;

static float sample(const Job *J, V p, V *g){
  float fx=(p.x-J->ox)/J->h, fy=(p.y-J->oy)/J->h, fz=(p.z-J->oz)/J->h;
  if(fx<0||fy<0||fz<0||fx>=J->gx-1||fy>=J->gy-1||fz>=J->gz-1) return 1e3f;
  int i=(int)fx,j=(int)fy,k=(int)fz; fx-=i; fy-=j; fz-=k;
  const float *s=J->sdf; int a=J->gy*J->gz, b=J->gz; int o=i*a+j*b+k;
  float c000=s[o],c001=s[o+1],c010=s[o+b],c011=s[o+b+1],c100=s[o+a],c101=s[o+a+1],c110=s[o+a+b],c111=s[o+a+b+1];
  float c00=c000+(c001-c000)*fz,c01=c010+(c011-c010)*fz,c10=c100+(c101-c100)*fz,c11=c110+(c111-c110)*fz;
  float c0=c00+(c01-c00)*fy,c1=c10+(c11-c10)*fy;
  g->x=(c1-c0);
  g->y=((c01-c00)*(1-fx)+(c11-c10)*fx);
  g->z=((c001-c000)*(1-fy)+(c011-c010)*fy)*(1-fx)+((c101-c100)*(1-fy)+(c111-c110)*fy)*fx;
  float l=len(*g); if(l>1e-9f) *g=mul(*g,1/l);
  return c0+(c1-c0)*fx;
}

/* push p to depth d along n (unit), and hold it back against a surface that moved by m this step */
static inline V contact(V x, V prev, V n, float d, V m, float mu){
  x = add(x, mul(n, d));
  V rel = sub(sub(x, prev), m);
  V tan = sub(rel, mul(n, dot(rel, n)));
  float l = len(tan);
  if(l > 1e-9f){ float k = mu*d/l; if(k>1) k=1; x = sub(x, mul(tan, k)); }
  return x;
}

int solve(Job *J, float *out){
  int n=J->n; V *x=(V*)J->X, *v=(V*)J->Vel; const V *pin=(const V*)J->pin; const V *rest=(const V*)J->Rest;
  V *prev=malloc(n*sizeof(V)), *nor=malloc(n*sizeof(V)), *tmp=malloc(n*sizeof(V)); float *deg=malloc(n*sizeof(float));
  int cap_pairs=n*24; int *pairs=malloc(cap_pairs*2*sizeof(int));
  float dt=J->dt_frame/J->subs, idt2=1/(dt*dt);
  int hs=1<<16; int *head=malloc(hs*sizeof(int)), *next=malloc(n*sizeof(int));
  memcpy(out, x, n*sizeof(V));
  for(int f=1; f<J->nf; f++){
    const float *W0=J->W+12*(f-1), *W1=J->W+12*f, *I0=J->Wi+12*(f-1), *I1=J->Wi+12*f;
    const float *C0=J->Cap+8*J->ncap*(f-1), *C1=J->Cap+8*J->ncap*f;
    float g0=J->floorz[f-1], g1=J->floorz[f];
    V wind=v3(J->wind[3*f],J->wind[3*f+1],J->wind[3*f+2]);
    /* which way each point faces */
    memset(nor,0,n*sizeof(V));
    for(int t=0;t<J->ntri;t++){ int a=J->Tri[3*t],b=J->Tri[3*t+1],c=J->Tri[3*t+2]; V q=cross(sub(x[b],x[a]),sub(x[c],x[a])); nor[a]=add(nor[a],q); nor[b]=add(nor[b],q); nor[c]=add(nor[c],q); }
    for(int i=0;i<n;i++){ float l=len(nor[i]); if(l>1e-12f) nor[i]=mul(nor[i],1/l); }
    /* points of cloth near other cloth */
    int np=0;
    if(J->nself){
      float cell=J->thick+0.014f, r2=cell*cell, skip=(1.55f*J->thick)*(1.55f*J->thick);
      memset(head,-1,hs*sizeof(int));
      #define KEY(a,b,c) ((unsigned)((a)*73856093)^(unsigned)((b)*19349663)^(unsigned)((c)*83492791))&(hs-1)
      for(int i=0;i<n;i++){ int a=(int)floorf(x[i].x/cell),b=(int)floorf(x[i].y/cell),c=(int)floorf(x[i].z/cell);
        for(int da=-1;da<=1;da++)for(int db=-1;db<=1;db++)for(int dc=-1;dc<=1;dc++){
          unsigned k=KEY(a+da,b+db,c+dc);
          for(int j=head[k];j>=0;j=next[j]){ V d=sub(x[i],x[j]); if(dot(d,d)<r2 && np<cap_pairs){ 
              V e=sub(rest[i],rest[j]); if(dot(e,e)>skip){ int dup=0; for(int q=np-1;q>=0&&pairs[2*q]==i;q--) if(pairs[2*q+1]==j){dup=1;break;} if(!dup){pairs[2*np]=i; pairs[2*np+1]=j; np++;} } } }
        }
        unsigned k=KEY(a,b,c); next[i]=head[k]; head[k]=i; }
    }
    for(int s=0;s<J->subs;s++){
      float u=(s+1)/(float)J->subs, up=s/(float)J->subs;
      float W[12],Wp[12],I[12]; for(int q=0;q<12;q++){ W[q]=W0[q]+(W1[q]-W0[q])*u; Wp[q]=W0[q]+(W1[q]-W0[q])*up; I[q]=I0[q]+(I1[q]-I0[q])*u; }
      float keep=expf(-J->damp*dt);
      for(int i=0;i<n;i++){
        prev[i]=x[i];
        if(J->w[i]<=0){ x[i]=xf(W,pin[i]); continue; }
        V q=v[i]; q.z-=9.81f*dt;
        float vn=dot(sub(wind,q),nor[i]);
        float c=0.62f*fabsf(vn)*J->area[i]*J->w[i]*dt; c=c/(1+c);
        q=add(q,mul(nor[i],c*vn));
        q=mul(q,keep);
        v[i]=q; x[i]=add(x[i],mul(q,dt));
      }
      int back=s&1;
      for(int q=0;q<J->ne;q++){ int e=back?J->ne-1-q:q; int a=J->E[2*e],b=J->E[2*e+1]; float wa=J->w[a],wb=J->w[b],ws=wa+wb; if(ws<=0) continue;
        V d=sub(x[a],x[b]); float l=len(d); if(l<1e-9f) continue; float k=-(l-J->EL[e])/((ws+J->EA[e]*idt2)*l); x[a]=add(x[a],mul(d,wa*k)); x[b]=sub(x[b],mul(d,wb*k)); }
      for(int q=0;q<J->nb;q++){ int e=back?J->nb-1-q:q; int a=J->B[3*e],m=J->B[3*e+1],b=J->B[3*e+2]; float wa=J->w[a],wm=J->w[m],wb=J->w[b],ws=wa+wb+4*wm; if(ws<=0) continue;
        V d=sub(add(x[a],x[b]),mul(x[m],2)); float l=len(d); if(l<1e-9f) continue; float k=-(l-J->BL[e])/((ws+J->BA[e]*idt2)*l); if(l<J->BL[e]) continue;
        x[a]=add(x[a],mul(d,wa*k)); x[b]=add(x[b],mul(d,wb*k)); x[m]=sub(x[m],mul(d,2*wm*k)); }
      for(int e=0;e<J->nt;e++){ int a=J->T[2*e],b=J->T[2*e+1]; if(J->w[a]<=0) continue; V d=sub(x[a],x[b]); float l=len(d); if(l>J->TL[e]) x[a]=add(x[b],mul(d,J->TL[e]/l)); }
      for(int e=0;e<np;e++){ int a=pairs[2*e],b=pairs[2*e+1]; V d=sub(x[a],x[b]); float l2=dot(d,d); if(l2>=J->thick*J->thick||l2<1e-14f) continue; float ws=J->w[a]+J->w[b]; if(ws<=0) continue;
        float l=sqrtf(l2); float k=0.6f*(J->thick-l)/(ws*l); x[a]=add(x[a],mul(d,J->w[a]*k)); x[b]=sub(x[b],mul(d,J->w[b]*k));
        V r=mul(sub(sub(x[a],prev[a]),sub(x[b],prev[b])),0.10f/ws); x[a]=sub(x[a],mul(r,J->w[a])); x[b]=add(x[b],mul(r,J->w[b])); }
      for(int c=0;c<J->ncap;c++){
        const float *p=C0+8*c,*q=C1+8*c; if(p[6]<=0||q[6]<=0) continue;
        V a=v3(p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u,p[2]+(q[2]-p[2])*u), b=v3(p[3]+(q[3]-p[3])*u,p[4]+(q[4]-p[4])*u,p[5]+(q[5]-p[5])*u);
        V ma=mul(v3(q[0]-p[0],q[1]-p[1],q[2]-p[2]),1.0f/J->subs), mb=mul(v3(q[3]-p[3],q[4]-p[4],q[5]-p[5]),1.0f/J->subs);
        float ra=p[6]+(q[6]-p[6])*u+J->gap, rb=p[7]+(q[7]-p[7])*u+J->gap, rm=ra>rb?ra:rb; V ab=sub(b,a); float l2=dot(ab,ab)+1e-12f;
        V lo=v3(fminf(a.x,b.x)-rm,fminf(a.y,b.y)-rm,fminf(a.z,b.z)-rm), hi=v3(fmaxf(a.x,b.x)+rm,fmaxf(a.y,b.y)+rm,fmaxf(a.z,b.z)+rm);
        for(int i=0;i<n;i++){ V y=x[i]; if(y.x<lo.x||y.x>hi.x||y.y<lo.y||y.y>hi.y||y.z<lo.z||y.z>hi.z||J->w[i]<=0) continue;
          float k=dot(sub(y,a),ab)/l2; k=k<0?0:(k>1?1:k); V d=sub(y,add(a,mul(ab,k))); float l=len(d), r=ra+(rb-ra)*k; if(l>=r||l<1e-7f) continue;
          V m=add(mul(ma,1-k),mul(mb,k));
          if(c>=J->arm0&&c<J->arm1){      /* a wing through the slit: each part of the cape goes round it on the side it hangs on */
            V home=sub(xf(W,pin[i]),add(a,mul(ab,k))); home=sub(home,mul(ab,dot(home,ab)/l2)); float hl=len(home);
            V to=mul(d,0.35f/l); if(hl>1e-6f) to=add(to,mul(home,1/hl)); float tl=len(to); if(tl<1e-6f) continue; to=mul(to,1/tl);
            float dn=dot(d,to), s2=dn*dn+r*r-l*l; float push=-dn+sqrtf(s2>0?s2:0); if(push>J->armstep) push=J->armstep;
            x[i]=contact(y,prev[i],to,push,m,0.08f);
          } else x[i]=contact(y,prev[i],mul(d,1/l),r-l,m,J->fric); }
      }
      for(int i=0;i<n;i++){ if(J->w[i]<=0) continue;
        V g; V b=xf(I,x[i]); float d=sample(J,b,&g)*J->scale;
        if(d<J->gap){ V r=v3(W[0]*g.x+W[1]*g.y+W[2]*g.z,W[4]*g.x+W[5]*g.y+W[6]*g.z,W[8]*g.x+W[9]*g.y+W[10]*g.z); float l=len(r); if(l>1e-9f){ V m=sub(xf(W,b),xf(Wp,b)); x[i]=contact(x[i],prev[i],mul(r,1/l),J->gap-d,m,J->fric); } }
        float z=g0+(g1-g0)*u+0.004f; if(x[i].z<z) x[i]=contact(x[i],prev[i],v3(0,0,1),z-x[i].z,v3(0,0,0),J->floorfric);
        if(x[i].y>J->wall_y0&&x[i].y<J->wall_y1){ float w=J->wall_x; if(x[i].x<-w&&x[i].x>-w-0.10f) x[i]=contact(x[i],prev[i],v3(1,0,0),-w-x[i].x,v3(0,0,0),0.3f); else if(x[i].x>w&&x[i].x<w+0.10f&&!(x[i].y>J->wall_gap0&&x[i].y<J->wall_gap1)) x[i]=contact(x[i],prev[i],v3(-1,0,0),x[i].x-w,v3(0,0,0),0.3f); }
      }
      for(int i=0;i<n;i++){ v[i]=mul(sub(x[i],prev[i]),1/dt); float l=len(v[i]); if(l>9.0f) v[i]=mul(v[i],9.0f/l); }
      /* the cloth's own stiffness to being shaken: neighbours drag each other along */
      if((s&3)==3){
        memset(tmp,0,n*sizeof(V)); memset(deg,0,n*sizeof(float));
        for(int e=0;e<J->ne;e++){ if(J->EA[e]>0) continue; int a=J->E[2*e],b=J->E[2*e+1]; tmp[a]=add(tmp[a],v[b]); tmp[b]=add(tmp[b],v[a]); deg[a]++; deg[b]++; }
        for(int i=0;i<n;i++) if(J->w[i]>0&&deg[i]>0) v[i]=add(mul(v[i],1-J->smooth),mul(tmp[i],J->smooth/deg[i]));
      }
    }
    memcpy(out+3L*n*f, x, n*sizeof(V));
  }
  free(prev);free(nor);free(tmp);free(deg);free(pairs);free(head);free(next);
  return 0;
}
'''
