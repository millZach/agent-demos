// Materials. Geometry comes from Blender with material names; the look is set here.
import * as THREE from 'three';

const SKIN_PARS = /* glsl */ `
uniform vec3 uScatterWrap;
uniform vec3 uTransColor;
uniform float uTransStrength;
vec3 skinSoftNormal;
float skinThin;
void RE_Direct_Skin( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 before = reflectedLight.directDiffuse;
	RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	float ndlSoft = dot( skinSoftNormal, directLight.direction );
	float ndlSharp = dot( geometryNormal, directLight.direction );
	// red light travels furthest under skin: it sees the smoothest surface and wraps furthest round the form
	vec3 ndl = mix( vec3( ndlSharp ), vec3( ndlSoft ), vec3( 0.85, 0.6, 0.35 ) );
	vec3 wrapped = saturate( ( ndl + uScatterWrap ) / ( 1.0 + uScatterWrap ) );
	wrapped = pow( wrapped, 1.0 + uScatterWrap );
	// light leaking through thin parts (finger edges, webbing) when lit from behind
	vec3 through = normalize( directLight.direction + skinSoftNormal * 0.4 );
	float back = pow( saturate( dot( geometryViewDir, - through ) ), 3.0 ) * uTransStrength * skinThin;
	reflectedLight.directDiffuse = before + directLight.color * ( wrapped + back * uTransColor ) * BRDF_Lambert( material.diffuseContribution );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin
`;

/**
 * three's soft shadow looks at a disc of the shadow map at one depth. On skin that slants away from the light part of that disc is the skin itself,
 * which then speckles with its own shadow. Here the skin looks its shadow up from a point that stands off it by most of that disc (about 5 mm by day,
 * 1 mm under the lamp), along its smooth normal: a round form no longer shades itself, everything else still casts on it, and the soft light of
 * RE_Direct_Skin draws the dark side. Nine looks instead of five, as the noise shows on plain skin.
 */
const STAND_OFF = 0.8;
function standOffShadow(shader) {
  shader.vertexShader = shader.vertexShader
    .replace('#include <shadowmap_pars_vertex>', `#include <shadowmap_pars_vertex>
float shadowDisc( const in mat4 m, const in vec3 p, const in float looks, const in float size ) {
	vec3 ahead = vec3( m[ 0 ][ 3 ], m[ 1 ][ 3 ], m[ 2 ][ 3 ] ), side = vec3( m[ 0 ][ 0 ], m[ 1 ][ 0 ], m[ 2 ][ 0 ] );
	side -= dot( side, ahead ) * ahead;
	return looks / size * ( dot( ahead, p ) + m[ 3 ][ 3 ] ) / max( length( side ), 1e-5 ); // metres across the disc's radius, where the skin is
}`)
    .replace('#include <shadowmap_vertex>', THREE.ShaderChunk.shadowmap_vertex.replace('shadowWorldNormal * spotLightShadows[ i ].shadowNormalBias',
      `shadowWorldNormal * ( spotLightShadows[ i ].shadowNormalBias + ${STAND_OFF} * shadowDisc( spotLightMatrix[ i ], worldPosition.xyz, spotLightShadows[ i ].shadowRadius, spotLightShadows[ i ].shadowMapSize.x ) )`));
  shader.fragmentShader = shader.fragmentShader.replace('#include <shadowmap_pars_fragment>', THREE.ShaderChunk.shadowmap_pars_fragment
    .replace(/shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5, phi \)[\s\S]*?\) \* 0\.2;/, `shadow = 0.0;
				for ( int i = 0; i < 9; i ++ ) shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, 9, phi ) * radius, shadowCoord.z ) );
				shadow /= 9.0;`));
}

export function makeSkinMaterial(tex = {}) {
  const mat = new THREE.MeshPhysicalMaterial({
    name: 'skin',
    color: tex.map ? 0xffffff : 0xc98f73,
    map: tex.map ?? null,
    normalMap: tex.normalMap ?? null,
    roughnessMap: tex.roughnessMap ?? null,
    aoMap: tex.roughnessMap ?? null,
    aoMapIntensity: 1.0,
    normalScale: new THREE.Vector2(1.0, 1.0), // more than this and back light draws the tendons as bright scratches
    roughness: tex.roughnessMap ? 1.0 : 0.5,
    metalness: 0,
    specularIntensity: 0.9,
    sheen: 0.12,
    sheenRoughness: 0.45,
    sheenColor: new THREE.Color(0.55, 0.36, 0.3),
  });
  mat.userData.uniforms = {
    uScatterWrap: { value: new THREE.Vector3(0.36, 0.14, 0.06) },
    uTransColor: { value: new THREE.Color(1.0, 0.22, 0.1) },
    uTransStrength: { value: 0.55 },
  };
  const detail = !!tex.detailNormal;
  mat.userData.uniforms.uDetailNormal = { value: tex.detailNormal ?? null };
  mat.userData.uniforms.uDetailRepeat = { value: tex.detailRepeat ?? 22 };
  mat.userData.uniforms.uDetailStrength = { value: 0.75 };
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, mat.userData.uniforms);
    if (detail) {
      // the net of tiny furrows, tiled over the baked wrinkles
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <normalmap_pars_fragment>', '#include <normalmap_pars_fragment>\nuniform sampler2D uDetailNormal;\nuniform float uDetailRepeat;\nuniform float uDetailStrength;')
        .replace(
          '#include <normal_fragment_maps>',
          `vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	mapN.xy *= normalScale;
	vec3 detN = texture2D( uDetailNormal, vNormalMapUv * uDetailRepeat ).xyz * 2.0 - 1.0;
	float nailish = smoothstep( 0.30, 0.24, texture2D( roughnessMap, vRoughnessMapUv ).g );
	mapN = normalize( vec3( mapN.xy + detN.xy * uDetailStrength * ( 1.0 - nailish ), mapN.z ) );
	normal = normalize( tbn * mapN );`,
        );
    }
    standOffShadow(shader);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + SKIN_PARS)
      .replace(
        '#include <lights_fragment_begin>',
        'skinSoftNormal = nonPerturbedNormal;\n\t#ifdef USE_ROUGHNESSMAP\n\tskinThin = texture2D( roughnessMap, vRoughnessMapUv ).b;\n\t#else\n\tskinThin = 0.6;\n\t#endif\n\t#include <lights_fragment_begin>',
      );
  };
  mat.customProgramCacheKey = () => 'skin-v7' + detail;
  return mat;
}

export function makeNailMaterial(tex = {}) {
  return new THREE.MeshPhysicalMaterial({
    name: 'nail',
    color: tex.map ? 0xffffff : 0xd9a898,
    map: tex.map ?? null,
    normalMap: tex.normalMap ?? null,
    roughness: 0.32,
    clearcoat: 0.55,
    clearcoatRoughness: 0.18,
    specularIntensity: 1.0,
  });
}

/** Materials for the board, keyed by the names used in Blender. */
export function makeBoardMaterials(tex = {}) {
  return {
    grip: new THREE.MeshStandardMaterial({
      name: 'grip', color: tex.gripMap ? 0xffffff : 0x0b0b0c, map: tex.gripMap ?? null,
      normalMap: tex.gripNormal ?? null, roughness: 0.93,
    }),
    deck_bottom: new THREE.MeshPhysicalMaterial({
      name: 'deck_bottom', color: tex.graphicMap ? 0xffffff : 0xc7a06a, map: tex.graphicMap ?? null,
      roughness: 0.38, clearcoat: 0.5, clearcoatRoughness: 0.25,
    }),
    ply: new THREE.MeshStandardMaterial({
      name: 'ply', color: tex.plyMap ? 0xffffff : 0xcfa878, map: tex.plyMap ?? null, roughness: 0.55,
    }),
    truck_metal: new THREE.MeshStandardMaterial({ name: 'truck_metal', color: 0xc9cbd0, metalness: 1, roughness: 0.34 }),
    steel: new THREE.MeshStandardMaterial({ name: 'steel', color: 0x9a9ca2, metalness: 1, roughness: 0.27 }),
    bushing: new THREE.MeshStandardMaterial({ name: 'bushing', color: 0xa8201a, roughness: 0.5 }),
    wheel: new THREE.MeshPhysicalMaterial({ name: 'wheel', color: 0xe9e4d6, roughness: 0.36, clearcoat: 0.2, clearcoatRoughness: 0.4 }),
    bearing: new THREE.MeshStandardMaterial({ name: 'bearing', color: 0x2a2a2c, metalness: 1, roughness: 0.35 }),
    screw_slot: new THREE.MeshStandardMaterial({ name: 'screw_slot', color: 0x050505, roughness: 0.8 }),
  };
}

export function makeSleeveMaterials(tex = {}) {
  const common = { roughness: 0.92, sheen: 1.0, sheenRoughness: 0.75, sheenColor: new THREE.Color(0.32, 0.34, 0.38), side: THREE.DoubleSide };
  const sleeves = {
    sleeve_cuff: new THREE.MeshPhysicalMaterial({
      name: 'sleeve_cuff', ...common, color: tex.colorCuff ? 0xffffff : 0x25272c, map: tex.colorCuff ?? null,
      normalMap: tex.rib ?? null, normalScale: new THREE.Vector2(1.6, 1.6),
    }),
    sleeve_body: new THREE.MeshPhysicalMaterial({
      name: 'sleeve_body', ...common, color: tex.color ? 0xffffff : 0x25272c, map: tex.color ?? null,
      normalMap: tex.knit ?? null, normalScale: new THREE.Vector2(0.5, 0.5),
    }),
  };
  for (const m of Object.values(sleeves)) {
    m.onBeforeCompile = standOffShadow;
    m.customProgramCacheKey = () => 'sleeve-v2';
  }
  return sleeves;
}
