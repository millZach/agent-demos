#include <cmath>
#include <cstdint>
#include <algorithm>
using namespace std;
extern "C" void see(int W,int H,float* xy,int nf,int* f, int* id,float* Z){
for(int i=0;i<nf;i++,f+=3){
float *a=xy+3*f[0],*b=xy+3*f[1],*c=xy+3*f[2];float bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1],d=bx*cy-cx*by;
if(abs(d)<1.e-7 || d<0) continue;
int x1=max(0,(int)floor(min(a[0],min(b[0],c[0])))),x2=min(W-1,(int)ceil(max(a[0],max(b[0],c[0]))));
int y1=max(0,(int)floor(min(a[1],min(b[1],c[1])))),y2=min(H-1,(int)ceil(max(a[1],max(b[1],c[1]))));
for(int y=y1;y<=y2;y++)for(int x=x1;x<=x2;x++){
float dx=x+.5f-a[0],dy=y+.5f-a[1];float v=(dx*cy-dy*cx)/d,w=(dy*bx-dx*by)/d,u=1-v-w;
if(u<-.00001 || v<-.00001 || w<-.00001) continue;
int j=y*W+x;float depth=u*a[2]+v*b[2]+w*c[2];if(depth>Z[j])continue;
id[j]=i;
Z[j]=depth;
}
}}
