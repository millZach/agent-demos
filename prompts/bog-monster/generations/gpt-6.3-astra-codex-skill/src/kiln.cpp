#include <vector>
#include <algorithm>
#include <cstdint>
#include <cmath>
using namespace std;
struct v3{
 float x,y,z;
 float &operator[](int i){return (&x)[i];}
 v3 operator*(float b)const{return {x*b,y*b,z*b};}
 v3 operator+(v3 b)const{return {x+b.x,y+b.y,z+b.z};}
 v3 operator-(v3 b)const{return {x-b.x,y-b.y,z-b.z};}
 v3 cross(v3 b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 float dot(v3 b)const{return x*b.x+y*b.y+z*b.z;}
 v3 unit()const{return (*this)*(1.f/sqrtf(dot(*this)+1.e-20f));}
};
struct tri{v3 a,b,c,center;};
struct node{v3 lo,hi;int begin,end,l,r;};
vector<tri> tris;
vector<node> nodes;
int split(int a,int b){
 v3 lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9};
 for(int i=a;i<b;i++){
  for(auto p:{tris[i].a,tris[i].a+tris[i].b,tris[i].a+tris[i].c}){
   for(int j=0;j<3;j++){lo[j]=min(lo[j],p[j]);hi[j]=max(hi[j],p[j]);}
  }
 }
 int k=nodes.size();nodes.push_back({lo,hi,a,b,-1,-1});
 if(b-a>7){
  v3 span=hi-lo;int ax=span.x>span.y?(span.z>span.x?2:0):(span.z>span.y?2:1);int m=(a+b)/2;
  nth_element(tris.begin()+a,tris.begin()+m,tris.begin()+b,[&](tri p,tri q){return p.center[ax]<q.center[ax];});
  int l=split(a,m),r=split(m,b);nodes[k].l=l;nodes[k].r=r;
 }
 return k;
}
extern "C" void init(v3 *p,int n){
 tris.clear();nodes.clear();
 for(int i=0;i<n;i++,p+=3)tris.push_back({p[0],p[1]-p[0],p[2]-p[0],(p[0]+p[1]+p[2])*.3333333f});
 split(0,n);
}
inline float hit(v3 p,v3 ray){
 v3 inv={1.f/ray.x,1.f/ray.y,1.f/ray.z};
 float dist=50; int stack[64]={0},n=1;
 while(n){
  auto &box=nodes[stack[--n]];
  v3 a=box.lo-p,b=box.hi-p;
  float close=.0f,far=dist;
  for(int j=0;j<3;j++){float c=a[j]*inv[j],d=b[j]*inv[j];close=max(close,min(c,d));far=min(far,max(c,d));}
  if(close>far)continue;
  if(box.l>=0){stack[n++]=box.l;stack[n++]=box.r;continue;}
  for(int i=box.begin;i<box.end;i++){
   auto &t=tris[i];v3 x=ray.cross(t.c),s=p-t.a;float g=1/t.b.dot(x),u=s.dot(x)*g;
   if(u<0||u>1)continue;
   v3 y=s.cross(t.b);float v=ray.dot(y)*g;
   if(v<0||u+v>1)continue;
   float f=t.c.dot(y)*g;
   if(f>0.035f&&f<dist)dist=f;
  }
 }
 return dist;
}
extern "C" void occlusion(v3 *p,v3 *n,float *out,int count,int ns){
 #pragma omp parallel for schedule(dynamic,256) num_threads(6)
 for(int i=0;i<count;i++){
  v3 norm=n[i].unit(),u=(fabsf(norm.x)>.9?v3{0,1,0}:v3{1,0,0}).cross(norm).unit(),v=norm.cross(u);
  v3 o=p[i]+norm*.135f;
  float sum=0,start=(i*1664525u+1013904223u)*1.46291808e-9f;
  for(int k=0;k<ns;k++){
   float a=start+2.39996323f*k,s=(k+.5f)/ns;
   v3 d=(u*cosf(a)+v*sinf(a))*sqrtf(s)+norm*sqrtf(1-s);
   float t=hit(o,d);
   sum+=min(1.f,1.25f*t/(t+12.5f));
  }
  out[i]=sum/ns;
 }
}
extern "C" void raster(int count,float *arr,int w,int h,float *out){
 for(int i=0;i<count;i++,arr+=24){
  float *a=arr,*b=a+8,*c=b+8;
  float x1=b[0]-a[0],x2=c[0]-a[0],y1=b[1]-a[1],y2=c[1]-a[1],denom=x1*y2-x2*y1;
  if(fabsf(denom)<1.e-8)continue;
  for(int j=max(0,(int)floorf(min({a[1],b[1],c[1]})));j<=min(h-1,(int)ceilf(max({a[1],b[1],c[1]})));j++){
   for(int k=max(0,(int)floorf(min({a[0],b[0],c[0]})));k<=min(w-1,(int)ceilf(max({a[0],b[0],c[0]})));k++){
    float x=k-a[0],y=j-a[1],u=(x*y2-y*x2)/denom,v=(x1*y-y1*x)/denom,t=1-u-v;
    if(min({u,v,t})<-1.e-5)continue;
    float *dst=out+(j*w+k)*6;
    for(int z=0;z<6;z++)dst[z]=t*a[z+2]+u*b[z+2]+v*c[z+2];
   }
  }
 }
}
