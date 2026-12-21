in vec2 uv;
out vec4 frag;
float cloud(vec3 p){
 float b=fractal(p*vec3(.015,.015,.028));
 return sat((b-.403-.69*pow(abs(p.z+110.)/84.,2.))*6.);
}
void main(){
 vec3 d=ray(uv);
 vec3 c=skyColor(d);
 float a=length(d-sun);
 vec3 gold=vec3(1.26,.814,.54),purple=vec3(.58,.507,.68);
 if(d.z>0.){
   vec2 p=d.xy/(d.z+.032)*vec2(1.08,2.38)+vec2(time*.005,33.);
   float v=fb(p+fb(p*2.3));
   float mask=smoothstep(.53,.71,v)*smoothstep(.005,.09,d.z);
   c=mix(c,mix(vec3(1.18,.881,.629),vec3(.907,.641,.601),smoothstep(.54,.68,v)),mask*.81*smoothstep(.041,.23,a));
 }
 // Ranges of ridges on the horizon
 float t=atan(d.x,d.y);
 for(int i=0;i<5;i++){
   float j=float(i);
   float h=fb(vec2(t*6.3,21.4*j+3.))* (.148+j*.032) -.045 -.057*j;
   float fuji=max(0.,.211-abs(t+.59)*.73);
   if(i==1)h+=fuji;
   float edge=h-d.z;
   vec3 hue=mix(vec3(.747,.548,.647),vec3(.173,.294,.458),j/4.);
   hue=mix(hue,gold,exp(-3.52*a)*.83+.063);
   if(i==1 && fuji>.105 && edge< (fuji-.112)*.65+.017*fb(vec2(t*176.,d.z*37.)))
       hue=mix(hue,vec3(1.,.843,.718),.72);
   hue=mix(hue,vec3(1.,.76,.646),.31*smoothstep(0.,.085,edge));
   c=mix(c,hue,smoothstep(-.001,.001,edge)*.88);
 }
 if(d.z<-.008){
   vec3 ro=eye;ro.xy+=vec2(time*.65,0.);
   float start=max(0.,(-21.-ro.z)/d.z);
   float end=min(3000.,(-189.-ro.z)/d.z);
   vec3 sum=vec3(0.);float fade=1.;
   float step=(end-start)/82.;
   float j=texelFetch(noiseTex,ivec2(gl_FragCoord.xy)%256,0).r;
   for(int i=0;i<82;i++){
     if(fade<.012 || end<=start) break;
     float r=start+(float(i)+j)*step;
     vec3 p=ro+d*r;
     float dens=cloud(p);
     if(dens<.006)continue;
     float light=sat(.57+(dens-cloud(p+sun*7.))*.87-dens*.29+(p.z+70.)*.004);
     vec3 l=mix(vec3(.341,.403,.618),vec3(1.09,.841,.722),light);
     l+=vec3(.24,.133,.021)*pow(light,3.)+vec3(.232,.113,.015)*exp(-a*3.);
     l=mix(l,vec3(1.03,.739,.66),smoothstep(310.,1350.,r)*.79);
     float k=1.-exp(-dens*step*.055);
     sum+=l*k*fade;fade*=1.-k;
   }
   c=mix(c,sum+c*fade,smoothstep(.026,.162,-d.z));
 }
 frag=vec4(c,1.);
}
