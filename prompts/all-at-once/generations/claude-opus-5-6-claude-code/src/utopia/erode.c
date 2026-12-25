// river erosion (stream power, implicit after Braun and Willett 2013) with a slope limit; own code
#include <stdlib.h>
#include <math.h>
#include <string.h>
void erode(float*h,const float*U,const unsigned char*fix,int ny,int nx,float dx,int it,float dt,float K,float m,float D,const float*smax,float*Aout){
 int n=nx*ny; int*r=malloc(4*n),*nd=malloc(4*n),*st=malloc(4*(n+1)),*dl=malloc(4*n),*stack=malloc(4*n),*tmp=malloc(4*n); float*A=malloc(4*n),*L=malloc(4*n),*g=malloc(4*n);
 int dj[8]={-1,1,0,0,-1,-1,1,1},di[8]={0,0,-1,1,-1,1,-1,1};
 for(int t=0;t<it;t++){
  #pragma omp parallel for num_threads(8)
  for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){int k=j*nx+i;r[k]=k;L[k]=dx;if(fix[k])continue;float b=0;for(int q=0;q<8;q++){int J=j+dj[q],I=i+di[q];if(J<0||I<0||J>=ny||I>=nx)continue;float d=q<4?dx:dx*1.41421f,s=(h[k]-h[J*nx+I])/d;if(s>b){b=s;r[k]=J*nx+I;L[k]=d;}}}
  memset(nd,0,4*n);for(int k=0;k<n;k++)nd[r[k]]++;st[0]=0;for(int k=0;k<n;k++)st[k+1]=st[k]+nd[k];memset(nd,0,4*n);for(int k=0;k<n;k++)dl[st[r[k]]+nd[r[k]]++]=k;
  int c=0;for(int k=0;k<n;k++)if(r[k]==k){int sp=0;tmp[sp++]=k;while(sp){int a=tmp[--sp];stack[c++]=a;for(int q=st[a];q<st[a+1];q++)if(dl[q]!=a)tmp[sp++]=dl[q];}}
  for(int k=0;k<n;k++)A[k]=dx*dx;for(int q=c-1;q>=0;q--){int k=stack[q];if(r[k]!=k)A[r[k]]+=A[k];}
  for(int q=0;q<c;q++){int k=stack[q];if(fix[k])continue;if(r[k]==k){h[k]+=U[k]*dt;continue;}float F=K*dt*powf(A[k],m)/L[k];h[k]=(h[k]+U[k]*dt+F*h[r[k]])/(1+F);float lim=h[r[k]]+smax[k]*L[k];if(h[k]>lim)h[k]=lim;}
  float f=D*dt/(dx*dx);if(f>.2f)f=.2f;memcpy(g,h,4*n);
  #pragma omp parallel for num_threads(8)
  for(int j=1;j<ny-1;j++)for(int i=1;i<nx-1;i++){int k=j*nx+i;if(!fix[k])h[k]=g[k]+f*(g[k-1]+g[k+1]+g[k-nx]+g[k+nx]-4*g[k]);}
 }
 memcpy(Aout,A,4*n);free(r);free(nd);free(st);free(dl);free(stack);free(tmp);free(A);free(L);free(g);}
