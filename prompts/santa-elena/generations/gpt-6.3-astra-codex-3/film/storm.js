import {T,V,mesh,group,line,PI,tau,cos,sin,abs,exp,max,min,rng,ease,surface} from './kit.js'
import sections from './swell.js'
import {crest} from './breaker.js'
const header=`
uniform float time, lightning, sea, night, blow;
uniform vec3 touch[3];
uniform sampler2D noiseTex,rippleTex,domeTex;
varying vec3 wPos;
${crest}
const vec3 sun=vec3(-.29,.36,-.885);
float sq(float a){return a*a;}
float turb(vec2 p){return texture2D(noiseTex,p).r;}
float detail(vec2 p){return texture2D(noiseTex,p).g;}
float cells(vec2 p){return texture2D(noiseTex,p).b;}
vec3 horizonLight(vec3 r){
  float az=atan(r.x,-r.z)*.159155+.74+.00104*time;
  vec2 u=vec2(az*2.92+.007*time,r.y*2.68+.347);
  float winds=texture2D(noiseTex,u*.75).r;
  float line=texture2D(noiseTex,u*vec2(1.96,1.66)+.061*winds).g;
  float cone=pow(max(0.,dot(r,normalize(vec3(-.653,.131,-.782)))),4.);
  float glow=pow(max(0.,dot(r,normalize(vec3(-.819,.138,-.564)))),26.);
  float thick=smoothstep(.35,.75,.77*winds+.23*line);
  vec3 c=mix(vec3(.013,.024,.045),vec3(.059,.084,.137),.28*cone+.72*thick);
  return c*(.74+.45*line+lightning*(.31+.75*glow)*(.33+1.21*winds));
}
`
const skyVert=`varying vec3 wPos;
void main(){
  wPos=position;
  gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
  gl_Position.z=gl_Position.w*.99999;
}`
const skyFrag=header+`
uniform highp sampler3D vapor;
float billow(vec3 p){
  vec3 wind=vec3(.0092,.00035,-.0043)*time;
  vec3 st=p*vec3(1.61,2.27,1.61)+wind;
  float d=texture(vapor,st).r;
  float filaments=texture(vapor,st*3.39+wind*.64+vec3(.37,.14,.85)).r;
  float amplitude=texture(vapor,st*8.18+wind*2.3).r;
  return d+.271*(filaments-.52)+.111*(amplitude-.52);
}
float moisture(vec3 q){
  float edge=q.y-.123;
  float formation=.489+edge*edge*15.6+.069*sin(4.*q.x+2.*q.z+time*.11);
  return max(0.,billow(q)-formation);
}
vec3 vault(vec3 r){
  float y=max(-.035,r.y);
  float az=atan(r.x,-r.z)*.159155+.74+.00104*time;
  vec2 uv=vec2(az,.576+asin(clamp(y,-.018,.999))*.481);
  vec2 wind=vec2(.0057,-.00124)*time;
  float rag=turb(vec2(uv.x*2.,uv.y*3.)+wind);
  float curl=detail(vec2(uv.x*3.,uv.y*2.9)+1.34*wind);
  vec3 rgb=texture2D(domeTex,uv+vec2(.0069*(rag-.5),.0074*(curl-.5))).rgb;
  float gray=dot(rgb,vec3(.54,.37,.09));
  float rank=smoothstep(.285,.814,gray+.092*(rag-.541));
  float hole=pow(max(0.,dot(normalize(vec3(-.793,.218,-.473)),r)),15.);
  float cold=pow(max(.0,dot(r,normalize(vec3(-.423,.2,-.82)))),4.);
  vec3 sunlit=mix(vec3(.029,.056,.108),vec3(.233,.304,.373),hole*.64+.36*cold);
  vec3 back=vec3(.005,.014,.026)+sunlit*pow(rank,1.38);
  float flash=lightning*(.042+.61*hole);
  back+=vec3(.56,.69,.98)*flash*(.35+.94*rank);
  // Integrate extinction and scattered light through a turbulent shelf cloud.
  float rand=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  vec3 accum=vec3(0.);
  float trans=1.;
  vec3 dir=normalize(vec3(-.75,.37,-.62));
  float range=min(1.63,.278/max(.02,y));
  float first=.022/max(.04,y);
  float stepLen=(range-first)/21.;
  for(int j=0;j<21;j++){
    float a=first+stepLen*(float(j)+rand);
    vec3 p=r*a;
    p.y+=a*.045+.019;
    float m=moisture(p);
    if(m>.001){
      float shadow=moisture(p+dir*.058);
      float vis=exp(-7.1*shadow-2.6*moisture(p+dir*.132));
      float low=smoothstep(.023,.205,p.y);
      vec3 diffuse=vec3(.0025,.0065,.014)+vec3(.023,.043,.073)*low*low;
      vec3 glow=vec3(.057,.093,.147)*(.36+.76*cold+hole)*(.39+.87*low);
      vec3 col=diffuse+glow*vis*exp(-2.22*m)+flash*vec3(.29,.424,.72)*(.199+.8*vis);
      float density=1.-exp(-m*stepLen*18.7);
      col=mix(col,vec3(.052,.098,.156)*(1.+flash),smoothstep(.34,1.68,a)*.47);
      accum+=col*(trans*density);
      trans*=1.-density;
      if(trans<.021)break;
    }
  }
  vec3 c=accum+trans*back;
  float depth=smoothstep(.063,.43,1.-trans);
  c=mix(c,back,.24+.12*rank);
  vec2 field=vec2(az*3.4,uv.y*1.94)+wind*1.31;
  float shred=detail(field*4.)-.5;
  float wisp=turb(field+.094*curl)+.38*detail(field*2.23)+.22*shred;
  c*=.61+.53*rank+.28*rag+.32*shred;
  c=mix(c,vec3(.003,.009,.018)*(1.+flash),.43*depth*smoothstep(.61,1.12,wisp));
  c+=vec3(.041,.063,.094)*(1.+flash)*smoothstep(.68,1.36,wisp)*pow(max(0.,rank),3.);
  // A lower cloud deck foreshortened above the horizon. Sample along the
  // ray, allowing spray, distant rain and low cloud to overlap in depth.
  float nearBolt=max(0.,dot(r,normalize(vec3(-.813,.203,-.55))));
  float halo=pow(nearBolt,61.)+.31*pow(nearBolt,14.);
  float flare=smoothstep(.24,.83,rank*.61+.37*trans+.174*curl);
  c*=.69-.29*hole;
  c+=lightning*(.031+.76*flare)*halo*vec3(.29,.461,.698);
  c*=1.-.26*lightning*depth;
  if(r.y<.277){
    float light=0.,density=0.;
    vec2 corr=vec2(az*2.47+.006*time,.87+1.216*r.y);
    float noise=turb(corr);
    vec3 base=vec3(az*3.88+.007*time,3.79*r.y+.043*noise,.65+.004*time);
    for(int i=0;i<11;i++){
      float z=(float(i)+rand)/11.;
      vec3 p=base+vec3(.24*z,r.y*2.4*z,.33*z);
      float m=texture(vapor,p).r;
      float rope=texture(vapor,2.34*p+vec3(.03,.71,.27)).r;
      float swirl=texture(vapor,p*6.87).r;
      float f=m+.25*(rope-.5)+.073*(swirl-.5);
      float edge=pow(abs(.10-r.y),2.)*8.;
      float k=smoothstep(.48,.84,f+.149*(noise-.5)-edge);
      float shadow=texture(vapor,p+vec3(-.02,.056,.03)).r;
      light+=(1.-density)*k*(1.-.75*smoothstep(.25,.75,shadow+.36*k));
      density+=(1.-density)*k*.56;
    }
    float rim=1.-smoothstep(.102,.277,r.y+.094*(noise-.5));
    vec3 bank=mix(vec3(.002,.005,.011),vec3(.066,.095,.141),light*light*.41);
    bank*=.73+.57*rag;
    bank+=lightning*halo*vec3(.14,.26,.463)*(.19+.72*light+.17*noise);
    c=mix(c,bank,density*rim);
    vec3 mist=horizonLight(r);
    float blend=smoothstep(-.012,.096,r.y+.033*(noise-.5)+.021*(curl-.5));
    c=mix(mist*(1.+.086*blend),c,blend);
    float curtains=turb(corr*vec2(2.57,.369)+vec2(r.y*.362,.03*time));
    c=mix(c,mist*1.31,smoothstep(.31,.819,curtains)*blend*rim*.392);
    c=mix(mist,c,smoothstep(-.016,.018,r.y));
  }
  float scatter=pow(max(0.,dot(r,normalize(vec3(-.884,.151,-.431)))),155.);
  float discharge=pow(max(0.,dot(r,normalize(vec3(-.817,.072,-.562)))),292.);
  c+=vec3(.11,.199,.37)*lightning*(scatter+.285*discharge)*(.49+.62*rag)*(1.-.58*depth);
  return c;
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
  float s=dot(position.xz,D)-edgePosition(l,time);
  float curve=0.,splash=0.;
  if(s>-40.&&s<40.&&sea>.5&&time>6.){
    vec3 f=front(l,s,time,curve,splash);
    p.xz=f.xz+(p.xz-position.xz)*(1.-.84*curve);
    p.y+=f.y-h*curve*.8;
    curve=max(curve,splash*.897);
  }
  if(time>19.32&&time<20.76){
    float shock=0.;
    for(int i=0;i<3;i++){
      vec3 hit=touch[i];
      vec2 q=p.xz-hit.xz;
      float d=length(q*vec2(.79,.94));
      float plunge=(1.-smoothstep(2.,7.84,hit.y))*smoothstep(19.32,19.85,time);
      shock=max(shock,exp(-.068*sq(d-2.1))*plunge*(1.-smoothstep(3.,7.,p.y)));
    }
    p.y+=shock*(1.84+.267*sin(p.z*1.43+time*3.)+.152*sin(p.x*2.03-time*4.66)+.071*cos(p.x*4.61+p.z*1.39));
    grad.z+=shock*.629;
  }
  float range=distance(cameraPosition.xz,p.xz);
  p.y*=1.-.93*smoothstep(111.,238.,range);
  if(night>.5)p.y*=.23+.77*(1.-smoothstep(20.7,23.,time));
  waveNorm=normalize(vec3(-grad.x,1.-grad.z,-grad.y));
  params=vec4(grad.z,curve,h,s);
  wUV=position.xz;
  wPos=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`
const oceanFrag=header+`
uniform highp sampler3D vapor;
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
  float coverage=1.;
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
  vec2 mirrorUV=vec2(atan(refl.x,-refl.z)*.159155+.74+.00104*time,.576+asin(clamp(refl.y,.001,.999))*.481);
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
  float roll=rollTime(dot(wUV,L),time);
  float collapse=smoothstep(-1.84,.57,roll);
  float tube=(1.-smoothstep(.6,4.7,abs(params.w+1.+3.4*(cloud-.48))))*(.281+collapse*.527)*wall;
  vec2 fan=vec2(dot(uv,L)*.017+.028*sin(wPos.y*.218),params.w*.0094+.009*time);
  float lace=cells(fan+vec2(.054*f,.013*pattern))+cells(fan*2.144+chop*.058)*.56;
  float spill=smoothstep(-3.1,-.14,roll)*wall*(1.-smoothstep(4.1,13.56,abs(params.w-3.1)));
  float frothNoise=turb(fan*3.2+vec2(.011,.115)*time+.134*f);
  vec2 plunge=vec2(dot(wPos.xz,L)*.059+.008*wPos.y,.023*wPos.y+.104*time);
  float twine=detail(plunge+chop*.078+frothNoise*.055);
  float rip=detail(vec2(.129*dot(wPos.xz,L),wPos.y*.012+time*.062)+.123*twine+.071*chop);
  float lipNoise=.33*twine+.43*rip+.24*frothNoise;
  // Fine holes open as the thinning lip is overtaken by falling water.
  color*=1.-.49*wall*(1.-smoothstep(-12.,-3.,params.w));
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
  color=mix(color,vec3(.003,.068,.112)*(.38+lipNoise)+vec3(.104,.177,.21)*smoothstep(.44,.87,lipNoise),.67*spill);
  vec2 funnels=vec2(.031*dot(wUV,L)+.054*sin(.21*wPos.y-.56*time+.091*dot(wUV,L))+.001*params.w,.0044*params.w-.039*time);
  float trace=turb(funnels+.028*(chop+vec2(rip,twine)));
  float stream=detail(funnels*vec2(3.83,1.94)+chop*.082+vec2(.011*f,.072*trace));
  float lacework=cells(funnels*2.1+vec2(.043*rip,.067*trace)+.023*chop);
  float run=smoothstep(.37,.897,.63*trace+.32*stream+.32*lacework+.23*(twine-.5));
  float column=wall*smoothstep(.24,.97,wall+.56*trace-.26)*(.36+.6*collapse);
  color+=vec3(.005,.062,.083)*wall*pow(trace,2.);
  float frost=wall*(1.-smoothstep(.56,4.41,abs(params.w-7.6*collapse+1.36*(rip-.51))));
  float swash=pow(smoothstep(.53,.93,twine*.6+.32*trace+.35*lacework+.12*cloud),2.);
  color=mix(color,vec3(.333,.511,.644)*(.48+.7*f+.34*lacework),clamp(frost*(.22+.68*swash+.31*f)+swash*wall*.39,0.,.99));
  color=mix(color,vec3(.318,.462,.621)*(.41+.36*twine+.43*cloud+.37*stream),clamp(run*column*1.14+spill*.32*frothNoise,0.,.91));
  float crash=smoothstep(17.84,19.23,time);
  float boil=smoothstep(-24.,-14.,wPos.x)*(1.-smoothstep(13.,23.,wPos.x))*(1.-smoothstep(.04,7.4,abs(side+min(0.,wPos.x)*.083)))*(1.-smoothstep(3.,9.,abs(wPos.y)));
  float turbulence=clamp((.13+froth*.48+.69*f+.49*cloud)*boil*crash,0.,1.);
  color=mix(color,vec3(.259,.386,.482)*(.27+.65*cloud+.23*froth),turbulence);
  float fold=smoothstep(-3.53,-.31,roll)*wall*(1.-smoothstep(8.,17.8,abs(params.w-5.17)));
  float film=smoothstep(.29,.74,.45*twine+.26*frothNoise+.29*trace+.193*(f-.47));
  float jet=smoothstep(.48,.84,.63*trace+.28*stream+.27*lacework+.16*(cloud-.39));
  float fringe=1.-smoothstep(.61,5.46,abs(params.w-.34)+2.46*(stream-.5));
  vec3 shade=mix(vec3(.0015,.037,.056),vec3(.006,.19,.238),film);
  color=mix(color,shade,(.981-.54*jet-.23*fringe)*fold);
  color+=vec3(.091,.128,.159)*fold*jet*(.48+lacework*.58);
  float barrel=wall*smoothstep(-3.16,-.81,roll)*(1.-smoothstep(10.1,19.7,abs(params.w-4.6)));
  float canopy=smoothstep(.355,.85,.19*f+.57*trace+.29*frothNoise+.18*lacework);
  color*=1.-barrel*mix(.73,.198,canopy);
  float spillway=smoothstep(15.38,16.9,time)*(1.-smoothstep(-2.76,-1.56,roll))*wall;
  if(spillway>.003){
    float crestD=abs(params.w-.39-.681*twine);
    float roof=1.-smoothstep(.31,5.43,crestD);
    vec2 circling=vec2(dot(wUV,L)*.031-.047*params.w+.054*stream,params.w*.037+.123*time);
    float breakage=detail(circling+chop*.037+.154*lacework);
    float ice=texture(vapor,vec3(.041*wPos.x,.064*wPos.y-time*.163,.059*wPos.z)).r;
    float suspend=smoothstep(.28,.78,.44*frothNoise+.38*breakage+.28*ice);
    color*=1.-.44*smoothstep(-17.,-7.,params.w)*(1.-smoothstep(-6.,-.23,params.w))*spillway;
    color+=vec3(.012,.062,.085)*roof*spillway*(.21+ice);
    color+=vec3(.226,.321,.38)*pow(suspend,2.)*spillway*roof*(.24+.43*lacework+breakage*.39);
  }
  color+=barrel*vec3(.0,.032,.047)*(.39+film);
  float lipEdge=exp(-sq((params.w-3.43)/3.64))*smoothstep(-2.11,-.84,roll);
  float strands=pow(smoothstep(.41,.87,.28*lace+.24*twine+.52*stream+.14*lipNoise),.76);
  color=mix(color,vec3(.244,.337,.412)*(.39+strands*.77+f*.183),lipEdge*(.29+.64*strands));
  color*=.69+lightning*1.21;
  color+=vec3(.012,.021,.038)*exp(-dist*.013)*(.46+.54*nv)*pow(.51+cloud,2.);
  color+=vec3(.043,.082,.097)*streak*trails*(f+.45);
  float spindrift=smoothstep(.29,.79,cloud+.23*pattern-.17*froth)*smoothstep(.17,.73,params.x+.16*f+.13*cloud);
  float strand=detail(uv*vec2(.173,.064)-.073*time*D+chop*.068);
  float boiloff=cells(uv*vec2(.181,.108)+D*time*.084+chop*.093+.027*strand);
  color+=vec3(.15,.209,.243)*spindrift*(.51*boiloff+.47*strand+.19*froth)*(.66+.54*cloud);
  color+=vec3(.023,.042,.067)*smoothstep(.52,.889,strand)*pow(max(.01,n.y),2.)*(.27+max(.0,params.x));
  color*=.917+.152*strand;
  color+=lightning*shine;
  float hullShade=exp(-sq((abs(wPos.z)-4.6)*.34))*smoothstep(-25.,-14.,wPos.x)*(1.-smoothstep(11.,20.,wPos.x));
  color*=1.-.489*hullShade;
  float shineX=exp(-abs(wPos.x+14.+3.*(f-.5))*.25)*exp(-abs(wPos.z)*.078);
  color+=shineX*vec3(.324,.11,.04)*pow(max(0.,dot(n,normalize(v+normalize(vec3(-14.,7.,0.)-wPos)))),12.);
  float breaker=smoothstep(.23,.61,wall)*smoothstep(-3.66,-1.19,roll)*(1.-smoothstep(10.6,22.,abs(params.w-5.1)));
  if(breaker>.004){
    vec2 st=vec2(.013*dot(wUV,L),.012*params.w-.038*time);
    float holes=turb(.67*st+.044*pattern)+.24*detail(st*1.48+.083*rip);
    float web=texture2D(noiseTex,st*vec2(2.85,1.74)+.113*holes+.036*chop).b;
    float pits=turb(vec2(dot(wUV,L)*.025,params.w*.029)+chop*.053+vec2(-.069,.047)*time);
    float foamSeed=.73*holes+.196*web+.136*lace+.214*pits+.163*(frothNoise-.66);
    float patches=smoothstep(.681,.932,foamSeed);
    vec3 aquamarine=mix(vec3(.0004,.014,.029),vec3(.001,.087,.097),.59*cloud+.41*f);
    vec3 frothCol=vec3(.077,.173,.197)*(.22+.21*web+.6*strands+.44*f);
    vec3 liquid=mix(aquamarine,frothCol,patches);
    float airFoam=texture2D(noiseTex,vec2(.129*dot(wUV,L),.092*params.w-.15*time)+.083*chop+.11*pits).g;
    liquid*=.64+.36*smoothstep(.18,.79,airFoam);
    liquid+=vec3(.001,.089,.121)*smoothstep(.72,1.13,foamSeed+.17*airFoam);
    color=mix(color,liquid*(1.+lightning*.49),breaker*(.958-.166*patches));
    float windFoam=smoothstep(.665,.954,airFoam*.433+.52*pits+.21*web+.237*patches);
    color+=vec3(.059,.092,.131)*windFoam*breaker;
  }
  float curl=wall*smoothstep(-5.1,-1.23,roll)*(1.-smoothstep(.48,1.68,roll));
  float under=curl*(1.-smoothstep(-3.83,1.36,params.w));
  float pocket=smoothstep(-22.,-9.,params.w)*(1.-smoothstep(-7.,2.71,params.w));
  float barrelShadow=under*clamp(1.36*pocket+.57,0.,1.);
  color*=1.-.81*barrelShadow;
  color+=vec3(.0003,.005,.013)*barrelShadow;
  float tip=smoothstep(-6.,1.4,params.w)*(1.-smoothstep(3.9,11.5,params.w));
  float pearl=pow(max(0.,.426*rip+.31*film+.31*cloud+.097*lace),2.);
  color+=vec3(.004,.091,.118)*tip*curl*pearl;
  color*=1.-.37*tip*curl;
  // Sample a rolling column of entrained air. Project the bubbles into
  // the moving water instead of stretching a texture across the falling sheet.
  if(curl>.006&&params.w>-18.&&params.w<26.){
    float along=dot(wUV,L);
    float s=params.w;
    float depth=smoothstep(-4.15,-1.72,roll);
    float drop=smoothstep(-2.67,-.56,roll);
    float edge=(1.-smoothstep(.0,10.3,abs(s-.74)))*depth;
    float veil=clamp((1.-smoothstep(10.,20.,abs(s-5.)))*curl*1.51,0.,1.);
    vec3 p=vec3(along,-wPos.y*.85+.119*s-8.7*time,dot(wPos.xz,D)+time*8.12);
    p.x+=sin(.315*p.y+.197*p.x)*.92-.12*wPos.y+.087*s;
    p.y+=sin(.476*along-.579*time)*.781;
    vec3 coordinate=p*vec3(.029,.018,.027);
    float mass=texture(vapor,coordinate).r;
    float vortex=texture(vapor,coordinate*2.42+.63*mass).r;
    float fill=texture(vapor,coordinate*5.63+vortex*.176+chop.x*.07).r;
    float flakes=texture(vapor,coordinate*9.53+.09*fill+.04*chop.y).r;
    vec2 uv=p.xy*vec2(.029,.019)+vec2(.11*vortex,.079*mass)+.047*chop;
    float seafoam=detail(uv*1.36+.086*fill);
    float flecks=cells(uv*3.74+.11*seafoam+chop*.081);
    float density=.361*mass+.159*vortex+.24*fill+.09*flakes+.166*seafoam+.145*flecks;
    float mixup=.53*mass+.33*seafoam+.14*fill;
    float clears=smoothstep(.348,.717,.79*texture(vapor,coordinate*.56+vec3(.183,.339,.741)).r+.21*trace);
    float froth=smoothstep(.477,.743,density+.097*edge+.121*(trace-.46)-.233*clears);
    float bright=pow(max(0.,.338*seafoam+.33*flakes+.294*fill+.171*flecks),2.);
    float mist=.63*fill+.37*seafoam;
    vec3 deepBlue=mix(vec3(.0006,.008,.024),vec3(.002,.092,.112),.24*fill+.76*mass);
    vec3 streaks=vec3(.116,.244,.308)*(.24+.773*bright+.31*flecks+.162*lacework);
    vec3 charge=mix(deepBlue,streaks,froth)*(.56+.52*mixup);
    float hollow=(1.-smoothstep(-7.,5.,s))*(1.-smoothstep(-1.,.43,roll));
    charge*=1.-.739*hollow;
    charge=mix(charge,vec3(.0007,.019,.033)*(.58+mass),clears*.78);
    charge+=vec3(.047,.097,.136)*bright*(.19+.81*froth);
    charge+=vec3(.17,.185,.218)*pow(max(0.,froth),4.)*smoothstep(.46,.788,mist);
    color=mix(color,charge,veil*.973*smoothstep(-3.67,-1.74,roll));
    // Project the local curled section against the prevailing light. The
    // vertical distance to the inside of the barrel sets the absorption.
    float fold=mix(-1.65,1.02,smoothstep(-1.56,-.17,roll));
    float upper=max(.0,s-fold);
    float subY=texture2D(crossSections,vec2((160.5+4.*(fold-upper*.921))/321.,(2.5+smoothstep(-1.39,.14,roll))/6.)).g;
    float path=max(.0,wPos.y-subY)+.272*upper*upper;
    float transmission=exp(-.063*path);
    float thickness=depth*transmission*smoothstep(fold-2.64,fold+4.76,s);
    float crestSkin=smoothstep(-4.,-.82,s)*(1.-smoothstep(9.24,17.3,s))*depth;
    float throat=smoothstep(-14.,-5.7,s)*(1.-smoothstep(-4.89,2.9,s));
    color*=1.-.766*throat*depth;
    color*=1.-veil*(.18+.282*clears);
    vec2 drift=vec2(along*.014,s*.021+time*.134)+.047*chop+.038*fill;
    float fleecy=cells(drift*1.24+vortex*.08)*.45+detail(drift*2.341+chop*.034)*.46+.187*seafoam;
    float foamSkin=smoothstep(.42,.841,fleecy*.76+.28*mass);
    float crown=exp(-sq((s-13.2-1.78*(mass-.5))/4.12))*depth;
    float flow=smoothstep(.27,.81,mixup+.16*seafoam-.038);
    float tornFoam=smoothstep(.294,.659,.466*fill+.33*flecks+.351*seafoam);
    vec3 foamLight=vec3(.216,.336,.384)*(.46+.57*flakes+.54*flecks);
    color+=crown*foamLight*tornFoam*flow*(.49+.64*f);
    color+=vec3(.003,.048,.059)*(.65*mass+.35*seafoam)*crestSkin;
    float glint=.39*flow+.36*fill+.25*flakes;
    color+=thickness*vec3(.006,.106,.135)*(.029+glint+flow*.237);
    color+=foamLight*foamSkin*(.287*crestSkin+.39*thickness)*(.62*flow+.21+flakes*.43);
    float stream=exp(-sq((s-1.54-2.8*(vortex-.5)-1.26*(seafoam-.5))/3.54))*drop;
    color+=vec3(.007,.023,.029)*glint*edge*drop;
    // The blue ribbon is lit through the roof of the barrel.
    float blade=smoothstep(-3.2,-1.08,roll)*(1.-smoothstep(-.47,.13,roll));
    float prism=(1.-smoothstep(2.7,10.5,abs(s-5.61)))*blade;
    vec2 flowline=vec2(.094*along+.137*vortex-.047*s+.015*wPos.y,.028*s+.154*time);
    float foamSeed=texture(vapor,vec3(flowline*.88,.028*s+.173*time)).r;
    float foamVein=detail(flowline+chop*.104+.094*fill)+.34*cells(flowline*2.14+.067*flakes);
    float crestLines=smoothstep(.47,.921,.631*foamVein+.39*foamSeed+.14*flow);
    vec3 transmitting=mix(vec3(.0008,.037,.066),vec3(.008,.178,.215),.21+.43*glint+.47*seafoam);
    transmitting+=vec3(.201,.321,.412)*pow(crestLines,3.)*(.17+.63*f);
    color=mix(color,transmitting,prism*(.43+.39*flow));
    float wisps=smoothstep(.41,.94,.693*foamSeed+.374*fill+.124*seafoam);
    color+=vec3(.207,.284,.376)*wisps*wisps*prism*seafoam;
    color*=1.-.28*smoothstep(.4,.91,vortex)*prism;
    color*=1.-.29*smoothstep(-.81,-.23,roll)*(1.-smoothstep(.07,.54,roll))*crestSkin;
    color*=1.-.418*blade*(1.-smoothstep(-8.,2.6,s))*smoothstep(-17.,-9.,s);
    float drape=smoothstep(-2.73,-1.34,roll)*(1.-smoothstep(-.44,.239,roll));
    float ribbon=drape*exp(-sq((s-2.01)/5.43));
    if(ribbon>.012){
      float run=along-.176*s+.37*mass+.637*vortex+.057*chop.x;
      vec2 rivulet=vec2(.126*run,.026*s+.221*time);
      float chute=texture(vapor,vec3(rivulet,.117*fill+.033*along)).r;
      float shard=detail(rivulet*2.43+.14*chute+.043*chop);
      float fizz=cells(rivulet*3.44+.161*flakes+.083*chop);
      float threads=.456*chute+.277*shard+.243*fizz+.175*seafoam;
      float holes=smoothstep(.326,.678,threads-.16*(mass-.53));
      float taper=clamp(.246+1.03*holes-.706*ribbon,0.,1.);
      float limit=smoothstep(.243,.849,ribbon)*(.224+.308*flakes);
      float narrow=detail(vec2(.332*run+.023*chute,.043*s+.221*time)+.084*chop);
      float airy=smoothstep(-.29,.413,taper-limit+.071+.307*(narrow-.5));
      coverage=mix(1.,airy,smoothstep(.267,.839,ribbon));
      vec3 blue=mix(vec3(.001,.025,.047),vec3(.022,.196,.235),taper);
      blue+=vec3(.311,.463,.551)*smoothstep(.3,.853,threads)*(.34+.43*glint+.47*fizz);
      vec3 filaments=vec3(.262,.393,.471)*smoothstep(.364,.875,narrow+.21*fizz)*(.43+.31*shard);
      blue+=filaments*(1.-abs(2.*airy-1.))*.946;
      color=mix(color,mix(vec3(.021,.049,.081),blue,.232+.751*airy),ribbon*.697);
    }
    color*=1.-.57*stream;
    color+=foamLight*stream*(.41+flow)*smoothstep(.17,.92,.34*seafoam+.45*foamSkin+.22*fill+.33*flecks);
  }
  if(time>19.32&&time<20.76){
    float contact=0.;
    for(int i=0;i<3;i++){
      vec3 hit=touch[i];
      float d=length((wPos-hit)*vec3(1.,.763,1.));
      float splash=(1.-smoothstep(2.,8.9,hit.y))*smoothstep(19.32,19.85,time);
      contact=max(contact,splash*exp(-.051*sq(d-2.3)));
    }
    vec2 adv=vec2(dot(wPos.xz,L),dot(wPos.xz,D)+wPos.y*.84);
    vec2 uvHit=adv*vec2(.036,.059)+time*vec2(.064,.042);
    float m=turb(uvHit+chop*.062+.12*strand);
    float strings=cells(uvHit*.84+.17*m+.058*chop);
    float whites=detail(uvHit*2.54+strings*.08+.041*chop);
    float surge=smoothstep(.37,.798,m*.43+.354*whites+.51*strings+.262*f);
    vec3 swash=mix(vec3(.005,.03,.07),vec3(.262,.384,.472)*(.181+.39*whites+.37*m+.354*f),surge);
    color=mix(color,swash,clamp(contact*1.276,0.,1.));
  }
  if(params.w>-34.&&params.w<15.&&roll>-.82&&time<20.76){
    float plunge=smoothstep(-.91,-.172,roll)*(1.-smoothstep(1.79,2.76,roll));
    vec3 waterCoord=vec3(dot(wPos.xz,L),wPos.y-5.6*time,dot(wPos.xz,D)+9.56*time);
    float f1=texture(vapor,waterCoord*.034).r;
    float f2=texture(vapor,waterCoord*.105+.197*f1).r;
    float f3=texture(vapor,waterCoord*.187+.167*f2).r;
    vec2 local=vec2(waterCoord.x,waterCoord.y*.57+waterCoord.z*.431)*.047;
    float bubbles=detail(local*.773+.071*chop+.182*f2);
    float laceJet=cells(local*1.46+.27*bubbles+.09*chop+.163*f3);
    float spawn=smoothstep(-34.,-28.26,params.w)*(1.-smoothstep(6.34,13.32,params.w));
    float air=.371*f1+.39*f2+.293*f3+.19*laceJet+.143*bubbles;
    float wet=smoothstep(.193,.914,air);
    float contact=(1.-smoothstep(6.8,15.4,wPos.y+4.9*(f2-.5)))*spawn;
    vec3 white=mix(vec3(.002,.022,.045),vec3(.246,.355,.43),wet*.92)*(.107+.46*bubbles+.286*laceJet+.463*f3);
    white+=.233*pow(air,4.)*smoothstep(.49,.85,bubbles);
    color=mix(color,white,contact*plunge);
  }
  float horizon=smoothstep(94.,255.,dist+23.8*(pattern-.51));
  color=mix(color,horizonLight(-v),horizon);
  if(night>.5){
    color=vec3(.033,.219,.284)*(.25+.75*pattern+.42*foamy)+vec3(.5,.86,.93)*pow(max(.0,nv),7.)*cloud;
  }
  gl_FragColor=vec4(color,night>.5?.179:coverage*(1.-.074*curl));
}`
export function storm(scene,U){
  const table=Uint16Array.from(sections,x=>T.DataUtils.toHalfFloat(x))
  const atlas=new T.DataTexture(table,321,6,T.RGFormat,T.HalfFloatType)
  atlas.minFilter=atlas.magFilter=T.LinearFilter;atlas.needsUpdate=true
  U.crossSections={value:atlas}
  function shader(vertexShader,fragmentShader){
    return new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:U,side:T.DoubleSide})
  }
  const sky=new T.Mesh(new T.SphereGeometry(320,36,18),shader(skyVert,skyFrag))
  sky.frustumCulled=false;sky.material.depthWrite=false;sky.renderOrder=20;scene.add(sky)
  function grid(u){let s=u*2-1;return 61*s+318*s**7}
  const water=new T.Mesh(surface(476,454,(u,v)=>[grid(u),0,grid(v)]),shader(oceanVert,oceanFrag))
  scene.add(water);water.frustumCulled=false
  const bolt=group(scene),r=rng(9183)
  // Split leaders grow down from the clouds. Subdivision adds progressively
  // smaller kinks to every path and feeds two falloff widths of corona.
  function flash(a,b,w,depth){
    let points=[a,b]
    const steps=depth===2?7:depth===1?5:3
    for(let i=0;i<steps;i++){
      const next=[points[0]]
      for(let j=1;j<points.length;j++){
        const A=points[j-1],B=points[j],span=A.distanceTo(B)
        const p=A.clone().lerp(B,.40+r()*.17)
        const side=depth===2?.223+.19*r():.356+.204*r()
        p.x+=span*side*(r()-.478)
        p.y+=span*.126*(r()-.5)
        p.z+=span*side*(r()-.512)
        next.push(p,B)
      }
      points=next
    }
    if(depth>0){
      let n=depth===2?12:3
      for(let i=0;i<n;i++){
        const p=points[1+Math.floor(r()*(points.length-2))]
        const len=(.215+.253*r())*Math.min(1.,.207+p.y*.02)*a.distanceTo(b)
        const q=p.clone().add(V((r()-.48)*len*1.63,-len*(.36+.63*r()),(r()-.5)*len*1.2))
        if(q.y<1.5)q.y=1.5+r()*4.
        flash(p,q,w*(.22+.37*r()),depth-1)
      }
    }
    const curve=new T.CatmullRomCurve3(points,false,'catmullrom',.224)
    const phase=r()*11.7
    for(const [radius,strength] of [[1,1.],[3.14,.297],[14.69,.061],[45.,.0126]]){
      if(radius>4&&depth<2)continue
      const mat=new T.ShaderMaterial({uniforms:{...U,band:{value:strength},mode:{value:depth},phase:{value:phase}},
        transparent:true,depthWrite:false,blending:T.AdditiveBlending,
        vertexShader:`varying vec3 q;varying vec3 norm;varying vec2 v;
          void main(){
            q=(modelMatrix*vec4(position,1.)).xyz;norm=normalMatrix*normal;v=uv;
            gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);
          }`,
        fragmentShader:`varying vec3 q;varying vec3 norm;varying vec2 v;
          uniform float band,mode,phase,time,lightning;
          uniform sampler2D noiseTex;
          void main(){
            vec2 uv=q.xy*.0058+q.z*.0021;
            float a=texture2D(noiseTex,uv*.54+.0021*time).r;
            float b=texture2D(noiseTex,uv*1.96+.068*a).g;
            float cloud=smoothstep(.327,.737,.65*a+.35*b);
            float dark=smoothstep(2.,40.,q.y+12.*(a-.458));
            float fog=(1.-.993*dark*cloud)*(1.-smoothstep(22.,77.,q.y));
            float tip=1.-smoothstep(.13,1.,v.x);
            float branch=mode>1.5?.43+.57*tip:pow(max(.0,tip),1.311)*(mode>.5?.38:.154);
            float hot=.44+.61*b+.173*sin(97.*time+phase+q.y*.31)+.23*a;
            float lit=pow(max(0.,abs(normalize(norm).z)),band>.6?.39:2.);
            float strike=lightning*band*lit*hot*fog*branch;
            gl_FragColor=vec4(vec3(3.69,5.23,8.01)*strike,1.);
          }`})
      const geo=new T.TubeGeometry(curve,(points.length-1)*2,w*radius,6,false)
      const {position,normal,uv}=geo.attributes
      for(let i=0;i<position.count;i++){
        let u=uv.getX(i),s=1.-(depth===2?.4:.969)*u
        s*=.873+.144*sin(phase+u*37.)+.056*sin(u*102.+phase)
        let off=w*radius*(1.-s)
        position.setXYZ(i,position.getX(i)-off*normal.getX(i),position.getY(i)-off*normal.getY(i),position.getZ(i)-off*normal.getZ(i))
      }
      const branch=new T.Mesh(geo,mat)
      bolt.add(branch)
    }
  }
  flash(V(-124,102,-42),V(-103,0,-29),.166,2)
  return t=>{
    let fl=0
    for(let p of [2.32,2.53,7.04,10.91,11.218,15.31,15.54,18.61,19.68]){
      let h=t-p;if(h>0&&h<.65)fl+=exp(-h*7.3)*(.74+.26*cos(h*47))
    }
    U.lightning.value=fl;bolt.visible=fl>.28;bolt.rotation.y=t<6?0:t<14?-.61:t<17?1.02:.19
    sky.visible=t<20.8
    water.material.alphaToCoverage=t>16.6&&t<20.76
  }
}
