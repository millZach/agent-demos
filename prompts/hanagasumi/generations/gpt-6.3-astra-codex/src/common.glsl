uniform vec3 sun,eye,R,U,F;
uniform float aspect,tanF,time;
uniform sampler2D noiseTex;
uniform sampler3D volume;
const float PI=3.14159265;
float sat(float a){return clamp(a,0.,1.);}
float n2(vec2 p){return textureLod(noiseTex,p/256.,0.).r;}
float n3(vec3 p){return textureLod(volume,p/128.,0.).r;}
float fb(vec2 p){return .5*n2(p)+.26*n2(p*2.1)+.14*n2(p*4.27)+.067*n2(p*8.3)+.033*n2(p*16.61);}
float fractal(vec3 p){return .5*n3(p)+.26*n3(p*2.09)+.14*n3(p*4.22)+.07*n3(p*8.55)+.03*n3(p*17.81);}
vec3 mist(vec3 p,vec3 col){
 vec3 d=p-eye;
 float s=pow(sat(dot(normalize(d),sun)),6.);
 vec3 haze=mix(vec3(.484,.553,.724),vec3(1.24,.686,.367),s);
 float dist=max(0.,length(d)-max(0.,length(eye)-165.)*.78);
 float amount=1.-exp(-dist*.0022 - max(0.,-p.z-8.)*.0105);
 amount=max(amount,smoothstep(135.,400.,length(p))*.81);
 return mix(col,haze,amount);
}
vec3 ray(vec2 uv){return normalize(F+tanF*((uv.x*2.-1.)*aspect*R+(uv.y*2.-1.)*U));}
vec3 skyColor(vec3 rd){
 float a=length(rd-sun),z=rd.z;
 vec3 horizon=mix(vec3(.903,.577,.602),vec3(1.23,.755,.374),exp(-2.13*a));
 vec3 zen=mix(vec3(.117,.338,.546),vec3(.276,.671,.77),sat(z*1.13));
 vec3 col=mix(horizon,zen,1.-exp(-max(z,0.)*5.24));
 col+=vec3(1.,.644,.298)*(.39*exp(-a*5.)+.43*exp(-a*19.)+.48*exp(-a*41.));
 col+=vec3(2.9,2.71,1.96)*(1.-smoothstep(.031,.032,a));
 return col;
}
