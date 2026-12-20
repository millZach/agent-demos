// The desk park: the models, the paint and baked light of one look, and the height map the board rides on.
//
// The shape of the park is park_scene.glb and is the same in every look. A look is park_<L>.json plus the pictures it names
// (tex/park_<L>_*), all written by blender/park_paint.py, park_view.py and light_pack.py; only the look in use is loaded.
//
// Light on the park comes from three places:
//   the light map   the room, the sky, the bulbs, what bounces, with all their shadows. Baked.
//   the key         the sun, or the lamp over this end of the park. Worked out here for every pixel, so paint and metal shine in it;
//                   the shadows of everything that stands still come from a second picture, the key mask. Baked, so they are sharp for free.
//   the hand        its shadow is the only live one on the park: one small shadow map that follows the board.
// The hand and the board get the key from a real spot light (lamp) and everything else from the room picture (scene.environment).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { VOID } from './skate.js';

const BLOBS = 4; // round shapes that stand in for the hand when it keeps the room's light off the park
// Two real lights stand where the key is. The park's shader tells them apart by their cut-off distance, which is far too long to matter
const SHADE = 77; // has no light of its own: its shadow map holds the hand and board only, and shades the key on the park
const LAMP = 99; // lights the hand and board; the park leaves it out

/** What every park surface shares, on top of three's standard material. */
const SHARED_PARS = /* glsl */ `
varying vec3 vPark;
varying vec3 vParkNormal;
uniform vec4 uBlob[ ${BLOBS} ];
uniform float uRoom;
uniform float uLevel;
#ifdef PARK_KEY
	uniform sampler2D tKeySeen;
	uniform vec3 uKeyAt[ 2 ];
	uniform vec3 uKeyWay[ 2 ];
	uniform vec3 uKeyLight[ 2 ];
	uniform vec2 uKeyCone[ 2 ];
	uniform float uSplit; // left of this the first key lights the park, right of it the second
	uniform int uKeyLive; // the one the hand is in
#endif
`;

/** The key on the park in place of what the stand-in light would give. */
const KEY = /* glsl */ `
#ifdef PARK_KEY
	if ( spotLight.distance == ${SHADE}.0 ) {
		vec3 toKey = uKeyAt[ parkSide ] - vPark;
		float keyFar2 = dot( toKey, toKey );
		toKey /= sqrt( keyFar2 );
		float seen = smoothstep( uKeyCone[ parkSide ].x, uKeyCone[ parkSide ].y, - dot( toKey, uKeyWay[ parkSide ] ) ) * texture2D( tKeySeen, vLightMapUv ).r;
		directLight.direction = normalize( ( viewMatrix * vec4( toKey, 0.0 ) ).xyz );
		directLight.color = uKeyLight[ parkSide ] * ( seen / keyFar2 );
		directLight.visible = seen > 0.002;
	} else if ( spotLight.distance == ${LAMP}.0 ) {
		directLight.color = vec3( 0.0 );
		directLight.visible = false;
	}
#endif
`;

// parkSide is made outside: three writes its loop over the lights out in full, and a name can only be made once
const LIGHTS = `
#ifdef PARK_KEY
	int parkSide = vPark.x > uSplit ? 1 : 0;
#endif
` + THREE.ShaderChunk.lights_fragment_begin
  .replace('getSpotLightInfo( spotLight, geometryPosition, directLight );', (s) => s + KEY)
  .replace(/directLight\.color \*= \( directLight\.visible && receiveShadow \) \? getShadow\( spotShadowMap/, (s) => `
		#ifdef PARK_KEY
		if ( spotLight.distance != ${SHADE}.0 || parkSide == uKeyLive )
		#endif
		${s}`);

/** Baked light in place of the room's diffuse light; the room's reflections stay, but not where the bake says no light gets in. */
const BAKED = /* glsl */ `
	vec3 parkUp = normalize( vParkNormal );
	float handShade = 1.0;
	for ( int i = 0; i < ${BLOBS}; i ++ ) {
		vec3 to = uBlob[ i ].xyz - vPark;
		float far2 = max( dot( to, to ), uBlob[ i ].w );
		handShade *= 1.0 - 0.8 * smoothstep( - 0.25, 1.0, dot( parkUp, to ) / sqrt( far2 ) ) * uBlob[ i ].w / far2;
	}
	vec3 bakedLight = texture2D( lightMap, vLightMapUv ).rgb * lightMapIntensity;
	irradiance += bakedLight * ( uRoom * handShade );
	float open = clamp( dot( bakedLight, vec3( 0.2126, 0.7152, 0.0722 ) ) * RECIPROCAL_PI / uLevel, 0.0, 1.0 );
	radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * ( mix( open, 1.0, 0.12 ) * handShade );
`;

/** three's soft shadow takes 5 samples, which shows as a weave on plain paint. The park takes 11 of the same. */
const SHADOWS = THREE.ShaderChunk.shadowmap_pars_fragment.replace(/shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5, phi \)[\s\S]*?\) \* 0\.2;/,
  `shadow = 0.0;
				for ( int i = 0; i < 11; i ++ ) shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, 11, phi ) * radius, shadowCoord.z ) );
				shadow /= 11.0;`);

// roughness and metal of painted things are two channels of one picture: red and green
const ROUGH = 'float roughnessFactor = roughness * texture2D( roughnessMap, vRoughnessMapUv ).r;';
const METAL = 'float metalnessFactor = texture2D( roughnessMap, vRoughnessMapUv ).g;';

/**
 * kind: what the fragment shader adds.
 *   ramps  paint at the size of the atlas, with the roller stipple and dust that are too fine for it
 *   floor  a tile that repeats, laid on by where a point is in the park (the edges too), and one picture over all the tops of where
 *          they are worn, dusty and scratched
 *   set    paint at the size of the atlas, nothing more
 *   plain  nothing
 */
function dress(material, kind, uniforms, key) {
  if (key) material.defines = { ...material.defines, PARK_KEY: '' };
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPark;\nvarying vec3 vParkNormal;')
      .replace('#include <project_vertex>', '#include <project_vertex>\n\tvPark = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;\n\tvParkNormal = normalize( mat3( modelMatrix ) * normal );');
    let f = shader.fragmentShader.replace('#include <common>', `#include <common>\n${SHARED_PARS}`).replace('#include <lights_fragment_maps>', BAKED)
      .replace('#include <shadowmap_pars_fragment>', SHADOWS).replace('#include <lights_fragment_begin>', LIGHTS);
    if (kind === 'ramps' || kind === 'set') f = f.replace('#include <roughnessmap_fragment>', ROUGH).replace('#include <metalnessmap_fragment>', METAL);
    if (kind === 'ramps') {
      f = f.replace('#include <map_pars_fragment>', '#include <map_pars_fragment>\nuniform sampler2D tDetail;\nuniform vec3 uDetail;')
        .replace('#include <map_fragment>', `#include <map_fragment>
	vec3 fine = texture2D( tDetail, vMapUv * uDetail.xy ).rgb - 0.5;
	diffuseColor.rgb *= 1.0 + fine.b * 0.55;`)
        .replace('#include <normal_fragment_maps>', `vec3 mapN = vec3( texture2D( normalMap, vNormalMapUv ).xy * 2.0 - 1.0, 0.0 );
	mapN.z = sqrt( max( 0.0, 1.0 - dot( mapN.xy, mapN.xy ) ) );
	mapN.xy = mapN.xy * normalScale + fine.rg * uDetail.z * ( 1.0 - metalnessFactor );
	normal = normalize( tbn * mapN );`);
    } else if (kind === 'floor') {
      f = f.replace('#include <map_pars_fragment>', `#include <map_pars_fragment>
uniform sampler2D tWear;
uniform vec4 uWear; // where the wear picture starts, and how much of it a metre is
uniform vec2 uGap; // it leaves out the strip of air between desk and table: where that starts, how wide it is
uniform vec2 uTile; // tiles to a metre, and 1 if the boards run away from the window rather than along it
uniform vec3 uDust;
vec2 parkAt() {
	vec3 n = abs( vParkNormal );
	if ( uTile.y > 0.5 ) return ( n.y > 0.5 ? vPark.zx : n.x > 0.5 ? vPark.zy : vPark.yx ) * uTile.x;
	return ( n.y > 0.5 ? vPark.xz : n.z > 0.5 ? vPark.xy : vPark.yz ) * uTile.x;
}`)
        .replace('#include <map_fragment>', `vec2 parkUv = parkAt();
	vec2 dirt = vec2( 1.0, 0.0 );
	if ( vParkNormal.y > 0.5 ) dirt = texture2D( tWear, ( vec2( vPark.x > uGap.x + uGap.y * 0.5 ? vPark.x - uGap.y : min( vPark.x, uGap.x ), vPark.z ) - uWear.xy ) * uWear.zw ).rg;
	diffuseColor.rgb *= texture2D( map, parkUv ).rgb;
	diffuseColor.rgb = diffuseColor.rgb * dirt.r + uDust * dirt.g;
	vec3 fine = texture2D( normalMap, parkUv ).rgb;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp( roughness * fine.b + 0.35 * dirt.g + 0.25 * ( 1.0 - dirt.r ), 0.06, 1.0 );')
        .replace('#include <normal_fragment_maps>', `vec3 mapN = vec3( fine.rg * 2.0 - 1.0, 0.0 );
	mapN.z = sqrt( max( 0.0, 1.0 - dot( mapN.xy, mapN.xy ) ) );
	mapN.xy *= normalScale;
	normal = normalize( getTangentFrame( - vViewPosition, normal, parkUv ) * mapN );`);
    }
    shader.fragmentShader = f;
  };
  material.customProgramCacheKey = () => 'park-' + kind + (key ? '-key' : '');
  return material;
}

/** Where a point of the tops is in the light map. The two pictures of it are laid out for desk, sill and table apart. */
function lightAt(info, x, z) {
  const [a, b, c, d, e, f] = info.light[x > info.hop[0] ? 'table' : z < info.surfaces.desk[2] ? 'sill' : 'desk'];
  return [a * x + b * z + c, d * x + e * z + f];
}

/** Tape, stickers, painted words and lines lying flat on the tops: one mesh for all. */
function flatThings(art, info) {
  const pos = [], uv = [], uv1 = [], index = [];
  const corner = (x, y, z, u, v) => { pos.push(x, y, z); uv.push(u, v); uv1.push(...lightAt(info, x, z)); };
  // lines first, so everything else lies over them. Each is a strip along its points; the picture runs along the strip
  (art.lines ?? []).forEach((line, n) => {
    const P = line.pts, [u, v, w, h] = line.uv, closed = Math.hypot(P[0][0] - P.at(-1)[0], P[0][1] - P.at(-1)[1]) < 1e-6;
    const way = (i) => { const a = P[i], b = P[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [(b[0] - a[0]) / l, (b[1] - a[1]) / l, l]; };
    const metres = w / (line.run ?? 0.6);
    for (let i = 0, s = 0; i < P.length - 1; i++) {
      const [dx, dz, l] = way(i);
      const before = i > 0 ? way(i - 1) : closed ? way(P.length - 2) : [dx, dz], after = i < P.length - 2 ? way(i + 1) : closed ? way(0) : [dx, dz];
      const side = ([ex, ez]) => { const mx = -dz - ez, mz = dx + ex, k = line.w / Math.max(0.5, mx * -dz + mz * dx); return [mx * k / 2, mz * k / 2]; };
      const [ax, az] = side(before), [bx, bz] = side(after), y = line.y + 0.00012 + n * 4e-6;
      const steps = Math.max(1, Math.ceil(l / 0.3)), k0 = pos.length / 3;
      for (let q = 0; q <= steps; q++) {
        const t = q / steps, x = P[i][0] + dx * l * t, z = P[i][1] + dz * l * t, ox = ax + (bx - ax) * t, oz = az + (bz - az) * t;
        // back and forth over the picture, so it never jumps
        const run = ((s + l * t) * metres / w) % 2, along = run > 1 ? 2 - run : run;
        corner(x - ox, y, z - oz, u + along * w, v); corner(x + ox, y, z + oz, u + along * w, v + h);
        if (q) { const k = k0 + q * 2; index.push(k - 2, k, k - 1, k - 1, k, k + 1); }
      }
      s += l;
    }
  });
  (art.decals ?? []).forEach((d, i) => {
    const a = THREE.MathUtils.degToRad(d.turn), c = Math.cos(a), s = Math.sin(a), [u, v, w, h] = d.uv, k = pos.length / 3;
    for (const [px, pz] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      const lx = (px - 0.5) * d.w, lz = (pz - 0.5) * d.d;
      corner(d.x + lx * c + lz * s, d.y + 0.00017 + i * 4e-6, d.z - lx * s + lz * c, u + px * w, v + pz * h);
    }
    index.push(k, k + 2, k + 1, k, k + 3, k + 2);
  });
  const g = new THREE.BufferGeometry(), n = pos.length / 3;
  // whichever way a line was drawn, its face is the one that looks up
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [index[i] * 3, index[i + 1] * 3, index[i + 2] * 3];
    if ((pos[b + 2] - pos[a + 2]) * (pos[c] - pos[a]) - (pos[b] - pos[a]) * (pos[c + 2] - pos[a + 2]) < 0) [index[i + 1], index[i + 2]] = [index[i + 2], index[i + 1]];
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(Array.from({ length: n * 3 }, (_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('uv1', new THREE.Float32BufferAttribute(uv1, 2));
  g.setIndex(index);
  return g;
}

/** The inside of the room, without the part of the window wall that is a real model. The picture is hung on it from where it was taken. */
function roomBox(room) {
  const [x0, x1] = room.x, [y0, y1] = room.h, [z0, z1] = room.z, pos = [], index = [];
  const sheet = (...corners) => { const k = pos.length / 3; for (const c of corners) pos.push(...c); index.push(k, k + 1, k + 2, k, k + 2, k + 3); };
  sheet([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]);
  sheet([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]);
  sheet([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]);
  sheet([x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]);
  sheet([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(index);
  return g;
}

/** Makes a spot light's shadow map look at one ball (middle, radius) instead of at everything in the cone. casters(): called right before it is drawn. */
function aimShadow(light, ball, size, before, casters) {
  const shadow = light.shadow, cam = shadow.camera;
  shadow.mapSize.set(size, size);
  shadow.normalBias = 0.0003;
  shadow.updateMatrices = function () {
    casters();
    const d = Math.max(0.05, light.position.distanceTo(ball.center)), near = Math.max(0.05, d - before), far = d + ball.radius + 0.9;
    cam.position.copy(light.position);
    cam.up.set(0, 0, -1);
    cam.lookAt(ball.center);
    cam.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(ball.radius / d)); cam.aspect = 1; cam.near = near; cam.far = far;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    // bias counts in depth, which is worth a different length in every set-up: this is a third of a millimetre at the board
    shadow.bias = -0.00035 * near * far / ((far - near) * d * d);
    shadow.radius = ball.soft * size / (2 * ball.radius);
    shadow._updateMatrix(cam, shadow.matrix, shadow._frustum);
  };
}

/**
 * Fetches one look of the park and returns a function that puts it up. Putting up is done in one go, so the look before it can stay on
 * the screen until then. look: an entry of looks.js; look.park is the letter of its paint and light.
 */
export async function loadPark(renderer, scene, look = {}, base = './assets/') {
  const L = look.park ?? 'A';
  const json = (f) => fetch(base + f, { cache: 'no-cache' }).then((r) => r.json());
  const [info, art] = await Promise.all([json('park.json'), json(`park_${L}.json`)]);
  const aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()), loader = new THREE.TextureLoader(), held = [];
  // format: how many of the picture's channels are kept on the graphics card. flat: without smaller copies of itself
  const picture = async (name, { colour = false, tile = false, channel = 0, format = THREE.RGBAFormat, flat = false } = {}) => {
    const t = await loader.loadAsync(`${base}tex/${name}`);
    t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.flipY = false; // glTF convention: the origin is at the top left
    t.anisotropy = aniso; t.channel = channel; t.format = format;
    if (tile) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    if (flat) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; }
    held.push(t);
    return t;
  };
  const own = (part, o) => picture(`park_${L}_${part}.webp`, o);
  const two = { format: THREE.RGFormat }, tops = Object.keys(art.tops);
  const [gltf, heightBuf, hdr, far, light, seen, view, rampMap, rampOrm, rampN, detail, wear, glassMap, decalMap, setMap, setOrm, matMap, matNr, topMaps] = await Promise.all([
    new GLTFLoader().loadAsync(base + 'park_scene.glb'),
    fetch(base + info.height.file, { cache: 'no-cache' }).then((r) => r.arrayBuffer()),
    new HDRLoader().loadAsync(base + 'tex/' + art.env.file),
    picture(art.far.file, { colour: true, flat: true }),
    picture(art.light.file, { colour: true, channel: 1, flat: true }),
    art.mask ? picture(art.mask.file, { format: THREE.RedFormat, flat: true }) : null,
    picture(art.view.file, { colour: true, flat: true }),
    own('ramps', { colour: true }), own('ramps_orm', two), own('ramps_n', two), picture('park_detail.webp', { tile: true }),
    own('wear', two), own('glass', { tile: true }), own('decals', { colour: true }), own('set', { colour: true }), own('set_orm', two),
    art.mat ? own('mat', { colour: true, tile: true }) : null, art.mat ? own('mat_nr', { tile: true }) : null,
    Promise.all(tops.map((name) => Promise.all([own(name, { colour: true, tile: true }), own(name + '_nr', { tile: true })]))),
  ]);

  return () => {
    // the room: reflections, the light on the hand and board, and what is seen past the park
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = pmrem.fromEquirectangular(hdr);
    scene.environment = room.texture;
    pmrem.dispose(); hdr.dispose();
    scene.environmentIntensity = 1;
    far.flipY = true; far.wrapS = THREE.RepeatWrapping;
    scene.background = null; // the room is a box with a picture of it on its walls, so it comes closer when the board does
    scene.backgroundIntensity = 1;

    // --- the keys: one for the whole park, or one for the desk and sill and one for the table
    const K = art.keys[0].cd > 0 ? art.keys : [], lone = K.length === 1;
    const keys = [0, 1].map((i) => {
      const k = K[lone ? 0 : i] ?? art.keys[0];
      const at = new THREE.Vector3(...k.pos), to = new THREE.Vector3(...k.target);
      return { ...k, at, to, way: to.clone().sub(at).normalize(), light: new THREE.Color(k.color).multiplyScalar(k.cd) };
    });
    let live = 0; // the one the board is under

    // --- surfaces
    const blobs = Array.from({ length: BLOBS }, () => new THREE.Vector4(0, -9, 0, 1e-8));
    const V3 = (c) => new THREE.Vector3(c.r, c.g, c.b);
    const shared = {
      uBlob: { value: blobs }, uRoom: { value: 1 }, uLevel: { value: Math.max(1e-3, art.light.floor) },
      ...(K.length ? {
        tKeySeen: { value: seen }, uSplit: { value: info.hop[0] }, uKeyLive: { value: 0 },
        uKeyAt: { value: keys.map((k) => k.at) }, uKeyWay: { value: keys.map((k) => k.way) }, uKeyLight: { value: keys.map((k) => V3(k.light)) },
        uKeyCone: { value: keys.map((k) => new THREE.Vector2(Math.cos(k.angle), Math.cos(k.angle * (1 - k.penumbra)))) },
      } : {}),
    };
    const lit = (kind, o, uniforms = {}) => dress(new THREE.MeshStandardMaterial({ lightMap: light, lightMapIntensity: Math.PI * art.light.scale, metalness: 0, roughness: 1, ...o }), kind, { ...shared, ...uniforms }, K.length > 0);
    const W = info.wear;
    const floor = (name, map, nr, top) => lit('floor', { name, map, normalMap: nr, roughness: name === 'mat' ? 1.25 : 1 }, {
      tWear: { value: wear }, uWear: { value: new THREE.Vector4(W.x0, W.z0, W.perM[0], W.perM[1]) }, uGap: { value: new THREE.Vector2(W.gap, W.shift) },
      uTile: { value: new THREE.Vector2(1 / top.tile, top.along === 'z' ? 1 : 0) }, uDust: { value: new THREE.Color(top.dust) },
    });
    const glow = art.glow ?? {};
    const shine = (name, colour, power, o = {}) => new THREE.MeshStandardMaterial({ name, color: 0x0a0a0c, roughness: 0.25, emissive: colour, emissiveIntensity: power, ...o });
    const rain = art.glass.kind === 'rain';
    const glass = new THREE.MeshBasicMaterial({ name: 'glass', map: glassMap, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const outside = new THREE.MeshBasicMaterial({ name: 'view', map: view, side: THREE.DoubleSide });
    const uDim = { value: 1 };
    const walls = new THREE.MeshBasicMaterial({ name: 'room', side: THREE.DoubleSide });
    walls.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { tRoom: { value: far }, uEye: { value: new THREE.Vector3(...art.far.room.eye) } });
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPark;').replace('#include <project_vertex>', '#include <project_vertex>\n\tvPark = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPark;\nuniform sampler2D tRoom;\nuniform vec3 uEye;')
        .replace('#include <map_fragment>', 'diffuseColor.rgb *= textureLod( tRoom, equirectUv( normalize( vPark - uEye ) ), 0.0 ).rgb;');
    };
    walls.customProgramCacheKey = () => 'park-room';
    glass.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { tView: { value: view }, uDim, uPane: { value: new THREE.Vector3(1 / art.glass.tile, art.view.scale, rain ? 1 : 0) } });
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPark;').replace('#include <project_vertex>', '#include <project_vertex>\n\tvPark = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPark;\nuniform sampler2D tView;\nuniform vec3 uPane;\nuniform float uDim;').replace('#include <map_fragment>', `
	vec4 stuck = texture2D( map, vec2( vPark.x, - vPark.y ) * uPane.x );
	if ( uPane.z > 0.5 ) {
		// a drop is a small lens: it shows the street upside down, lights and all
		vec2 bend = stuck.rg * 2.0 - 1.0;
		vec2 at = vec2( vPark.x * 0.22 + 0.38, 0.62 ) + vec2( bend.x * 0.16, bend.y * 0.45 );
		diffuseColor.rgb = textureLod( tView, at, 0.0 ).rgb * ( uPane.y * uDim * ( 0.55 + 0.6 * stuck.b ) );
		diffuseColor.a = smoothstep( 0.3, 0.7, stuck.a );
	} else {
		diffuseColor.rgb = vec3( 1.0, 0.97, 0.92 ) * uDim;
		diffuseColor.a = stuck.a * 0.16;
	}`);
    };
    glass.customProgramCacheKey = () => 'park-glass';
    const materials = {
      ramps: lit('ramps', { name: 'ramps', map: rampMap, roughnessMap: rampOrm, metalness: 1, normalMap: rampN },
        { tDetail: { value: detail }, uDetail: { value: new THREE.Vector3(info.ramps[0] / 0.026, info.ramps[1] / 0.026, 0.55) } }),
      mat: art.mat ? floor('mat', matMap, matNr, art.mat) : null,
      scenery: lit('set', { name: 'set', map: setMap, roughnessMap: setOrm, metalness: 1 }),
      bulbs: shine('bulbs', glow.bulbColor ?? '#ffe2b0', glow.bulbs ?? 0, glow.bulbs > 1 ? {} : { color: 0xe9e2d0 }),
      lamp_bulb: shine('lamp_bulb', '#ffd9a8', glow.lamp ?? 0, glow.lamp ? {} : { color: 0xe9e6de }),
      glass, view: outside, walls,
    };
    tops.forEach((name, i) => { materials[name] = floor(name, ...topMaps[i], art.tops[name]); });
    const park = gltf.scene, parts = {}, still = [];
    park.updateMatrixWorld(true);
    park.traverse((o) => { if (o.isMesh) parts[o.name] = o; });
    for (const [name, o] of Object.entries(parts)) {
      o.material = materials[name] ?? materials.scenery;
      o.visible = !(name === 'mat' && !art.mat);
      o.receiveShadow = !['bulbs', 'lamp_bulb', 'glass', 'view'].includes(name);
      if (['ramps', 'scenery', ...tops].includes(name)) still.push(o);
      o.matrixAutoUpdate = false;
    }
    const casting = (on) => { for (const o of still) o.castShadow = on; };
    casting(true);
    if (parts.glass) parts.glass.renderOrder = 2;
    let flat = null;
    if (art.decals?.length || art.lines?.length) {
      const m = lit('plain', { name: 'decals', map: decalMap, transparent: true, depthWrite: false, roughness: 0.42, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
      flat = new THREE.Mesh(flatThings(art, info), m);
      flat.name = 'decals'; flat.receiveShadow = true; flat.renderOrder = -1; flat.matrixAutoUpdate = false;
      park.add(flat);
    }
    const box = new THREE.Mesh(roomBox(art.far.room), walls);
    box.name = 'room'; box.matrixAutoUpdate = false;
    park.add(box);
    scene.add(park);

    // --- the real lights. A look without a key (its light is on the camera) has the lamp all the same, switched off
    const ball = { center: new THREE.Vector3(), radius: 0.30, soft: keys[0].soft };
    const spot = (colour, cd, mark) => {
      const k = keys[0], s = new THREE.SpotLight(colour, cd, mark, k.angle, k.penumbra, 2);
      s.visible = s.castShadow = K.length > 0;
      scene.add(s, s.target);
      return s;
    };
    // the order matters: the maps are drawn one after the other, and the things that stand still are only left out of the first
    const shade = K.length ? spot(0x000000, 0, SHADE) : null;
    const lamp = spot(keys[0].color, keys[0].cd, LAMP);
    if (shade) aimShadow(shade, ball, 2048, 0.6, () => casting(false));
    aimShadow(lamp, ball, 2048, keys[0].lamp === null ? 2.6 : 0.6, () => casting(true));
    const heads = art.lampHeads;
    const lampHead = { position: [...heads.heads[0].pos], direction: [...heads.heads[0].dir], angle: heads.angle, on: heads.on };
    function under(i) { // puts both lights where this key is
      live = i;
      const k = keys[i];
      for (const s of shade ? [shade, lamp] : [lamp]) {
        s.position.copy(k.at); s.target.position.copy(k.to); s.angle = k.angle; s.penumbra = k.penumbra;
        s.updateMatrixWorld(); s.target.updateMatrixWorld();
      }
      lamp.color.set(k.color);
      ball.soft = k.soft;
      if (shared.uKeyLive) shared.uKeyLive.value = i;
      const h = heads.heads[k.lamp ?? 0] ?? heads.heads[0];
      lampHead.position.splice(0, 3, ...h.pos); lampHead.direction.splice(0, 3, ...h.dir);
    }
    under(0);
    if (shade) shade.matrixAutoUpdate = true;

    // --- the hand, as the park sees it: the fingers, the palm, the wrist and a length of arm, each a ball that hides part of the room
    const STAND_IN = [['middle2', 0.016], ['hand', 0.030], ['forearm', 0.034], ['forearm', 0.040]];
    let bones = null;
    const v = new THREE.Vector3(), w = new THREE.Vector3();
    function findHand() {
      const found = STAND_IN.map(([name]) => scene.getObjectByName(name));
      if (found.every(Boolean)) bones = found;
    }

    return {
      info, park, lamp, lampHead,
      /** The small lights on the strings that can be seen, for drawing them as discs. power is relative: 1 is the usual one. */
      bulbs: glow.bulbs > 1 ? (art.bulbs ?? []).map(([x, h, z], i) => ({ pos: [x, h, z], color: glow.bulbColor, power: 0.75 + 0.5 * Math.abs(Math.sin(i * 12.9898)) })) : [],
      terrain: terrainFrom(info, heightBuf),
      /** Takes the look down again and frees what it held. */
      dispose() {
        scene.remove(park);
        for (const s of [shade, lamp]) if (s) { scene.remove(s, s.target); s.dispose(); }
        park.traverse((o) => { if (o.isMesh) o.geometry.dispose(); });
        for (const m of new Set([...Object.values(materials), flat?.material])) m?.dispose();
        for (const t of held) t.dispose();
        room.dispose();
        if (scene.environment === room.texture) scene.environment = null;
      },
      update(board) {
        shared.uRoom.value = scene.environmentIntensity; // whoever dims the room dims the baked light with it
        uDim.value = scene.backgroundIntensity; // and whoever dims what is far away, the room's walls and the street
        outside.color.setScalar(art.view.scale * uDim.value);
        walls.color.setScalar(art.far.scale * uDim.value);
        if (!bones) findHand();
        const p = board?.root.position;
        if (p && K.length > 1) {
          // from one lamp to the other over the gap. Both are dim there, and the lamp's own light on the hand goes down and up again as it moves
          const [at, half] = info.hop, side = p.x > at ? 1 : 0;
          if (side !== live) under(side);
          const t = THREE.MathUtils.clamp(Math.abs(p.x - at) / half, 0, 1);
          lamp.intensity = keys[live].cd * (0.35 + 0.65 * t * t * (3 - 2 * t));
        }
        if (bones) {
          bones.forEach((b, i) => {
            v.setFromMatrixPosition(b.matrixWorld);
            if (i === 3) { w.setFromMatrixPosition(bones[1].matrixWorld); v.lerp(w, -0.9); } // further up the arm
            const r = STAND_IN[i][1];
            blobs[i].set(v.x, v.y, v.z, r * r);
          });
          ball.center.set(blobs[2].x, blobs[2].y, blobs[2].z); // the wrist
        }
        if (p) { if (bones) ball.center.lerp(p, 0.5); else ball.center.copy(p); }
      },
    };
  };
}

/** What the board rides on: the height lookup, the rails, the named gaps and where the camera may go. */
export function terrainFrom(info, heightBuf) {
  // height map: metres above the desk top at every cell, or VOID past the edge
  const H = info.height;
  const data = new Uint16Array(heightBuf);
  const at = (ix, iz) => {
    if (ix < 0 || iz < 0 || ix >= H.nx || iz >= H.nz) return VOID;
    const v = data[iz * H.nx + ix];
    return v === 65535 ? VOID : v * H.unit;
  };
  const zMin = info.bounds?.zMin ?? -9;
  const height = (x, z) => {
    if (z < zMin) return VOID; // behind the tape line: scenery, not park
    const fx = (x - H.x0) / H.cell, fz = (z - H.z0) / H.cell;
    const ix = Math.floor(fx), iz = Math.floor(fz);
    const a = at(ix, iz), b = at(ix + 1, iz), c = at(ix, iz + 1), d = at(ix + 1, iz + 1);
    if (a === VOID || b === VOID || c === VOID || d === VOID) return VOID;
    const tx = fx - ix, tz = fz - iz;
    return (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz;
  };
  return { height, rails: info.rails, gaps: info.gaps ?? [], spawn: info.spawn, camBox: info.camBox ?? { xMin: -1.6, xMax: 1.6, zMin: -0.3, zMax: 1.4 } };
}
