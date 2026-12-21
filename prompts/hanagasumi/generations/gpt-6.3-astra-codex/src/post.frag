#version 430
in vec2 uv;
out vec4 frag;
uniform sampler2D scene,depth;
uniform float time;
uniform vec2 res;
float sat(float x){return clamp(x,0.,1.);}
float dist(vec2 u){return .15/(1.00015-textureLod(depth,u,0.).r);}
vec3 blur(vec2 uv,float level){
 vec2 o=exp2(level)/res*.66;
 return (textureLod(scene,uv+o,level).rgb+textureLod(scene,uv-o,level).rgb+textureLod(scene,uv+o*vec2(1,-1),level).rgb+textureLod(scene,uv+o*vec2(-1,1),level).rgb)*.25;
}
void main(){
 vec3 a=textureLod(scene,uv,0.).rgb;
 float z=dist(uv);
 if(z<753.){
   float ao=0.;
   float r=clamp(1.65/z,.0013,.121);
   float s=fract(dot(gl_FragCoord.xy,vec2(.75487766,.56984029)));
   for(int i=0;i<16;i++){
     float f=(float(i)+s)/16.,t=2.4*float(i)+s*6.28;
     vec2 o=vec2(cos(t),sin(t))*vec2(.5625,1.)*r*(.035+f*f);
     float dz=z-dist(uv+o);
     ao+=smoothstep(.018,.32,dz)*(1.-smoothstep(.31,3.1,dz));
   }
   a*=1.-ao*.028;
 }
 vec3 b=blur(uv,3.4),c=blur(uv,5.3),d=blur(uv,6.7);
 vec3 glow=max(b-.73,0.)*.22+max(c-.61,0.)*.163+max(d-.55,0.)*.143;
 float hot=max(0.,b.r-.89)+max(0.,c.r-.89)*.92;
 glow+=hot*vec3(.242,.079,.019);
 float blurPx=0.;
 if(time>=4.375 && time<8.75){
    float focus=mix(19.2,15.,(time-4.375)/4.375);
    blurPx=abs(1.-focus/z)*.0047;
 }else if(time>=8.75 && time<11.875){
    blurPx=abs(1.-12./z)*.0026;
 }else if(time>=11.875 && time<15.625){
    blurPx=abs(1.-55./z)*.0019;
 }
 if(blurPx>0.){
    float pixels=min(blurPx*res.y,.013*res.y);
    vec3 soft=blur(uv,max(0.,log2(pixels+.01)-.56));
    a=mix(a,soft,smoothstep(.56,2.65,pixels)*.94);
 }
 a+=glow*vec3(1.,.91,.814);
 a=mix(a,c,.033);
 a=(a-.43)*1.126+.445;
 a+=vec3(.007,.011,.032)*(1.-smoothstep(.05,.43,a.g));
 a=mix(vec3(dot(a,vec3(.21,.7,.09))),a,1.075);
 a*=1.0-.372*dot(uv-.5,uv-.5);
 a=min(a,vec3(.813))+.187*(1.-exp(-max(vec3(0.),a-.813)*5.34));
 float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))+time*.561));
 frag=vec4(a+(grain-.5)*.011,1.);
}
