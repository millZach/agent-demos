import {T,V,mesh,group,line,PI,tau,cos,sin,abs,exp,max,min,rng,ease,surface} from './kit.js'
const header=`
uniform float time, lightning, sea, night, blow;
uniform sampler2D noiseTex,rippleTex;
varying vec3 wPos;
const vec2 D=vec2(.553,-.8332);
const vec2 L=vec2(.8332,.553);
const vec3 sun=vec3(-.29,.36,-.885);
float sq(float a){return a*a;}
float turb(vec2 p){return texture2D(noiseTex,p).r;}
float detail(vec2 p){return texture2D(noiseTex,p).g;}
float cells(vec2 p){return texture2D(noiseTex,p).b;}
float ridge(float l){return 1.4*sin(.15*l+.83*time)+.68*sin(.37*l-time*1.23)+.41*sin(.78*l+time);}
`
const skyVert=`varying vec3 wPos;
void main(){
  wPos=position;
  gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
  gl_Position.z=gl_Position.w*.99999;
}`
const skyFrag=header+`
float density(vec2 p){
  float warp=turb(p*.423);
  return .66*turb(p+.058*warp)+.27*detail(p*1.341)+.07*turb(p*6.53);
}
void main(){
  vec3 rd=normalize(wPos);
  float y=max(rd.y,0.), d=dot(rd,sun);
  vec3 low=vec3(.071,.11,.168), high=vec3(.009,.021,.055);
  float glint=pow(max(d,0.),6.);
  vec3 sky=mix(low,high,smoothstep(.0,.71,y)) + (.125*glint+.585*pow(max(0.,d),155.))*vec3(.82,.91,1.);
  vec2 wind=vec2(-.006,.0023)*time;
  float through=1.;
  vec3 layer=vec3(0.);
  // Fold several advected cloud strata through the line of sight.
  for(int i=0;i<7;i++){
    float f=float(i)/6.;
    vec2 p=(rd.xz/(y+.15))*(.183+.072*f)+wind+vec2(.06,.124);
    float den=density(p+vec2(.006,-.012)*f);
    float occl=smoothstep(.31,.608,den-.13*abs(.5-f));
    float light=clamp((den-density(p+sun.xz*.022))*(-4.)+.35,0.,1.);
    vec3 c=mix(vec3(.005,.01,.019),vec3(.083,.125,.189),(.22+.78*light)*(.32+.68*f));
    c+=glint*(light+.23)*vec3(.077,.1,.135);
    layer+=through*occl*c;through*=1.-occl;
  }
  vec3 col=layer+through*sky;
  col*=.48+.79*smoothstep(.245,.61,density((rd.xz+rd.y*.12)*.37+wind));
  col=mix(low*.94,col,smoothstep(.0,.183,y));
  col+=lightning*vec3(.53,.71,1.)*(.18+2.*pow(max(0.,dot(rd,normalize(vec3(-.72,.37,-.59)))),6.))*(.55+col.g);
  col*=.62;
  gl_FragColor=vec4(col,1.);
}`
const oceanVert=header+`
varying vec3 waveNorm;
varying vec4 params;
varying vec2 wUV;
void swell(inout vec3 p,inout vec3 grad,vec2 dir,float a,float k,float speed,float phase){
  float q=dot(position.xz,dir)*k+speed*time+phase;
  float s=sin(q),c=cos(q);
  p.y+=a*s;
  p.xz+=.65*a*dir*c;
  grad.xy+=dir*a*k*c;
  grad.z+=.65*a*k*s;
}
void main(){
  vec3 p=position,grad=vec3(0.);
  swell(p,grad,vec2(.93,-.37),1.23,.192,1.23,-.3);
  swell(p,grad,vec2(-.17,-.985),.95,.274,1.54,.73);
  swell(p,grad,vec2(.717,-.697),.51,.445,2.11,1.72);
  swell(p,grad,vec2(.949,.315),.248,.782,2.5,.11);
  swell(p,grad,vec2(-.59,-.807),.17,1.214,3.3,3.);
  swell(p,grad,vec2(.41,-.912),.111,1.75,4.12,2.51);
  swell(p,grad,vec2(.968,-.25),.067,2.62,5.09,-.64);
  float h=p.y;
  float l=dot(position.xz,L);
  float bend=ridge(l);
  float s=dot(position.xz,D)+(time-20.03)*9.25+bend;
  float wt=sea*smoothstep(6.,14.,time)*(1.-smoothstep(20.35,21.,time));
  float lead=smoothstep(-19.,2.,s);
  float back=exp(-sq(max(s-2.,0.)/21.));
  float curve=lead*back*wt;
  float height=curve*(29.+bend*1.15+1.32*sin(.088*l-time));
  float curl=smoothstep(13.,19.68,time);
  p.y+=height;
  p.xz-=D*curve*curve*(5.+10.2*curl);
  p.xz+=D*3.3*curve*smoothstep(-10.,-2.,s);
  p.y-=curve*pow(lead,6.)*smoothstep(18.1,20.43,time)*8.;
  waveNorm=normalize(vec3(-grad.x,1.-grad.z,-grad.y));
  params=vec4(grad.z,curve,h,s);
  wUV=position.xz;
  wPos=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`
const oceanFrag=header+`
varying vec3 waveNorm;
varying vec4 params;
varying vec2 wUV;
vec2 bumps(vec2 uv,float f,float speed){
  vec2 a=uv*f+D*time*speed;
  vec2 d=vec2(.0018,0.);
  return vec2(turb(a+d)-turb(a-d),turb(a+d.yx)-turb(a-d.yx));
}
void main(){
  vec3 v=normalize(cameraPosition-wPos);
  float dist=length(cameraPosition-wPos);
  float wall=params.y;
  vec2 uv=wUV+vec2(-.1,.09)*wPos.y;
  vec2 chop=bumps(uv,.036,.018)*1.52+bumps(uv,.117,.045)*.95+bumps(uv,.43,.12)*.54;
  vec2 ripple=texture2D(rippleTex,uv*.087+D*time*.037).rg-.5;
  ripple+=.53*(texture2D(rippleTex,uv.yx*.149+D*time*.056).gr-.5);
  chop+=ripple*(.51+.66*wall);
  vec3 gn=normalize(cross(dFdx(wPos),dFdy(wPos)));
  if(dot(gn,v)<0.)gn=-gn;
  vec3 n=normalize(mix(waveNorm,gn,.17+.805*smoothstep(.005,.21,wall))+vec3(chop.x,.0,chop.y));
  float nv=clamp(dot(n,v),0.,1.);
  vec3 refl=reflect(-v,n);
  float fr=.025+.975*pow(1.-nv,4.8);
  float moon=pow(max(0.,dot(refl,sun)),5.);
  float shine=pow(max(0.,dot(refl,sun)),184.);
  vec3 sky=mix(vec3(.045,.089,.14),vec3(.009,.021,.047),smoothstep(.01,.64,refl.y));
  sky+=vec3(.185,.235,.31)*moon+vec3(2.5,3.32,4.11)*shine;
  vec3 deep=vec3(.001,.005,.014), shallow=vec3(.005,.073,.089);
  float pattern=detail(uv*.016+D*time*.008);
  float scatter=smoothstep(.08,.67,params.x)*.51+smoothstep(.37,1.,wall)*(.65+.52*pattern);
  vec3 base=mix(deep,shallow,scatter)*(.6+.38*max(n.y,0.));
  base+=vec3(.001,.018,.036)*smoothstep(-1.6,3.7,params.z)*(.42+pattern);
  base+=vec3(.009,.145,.143)*pow(max(0.,wall),5.);
  float cloud=detail(uv*.03+chop*.04+time*.028*D);
  vec3 color=base+sky*(fr*.96+.136);
  float f=turb(uv*.097+D*time*.064+.036*pattern);
  float froth=cells(uv*.036+D*time*.025)+.63*cells(uv*.149+D*time*.037);
  float crest=smoothstep(.4,.8,params.x+.22*(cloud-.5))*(.48+.65*f);
  float tube=smoothstep(.76,1.06,wall+.14*(cloud-.46));
  float veins=wall*smoothstep(.32,.86,cloud)*pow(max(.0,f),1.4);
  float boat=abs(wPos.y-1.)*.95;
  float side=abs(wPos.z)-5.15*(1.-pow(clamp(max(wPos.x,0.)/20.,0.,1.),3.3));
  float wake=exp(-abs(side+min(0.,wPos.x)*.18)*.58)*smoothstep(-36.,-14.,wPos.x)*(1.-smoothstep(17.,21.,wPos.x))*(1.-smoothstep(2.,4.8,boat));
  float surf=max(crest,tube)+veins*.73+.8*wake;
  float streak=texture2D(noiseTex,vec2(dot(uv,L)*.055,dot(uv,D)*.033)+chop*.046-time*.021).b;
  surf+=max(.0,params.x+.08)*streak*(.65+.9*f)+wall*.49*streak*f;
  float foamy=clamp(surf*(.33+froth+.82*cloud)+.23*f+.14*cloud-.24,0.,1.);
  color+=vec3(.04,.073,.086)*smoothstep(.08,.6,foamy);
  color=mix(color,vec3(.34,.425,.514)*(.64+f*.43+.31*max(n.y,0.)),smoothstep(.18,.97,foamy));
  color*=.53+lightning*1.23;
  color+=lightning*shine;
  float hullShade=exp(-sq((abs(wPos.z)-4.6)*.34))*smoothstep(-25.,-14.,wPos.x)*(1.-smoothstep(11.,20.,wPos.x));
  color*=1.-.489*hullShade;
  float shineX=exp(-abs(wPos.x+14.+3.*(f-.5))*.25)*exp(-abs(wPos.z)*.078);
  color+=shineX*vec3(.46,.121,.023)*pow(max(0.,dot(n,normalize(v+normalize(vec3(-14.,7.,0.)-wPos)))),12.);
  if(night>.5){
    color=vec3(.033,.219,.284)*(.25+.75*pattern+.42*foamy)+vec3(.5,.86,.93)*pow(max(.0,nv),7.)*cloud;
  }
  gl_FragColor=vec4(color,1.);
}`
export function storm(scene,U){
  function shader(vertexShader,fragmentShader){
    return new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:U,side:T.DoubleSide})
  }
  const sky=new T.Mesh(new T.SphereGeometry(320,36,18),shader(skyVert,skyFrag))
  sky.frustumCulled=false;sky.material.depthWrite=false;sky.renderOrder=-10;scene.add(sky)
  function grid(u){let s=u*2-1;return 82*s+280*s**7}
  const water=new T.Mesh(surface(390,372,(u,v)=>[grid(u),0,grid(v)]),shader(oceanVert,oceanFrag))
  scene.add(water);water.frustumCulled=false
  let bolt=group(scene),r=rng(9183),light=new T.MeshBasicMaterial({color:new T.Color(6.2,8,11)})
  function flash(a,b,w,d){
    let pts=[a]
    for(let j=1;j<26;j++){
      let p=a.clone().lerp(b,j/26)
      p.x+=r()*5-2.5+4*sin(j*.41);p.z+=r()*3
      pts.push(p)
      if(d&&r()<.19)flash(p,p.clone().add(V(r()*31-16,-6-21*r(),r()*16-8)),w*.38,0)
    }
    pts.push(b);line(bolt,light,pts,w,4,52)
  }
  flash(V(-101,118,-86),V(-119,-2,-79),.125,1)
  return t=>{
    let fl=0
    for(let p of [2.32,2.53,7.04,10.91,11.218,15.31,15.54,18.61,19.68]){
      let h=t-p;if(h>0&&h<.65)fl+=exp(-h*7.3)*(.74+.26*cos(h*47))
    }
    U.lightning.value=fl;bolt.visible=fl>.41
    sky.visible=t<20.8
  }
}
