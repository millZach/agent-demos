// Conservative sampled visibility test for the rigid head, from the full sphere.
// All input is in Blender's right-handed rest space. Keep the tested surface
// and its bordering edge neighbours. Both quad diagonals are tested.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct pt {double x,y,z;
    double dot(pt b) const { return x*b.x+y*b.y+z*b.z; }
    pt cross(pt b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
struct Tri{int a,b,c,id;};
extern "C" void scan(int n,pt *p,int m,Tri *tri,int *seen,int size,int views,double scale) {
    vector<int>pix(size*size);
    vector<double>zbuffer(size*size);
    vector<pt>v(n);
    for(int frame=0;frame<views;++frame) {
        fill(pix.begin(),pix.end(),-1);
        fill(zbuffer.begin(),zbuffer.end(),-1e9);
        double z=(frame+.5)*2./views-1, a=frame*2.39996323;
        pt normal={sqrt(1-z*z)*cos(a),sqrt(1-z*z)*sin(a),z};
        pt right={-sin(a),cos(a),0};
        pt up=normal.cross(right);
        for(int i=0;i<n;i++)v[i]={right.dot(p[i])*scale+size/2.,up.dot(p[i])*scale+size/2.,normal.dot(p[i])};
        for(int k=0;k<m;k++){
            pt a=v[tri[k].a],b=v[tri[k].b],c=v[tri[k].c];
            double bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y;
            double area=bx*cy-cx*by;
            if(area<1e-9)continue;
            int x0=max(0,(int)ceil(min({a.x,b.x,c.x}))),x1=min(size-1,(int)max({a.x,b.x,c.x}));
            int y0=max(0,(int)ceil(min({a.y,b.y,c.y}))),y1=min(size-1,(int)max({a.y,b.y,c.y}));
            const double D=(b.z-a.z)/area,F=(c.z-a.z)/area;
            for(int y=y0;y<=y1;y++){
                double v1=(x0-a.x)*cy-(y-a.y)*cx,v2=bx*(y-a.y)-by*(x0-a.x);
                for(int x=x0;x<=x1;x++,v1+=cy,v2-=by) {
                    if(v1>=0&&v2>=0&&v1+v2<=area){
                        int ix=y*size+x;double z=a.z+D*v1+F*v2;
                        if(z>zbuffer[ix]){zbuffer[ix]=z;pix[ix]=tri[k].id;}
                    }
                }
            }
        }
        for(auto k:pix)if(k>=0)seen[k]++;
    }
}
