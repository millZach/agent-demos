// Loose wisps of cloud adrift around the island, so the wide shots have air between the lens and the rock.
// One instanced draw of camera-facing cards; every position is a function of the clock.
import * as THREE from 'three';
import { ATMOSPHERE_GLSL } from './atmosphere.js';

// compass angle from east toward south (radians), distance from the centre, height, width, thickness, strength
const WISPS = [
  [1.83, 585, 2, 210, 30, 0.62], [1.30, 640, 58, 250, 34, 0.55], [1.55, 500, -62, 190, 40, 0.70],
  [2.28, 540, -18, 230, 36, 0.60], [1.04, 560, -30, 170, 28, 0.55], [1.68, 690, 24, 150, 22, 0.50],
  [0.80, 610, 118, 260, 34, 0.45], [2.75, 520, 26, 240, 32, 0.52], [0.30, 565, -44, 220, 38, 0.58],
  [3.35, 560, -8, 260, 34, 0.50], [3.95, 620, 70, 230, 30, 0.42], [4.70, 590, -26, 250, 40, 0.50],
  [5.50, 610, 44, 210, 28, 0.45], [0.98, 790, 150, 300, 40, 0.42], [2.10, 760, 96, 280, 36, 0.40],
];

export function createWisps(noise) {
  const card = new THREE.PlaneGeometry(2, 2);
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.index = card.index;
  geometry.setAttribute('position', card.getAttribute('position'));
  const place = new Float32Array(WISPS.length * 4), shape = new Float32Array(WISPS.length * 4);
  WISPS.forEach(([angle, radius, y, width, thick, strength], i) => {
    place.set([angle, radius, y, (i * 0.618034) % 1], i * 4);
    // wind: a metre or three a second, not all at one pace
    shape.set([width * 0.5, thick * 0.5, strength, (2.0 + ((i * 7) % 5) * 0.55) / radius], i * 4);
  });
  geometry.setAttribute('aPlace', new THREE.InstancedBufferAttribute(place, 4));
  geometry.setAttribute('aShape', new THREE.InstancedBufferAttribute(shape, 4));
  geometry.instanceCount = WISPS.length;

  const material = new THREE.ShaderMaterial({
    uniforms: { uNoise: { value: noise }, uTime: { value: 0 } },
    transparent: true, depthWrite: false, depthTest: true, premultipliedAlpha: true, fog: false,
    vertexShader: /* glsl */ `
      attribute vec4 aPlace, aShape; uniform float uTime;
      varying vec2 vQ; varying vec3 vRay; varying vec4 vInfo;
      void main(){
        float a=aPlace.x+uTime*aShape.w;
        vec3 centre=vec3(cos(a)*aPlace.y, aPlace.z, sin(a)*aPlace.y);
        vec3 toEye=cameraPosition-centre;
        float dist=length(toEye);
        vec3 right=normalize(cross(vec3(0.0,1.0,0.0), toEye)), up=normalize(cross(toEye, right));
        vec3 world=centre+right*position.x*aShape.x+up*position.y*aShape.y*1.6;
        vQ=position.xy; vRay=world-cameraPosition;
        // thins away as the camera flies into it, so nothing ever pops
        vInfo=vec4(aPlace.w, aShape.z*smoothstep(35.0,170.0,dist), aShape.x, aShape.y);
        gl_Position=projectionMatrix*viewMatrix*vec4(world,1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D uNoise; uniform float uTime;
      varying vec2 vQ; varying vec3 vRay; varying vec4 vInfo;
      ${ATMOSPHERE_GLSL}
      void main(){
        float seed=vInfo.x*7.31;
        vec2 p=vQ*vec2(vInfo.z/260.0, vInfo.w/120.0)+vec2(seed, seed*1.7)+vec2(uTime*0.0035,0.0);
        float warp=texture2D(uNoise,p*0.6+0.13,1.5).r-0.5;
        float n=texture2D(uNoise,p+vec2(warp*0.025, warp*0.055),0.8).r*0.76+texture2D(uNoise,p*2.3,1.0).b*0.24;
        float r=length(vec2(vQ.x, vQ.y*1.15+warp*0.45));
        float body=smoothstep(0.40,0.74,n)*(1.0-smoothstep(0.25,1.0,r))*(1.0-smoothstep(0.75,1.0,max(abs(vQ.x),abs(vQ.y))));
        float alpha=clamp(body*1.35,0.0,1.0)*vInfo.y;
        if(alpha<0.004) discard;
        vec3 rd=normalize(vRay);
        float toward=clamp(skySide(rd)*0.5+0.5,0.0,1.0);
        float top=clamp(vQ.y*0.9+0.45+(n-0.55)*1.4,0.0,1.0);
        vec3 shade=mix(vec3(0.240,0.180,0.450), vec3(0.560,0.230,0.330), toward);
        vec3 lit=mix(vec3(0.90,0.50,0.50), vec3(1.45,0.74,0.27), toward*toward);
        vec3 c=mix(shade,lit,top);
        c+=vec3(1.6,0.80,0.25)*pow(max(dot(rd,SUN_DIRECTION),0.0),9.0)*(1.0-body*0.6);
        c=mix(c, hazeColor(rd), hazeAmount(vRay, cameraPosition.y)*0.7);
        gl_FragColor=vec4(c*alpha, alpha);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'wisps';
  mesh.frustumCulled = false;
  mesh.userData.farShadow = false;
  return { mesh, update(t) { material.uniforms.uTime.value = t; } };
}
