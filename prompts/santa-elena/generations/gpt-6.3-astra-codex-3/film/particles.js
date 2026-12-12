import {T,V,rng,group,PI,tau,sin,cos,abs,exp} from './kit.js'
import {crest} from './breaker.js'
const common=`
uniform float time, night, lightning, viewHeight;
uniform sampler2D noiseTex;
varying float opa, type, seed;
varying vec3 tint;
`
const vertex=common+`
attribute vec4 data;
uniform float mode;
uniform vec3 hull,touch[3];
${crest}
void main(){
 vec4 r=data;
 vec3 p=position;
 float t=time;
 float life=fract(r.x+t*(.39+r.y*.34));
 float size=0.;
 opa=0.;type=mode;seed=r.y;
 tint=vec3(.43,.584,.756)*(1.+lightning);
 if(mode<.5){
    bool breaking=position.y>-.025;
    float l=position.x*(breaking?57.:94.);
    float dt=life*(breaking?1.11:1.64);
    float a=t-dt,h,foam;
    float roll=rollTime(l,a);
    float drop=smoothstep(-1.84,.57,roll);
    float s=breaking?(1.94+position.z*2.48):mix(.44,4.13,r.x)+9.61*drop;
    p=front(l,s,a,h,foam);
    vec2 wind=-(D*(10.84+r.y*9.62+5.84*drop)+L*(.57+r.w*5.3));
    p.xz+=dt*wind;
    float plume=smoothstep(.14,.85,.503+.28*cos(.46*l+1.69*t)+.27*sin(.89*l-1.84*t));
    p.y+=(r.z-.41)*1.36+dt*((breaking?4.17:5.46)*(1.+.81*plume)*r.z-3.2*drop-(breaking?6.7:1.4)*drop)-5.2*dt*dt;
    size=.045+pow(r.w,4.2)*(breaking?2.81:3.56)*(.53+life*2.63);
    opa=mix(.52,.028,smoothstep(.08,1.2,size))*(.43+1.39*plume)*smoothstep(9.83,13.2,t)*(1.-life)*smoothstep(0.,.069,life);
    if(breaking)opa*=smoothstep(-3.31,-.19,roll)*(.083+.126*plume);
    else opa*=.729*(1.-.49*drop);
    // Transition coarse distant spindrift to a much finer mist blowing
    // across the top of the face as the camera comes inside the curl.
    float closeup=smoothstep(16.99,18.71,t);
    float crown=sin(l*.234+t*.62)+.61*sin(.624*l+.73*t);
    if(closeup>.05){
      float drift=mix(.184,.917,smoothstep(-.14,.87,crown));
      opa*=mix(1.,mix(.053,.641,smoothstep(1.18,4.35,size))*drift,closeup);
      if(size>1.39)size*=1.+closeup*.46;
    }
    tint*=.59+.51*r.y;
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
    // The first bore hits the foredeck, followed by the weather rail and aftercastle.
    float x=position.x*21.;
    float age=t-(19.58-.033*x+.095*sin(.54*x))-.926*r.y;
    float a=clamp(age*.736,0.,1.);
    float plume=.6+.4*sin(x*.682+t*2.08);
    float lift=2.73+8.65*plume*r.w;
    p=vec3(x-4.71*a,1.86- .18*x+lift*4.*a*(1.-a)+position.y*3.19,position.z*4.46+a*17.56-3.91);
    size=.039+pow(r.z,3.74)*(2.51+2.73*a);
    opa=(.24+.98*plume)*mix(.48,.027,smoothstep(.12,1.1,size))*smoothstep(.0,.13,a)*(1.-smoothstep(.56,.99,a));
    tint*=.64+.74*r.y;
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
    opa=.14+r.x*.4;size=.008+r.w*r.y*.084;tint=vec3(.54,.88,.93);
 }else if(mode<5.5){
    float s=position.x>0.?1.:-1.;
    float a=max(0.,t-(s<0.?32.17:29.57)-1.82*r.z);
    p=vec3(s*13.+position.x*8.+(r.x-.5)*(14.+a*1.7),-36.9+(1.-exp(-a*.79))*(2.1+4.*r.y)-.24*a,position.z*(6.7+a*.79)+s*3.);
    size=(1.15+.54*a+r.w*4.35);
    opa=.28*smoothstep(0.,.56,a)*(1.-smoothstep(3.5,8.74,a));
    tint=mix(vec3(.039,.062,.046),vec3(.092,.099,.081),r.w);
 }else if(mode>9.5){
    // Wind tears mist from localized ridges. An aerosol layer hangs over
    // the water while small drops run forward and down under gravity.
    float l=position.x*87.;
    float a=rollTime(l,t),h,foam;
    float jet=.47+.279*sin(.32*l+t*.67)+.167*cos(l*.84-t*1.166)+.174*sin(l*1.41+t*.56);
    bool top=r.z<.24;
    float s=top?9.91+5.29*position.y:2.87+2.21*position.y;
    float u=fract(r.x+t*(.67+r.w*.69)),dt=u*(1.08+.37*r.y);
    p=front(l,s,t-.018*dt,h,foam);
    if(!top)p.xz-=D*(1.73+1.35*r.x);
    p.xz+=dt*(D*(top?(1.1+r.y*7.14):(-4.93-r.w*2.76))+L*(.68+4.27*r.z));
    p.y+=.84*position.z+dt*(top?(2.48+4.837*jet+1.47*r.x):-(2.17+7.21*r.w))-5.3*dt*dt;
    size=.023+.134*r.w+pow(r.y,4.14)*(top?4.91:4.34)*(.74+u);
    tint=vec3(.33,.49,.61)*(.28+.72*r.w)*(1.+lightning);
    opa=mix(.229,.039,smoothstep(.17,.91,size))*smoothstep(.015,.21,u)*(1.-smoothstep(.313,1.,u));
    opa*=smoothstep(-2.18,-.931,a)*(.71+1.62*smoothstep(.18,.91,jet))*(top?1.:1.43);
 }else if(mode>8.5){
    // A falling yard throws a fan of water back up along its length.
    int j=position.z<-.32?0:position.z<.36?1:2;
    vec3 hit=touch[j];
    float age=fract(1.01*t+r.x+.26*r.z);
    float force=(1.-smoothstep(1.54,8.9,hit.y))*smoothstep(19.31,19.78,t);
    float gust=.56+.42*sin(1.134*position.x+1.89*float(j)+t);
    p=vec3(hit.x+position.x*(3.31+2.74*age),1.36+position.y*1.71,hit.z+1.71*position.x+r.w*2.39);
    p+=vec3(-2.84*age,4.*age*(1.-age)*(.481+gust*6.84)*r.y,age*(1.56+4.61*r.z));
    size=.023+pow(r.w,3.96)*(1.51+2.01*age);
    opa=force*(1.-smoothstep(.38,.97,age))*smoothstep(.011,.14,age)*mix(.134,.024,smoothstep(.047,.88,size));
    tint*=.29+.51*r.y;
 }else if(mode>7.5){
    // The falling curtain accelerates away from the plunging section.
    float l=position.x*42.;
    float a=rollTime(l,t);
    float h,foam;
    float age=fract(t*(.95+r.w*.74)+r.x);
    float dt=age*(.274+.457*r.w);
    float s=1.83+position.y*5.81;
    p=front(l,s,t-.098*dt,h,foam);
    float jet=.61+.32*cos(2.66*l+1.68*t)+.204*sin(l*.891-.39*t)+.135*sin(6.1*l+t);
    p.xz-=D*(1.54+dt*(1.83+r.z*4.1)+1.63*position.z)-L*dt*(4.11*r.z-3.76);
    p.y+=(r.z-.443)*2.36-dt*(3.21+6.69*jet+2.64*r.y)-4.94*dt*dt;
    if(p.y<2.8){p.y=2.8+(.43+r.y)*abs(p.y-2.8)*.75;p.xz-=D*(.86+r.x*1.92);}
    size=.014+.63*pow(r.y,2.86)+.371*r.w*age;
    opa=smoothstep(-2.48,-1.08,a)*(1.-smoothstep(.14,.75,a))*(1.-smoothstep(.14,1.,age))*(.27+.44*jet)*(.821+.441*sin(.449*l-.947*t)+.231*cos(.77*l+1.39*t));
    opa*=mix(.236,.041,smoothstep(.005,.867,size))*smoothstep(0.,.032,age);
    tint*=.238+.513*r.z;
    float zone=.513+.316*sin(l*.242-.21*t)+.24*sin(.87*l-2.*t)+.122*sin(l*2.63+1.35*t);
    opa*=.023+.836*smoothstep(.37,.96,zone);
    size*=.39+.68*smoothstep(.23,.94,zone);
 }else if(mode>6.5){
    // Aerosol and broken streamers coming off the upwind and lower edges.
    bool top=position.z>.1;
    float l=position.x*54.;
    float a=rollTime(l,t);
    float pitch=smoothstep(-3.37,.13,a),h,foam;
    float squall=.49+.19*sin(l*.52+t*1.65)+.16*sin(1.39*l-.876*t)+.13*cos(.21*l+t);
    float dt=life*(.68+.33*r.w);
    float s=top?1.4+pitch*15.1+2.9*position.y:3.46+1.87*position.y;
    p=front(l,s,t-.07*dt,h,foam);
    float contact=top?1.:smoothstep(-2.57,-.75,a)*(1.-smoothstep(.13,1.36,a));
    p.xz-=D*(1.33+dt*(1.54+r.w*2.53)+.16*position.z)+L*dt*(3.26*r.z+.24);
    p.y+=(r.z-.37)*2.24+dt*(top?(1.39+5.64*squall)*r.y:-(3.18+8.51*squall)*r.y)-4.31*dt*dt;
    size=(.023+pow(r.w,3.22)*(1.11+1.29*dt))*(top?1.12:.943);
    if(!top){
      p.xz+=vec2(-.89,.73)*dt*(2.21+4.92*r.z);
      p.y+=dt*(3.42+5.73*r.x)+.38*sin(t+l*3.84);
    }
    float plume=top?smoothstep(-5.8,-3.,a):smoothstep(-3.97,-.72,a);
    float cluster=smoothstep(.31,.79,squall+.135*cos(l*.62-.36*t));
    opa=(.117+.831*cluster)*contact*mix(.37,top?.023:.029,smoothstep(.09,1.39,size))*plume*(.5+squall)*smoothstep(0.,.086,dt)*(1.-smoothstep(.23,1.,life));
    tint*=.408+.649*r.y;
    float closeup=smoothstep(17.21,18.82,t);
    opa*=1.-(top?.84:.72)*closeup;
    size*=1.-.37*closeup;
    opa*=(.24+.692*smoothstep(.12,.961,.533+.373*sin(.266*l+.491*t)+.178*cos(.714*l+.33*t)))*(.72+.27*cos(.43*l+1.72*a));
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
    if((type>7.5&&type<8.5)||type>9.5){
      q.x=(q.x-(.078+.246*seed)*q.y)*1.68;
      r=length(q)*2.;
      if(r>1.)discard;
    }
    vec2 uv=q*mat2(.357,.101,-.101,.357)+seed;
    vec2 f=texture2D(noiseTex,uv+vec2(.03,-.026)*time).rg;
    float n=f.x*.64+f.y*.36+.23*texture2D(noiseTex,3.22*uv+f.xy*.11+time*.05).r;
    float wisps=smoothstep(.38,.84,n+.33*(texture2D(noiseTex,uv*9.).x-.5));
    a*=pow(1.-r*r,1.07)*wisps;
    c*=.65+.47*n;
  }
  gl_FragColor=vec4(c,a);
}`
export function particles(scene,U,stern){
  const r=rng(14549),arr=[]
  U.viewHeight={value:720};U.hull={value:V()}
  for(let [mode,n] of [79400,22400,26400,5500,17450,900,1790,63400,93700,21300,54900].entries()){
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
      a=(1.-smoothstep(7.,25.,d))*smoothstep(.85,3.13,d)*(.057+position.x*.139)*(time>5.84&&time<14.03?3.46:1.)*gust*(offset>0.?1.:.022);
      gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
    }`,
    fragmentShader:`uniform float lightning;varying float a;void main(){gl_FragColor=vec4(vec3(.37,.55,.71)*(1.+lightning),a);}`}))
  rain.frustumCulled=false;rain.renderOrder=4;scene.add(rain)
  // Salt water blows in over the gunwale, struck gold where it crosses
  // the hanging lamp. Below it, individual raindrops rebound off the planks.
  const deckDrops=new T.BufferGeometry(),rand=[]
  for(let i=0;i<18930;i++)rand.push(r(),r(),r())
  deckDrops.setAttribute('position',new T.Float32BufferAttribute(rand,3))
  const spray=new T.Points(deckDrops,new T.ShaderMaterial({
    uniforms:U,transparent:true,depthWrite:false,
    vertexShader:`
    uniform float time,viewHeight;
    varying float opacity;
    varying vec3 lit;
    void main(){
      float salt=fract(position.x*112.13+position.y*355.13);
      float cycle=fract(time*(.836+.91*salt)+position.z);
      bool mist=position.x<.535;
      float wind=.56+.24*sin(time*1.97+position.y*7.1)+.14*cos(time*4.1+position.y*19.);
      float x=-9.+11.*position.y;
      vec3 p=vec3(x,4.22+1.4*pow(max(0.,-x/19.),2.4),.17+4.5*salt);
      float size=.003+fract(position.x*392.)*.017;
      opacity=.51*(1.-cycle)*smoothstep(.0,.14,cycle);
      if(mist){
        float spread=position.x/.535;
        float drift=cycle*(3.1+4.17*spread);
        p.x+=1.48-drift;
        p.y+=1.22+wind*.76+spread*.42+cycle*(.39+1.45*salt)-cycle*cycle*2.84;
        p.z=5.4-.76*drift-.94*salt;
        float cloud=pow(fract(position.x*1765.8),8.);
        size=.005+.01*salt+cloud*(.33+cycle);
        opacity*=mix(.31,.019,smoothstep(.009,.074,size))*(.38+wind*wind*3.6)*smoothstep(.0,.28,cycle);
      }else{
        p.y+=.498*cycle*(1.-cycle)*salt;
        p.x-=.2*cycle;
        size*=.69;
        opacity*=.57;
      }
      vec4 eye=modelViewMatrix*vec4(p,1.);
      opacity*=smoothstep(.8,2.,-eye.z)*smoothstep(4.194,4.37,p.y);
      float heat=exp(-length(p-vec3(.08,6.51,.95))*.653);
      lit=mix(vec3(.248,.416,.573),vec3(2.46,1.48,.876),heat);
      gl_Position=projectionMatrix*eye;
      gl_PointSize=clamp(viewHeight*.5*size*projectionMatrix[1][1]/max(.001,-eye.z),1.,212.);
    }`,
    fragmentShader:`
    varying float opacity;
    varying vec3 lit;
    void main(){
      vec2 uv=gl_PointCoord-.5;
      float s=max(0.,1.-dot(uv,uv)*4.);
      gl_FragColor=vec4(lit,opacity*s*s);
    }`}))
  spray.renderOrder=3;spray.frustumCulled=false;stern.add(spray)
  return (t,y,h)=>{
    spray.visible=t>5.84&&t<10.15
    U.hull.value.y=y;U.viewHeight.value=h
    rain.visible=t<20.76
    arr.forEach((o,i)=>o.visible=[t>9&&t<20.76,t<20.76,t>18.2&&t<20.76,t>=20.76,t>=20.76,t>=29.57,t>=20.76&&t<25.6,t>12.15&&t<20.76,t>16.4&&t<20.76,t>19.32&&t<20.76,t>17.1&&t<20.76][i])
  }
}
