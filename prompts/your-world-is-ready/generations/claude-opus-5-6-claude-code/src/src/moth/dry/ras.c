#include <math.h>
#include <stdint.h>
// V: projected x,y,z(depth) ; F quads ; col per face
void quads(const float *V, const int32_t *F, int64_t nf, const float *C, float *Z, float *I, int W, int H){
  for(int64_t f=0;f<nf;f++) for(int h=0;h<2;h++){
    int a=F[4*f], b=F[4*f+1+h], c=F[4*f+2+h];
    if(b==c) continue;
    const float *A=V+3*a,*B=V+3*b,*D=V+3*c;
    if(A[2]<.02f||B[2]<.02f||D[2]<.02f) continue;
    float x0=fminf(A[0],fminf(B[0],D[0])),x1=fmaxf(A[0],fmaxf(B[0],D[0])),y0=fminf(A[1],fminf(B[1],D[1])),y1=fmaxf(A[1],fmaxf(B[1],D[1]));
    if(x1<0||y1<0||x0>=W||y0>=H) continue;
    int X0=x0<0?0:(int)x0,X1=x1>=W?W-1:(int)x1,Y0=y0<0?0:(int)y0,Y1=y1>=H?H-1:(int)y1;
    float d=(B[0]-A[0])*(D[1]-A[1])-(D[0]-A[0])*(B[1]-A[1]); if(fabsf(d)<1e-9f) continue;
    for(int y=Y0;y<=Y1;y++) for(int x=X0;x<=X1;x++){
      float px=x+.5f,py=y+.5f;
      float u=((px-A[0])*(D[1]-A[1])-(D[0]-A[0])*(py-A[1]))/d, v=((B[0]-A[0])*(py-A[1])-(px-A[0])*(B[1]-A[1]))/d;
      if(u<-.001f||v<-.001f||u+v>1.001f) continue;
      float z=1.f/((1-u-v)/A[2]+u/B[2]+v/D[2]); int64_t p=(int64_t)y*W+x;
      if(z<Z[p]){Z[p]=z; I[3*p]=C[3*f];I[3*p+1]=C[3*f+1];I[3*p+2]=C[3*f+2];}
    }
  }
}
// hair: n strands of k points
void strands(const float *V, int64_t n, int k, const float *C0, const float *C1, float *Z, float *I, int W, int H){
  for(int64_t s=0;s<n;s++) for(int j=0;j<k-1;j++){
    const float *A=V+3*(s*k+j),*B=A+3; if(A[2]<.03f||B[2]<.03f) continue;
    float l=fmaxf(fabsf(B[0]-A[0]),fabsf(B[1]-A[1])); int m=(int)l+1; if(m>400) continue;
    for(int i=0;i<m;i++){ float t=(float)i/m; int x=(int)(A[0]+(B[0]-A[0])*t),y=(int)(A[1]+(B[1]-A[1])*t); if(x<0||y<0||x>=W||y>=H) continue;
      float z=A[2]+(B[2]-A[2])*t; int64_t p=(int64_t)y*W+x; if(z<Z[p]){Z[p]=z; float g=(j+t)/(k-1); for(int c=0;c<3;c++) I[3*p+c]=C0[3*s+c]*(1-g)+C1[3*s+c]*g; } }
  }
}
