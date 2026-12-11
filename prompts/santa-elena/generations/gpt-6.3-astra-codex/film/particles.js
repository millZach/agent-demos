import {T,V,rng,group,PI,tau,sin,cos,abs,exp} from './kit.js'
const common=`
uniform float time, night, lightning, viewHeight;
uniform sampler2D noiseTex;
varying float opa, type, seed;
varying vec3 tint;
`
const vertex=common+`
attribute vec4 data;
uniform float mode;
uniform vec3 hull;
const vec2 D=vec2(.553,-.8332);
const vec2 L=vec2(.8332,.553);
void main(){
 vec4 r=data;
 vec3 p=position;
 float t=time;
 float life=fract(r.x+t*(.39+r.y*.34));
 float size=0.;
 opa=0.;type=mode;seed=r.y;
 tint=vec3(.52,.665,.78)*(1.+lightning);
 if(mode<.5){
    // Wind tears off the rising lip. Each droplet follows a ballistic arc.
    float x=position.x*119.;
    float a=t-life*1.32;
    float k=1.4*sin(.15*x+.83*a)+.68*sin(.37*x-a*1.23)+.41*sin(.78*x+a);
    float curl=smoothstep(13.,19.68,a);
    float y=(29.+k*1.15+1.32*sin(.088*x-a))-smoothstep(18.1,20.43,a)*8.;
    vec2 loc=L*x+D*((20.03-a)*9.25+2.-k-5.-10.2*curl+3.3-life*(13.+15.*r.y));
    p=vec3(loc.x,y+life*(r.z*10.+2.)-life*life*(13.+r.w*17.)-1.1,loc.y);
    size=(.075+r.w*r.w*2.41)*(.43+life);
    opa=.41*smoothstep(9.5,13.6,t)*(1.-life)*smoothstep(0.,.09,life);
 }else if(mode<1.5){
    // Foam bursts at the stem, then spreads out into the wake.
    float s=position.z>0.?1.:-1.;
    float x=18.-life*17.-pow(r.z,2.)*34.;
    float z=5.36*(1.-pow(clamp(x/20.,0.,1.),3.55))+max(0.,-x*.18);
    float phase=exp(-.1*(x-14.)*(x-14.));
    float y=.38+.82*sin(1.23*t+x*.179-s*z*.071-.3)+.77*sin(1.54*t-.046*x-s*z*.27+.73)+.49*sin(2.11*t+.32*x-s*.31*z+1.72);
    float jump=(.72+phase*3.2)*(1.+.55*sin(3.22*t));
    p=vec3(x,y+4.*life*(1.-life)*jump*r.w-.84*life,s*(z+life*(.4+4.15*r.y)));
    opa=min(1.,(1.-life)*.27)*smoothstep(0.,.09,life);
    size=.056+.88*r.y*r.y+.64*life;
 }else if(mode<2.5){
    float a=clamp((t-18.86-r.y*1.82)*.74,0.,1.);
    p=vec3(position.x*17.+5.,(1.+r.w*24.)*4.*a*(1.-a)+position.y*8.,position.z*7.+a*23.-7.);
    size=(.15+1.65*r.z*r.z+2.4*a);
    opa=.21*smoothstep(.0,.24,a)*(1.-smoothstep(.59,1.,a));
 }else if(mode<3.5){
    // Trapped air streams from the descending wreck.
    float a=fract(r.x+t*(.067+r.y*.118));
    float x=position.x*25.;
    float y=hull.y+1.5+a*27.+position.y*3.5;
    p=vec3(x+1.17*sin(2.*t+r.w*25.+a)+a*3.8,y,position.z*10.+1.7*cos(t*2.13+r.z*45.)+a*3.);
    size=.034+.26*pow(r.z,4.);
    opa=smoothstep(0.,.06,a)*(1.-smoothstep(.76,1.,a))*(1.-.87*smoothstep(27.,35.,t));
    if(y>0.)opa=0.;
    tint=vec3(.55,.91,1.);
 }else if(mode<4.5){
    p=position*vec3(57.,23.,57.)+vec3(2.*sin(t*.47+r.z*15.),-19.+sin(r.x*18.+t*.65),(t-28.)*.29);
    opa=.13+r.x*.33;size=.012+r.w*r.y*.067;tint=vec3(.54,.88,.93);
 }else if(mode<5.5){
    float s=position.x>0.?1.:-1.;
    float a=max(0.,t-(s<0.?32.17:29.57)-1.82*r.z);
    p=vec3(s*13.+position.x*8.+(r.x-.5)*(14.+a*1.7),-36.9+(1.-exp(-a*.79))*(2.1+4.*r.y)-.24*a,position.z*(6.7+a*.79)+s*3.);
    size=(1.15+.54*a+r.w*4.35);
    opa=.28*smoothstep(0.,.56,a)*(1.-smoothstep(3.5,8.74,a));
    tint=mix(vec3(.039,.062,.046),vec3(.092,.099,.081),r.w);
 }else{
    float a=fract(r.x+t*.19);
    p=cameraPosition+vec3(position.x*12.,(a-.5)*24.,position.z*13.);
    size=.045+r.z*r.z*.334;opa=(1.-smoothstep(21.7,25.6,t))*.79;
    tint=vec3(.44,.78,.89);type=3.;
 }
 vec4 mv=viewMatrix*vec4(p,1.);
 float d=-mv.z;
 gl_Position=projectionMatrix*mv;
 gl_PointSize=clamp(.5*viewHeight*size*projectionMatrix[1][1]/max(d,.25),1.,viewHeight*.63);
 opa*=smoothstep(.53,2.35,d);
 if(d<.25||opa<.002)gl_Position=vec4(2.,2.,2.,1.);
}`
const frag=common+`
void main(){
  vec2 q=gl_PointCoord-.5;
  float r=length(q)*2.;
  if(r>1.)discard;
  float a=opa;
  vec3 c=tint;
  if(type>2.5&&type<3.5){
    float edge=smoothstep(.64,.94,r),glint=exp(-93.*dot(q+vec2(.17,.236),q+vec2(.17,.236)));
    a*=(.089+.65*edge+glint)*(1.-smoothstep(.84,1.,r));
    c*=.6+edge*.52+glint*1.5;
  }else if(type>3.5&&type<4.5){
    a*=1.-smoothstep(.28,1.,r);
  }else{
    vec2 uv=q*.224+seed;
    vec2 f=texture2D(noiseTex,uv+vec2(.03,-.026)*time).rg;
    float n=f.x*.64+f.y*.36+.23*texture2D(noiseTex,3.22*uv+f.xy*.11+time*.05).r;
    float wisps=smoothstep(.38,.84,n+.33*(texture2D(noiseTex,uv*9.).x-.5));
    a*=pow(1.-r*r,1.56)*wisps;
    c*=.65+.47*n;
  }
  gl_FragColor=vec4(c,a);
}`
export function particles(scene,U){
  const r=rng(14549),arr=[]
  U.viewHeight={value:720};U.hull={value:V()}
  for(let [mode,n] of [19500,6250,7700,4200,8850,900,1790].entries()){
    let g=new T.BufferGeometry(),p=[],a=[]
    for(let j=0;j<n;j++){
      p.push(r()*2-1,2*r()-1,r()*2-1);a.push(r(),r(),r(),r())
    }
    g.setAttribute('position',new T.Float32BufferAttribute(p,3))
    g.setAttribute('data',new T.Float32BufferAttribute(a,4))
    let mat=new T.ShaderMaterial({vertexShader:vertex,fragmentShader:frag,uniforms:{...U,mode:{value:mode}},transparent:true,depthWrite:false})
    let o=new T.Points(g,mat);o.frustumCulled=false;o.renderOrder=mode===5?1:2;scene.add(o);arr.push(o)
  }
  const geo=new T.BufferGeometry(),pos=[],offset=[]
  for(let j=0;j<7700;j++){
    let a=r(),b=r(),c=r(),len=.21+r()*.43
    pos.push(a,b,c,a,b,c);offset.push(0,len)
  }
  geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('offset',new T.Float32BufferAttribute(offset,1))
  const rain=new T.LineSegments(geo,new T.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,
    vertexShader:`uniform float time;attribute float offset;varying float a;
    void main(){
      vec3 wind=vec3(-9.,-28.,5.);
      vec3 center=cameraPosition;
      vec3 span=vec3(47.,32.,47.);
      vec3 p=mod(position*span+wind*time-center,span)-span*.5+center+wind*offset*.023;
      float d=distance(p,center);
      a=(1.-smoothstep(13.,25.,d))*smoothstep(.48,2.3,d)*(.112+position.x*.154)*(offset>0.?1.:.05);
      gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
    }`,
    fragmentShader:`uniform float lightning;varying float a;void main(){gl_FragColor=vec4(vec3(.37,.55,.71)*(1.+lightning),a);}`}))
  rain.frustumCulled=false;rain.renderOrder=4;scene.add(rain)
  return (t,y,h)=>{
    U.hull.value.y=y;U.viewHeight.value=h
    rain.visible=t<20.76
    arr.forEach((o,i)=>o.visible=[t>9&&t<20.76,t<20.76,t>18.2&&t<20.76,t>=20.76,t>=20.76,t>=29.57,t>=20.76&&t<25.6][i])
  }
}
