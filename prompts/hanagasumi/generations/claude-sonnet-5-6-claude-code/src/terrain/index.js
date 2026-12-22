// The island itself: splat-mapped ground, rocky underside, islets, retaining walls, canal walls and steps.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Builder } from '../kit/geo.js';
import { makeRng } from '../kit/rng.js';
import { noise2, clamp, smoothstep, mix, GLSL_NOISE } from '../kit/noise.js';
import { mainShell, mainCrags, isletRock } from './rock.js';

const CTL = 2048;

// ---------- control (splat) textures painted from the layout ----------
function paintControls(layout) {
  const half = layout.grid.half, scale = CTL / (half * 2);
  // shapes are drawn sharp on a scratch canvas, then copied once through a blur
  const make = () => { const c = document.createElement('canvas'); c.width = c.height = CTL; return c; };
  const canvas = make(), scratch = make();
  const out2d = canvas.getContext('2d', { willReadFrequently: true });
  const g = scratch.getContext('2d');
  const tx = (x) => (x + half) * scale, tz = (z) => (z + half) * scale;
  const poly = (pts) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(tx(p[0]), tz(p[1])) : g.moveTo(tx(p[0]), tz(p[1])))); g.closePath(); g.fill(); };
  const rect = (r) => g.fillRect(tx(r.x0), tz(r.z0), (r.x1 - r.x0) * scale, (r.z1 - r.z0) * scale);
  const line = (pts, width, a = 0, b = 1) => { g.lineWidth = width * scale; g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(tx(p[a]), tz(p[b])) : g.moveTo(tx(p[a]), tz(p[b])))); g.stroke(); };
  const disc = (x, z, r) => { g.beginPath(); g.arc(tx(x), tz(z), r * scale, 0, Math.PI * 2); g.fill(); };
  const orect = (x, z, w, d, yaw) => { g.save(); g.translate(tx(x), tz(z)); g.rotate(-yaw); g.fillRect((-w / 2) * scale, (-d / 2) * scale, w * scale, d * scale); g.restore(); };
  const out = [new Uint8Array(CTL * CTL * 4), new Uint8Array(CTL * CTL * 4)];
  const channel = (tex, ch, blur, draw) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, CTL, CTL);
    g.fillStyle = g.strokeStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round';
    draw((v) => { const c = Math.round(v * 255); g.fillStyle = g.strokeStyle = `rgb(${c},${c},${c})`; });
    out2d.filter = blur ? `blur(${blur * scale}px)` : 'none';
    out2d.drawImage(scratch, 0, 0);
    const data = out2d.getImageData(0, 0, CTL, CTL).data;
    for (let i = 0; i < CTL * CTL; i++) out[tex][i * 4 + ch] = data[i * 4];
  };
  const { roads, TEMPLE, SHRINE, GRAND_PAGODA, CASTLE, PLAZAS, CITY_ZONE, rivers, lake, ponds, fields, paddies, villagePads, toriiPath, BAMBOO_GROVE } = layout;
  // paving
  channel(0, 0, 0.25, () => {
    for (const r of roads) if (r.kind !== 'path') line(r.pts, r.width);
    for (const p of PLAZAS) rect(p);
    rect(GRAND_PAGODA.platform);
    line(toriiPath, 3.4, 0, 2);
    orect(TEMPLE.hall.x, TEMPLE.hall.z + 12, 6, 14, 0);
  });
  // packed earth
  channel(0, 1, 1.4, (v) => {
    v(0.82); poly(CITY_ZONE);
    v(1); for (const r of roads) if (r.kind === 'path') line(r.pts, r.width);
    v(0.8); for (const h of villagePads) disc(h.x, h.z, Math.hypot(h.w, h.d) * 0.62);
    v(0.75); rect(CASTLE.platform);
  });
  // gravel
  channel(0, 2, 0.5, (v) => {
    rect(TEMPLE.gravel);
    v(0.8); disc(SHRINE.x, SHRINE.z, SHRINE.r - 2);
    v(0.55); rect(TEMPLE.rect);
    v(0.7); for (const r of rivers) line(r.pts, 11, 0, 1);
    v(0); poly(lake.polygon); // no river bed out in the lake, where it shows through as a pale tongue
  });
  // tilled soil
  channel(0, 3, 0.4, () => {
    for (const f of fields) orect(f.x, f.z, f.w, f.d, f.yaw);
    for (const p of paddies) poly(p.polygon);
  });
  // sand
  channel(1, 0, 2.2, () => { g.lineWidth = 9 * scale; g.beginPath(); lake.polygon.forEach((p, i) => (i ? g.lineTo(tx(p[0]), tz(p[1])) : g.moveTo(tx(p[0]), tz(p[1])))); g.closePath(); g.stroke(); });
  // moss
  channel(1, 1, 6, (v) => {
    v(0.75); rect({ x0: TEMPLE.rect.x0 - 6, x1: TEMPLE.rect.x1 + 6, z0: TEMPLE.rect.z0 - 6, z1: TEMPLE.rect.z1 + 6 });
    v(0.85); disc(BAMBOO_GROVE.x, BAMBOO_GROVE.z, BAMBOO_GROVE.r);
    v(0.6); line(toriiPath, 11, 0, 2);
    for (const p of ponds) disc(p.x, p.z, p.r + 5);
  });
  // wet banks
  channel(1, 2, 0.8, () => {
    for (const r of rivers) for (let i = 0; i + 1 < r.pts.length; i++) line([r.pts[i], r.pts[i + 1]], r.pts[i][3] + 1.6);
    g.lineWidth = 2.2 * scale; g.beginPath(); lake.polygon.forEach((p, i) => (i ? g.lineTo(tx(p[0]), tz(p[1])) : g.moveTo(tx(p[0]), tz(p[1])))); g.closePath(); g.fill(); g.stroke();
    for (const p of ponds) disc(p.x, p.z, p.r + 0.6);
  });
  return out.map((data) => {
    const t = new THREE.DataTexture(data, CTL, CTL, THREE.RGBAFormat, THREE.UnsignedByteType);
    t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
    return t;
  });
}

// ---------- ground material ----------
const LAYERS = ['grass', 'dirt', 'paving', 'gravel', 'soil', 'rock', 'sand', 'moss'];

function groundMaterial(kit, controls) {
  const arrays = kit.baker.bakeArray(LAYERS.map((n) => kit.SURFACES[n]), 1024);
  const noise = kit.surface('plaster').map;
  const material = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0, envMapIntensity: 0.6 });
  material.name = 'ground';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, {
      uAlb: { value: arrays.albedo }, uPack: { value: arrays.packed }, uTile: { value: arrays.tiles },
      uCtl1: { value: controls[0] }, uCtl2: { value: controls[1] },
    });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGroundP; varying vec3 vGroundN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGroundP = (modelMatrix*vec4(transformed,1.0)).xyz; vGroundN = normalize(mat3(modelMatrix)*objectNormal);');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
precision highp sampler2DArray;
uniform sampler2DArray uAlb, uPack; uniform float uTile[${LAYERS.length}]; uniform sampler2D uCtl1, uCtl2;
varying vec3 vGroundP; varying vec3 vGroundN;
${GLSL_NOISE}
#define gn kitNoise
vec3 gAlbedo; vec3 gNormal; float gRough;
void groundBlend(){
  vec3 P=vGroundP, N=normalize(vGroundN);
  vec2 dx=dFdx(P.xz), dy=dFdy(P.xz);
  vec3 dPx=dFdx(P), dPy=dFdy(P);
  float inMap = step(max(abs(P.x),abs(P.z)), 329.0);
  vec2 cuv=(P.xz+330.0)/660.0;
  vec4 c1=texture(uCtl1,cuv)*inMap, c2=texture(uCtl2,cuv)*inMap;
  // rotated octaves so the value noise never shows its grid
  mat2 rot=mat2(0.8,0.6,-0.6,0.8);
  float big=gn(rot*P.xz/41.0), mid=gn(rot*P.xz/11.0+7.3)*0.62+gn(rot*rot*P.xz/4.3+1.9)*0.38, fine=gn(rot*P.xz/1.7+3.1);
  float jitter=(mid-0.5)*0.5+(fine-0.5)*0.35;
  vec3 alb=vec3(0.0); vec2 nxy=vec2(0.0); float rough=0.9, ao=1.0;
  #define LAYER(i, amount) { float ww=(amount); if(ww>0.002){ float t=uTile[i]; vec2 uv=P.xz/t; \\
    vec4 a=textureGrad(uAlb,vec3(uv,float(i)),dx/t,dy/t), k=textureGrad(uPack,vec3(uv,float(i)),dx/t,dy/t); \\
    alb=mix(alb,a.rgb,ww); nxy=mix(nxy,k.xy*2.0-1.0,ww); rough=mix(rough,k.z,ww); ao=mix(ao,k.w,ww); } }
  // grass, sampled at two scales to hide tiling
  LAYER(0, 1.0)
  // far away (the islets most of all) the tile's repeat reads as a checker: settle to its mean colour
  float farK=smoothstep(140.0,620.0,length(vViewPosition))*mix(0.4,1.0,1.0-inMap);
  alb=mix(alb, textureLod(uAlb,vec3(0.5,0.5,0.0),10.0).rgb, farK*0.85);
  vec3 g2=textureGrad(uAlb,vec3(P.zx/37.0,0.0),dy.yx/37.0,dx.yx/37.0).rgb;
  alb=mix(alb, alb*g2*11.0, 0.45*(1.0-farK*0.9));
  alb=mix(alb, alb*vec3(1.55,1.25,0.55), smoothstep(0.52,0.78,big)*0.7);
  alb*=0.86+0.28*mid;
  LAYER(7, smoothstep(0.3,0.7,c2.g+jitter*0.8)*0.9)
  // the islets lie outside the painted map: give their lawns mossy and bare patches of their own
  LAYER(7, (1.0-inMap)*smoothstep(0.46,0.72,mid*0.55+big*0.45)*0.85)
  LAYER(1, (1.0-inMap)*smoothstep(0.66,0.82,mid*0.6+fine*0.4)*0.7)
  float city=smoothstep(0.35,0.75,c1.g+jitter);
  LAYER(1, city)
  // damp hollows, trodden pale patches and tufts creeping back over the bare earth
  float damp=smoothstep(0.5,0.74,gn(rot*P.xz/6.3+11.0)*0.65+gn(P.xz/2.1+4.0)*0.35);
  alb*=mix(1.0, mix(1.0,0.72,damp)*mix(1.0,1.18,smoothstep(0.58,0.8,gn(rot*rot*P.xz/8.7+31.0))), city);
  LAYER(7, city*smoothstep(0.69,0.86,gn(rot*P.xz/3.1+21.0)*0.7+fine*0.3)*0.7)
  LAYER(4, smoothstep(0.4,0.6,c1.a+jitter*0.2))
  LAYER(6, smoothstep(0.3,0.7,c2.r+jitter*0.9))
  LAYER(3, smoothstep(0.3,0.7,c1.b+jitter*0.5))
  LAYER(2, smoothstep(0.42,0.58,c1.r+jitter*0.12))
  // rock on steep ground, triplanar
  float slope=1.0-N.y;
  float rk=smoothstep(0.17,0.34,slope+(mid-0.5)*0.16+(fine-0.5)*0.07)*(1.0-smoothstep(0.3,0.6,c1.r));
  if(rk>0.002){
    float t=uTile[5]; vec3 bw=pow(abs(N),vec3(4.0)); bw/=bw.x+bw.y+bw.z;
    vec4 ax=textureGrad(uAlb,vec3(P.zy/t,5.0),dPx.zy/t,dPy.zy/t), ay=textureGrad(uAlb,vec3(P.xz/t,5.0),dx/t,dy/t), az=textureGrad(uAlb,vec3(P.xy/t,5.0),dPx.xy/t,dPy.xy/t);
    vec4 kx=textureGrad(uPack,vec3(P.zy/t,5.0),dPx.zy/t,dPy.zy/t), ky=textureGrad(uPack,vec3(P.xz/t,5.0),dx/t,dy/t), kz=textureGrad(uPack,vec3(P.xy/t,5.0),dPx.xy/t,dPy.xy/t);
    vec3 rock=ax.rgb*bw.x+ay.rgb*bw.y+az.rgb*bw.z;
    // moss and grass caught on ledges
    rock=mix(rock, alb*0.8, smoothstep(0.68,0.9,N.y+(mid-0.5)*0.3)*0.8);
    alb=mix(alb,rock,rk);
    vec3 nx_=vec3(0.0,(kx.y*2.0-1.0),(kx.x*2.0-1.0))*bw.x, nz_=vec3((kz.x*2.0-1.0),(kz.y*2.0-1.0),0.0)*bw.z, ny_=vec3(ky.x*2.0-1.0,0.0,ky.y*2.0-1.0)*bw.y;
    N=normalize(N+(nx_+ny_+nz_)*rk*1.1);
    nxy*=1.0-rk; rough=mix(rough,0.9,rk); ao=mix(ao,kx.w*bw.x+ky.w*bw.y+kz.w*bw.z,rk);
  }
  float wet=smoothstep(0.25,0.75,c2.b+jitter*0.5);
  alb*=mix(1.0,0.5,wet); rough=mix(rough,0.35,wet);
  alb*=mix(1.0,ao,0.55);
  gAlbedo=alb; gRough=clamp(rough,0.2,1.0);
  gNormal=normalize(N+vec3(nxy.x,0.0,nxy.y)*0.9);
}`)
      .replace('#include <map_fragment>', 'groundBlend(); diffuseColor.rgb *= gAlbedo;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gRough;')
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix*vec4(gNormal,0.0)).xyz);');
  };
  material.customProgramCacheKey = () => 'sakura-ground';
  return material;
}

/** Stratified cliff material for the underside: triplanar rock with coloured bands by height. */
function cliffMaterial(kit) {
  const set = kit.surface('rock');
  const material = new THREE.MeshStandardMaterial({ roughness: 0.93, metalness: 0, envMapIntensity: 0.5 });
  material.name = 'cliff';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uRock: { value: set.map }, uRockN: { value: set.normalMap }, uMoss: { value: kit.surface('moss').map }, uBounce: { value: 0.66 } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aCav; varying float vCav; varying vec3 vCliffP; varying vec3 vCliffN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCav = aCav; vCliffP = (modelMatrix*vec4(transformed,1.0)).xyz; vCliffN = normalize(mat3(modelMatrix)*objectNormal);');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
uniform sampler2D uRock, uRockN, uMoss; uniform float uBounce; varying vec3 vCliffP; varying vec3 vCliffN; varying float vCav;
${GLSL_NOISE}
vec3 cliffNormal;
vec3 cliffBlend(){
  vec3 P=vCliffP, N=normalize(vCliffN);
  vec3 w=pow(abs(N),vec3(5.0)); w/=w.x+w.y+w.z;
  float t=1.0/13.0;
  vec3 ax=texture2D(uRock,P.zy*t).rgb, ay=texture2D(uRock,P.xz*t).rgb, az=texture2D(uRock,P.xy*t).rgb;
  vec3 col=ax*w.x+ay*w.y+az*w.z;
  // broad tone: blotches tens of metres across
  float big=kitNoise(vec2(P.x+P.z*0.4,P.y*1.6)*0.031)*0.65+kitNoise(vec2(P.z-P.x*0.4,P.y*1.3)*0.083+19.0)*0.35;
  col*=0.56+big*0.9;
  // strata: beds of different stone, gently folded, each with a pale lip over a shadowed seam
  float warp=kitNoise(P.xz*0.021)*6.0+kitNoise(vec2(P.x-P.z,P.x+P.z)*0.052)*2.0;
  warp+=sin(P.x*0.047+P.z*0.031)*3.2+sin(P.x*0.019-P.z*0.053)*2.6;
  // beds of uneven thickness
  float bed=(P.y+warp)/6.2;
  bed+=0.42*sin(bed*1.7)+0.23*sin(bed*0.63+1.3);
  float id=floor(bed), f=bed-id;
  float h1=fract(sin(id*91.7)*4375.85), h2=fract(sin(id*47.3+1.7)*2463.46);
  vec3 stone=mix(vec3(0.74,0.68,0.68),vec3(1.26,1.06,0.85),h1);
  stone=mix(stone,vec3(1.36,1.26,1.08),step(0.82,h2));
  stone=mix(stone,vec3(1.04,0.72,0.58),step(h2,0.13));
  col*=stone;
  // the beds fade in and out along the face, so they never read as painted hoops
  col*=mix(1.0, 0.8+0.4*kitNoise(vec2(P.x+P.z,P.y*2.3)*0.057+41.0), 0.8);
  float side=1.0-smoothstep(0.55,0.92,abs(N.y));
  float lip=smoothstep(0.76,0.93,f)*(1.0-smoothstep(0.96,1.0,f));
  float seam=1.0-smoothstep(0.02,0.2,f);
  float near=1.0-0.6*smoothstep(260.0,950.0,length(vViewPosition));
  lip*=near; seam*=near;
  col*=1.0+(0.34*lip-0.46*seam)*side;
  // thin partings inside each bed, faded out before they can shimmer
  float fine=(P.y+warp*1.15)/1.25;
  float keep=1.0-smoothstep(0.18,0.55,fwidth(fine));
  float part=(1.0-smoothstep(0.0,0.2,abs(fract(fine)-0.5)))*keep*side;
  col*=1.0-0.22*part;
  float moss=smoothstep(0.42,0.8,N.y+(kitNoise(P.xz*0.11)-0.5)*0.9+(kitNoise(P.xz*0.37+7.0)-0.5)*0.55);
  vec3 growth=texture2D(uMoss,P.xz*0.25).rgb*(0.75+1.1*kitNoise(P.xz*0.55)*kitNoise(P.xz*0.13+3.0)+0.3*kitNoise(P.xz*2.1));
  growth=mix(growth, growth*vec3(1.6,1.25,0.6), smoothstep(0.5,0.8,kitNoise(P.xz*0.085+11.0)));
  col=mix(col, growth, moss);
  // greenery hanging from the rim in ragged drapes, also gathering on the pale ledges
  float drape=(kitNoise(vec2((P.x+P.z)*0.23,P.y*0.05))*0.7+kitNoise(vec2((P.x-P.z)*0.61,P.y*0.13))*0.3)*0.36;
  float hang=smoothstep(-34.0,-3.0,P.y)*drape;
  col=mix(col, vec3(0.045,0.085,0.018), smoothstep(0.11,0.2,hang)*0.62);
  float tuft=smoothstep(0.55,0.85,texture2D(uMoss,vec2(P.x+P.y*0.3,P.z-P.y*0.3)*0.031).g*2.2)*lip*side;
  col=mix(col, vec3(0.06,0.11,0.022), tuft*0.55);
  col*=mix(0.6,1.0,smoothstep(-190.0,-20.0,P.y));
  // baked form: shadow in the crevices, worn pale stone on the lips
  col*=1.0+vCav*(vCav<0.0?0.62:0.34);
  // the same stone again, smaller: grain that breaks up the flat facets of the mesh close to
  float t2=t*3.7;
  col*=0.7+1.6*(texture2D(uRock,P.zy*t2+0.37).g*w.x+texture2D(uRock,P.xz*t2+0.37).g*w.y+texture2D(uRock,P.xy*t2+0.37).g*w.z);
  vec3 nx=texture2D(uRockN,P.zy*t).xyz*2.0-1.0, ny=texture2D(uRockN,P.xz*t).xyz*2.0-1.0, nz=texture2D(uRockN,P.xy*t).xyz*2.0-1.0;
  nx+=(texture2D(uRockN,P.zy*t2+0.37).xyz*2.0-1.0)*0.7; ny+=(texture2D(uRockN,P.xz*t2+0.37).xyz*2.0-1.0)*0.7; nz+=(texture2D(uRockN,P.xy*t2+0.37).xyz*2.0-1.0)*0.7;
  cliffNormal=normalize(N+(vec3(0.0,nx.y,nx.x)*w.x+vec3(ny.x,0.0,ny.y)*w.y+vec3(nz.x,nz.y,0.0)*w.z)*1.2+vec3(0.0,(0.85*lip-0.75*seam-0.3*part)*side,0.0));
  return col;
}`)
      .replace('#include <map_fragment>', 'diffuseColor.rgb *= cliffBlend();')
      .replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
      // the sunlit cloud sea throws light back up: warm towards the sun, violet away from it
      #if NUM_DIR_LIGHTS > 0
      {
        vec3 sunW=inverseTransformDirection(directionalLights[0].direction, viewMatrix);
        float toSun=dot(cliffNormal.xz, normalize(sunW.xz));
        float sees=clamp(0.62-cliffNormal.y*0.55,0.0,1.0);
        vec3 bounce=mix(vec3(0.10,0.075,0.22), vec3(0.92,0.43,0.20), smoothstep(-0.55,0.95,toSun))*sees;
        bounce*=smoothstep(4.0,-45.0,vCliffP.y)*(0.7+0.3*smoothstep(-200.0,-60.0,vCliffP.y));
        totalEmissiveRadiance += diffuseColor.rgb*bounce*clamp(1.0+vCav*0.8,0.25,1.6)*uBounce;
      }
      #endif`)
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix*vec4(cliffNormal,0.0)).xyz);');
  };
  material.customProgramCacheKey = () => 'sakura-cliff';
  return material;
}

// ---------- meshes ----------
function islandTop(layout, material, root) {
  const { n, step, half, heights, sdf } = layout.grid;
  const xOf = (i) => -half + i * step;
  const outline = layout.outline;
  const snapped = new Map();
  const snap = (i, j) => {
    const k = j * n + i;
    let p = snapped.get(k);
    if (!p) {
      const x = xOf(i), z = xOf(j);
      let best = Infinity, bx = x, bz = z;
      for (let a = 0, b = outline.length - 1; a < outline.length; b = a++) {
        const q = layout.segDist(x, z, outline[b][0], outline[b][1], outline[a][0], outline[a][1]);
        if (q.d < best) { best = q.d; bx = mix(outline[b][0], outline[a][0], q.t); bz = mix(outline[b][1], outline[a][1], q.t); }
      }
      snapped.set(k, (p = [bx, layout.heightAt(bx, bz), bz]));
    }
    return p;
  };
  // Canal banks: the grid cuts a diagonal canal in saw teeth that stick through its stone walls. Draw the
  // whole drop inside the wall instead: points beside a walled stretch move onto the wall line.
  const walled = (x, z, c) => {
    if (layout.rimDistance(x, z) < 1.2 || layout.pointInPolygon(x, z, layout.lake.polygon)) return false;
    for (const o of layout.canals) if (o !== c) for (let i = 0; i + 1 < o.pts.length; i++) if (layout.segDist(x, z, o.pts[i][0], o.pts[i][1], o.pts[i + 1][0], o.pts[i + 1][1]).d < o.width / 2 + 0.15) return false;
    for (const r of layout.rivers) for (let i = 0; i + 1 < r.pts.length; i++) if (layout.segDist(x, z, r.pts[i][0], r.pts[i][1], r.pts[i + 1][0], r.pts[i + 1][1]).d < r.pts[i][3] / 2) return false;
    return true;
  };
  const bank = (x, y, z, tucked) => {
    for (const c of layout.canals) {
      const half = c.width / 2, low = y < c.level - 1;
      let best = Infinity, px = 0, pz = 0;
      for (let s = 0; s + 1 < c.pts.length; s++) {
        const a = c.pts[s], b = c.pts[s + 1], q = layout.segDist(x, z, a[0], a[1], b[0], b[1]);
        // beyond either end of the canal there is no wall to hide the drop
        if (q.d < best) { best = q.d; const end = (s === 0 && q.t <= 0) || (s === c.pts.length - 2 && q.t >= 1); px = end ? NaN : mix(a[0], b[0], q.t); pz = mix(a[1], b[1], q.t); }
      }
      if (!Number.isFinite(px) || best < 0.1 || (low ? best < half - 1.1 || best > half + 0.6 : best > half + 3.4 || best < half - 0.2)) continue;
      // a lawn point sharing a cell with a bed point must come to the wall too, or a notch opens behind it
      const reach = half + (tucked ? 2.6 : 1.8);
      const k = (half + 0.3) / best, wx = px + (x - px) * k, wz = pz + (z - pz) * k;
      if (!walled(wx, wz, c)) continue;
      if (low) return [wx, y, wz];
      // beside the wall the lawn starts level with its top and rises gently, so no teeth show above it
      if (best <= reach) return [wx, Math.min(y, 2.7), wz];
      if (y > 2.7) return [x, mix(2.7, y, smoothstep(half + 0.3, half + 3.4, best)), z];
    }
    return null;
  };
  // whether grid point (i,j) is a canal-bed point that bank() lifts onto a wall line
  const bedCache = new Map();
  const bedMoved = (i, j) => {
    const k = j * n + i;
    if (sdf[k] < 0 || heights[k] >= -0.7) return false;
    if (!bedCache.has(k)) bedCache.set(k, !!bank(xOf(i), heights[k], xOf(j)));
    return bedCache.get(k);
  };
  const tucked = (i, j) => {
    if (heights[j * n + i] < -0.7) return false;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) if ((a || b) && bedMoved(clamp(i + a, 0, n - 1), clamp(j + b, 0, n - 1))) return true;
    return false;
  };
  const CHUNK = 66;
  for (let cj = 0; cj < n - 1; cj += CHUNK) {
    for (let ci = 0; ci < n - 1; ci += CHUNK) {
      const pos = [], nor = [], idx = [], ids = new Map();
      const vert = (i, j) => {
        const k = j * n + i;
        let v = ids.get(k);
        if (v !== undefined) return v;
        v = pos.length / 3;
        ids.set(k, v);
        const moved = sdf[k] >= 0 ? bank(xOf(i), heights[k], xOf(j), tucked(i, j)) : null;
        if (sdf[k] >= 0) pos.push(...(moved || [xOf(i), heights[k], xOf(j)])); else pos.push(...snap(i, j));
        const l = heights[j * n + Math.max(0, i - 1)], r = heights[j * n + Math.min(n - 1, i + 1)];
        const u = heights[Math.max(0, j - 1) * n + i], d = heights[Math.min(n - 1, j + 1) * n + i];
        const nx = l - r, ny = 2 * step, nz = u - d, len = Math.hypot(nx, ny, nz);
        // a bank top moved onto the wall line is flat lawn or paving, not the cliff its grid neighbours suggest
        if (moved && heights[k] > 1) nor.push(0, 1, 0); else nor.push(nx / len, ny / len, nz / len);
        return v;
      };
      for (let j = cj; j < Math.min(n - 1, cj + CHUNK); j++) {
        for (let i = ci; i < Math.min(n - 1, ci + CHUNK); i++) {
          if (sdf[j * n + i] < 0 && sdf[j * n + i + 1] < 0 && sdf[(j + 1) * n + i] < 0 && sdf[(j + 1) * n + i + 1] < 0) continue;
          const a = vert(i, j), b = vert(i + 1, j), c = vert(i + 1, j + 1), d = vert(i, j + 1);
          idx.push(a, d, c, a, c, b);
        }
      }
      if (!idx.length) continue;
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
      g.setIndex(idx);
      const mesh = new THREE.Mesh(g, material);
      mesh.name = 'ground';
      mesh.receiveShadow = true;
      // level paving and lawn cast no shadow anyone can see: skip them in the three shadow passes
      g.computeBoundingBox();
      const relief = g.boundingBox.max.y - g.boundingBox.min.y;
      mesh.castShadow = relief > 0.8;
      // gentle ground is left out of the whole-island shadow pass, but not out of the mirror
      if (relief < 3) { mesh.userData.farShadow = false; mesh.userData.reflect = true; }
      root.add(mesh);
    }
  }
}

/** A jagged stalactite of rock hanging from (x,y,z). */
function spire(x, y, z, r, len, seed) {
  const sides = 8, levels = 6;
  const pos = [];
  const rows = [];
  for (let k = 0; k <= levels; k++) {
    const t = k / levels;
    const row = [];
    for (let i = 0; i < sides; i++) {
      const a = (i / sides) * Math.PI * 2;
      const rr = r * Math.pow(1 - t, 0.8) * (1 + noise2(i * 1.7 + seed, k * 1.3) * 0.7) + 0.2;
      row.push([x + Math.cos(a) * rr + noise2(k + seed, 2.2) * r * 0.5 * t, y - len * t, z + Math.sin(a) * rr + noise2(k + seed, 7.7) * r * 0.5 * t]);
    }
    rows.push(row);
  }
  for (let k = 0; k < levels; k++) for (let i = 0; i < sides; i++) {
    const a = rows[k][i], b = rows[k][(i + 1) % sides], c = rows[k + 1][(i + 1) % sides], d = rows[k + 1][i];
    pos.push(...a, ...b, ...c, ...a, ...c, ...d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aCav', new THREE.Float32BufferAttribute(new Float32Array(pos.length / 3), 1));
  g.computeVertexNormals();
  return g;
}

function underside(layout, material, lawn, root, anchors) {
  const ring = layout.smoothPath(layout.outline, 2.1, true).map(([x, z]) => [x, layout.heightAt(x * 0.999, z * 0.999), z]);
  const { geometry, rows } = mainShell(layout, ring);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'underside';
  mesh.castShadow = mesh.receiveShadow = true;
  root.add(mesh);
  const rng = makeRng('spires');
  for (let k = 2; k <= 30; k += 3) for (let i = 0; i < rows[k].length; i += 9) {
    const p = rows[k][i];
    anchors.push({ x: p[0], y: p[1], z: p[2], nx: p[0] / Math.hypot(p[0], p[2]), ny: 0, nz: p[2] / Math.hypot(p[0], p[2]), level: k });
  }
  // ninety stalactites in four meshes: one draw each would cost hundreds of calls over the shadow and mirror passes
  const hanging = [[], [], [], []];
  for (let i = 0; i < 90; i++) {
    const k = rng.int(9, 36), j = rng.int(0, rows[k].length - 1);
    const p = rows[k][j];
    const len = rng.float(9, 38) * (k > 24 ? 1.2 : 0.8);
    const g = spire(p[0] * 0.95, p[1] + 5, p[2] * 0.95, rng.float(3, 9), len, i);
    hanging[(p[0] > 0 ? 1 : 0) + (p[2] > 0 ? 2 : 0)].push(g);
    anchors.push({ x: p[0] * 0.95, y: p[1] + 5 - len, z: p[2] * 0.95, nx: 0, ny: -1, nz: 0, level: k, spire: true });
  }
  mainCrags(layout, material, lawn, root, rows, anchors);
  for (const list of hanging) {
    if (!list.length) continue;
    const m = new THREE.Mesh(mergeGeometries(list), material);
    m.name = 'spire';
    m.castShadow = m.receiveShadow = true;
    root.add(m);
  }
}

function islets(layout, ground, cliff, root, anchors) {
  for (const it of layout.ISLETS) {
    const segs = it.far ? 60 : 72, rings = it.far ? 8 : 18;
    const b = new Builder();
    const rows = [];
    for (let j = 0; j <= rings; j++) {
      const row = [];
      for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        const R = layout.isletRadius(it, a) * Math.max(0.001, j / rings) * 0.999;
        const x = it.x + Math.cos(a) * R, z = it.z + Math.sin(a) * R;
        row.push([x, layout.isletHeight(it, x, z) ?? it.y, z, 0, 0]);
      }
      rows.push(row);
    }
    b.grid(rows);
    const top = new THREE.Mesh(b.build(), ground);
    top.name = `islet:${it.name}`;
    top.castShadow = !it.far;
    top.receiveShadow = !it.far;
    root.add(top);
    const rim = rows[rings].slice(0, segs).map((p) => [p[0], p[1], p[2]]);
    const rockRows = isletRock(layout, cliff, root, it, rim, anchors);
    if (!it.far) for (let i = 0; i < segs; i += 8) { const p = rockRows[3][i]; anchors.push({ x: p[0], y: p[1], z: p[2], nx: Math.cos((i / segs) * Math.PI * 2), ny: 0, nz: Math.sin((i / segs) * Math.PI * 2), level: 3, islet: it.name }); }
  }
}

// ---------- stonework ----------
function stonework(layout, kit, root) {
  const { mat, geo, arch } = kit;
  const batch = new kit.Batch({ name: 'stonework', cellSize: 96 });
  /** split a polyline into runs of points that pass the test */
  const runs = (pts, keep) => {
    const out = [];
    let cur = [];
    for (const p of pts) {
      if (keep(p)) cur.push(p);
      else { if (cur.length > 1) out.push(cur); cur = []; }
    }
    if (cur.length > 1) out.push(cur);
    return out;
  };
  const dense = (pts, spacing = 1.2) => {
    const out = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const n = Math.max(1, Math.ceil(len / spacing));
      for (let k = 0; k < n; k++) out.push([mix(a[0], b[0], k / n), mix(a[1], b[1], k / n)]);
    }
    out.push(pts[pts.length - 1]);
    return out;
  };
  const wallRun = (run, y0, y1, thick, batter = 0) => {
    batch.add(geo.wall(run, y0, y1, thick, { batter }), mat.stoneWall);
    batch.add(geo.wall(run, typeof y1 === 'function' ? (i) => y1(i) : y1, typeof y1 === 'function' ? (i) => y1(i) + 0.16 : y1 + 0.16, thick + 0.16), mat.stone);
  };
  const inStairs = (x, z, pad = 0.2) => layout.stairs.some((s) => Math.abs(x - s.a[0]) < s.width / 2 + pad && z > Math.min(s.a[2], s.b[2]) - 1 && z < Math.max(s.a[2], s.b[2]) + 1);

  // terrace retaining wall
  const tz = [];
  for (let x = 40; x <= 272; x += 1.2) tz.push([x, layout.terraceZ(x) - 0.15]);
  for (const run of runs(tz, ([x, z]) => !layout.waterAt(x, z, 0.8) && !inStairs(x, z) && layout.rimDistance(x, z) > 4 && layout.heightAt(x, z - 2.5) > 6.6 && layout.heightAt(x, z + 2.5) < 4.2)) {
    wallRun(run, 1.9, 8.04, 1.0, 0.45);
  }
  // platforms: castle, pagoda court
  const rectLoop = (r, o = 0) => dense([[r.x0 - o, r.z1 + o], [r.x0 - o, r.z0 - o], [r.x1 + o, r.z0 - o], [r.x1 + o, r.z1 + o], [r.x0 - o, r.z1 + o]]);
  for (const [r, top, thick, batter] of [[layout.CASTLE.platform, layout.CASTLE.y, 1.3, 2.2], [layout.GRAND_PAGODA.platform, layout.GRAND_PAGODA.y, 0.8, 0.15]]) {
    for (const run of runs(rectLoop(r, -0.1), ([x, z]) => !inStairs(x, z, 0.3))) wallRun(run, 1.9, top + 0.03, thick, batter);
  }
  // canal walls
  for (const c of layout.canals) {
    for (const side of [1, -1]) {
      const centre = dense(c.pts, 1.1);
      const line = centre.map((p, i) => {
        const a = centre[Math.max(0, i - 1)], b = centre[Math.min(centre.length - 1, i + 1)];
        const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        const o = side * (c.width / 2 + 0.3);
        return [p[0] - ((b[1] - a[1]) / l) * o, p[1] + ((b[0] - a[0]) / l) * o];
      });
      const open = ([x, z]) => {
        if (layout.rimDistance(x, z) < 1.2) return false;
        if (layout.pointInPolygon(x, z, layout.lake.polygon)) return false;
        for (const o of layout.canals) if (o !== c) for (let i = 0; i + 1 < o.pts.length; i++) if (layout.segDist(x, z, o.pts[i][0], o.pts[i][1], o.pts[i + 1][0], o.pts[i + 1][1]).d < o.width / 2 + 0.15) return false;
        for (const r of layout.rivers) for (let i = 0; i + 1 < r.pts.length; i++) if (layout.segDist(x, z, r.pts[i][0], r.pts[i][1], r.pts[i + 1][0], r.pts[i + 1][1]).d < r.pts[i][3] / 2) return false;
        return true;
      };
      for (const run of runs(line, open)) wallRun(run, c.level - 1.6, 2.62, 0.62, 0);
    }
  }
  // harbour quay
  wallRun(dense([[6.4, 50], [6.4, 92], [6.4, 132]]), -3.2, 2.62, 1.1, 0.25);

  // stairs
  for (const s of layout.stairs) batch.addParts(arch.stairs(s.a, s.b, s.width, { material: mat.stone }));
  // stone steps up the torii path
  const tp = layout.toriiPath;
  let carried = 0;
  for (let i = 0; i + 1 < tp.length; i++) {
    const a = tp[i], b = tp[i + 1], len = Math.hypot(b[0] - a[0], b[2] - a[2]), yaw = Math.atan2(b[0] - a[0], b[2] - a[2]);
    for (let s = carried; s < len; s += 0.62) {
      const k = s / len;
      batch.add(geo.box(2.7, 0.34, 0.66), mat.stone, { x: mix(a[0], b[0], k), y: mix(a[1], b[1], k) - 0.23, z: mix(a[2], b[2], k), yaw, fine: false });
      carried = s + 0.62 - len;
    }
  }
  batch.build(root);
}

/** Ease the low land down to the water beside each place a river runs into or out of the lake. Runs before
 *  anything is built, so every module that asks for a height sees the open mouth. */
function easeMouths(layout) {
  const { n, step, half, heights } = layout.grid;
  const { polygon, level } = layout.lake;
  const inLake = (x, z) => layout.pointInPolygon(x, z, polygon);
  const mouths = [];
  for (const r of layout.rivers) for (let i = 0; i + 1 < r.pts.length; i++) {
    const a = r.pts[i], b = r.pts[i + 1];
    if (inLake(a[0], a[1]) !== inLake(b[0], b[1])) mouths.push({ x: (a[0] + b[0]) / 2, z: (a[1] + b[1]) / 2, r: (a[3] + b[3]) / 4 });
  }
  for (const m of mouths) {
    const span = m.r + 11;
    for (let j = Math.floor((m.z - span + half) / step); j <= Math.ceil((m.z + span + half) / step); j++) {
      for (let i = Math.floor((m.x - span + half) / step); i <= Math.ceil((m.x + span + half) / step); i++) {
        const k = j * n + i, x = -half + i * step, z = -half + j * step;
        const d = Math.hypot(x - m.x, z - m.z);
        // only the low flats ease down: cutting into a slope leaves a steep bare scoop
        if (d > span || heights[k] <= level + 0.12 || inLake(x, z) || layout.roadDistance(x, z).edge < 1.8) continue;
        heights[k] = mix(heights[k], level + 0.12, (1 - smoothstep(m.r + 1, m.r + 11, d)) * (1 - smoothstep(0.9, 1.5, heights[k])));
      }
    }
  }
}

export function buildTerrain({ layout, kit, root }) {
  easeMouths(layout);
  const controls = paintControls(layout);
  const ground = groundMaterial(kit, controls);
  const cliff = cliffMaterial(kit);
  const anchors = [];
  islandTop(layout, ground, root);
  underside(layout, cliff, ground, root, anchors);
  islets(layout, ground, cliff, root, anchors);
  stonework(layout, kit, root);
  return { anchors, materials: { ground, cliff }, controls };
}
