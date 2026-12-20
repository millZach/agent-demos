// The lens. The scene is drawn once into a multisampled linear picture; then, all before one tone map:
// round out-of-focus discs, things in the air, glow, an optional fisheye, vignette, colour and grain.
//
// One number, quality (0..1), trades looks for speed: picture size, blur samples, glow levels.
// Settings for each look are the `post` entry of looks.js, merged over LENS below.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { FULL_VERT, SPLIT_FRAG, GATHER_FRAG, BRIGHT_FRAG, DOWN_FRAG, UP_FRAG, FINAL_FRAG } from './lens-shaders.js';

export const LENS = {
  quality: 1,
  scale: 1, // picture size against the screen's pixels, before quality
  // blur radii are fractions of the picture height. zone: how far either side of the focus stays perfectly sharp (fraction of the focus distance)
  dof: { aperture: 0.0085, far: 0.010, near: 0.006, zone: 0.0, nearBy: 0.45, rim: 0.0, lemon: 0.0, hot: [0, 2, 8, 900] }, // hot: gain for bright points before they are spread, where it starts and ends, the brightest they may be
  glow: { mix: 0, add: 0, knee: 0.6, hold: 0.02, tints: ['#ffffff', '#ffffff', '#ffffff'] },
  fisheye: null, // { angle: degrees across the picture, shape: 0..1, ring: [start, end, dark], fringe }
  sharpen: 0,
  airEdges: false, // keep things in the air on the right side of outlines: 2 is four more samples a pixel, 3 is nine and smooths the beam's haze; worth it when those are on
  vignette: [0.2, 0.4],
  tone: 'aces', // 'aces' | 'agx' | 'neutral'
  white: [1, 1, 1], lift: [0, 0, 0], gamma: [1, 1, 1], gain: [1, 1, 1], shade: [0, 0, 0], shine: [0, 0, 0],
  contrast: 0, saturation: 1, tame: 0,
  grain: [0.02, 1.2],
};
const TONES = { aces: 0, agx: 1, neutral: 2 };
const LEVELS = 4; // sizes of glow: 1/4, 1/8, 1/16, 1/32

/** A tile of soft noise, about a normal spread round one half. */
function noiseTile(n = 256) {
  const data = new Uint8Array(n * n * 4);
  let s = 1234567;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = 0; i < data.length; i++) data[i] = Math.round(255 * Math.min(1, Math.max(0, 0.5 + (rnd() + rnd() + rnd() - 1.5) * 0.5)));
  const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

export function buildPost(renderer, scene, camera, opts = {}) {
  const set = { ...LENS, ...opts, dof: opts.dof === false ? null : { ...LENS.dof, ...opts.dof }, glow: { ...LENS.glow, ...opts.glow } };
  const fish = set.fisheye ? { angle: 110, shape: 0.3, ring: [0.98, 1.08, 1], fringe: 0.004, ...set.fisheye } : null;
  const ask = Number(new URLSearchParams(location.search).get('quality'));
  let quality = ask > 0 ? Math.min(1, ask) : set.quality;

  const half = THREE.HalfFloatType;
  const full = new THREE.WebGLRenderTarget(4, 4, { type: half, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
  const mips = { type: half, count: 2, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter };
  const split = set.dof ? new THREE.WebGLRenderTarget(4, 4, mips) : null;
  const blur = set.dof ? new THREE.WebGLRenderTarget(4, 4, { type: half, count: 2, depthBuffer: false }) : null;
  const air = new THREE.WebGLRenderTarget(4, 4, { type: half, depthBuffer: false });
  const down = [], up = [];
  for (let i = 0; i < LEVELS; i++) {
    down.push(new THREE.WebGLRenderTarget(4, 4, { type: half, depthBuffer: false }));
    if (i < LEVELS - 1) up.push(new THREE.WebGLRenderTarget(4, 4, { type: half, depthBuffer: false }));
  }

  // the lens as anything else can read it: things in the air are drawn into `air`, blurred by the same numbers
  const lens = {
    tDepth: { value: full.depthTexture },
    uLens: { value: new THREE.Vector4(0.3, 0, 0, 1) },
    uMaxBlur: { value: new THREE.Vector2(1e-5, 1e-5) },
    uClip: { value: new THREE.Vector2(camera.near, camera.far) },
    tNoise: { value: noiseTile() },
    uTime: { value: 0 },
    uAirSize: { value: new THREE.Vector2(4, 4) },
  };
  if (set.dof) {
    lens.uLens.value.set(0.3, set.dof.aperture, set.dof.zone, set.dof.nearBy);
    lens.uMaxBlur.value.set(set.dof.far, set.dof.near);
  }
  const airScene = new THREE.Scene();
  const before = scene.userData.lens;
  const shared = scene.userData.lens = { air: airScene, uniforms: lens, get quality() { return quality; }, dof: set.dof, focus: null };

  const v2 = (x = 0, y = x) => ({ value: new THREE.Vector2(x, y) });
  const v3 = (a) => ({ value: new THREE.Vector3(...a) });
  const make = (fragmentShader, uniforms, defines = {}) => new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, vertexShader: FULL_VERT, fragmentShader, uniforms, defines, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
  });
  const splitMat = set.dof && make(SPLIT_FRAG, { ...lens, tColor: { value: full.texture }, uTexel: v2(), uHot: { value: new THREE.Vector4(set.dof.hot[0], set.dof.hot[1], set.dof.hot[2], set.dof.hot[3] ?? 900) } });
  const gatherMat = set.dof && make(GATHER_FRAG, {
    tFar: { value: split.textures[0] }, tNear: { value: split.textures[1] }, uTexel: v2(), uRadius: v2(),
    uTaps: { value: new Int32Array([48, 24]) }, uShape: v2(set.dof.rim, set.dof.lemon),
  });
  const brightMat = make(BRIGHT_FRAG, { tMap: { value: full.texture }, uTexel: v2(), uKnee: v2(set.glow.knee, set.glow.hold) });
  const downMat = make(DOWN_FRAG, { tMap: { value: null }, uTexel: v2() });
  const upMat = make(UP_FRAG, { tMap: { value: null }, tWide: { value: null }, uTexel: v2(), uTint: { value: new THREE.Color() } });
  const tints = set.glow.tints.map((c) => new THREE.Color(c));
  const defines = { TONE: TONES[set.tone] ?? 0 };
  if (fish) defines.FISHEYE = 1;
  if (set.dof) defines.DOF = 1;
  if (set.airEdges) defines.AIR_EDGES = set.airEdges === 3 ? 3 : 2;
  const finalMat = make(FINAL_FRAG, {
    ...lens, tColor: { value: full.texture }, tFar: { value: blur?.textures[0] ?? null }, tNear: { value: blur?.textures[1] ?? null },
    tAir: { value: air.texture }, tGlow: { value: up[0].texture },
    uTexel: v2(), uHalf: v2(), uSize: v2(), uGlow: v2(set.glow.mix, set.glow.add),
    uFish: v3([0.9, 1, fish?.shape ?? 0]), uRing: v3(fish?.ring ?? [2, 3, 0]), uFringe: { value: fish?.fringe ?? 0 }, uSharpen: { value: set.sharpen },
    uVignette: v2(...set.vignette), uWhite: v3(set.white), uLift: v3(set.lift), uGamma: v3(set.gamma), uGain: v3(set.gain),
    uShade: v3(set.shade), uShine: v3(set.shine), uTone: v3([set.contrast, set.saturation, set.tame]), uGrain: v3([...set.grain, 0]),
  }, defines);
  const quad = new FullScreenQuad(finalMat);
  const size = new THREE.Vector2(), fwd = new THREE.Vector3(), clear = new THREE.Color();
  let levels = LEVELS;

  function pass(material, target) {
    quad.material = material;
    renderer.setRenderTarget(target);
    quad.render(renderer);
  }

  function setSize() {
    renderer.getDrawingBufferSize(size);
    const k = set.scale * (0.6 + 0.4 * quality);
    const w = Math.max(8, Math.round(size.x * k / 4) * 4), h = Math.max(8, Math.round(size.y * k / 4) * 4);
    full.setSize(w, h);
    // the blurred half-size pictures follow the screen, not the picture size, so a fisheye's larger picture does not make them dearer
    const s = Math.min(1, 1 / set.scale);
    const hw = Math.round(w * s / 2), hh = Math.round(h * s / 2);
    split?.setSize(hw, hh); blur?.setSize(hw, hh); air.setSize(hw, hh);
    levels = quality > 0.45 ? LEVELS : LEVELS - 1;
    for (let i = 0, dw = hw >> 1, dh = hh >> 1; i < LEVELS; i++, dw = Math.max(2, dw >> 1), dh = Math.max(2, dh >> 1)) {
      down[i].setSize(dw, dh); up[i]?.setSize(dw, dh);
    }
    lens.uAirSize.value.set(hw, hh);
    if (set.dof) {
      splitMat.uniforms.uTexel.value.set(1 / w, 1 / h);
      gatherMat.uniforms.uTexel.value.set(1 / hw, 1 / hh);
      gatherMat.uniforms.uRadius.value.set(set.dof.far * hh, set.dof.near * hh);
      gatherMat.uniforms.uTaps.value[0] = Math.round(16 + 40 * quality);
      gatherMat.uniforms.uTaps.value[1] = Math.round(10 + 18 * quality);
    }
    const u = finalMat.uniforms;
    u.uTexel.value.set(1 / w, 1 / h); u.uHalf.value.set(1 / hw, 1 / hh); u.uSize.value.copy(size);
    u.uGrain.value.y = set.grain[1] * renderer.getPixelRatio() / 2; // the same size on the glass whatever the screen
  }

  function fitFisheye() {
    // the flat picture has to hold everything the fisheye looks at. Its width is set by the camera's own field of view (the `cam` entry of the look).
    if (!fish) return;
    const u = finalMat.uniforms.uFish.value;
    u.y = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.max(1, camera.aspect);
    u.x = Math.min(THREE.MathUtils.degToRad((fish.angle + (camera.userData.open || 0)) / 2), Math.atan(u.y)); // never past the edge of what was drawn
  }

  setSize();
  return {
    uniforms: finalMat.uniforms, lens, settings: set, targets: { full, split, blur, air, down, up },
    setSize,
    get quality() { return quality; },
    /** 1 is everything, 0.5 suits a slow phone, 0.2 is the least that still looks like this game. */
    setQuality(q) { quality = Math.min(1, Math.max(0.05, q)); setSize(); },
    /** Keep this point sharp. fx.js knows the board better and may name its own point (scene.userData.lens.focus). */
    focusOn(point) {
      point = scene.userData.lens.focus ?? point;
      camera.getWorldDirection(fwd);
      const z = (point.x - camera.position.x) * fwd.x + (point.y - camera.position.y) * fwd.y + (point.z - camera.position.z) * fwd.z;
      lens.uLens.value.x = Math.max(0.02, z);
    },
    /** Where a point in the world shows on screen, lens and all: 0..1 from the left and from the top. */
    place(p) {
      const v = fwd.copy(p).project(camera), wide = Math.max(1, camera.aspect), tall = Math.max(1, 1 / camera.aspect);
      let x = v.x * (camera.aspect >= 1 ? 1 : 1 / tall), y = v.y * (camera.aspect >= 1 ? 1 / wide : 1);
      if (fish) {
        const F = finalMat.uniforms.uFish.value, flat = Math.hypot(x, y), a = Math.atan(flat * F.y);
        let lo = 0, hi = 3; for (let i = 0; i < 18; i++) { const r = (lo + hi) / 2; if (r * F.x * (1 - F.z) + 2 * Math.atan(r * Math.tan(F.x / 2)) * F.z < a) lo = r; else hi = r; }
        if (flat > 1e-6) { x *= lo / flat; y *= lo / flat; }
      }
      return [0.5 + x * (camera.aspect >= 1 ? 1 : tall) / 2, 0.5 - y * (camera.aspect >= 1 ? wide : 1) / 2];
    },
    render(time) {
      lens.uClip.value.set(camera.near, camera.far); lens.uTime.value = time % 1000;
      fitFisheye();
      renderer.setRenderTarget(full);
      renderer.render(scene, camera);
      if (set.dof) { pass(splitMat, split); pass(gatherMat, blur); }

      renderer.getClearColor(clear);
      const alpha = renderer.getClearAlpha();
      renderer.setClearColor(0x000000, 0);
      renderer.setRenderTarget(air);
      renderer.render(airScene, camera);
      renderer.setClearColor(clear, alpha);

      brightMat.uniforms.uTexel.value.copy(finalMat.uniforms.uTexel.value);
      pass(brightMat, down[0]);
      for (let i = 1; i < levels; i++) {
        downMat.uniforms.tMap.value = down[i - 1].texture;
        downMat.uniforms.uTexel.value.set(1 / down[i - 1].width, 1 / down[i - 1].height);
        pass(downMat, down[i]);
      }
      for (let i = levels - 2; i >= 0; i--) {
        const wide = i === levels - 2 ? down[i + 1] : up[i + 1];
        upMat.uniforms.tMap.value = down[i].texture; upMat.uniforms.tWide.value = wide.texture;
        upMat.uniforms.uTexel.value.set(1 / wide.width, 1 / wide.height);
        upMat.uniforms.uTint.value.copy(tints[Math.min(i, tints.length - 1)]);
        pass(upMat, up[i]);
      }
      pass(finalMat, null);
    },
    /** Frees everything made here. Dispose of fx.js first: it draws into this lens's air. */
    dispose() {
      if (scene.userData.lens === shared) { if (before) scene.userData.lens = before; else delete scene.userData.lens; }
      renderer.setRenderTarget(null);
      for (const t of [full, split, blur, air, ...down, ...up]) t?.dispose();
      for (const m of [splitMat, gatherMat, brightMat, downMat, upMat, finalMat]) if (m) m.dispose();
      lens.tNoise.value.dispose();
      quad.dispose();
    },
  };
}
