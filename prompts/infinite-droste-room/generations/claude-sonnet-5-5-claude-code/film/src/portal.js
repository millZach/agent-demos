// The monitor glass. It shows the next reality pixel for pixel: that reality is drawn
// into a buffer from the matched camera, and this surface reads it back by screen position.
import * as THREE from 'three';
import { clock, col, mesh, screenGeometry } from './common.js';

export function makePortal(scene, tint) {
  const mat = new THREE.ShaderMaterial({
    uniforms: {
      tMap: { value: null }, uHas: { value: 0 }, uExp: { value: 1 }, uOverlay: { value: 1 },
      uFallback: { value: col(tint, 0.12) }, uTint: { value: col(tint) }, uTime: clock,
    },
    blending: THREE.NoBlending,
    side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv;
      void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `varying vec2 vUv; uniform sampler2D tMap; uniform float uHas, uExp, uOverlay, uTime; uniform vec3 uFallback, uTint;
      void main(){
        vec3 c = uHas > 0.5 ? texelFetch(tMap, ivec2(gl_FragCoord.xy), 0).rgb : uFallback;
        // glass dressing; uOverlay reaches 0 before the camera passes through
        vec2 p = vUv - 0.5;
        float s = p.x*0.8 + p.y*0.9;
        float band = exp(-pow((s - 0.30)*7.0, 2.0))*0.022 + exp(-pow((s - 0.14)*24.0, 2.0))*0.014;
        float edge = smoothstep(0.38, 0.5, max(abs(p.x), abs(p.y)));
        float pulse = 0.5 + 0.5*sin(uTime*6.2831853*30.0/45.0);
        c *= 1.0 - edge*0.25*uOverlay;
        c += (uTint * edge*edge*(0.16 + 0.22*pulse) + vec3(0.75,0.85,1.0)*band) * uOverlay;
        // alpha 0 tells the depth-of-field pass to leave these pixels alone
        gl_FragColor = vec4(c / uExp, 0.0);
      }`,
  });
  return mesh(scene, screenGeometry(), mat, { cast: false, receive: false });
}
