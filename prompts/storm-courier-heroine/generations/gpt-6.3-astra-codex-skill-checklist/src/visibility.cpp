#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
extern "C" void visibility(float *vert,int *indices,int *Fid,int n,int *hits,int W,int H){
 vector<float>d(W*H,1e10f);vector<int> ids(W*H,-1);
 for(int i=0;i<n;++i,indices+=3){
  float *a=vert+3*indices[0],*b=vert+3*indices[1],*c=vert+3*indices[2];
  float ux=b[0]-a[0],uy=b[1]-a[1],vx=c[0]-a[0],vy=c[1]-a[1],area=ux*vy-uy*vx;
  if(area<1e-6)continue;
  int l=max(0,(int)ceilf(min({a[0],b[0],c[0]}))),r=min(W-1,(int)max({a[0],b[0],c[0]}));
  int t=max(0,(int)ceilf(min({a[1],b[1],c[1]}))),bot=min(H-1,(int)max({a[1],b[1],c[1]}));
  for(int y=t;y<=bot;y++)for(int x=l;x<=r;x++){
   float m=((x-a[0])*vy-(y-a[1])*vx)/area,p=((y-a[1])*ux-(x-a[0])*uy)/area,q=1-m-p;
   if(min({m,p,q})<-1e-5)continue;
   int k=y*W+x;
   float z=q*a[2]+m*b[2]+p*c[2];if(z>=d[k]) continue;
   d[k]=z;ids[k]=Fid[i];
  }
 }
 for(auto i:ids)if(i>=0)hits[i]++;
}
