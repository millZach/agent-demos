// Tileable PBR textures baked on the GPU. Each surface writes albedo (linear), height, roughness and ambient occlusion.
import * as THREE from 'three';

const NOISE = /* glsl */ `
float h11(float n){ return fract(sin(n*127.1)*43758.5453); }
float h21(vec2 p){ p=fract(p*vec2(233.34,851.73)); p+=dot(p,p+23.45); return fract(p.x*p.y); }
vec2 h22(vec2 p){ float n=h21(p); return vec2(n,h21(p+n+17.17)); }
// periodic value noise, f = integer cells across the tile
float vn(vec2 uv, vec2 f){ vec2 p=uv*f, i=floor(p), t=fract(p); t=t*t*(3.-2.*t);
  float a=h21(mod(i,f)), b=h21(mod(i+vec2(1,0),f)), c=h21(mod(i+vec2(0,1),f)), d=h21(mod(i+vec2(1,1),f));
  return mix(mix(a,b,t.x),mix(c,d,t.x),t.y); }
float fbm(vec2 uv, vec2 f, int oct){ float s=0., a=.5, n=0.; for(int i=0;i<oct;i++){ s+=a*vn(uv,f); n+=a; f*=2.; a*=.5; } return s/n; }
// periodic worley: x = F1, y = F2, z = cell id
vec3 worley(vec2 uv, vec2 f){ vec2 p=uv*f, i=floor(p); float f1=8., f2=8., id=0.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=i+vec2(x,y), w=mod(g,f), o=h22(w+.5);
    float d=length(g+o*.86+.07-p); if(d<f1){ f2=f1; f1=d; id=h21(w+3.7); } else if(d<f2) f2=d; }
  return vec3(f1,f2,id); }
// angular periodic cells: x = distance to the next cell's edge, y = cell id, zw = offset from the cell centre
vec4 facet(vec2 uv, vec2 f){ vec2 p=uv*f, i=floor(p); float f1=8., f2=8., id=0.; vec2 rel=vec2(0.);
  for(int y=-2;y<=2;y++) for(int x=-2;x<=2;x++){ vec2 g=i+vec2(x,y), w=mod(g,f), o=h22(w+.5);
    vec2 r=p-(g+o*.86+.07); float d=mix(length(r), abs(r.x)+abs(r.y), .65);
    if(d<f1){ f2=f1; f1=d; id=h21(w+3.7); rel=r; } else if(d<f2) f2=d; }
  return vec4(f2-f1,id,rel); }
`;

// tile = metres covered by one repeat; bump = height range in metres
export const SURFACES = {
  roofTile: { size: 1024, tile: 2.4, bump: 0.11, glsl: `
    vec2 g=uv*vec2(8.,6.), c=floor(g), f=fract(g); float id=h21(mod(c,vec2(8.,6.))+1.3);
    float cap = f.x<.46 ? sqrt(max(0.,1.-pow((f.x-.23)/.23,2.))) : 0.;
    float pan = f.x>=.46 ? sin((f.x-.46)/.54*3.14159) : 0.;
    float edge=smoothstep(0.,.09,f.y);
    height = .3 + cap*.52 - pan*.2 + (1.-f.y)*.17*edge;
    float n=fbm(uv,vec2(8.),5), grime=fbm(uv,vec2(40.,5.),4);
    col = vec3(.082,.096,.118)*(.74+.55*id)*(.78+.5*n);
    col = mix(col, vec3(.16,.15,.13), smoothstep(.58,.82,grime)*.5);
    float moss = smoothstep(.62,.78,fbm(uv+.31,vec2(10.),5))*(f.x>.46?1.:.35);
    col = mix(col, vec3(.06,.085,.028), moss*.7);
    col *= mix(.55,1.,edge);
    ao = mix(.5,1.,edge)*(f.x>.46?.72+.28*abs(f.x-.73)*3.7:1.);
    rough = .36+.3*n+.3*moss;` },
  wood: { size: 1024, tile: 1.6, bump: 0.012, glsl: `
    float n=8., px=uv.x*n, id=h11(mod(floor(px),n)+1.), fx=fract(px);
    float warp=fbm(uv+id,vec2(4.,3.),3);
    float grain=fbm(vec2(uv.x+.012*warp,uv.y+id*7.31),vec2(128.,4.),4);
    float ring=.5+.5*sin((fx*3.+warp*4.+id*13.)*6.2831);
    float gap=smoothstep(0.,.04,fx)*smoothstep(1.,.96,fx);
    col=mix(vec3(.105,.049,.022),vec3(.34,.18,.077), grain*.8+ring*.16)*(.72+.5*id);
    col*=mix(.28,1.,gap);
    col=mix(col,col*vec3(.55,.55,.6), smoothstep(.55,.85,fbm(uv,vec2(3.,2.),5))*.6);
    height=gap*.85+grain*.15; rough=.55+.3*grain; ao=mix(.45,1.,gap);` },
  plaster: { size: 512, tile: 2.6, bump: 0.008, glsl: `
    float n=fbm(uv,vec2(3.),6), fine=fbm(uv,vec2(48.),3), streak=fbm(uv,vec2(22.,2.),4);
    col=vec3(.80,.755,.66)*(.88+.2*n);
    col*=1.-smoothstep(.56,.85,streak)*.18;
    col*=.96+.08*fine;
    height=fine*.6+n*.4; rough=.93; ao=1.;` },
  // stacked field stone: uneven courses of rounded blocks, some split in two, moss in the joints
  stoneWall: { size: 1024, tile: 2.6, bump: 0.09, glsl: `
    vec2 q=uv+(vec2(fbm(uv,vec2(11.),4),fbm(uv+.5,vec2(11.),4))-.5)*vec2(.03,.055);
    float ry=q.y*6., row=mod(floor(ry),6.), fy=fract(ry);
    float x=q.x*4.+h11(row*3.1+.7)*4.;
    float i=floor(x);
    #define JOINT(k) ((h21(vec2(mod(k,4.),row)+.13)-.5)*.66)
    float l=i+JOINT(i), r=i+1.+JOINT(i+1.);
    if(x<l){ r=l; i-=1.; l=i+JOINT(i); } else if(x>=r){ l=r; i+=1.; r=i+1.+JOINT(i+1.); }
    float id=h21(vec2(mod(i,4.),row)+7.7), y0=0., y1=1.;
    if(h21(vec2(mod(i,4.),row)+2.9)>.64){
      float m=.5+(id-.5)*.22+((x-l)/(r-l)-.5)*.16;
      if(fy<m){ y1=m; id=fract(id*7.7); } else { y0=m; id=fract(id*3.3+.31); } }
    vec2 size=vec2((r-l)*.65,(y1-y0)*.4333), pos=vec2((x-l)*.65,(fy-y0)*.4333), d=min(pos,size-pos);
    float chip=fbm(uv+.8,vec2(46.),3);
    float e=min(min(d.x,d.y), .12-length(max(.12-d,0.)))+(chip-.5)*.05;
    float stone=smoothstep(.004,.022,e), dome=smoothstep(0.,.11,e);
    vec2 lc=pos/size-.5; float ta=id*40.;
    float n=fbm(uv,vec2(24.),4), m=fbm(uv+.2,vec2(5.),5);
    col=mix(vec3(.17,.152,.132),vec3(.41,.36,.29),fract(id*5.17))*(.66+.68*n);
    col=mix(col,col*vec3(1.2,1.02,.80),step(.72,fract(id*9.3)));
    col*=.84+.32*chip;
    col=mix(vec3(.05,.042,.032),col,stone);
    float moss=smoothstep(.55,.72,m)*(1.-smoothstep(.02,.09,e)*.75);
    col=mix(col,vec3(.07,.11,.022)*(.6+n),moss);
    height=stone*(.3+.45*dome+dot(lc,vec2(cos(ta),sin(ta)))*.3*dome+chip*.14)+n*.1;
    rough=.86+.1*moss; ao=mix(.36,1.,smoothstep(-.01,.06,e));` },
  paving: { size: 1024, tile: 3.2, bump: 0.02, glsl: `
    float ry=uv.y*6., row=mod(floor(ry),6.), bx=uv.x*4.+h11(row+3.), bc=mod(floor(bx),4.);
    vec2 f=vec2(fract(bx),fract(ry));
    float n=fbm(uv,vec2(20.),5), wear=fbm(uv,vec2(4.),4);
    float jag=(fbm(uv,vec2(64.),2)-.5)*.05;
    float gap=smoothstep(.01,.05,f.x+jag)*smoothstep(.99,.95,f.x+jag)*smoothstep(.015,.08,f.y+jag)*smoothstep(.985,.92,f.y+jag);
    float id=h21(vec2(bc,row)+.7);
    col=mix(vec3(.19,.165,.14),vec3(.36,.30,.235),id)*(.72+.56*n)*(.85+.3*wear);
    col*=mix(.42,1.,gap);
    height=gap*(.75+.25*n); rough=.72+.2*n-.12*wear; ao=mix(.55,1.,gap);` },
  thatch: { size: 1024, tile: 2.2, bump: 0.075, glsl: `
    float wob=.012*(fbm(uv,vec2(6.,8.),3)-.5);
    float s1=vn(uv+vec2(wob,0.),vec2(230.,9.)), s2=vn(uv+vec2(.37+wob*2.,.11),vec2(150.,14.)), s3=vn(uv+vec2(.71,.4),vec2(80.,6.));
    float course=fract(uv.y*5.+fbm(uv,vec2(10.,2.),3)*.7);
    float s=s1*.45+s2*.35+s3*.2;
    col=mix(vec3(.055,.038,.017),vec3(.46,.33,.14),smoothstep(.2,.82,s));
    col*=.55+.65*smoothstep(0.,.55,course);
    col=mix(col,vec3(.075,.095,.03),smoothstep(.62,.8,fbm(uv,vec2(4.),5))*.55);
    height=s*.55+course*.45; rough=.96; ao=.45+.55*smoothstep(0.,.5,course);` },
  cloth: { size: 512, tile: 0.8, bump: 0.003, glsl: `
    float wx=sin(uv.x*6.2831*96.), wy=sin(uv.y*6.2831*96.); float weave=wx*wy*.5+.5;
    float n=fbm(uv,vec2(6.),5);
    col=vec3(.9)*(.86+.16*weave)*(.9+.18*n); height=weave*.4+n*.6; rough=.95; ao=1.;` },
  paper: { size: 512, tile: 1.2, bump: 0.002, glsl: `
    float fib=fbm(uv,vec2(90.,30.),3), n=fbm(uv,vec2(5.),5);
    col=vec3(.86,.78,.6)*(.86+.2*n)*(.92+.14*fib); height=fib; rough=.9; ao=1.;` },
  lacquer: { size: 512, tile: 2.0, bump: 0.003, glsl: `
    float g=fbm(uv,vec2(64.,3.),4), n=fbm(uv,vec2(4.),5);
    col=vec3(1.)*(.88+.16*g)*(.86+.24*n);
    col*=1.-smoothstep(.66,.86,fbm(uv+.6,vec2(9.),5))*.22; height=g; rough=.34+.3*n; ao=1.;` },
  stone: { size: 512, tile: 1.8, bump: 0.015, glsl: `
    float n=fbm(uv,vec2(6.),6), sp=vn(uv,vec2(180.)), m=fbm(uv+.4,vec2(5.),5);
    col=vec3(.30,.285,.255)*(.68+.62*n)*(.85+.3*sp);
    col=mix(col,vec3(.075,.105,.025),smoothstep(.6,.76,m)*.75);
    height=n*.7+sp*.3; rough=.88; ao=1.;` },
  bark: { size: 512, tile: 1.4, bump: 0.05, glsl: `
    float warp=fbm(uv,vec2(5.,3.),4);
    vec3 w=worley(uv+vec2(warp*.09,0.),vec2(14.,4.));
    float ridge=smoothstep(.0,.35,w.y-w.x), n=fbm(uv,vec2(48.,12.),4);
    col=mix(vec3(.016,.009,.007),vec3(.135,.082,.06),ridge*(.5+.7*n));
    col=mix(col,vec3(.10,.13,.06),smoothstep(.62,.8,fbm(uv+.7,vec2(4.),5))*.6);
    height=ridge*.75+n*.25; rough=.93; ao=.4+.6*ridge;` },
  // bedded stone: uneven horizontal beds broken by big angular fracture planes (uv.y is up on a cliff)
  rock: { size: 1024, tile: 11.0, bump: 0.55, glsl: `
    float warp=fbm(uv,vec2(4.),5), warp2=fbm(uv+.37,vec2(11.),4);
    float y=uv.y+(warp-.5)*.10+(warp2-.5)*.035;
    float by=y*7.+.25*sin(y*18.85)+.14*sin(y*12.566+1.);
    float bed=mod(floor(by),7.), f=fract(by), bid=h11(bed*1.7+2.3);
    vec2 q=vec2(uv.x+(warp2-.5)*.07+bid*.31, y+(warp-.5)*.03);
    vec4 a=facet(q,vec2(4.,6.)), b=facet(q+.43,vec2(11.,14.));
    float ta=a.y*19.3, tb=b.y*33.1;
    float plane=dot(a.zw,vec2(cos(ta),sin(ta)))*.55*smoothstep(0.,.09,a.x)+dot(b.zw,vec2(cos(tb),sin(tb)))*.18*smoothstep(0.,.09,b.x);
    float cr=(1.-smoothstep(.0,.07,a.x))*smoothstep(.45,.63,fbm(uv+.21,vec2(7.),3));
    float cr2=(1.-smoothstep(.0,.06,b.x))*smoothstep(.56,.72,fbm(uv+.63,vec2(13.),3));
    float seam=(1.-smoothstep(.0,.12,f))*smoothstep(.3,.62,fbm(uv+.6,vec2(7.,5.),3));
    float lip=smoothstep(.7,.95,f)*(1.-smoothstep(.96,1.,f));
    float mass=fbm(uv+warp*.2,vec2(5.,3.),5), n=fbm(uv,vec2(16.),6);
    col=mix(vec3(.115,.102,.093),vec3(.31,.252,.182),smoothstep(.25,.75,mass*.62+bid*.38));
    col=mix(col,vec3(.22,.21,.20),smoothstep(.55,.8,fbm(uv+.5,vec2(3.),4))*.6);
    col*=.6+.76*n;
    col*=(.9+.2*a.y)*(1.+.22*lip-.44*seam-.4*cr-.2*cr2);
    col*=1.-.2*smoothstep(.56,.8,fbm(uv+.17,vec2(34.,2.),4));
    col=mix(col,vec3(.30,.27,.15),smoothstep(.66,.8,fbm(uv+.9,vec2(13.),5))*.35);
    height=clamp(.46+plane*.42+n*.24+lip*.14-seam*.22-cr*.18-cr2*.07,0.,1.);
    rough=.9; ao=1.-.36*seam-.3*cr-.12*cr2;` },
  grass: { size: 1024, tile: 7.0, bump: 0.07, glsl: `
    float big=fbm(uv,vec2(3.),5), mid=fbm(uv,vec2(20.),4), blade=vn(uv,vec2(420.,300.)), blade2=vn(uv+.37,vec2(230.,330.));
    vec3 w=worley(uv,vec2(52.));
    col=mix(vec3(.030,.072,.014),vec3(.135,.205,.036),smoothstep(.25,.75,mid));
    col=mix(col,vec3(.27,.23,.062),smoothstep(.52,.76,big)*.3);
    col*=.6+.55*blade+.3*blade2;
    col*=.72+.45*(1.-w.x);
    height=(1.-w.x)*.55+blade*.45; rough=.94; ao=.6+.4*(1.-w.x);` },
  // trodden earth: mottled, with a few half-buried stones of uneven shape, grit and crumbs
  dirt: { size: 1024, tile: 4.0, bump: 0.05, glsl: `
    float n=fbm(uv,vec2(13.),5), fine=vn(uv,vec2(300.)), damp=fbm(uv+.31,vec2(3.),5);
    vec2 q=uv+(vec2(fbm(uv,vec2(31.),3),fbm(uv+.7,vec2(31.),3))-.5)*.045;
    vec4 a=facet(q,vec2(23.));
    float size=.14+.34*fract(a.y*7.3);
    float peb=smoothstep(size,size*.6,length(a.zw*vec2(1.,1.35)))*step(.83,a.y);
    vec3 g=worley(q+.37,vec2(83.)); float grit=smoothstep(.34,.14,g.x)*step(.7,g.z);
    col=mix(vec3(.125,.078,.042),vec3(.29,.195,.108),n)*(.8+.4*fine);
    col*=mix(.74,1.1,smoothstep(.34,.66,damp));
    col=mix(col,col*vec3(1.3,1.28,1.25)+.012,peb*.8);
    col*=1.+grit*.3*(fract(g.z*13.)-.45);
    col=mix(col,vec3(.075,.085,.028),smoothstep(.64,.8,fbm(uv+.13,vec2(9.),5))*.4);
    col*=1.-.22*smoothstep(.62,.9,vn(uv,vec2(90.)));
    height=n*.55+peb*.26+grit*.08+fine*.12; rough=mix(.82,.97,smoothstep(.34,.55,damp)); ao=1.;` },
  gravel: { size: 1024, tile: 2.2, bump: 0.025, glsl: `
    vec2 q=uv+(vec2(fbm(uv,vec2(40.),2),fbm(uv+.5,vec2(40.),2))-.5)*.014;
    vec3 w=worley(q,vec2(62.)); float n=fbm(uv,vec2(17.),4), patchy=fbm(uv+.3,vec2(4.),4);
    float peb=smoothstep(.0,.24,w.y-w.x);
    col=mix(vec3(.33,.30,.256),vec3(.57,.52,.44),w.z)*(.86+.24*n)*mix(.6,1.,peb)*(.84+.32*patchy);
    height=peb*(.6+.4*(1.-w.x)); rough=.9; ao=mix(.6,1.,peb);` },
  soil: { size: 512, tile: 2.4, bump: 0.09, glsl: `
    float furrow=.5+.5*cos(uv.x*6.2831*6.); float n=fbm(uv,vec2(12.),5);
    col=mix(vec3(.047,.028,.016),vec3(.17,.10,.052),furrow*.7+n*.4)*(.8+.4*vn(uv,vec2(200.)));
    height=furrow*.75+n*.25; rough=.96; ao=.6+.4*furrow;` },
  moss: { size: 512, tile: 2.0, bump: 0.04, glsl: `
    vec3 w=worley(uv,vec2(30.)); float n=fbm(uv,vec2(15.),5), fine=vn(uv,vec2(260.));
    col=mix(vec3(.022,.055,.008),vec3(.13,.20,.028),n)*(.55+.7*(1.-w.x))*(.75+.5*fine);
    height=(1.-w.x)*.7+fine*.3; rough=.98; ao=.55+.45*(1.-w.x);` },
  sand: { size: 512, tile: 3.0, bump: 0.02, glsl: `
    float n=fbm(uv,vec2(16.),5), fine=vn(uv,vec2(380.)); vec3 w=worley(uv,vec2(26.));
    col=vec3(.42,.32,.19)*(.78+.34*n)*(.82+.36*fine);
    col=mix(col,vec3(.25,.21,.155),smoothstep(.17,.08,w.x)*step(.86,w.z));
    height=n*.5+fine*.2; rough=.93; ao=1.;` },
};

const VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
const surfaceFragment = (glsl) => `
varying vec2 vUv; uniform int uPass; ${NOISE}
void main(){
  vec2 uv=vUv; vec3 col=vec3(.5); float height=0., rough=.8, ao=1.;
  { ${glsl} }
  if(uPass==0) gl_FragColor=vec4(col,1.);
  else gl_FragColor=vec4(clamp(height,0.,1.), rough, ao, 1.);
}`;
// packed = true writes (normal.x, normal.y, roughness, ao) for texture arrays
const NORMAL_FRAG = `
varying vec2 vUv; uniform sampler2D tData; uniform float uStrength, uTexel; uniform int uPass;
float H(vec2 o){ return textureLod(tData, vUv+o*uTexel, 0.).r; }
void main(){
  vec4 d=textureLod(tData,vUv,0.);
  if(uPass==1){ gl_FragColor=vec4(d.b, d.g, 0., 1.); return; }
  float dx=(H(vec2(1,0))-H(vec2(-1,0)))*uStrength, dy=(H(vec2(0,1))-H(vec2(0,-1)))*uStrength;
  vec3 n=normalize(vec3(-dx,-dy,1.));
  if(uPass==2) gl_FragColor=vec4(n.xy*.5+.5, d.g, d.b);
  else gl_FragColor=vec4(n*.5+.5,1.);
}`;

export function createBaker(renderer) {
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  quad.frustumCulled = false;
  scene.add(quad);
  const anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const normalMat = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: NORMAL_FRAG, depthTest: false, depthWrite: false,
    uniforms: { tData: { value: null }, uStrength: { value: 1 }, uTexel: { value: 1 / 512 }, uPass: { value: 0 } },
  });
  const draw = (material, target, layer = 0) => {
    quad.material = material;
    renderer.setRenderTarget(target, layer);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
  };
  const params = (colorSpace = THREE.NoColorSpace) => ({
    depthBuffer: false, stencilBuffer: false, generateMipmaps: true, colorSpace,
    minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
    wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy,
  });
  const surfaceMaterial = (def) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: surfaceFragment(def.glsl), uniforms: { uPass: { value: 0 } }, depthTest: false, depthWrite: false });
  const strength = (def, size) => (def.bump * size) / (2 * def.tile);

  function bake(def) {
    const size = def.size;
    const mat = surfaceMaterial(def);
    const data = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, type: THREE.UnsignedByteType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
    const map = new THREE.WebGLRenderTarget(size, size, params(THREE.SRGBColorSpace));
    const normal = new THREE.WebGLRenderTarget(size, size, params());
    const orm = new THREE.WebGLRenderTarget(size >> 1, size >> 1, params());
    mat.uniforms.uPass.value = 0; draw(mat, map);
    mat.uniforms.uPass.value = 1; draw(mat, data);
    normalMat.uniforms.tData.value = data.texture;
    normalMat.uniforms.uTexel.value = 1 / size;
    normalMat.uniforms.uStrength.value = strength(def, size);
    normalMat.uniforms.uPass.value = 0; draw(normalMat, normal);
    normalMat.uniforms.uPass.value = 1; draw(normalMat, orm);
    data.dispose(); mat.dispose();
    return { map: map.texture, normalMap: normal.texture, orm: orm.texture, tile: def.tile };
  }

  /** Bake several surfaces into two texture arrays: albedo (sRGB) and (normal.xy, roughness, ao). */
  function bakeArray(defs, size = 1024) {
    const make = (colorSpace) => {
      const t = new THREE.WebGLArrayRenderTarget(size, size, defs.length, params(colorSpace));
      Object.assign(t.texture, { colorSpace, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy });
      return t;
    };
    const albedo = make(THREE.SRGBColorSpace), packed = make(THREE.NoColorSpace);
    const data = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
    defs.forEach((def, i) => {
      const mat = surfaceMaterial(def);
      mat.uniforms.uPass.value = 0; draw(mat, albedo, i);
      mat.uniforms.uPass.value = 1; draw(mat, data);
      normalMat.uniforms.tData.value = data.texture;
      normalMat.uniforms.uTexel.value = 1 / size;
      normalMat.uniforms.uStrength.value = strength(def, size);
      normalMat.uniforms.uPass.value = 2; draw(normalMat, packed, i);
      mat.dispose();
    });
    data.dispose();
    return { albedo: albedo.texture, packed: packed.texture, tiles: defs.map((d) => d.tile) };
  }

  return { bake, bakeArray };
}
