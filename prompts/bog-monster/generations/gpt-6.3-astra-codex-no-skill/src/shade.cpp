#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdio>
using namespace std;
struct vec {float x,y,z;
vec operator -(const vec &v)const{return {x-v.x,y-v.y,z-v.z};}
float dot(const vec &v)const{return x*v.x+y*v.y+z*v.z;}
};
const int W=1536;
extern "C" void shade(int n,vec* p,int m,int* tri,int N,vec* ps,vec* ns,float* result){
vector<vec>q(n);vector<float>depth(W*W);
const int D=56;
for(int k=0;k<D;k++){
 float phi=k*2.39996323,z=(2.f*k+1)/D-1,rad=sqrtf(1-z*z),a=cosf(phi),b=sinf(phi);
 vec u={-b,a,0},v={-z*a,-z*b,rad},d={rad*a,rad*b,z};
 vec center={0,746,362};
 auto proj=[=](vec t)->vec{t=t-center;return {t.dot(u)*1.5f+W/2,t.dot(v)*1.5f+W/2,t.dot(d)};};
 fill(depth.begin(),depth.end(),-2000.f);
 for(int i=0;i<n;i++)q[i]=proj(p[i]);
 for(int f=0;f<m;f++){
 vec A=q[tri[f*3]],B=q[tri[f*3+1]],C=q[tri[f*3+2]];
 int x0=max(0,(int)ceilf(min({A.x,B.x,C.x}))),x1=min(W-1,(int)max({A.x,B.x,C.x})),y0=max(0,(int)ceilf(min({A.y,B.y,C.y}))),y1=min(W-1,(int)max({A.y,B.y,C.y}));
 vec U=B-A,V=C-A;
 float den=U.x*V.y-U.y*V.x;
 if(fabsf(den)<1.e-6f)continue;
 float dx=V.y/den,dy=-V.x/den,ex=-U.y/den,ey=U.x/den;
 for(int y=y0;y<=y1;y++){
 float s=(x0-A.x)*dx+(y-A.y)*dy,t=(x0-A.x)*ex+(y-A.y)*ey;
 for(int x=x0;x<=x1;x++,s+=dx,t+=ex){
 if(s>=0 && t>=0 && s+t<=1){
 float h=A.z+s*U.z+t*V.z;float& Z=depth[y*W+x];Z=max(Z,h);
 }
 }
 }
 }
 for(int i=0;i<N;i++){
 float dot=ns[i].dot(d);
 if(dot<=.04f)continue;
 auto a=proj(ps[i]);
 int x=int(a.x+.5f),y=int(a.y+.5f);
 if(x<0||x>=W||y<0||y>=W)continue;
 float h=depth[y*W+x]-a.z;
 if(h>1.f+.42f/dot)result[i]+=dot*(4.f/D)*(.38f+.62f/(1+.016f*h));
 }
}
}
