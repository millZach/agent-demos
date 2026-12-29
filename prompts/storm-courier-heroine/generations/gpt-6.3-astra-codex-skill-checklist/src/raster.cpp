#include <cmath>
#include <algorithm>
using namespace std;
extern "C" void raster(float *vert, int *indices, float *uvw,int n, unsigned char *texture,int tw,int th,unsigned char *out,float *depth,int W,int H){
for(int i=0;i<n;i++,indices+=3,uvw+=6){
 float *a=vert+3*indices[0], *b=vert+3*indices[1],*c=vert+3*indices[2];
 float ux=b[0]-a[0], uy=b[1]-a[1], vx=c[0]-a[0], vy=c[1]-a[1], area=ux*vy-uy*vx;
 if(area<1e-6)continue;
 int l=max(0,(int)ceilf(min({a[0],b[0],c[0]}))),r=min(W-1,(int)max({a[0],b[0],c[0]}));
 int t=max(0,(int)ceilf(min({a[1],b[1],c[1]}))),d=min(H-1,(int)max({a[1],b[1],c[1]}));
 for(int y=t;y<=d;y++)for(int x=l;x<=r;x++){
  float m=((x-a[0])*vy-(y-a[1])*vx)/area,p=((y-a[1])*ux-(x-a[0])*uy)/area,q=1-m-p;
  if(min({m,p,q})<-1e-5)continue;
  int k=y*W+x;
  float z=q*a[2]+m*b[2]+p*c[2];if(z>=depth[k]) continue;
  depth[k]=z;
  int tx=clamp(int((uvw[0]*q+uvw[2]*m+uvw[4]*p)*tw),0,tw-1),
  ty=clamp(int((uvw[1]*q+uvw[3]*m+uvw[5]*p)*th),0,th-1);
  auto rgb=texture+3*(ty*tw+tx);for(int j=0;j<3;j++)out[3*k+j]=rgb[j];
 }
}
}
