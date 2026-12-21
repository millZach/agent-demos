#version 430
in vec3 pos,nor,ex,ey,ez,center,tint;
in float shade,mat,anim;
uniform mat4 VP;
uniform vec3 eye,R,U;
uniform float time;
out vec3 wp,N,color,base,local;
flat out int id;
out float radius;
void main(){
  id=int(mat+.5);
  mat3 model=mat3(ex,ey,ez);
  vec3 q=pos;
  wp=center+model*q;
  color=tint*shade;
  local=pos; base=center;
  radius=length(ex);
  N=normalize(mat3(ex/dot(ex,ex),ey/dot(ey,ey),ez/dot(ez,ez))*nor);
  float f=dot(center,vec3(2.37,4.21,1.86));
  if(id>=10 && id<=12){
    wp=center+R*q.x*radius+U*q.y*length(ey);
    wp.xy+=.036*sin(time*1.7+center.x*.66+center.y);
    N=normalize(eye-center);
  }
  if(id==13){
    float t=time;
    vec3 p=center;
    p.x+=t*.74+sin(t*1.31+f)*.56;
    p.y+=cos(t*1.58+f)*.64;
    p.z=mod(center.z-t*(.64+.22*sin(f)),30.);
    float a=f+time*1.95;
    wp=p+R*radius*(cos(a)*q.x-sin(a)*q.y)+U*radius*(cos(a)*q.y+sin(a)*q.x)*(.58+.4*cos(f*.62+time*3.31));
  }
  if(id==15){
    float a=sin(time*6.7+f);
    wp=center+vec3(time*2.78,1.32*time,.26*sin(time*.83+f)) + vec3(q.x*radius,0.,q.y*.45+abs(q.x)*.41*a);
  }
  float boat=anim;
  if(anim>=51. && anim<61.){
    boat=anim-51.;
    float bend=sin(time*2.48+.4)*.12+.22*pow(max(0.,sin(time*2.36)),5.);
    wp.z+=smoothstep(1.41,3.21,wp.z)*bend;
  }
  if(anim>=71.){
    boat=anim-71.;
    wp.z+=.005*sin(time*6.);
  }else if(anim>=61.){
    boat=anim-61.;
    float reach=1.38-wp.z;
    wp.x+=reach*.43*sin(2.77*time+.6);
    wp.z+=.18*reach*(cos(2.77*time)+.35);
  }
  if(boat>=1. && boat<9.){
    float a=boat*5.373;
    wp.x+=sin(a+time*.48)*.51+time*(boat==1.? .135 : -.13);
    wp.y+=cos(a+time*.6)*.224;
    wp.z+=(.051*sin(a+time*2.37)+.014*sin(1.22*time+a)*wp.z)*smoothstep(.078,.28,wp.z);
  }
  if(anim>=10. && anim<50.){
    float j=mod(anim,10.),dir=mod(j,3.)==0.?1.:-1.;
    float step=sin(time*5.2+j);
    float height=wp.z-4.42+3.11*(wp.x*wp.x/289.);
    float dx=dir*(time-8.)*.61;
    if(anim>=30.) dx+=step*(anim<40.?1.:-1.)*.224*(1.-smoothstep(.012,.67,height));
    wp.z+=3.11*((wp.x*wp.x-(wp.x+dx)*(wp.x+dx))/289.)+.049*abs(step);
    wp.x+=dx;
  }
  if(id==9)wp.x+=.1*sin(time*2.+wp.z*.3+wp.x)*clamp(-wp.z*.13,0.,1.);
  gl_Position=VP*vec4(wp,1.);
}
