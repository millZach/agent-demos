// The same animated Blender section drives the moving surface and emission sites.
// Its longitudinal sections are interpolated in time at each lateral station.
export const crest=`
const vec2 D=vec2(.553,-.8332);
const vec2 L=vec2(.8332,.553);
uniform sampler2D crossSections;
float sineLobe(float x,float t){
  return .44*sin(.726*x+.93*t)+.24*cos(1.38*x-.837*t)+.16*sin(2.37*x+1.03*t)+.46*cos(.336*x+.693*t);
}
float edgePosition(float l,float t){
  return (20.15-t)*9.25+12.74*smoothstep(14.,19.34,t)+9.76*smoothstep(16.26,18.83,t)*(1.-smoothstep(19.17,20.52,t))-2.36*sin(.083*l+.216*t)-1.11*cos(.226*l-.143*t);
}
float rollTime(float l,float t){
  float angle=smoothstep(16.67,18.89,t);
  float section=clamp(-(l+7.1)*.051,-1.64,1.25)+.135*sin(l*.114-.87);
  float pitch=.513*smoothstep(16.5,19.57,t);
  return t-19.884+pitch+mix(-clamp((l-5.)*.0138,-.24,.82),section,angle)+.083*sin(.135*l-.133*t)+.027*sin(.432*l-.292*t);
}
vec3 front(float l,float s,float t,out float wt,out float froth){
  float a=rollTime(l,t);
  float pocket=.5+.5*sin(.298*l+.48*sin(.59*l+.149*t)+.387*t);
  a+=smoothstep(-4.31,-1.38,a)*(.109*(pocket-.5)+.033*cos(.36*l-.54*t));
  float phase=smoothstep(-6.1,-3.14,a)+smoothstep(-3.41,-1.13,a)+smoothstep(-1.31,.114,a)
             +smoothstep(.126,1.62,a)+smoothstep(1.3,2.68,a);
  float vertical=sineLobe(l+.19*s,t);
  float ridge=.64*vertical+.28*sin(.51*l-.721*t+.67*s)+.19*sin(2.43*l+.492*s+2.01*t);
  float tip=exp(-pow(abs(s)/6.9,2.));
  float u=clamp((s+40.+.321*tip*vertical)/80.,0.,1.);
  vec2 f=texture2D(crossSections,vec2((320.*u+.5)/321.,(phase+.5)/6.)).rg;
  float wash=smoothstep(6.,13.6,t)*(1.-smoothstep(39.,40.,abs(s)));
  float billow=.82*sin(.226*l+.318*t)+1.79*sin(.092*l-.47*t)+1.31*sin(.047*l-.43*t);
  wt=wash*clamp(f.y/30.5,0.,1.);
  float pitch=smoothstep(17.18,18.75,t);
  float rise=f.y*wash+(billow*(1.-.77*pitch)+.61*ridge)*wt+tip*wash*(.64+.91*smoothstep(-1.67,.27,a))*ridge;
  float spill=smoothstep(-2.78,-.24,a);
  float sheet=exp(-pow(abs(s-4.3)/6.9,2.))*wash;
  rise+=sheet*(.87-2.17*pocket)*spill+wt*(1.-.66*pitch)*(1.46*sin(.118*l+.26*t)+.8*sin(l*.271+.27*t));
  float rim=smoothstep(-4.21,-1.28,a)*(1.-smoothstep(-.35,.57,a));
  float slot=smoothstep(-21.,-9.,s)*(1.-smoothstep(-9.,1.,s));
  float tipDrop=exp(-pow(abs(s-2.4)/5.9,2.));
  float dx=wash*rim*(slot*2.78-tipDrop*2.04)+sheet*(.53-1.26*pocket)*spill+mix(s,f.x,wash)+(.48*tip*wash+.17*wt)*ridge;
  rise+=wash*rim*(1.84*slot+tipDrop*(1.68+.43*vertical+.158*sin(2.3*l+1.29*s+.73*t)));
  // Spread the underside into the front face as the sheet is stretched.
  float fray=wash*rim*exp(-pow(abs(s-1.6)/6.6,2.));
  float flicker=.44*sin(3.51*l+2.59*t)+.27*cos(.92*l-.76*s+1.9*t)+.29*sin(5.52*l-.26*s-3.64*t);
  dx+=fray*(clamp(s-2.6,-3.4,3.5)*.396+.457*flicker);
  rise+=fray*(.41*flicker-.33*sin(l*1.25+.42*s+1.75*t));
  // Above the tube, a second wind ripple runs along the drowning ridge.
  float crown=exp(-pow((abs(s-12.8))/6.03,2.))*wash*smoothstep(-2.84,-.61,a);
  float surge=.78*sin(.48*l+.381*s-1.83*t)+.48*cos(l*1.367+.38*s+1.57*t)+.34*flicker;
  rise+=crown*(.56*surge-1.13);
  dx+=crown*(.46*surge-4.13);
  float hook=exp(-pow(abs(s-4.1)/5.48,2.))*wash*pitch*(1.-smoothstep(.11,1.52,a));
  rise+=hook*(1.13+.638*sin(l*.104+2.1*t));
  float entry=exp(-pow(abs(s-1.8)/5.98,2.))*wash*pitch*smoothstep(-.851,-.164,a)*(1.-smoothstep(.24,1.23,a));
  rise-=entry*(4.51+sin(.29*l+t*1.36));
  dx-=hook*2.67;
  // Outlying sections spill before the barrel closes. Push the crest forward
  // at the windward end, with a different fall distance for each segment.
  float windward=smoothstep(14.74,16.76,t)*(1.-smoothstep(-.74,.23,a))*wash;
  float cascade=.72*sin(.232*l-.86*t)+.39*cos(.436*l-.23*t)+.23*sin(1.128*l+.72*t);
  float tongue=exp(-pow(abs(s-1.21-.87*cascade)/4.33,2.))*windward;
  float quiff=exp(-pow(abs(s-6.66-5.45*pitch)/4.12,2.))*windward;
  float blown=smoothstep(-.12,1.19,cascade);
  rise+=quiff*(.742*vertical+1.07*cascade+.417*flicker)-tongue*(.331+1.86*blown);
  dx-=tongue*(1.87+.91*vertical+1.59*blown)+quiff*(.83+.79*cascade);
  dx+=windward*slot*1.84;
  // Wind-shear along the rim accelerates neighbouring streamers at different rates.
  float fallBand=exp(-pow(abs(s-2.13)/3.79,2.))*wash*smoothstep(-2.56,-.92,a)*(1.-smoothstep(-.38,.28,a));
  float shear=l-.17*s+.47*cos(.772*l+.47*s-t*1.96);
  float tendril=.474*cos(1.713*shear+1.71*t)+.35*sin(3.763*shear+.981*t)+.183*sin(5.27*shear+.29*s-.76*t);
  float drip=fallBand*max(0.,tendril+.24);
  rise-=drip*(1.94+.937*sin(s*.623+l*.831+t*1.22));
  dx-=.71*drip;
  // Where the sheet rejoins the surface, the toe pushes a rolling bore back
  // towards the observer. It submerges the jet in the same continuous mesh.
  float imp=smoothstep(-.756,.046,a)*(1.-smoothstep(.93,2.107,a))*wash;
  float bore=exp(-pow(abs(s+22.6+2.39*a+1.31*sin(l*.25-t*1.412))/6.47,2.))*imp;
  rise+=bore*(3.44+.83*sin(.37*l+.48*s+t*3.5)+.731*ridge+.478*flicker);
  dx-=bore*(2.18+.66*vertical+.39*ridge);
  rise-=imp*exp(-pow(abs(s-1.13)/4.8,2.))*6.44;
  vec2 xz=D*(edgePosition(l,t)+dx)+L*(l+tip*wash*ridge*.33);
  froth=tip*wash;
  return vec3(xz.x,rise,xz.y);
}
`
