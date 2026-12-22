// Shared PBR materials. All use vertex colours, so one material serves many tints (and merges into one draw call).
import * as THREE from 'three';
import { SURFACES } from './textures.js';

export function createMaterials(baker) {
  const tex = {};
  const surface = (name) => {
    if (!tex[name]) {
      const set = baker.bake(SURFACES[name]);
      for (const t of [set.map, set.normalMap, set.orm]) t.repeat.set(1 / set.tile, 1 / set.tile);
      tex[name] = set;
    }
    return tex[name];
  };
  const mat = {};
  const std = (name, surf, opts = {}) => {
    const t = surf ? surface(surf) : null;
    const { normal = 1, ao = true, ...rest } = opts;
    const m = new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 1,
      metalness: 0,
      ...(t ? { map: t.map, normalMap: t.normalMap, roughnessMap: t.orm, ...(ao ? { aoMap: t.orm } : {}) } : {}),
      ...rest,
    });
    if (t) m.normalScale.set(normal, normal);
    m.name = name;
    mat[name] = m;
    return m;
  };

  // roofs
  std('roofTile', 'roofTile', { metalness: 0.18, envMapIntensity: 1.3 });
  std('roofRidge', 'stone', { color: 0x6a707c, metalness: 0.22, roughness: 0.62 });
  std('copperRoof', 'roofTile', { color: new THREE.Color(0.72, 1.75, 1.45), metalness: 0.3, envMapIntensity: 1.2 });
  std('thatch', 'thatch');
  // timber
  std('wood', 'wood');
  std('woodDark', 'wood', { color: new THREE.Color(0.36, 0.29, 0.26) });
  std('woodLight', 'wood', { color: new THREE.Color(1.75, 1.55, 1.25) });
  std('lacquer', 'lacquer', { color: 0xb8321d, roughness: 1.05 });
  std('lacquerBlack', 'lacquer', { color: 0x17110f, roughness: 0.95 });
  std('bark', 'bark');
  // earth and stone
  std('plaster', 'plaster');
  std('stone', 'stone');
  std('stoneWall', 'stoneWall');
  std('paving', 'paving');
  std('rock', 'rock');
  std('moss', 'moss');
  std('gravel', 'gravel');
  std('sand', 'sand');
  std('soil', 'soil');
  // cloth and paper
  std('cloth', 'cloth', { side: THREE.DoubleSide, ao: false });
  const paper = std('paper', 'paper', { ao: false, emissive: 0xffa24e, emissiveIntensity: 0.55 });
  paper.emissiveMap = paper.map;
  // light and metal
  std('windowGlow', 'paper', { color: 0x6b4a30, emissive: 0xffa648, emissiveIntensity: 1.5, ao: false }).emissiveMap = surface('paper').map;
  std('lanternRed', 'paper', { color: 0xd8301f, emissive: 0xff3a16, emissiveIntensity: 1.25, ao: false }).emissiveMap = surface('paper').map;
  std('lanternWarm', 'paper', { color: 0xf0d6a2, emissive: 0xffb055, emissiveIntensity: 1.5, ao: false }).emissiveMap = surface('paper').map;
  std('interior', null, { color: 0x160d08, roughness: 0.9 });
  std('gold', null, { color: 0xe0aa45, metalness: 1, roughness: 0.3 });
  std('bronze', 'stone', { color: 0x7a6a44, metalness: 0.85, roughness: 0.55, ao: false });
  std('plain', null, { roughness: 0.82 });

  /** Shadow-aware backlight through thin things (blossom, leaves, paper, cloth). amount about 0.2..1. */
  function translucent(material, amount = 0.6) {
    material.defines = { ...material.defines, TRANSLUCENCY: Number(amount).toFixed(3) };
    material.needsUpdate = true;
    return material;
  }
  translucent(mat.cloth, 0.45);

  return { mat, tex, surface, translucent };
}
