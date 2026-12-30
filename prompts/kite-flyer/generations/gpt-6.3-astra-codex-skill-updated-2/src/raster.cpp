#include <algorithm>
#include <cmath>
extern "C" void draw(int w,int h,unsigned char* out, float* depth, int n, float* tris,int a,unsigned char* tex){
 for(int i=0;i<n;++i){
  float *v=tris+15*i;
  float xa=v[0],xb=v[5],xc=v[10],ya=v[1],yb=v[6],yc=v[11];
  float den=(yb-yc)*(xa-xc)+(xc-xb)*(ya-yc);
  if(den<=.00001f)continue;
  int x0=std::max(0,(int)std::min({xa,xb,xc})),x1=std::min(w-1,(int)std::max({xa,xb,xc}));
  int y0=std::max(0,(int)std::min({ya,yb,yc})),y1=std::min(h-1,(int)std::max({ya,yb,yc}));
  for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
    float u=((yb-yc)*(x+.5f-xc)+(xc-xb)*(y+.5f-yc))/den;
    float t=((yc-ya)*(x+.5f-xc)+(xa-xc)*(y+.5f-yc))/den;
    float s=1-u-t;if(u<-.00002||t<-.00002||s<-.00002)continue;
    float z=v[2]*u+v[7]*t+v[12]*s;int p=y*w+x;
    if(z>=depth[p])continue;depth[p]=z;
    float X=(v[3]*u+v[8]*t+v[13]*s)*a,Y=(1-v[4]*u-v[9]*t-v[14]*s)*a;
    int j=3*(std::clamp(int(X),0,a-1)+a*std::clamp(int(Y),0,a-1));
    for(int c=0;c<3;++c)out[3*p+c]=tex[j+c];
  }
 }
}
