// Materials for living things: alpha-tested foliage with its matching shadow material, bark,
// blossom geometry, mossy rock and fallen petals.
import * as THREE from 'three';
import { BARK } from './textures.js';
import { GLSL_NOISE } from '../../kit/noise.js';

/**
 * Whole foliage cards switch off by their aAnchor = (centre, code). Geometry without the attribute
 * reads (0,0,0,1) and is left alone.
 *   code 2: a tree card that real spray clumps replace near the camera
 *   code 3: a card of the ancient tree's close set (clumps near, dissolving out far away)
 *   code 4: a card of its distant set (dissolving in)
 * The near test only applies to the camera the clumps were chosen for, so mirrors keep whole cards.
 */
const SWAP_PARS = /* glsl */ `
attribute vec4 aAnchor; uniform vec3 uEye; uniform float uSwapR; uniform vec3 uGiant;`;
const SWAP_TEST = /* glsl */ `
bool cardOff = false;
if (aAnchor.w > 1.5) {
  vec4 ac = vec4(aAnchor.xyz, 1.0);
  #ifdef USE_INSTANCING
    ac = instanceMatrix * ac;
  #endif
  ac = modelMatrix * ac;
  if (aAnchor.w < 3.5 && distance(cameraPosition, uEye) < 0.05 && distance(ac.xyz, uEye) < uSwapR) cardOff = true;
  if (aAnchor.w > 2.5) {
    uvec3 q = uvec3(ivec3(floor(aAnchor.xyz * 16.0)));
    uint n = (q.x * 1597334677u) ^ (q.y * 3812015801u) ^ (q.z * 2798796415u);
    n *= 1103515245u;
    float thr = mix(uGiant.y, uGiant.z, float(n >> 8u) / 16777216.0);
    if (aAnchor.w > 3.5 ? uGiant.x <= thr : uGiant.x > thr) cardOff = true;
  }
}`;

export function createNatureMaterials(ctx, atlas, carpet, sprayAtlas, flowerAtlas) {
  const { kit, uniforms } = ctx;
  const uFlutter = uniforms.uTime;
  const swap = { uEye: { value: new THREE.Vector3(0, 1e6, 0) }, uSwapR: { value: 0 }, uGiant: { value: new THREE.Vector3(0, 1e5, 1e5 + 1) } };

  /** Canopy lighting: the normal is the crown's, never flipped, and slivers seen edge-on fade out. */
  function patchFoliage(material, { flutter = 0.22, key = 'nature-foliage', nearFade = 1, cards = false, edge = [0.02, 0.24] } = {}) {
    material.onBeforeCompile = (shader) => {
      shader.uniforms.uFlutter = uFlutter;
      if (cards) {
        Object.assign(shader.uniforms, swap);
        shader.vertexShader = shader.vertexShader
          .replace('#include <common>', `#include <common>\n${SWAP_PARS}`)
          .replace('#include <begin_vertex>', `#include <begin_vertex>\n${SWAP_TEST}`)
          .replace('#include <fog_vertex>', '#include <fog_vertex>\nif (cardOff) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);');
      }
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float uFlutter;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          {
            vec3 fp = position;
            #ifdef USE_INSTANCING
              fp = (instanceMatrix * vec4(position, 1.0)).xyz;
            #endif
            float ph = dot(floor(fp * 2.3), vec3(1.7, 2.3, 3.1));
            transformed += vec3(sin(uFlutter * 2.6 + ph), sin(uFlutter * 3.3 + ph * 1.3), cos(uFlutter * 2.1 + ph * 0.7)) * aSway * ${flutter.toFixed(3)};
          }`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <normal_fragment_begin>', 'float faceDirection = gl_FrontFacing ? 1.0 : -1.0;\nvec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb;')
        .replace('#include <alphatest_fragment>', `{
            float facing = abs(dot(normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition))), normalize(vViewPosition)));
            diffuseColor.a *= smoothstep(${edge[0].toFixed(2)}, ${edge[1].toFixed(2)}, facing) * smoothstep(${(0.22 * nearFade).toFixed(2)}, ${(1.0 * nearFade).toFixed(2)}, length(vViewPosition));
          }
          #include <alphatest_fragment>`);
    };
    material.customProgramCacheKey = () => `${key}-${flutter}-${nearFade}-${cards}-${edge}`;
    return material;
  }

  function foliageMaterial(name, { glow = [0.055, 0.03, 0.055], translucency = 0.6, flutter = 0.22, map = atlas, cards = false, nearFade = 1, edge } = {}) {
    const m = new THREE.MeshLambertMaterial({ map, vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.5 });
    m.alphaToCoverage = true;
    m.emissive = new THREE.Color().setRGB(...glow);
    m.emissiveMap = map;
    m.name = name;
    kit.translucent(m, translucency);
    patchFoliage(m, { flutter, key: `nature-${name}`, cards, nearFade, edge });
    kit.wind.patch(m);
    return m;
  }

  const blossom = foliageMaterial('blossom', { glow: [0.17, 0.09, 0.14], translucency: 0.62, cards: true });
  // the clumps that stand in for blossom cards close to the camera
  // (slivers fade sooner and nothing sits flat against the lens)
  const spray = foliageMaterial('blossom-spray', { glow: [0.3, 0.11, 0.155], translucency: 0.66, map: sprayAtlas, nearFade: 1.1, edge: [0.08, 0.42] });
  const leaf = foliageMaterial('leaf', { glow: [0.012, 0.016, 0.02], translucency: 0.75 });

  // one shadow material for every alpha card: it moves with the same wind
  const foliageDepth = new THREE.MeshDepthMaterial({ map: atlas, alphaTest: 0.5, side: THREE.DoubleSide });
  kit.wind.patch(foliageDepth);

  function barkMaterial(name, def, tint) {
    const set = kit.baker.bake(def);
    for (const t of [set.map, set.normalMap, set.orm]) t.repeat.set(1 / set.tile, 1 / set.tile);
    const m = new THREE.MeshStandardMaterial({ map: set.map, normalMap: set.normalMap, roughnessMap: set.orm, aoMap: set.orm, vertexColors: true, roughness: 1, metalness: 0, envMapIntensity: 0.6, color: new THREE.Color().setRGB(...tint) });
    m.normalScale.set(1.1, 1.1);
    m.name = name;
    kit.wind.patch(m);
    return m;
  }
  const bark = barkMaterial('bark-sakura', BARK.sakura, [1.25, 1.12, 1.12]);
  const barkPine = barkMaterial('bark-pine', BARK.pine, [1.2, 1.1, 1.0]);
  const plainDepth = new THREE.MeshDepthMaterial();
  kit.wind.patch(plainDepth);

  // real blossom geometry for close-ups, and other small vertex-coloured plant parts
  const petal = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  petal.emissive = new THREE.Color().setRGB(0.12, 0.058, 0.1);
  petal.name = 'petal-geometry';
  kit.translucent(petal, 0.6);
  petal.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb * vColor.rgb * 2.0;');
  };
  petal.customProgramCacheKey = () => 'nature-petal';
  kit.wind.patch(petal);

  const stem = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  stem.name = 'stem';
  kit.translucent(stem, 0.55);
  kit.wind.patch(stem);

  const culm = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0 });
  culm.name = 'culm';
  kit.wind.patch(culm);

  // mossy boulders
  const stone = kit.surface('stone');
  const rock = new THREE.MeshStandardMaterial({ map: stone.map, normalMap: stone.normalMap, roughnessMap: stone.orm, vertexColors: true, roughness: 1, metalness: 0, envMapIntensity: 0.55 });
  rock.name = 'mossrock';
  const moss = kit.surface('moss').map;
  rock.onBeforeCompile = (shader) => {
    shader.uniforms.uMoss = { value: moss };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRockW; varying float vRockUp;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        {
          vec4 wp = vec4(transformed, 1.0); vec3 wn = objectNormal;
          #ifdef USE_INSTANCING
            wp = instanceMatrix * wp; wn = mat3(instanceMatrix) * wn;
          #endif
          vRockW = (modelMatrix * wp).xyz; vRockUp = normalize(mat3(modelMatrix) * wn).y;
        }`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D uMoss; varying vec3 vRockW; varying float vRockUp;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        {
          vec3 mossC = texture2D(uMoss, vRockW.xz * 0.45).rgb;
          float patchy = texture2D(uMoss, vRockW.xz * 0.071 + vRockW.y * 0.05).g;
          float m = smoothstep(0.42, 0.78, vRockUp + (patchy - 0.1) * 2.4);
          diffuseColor.rgb = mix(diffuseColor.rgb, mossC * 1.35, m);
        }`);
  };
  rock.customProgramCacheKey = () => 'nature-rock';

  // petal carpets: each patch is a soft mask (its uv), filled with petals that tile in world space
  const fallen = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  fallen.alphaToCoverage = true;
  fallen.name = 'fallen-petals';
  fallen.onBeforeCompile = (shader) => {
    shader.uniforms.uPetals = { value: carpet };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aSway; varying vec3 vFallW; varying vec2 vPatch; varying float vKeep;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFallW = (modelMatrix * vec4(transformed, 1.0)).xyz; vPatch = uv; vKeep = aSway;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform sampler2D uPetals; varying vec3 vFallW; varying vec2 vPatch; varying float vKeep;\n${GLSL_NOISE}`)
      .replace('#include <map_fragment>', `{
        vec2 wp = vFallW.xz;
        vec4 t1 = texture2D(uPetals, wp / 1.6);
        vec4 t2 = texture2D(uPetals, mat2(0.8, 0.6, -0.6, 0.8) * wp / 2.3 + 0.37);
        float streak = step(1.5, vPatch.x);
        vec2 p = vec2(vPatch.x - streak * 2.0, vPatch.y) * 2.0 - 1.0;
        float n = kitNoise(wp / 1.7) * 0.6 + kitNoise(wp / 0.45) * 0.4;
        float r = mix(length(p), length(vec2(p.x * 0.8, (p.y + 0.35 * sin(p.x * 3.5)) * 2.4)), streak);
        float density = clamp((0.98 - r) * 1.5 + (n - 0.52) * 1.9, 0.0, 1.0) * vKeep;
        float far = smoothstep(2.0, 10.0, length(fwidth(wp)) * 640.0);
        float a1 = t1.a * mix(step(t1.g, density), density, far);
        float a2 = t2.a * mix(step(t2.g, density - 0.4), max(density - 0.4, 0.0), far);
        float tone = a1 >= a2 ? t1.r : t2.r;
        diffuseColor.rgb *= mix(vec3(0.78, 0.25, 0.43), vec3(1.0, 0.87, 0.9), tone);
        diffuseColor.a = max(a1, a2);
        if (diffuseColor.a < 0.03) discard;
      }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * 0.07;');
  };
  fallen.customProgramCacheKey = () => 'nature-fallen';

  /** Mesh setup for anything that sways: shared shadow material, no per-mesh clones. */
  function dress(mesh) {
    const m = mesh.material;
    if (m === blossom || m === leaf) mesh.customDepthMaterial = foliageDepth;
    else if (m === bark || m === barkPine || m === culm || m === stem || m === petal) mesh.customDepthMaterial = plainDepth;
    return mesh;
  }

  const flower = foliageMaterial('blossom-flower', { glow: [0.3, 0.11, 0.155], translucency: 0.66, map: flowerAtlas, nearFade: 0.55, edge: [0.03, 0.3] });
  return { swap, spray, flower, blossom, leaf, bark, barkPine, petal, stem, culm, rock, fallen, foliageDepth, plainDepth, dress };
}
