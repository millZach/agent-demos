// The sculpted toys (tools/cars.py, tools/props.py): how they are loaded and what they are made of.
// Every model carries its own colour, crevice shading, roughness, metal and lacquer per point. Cars add a painted sheet on top.
import * as THREE from 'three';
import { sunlit } from './room.js';

const T = {}; // everything loaded
export const toys = T;
const CHUNK = THREE.ShaderChunk, must = (s, a, b) => { if (!s.includes(a)) console.error('a shader patch did not fit this three.js:', a.slice(0, 60)); return s.replace(a, () => b); };

export async function loadToys({ phone = false, base = './assets/' } = {}) {
  const pics = new THREE.TextureLoader(), got = (p) => fetch(base + p).then((r) => { if (!r.ok) throw new Error(`${p}: ${r.status}`); return r; }), t = phone ? '-s' : '';
  const [info, bin, map, nr, mc, fur] = await Promise.all([got('toys.json').then((r) => r.json()), got('toys.bin').then((r) => r.arrayBuffer()), ...[`cars${t}.webp`, `cars_nr${t}.webp`, `cars_mc${t}.webp`, 'fur.png'].map((f) => pics.loadAsync(base + f))]);
  for (const x of [map, nr, mc]) { x.flipY = false; x.anisotropy = phone ? 4 : 8; } map.colorSpace = THREE.SRGBColorSpace; fur.wrapS = fur.wrapT = THREE.RepeatWrapping; fur.anisotropy = 4;
  return Object.assign(T, { info, bin, map, nr, mc, fur, phone, geos: {} });
}
export function geo(name) {
  if (T.geos[name]) return T.geos[name];
  const s = T.info.models[name], g = new THREE.BufferGeometry(), b4 = (A, at) => new THREE.BufferAttribute(new A(T.bin, at, s.n * 4), 4, true);
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(T.bin, s.pos, s.n * 3), 3)); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int8Array(T.bin, s.nor, s.n * 4), 4), 3, 0, true));
  g.setAttribute('tint', b4(Uint8Array, s.col)); g.setAttribute('aux', b4(Uint8Array, s.aux)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(T.bin, s.uv, s.n * 2), 2)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(T.bin, s.ix, s.count), 1));
  return (T.geos[name] = g);
}
// how bright the room is at this place on the track, against the middle of the room where its reflection picture was taken
export function glowAt(s, out) {
  const G = T.info.glow, n = G.length, x = (((s / T.info.glowStep) % n) + n) % n, i = Math.floor(x), f = x - i, a = G[i], b = G[(i + 1) % n], e = T.info.envUp;
  return out.setRGB(...[0, 1, 2].map((k) => Math.min(3, Math.max(0.12, (a[k] + (b[k] - a[k]) * f) / e[k]))));
}
const GLOW_END = `float ao = clamp( vTint.a, 0.0, 1.0 ), sees = saturate( dot( geometryNormal, geometryViewDir ) ), so = saturate( pow( sees + ao, exp2( - 16.0 * material.roughness - 1.0 ) ) - 1.0 + ao );
  vec3 amb = GLOW; reflectedLight.indirectDiffuse *= ao * amb; amb = mix( vec3( dot( amb, vec3( 0.333 ) ) ), amb, 0.5 ); amb = mix( vec3( 1.0 ), amb, 0.75 ); reflectedLight.indirectSpecular *= so * amb;
  #ifdef USE_CLEARCOAT
  clearcoatSpecularIndirect *= so * amb;
  #endif`;

// plastic, chrome, paint. paint: use the cars' painted sheet. many: one brightness per copy instead of one for all
export function toyMat({ paint = false, many = false } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: 0.035 }), glow = (m.userData.glow = { value: new THREE.Color(1, 1, 1) });
  if (paint) { m.map = T.map; m.normalMap = T.nr; } m.userData.kind = 'toy' + paint + many;
  return sunlit(m, (sh) => {
    sh.uniforms.uGlow = glow; sh.uniforms.tMC = { value: T.mc }; let v = sh.vertexShader, f = sh.fragmentShader;
    v = must(v, '#include <common>', `#include <common>\nattribute vec4 tint; attribute vec4 aux; ${many ? 'attribute vec3 glow; varying vec3 vGlow;' : ''} varying vec4 vTint; varying vec4 vAux; varying vec3 vObj;`);
    v = must(v, '#include <begin_vertex>', `#include <begin_vertex>\nvTint = tint; vAux = aux; vObj = position; ${many ? 'vGlow = glow;' : ''}`);
    f = must(f, '#include <common>', `#include <common>\nuniform vec3 uGlow; uniform sampler2D tMC; varying vec4 vTint; varying vec4 vAux; varying vec3 vObj; ${many ? 'varying vec3 vGlow;' : ''}\nvec3 speck( vec3 c ) { c = fract( c * vec3( 0.1031, 0.1030, 0.0973 ) ); c += dot( c, c.yxz + 33.33 ); return fract( ( c.xxy + c.yxx ) * c.zyx ); }`);
    f = must(f, '#include <color_fragment>', `diffuseColor.rgb *= pow( clamp( vTint.rgb, 0.0, 1.0 ), vec3( 2.2 ) ); vec3 mc = vec3( 1.0 ), nr = vec3( 0.5, 0.5, 1.0 );\n${paint ? 'mc = texture2D( tMC, vMapUv ).rgb; nr = texture2D( normalMap, vNormalMapUv ).rgb;' : ''}`);
    f = must(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = clamp( vAux.x, 0.0, 1.0 ) * nr.b;'); f = must(f, '#include <metalnessmap_fragment>', 'float metalnessFactor = clamp( vAux.y, 0.0, 1.0 ) * mc.r;');
    f = must(f, '#include <normal_fragment_maps>', `${paint ? 'vec3 mapN = vec3( nr.xy * 2.0 - 1.0, 0.0 ); mapN.y = - mapN.y; mapN.z = sqrt( max( 0.05, 1.0 - dot( mapN.xy, mapN.xy ) ) ); normal = normalize( tbn * mapN );' : ''}
      vec3 coatN = normal; float fine = length( fwidth( vObj ) ); // metal flakes under the lacquer, each tipped its own way
      if ( vAux.w > 0.5 && mc.g > 0.5 && fine < 0.016 ) normal = normalize( normal + ( speck( floor( vObj * 230.0 ) ) - 0.5 ) * 0.34 * metalnessFactor * smoothstep( 0.016, 0.004, fine ) );`);
    f = must(f, '#include <clearcoat_normal_fragment_begin>', 'vec3 clearcoatNormal = coatN;');
    f = must(f, '#include <lights_physical_fragment>', must(CHUNK.lights_physical_fragment, 'material.clearcoat = clearcoat;', 'material.clearcoat = clearcoat * clamp( vAux.z, 0.0, 1.0 ) * mc.g;'));
    f = must(f, '#include <aomap_fragment>', GLOW_END.replace('GLOW', many ? 'vGlow' : 'uGlow')); sh.vertexShader = v; sh.fragmentShader = f;
  });
}
export function toy(name, glow) { const m = new THREE.Mesh(geo(name), toyMat()); if (glow) m.material.userData.glow.value.copy(glow); m.castShadow = m.receiveShadow = true; return m; }
// print on a sticker, lit like everything near it
export function sticker(map, glow, opts = {}) {
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.62, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, ...opts }), u = { value: glow.clone() }; m.userData.kind = 'sticker' + !!opts.transparent;
  return sunlit(m, (sh) => { sh.uniforms.uGlow = u; sh.fragmentShader = must(must(sh.fragmentShader, '#include <common>', '#include <common>\nuniform vec3 uGlow;'), '#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= uGlow; reflectedLight.indirectSpecular *= uGlow;'); });
}

// ---- fur: the skin drawn again and again, each copy a little further out and keeping only the hairs that reach that far
const BEND = `uniform vec3 uA, uB, uC; mat3 bent; vec3 bentAt;
  void bendTo( float y ) { float t = clamp( y / 17.0, -0.06, 1.06 ); bentAt = mix( mix( uA, uB, t ), mix( uB, uC, t ), t ); vec3 T = normalize( mix( uB - uA, uC - uB, clamp( t, 0.0, 1.0 ) ) ), Z = normalize( cross( vec3( 1.0, 0.0, 0.0 ), T ) ); bent = mat3( cross( T, Z ), T, Z ); bentAt += T * ( y - clamp( y, -1.02, 18.02 ) ); }`;
export const furTime = { value: 0 };
function furMat(glow, bend) {
  const m = new THREE.MeshStandardMaterial({ roughness: 0.62, metalness: 0, alphaTest: 0.5 }); m.alphaToCoverage = true; m.userData.kind = 'fur' + !!bend;
  return sunlit(m, (sh) => {
    Object.assign(sh.uniforms, { uGlow: { value: glow }, tFur: { value: T.fur }, uTime: furTime }, bend || {}); let v = sh.vertexShader, f = sh.fragmentShader;
    v = must(v, '#include <common>', `#include <common>\nattribute vec4 tint; attribute vec4 aux; attribute float layer; uniform float uTime; varying vec4 vTint; varying vec2 vFur; varying float vH; varying vec3 vComb; ${bend ? BEND : ''}`);
    v = must(v, '#include <beginnormal_vertex>', `vec3 comb = aux.yzw * 2.0 - 1.0, objectNormal = normal; ${bend ? 'bendTo( position.y ); objectNormal = bent * normal;' : ''}`);
    v = must(v, '#include <begin_vertex>', `float len = aux.x * 2.0, h = layer; vTint = tint; vFur = uv; vH = h;
      vec3 lift = normal * len * ( 0.62 * h - 0.14 * h * h ) + comb * len * 0.85 * pow( h, 1.35 ); lift.x += sin( uTime * 1.3 + position.y * 0.7 + position.z ) * 0.03 * h * h * len;
      vec3 transformed = position + lift; ${bend ? 'transformed = bentAt + bent * vec3( transformed.x, transformed.y - position.y, transformed.z ); comb = bent * comb;' : ''} vComb = normalMatrix * comb;`);
    f = must(f, '#include <common>', '#include <common>\nuniform vec3 uGlow; uniform sampler2D tFur; varying vec4 vTint; varying vec2 vFur; varying float vH; varying vec3 vComb;');
    f = must(f, '#include <color_fragment>', `vec4 hair = texture2D( tFur, vFur ); float pale = dot( vTint.rgb, vec3( 0.333 ) ); pale *= pale; diffuseColor.rgb = pow( clamp( vTint.rgb, 0.0, 1.0 ), vec3( 2.2 ) ) * mix( 0.70 + 0.62 * hair.g, 0.90 + 0.20 * hair.g, pale ) * mix( 0.42, 1.16, vH ); diffuseColor.a = vH > 0.0 ? clamp( ( hair.r - vH ) * 6.0 + 0.55, 0.0, 1.0 ) : 1.0;`);
    f = must(f, '#include <normal_fragment_maps>', 'normal = normalize( normal + ( hair.g - 0.5 ) * mix( 0.9, 0.4, pale ) * cross( normal, normalize( vComb + 1e-4 ) ) + vComb * 0.25 );');
    f = must(f, '#include <aomap_fragment>', 'float ao = clamp( vTint.a, 0.0, 1.0 ) * mix( 0.38, 1.0, vH ); reflectedLight.indirectDiffuse *= ao * uGlow * 1.15; reflectedLight.indirectSpecular *= ao * uGlow * 0.6; reflectedLight.directDiffuse *= mix( 0.45, 1.0, vH ); reflectedLight.directSpecular *= vH * 0.6;');
    sh.vertexShader = v; sh.fragmentShader = f;
  });
}
export function furry(name, glow, layers, bend) { // skin + hair. Returns a group; userData.hair is the part whose number of layers may change
  const g = new THREE.Group(), base = geo(name), mat = furMat(glow, bend), skin = new THREE.Mesh(base, mat); skin.castShadow = skin.receiveShadow = true;
  const ig = new THREE.InstancedBufferGeometry(); ig.index = base.index; for (const k in base.attributes) ig.setAttribute(k, base.attributes[k]); base.computeBoundingSphere(); ig.boundingSphere = base.boundingSphere.clone(); ig.boundingSphere.radius += 2;
  ig.setAttribute('layer', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: layers }, (_, i) => (i + 1) / layers)), 1)); ig.instanceCount = layers;
  const hair = new THREE.Mesh(ig, mat); hair.receiveShadow = true; g.add(skin, hair); g.userData.hair = hair;
  if (bend) { // its shadow has to bend too
    const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); d.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, bend); sh.vertexShader = must(must(sh.vertexShader, '#include <common>', '#include <common>\n' + BEND), '#include <begin_vertex>', 'bendTo( position.y ); vec3 transformed = bentAt + bent * vec3( position.x, 0.0, position.z );'); }; skin.customDepthMaterial = d; skin.frustumCulled = hair.frustumCulled = false;
  }
  return g;
}
// a cat's eye: gold-green iris with fibres, slit pupil, wet surface
export function catEye(glow, pupil) {
  const m = new THREE.MeshPhysicalMaterial({ roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.02 }); m.userData.kind = 'eye';
  return sunlit(m, (sh) => {
    sh.uniforms.uGlow = { value: glow }; sh.uniforms.uPupil = pupil; sh.vertexShader = must(must(sh.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vObj;'), '#include <begin_vertex>', '#include <begin_vertex>\nvObj = normal;'); let f = sh.fragmentShader;
    f = must(f, '#include <common>', '#include <common>\nuniform vec3 uGlow; uniform float uPupil; varying vec3 vObj; float h1( float n ) { return fract( sin( n * 91.7 ) * 4375.5 ); }');
    f = must(f, '#include <color_fragment>', `vec3 o = normalize( vObj ); vec2 q = o.xy; float r = length( q ), a = atan( q.y, q.x ) * 26.0, i0 = floor( a ), fib = mix( h1( i0 ), h1( i0 + 1.0 ), smoothstep( 0.0, 1.0, fract( a ) ) );
      vec3 iris = mix( vec3( 0.62, 0.36, 0.05 ), vec3( 0.36, 0.42, 0.07 ), smoothstep( 0.18, 0.62, r + ( fib - 0.5 ) * 0.22 ) ) * ( 0.65 + 0.6 * fib ); iris *= 1.0 - 0.85 * smoothstep( 0.66, 0.82, r );
      float slit = length( vec2( q.x / uPupil, q.y / 0.66 ) ); iris = mix( vec3( 0.004 ), iris, smoothstep( 0.88, 1.06, slit ) ); if ( o.z > 0.0 ) iris = vec3( 0.05 ); diffuseColor.rgb = iris * ( 1.0 - 0.65 * smoothstep( 0.25, 0.75, q.y ) );`);
    sh.fragmentShader = must(f, '#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= uGlow * 1.3; clearcoatSpecularIndirect *= 0.8 * uGlow;');
  });
}
// glass marble: a twisted ribbon of colour seen through the ball
export function marbleMat() {
  const m = new THREE.MeshPhysicalMaterial({ roughness: 0.03, metalness: 0, ior: 1.5, envMapIntensity: 1.1 }); m.userData.kind = 'marble';
  return sunlit(m, (sh) => {
    sh.vertexShader = must(must(sh.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vObj;'), '#include <begin_vertex>', '#include <begin_vertex>\nvObj = normal;');
    sh.fragmentShader = must(must(sh.fragmentShader, '#include <common>', '#include <common>\nvarying vec3 vObj;'), '#include <color_fragment>', `vec3 nn = normalize( vObj ), toCam = normalize( ( vec4( normalize( vViewPosition ), 0.0 ) * viewMatrix ).xyz ), ray = refract( - toCam, nn, 0.667 ), glass = vec3( 0.30, 0.36, 0.35 ); float got = 0.0, shade = 0.0;
      for ( int i = 1; i <= 7; i ++ ) { vec3 p = nn + ray * 0.24 * float( i ); float l = length( p ), tw = p.y * 2.6, w = abs( p.x * cos( tw ) + p.z * sin( tw ) ); float d = smoothstep( 0.24, 0.08, w ) * smoothstep( 0.80, 0.66, l ); if ( d > got ) { got = d; shade = 0.75 + 0.5 * p.y; } }
      diffuseColor.rgb = mix( glass * ( 0.55 + 0.75 * smoothstep( -0.2, -0.9, ray.y * nn.y ) ), vColor.rgb * shade, got );`);
  });
}
