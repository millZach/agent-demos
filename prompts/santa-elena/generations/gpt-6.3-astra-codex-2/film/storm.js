import {T,V,mesh,group,line,PI,tau,cos,sin,abs,exp,max,min,rng,ease,surface} from './kit.js'
const header=`
uniform float time, lightning, sea, night, blow;
uniform sampler2D noiseTex,rippleTex,domeTex;
varying vec3 wPos;
const vec2 D=vec2(.553,-.8332);
const vec2 L=vec2(.8332,.553);
const vec3 sun=vec3(-.29,.36,-.885);
float sq(float a){return a*a;}
float turb(vec2 p){return texture2D(noiseTex,p).r;}
float detail(vec2 p){return texture2D(noiseTex,p).g;}
float cells(vec2 p){return texture2D(noiseTex,p).b;}
float ridge(float l){return 1.04*sin(.076*l+.59*time)+.34*sin(.32*l-time*.98)+.15*sin(.81*l+time);}
`
const skyVert=`varying vec3 wPos;
void main(){
  wPos=position;
  gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
  gl_Position.z=gl_Position.w*.99999;
}`
const skyFrag=header+`
vec3 vault(vec3 r){
  float y=max(0.,r.y);
  vec2 uv=vec2(atan(r.x,-r.z)*.159155+.521+.00155*time,.523+asin(min(y,.999))*.332);
  vec2 wind=vec2(-.0036,.0018)*time;
  float scud=turb(vec2(uv.x*1.73,uv.y*3.46)+wind);
  float veil=detail(vec2(uv.x*2.,uv.y*4.)+vec2(.01,.003)*time);
  uv+=vec2(.014*(scud-.49),.008*(veil-.46));
  vec3 rgb=texture2D(domeTex,uv).rgb;
  float luma=dot(rgb,vec3(.3,.57,.13));
  // Low, fast shelf clouds sit beneath a much slower cloud ceiling.
  vec2 plane=r.xz/(.165+y)*vec2(.076,.055)+wind*2.33;
  float deck=turb(plane+.124*scud)*.71+detail(plane*.93+wind)*.29;
  float back=turb(plane+vec2(.026,-.011)+.124*scud)*.71+detail(plane*.93+wind+.037)*.29;
  float rank=smoothstep(.376,.91,luma-.164*scud+.105*veil);
  float hole=smoothstep(.688,.98,luma+.031*(scud-.5));
  vec3 c=mix(vec3(.001,.006,.015),vec3(.109,.167,.261),pow(rank,1.75));
  c+=vec3(.095,.137,.22)*hole*hole;
  float lower=smoothstep(.37,.71,deck)*smoothstep(.006,.186,y);
  c=mix(c,vec3(.0028,.0083,.018)+vec3(.114,.173,.281)*max(.0,back-deck),lower*.96);
  c+=vec3(.044,.063,.097)*smoothstep(.1,.54,back-deck)*rank;
  // Integrate the broad, low rain clouds along the view, with a colder rim on the seaward edge.
  vec3 gap=normalize(vec3(-.64,.35,-.53));
  float windowLight=pow(max(0.,dot(gap,r)),9.);
  vec3 rainSky=c;
  vec2 w=wind*2.4;
  for(int j=0;j<9;j++){
    float h=(float(j)+.5)/9.;
    vec3 p=r*(.29+.235*h)/(max(.027,y)+.106);
    vec2 n=p.xz*.37+w+vec2(.035,.008)*h;
    float field=.67*turb(n)+.21*detail(n*.93+.012*h)+.12*turb(n*3.18-.023*h);
    field-=.49*sq(2.*h-1.);
    float volume=smoothstep(.34,.61,field);
    float diff=clamp(2.7*(field-.64*turb(n+.018*gap.xz)-.24*detail(n*.93+.012*h))+.136,.0,1.);
    vec3 cloud=mix(vec3(.0017,.005,.012),vec3(.078,.118,.196),diff*.55+windowLight*.26);
    rainSky=mix(rainSky,cloud,volume*.46);
  }
  c=mix(c,rainSky,.81*smoothstep(.016,.209,y));
  float bands=detail(vec2(uv.x*4.64+y*.36,y*.253)+wind*1.53);
  float rain=smoothstep(.3,.83,bands+.134*scud)*(1.-smoothstep(.015,.28,y));
  c+=vec3(.041,.081,.129)*rain;
  c+=windowLight*vec3(.056,.081,.135)*mix(.23,1.,rank);
  float local=pow(max(0.,dot(normalize(vec3(-.73,.38,-.57)),r)),7.);
  c+=vec3(.37,.56,.94)*lightning*(.23+2.07*local)*(.42+.53*rank);
  float banks=0.;
  for(int i=0;i<3;i++){
    float j=float(i);
    vec2 s=vec2(uv.x*3.16+.14*j,y*2.82+sin(4.2*uv.x+j))*(1.+.389*j)+wind*(.41+j*.58);
    float mass=turb(s)*.64+detail(s*.78+wind)*.36;
    float center=.042+.055*j+.079*(mass-.54);
    float band=1.-smoothstep(.0,.065+(mass-.36)*.075,abs(y-center));
    banks+=band*smoothstep(.305,.68,mass);
  }
  c*=1.-.615*clamp(banks,0.,1.);
  c+=vec3(.018,.027,.044)*bands*(1.-smoothstep(0.,.19,y));
  float cover=smoothstep(.024,.347,y+.129*(deck-.41)+.15*(scud-.5));
  c*=mix(vec3(1.07,1.09,1.11),vec3(.28,.337,.416),cover);
  c+=.144*vec3(.47,.68,.94)*lightning*(.41+local)+vec3(.037,.048,.064)*pow(max(0.,1.-y*7.),2.);
  float horizon=1.-smoothstep(-.02,.096,y);
  return mix(c,vec3(.11,.186,.261)*(1.+lightning*.86),horizon*.51);
}
void main(){gl_FragColor=vec4(vault(normalize(wPos)),1.);}
`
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
  swell(p,grad,vec2(.93,-.37),2.16,.119,1.14,-.3);
  swell(p,grad,vec2(-.17,-.985),1.32,.171,1.34,.73);
  swell(p,grad,vec2(.717,-.697),.48,.348,1.92,1.72);
  swell(p,grad,vec2(.949,.315),.136,.739,2.54,.11);
  swell(p,grad,vec2(-.59,-.807),.078,1.212,3.45,3.);
  swell(p,grad,vec2(.41,-.912),.0415,1.75,4.12,2.51);
  swell(p,grad,vec2(.968,-.25),.022,2.62,5.09,-.64);
  swell(p,grad,vec2(-.793,-.609),.87,.094,.997,-1.56);
  swell(p,grad,vec2(.292,-.956),.328,.487,2.18,1.59);
  float hullMask=exp(-sq((abs(p.z)-5.)/2.5))*smoothstep(-26.,-14.,p.x)*(1.-smoothstep(10.,21.,p.x));
  float stem=exp(-sq((p.x-16.)/4.2)-sq((abs(p.z)-3.15)/2.07));
  p.y+=hullMask*(.18+.127*sin(time*4.57+p.x*1.72))+stem*(.52+.31*sin(2.85*time));
  float sternImpact=smoothstep(17.,18.67,time)*exp(-sq((p.x+13.)/13.)-sq((p.z-4.2)/8.56));
  p.y+=sternImpact*(2.21+.33*sin(p.z*2.9+time*4.5)+.45*sin(p.x*2.4-time*4.2));
  float h=p.y;
  float l=dot(position.xz,L);
  float bend=ridge(l)+2.8*sin(.087*l+.19*time)+2.4*cos(.054*l-.16*time);
  float s=dot(position.xz,D)+(time-20.15)*9.25-9.76*smoothstep(14.,18.99,time)+bend;
  float wt=sea*smoothstep(6.,14.,time)*(1.-smoothstep(20.35,21.,time));
  float lead=smoothstep(-26.,2.2,s);
  float back=exp(-sq(max(s-2.,0.)/21.));
  float curve=lead*back*wt;
  float onset=time+.59*sin(.098*l+.08*time)+.4*cos(.194*l)+.014*l;
  float barrel=smoothstep(12.,18.8,onset),crash=smoothstep(16.75,20.86,onset);
  float height=curve*(29.6+bend*.69+2.27*sin(.061*l-.46*time)+2.45*sin(.029*l+1.3));
  float eddy=.59*sin(l*.89+.18*s+time)+.34*cos(1.51*l-.7*time)+.214*sin(2.66*l+time*1.15);
  float lip=exp(-sq((s+.63-eddy)/4.26))*wt;
  float over=exp(-sq((s+4.)/7.8))*wt;
  p.y+=height-curve*h*.48+over*barrel*4.45-lip*(.64+14.25*crash)-crash*over*4.65;
  p.xz-=D*(3.8*curve+barrel*over*7.8+lip*(3.5+barrel*5.2+crash*5.3));
  p.y+=lip*(.32*sin(l*1.71+time*3.)+.226*sin(l*2.6-time*2.));
  // Skew and fracture the falling lip into overlapping lobes.
  float runout=(.19+.81*crash)*lip;
  float lobe=.42*eddy+.35*sin(.52*l-.68*time)+.34*sin(.379*l+.66*time)+.071*sin(5.76*l+.62*time);
  p.xz+=runout*(L*(1.3*eddy+.34*sin(5.7*s+l))+D*(1.72*lobe-1.));
  p.y+=runout*(2.04*lobe+.236*sin(l*4.99+1.39*s+time*2.72));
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
  vec2 chop=bumps(uv,.036,.018)*1.12+bumps(uv,.117,.045)*.95+bumps(uv,.43,.12)*.54;
  vec2 ripple=texture2D(rippleTex,uv*.087+D*time*.037).rg-.5;
  ripple+=.53*(texture2D(rippleTex,uv.yx*.149+D*time*.056).gr-.5);
  chop+=ripple*(.486+.264*wall);
  vec3 gn=normalize(cross(dFdx(wPos),dFdy(wPos)));
  if(dot(gn,v)<0.)gn=-gn;
  vec3 n=normalize(mix(waveNorm,gn,.06+.93*smoothstep(.005,.21,wall))+vec3(chop.x,.0,chop.y));
  float nv=clamp(dot(n,v),0.,1.);
  vec3 refl=reflect(-v,n);
  float fr=.025+.975*pow(1.-nv,4.8);
  float moon=pow(max(0.,dot(refl,sun)),5.);
  float shine=pow(max(0.,dot(refl,sun)),236.);
  vec2 mirrorUV=vec2(atan(refl.x,-refl.z)*.159155+.521+.00155*time,.52+asin(clamp(refl.y,.001,.999))*.332);
  float streakLight=pow(max(0.,dot(refl,normalize(vec3(-.488,.18,-.855)))),335.);
  float rimLight=pow(max(0.,dot(refl,normalize(vec3(.156,.153,-.977)))),123.);
  float light=smoothstep(.37,.99,texture2D(domeTex,mirrorUV).g);
  vec3 sky=mix(vec3(.006,.018,.038),vec3(.116,.186,.291),light*light);
  sky*=.32+.65*smoothstep(-.04,.38,refl.y);
  sky+=vec3(.031,.059,.111)*moon+vec3(3.61,5.07,7.31)*shine*(.15+1.1*turb(uv*.169));
  sky+=vec3(2.42,3.31,5.02)*(streakLight+rimLight*.43);
  vec2 windScale=vec2(dot(uv,L)*.313,dot(uv,D)*.886)+chop*.082+D*time*.23;
  float sparkle=smoothstep(.36,.725,.64*detail(windScale)+.36*turb(windScale*2.1));
  sky*=1.-smoothstep(.08,.75,max(max(streakLight,rimLight),shine))*(.87-.845*sparkle);
  vec3 deep=vec3(.00003,.00096,.0047), shallow=vec3(.001,.052,.073);
  float pattern=detail(uv*.016+D*time*.008);
  float scatter=smoothstep(.08,.67,params.x)*.51+smoothstep(.37,1.,wall)*(.65+.52*pattern);
  vec3 base=mix(deep,shallow,scatter)*(.6+.38*max(n.y,0.));
  base+=vec3(.0,.011,.021)*smoothstep(-1.6,3.7,params.z)*(.42+pattern);
  base+=vec3(.0,.243,.299)*pow(max(0.,wall),6.23);
  float cloud=detail(uv*.03+chop*.04+time*.028*D);
  vec3 color=base+sky*(fr*.83+.083);
  color*=.46+.51*smoothstep(-1.73,2.47,params.z+wall*3.);
  color+=vec3(0.,.068,.094)*smoothstep(.21,.64,params.x)*smoothstep(.32,3.17,params.z);
  color+=vec3(.0,.029,.054)*smoothstep(.17,.48,params.x)*(.51+.61*pattern);
  float f=turb(uv*.097+D*time*.064+.036*pattern);
  float froth=cells(uv*.036+D*time*.025)+.63*cells(uv*.149+D*time*.037);
  float crest=smoothstep(.351,.849,params.x+.22*(cloud-.5))*(.48+.65*f);
  float collapse=smoothstep(16.65,20.21,time+.6*sin(dot(wUV,L)*.102));
  float tube=(1.-smoothstep(.6,4.7,abs(params.w+1.+3.4*(cloud-.48))))*(.281+collapse*.527)*wall;
  vec2 fan=vec2(dot(uv,L)*.017+.028*sin(wPos.y*.218),params.w*.0094+.009*time);
  float lace=cells(fan+vec2(.054*f,.013*pattern))+cells(fan*2.144+chop*.058)*.56;
  float spill=smoothstep(15.,19.31,time)*wall*(1.-smoothstep(2.1,9.7,abs(params.w+.89)));
  float frothNoise=turb(fan*3.2+vec2(.011,.115)*time+.134*f);
  vec2 plunge=vec2(dot(wPos.xz,L)*.059+.008*wPos.y,.023*wPos.y+.104*time);
  float twine=detail(plunge+chop*.078+frothNoise*.055);
  float rip=detail(vec2(.129*dot(wPos.xz,L),wPos.y*.012+time*.062)+.123*twine+.071*chop);
  float lipNoise=.33*twine+.43*rip+.24*frothNoise;
  // Fine holes open as the thinning lip is overtaken by falling water.
  if(spill>.61 && lipNoise<.48*smoothstep(.44,.94,spill))discard;
  tube*=.229+.61*twine+.389*lace;
  color=mix(color,vec3(.002,.105,.162)*(.236+twine+.41*pattern),spill*.73);
  float veins=wall*smoothstep(.43,.76,cloud)*(.04+.45*f+.52*lace)*(.59+collapse*.87);
  color*=1.-wall*.66*smoothstep(.9,.98,wall)*(1.-smoothstep(-6.,-.8,params.w));
  color+=vec3(.001,.034,.052)*wall*wall*turb(fan);
  float boat=abs(wPos.y-.28)*.83;
  float side=abs(wPos.z)-5.15*(1.-pow(clamp(max(wPos.x,0.)/20.,0.,1.),3.3));
  float wake=exp(-abs(side+min(0.,wPos.x)*.18)*.58)*smoothstep(-36.,-14.,wPos.x)*(1.-smoothstep(17.,21.,wPos.x))*(1.-smoothstep(2.,4.8,boat));
  float surf=max(crest,tube)+veins*.73+.78*wake;
  float streak=texture2D(noiseTex,vec2(dot(uv,L)*.055,dot(uv,D)*.033)+chop*.046-time*.021).b;
  surf+=max(.0,params.x+.08)*streak*(.65+.9*f)+wall*.29*streak*f;
  float windrow=texture2D(noiseTex,vec2(dot(uv,L)*.014,dot(uv,D)*.046)+.036*chop+.03*cloud+D*.026*time).g;
  float trails=pow(smoothstep(.46,.85,windrow+.26*(cloud-.5)+.16*params.x),2.);
  surf+=trails*(.123+.213*f)*(1.-wall)+.49*wake*streak;
  float foamy=clamp(surf*(.245+.77*froth+.605*cloud)+.2*f+.12*cloud-.201,0.,1.);
  foamy=mix(foamy,clamp(.36*foamy+.47*lace+.31*twine+.22*frothNoise+.106*f-.086,0.,1.),spill);
  float wisps=cells(uv*vec2(.072,.036)+chop*.035+.12*cloud+time*.038*D);
  color+=vec3(.013,.035,.076)*(wisps+froth*.39)*(.352+trails)*(.32+windrow)*(.44+max(0.,params.x));
  color+=vec3(.022,.032,.049)*trails*(.38+froth);
  color+=vec3(.022,.048,.067)*smoothstep(.04,.54,foamy);
  color=mix(color,vec3(.233,.317,.416)*(.64+f*.43+.31*max(n.y,0.)),smoothstep(.18,.97,foamy));
  color=mix(color,vec3(.023,.107,.146)*(.55+lipNoise)+vec3(.126,.225,.29)*smoothstep(.45,.83,lipNoise),.76*spill);
  float crash=smoothstep(17.84,19.23,time);
  float boil=smoothstep(-24.,-14.,wPos.x)*(1.-smoothstep(13.,23.,wPos.x))*(1.-smoothstep(.04,7.4,abs(side+min(0.,wPos.x)*.083)))*(1.-smoothstep(3.,9.,abs(wPos.y)));
  float turbulence=clamp((.13+froth*.48+.69*f+.49*cloud)*boil*crash,0.,1.);
  color=mix(color,vec3(.259,.386,.482)*(.27+.65*cloud+.23*froth),turbulence);
  color*=.618+lightning*1.21;
  color+=lightning*shine;
  float hullShade=exp(-sq((abs(wPos.z)-4.6)*.34))*smoothstep(-25.,-14.,wPos.x)*(1.-smoothstep(11.,20.,wPos.x));
  color*=1.-.489*hullShade;
  float shineX=exp(-abs(wPos.x+14.+3.*(f-.5))*.25)*exp(-abs(wPos.z)*.078);
  color+=shineX*vec3(.324,.11,.04)*pow(max(0.,dot(n,normalize(v+normalize(vec3(-14.,7.,0.)-wPos)))),12.);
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
  const water=new T.Mesh(surface(476,454,(u,v)=>[grid(u),0,grid(v)]),shader(oceanVert,oceanFrag))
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
