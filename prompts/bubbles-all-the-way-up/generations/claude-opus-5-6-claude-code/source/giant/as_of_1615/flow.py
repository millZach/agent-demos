"""The programs for the card: carrying the weather along, new storms, storms that are held in their place. Used by sim.py (whole globe) and near.py (close-ups)."""
SRC = r"""
#define TAPS 6
__device__ __forceinline__ int wx(int i, int n){ return i & (n - 1); }
__device__ __forceinline__ int wy(int j, int n){ if (j < 0) j += n; else if (j >= n) j -= n; return j; }
__device__ __forceinline__ void w6(float t, float* w){ float a=t+2, b=t+1, d=t-1, e=t-2, f=t-3; w[0]=-b*t*d*e*f/120; w[1]=a*t*d*e*f/24; w[2]=-a*b*d*e*f/12; w[3]=a*b*t*e*f/12; w[4]=-a*b*t*d*f/24; w[5]=a*b*t*d*e/120; }
__device__ __forceinline__ float bil(const float* a, float X, float Y, int nx, int ny){ int i=(int)floorf(X), j=(int)floorf(Y); float f=X-i, g=Y-j; int i0=wx(i,nx), i1=wx(i+1,nx); const float *r=a+(size_t)wy(j,ny)*nx, *s=a+(size_t)wy(j+1,ny)*nx; return (r[i0]*(1-f)+r[i1]*f)*(1-g)+(s[i0]*(1-f)+s[i1]*f)*g; }
__device__ __forceinline__ float lin(const float* a, float Y, int n){ int j=(int)floorf(Y); float g=Y-j; if(j<0) return a[0]+(a[1]-a[0])*Y; if(j>=n-1) return a[n-1]+(a[n-1]-a[n-2])*(Y-(n-1)); return a[j]*(1-g)+a[j+1]*g; }
__device__ __forceinline__ float st(float x, float a, float b){ float u=(x-a)/(b-a); u=u<0?0:u>1?1:u; return u*u*(3-2*u); }
extern "C" __global__ void carry(const float* q, const float* T, const float* u, const float* v, const float* U, const float* Q, const float* C0, const float* H0, const float* noise, const float* K, const float* P, float* qo, float* To, int nx, int ny, int cx, int cy, int ox, int oy, float c){
  int i=blockIdx.x*blockDim.x+threadIdx.x, j=blockIdx.y*blockDim.y+threadIdx.y; if(i>=nx||j>=ny) return; size_t k=(size_t)j*nx+i, N=(size_t)nx*ny;
  float a=u[k]+U[j], b=v[k], xm=i-.5f*c*a, ym=j-.5f*c*b; a=bil(u,xm,ym,nx,ny)+lin(U,ym,ny); b=bil(v,xm,ym,nx,ny); float X=i-c*a, Y=j-c*b; if(P[2]>0){ float ex=i-P[0], ey=j-P[1], e=sqrtf(ex*ex/(P[2]*P[2])+ey*ey/(P[3]*P[3])); if(e<1.1f){ float w=P[4]*(1-st(e,.90f,1.08f)); X+=ex*w; Y+=ey*w; } } int i0=(int)floorf(X), j0=(int)floorf(Y); float px[TAPS], py[TAPS]; w6(X-i0,px); w6(Y-j0,py);
  int ix[TAPS]; for(int m=0;m<TAPS;m++) ix[m]=wx(i0-2+m,nx); float s[5]={0,0,0,0,0};
  for(int n=0;n<TAPS;n++){ size_t r=(size_t)wy(j0-2+n,ny)*nx; float p[5]={0,0,0,0,0}; for(int m=0;m<TAPS;m++){ size_t h=r+ix[m]; p[0]+=px[m]*q[h]; for(int l=0;l<4;l++) p[l+1]+=px[m]*T[l*N+h]; } for(int l=0;l<5;l++) s[l]+=py[n]*p[l]; }
  qo[k]=(s[0]+lin(Q,Y,ny)-Q[j])*K[0];
  float g=bil(C0,(i+.5f)*cx/nx-.5f,(j+.5f)*cy/ny-.5f,cx,cy), z=noise[(size_t)((j+oy)%ny)*nx+((i+ox)&(nx-1))];
  To[k]=s[1]+(g-s[1])*K[1]; To[N+k]=s[2]*K[2]; To[2*N+k]=s[3]*K[3]+K[4]*z; g=bil(H0,(i+.5f)*cx/nx-.5f,(j+.5f)*cy/ny-.5f,cx,cy); To[3*N+k]=s[4]+(g-s[4])*K[5];
}
// storms: x, y, radius (pixels), how long along x, strength, white, brown, hue
extern "C" __global__ void splat(const float* S, int n, float* q, float* T, int nx, int ny, int R, int wrap){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; int w=2*R+1; long per=(long)w*w; if(id>=n*per) return; const float* p=S+(id/per)*8; int r=id%per, i=(int)floorf(p[0])+r%w-R, j=(int)floorf(p[1])+r/w-R; if(j<0||j>=ny||(!wrap&&(i<0||i>=nx))) return;
  float a=(i-p[0])/(p[2]*p[3]), b=(j-p[1])/p[2], d=a*a+b*b; if(d>9.f) return; float e=expf(-d); size_t k=(size_t)j*nx+wx(i,nx), N=(size_t)nx*ny; atomicAdd(q+k, p[4]*e*(1.f-.45f*d)); atomicAdd(T+N+k, p[5]*e); atomicAdd(T+k, p[6]*e); atomicAdd(T+3*N+k, p[7]*e);
}
// storms that are held in their place: x, y, half width, half height (pixels), turning, pull on the wind, pull on the colours, kind
extern "C" __global__ void hold(const float* H, int n, float* q, float* T, int nx, int ny, int R, int wrap, float dt){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; int w=2*R+1; long per=(long)w*w; if(id>=n*per) return; const float* p=H+(id/per)*8; int r=id%per, i=(int)floorf(p[0])+r%w-R, j=(int)floorf(p[1])+r/w-R; if(j<0||j>=ny||(!wrap&&(i<0||i>=nx))) return;
  float a=(i-p[0])/p[2], b=(j-p[1])/p[3], d=sqrtf(a*a+b*b); if(d>1.7f) return; size_t k=(size_t)j*nx+wx(i,nx), N=(size_t)nx*ny; int kind=(int)p[7]; float Q=p[4], kq=p[5], kc=p[6];
  if(kind==0){ // the great storm: cloud arms that wind inward and down round a clear blue eye, outside a cream collar
    float x0=a, y0=b, d0=d, g=1-st(d0,.15f,1.f); a=x0-.13f*g; b=y0+.10f*g; d=sqrtf(a*a+b*b)+1e-6f; float f=atan2f(b,a), t=Q*(.50f*(1-st(d0,.84f,1.04f))+.60f*fmaxf(1-d0*d0,0.f)+.35f*expf(-d*d/.10f)); q[k]+=(t-q[k])*kq*(1-st(d0,.95f,1.25f));
    float edge=.355f+.034f*cosf(2*f+.9f)+.022f*cosf(3*f+2.1f)+.012f*cosf(5*f+.4f), eye=1-st(d,edge-.035f,edge+.035f), ph=f-(3.41f/CIN)*(powf(fmaxf(d,.2f),-.85f)-1)+.12f*sinf(3*f+9*d); const float A_[4]={.30f,2.30f,4.55f,6.5831853f}, G_[3]={1.f,.62f,.85f}, R_[4]={2.05f,4.32f,6.30f,3.3f}, V_[4]={.10f,.07f,.09f,.05f};
    ph-=6.2831853f*floorf((ph-A_[0])/6.2831853f); int m=ph<A_[1]?0:ph<A_[2]?1:2; float u=(ph-A_[m])/(A_[m+1]-A_[m]), top=st(u,0.f,.09f)*(1-.80f*powf(st(u,.05f,1.10f),.8f)), rust=0; top=1-(1-top)*G_[m]; // every arm: a steep edge, then it slopes down to the foot of the next one
    for(int l=0;l<4;l++){ float z=remainderf(ph-R_[l],6.2831853f); rust+=expf(-z*z/(V_[l]*V_[l])); }
    float deep=1-st(d,.36f,.95f), in=1-st(d0,.88f,1.03f), low=(1-top)*in; rust*=in*st(d,.38f,.50f)*(1-.5f*top); float br=.03f+.04f*deep*in+(.52f+.12f*deep)*low+.55f*rust, hu=.08f-.10f*deep*in-(.60f+.35f*deep)*low+1.35f*rust; br+=(1.f-br)*eye; hu+=(-2.f-(1-st(d,0.f,edge*.95f))-hu)*eye;
    float w=1-st(d0,1.10f,1.32f), kk=kc; kk+=(1-expf(-dt/.10f)-kk)*eye; kk+=(1-expf(-dt/.28f)-kk)*st(d0,.92f,1.04f); kk*=w; T[k]+=(br-T[k])*kk; T[3*N+k]+=(hu-T[3*N+k])*kk; T[N+k]-=T[N+k]*(eye*.3f+(1-eye)*(1-expf(-dt/.22f))*w*(1-.6f*top*in));
  } else if(kind==1){ // white ovals, every one a little different
    float v=(p[7]-1)*10, f=atan2f(b,a), e=d*(1+.05f*cosf(2*f+v)+.035f*cosf(3*f+2*v)); q[k]+=(Q*(1-st(d,.65f,1.05f))-q[k])*kq*(1-st(d,1.f,1.4f)); float rim=st(e,.72f,.90f)*(1-st(e,1.02f,1.28f)); T[k]+=((.10f+.30f*fmaxf(sinf(v*1.7f),0.f)*expf(-e*e/.05f))*(1-st(e,.72f,.9f))+.66f*rim+.42f*st(e,1.02f,1.28f)-T[k])*kc*(1-st(d,1.1f,1.5f)); T[N+k]+=((1-st(e,.60f,.92f))*(.74f+.26f*cosf(2*f+6*d+v))-T[N+k])*kc*(1-st(d,1.f,1.25f));
  } else if(kind==2){ T[3*N+k]+=(-1.f-T[3*N+k])*kc*expf(-2.2f*d*d*d); T[k]+=(.62f-T[k])*kc*.7f*expf(-2.2f*d*d*d); } // a slit through which one sees the blue depth
  else if(kind==4){ float f=atan2f(b,a), z=.5f+.5f*cosf(2*f-7.f*logf(d+.05f)*(Q>0?-1:1)); q[k]+=(Q*(1-st(d,.5f,1.15f))-q[k])*kq*(1-st(d,1.f,1.6f)); T[k]+=(.50f+.28f*z-T[k])*kc*(1-st(d,.6f,1.2f)); T[3*N+k]+=(-.75f+.4f*z-T[3*N+k])*kc*(1-st(d,.6f,1.2f)); } // whirl at a pole
  else { q[k]+=(Q*expf(-d*d*1.6f)-q[k])*kq*(1-st(d,.9f,1.5f)); } // only wind
}
"""
