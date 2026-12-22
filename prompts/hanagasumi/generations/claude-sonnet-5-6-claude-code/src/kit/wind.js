// One wind for the whole world, as a pure function of position and world time.
import * as THREE from 'three';

export function createWind(uTime) {
  const dir = new THREE.Vector2(0.94, -0.34); // blows from the west toward the east-north-east
  const uniforms = { uWindTime: uTime, uWindDir: { value: dir }, uWindStrength: { value: 1 } };

  /** CPU copy of the shader wind. Returns a horizontal offset for something 1 m "swayable". */
  function at(x, z, t = uTime.value, y = 0) {
    const gust = 0.6 + 0.4 * Math.sin(t * 0.53 + x * 0.031 + z * 0.023);
    const flutter = Math.sin(t * 1.7 + x * 0.23 + z * 0.19) + 0.35 * Math.sin(t * 4.1 + x * 1.3 + y * 0.9 + z * 1.1);
    const s = (gust * 0.8 + flutter * 0.35 * gust) * uniforms.uWindStrength.value;
    return { x: dir.x * s, z: dir.y * s, gust, strength: s };
  }

  const glsl = /* glsl */ `
uniform float uWindTime, uWindStrength; uniform vec2 uWindDir;
vec3 windOffset(vec3 wp){
  float gust = 0.6 + 0.4*sin(uWindTime*0.53 + wp.x*0.031 + wp.z*0.023);
  float flutter = sin(uWindTime*1.7 + wp.x*0.23 + wp.z*0.19) + 0.35*sin(uWindTime*4.1 + wp.x*1.3 + wp.y*0.9 + wp.z*1.1);
  float s = (gust*0.8 + flutter*0.35*gust) * uWindStrength;
  return vec3(uWindDir.x*s, 0.12*flutter*gust*uWindStrength, uWindDir.y*s);
}`;

  /** Patch a material so vertices move by windOffset * attribute aSway (metres of travel, 0 = rigid). */
  function patch(material) {
    if (material.userData.windPatched) return material;
    material.userData.windPatched = true;
    const before = material.onBeforeCompile.bind(material);
    const key = material.customProgramCacheKey.bind(material);
    material.onBeforeCompile = (shader, renderer) => {
      before(shader, renderer);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\nattribute float aSway;\n${glsl}`)
        .replace('#include <project_vertex>', `#include <project_vertex>
          vec4 windWorld = vec4(transformed, 1.0);
          #ifdef USE_BATCHING
            windWorld = batchingMatrix * windWorld;
          #endif
          #ifdef USE_INSTANCING
            windWorld = instanceMatrix * windWorld;
          #endif
          windWorld = modelMatrix * windWorld;
          vec3 windShift = windOffset(windWorld.xyz) * aSway;
          mvPosition.xyz += mat3(viewMatrix) * windShift;
          gl_Position = projectionMatrix * mvPosition;`)
        .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
          #if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
            worldPosition.xyz += windShift;
          #endif`);
    };
    material.customProgramCacheKey = () => `${key()}|wind`;
    material.needsUpdate = true;
    return material;
  }

  /** Make a mesh (with attribute aSway) move, and cast a matching moving shadow. */
  function apply(mesh) {
    patch(mesh.material);
    const depth = new THREE.MeshDepthMaterial();
    patch(depth);
    mesh.customDepthMaterial = depth;
    return mesh;
  }

  /** Add an aSway attribute computed from each vertex (x,y,z) => metres. */
  function weight(geometry, fn) {
    const p = geometry.attributes.position;
    const a = new Float32Array(p.count);
    for (let i = 0; i < p.count; i++) a[i] = fn(p.getX(i), p.getY(i), p.getZ(i));
    geometry.setAttribute('aSway', new THREE.BufferAttribute(a, 1));
    return geometry;
  }

  return { dir, uniforms, at, glsl, patch, apply, weight };
}
