// Look module: sun, sky, cloud sea, shadows, haze and post-processing. Owner: the look builder.
// Interface used by core: default export build(ctx) -> { setSize(w,h), render(camera,t), setQuality(q) }.
//
// Film maker API (window.__world.look), all optional and sticky until changed:
//   look.setFocus(14)                                   focus 14 m ahead with the default blur
//   look.setFocus({ distance: 14, aperture: 0.8, maxBlur: 28 })
//   look.setFocus({ target: [x, y, z], aperture: 0.6 }) keep a world point sharp while the camera moves
//   look.setFocus(null)                                 off (the default)
//   look.set({ exposure: 1, bloom: 1, shafts: 1, flare: 1, vignette: 0.3, meter: 1, rim: 1, fan: 1 })
//     rim = golden edge light, fan = crepuscular rays around the sun (both multipliers)
//     meter 1 = auto exposure from the frame itself (no history); 0 = locked exposure for a shot
// URL: ?dof=distance[,aperture[,maxBlur]]
import * as THREE from 'three';
import { SunLight } from 'three/addons/lights/SunLight.js';
import { SUN_DIR, LIGHT, patchFog, patchLighting } from './atmosphere.js';
import { patchShadowChunk, IslandSunShadow } from './shadows.js';
import { createSky } from './sky.js';
import { createPost } from './post.js';
import { createWisps } from './wisps.js';

export default async function build(ctx) {
  const { scene, root, renderer, kit, env, layout, params } = ctx;

  // global shader patches must happen before any material compiles
  patchShadowChunk();
  patchLighting();
  patchFog();

  env.sunDirection.copy(SUN_DIR);
  env.sunColor.copy(LIGHT.sunColor);
  env.sunIntensity = LIGHT.sunIntensity;

  const sun = new SunLight(LIGHT.sunColor, LIGHT.sunIntensity);
  sun.position.copy(SUN_DIR);
  sun.castShadow = true;
  sun.shadow = new IslandSunShadow();
  sun.shadow.everyFrame = !!ctx.capture; // video frames are made in any order, so nothing may be kept between them
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00006;
  root.add(sun);

  root.add(new THREE.HemisphereLight(LIGHT.hemiSky, LIGHT.hemiGround, LIGHT.hemiIntensity));
  const fill = new THREE.DirectionalLight(LIGHT.fillColor, LIGHT.fillIntensity);
  fill.position.set(-SUN_DIR.x, 0.55, -SUN_DIR.z).multiplyScalar(100);
  root.add(fill);

  scene.fog = new THREE.FogExp2(0xc79a9c, 1.0); // density 1 = the haze as designed

  const sky = createSky(kit, renderer);
  root.add(sky.dome);
  const wisps = createWisps(sky.puffs);
  root.add(wisps.mesh);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTarget = pmrem.fromScene(sky.environmentScene(), 0.015, 1, 8000);
  scene.environment = envTarget.texture;
  scene.environmentIntensity = LIGHT.environmentIntensity;
  pmrem.dispose();

  const post = createPost(renderer, { sun, sky });
  post.settings.baseExposure = LIGHT.exposure;

  const dir = new THREE.Vector3(), probe = new THREE.Vector3();
  /** Distance to whatever the camera looks at, so near shadow cascades land where the eye is. */
  function focusDistance(camera) {
    camera.getWorldDirection(dir);
    for (let s = 2; s < 600; s += Math.max(2, s * 0.07)) {
      probe.copy(camera.position).addScaledVector(dir, s);
      const h = layout.heightAt(probe.x, probe.z);
      if (h > -190 && probe.y < h + 1) return s;
    }
    const ground = layout.heightAt(camera.position.x, camera.position.z);
    return Math.max(20, camera.position.y - Math.max(0, ground));
  }

  const look = {
    sun, sky, post,
    setSize(w, h) { post.setSize(w, h); },
    setQuality(quality) {
      const high = quality !== 'medium';
      post.settings.ao = high;
      post.settings.levels = high ? 6 : 5;
      post.settings.shafts = high ? 1 : 0;
      sky.sea.scale = quality === 'ultra' ? 0.75 : high ? 0.5 : 0.4;
      const size = quality === 'ultra' ? 3072 : high ? 2048 : 1536;
      if (sun.shadow.mapSize.x !== size) {
        sun.shadow.mapSize.set(size, size);
        sun.shadow.map?.depthTexture?.dispose();
        sun.shadow.map?.dispose();
        sun.shadow.map = null;
      }
    },
    /** Depth of field. null = off; a number = distance in metres; or {distance | target, aperture, maxBlur}. */
    setFocus(focus) {
      if (focus === null || focus === undefined || focus === false) { post.settings.focus = null; return; }
      const f = typeof focus === 'number' ? { distance: focus } : focus;
      const t = f.target;
      post.settings.focus = {
        distance: f.distance ?? 20,
        target: t ? (Array.isArray(t) ? new THREE.Vector3(...t) : new THREE.Vector3().copy(t)) : null,
        aperture: f.aperture ?? 0.7,
        maxBlur: f.maxBlur ?? 24, // pixels of blur diameter at 1080p for something infinitely far
      };
    },
    /** Grade controls: exposure, bloom, shafts, flare (multipliers) and vignette (0..1). */
    set(values) {
      for (const key of ['exposure', 'bloom', 'shafts', 'flare', 'vignette', 'meter', 'rim', 'fan']) if (Number.isFinite(values?.[key])) post.settings[key] = values[key];
    },
    render(camera, t) {
      camera.updateMatrixWorld();
      sky.update(t, camera);
      wisps.update(t);
      sun.shadow.focus = focusDistance(camera);
      sun.shadow.refreshFar(t, camera.position);
      renderer.shadowMap.needsUpdate = true;
      post.render(scene, camera, t);
    },
  };

  const dof = (params.get('dof') || '').split(',').map(Number);
  if (dof[0] > 0) look.setFocus({ distance: dof[0], aperture: dof[1] || undefined, maxBlur: dof[2] || undefined });

  return look;
}
