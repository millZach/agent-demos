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
 col+=bloom*.184;
 if(night<.5){
   float haze=(1.-exp(-max(0.,d-28.)*.00383))*(1.-smoothstep(480.,531.,d));
   vec3 fog=vec3(.023,.047,.081)*(1.+lightning*.82);
   if(z>.99998)haze=0.;
   col=mix(col,fog,haze);
   float air=smoothstep(131.,352.,d)*(1.-smoothstep(428.,509.,d));
   if(z<.99998)col=mix(col,vec3(.074,.118,.175)*(1.+lightning*1.37),air*.73);
   col*=1.045;
 }else{
   // Project the surface irradiance into the volume along slanting rays.
   vec2 p=world.xz*.044+world.y*vec2(.019,.006);
   float ca=texture2D(shafts,p+vec2(.017,.009)*time).r;
   ca+=texture2D(shafts,vec2(-p.y,p.x)*1.42+vec2(.012,-.013)*time).r;
   float tilt=abs(normalize(cross(dFdx(world),dFdy(world))).y);
   col*=vec3(.84,.899,.965)*(.94+ca*(.134+.25*tilt));
   float dist=min(d,110.);
   float pull=smoothstep(36.5,44.,time);
   col*=1.+pull*.38;
   float sun=pow(max(0.,dot(rd,normalize(vec3(-.35,.8,-.47)))),4.);
   vec3 fog=mix(vec3(.0004,.009,.018),vec3(.004,.067,.118),smoothstep(-.42,.87,rd.y))*(.77+.67*sun);
   vec3 transmit=exp(-dist*vec3(.07,.033,.025)*(1.-.36*pull))*(1.-smoothstep(53.,110.,dist));
   col=mix(fog,col,transmit);
   float shaftsSum=0.;
   for(int i=0;i<12;i++){
     vec3 c=eye+rd*dist*(float(i)+grain)/12.;
     vec2 u=(c.xz+c.y*vec2(.48,.24))*.010;
     float a=texture2D(noiseTex,u+.004*time).r;
     float b=texture2D(noiseTex,vec2(u.y,-u.x)*.68-.008*time).g;
     shaftsSum+=smoothstep(.49,.83,a*.68+b*.32)*(.42+.58*b);
   }
   col+=vec3(.032,.18,.204)*pow(shaftsSum/12.,1.74)*(1.-exp(-dist*.056))*(.36+1.18*sun);
   vec2 sp=(eye.xz+rd.xz*min(41.,dist*.84)+vec2(.57,.26)*(eye.y+rd.y*min(41.,dist*.84)))*.014;
   float beams=texture2D(noiseTex,sp+vec2(.003,.004)*time).r;
   col+=vec3(.014,.101,.117)*smoothstep(.51,.92,beams)*smoothstep(2.,31.,d)*(.14+.65*max(0.,rd.y));
   col*=1.23;
 }
 col=mix(col,vec3(.39,.645,.734)*(cloud+.52),blow);
 float vignette=1.-.81*dot(q,q);
 col=curve(col*vignette);
 float l=dot(col,vec3(.2126,.7152,.0722));
 col=mix(vec3(l),col,.954);
 col+=.0036*(grain-.5);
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
