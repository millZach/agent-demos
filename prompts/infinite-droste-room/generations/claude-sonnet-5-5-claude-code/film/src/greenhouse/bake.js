// The kit's surface baker, extended with its own inputs, a glow map and noise that tiles.
import * as THREE from 'three';
import { NOISE } from '../common.js';

const PRELUDE = /* glsl */ `
${NOISE}
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float n2(vec2 x){ vec2 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float f2(vec2 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*n2(p); p=mat2(1.6,1.2,-1.2,1.6)*p+vec2(3.7,9.2); a*=0.5; } return s; }
vec3 worley(vec2 p){ vec2 i=floor(p), f=fract(p); float d1=8.0, d2=8.0, id=0.0;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y); vec2 o=vec2(h21(i+g), h21(i+g+19.7)); float d=length(g+o-f);
    if(d<d1){ d2=d1; d1=d; id=h21(i+g+7.3); } else if(d<d2) d2=d; }
  return vec3(d1, d2, id); }
// the same, repeating every \`per\` cells, for textures that tile
float pn(vec2 x, vec2 per){ vec2 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f); vec2 a=mod(i, per), b=mod(i+1.0, per);
  return mix(mix(h21(a), h21(vec2(b.x,a.y)), f.x), mix(h21(vec2(a.x,b.y)), h21(b), f.x), f.y); }
float pf(vec2 x, vec2 per){ float s=0.0, a=0.5; for(int i=0;i<5;i++){ s+=a*pn(x, per); x*=2.0; per*=2.0; a*=0.5; } return s; }
vec3 pworley(vec2 p, vec2 per){ vec2 i=floor(p), f=fract(p); float d1=8.0, d2=8.0, id=0.0;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y), c=mod(i+g, per); vec2 o=vec2(h21(c), h21(c+19.7)); float d=length(g+o-f);
    if(d<d1){ d2=d1; d1=d; id=h21(c+7.3); } else if(d<d2) d2=d; }
  return vec3(d1, d2, id); }
`;

const VERT = 'varying vec2 vUv; void main(){ vUv = position.xy*0.5+0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const pass = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false });
const triangle = new THREE.BufferGeometry();
triangle.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const quadCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

const toNormal = pass({ tData: { value: null }, uTexel: { value: new THREE.Vector2() }, uRelief: { value: 1 } }, `
  uniform sampler2D tData; uniform vec2 uTexel; uniform float uRelief;
  void main(){
    float dx = textureLod(tData, vUv + vec2(uTexel.x, 0.0), 0.0).r - textureLod(tData, vUv - vec2(uTexel.x, 0.0), 0.0).r;
    float dy = textureLod(tData, vUv + vec2(0.0, uTexel.y), 0.0).r - textureLod(tData, vUv - vec2(0.0, uTexel.y), 0.0).r;
    gl_FragColor = vec4(normalize(vec3(-dx*uRelief, -dy*uRelief, 1.0))*0.5+0.5, 1.0);
  }`);
const toORM = pass({ tData: { value: null } }, `
  uniform sampler2D tData;
  void main(){ vec3 d = textureLod(tData, vUv, 0.0).rgb; gl_FragColor = vec4(1.0, clamp(d.g, 0.02, 1.0), clamp(d.b, 0.0, 1.0), 1.0); }`);

/**
 * `body` reads `vec2 uv` and sets `albedo` (linear), `height`, `rough`, `metal` and, when
 * `glow` is asked for, `emit`.
 *
 * The textures come back at once and are filled when `ready` resolves, so that the shader can
 * compile while the geometry that will wear them is being built.
 */
export function bake(renderer, { width, height, body, pars = '', relief = 1, uniforms = {}, wrap = false, glow = false }) {
  const surface = pass({ uData: { value: 0 }, ...uniforms }, `uniform int uData;
    ${PRELUDE}
    ${pars}
    void main(){
      vec2 uv = vUv;
      vec3 albedo = vec3(0.5), emit = vec3(0.0); float height = 0.0, rough = 0.5, metal = 0.0;
      { ${body} }
      gl_FragColor = uData == 0 ? vec4(albedo, 1.0) : uData == 1 ? vec4(height, rough, metal, 1.0) : vec4(emit, 1.0);
    }`);
  const scene = new THREE.Scene();
  const quad = new THREE.Mesh(triangle, surface);
  quad.frustumCulled = false;
  scene.add(quad);
  const make = (srgb) => {
    const rt = new THREE.WebGLRenderTarget(width, height, {
      depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
      colorSpace: srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace,
    });
    rt.texture.anisotropy = 8;
    if (wrap) rt.texture.wrapS = rt.texture.wrapT = THREE.RepeatWrapping;
    return rt;
  };
  const data = new THREE.WebGLRenderTarget(width, height, { depthBuffer: false, type: THREE.HalfFloatType });
  renderer.setRenderTarget(data);
  const compiled = renderer.compileAsync(scene, quadCamera);
  renderer.setRenderTarget(null);
  const draw = (material, target) => {
    quad.material = material;
    renderer.setRenderTarget(target);
    renderer.render(scene, quadCamera);
  };
  const map = make(true), normal = make(false), orm = make(false), emissive = glow ? make(true) : null;
  const fill = () => {
    draw(surface, map);
    surface.uniforms.uData.value = 1;
    draw(surface, data);
    toNormal.uniforms.tData.value = toORM.uniforms.tData.value = data.texture;
    toNormal.uniforms.uTexel.value.set(1 / width, 1 / height);
    toNormal.uniforms.uRelief.value = relief;
    draw(toNormal, normal);
    draw(toORM, orm);
    if (glow) {
      surface.uniforms.uData.value = 2;
      draw(surface, emissive);
    }
    renderer.setRenderTarget(null);
    data.dispose();
    surface.dispose();
  };
  const out = { map: map.texture, normalMap: normal.texture, orm: orm.texture, ready: compiled.then(fill) };
  if (glow) out.emissiveMap = emissive.texture;
  return out;
}
