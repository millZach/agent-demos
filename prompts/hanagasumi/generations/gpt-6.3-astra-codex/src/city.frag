in vec3 wp,N,color,base,local;
flat in int id;
in float radius;
uniform int pass;
uniform mat4 lightVP,detailVP,mirror;
uniform sampler2DShadow sunDepth,nearDepth;
uniform sampler2D reflected,blossom,green,flowers;
out vec4 frag;
float visibility(sampler2DShadow depth,vec3 p,float r,float bias){
 float f=0.;
 for(int i=0;i<8;i++){
    float a=float(i)*2.39996;
    f+=texture(depth,vec3(p.xy+vec2(sin(a),cos(a))*r*sqrt((float(i)+.5)/8.),p.z-bias));
 }
 return f*.125;
}
float shadow(vec3 p,vec3 normal){
 vec3 u=(lightVP*vec4(p+normal*.036,1.)).xyz*.5+.5;
 vec3 v=(detailVP*vec4(p+normal*.019,1.)).xyz*.5+.5;
 if(max(abs(v.x-.5),abs(v.y-.5))<.491)
     return visibility(nearDepth,v,.00049,.000105);
 if(max(abs(u.x-.5),abs(u.y-.5))>.496)return 1.;
 return visibility(sunDepth,u,.000361,.000211);
}
void main(){
 if(pass==2 && (wp.z<.016 || id==8 || id==9))discard;
 vec3 albedo=color,n=normalize(N),v=normalize(eye-wp);
 vec2 xy=local.xy;float detail=1.;
 if(id>=10 && id<=12){
   vec2 p=local.xy*.5+.5;
   if(fract(base.y*14.2)>.5)p.x=1.-p.x;
   vec4 tex;
   if(id==10)tex=texture(blossom,p,-.45);
   else if(id==11)tex=texture(green,p,-.46);
   else tex=texture(flowers,p,-.42);
   if(tex.a<.395)discard;
   detail=tex.r;
   albedo*=.63+.55*tex.rgb;
   n=normalize(v*sqrt(max(.02,1.-dot(xy,xy)))+xy.x*R+xy.y*U);
 }else if(id==13||id==14){
   if(id==13 && length(eye-wp)<2.9)discard;
   if(dot(xy,xy)>.81+.14*xy.x || (xy.x>.52&&abs(xy.y)<(xy.x-.52)*.57))discard;
 }else if(id==15){
   if(abs(xy.y-.44*sin(abs(xy.x)*3.63))>.25-.197*abs(xy.x))discard;
 }
 if(pass==1){if(id==8||id>=13||id==9)discard;frag=vec4(1.);return;}
 if(dot(n,v)<0.)n=-n;
 float occ=shadow(wp,n);
 vec3 amb=vec3(.584,.564,.712)+n.z*vec3(.143,.181,.191);
 float nd=max(dot(n,sun),0.);
 float spec=pow(max(0.,dot(n,normalize(v+sun))),29.);
 float d=length(eye-wp);
 vec3 key=vec3(1.07,.663,.317);
 vec3 col=vec3(0.);
 if(id==8){
   vec2 p=wp.xy;
   vec2 st=p*vec2(1.06,3.3);
   float r=fb(st+vec2(time*.44,-time*1.74));
   float f=fb(st*.67+vec2(-time*.64,time*.38));
   vec2 nxy=vec2((r-.5)*.26,(f-.5)*.56);
   vec3 W=normalize(vec3(nxy,1.));
   vec4 clip=mirror*vec4(wp,1.);
   vec2 u=clip.xy/clip.w*.5+.5;
   u+=nxy*vec2(.078,.23)*min(1.,43./d);
   vec3 ref=texture(reflected,clamp(u,.002,.998)).rgb;
   float fres=pow(1.-max(.0,dot(W,v)),3.);
   vec3 sea=mix(vec3(.073,.266,.299),vec3(.124,.577,.564),.19+occ*.59);
   col=mix(sea,ref,.291+.63*fres);
   col+=vec3(.181,.276,.29)*smoothstep(.65,.78,r)*occ;
   col+=vec3(2.54,1.53,.55)*pow(sat(dot(W,normalize(sun+v))),395.)*occ;
   col+=vec3(.32,.211,.121)*pow(max(0.,dot(v.xy,-sun.xy)),43.)*occ;
 }else if(id==9){
   vec2 p=vec2(wp.x*3.,wp.z*.31+time*5.6);
   float b=fb(p*vec2(1.63,.41));
   if(wp.z<-2. && b<.12-wp.z*.0029)discard;
   col=mix(vec3(.255,.616,.68),vec3(.986,1.11,1.04),sat(1.86*b-.32+occ*.13));
   col+=smoothstep(-1.4,.1,wp.z)*.22;
 }else if(id==3){
   col=albedo*vec3(1.97,1.42,.91)+vec3(.275,.104,.019);
   col*=(.68+.46*max(0.,dot(v,n)))*(.96+.084*cos(local.z*28.));
 }else if(id==5){
   float l=.62+.46*n2(floor(base.xy*1.31)+floor(base.z*.5));
   col=albedo*vec3(1.15,.923,.796)*l*(.945+.186*abs(n.z)+.045*sin(wp.z*21.));
 }else if(id==10||id==11||id==12){
   float wrap=.5+.5*dot(n,sun);
   float lit=occ*.79+.136;
   float rim=pow(1.-sat(dot(v,n)),2.);
   col=albedo*(amb*.88+key*((.19+.92*wrap)*lit+rim*.22));
   if(id!=11)col+=vec3(1.,.63,.42)*(.057+lit*lit*.35+rim*.125)*detail;
 }else if(id==16){
   col=albedo*(.879+.35*nd+.18*abs(dot(v,n)))+vec3(.086,.015,.025);
 }else if(id>=13){
   col=albedo*(id==15?.67:1.16);
 }else{
   if(id==2 || id==6 || id==7){
     float k=fractal(wp*vec3(.84,.84,.46));
     albedo*=.59+.74*k+.115*n3(wp*4.3);
     if(id==2)albedo=mix(albedo,vec3(.345,.448,.235),smoothstep(.54,.91,n.z+.53*(k-.52))*.76);
     if(id==7){
       vec2 p=vec2(dot(wp.xy,vec2(1.,1.)),wp.z*1.54);
       p.x+=.5*mod(floor(p.y),2.);
       vec2 a=abs(fract(p)-.5);
       albedo*=1.-.29*smoothstep(.44,.485,max(a.x,a.y));
     }
   }else if(id==1){
     albedo*=.96+.09*cos((wp.z+local.x*.029)*42.);
   }else{
     albedo*=.94+.1*n3(wp*vec3(2.,2.,8.));
   }
   col=albedo*(amb+key*occ*(nd+.108));
   col+=vec3(1.,.73,.38)*spec*occ*(id==1?.46:(id==4?.94:.093));
   if(id==4)col+=albedo*.39;
   float lantern=exp(-distance(wp,vec3(-8.+time*.12,-33.5,1.93))*.69);
   float bx=clamp(round((wp.x+17.)/7.2857),0.,4.)*7.2857-17.;
   lantern+=.79*exp(-length(wp-vec3(bx,wp.y<-18.?-19.9:-16.1,3.37+3.11*(1.-bx*bx/289.)))*.715);
   if(id==0 && wp.z>0. && wp.z<3. && wp.y<-30. && wp.y>-36. && wp.x<0.){
     col+=albedo*vec3(.21,.135,.081);
   }
   float warm=pow(sat(dot(n,normalize(vec3(.84,-.33,.42)))),2.)*.39;
   col+=albedo*vec3(1.,.514,.175)*(warm+lantern*.96);
 }
 float haze=pow(sat(dot(-v,sun)),9.);
 col+=vec3(.185,.076,.018)*haze*smoothstep(10.,90.,d);
 col=mist(wp,col);
 if(wp.z< -30.){
   float fog=smoothstep(30.,115.,-wp.z)*(.49+.4*fractal(wp*.08+time*.036));
   col=mix(col,vec3(.73,.646,.765)+haze*vec3(.37,.213,.108),fog);
 }
 frag=vec4(col,1.);
}
