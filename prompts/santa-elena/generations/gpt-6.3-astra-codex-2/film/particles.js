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
 tint=vec3(.43,.584,.756)*(1.+lightning);
 if(mode<.5){
    // Wind tears off the rising lip. Each droplet follows a ballistic arc.
    float x=position.x*101.;
    float a=t-life*1.68;
    float k=1.04*sin(.076*x+.59*a)+.34*sin(.32*x-a*.98)+.15*sin(.81*x+a)+2.8*sin(.087*x+.19*a)+2.4*cos(.054*x-.16*a);
    float onset=a+.59*sin(.098*x+.08*a)+.4*cos(.194*x)+.014*x;
    float roll=smoothstep(12.,18.8,onset),crash=smoothstep(16.75,20.86,onset);
    float y=(29.6+.69*k+2.27*sin(.061*x-.46*a)+2.45*sin(.029*x+1.3))*.893+roll*4.45-.31-10.8*crash;
    vec2 loc=L*(x-6.*life)+D*((20.15-a)*9.25+9.76*smoothstep(14.,18.99,a)-4.-k-3.5-7.8*roll-.53*(3.5+roll*5.2+crash*5.3)-life*(10.+r.y*24.));
    float gust=.56+.44*sin(.31*x-time*1.27);
    p=vec3(loc.x,y+life*(r.z*(9.+14.*gust)+1.)-life*life*(15.+r.w*17.)-1.,loc.y);
    size=(.039+pow(r.w,4.)*4.6)*(.48+life*1.91);
    opa=mix(.45,.036,smoothstep(.1,1.2,size))*(.56+gust)*smoothstep(10.2,13.6,t)*(1.-life)*smoothstep(0.,.071,life);
     // The pitching lip sheds windblown sheets before the main strike.
    if(position.y>-.21){
      x=position.x*59.;
      a=t-life*1.09;
      k=1.04*sin(.076*x+.59*a)+.34*sin(.32*x-a*.98)+.15*sin(.81*x+a)+2.8*sin(.087*x+.19*a)+2.4*cos(.054*x-.16*a);
      onset=a+.59*sin(.098*x+.08*a)+.4*cos(.194*x)+.014*x;
      roll=smoothstep(12.,18.8,onset);crash=smoothstep(16.75,20.86,onset);
      float eddy=.59*sin(x*.89-.18+a)+.34*cos(1.51*x-.7*a)+.214*sin(2.66*x+a*1.15);
      float lobe=.42*eddy+.35*sin(.52*x-.68*a)+.34*sin(.379*x+.66*a)+.071*sin(5.76*x+.62*a);
      float h=(29.6+.69*k+2.27*sin(.061*x-.46*a)+2.45*sin(.029*x+1.3))*.975+3.66*roll-.66-17.86*crash;
      float spread=.15+.85*crash;
      h+=2.21*lobe*spread;
      loc=L*(x+eddy*spread-5.1*life*r.w)+D*((20.15-a)*9.25+9.76*smoothstep(14.,18.99,a)-1.14-k-3.77-6.62*roll-(3.44+roll*5.2+crash*5.3)+(1.74*lobe-1.1)*spread-life*(12.+16.*r.y)-.94*r.z);
      p=vec3(loc.x,h+(r.w-.5)*3.+life*(r.z*7.-1.)-life*life*(9.+r.w*15.),loc.y);
      size=.064+pow(r.z,3.)*(2.61+5.8*life);
      opa=mix(.46,.042,smoothstep(.094,1.09,size))*(1.-smoothstep(.34,1.,life))*smoothstep(.0,.093,life)*smoothstep(15.,18.9,onset);
      opa*=(.218+.889*smoothstep(4.,22.,abs(x))+.49*smoothstep(19.46,20.1,t))*(.69+2.31*(1.-smoothstep(.13,.5,life)));
      tint*=.49+.51*r.y;
    }
 }else if(mode<1.5){
    // Foam bursts at the stem, then spreads out into the wake.
    float s=position.z>0.?1.:-1.;
    float x=18.-life*17.-pow(r.z,2.)*34.;
    float z=5.36*(1.-pow(clamp(x/20.,0.,1.),3.55))+max(0.,-x*.18);
    float phase=exp(-.1*(x-14.)*(x-14.));
    float y=-.04+2.16*sin(1.14*t+x*.111-s*z*.044-.3)+1.32*sin(1.34*t-.029*x-s*z*.168+.73)+.48*sin(1.92*t+.249*x-s*.243*z+1.72);
    y+=.87*sin(.997*t-.075*x-.057*s*z-1.56)+.328*sin(2.18*t+.142*x-.466*s*z+1.59);
    float jump=(.56+phase*2.69)*(1.+.55*sin(3.22*t));
    p=vec3(x,y+4.*life*(1.-life)*jump*r.w-.84*life,s*(z+life*(.4+4.15*r.y)));
    if(position.x<-.061 && t>16.7){
      float shock=smoothstep(16.7,19.28,t);
      p.y+=shock*(1.36+life*(1.-life)*(7.36+6.*r.y));
      p.x-=shock*(.63+life*7.36);
    }
    size=.036+pow(r.y,3.)*1.26+1.19*life;
    opa=mix(.34,.036,smoothstep(.08,.68,size))*(1.-life)*smoothstep(0.,.09,life);
 }else if(mode<2.5){
    float a=clamp((t-18.961-r.y*1.734)*.71,0.,1.);
    p=vec3(position.x*16.89+9.4,(1.+r.w*18.2)*4.*a*(1.-a)+position.y*8.,position.z*7.+a*23.-7.);
    size=.062+pow(r.z,5.)*(2.86+4.09*a);
    opa=mix(.421,.017,smoothstep(.09,1.29,size))*smoothstep(.0,.25,a)*(1.-smoothstep(.59,1.,a));
 }else if(mode<3.5){
    // Trapped air streams from the descending wreck.
    float a=fract(r.x+t*(.067+r.y*.118));
    float x=position.x*25.;
    float y=hull.y+1.5+a*27.+position.y*3.5;
    p=vec3(x+1.17*sin(2.*t+r.w*25.+a)+a*3.8,y,position.z*10.+1.7*cos(t*2.13+r.z*45.)+a*3.);
    size=.024+.164*pow(r.z,5.);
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
    vec2 uv=q*mat2(.357,.101,-.101,.357)+seed;
    vec2 f=texture2D(noiseTex,uv+vec2(.03,-.026)*time).rg;
    float n=f.x*.64+f.y*.36+.23*texture2D(noiseTex,3.22*uv+f.xy*.11+time*.05).r;
    float wisps=smoothstep(.38,.84,n+.33*(texture2D(noiseTex,uv*9.).x-.5));
    a*=pow(1.-r*r,1.07)*wisps;
    c*=.65+.47*n;
  }
  gl_FragColor=vec4(c,a);
}`
export function particles(scene,U){
  const r=rng(14549),arr=[]
  U.viewHeight={value:720};U.hull={value:V()}
  for(let [mode,n] of [62400,17600,14200,4200,8850,900,1790].entries()){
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
  for(let j=0;j<24500;j++){
    let a=r(),b=r(),c=r(),len=.164+r()*.642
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
      float gust=.58+.27*sin(p.z*.26+time*1.49)+.18*cos(p.x*.3-p.z*.17+time);
      a=(1.-smoothstep(7.,25.,d))*smoothstep(.85,3.13,d)*(.041+position.x*.143)*gust*(offset>0.?1.:.022);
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
