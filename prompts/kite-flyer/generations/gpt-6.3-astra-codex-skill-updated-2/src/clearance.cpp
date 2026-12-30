#include <cmath>
#include <algorithm>
using namespace std;
struct v {
double x,y,z;
v operator-(v b)const{return{x-b.x,y-b.y,z-b.z};}
v operator*(double a)const{return{x*a,y*a,z*a};}
double dot(v b)const{return x*b.x+y*b.y+z*b.z;}
v cross(v b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
double sq()const{return dot(*this);}
};
double seg(v p,v e) {return (p-e*clamp(p.dot(e)/e.sq(),0.,1.)).sq();}
extern "C" double clear(int np, const v *pv,int nt,const v *tv){
 double res=1e3;
 for(int i=0;i<np;i++){
  v x=pv[i]; double d=1e8,sgn=1;
  for(int j=0;j<nt;j++){
   v a=tv[3*j],b=tv[3*j+1],c=tv[3*j+2],ab=b-a,bc=c-b,ca=a-c,n=ab.cross(bc);
   v ax=x-a,bx=x-b,cx=x-c;
   double h=ax.dot(n),dd=h*h/n.sq();
   if(dd>=d)continue;
   if((ab.cross(ax).dot(n)<0)||(bc.cross(bx).dot(n)<0)||(ca.cross(cx).dot(n)<0))
    dd=min({seg(ax,ab),seg(bx,bc),seg(cx,ca)});
   if(dd<d){d=dd;sgn=h<0?-1:1;}
  }
  if(sgn<0 && d<32){
   double theta=0;
   for(int j=0;j<nt;j++){
    v a=tv[j*3]-x,b=tv[j*3+1]-x,c=tv[j*3+2]-x;
    double A=sqrt(a.sq()),B=sqrt(b.sq()),C=sqrt(c.sq());
    theta+=atan2(a.dot(b.cross(c)),A*B*C+A*b.dot(c)+B*c.dot(a)+C*a.dot(b));
   }
   if(theta<3.0)sgn=1;
  }else sgn=1;
  res=min(sgn*sqrt(d),res);
 }
 return res*2.46;
}
