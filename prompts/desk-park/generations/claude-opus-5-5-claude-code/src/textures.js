// Loads whatever baked textures exist. assets/tex/manifest.json is written by the Blender scripts.
import * as THREE from 'three';

/** desk: also load the plain wooden desk of the hand look test (2.8 MB the game has no use for). */
export async function loadTextures(renderer, { desk = false, deck = '' } = {}) {
  let manifest = {};
  try {
    const r = await fetch('./assets/tex/manifest.json', { cache: 'no-cache' });
    if (r.ok) manifest = await r.json();
  } catch { /* no textures baked yet: plain colours are used */ }

  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const load = async (file, { srgb = false, repeat = null, flipY = false } = {}) => {
    if (!file) return null;
    const t = await loader.loadAsync('./assets/tex/' + file);
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.flipY = flipY; // glTF convention: UV origin at the top left
    t.anisotropy = Math.min(8, maxAniso);
    if (repeat) {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(repeat[0], repeat[1]);
    }
    t.needsUpdate = true;
    return t;
  };
  const m = desk ? manifest : { ...manifest, desk: null };
  if (deck && m.graphic) m.graphic = { map: deck };
  const deskSize = [2.4, 1.4];
  const deskRep = m.desk ? [deskSize[0] / m.desk.tile, deskSize[1] / m.desk.tile] : null;
  const gripRep = m.grip ? [0.029 / m.grip.tile, 0.096 / m.grip.tile] : null;
  const [skinMap, skinNormal, skinRough, skinDetail, gripMap, gripNormal, graphicMap, plyMap, deskMap, deskNormal, deskRough,
    knitColor, knitNormal, ribNormal, knitColorCuff] =
    await Promise.all([
      load(m.skin?.map, { srgb: true }), load(m.skin?.normal), load(m.skin?.rough),
      load(m.skinDetail?.normal, { repeat: [1, 1] }),
      load(m.grip?.map, { srgb: true, repeat: gripRep }), load(m.grip?.normal, { repeat: gripRep }),
      load(m.graphic?.map, { srgb: true }), load(m.ply?.map, { srgb: true, repeat: [1, 1] }),
      load(m.desk?.map, { srgb: true, repeat: deskRep, flipY: true }),
      load(m.desk?.normal, { repeat: deskRep, flipY: true }),
      load(m.desk?.rough, { repeat: deskRep, flipY: true }),
      load(m.sleeve?.color, { srgb: true, repeat: [16, 11] }), load(m.sleeve?.knit, { repeat: [16, 11] }),
      load(m.sleeve?.rib, { repeat: [12, 12] }), load(m.sleeve?.color, { srgb: true, repeat: [12, 12] }),
    ]);
  return {
    skin: { map: skinMap, normalMap: skinNormal, roughnessMap: skinRough, detailNormal: skinDetail, detailRepeat: m.skinDetail?.repeat ?? 22 },
    sleeve: { color: knitColor, colorCuff: knitColorCuff, knit: knitNormal, rib: ribNormal },
    gripMap, gripNormal, graphicMap, plyMap,
    desk: { map: deskMap, normalMap: deskNormal, roughnessMap: deskRough, size: deskSize },
    envFile: m.env?.file ? './assets/tex/' + m.env.file : null,
    envIntensity: m.env?.intensity,
    backgroundIntensity: m.env?.background,
    sunDir: m.env?.sunDir, sunColor: m.env?.sunColor, sunIntensity: m.env?.sunIntensity,
    propsFile: m.props?.file ? './assets/' + m.props.file : null,
  };
}
