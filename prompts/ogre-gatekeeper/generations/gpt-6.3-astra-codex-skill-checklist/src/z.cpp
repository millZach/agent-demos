#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
extern "C" void raster(int w,int h,int nf,float *P,int *F,float *D,int *B,float *U){
 fill(D,D+w*h,-1e6);
 if(B)fill(B,B+w*h,-1);
 for(int i=0;i<nf;i++){
  float *a=P+3*F[i*3],*b=P+3*F[i*3+1],*c=P+3*F[i*3+2];
  float x=b[0]-a[0],y=b[1]-a[1],dx=c[0]-a[0],dy=c[1]-a[1],d=x*dy-y*dx;
  if(abs(d)<.00001f)continue;
  float inv=1.f/d;
  int l=max(0,int(min({a[0],b[0],c[0]}))),r=min(w-1,int(max({a[0],b[0],c[0]})));
  int m=max(0,int(min({a[1],b[1],c[1]}))),n=min(h-1,int(max({a[1],b[1],c[1]})));
  for(int k=m;k<=n;k++)for(int j=l;j<=r;j++){
    float u=((j-a[0])*dy-(k-a[1])*dx)*inv,v=(-(j-a[0])*y+(k-a[1])*x)*inv;
    if(u<-.00001f||v<-.00001f||u+v>1.00001f)continue;
    float z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);
    int p=k*w+j;
    if(z>D[p]){
      D[p]=z;
      if(B){B[p]=i;U[2*p]=u;U[2*p+1]=v;}
    }
  }
 }
}
