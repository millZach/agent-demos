// kit.bake, taken in two steps: every surface shader compiles together, then they are drawn in
// order, so a later surface can be composed from the textures already baked.
import * as THREE from 'three';

const VERT = 'varying vec2 vUv; void main(){ vUv = position.xy*0.5+0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const pass = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false });
const HASH = 'float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }';

/**
 * specs: { name: { size, body, pars, relief, inputs } }. `body` is GLSL as for kit.bake.
 * `inputs` maps a uniform name to the spec (listed earlier) whose colour map it samples.
 * Returns { name: { map, normalMap, orm } }, all tiling.
 */
export async function bakeAll(renderer, specs) {
  const triangle = new THREE.BufferGeometry();
  triangle.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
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

  const jobs = Object.entries(specs).map(([name, spec]) => {
    const uniforms = { uData: { value: 0 } };
    const declare = Object.keys(spec.inputs || {}).map((u) => { uniforms[u] = { value: null }; return `uniform sampler2D ${u};`; }).join('\n');
    const material = pass(uniforms, `uniform int uData;
      ${declare}
      ${HASH}
      ${spec.pars || ''}
      void main(){
        vec2 uv = vUv;
        vec3 albedo = vec3(0.5); float height = 0.0, rough = 0.5, metal = 0.0;
        ${spec.body}
        gl_FragColor = uData == 0 ? vec4(albedo, 1.0) : vec4(height, rough, metal, 1.0);
      }`);
    return { name, spec, material };
  });

  const scene = new THREE.Scene();
  const quad = (material) => { const q = new THREE.Mesh(triangle, material); q.frustumCulled = false; return q; };
  for (const j of jobs) scene.add(quad(j.material));
  scene.add(quad(toNormal), quad(toORM));
  const probe = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, type: THREE.HalfFloatType });
  renderer.setRenderTarget(probe);
  const compiled = renderer.compileAsync(scene, camera);
  renderer.setRenderTarget(null);
  await compiled;
  probe.dispose();

  const screen = quad(jobs[0].material);
  scene.clear();
  scene.add(screen);
  const draw = (material, target) => {
    screen.material = material;
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
  };
  const out = {};
  for (const { name, spec, material } of jobs) {
    const size = spec.size;
    const make = (srgb) => {
      const rt = new THREE.WebGLRenderTarget(size, size, {
        depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
        colorSpace: srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace,
      });
      rt.texture.anisotropy = 16;
      rt.texture.wrapS = rt.texture.wrapT = THREE.RepeatWrapping;
      return rt;
    };
    const map = make(true), normal = make(false), orm = make(false);
    const data = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, type: THREE.HalfFloatType });
    for (const [u, from] of Object.entries(spec.inputs || {})) material.uniforms[u].value = out[from].map;
    material.uniforms.uData.value = 0;
    draw(material, map);
    material.uniforms.uData.value = 1;
    draw(material, data);
    toNormal.uniforms.tData.value = toORM.uniforms.tData.value = data.texture;
    toNormal.uniforms.uTexel.value.set(1 / size, 1 / size);
    toNormal.uniforms.uRelief.value = spec.relief ?? 1;
    draw(toNormal, normal);
    draw(toORM, orm);
    data.dispose();
    material.dispose();
    out[name] = { map: map.texture, normalMap: normal.texture, orm: orm.texture };
  }
  renderer.setRenderTarget(null);
  toNormal.dispose();
  toORM.dispose();
  return out;
}
