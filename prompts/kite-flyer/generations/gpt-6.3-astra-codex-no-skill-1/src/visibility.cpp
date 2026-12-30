// Conservative visibility test for rigid groups. One thread, orthographic views over the sphere.
#include <vector>
#include <cmath>
#include <cstdio>
#include <algorithm>
using namespace std;
struct V{float x,y,z;};
struct Tri{int a,b,c;};
extern "C" void visibility(int N,int F,V *p,Tri *T,int views,int W,float radius,int* seen) {
 vector<V> q(N);vector<float> z(W*W);vector<int> idx(W*W);
 for(int k=0;k<views;k++){
   float cost=2*(k+.5)/views-1,sint=sqrt(1-cost*cost);
   float a=k*2.39996323,c=cos(a),s=sin(a);
   for(int i=0;i<N;i++) {
      float r=c*p[i].x+s*p[i].y;
      q[i]={(.5f+(-s*p[i].x+c*p[i].y)*(.494f/radius))*W,(.5f+(sint*p[i].z-r*cost)*(.494f/radius))*W,sint*r+cost*p[i].z};
   }
   fill(z.begin(),z.end(),-1.e20f);fill(idx.begin(),idx.end(),F);
   for(int j=0;j<F;j++){
      V a=q[T[j].a],b=q[T[j].b],c=q[T[j].c];
      float x1=b.x-a.x,y1=b.y-a.y,x2=c.x-a.x,y2=c.y-a.y;
      float det=x1*y2-x2*y1;
      if(det<=0.f)continue;
      int xl=max(0,int(ceil(min({a.x,b.x,c.x})))),xh=min(W-1,int(max({a.x,b.x,c.x})));
      int yl=max(0,int(ceil(min({a.y,b.y,c.y})))),yh=min(W-1,int(max({a.y,b.y,c.y})));
      float z1=(b.z-a.z)/det,z2=(c.z-a.z)/det;
      for(int y=yl;y<=yh;y++){
         int o=W*y;float u0=(y-a.y)*x2,v0=(y-a.y)*x1;
         for(int x=xl;x<=xh;x++){
            float u=(x-a.x)*y2-u0,v=v0-(x-a.x)*y1;
            if(u>=0 && v>=0 && u+v<=det){
               float d=a.z+u*z1+v*z2;
               if(d>z[o+x]){z[o+x]=d;idx[o+x]=j;}
            }
         }
      }
   }
   for(int j:idx)seen[j]=1;
 }
}
