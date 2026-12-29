#include <algorithm>
#include <cmath>
using namespace std;
extern "C" void render(int w,int h,int n,float* co,int *f,float* z,int* fid,float*bary){
 for(int q=0;q<n;++q){
  float *a=co+3*f[3*q],*b=co+3*f[3*q+1],*c=co+3*f[3*q+2];
  float bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1],det=bx*cy-by*cx;
  if(fabs(det)<1e-7)continue;
  float dx=cy/det,dy=-cx/det,ex=-by/det,ey=bx/det;
  int l=max(0,(int)ceilf(min(a[0],min(b[0],c[0])))),r=min(w-1,(int)floorf(max(a[0],max(b[0],c[0]))));
  int t=max(0,(int)ceilf(min(a[1],min(b[1],c[1])))),bt=min(h-1,(int)floorf(max(a[1],max(b[1],c[1]))));
  for(int y=t;y<=bt;++y)for(int x=l;x<=r;++x){
   float v=dx*(x-a[0])+dy*(y-a[1]),u=ex*(x-a[0])+ey*(y-a[1]);int i=y*w+x;
   if(v>=-1e-5&&u>=-1e-5&&v+u<=1.00001){
    float depth=a[2]+v*(b[2]-a[2])+u*(c[2]-a[2]);
    if(depth<z[i]){
     z[i]=depth;if(fid)fid[i]=q;
     if(bary){bary[3*i]=1-v-u;bary[3*i+1]=v;bary[3*i+2]=u;}
    }
   }
  }
 }
}
extern "C" void accum(int n, int w, float *z,float* loc, float* nor,float* rot,float* occ,float scale, float ratio){
#pragma omp parallel for schedule(static)
 for(int i=0;i<n;i++){
 float *p=loc+i*3,*g=nor+i*3;
 auto dot=[](float*a,float*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];};
 float dp=-dot(g,rot+6);if(dp<=0.05f)continue;
 float x=dot(p,rot)*scale+w*.5f,y=dot(p,rot+3)*scale+w*.5f;
 int kx=(int)(x+.5f),ky=(int)(y+.5f);if(kx<1||ky<1||kx>=w-1||ky>=w-1)continue;
 float a=dot(p,rot+6)-z[ky*w+kx];
 if(a*dp>.97f/scale){
  occ[i]+=dp*ratio/(1+a*.025f);
 }
 }
}
