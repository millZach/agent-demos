// The bedroom and the track: meshes, photographed surfaces and light made in Blender (blender/room_*.py).
//
// The light is in two halves that add up. `light.webp` holds the sky and every bounce, worked out beforehand. The sun's direct light
// is drawn live, seen past the room through a shadow picture taken once (`roomSun`), and past cars, cat and shark through the usual one.
import * as THREE from 'three';
import { HDRLoader } from '../lib/HDRLoader.js';

export const SUN_WAY = new THREE.Vector3(88, 73, -112).normalize(), SUN_COLOUR = new THREE.Color('#ffe2b8'), SUN_POWER = 11;
const WINDOW_WALL = -100.4; // z of the inside of the wall with the windows. What stands beyond it shades softly, what stands inside the room sharply
const shared = { tRoomSun: { value: null }, uRoomSun: { value: new THREE.Matrix4() }, uRoomSoft: { value: 1 / 4096 }, tRoomWin: { value: null }, uRoomDeep: { value: new THREE.Vector4() }, uRoomWin: { value: new THREE.Vector2() } };

// every lit material goes through here: the sun only reaches it where the room lets it through
export function sunlit(m, extra) {
  if (m.userData.sunlit) return m; m.userData.sunlit = true;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, shared);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      uniform highp sampler2DShadow tRoomSun; uniform mat4 uRoomSun; uniform float uRoomSoft; uniform sampler2D tRoomWin; uniform vec4 uRoomDeep; uniform vec2 uRoomWin;
      float roomSun( vec3 viewPos, vec3 n ) {
        vec4 q = uRoomSun * vec4( viewPos + n * 0.12, 1.0 ); vec3 c = q.xyz * 0.5 + 0.5; c.z -= 0.0006; float s = 0.0;
        for ( int i = 0; i < 8; i ++ ) { float a = float( i ) * 2.39996, r = sqrt( ( float( i ) + 0.5 ) / 8.0 ) * 2.6 * uRoomSoft; s += texture( tRoomSun, vec3( c.xy + vec2( cos( a ), sin( a ) ) * r, c.z ) ); }
        // the sun is a disc, not a point: the further a window bar is away, the softer its shadow
        float deep = dot( uRoomDeep, vec4( q.xyz, 1.0 ) ), win = 0.0; // the strip right at the window wall lies in its shade
        if ( deep > 0.0 ) {
          float lod = max( 0.0, log2( ( 0.25 + deep * 0.021 ) / ( uRoomWin.x * 2.3 ) ) ), o = 0.5 * exp2( lod ) * uRoomWin.y;
          win = 0.25 * ( textureLod( tRoomWin, c.xy + vec2( o, o * 0.4 ), lod ).r + textureLod( tRoomWin, c.xy + vec2( - o * 0.4, o ), lod ).r + textureLod( tRoomWin, c.xy + vec2( - o, - o * 0.4 ), lod ).r + textureLod( tRoomWin, c.xy + vec2( o * 0.4, - o ), lod ).r );
        }
        return s / 8.0 * win;
      }`).replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= roomSun( geometryPosition, geometryNormal );'));
    if (!sh.fragmentShader.includes('directLight.color *= roomSun')) console.error('the sun patch did not fit this three.js');
    extra?.(sh);
  };
  m.customProgramCacheKey = () => 'sun' + (m.userData.kind || ''); m.needsUpdate = true; return m;
}

// surfaces of the room: photo tinted by our own colour, relief and roughness packed in one picture, light from the light map
function surface(name, info, tex, light, level) {
  const pic = name === 'curtain' ? 'linen' : name, photo = info.photos[pic], isTrack = name.startsWith('track'), m = new THREE.MeshPhysicalMaterial({ lightMap: light, lightMapIntensity: Math.PI * info.lightScale, vertexColors: !isTrack, metalness: name === 'metal' ? 1 : 0, specularIntensity: 1 });
  m.roughness = { ceiling: 0.95, white: 0.42, paper: 0.8, paint: 0.4, plastic: 0.3, metal: 0.28, track_side: 0.4 }[name] ?? 1;
  if (photo || name === 'track') { m.map = tex(pic, true); m.normalMap = m.roughnessMap = tex(pic + '_nr', false); m.normalScale.setScalar(name === 'track' ? 0.8 : name === 'rug' ? 1.3 : 1); }
  if (name === 'track_side') m.color.set('#ff5a06');
  if (['linen', 'curtain', 'cotton', 'wool', 'rug', 'denim'].includes(name)) { m.side = THREE.DoubleSide; m.specularIntensity = 0.35; }
  m.userData.kind = name; const grey = { value: photo?.grey || 0 };
  return sunlit(m, (sh) => {
    sh.uniforms.uGrey = grey; sh.uniforms.uLevel = { value: level }; let f = sh.fragmentShader;
    f = f.replace('#include <common>', '#include <common>\nuniform float uGrey; uniform float uLevel;');
    if (photo?.grey) f = f.replace('#include <map_fragment>', 'diffuseColor.rgb *= dot( texture2D( map, vMapUv ).rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) / uGrey;');
    if (!isTrack) f = f.replace('#include <color_fragment>', 'diffuseColor.rgb *= pow( clamp( vColor.rgb, 0.0, 1.0 ), vec3( 2.2 ) );');
    f = f.replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness;\n#ifdef USE_ROUGHNESSMAP\nroughnessFactor *= texture2D( roughnessMap, vRoughnessMapUv ).b;\n#endif');
    f = f.replace('#include <normal_fragment_maps>', '#ifdef USE_NORMALMAP_TANGENTSPACE\nvec3 mapN = vec3( texture2D( normalMap, vNormalMapUv ).xy * 2.0 - 1.0, 0.0 ); mapN.z = sqrt( max( 0.05, 1.0 - dot( mapN.xy, mapN.xy ) ) ); mapN.xy *= normalScale; normal = normalize( tbn * mapN );\n#endif');
    // the light map already holds the room's soft light, so only take reflections from the room picture, and fewer of them in dark corners
    f = f.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', '') + '\n#if defined( USE_LIGHTMAP ) && defined( RE_IndirectSpecular )\nfloat nook = clamp( dot( lightMapIrradiance, vec3( 0.333 ) ) / ( 3.1416 * uLevel ), 0.12, 1.0 ); radiance *= nook;\n#endif');
    if (name === 'paper') { // leaf upon leaf in the block of pages
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <project_vertex>', '#include <project_vertex>\nvAt = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
      f = f.replace('#include <common>', '#include <common>\nvarying vec3 vAt; float leaf( float n ) { return fract( sin( n * 78.233 ) * 43758.5453 ); } float leaves( float y ) { float i = floor( y ); return mix( leaf( i ), leaf( i + 1.0 ), smoothstep( 0.2, 0.8, y - i ) ); }')
        .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        if ( distance( diffuseColor.rgb, vec3( 0.863, 0.791, 0.624 ) ) < 0.05 ) { float y = vAt.y + 0.05 * sin( vAt.x * 0.6 ) * sin( vAt.z * 0.5 + 1.0 ), far = fwidth( vAt.y );
          diffuseColor.rgb *= mix( 0.80, 0.62 + 0.45 * leaves( y * 17.0 ), smoothstep( 0.05, 0.015, far ) ) * ( 0.86 + 0.22 * leaves( y * 4.0 ) ); }`);
    }
    if (name === 'curtain') f = f.replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse += diffuseColor.rgb * vec3( 0.62, 0.70, 0.82 ) * ( 0.55 + 0.45 * abs( ( vec4( normal, 0.0 ) * viewMatrix ).z ) );');
    sh.fragmentShader = f;
  });
}

export async function loadRoom(renderer, scene, { phone = false, base = './assets/' } = {}) {
  const pics = new THREE.TextureLoader(), got = (p) => fetch(base + p).then((r) => { if (!r.ok) throw new Error(`${p}: ${r.status}`); return r; });
  const [info, bin, light, env] = await Promise.all([got('room.json').then((r) => r.json()), got('room.bin').then((r) => r.arrayBuffer()), pics.loadAsync(base + (phone ? 'light-s.webp' : 'light.webp')), new HDRLoader().loadAsync(base + 'room.hdr')]);
  light.colorSpace = THREE.SRGBColorSpace; light.flipY = false; light.anisotropy = 4; light.channel = 1;
  env.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(env).texture; pm.dispose();
  const waits = [], have = {}, tex = (name, colour) => { if (have[name]) return have[name]; const t = (have[name] = new THREE.Texture()); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = phone ? 4 : 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; waits.push(pics.loadAsync(`${base}tex/${name}.webp`).then((p) => { t.image = p.image; t.needsUpdate = true; })); return t; };
  const room = new THREE.Group(); scene.add(room);
  for (const [name, s] of Object.entries(info.surfaces)) {
    const g = new THREE.BufferGeometry(), quant = (T, at, k, unit) => new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new T(bin, at, s.n * 4), 4), k, 0, unit);
    g.setAttribute('position', quant(Uint16Array, s.pos, 3, true)); g.setAttribute('normal', quant(Int16Array, s.nor, 3, true)); g.setAttribute('color', quant(Uint8Array, s.col, 3, true));
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(bin, s.uv, s.n * 2), 2)); g.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(bin, s.light, s.n * 2), 2, true)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(bin, s.ix, s.count), 1));
    const m = new THREE.Mesh(g, surface(name, info, tex, light, info.lightLevel)); m.position.fromArray(s.lo); m.scale.fromArray(s.size); m.name = name; m.receiveShadow = true; m.frustumCulled = false;
    // positions are packed into 0..1, so undo that squeeze for the normals as well
    const n = g.attributes.normal, a = n.data.array; for (let i = 0; i < s.n; i++) { const x = a[i * 4] * s.size[0], y = a[i * 4 + 1] * s.size[1], z = a[i * 4 + 2] * s.size[2], l = Math.hypot(x, y, z) || 1; a[i * 4] = (x / l) * 32767; a[i * 4 + 1] = (y / l) * 32767; a[i * 4 + 2] = (z / l) * 32767; }
    m.updateMatrix(); m.matrixAutoUpdate = false; room.add(m);
  }
  await Promise.all(waits);

  // what the sun sees of the room, taken once: things inside it as depths, the wall with the windows as a plain cut-out that can be blurred
  const size = phone ? 2048 : 4096, depth = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter;
  const target = new THREE.WebGLRenderTarget(size, size, { depthTexture: depth }), cam = new THREE.OrthographicCamera(-215, 215, 170, -170, 1, 620); cam.position.copy(SUN_WAY).multiplyScalar(310).add(new THREE.Vector3(0, 40, 0)); cam.lookAt(0, 40, 0); cam.updateMatrixWorld();
  const flat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide }), only = new THREE.Scene(); only.add(room); only.overrideMaterial = flat; renderer.clippingPlanes = [new THREE.Plane(new THREE.Vector3(0, 0, 1), -WINDOW_WALL)]; renderer.setRenderTarget(target); renderer.clear(); renderer.render(only, cam);
  const across = phone ? 1024 : 2048, win = new THREE.WebGLRenderTarget(across, across, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), old = renderer.getClearColor(new THREE.Color()), oldA = renderer.getClearAlpha();
  only.overrideMaterial = new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.DoubleSide, toneMapped: false }); renderer.clippingPlanes = [new THREE.Plane(new THREE.Vector3(0, 0, -1), WINDOW_WALL)]; renderer.setClearColor(0xffffff, 1); renderer.setRenderTarget(win); renderer.clear(); renderer.render(only, cam);
  renderer.setClearColor(old, oldA); renderer.clippingPlanes = []; renderer.setRenderTarget(null); scene.add(room);
  shared.tRoomSun.value = depth; shared.uRoomSoft.value = 1 / size; const toSun = new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), b = toSun.clone().invert().elements;
  shared.tRoomWin.value = win.texture; shared.uRoomWin.value.set(385 / across, 1 / across); shared.uRoomDeep.value.set(b[2], b[6], b[10], b[14] - WINDOW_WALL); // how far inside the wall a place is, told from where the sun sees it
  return { room, info, update: (camera) => shared.uRoomSun.value.multiplyMatrices(toSun, camera.matrixWorld) };
}
