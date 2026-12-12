import {T,V} from './kit.js'
// Linear HDR image, depth-aware water column, shafts and a highlight diffusion pass.
const quad=`varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`
const pre=`varying vec2 vUv;
uniform sampler2D rgb;
uniform vec2 px;
void main(){
 vec3 c=vec3(0.);
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
   vec3 v=texture2D(rgb,vUv+vec2(i,j)*1.4*px).rgb;
   c+=max(v-.5,0.);
 }
 gl_FragColor=vec4(min(c/9.,vec3(7.)),1.);
}`
const blur=`varying vec2 vUv;uniform vec2 stepUV;uniform sampler2D image;
void main(){
 vec3 c=texture2D(image,vUv).rgb*.222;
 for(int i=1;i<=5;i++){
   float f=float(i);
   c+=(texture2D(image,vUv+f*stepUV).rgb+texture2D(image,vUv-f*stepUV).rgb)*.222*exp(-.153*f*f);
 }
 gl_FragColor=vec4(c,1.);
}`
const film=`varying vec2 vUv;
uniform mat4 unproject,cam;
uniform float time,night,lightning,blow;
uniform vec2 px;
uniform sampler2D rgb,depth,bright,noiseTex,shafts;
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
vec3 curve(vec3 x){
 x=max(x,vec3(0.));
 return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);
}

// Disk of confusion in screen space. Contact shadows use the same camera depth
// so the rope, hands and shirt folds can occlude a moving lantern.
float eyeZ(vec2 uv){
 float z=texture2D(depth,uv).r*2.-1.;
 return 1./(unproject[2][3]*z+unproject[3][3]);
}
vec3 onDeck(vec2 uv,vec3 c,float z,float grain,float focus,vec3 v){
 vec2 p=vec2(px.x/px.y,1.);
 vec2 spin=vec2(cos(6.283*grain),sin(6.283*grain));
 mat2 rotateDisk=mat2(-.73737,.67549,-.67549,-.73737);
 float radius=min(.00387,.0056*abs(1.-focus/z));
 float ao=0.,sum=1.;
 float tag=texture2D(rgb,uv).a;
 float tissue=1.-smoothstep(.37,.59,tag);
 float hair=smoothstep(.55,.66,tag)*(1.-smoothstep(.81,.94,tag));
 vec3 soft=c;
 float amount=1.;
 vec3 acc=c;
 float s=clamp(.21/z,.005,.077);
 vec3 normal=normalize(cross(dFdx(v),dFdy(v)));
 for(int i=0;i<20;i++){
   float r=sqrt((float(i)+.5)/20.);
   spin=rotateDisk*spin;
   vec2 delta=spin*r*p;
   if(tissue+hair>.14&&i<13){
     vec4 t=texture2D(rgb,uv+delta*min(.0037,.0084/z));
     float k=exp(-9.2*abs(tag-t.a))*(1.-.66*r);
     soft+=t.rgb*k;
     amount+=k;
   }
   if(radius>.0009){
     vec2 q=uv+delta*radius;
     float d=eyeZ(q);
     float k=.035+.965*smoothstep(-.15,.025,d-z);
     if(z<focus)k=1.;
     acc+=texture2D(rgb,q).rgb*k;sum+=k;
   }
   vec2 u=uv+delta*(.092+.91*r)*s;
   float d=eyeZ(u);
   vec3 h=vec3((u*2.-1.)*vec2(unproject[0][0],unproject[1][1]),-1.)*d-v;
   float len=length(h);
   ao+=max(0.,dot(normal,h)/(len+.00001)-.063)*(1.-smoothstep(.01,.272,len));
 }
 vec3 base=mix(c,acc/sum,smoothstep(.00067,.00198,radius));
 vec3 diffuse=mix(base,soft/amount,vec3(.629,.451,.358)*tissue+hair*.623);
 return diffuse*max(.43,1.-(2.041-.41*tissue)*ao/20.);
}
void main(){
 vec2 uv=vUv;vec2 q=uv-.5;
 float grain=hash(gl_FragCoord.xy+floor(24.*time)*17.);
 float cloud=texture2D(noiseTex,uv*.78-vec2(.022,.11)*time).r;
 vec2 drift=vec2(cloud-.5,texture2D(noiseTex,uv*.7-.08*time).g-.5);
 uv+=drift*(.0009*night+.044*blow);
 float z=texture2D(depth,uv).r;
 vec4 vv=unproject*vec4(uv*2.-1.,z*2.-1.,1.);
 vec3 viewp=vv.xyz/vv.w;
 vec3 world=(cam*vec4(viewp,1.)).xyz;
 vec3 eye=cam[3].xyz;
 float d=length(viewp);
 vec3 rd=normalize(world-eye);
 vec3 col=texture2D(rgb,uv).rgb;
 vec3 bloom=texture2D(bright,uv).rgb;
 if(time>=5.84&&time<14.03){
   float focus=time<10.15?mix(4.424,2.861,(time-5.84)/4.31):mix(3.13,42.,smoothstep(11.1,12.9,time));
   if(time<11.95)col=onDeck(uv,col,-viewp.z,grain,focus,viewp);
   else col=mix(onDeck(uv,col,-viewp.z,grain,min(focus,3.24),viewp),col,smoothstep(11.95,12.48,time));
   col=mix(col,vec3(.057,.087,.14),.176*smoothstep(3.,20.,d));
   col+=.022*sqrt(bloom);
   col*=vec3(.853,.921,.977);
   float mistBlue=pow(max(0.,1.-clamp(dot(col,vec3(1.3,2.,1.)),0.,1.)),3.);
   col+=vec3(.0008,.0032,.0069)*mistBlue*(.4+.67*cloud);
   vec2 streak=vec2(uv.x-uv.y*.18,uv.y*.051);
   float water=texture2D(noiseTex,streak*1.24+vec2(.009, .131)*time).g;
   col+=vec3(.007,.013,.023)*pow(max(0.,water),3.)*(.151+smoothstep(1.9,7.3,d));
 }
 col+=bloom*.203;
 if(night<.5){
   if(time>16.6&&time<20.76){
     float flow=1.-smoothstep(.61,.999,texture2D(rgb,uv).a);
     if(flow>.01){
       vec3 shift=vec3(0.);
       vec2 v=vec2(.53,1.)*(.0044+.0041*cloud);
       for(int i=0;i<7;i++)shift+=texture2D(rgb,uv+v*((float(i)+grain)/6.-.52)).rgb;
       col=mix(col,shift*.142857,.657*flow);
     }
   }
   float haze=(1.-exp(-max(0.,d-28.)*.00334))*(1.-smoothstep(104.,174.,d));
   vec3 fog=vec3(.023,.047,.081)*(1.+lightning*.82);
   if(z>.99998)haze=0.;
   col=mix(col,fog,haze);
   float air=smoothstep(73.,155.,d)*(1.-smoothstep(132.,181.,d));
   if(z<.99998)col=mix(col,vec3(.031,.053,.087)*(1.+lightning*.87),air*.34);
   col*=1.045;
 }else{
   // Project the surface irradiance into the volume along slanting rays.
   vec2 p=world.xz*.044+world.y*vec2(.019,.006);
   float ca=texture2D(shafts,p+vec2(.017,.009)*time).r;
   ca+=texture2D(shafts,vec2(-p.y,p.x)*1.42+vec2(.012,-.013)*time).r;
   float tilt=abs(normalize(cross(dFdx(world),dFdy(world))).y);
   col*=vec3(.84,.899,.965)*(.94+ca*(.134+.25*tilt));
   float dist=min(d,72.);
   float pull=smoothstep(36.5,44.,time);
   col*=1.+pull*.38;
   float sun=pow(max(0.,dot(rd,normalize(vec3(-.35,.8,-.47)))),4.);
   vec3 fog=mix(vec3(.0004,.009,.018),vec3(.004,.067,.118),smoothstep(-.42,.87,rd.y))*(.77+.67*sun);
   vec3 transmit=exp(-dist*vec3(.07,.033,.025)*(1.-.36*pull))*(1.-smoothstep(43.+13.*pull,79.+25.*pull,d));
   float ceiling=1.-smoothstep(25.,53.,dist);
   transmit*=mix(1.,ceiling,smoothstep(-.046,.185,rd.y)*(1.-smoothstep(.19,.55,rd.y)));
   if(texture2D(rgb,uv).a<.35)transmit*=smoothstep(.217,.513,rd.y);
   col=mix(fog,col,transmit);
   float shaftsSum=0.,rays=0.;
   vec3 reach=normalize(vec3(-.48,1.,-.24));
   float angular=smoothstep(.03,.99,dot(rd,reach));
   for(int i=0;i<12;i++){
     vec3 c=eye+rd*dist*(float(i)+grain)/12.;
     vec2 u=(c.xz+c.y*vec2(.48,.24))*.010;
     float a=texture2D(noiseTex,u+.004*time).r;
     float b=texture2D(noiseTex,vec2(u.y,-u.x)*.68-.008*time).g;
     float stream=texture2D(shafts,u*.857+vec2(-.001,.002)*time).r;
     rays+=smoothstep(.42,.79,a*.78+b*.22)*(.53+.47*stream+.74*b);
     shaftsSum+=smoothstep(.42,.79,a*.68+b*.32)*(.42+.58*b);
   }
   col+=vec3(.043,.261,.288)*pow(shaftsSum/12.,1.74)*(1.-exp(-dist*.056))*(.36+1.18*sun);
   vec2 sp=(eye.xz+rd.xz*min(41.,dist*.84)+vec2(.57,.26)*(eye.y+rd.y*min(41.,dist*.84)))*.014;
   float beams=texture2D(noiseTex,sp+vec2(.003,.004)*time).r;
   col+=vec3(.014,.101,.117)*smoothstep(.51,.92,beams)*smoothstep(2.,31.,d)*(.14+.65*max(0.,rd.y));
   vec2 canopy=eye.xz+rd.xz*dist*.45+(eye.y+rd.y*dist*.45)*vec2(.48,.24);
   float bands=texture2D(noiseTex,canopy*.0083+vec2(.0021,.0013)*time).g;
   float column=smoothstep(.54,.93,.8*bands+.2*beams);
   float mist=smoothstep(2.,47.,dist)*(1.-.22*pull);
   col+=vec3(.035,.156,.186)*(pow(rays*.08333,2.69)+column*.41)*mist*(.33+1.23*angular+.58*sun);
   col*=1.24;
 }
 col=mix(col,vec3(.39,.645,.734)*(cloud+.52),blow);
 float vignette=1.-.81*dot(q,q);
 col=curve(col*vignette);
 float l=dot(col,vec3(.2126,.7152,.0722));
 col=mix(vec3(l),col,.954);
 col+=.00147*(grain-.5);
 gl_FragColor=vec4(max(col,vec3(0.)),1.);
 #include <colorspace_fragment>
}`
export function lens(renderer,U,cam){
  let target=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,depthTexture:new T.DepthTexture(1,1,T.UnsignedIntType),samples:0})
  const rt=()=>new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,depthBuffer:false})
  let small=rt(),temp=rt(),ortho=new T.OrthographicCamera(-1,1,1,-1,0,1)
  const params={...U,rgb:{value:target.texture},depth:{value:target.depthTexture},bright:{value:small.texture},px:{value:new T.Vector2()},cam:{value:cam.matrixWorld},unproject:{value:cam.projectionMatrixInverse},stepUV:{value:new T.Vector2()},image:{value:null}}
  const pass=fragmentShader=>new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:params,vertexShader:quad,fragmentShader,depthTest:false,depthWrite:false}))
  const down=pass(pre),spread=pass(blur),final=pass(film)
  function draw(obj,to){renderer.setRenderTarget(to);renderer.render(obj,ortho)}
  return {
    resize(w,h,aa){target.samples=aa;target.setSize(w,h);params.px.value.set(1/w,1/h)
      small.setSize(Math.ceil(w/4),Math.ceil(h/4));temp.setSize(small.width,small.height)},
    draw(scene){
      renderer.setRenderTarget(target);renderer.render(scene,cam)
      draw(down,small)
      params.stepUV.value.set(1.34/small.width,0);params.image.value=small.texture
      draw(spread,temp)
      params.stepUV.value.set(0,1.34/small.height);params.image.value=temp.texture
      draw(spread,small)
      draw(final,null)
    }
  }
}
