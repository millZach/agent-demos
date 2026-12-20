// Does changing the look in the middle of play give the same picture as loading the page with it, and does it leave anything behind?
// usage: node tools/swap.mjs <base-url> [out-prefix]   (with a prefix it saves the swapped and the fresh picture of each look)
// The page's own loop is stopped. The park is swapped here by hand, the way a menu would do it: fx.dispose, post.dispose, old park out, new park in, buildPost, rig.cam, buildFx.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [base, prefix = ''] = process.argv.slice(2);
const W = 844, H = 390, DPR = 2, SPOTS = [[0.55, 0.21, 90, 0.5], [0.10, 0.22, 90, 0], [0.52, 0.34, 0, 0.5, 1]]; // x, z, heading, seconds rolling, jump after it
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR, hasTouch: true, isMobile: true });
await ctx.addInitScript(() => {
  // every object the graphics card holds, whoever made it
  const P = WebGL2RenderingContext.prototype, live = window.__live = {};
  for (const k of ['Texture', 'Framebuffer', 'Renderbuffer', 'Buffer', 'Program', 'VertexArray']) {
    const set = new Set(), make = P['create' + k], free = P['delete' + k];
    P['create' + k] = function () { const o = make.call(this); set.add(o); return o; };
    P['delete' + k] = function (o) { set.delete(o); return free.call(this, o); };
    live[k] = set;
  }
});
const logs = [];
async function open(v) {
  const page = await ctx.newPage();
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(v + ' ' + m.text().slice(0, 500)); });
  page.on('pageerror', (e) => logs.push(v + ' pageerror: ' + e.message));
  await page.goto(`${base}?variant=${v}`);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  await page.evaluate(async (v) => {
    const fb = window.__fb, { renderer, scene, camera, board, rider, skater, rig, hand, THREE } = fb;
    if (!fb) throw new Error(window.__error);
    renderer.setAnimationLoop(null);
    const at = (f) => import(new URL('src/' + f, location.href).href);
    const [{ buildPost }, { buildFx }, { loadPark }, { LOOKS }] = await Promise.all(['post.js', 'fx.js', 'park.js', 'looks.js'].map(at));
    const skin = hand.meshes.map((m) => m.material.userData.uniforms?.uTransStrength).find(Boolean);
    const G = window.__g = { v, world: fb.world, post: fb.post, fx: fb.fx, look: LOOKS[v], plain: LOOKS[v].glow === undefined ? skin.value : null };
    // the park keeps some of its textures to itself: note what it loads, so that it can be freed here
    const kept = [], note = (proto, name, get = (t) => t) => { const was = proto[name]; proto[name] = function (...a) { const r = was.apply(this, a); if (r?.then) return r.then((t) => { kept.push(get(t)); return t; }); kept.push(r); return r; }; };
    note(THREE.TextureLoader.prototype, 'loadAsync'); note(THREE.PMREMGenerator.prototype, 'fromEquirectangular');
    let seed = 1;
    const honest = Math.random; // the dust is scattered at random: the same scatter for every picture that is compared
    const fixed = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const focus = new THREE.Vector3();
    const draw = () => { focus.copy(board.root.position); focus.y += 0.025; focus.lerp(hand.wrist, 0.4); G.post.focusOn(focus); G.post.render(100); };
    const step = (dt) => {
      skater.update(dt); rider.update(dt);
      for (const e of skater.events.splice(0)) { if (e.type === 'land') rig.bump(e.impact); G.fx.on(e); }
      rig.update(dt); G.fx.update(dt); G.world.update(board, dt);
    };
    const clearInput = () => Object.assign(skater.input, { throttle: 0, steer: 0, lean: 0, crouch: 0, pop: false, flick: '' });
    G.picture = ([x, z, deg, secs, jump]) => {
      seed = 1; Math.random = fixed;
      for (const m of scene.userData.lens.air.children) { const s = m.geometry.attributes.aSeed; if (s) { for (let i = 0; i < s.array.length; i++) s.array[i] = fixed(); s.needsUpdate = true; } }
      draw();
      skater.respawn({ x, z, heading: deg * Math.PI / 180 }); clearInput(); skater.events.length = 0; rider.ready = false; rider.time = 0; rider.crouch = rider.landed = 0; rig.snap(); rig.time = 0; // the hand's small idle movements run on a clock of their own
      for (let i = 0; i < 360; i++) step(1 / 120);
      skater.input.throttle = 1; for (let i = 0; i < secs * 120; i++) step(1 / 120);
      if (jump) { skater.input.pop = true; skater.input.popPower = 0.8; for (let i = 0; i < 72; i++) step(1 / 120); }
      draw(); clearInput(); Math.random = honest;
      const gl = renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
      let s = ''; for (let i = 0; i < px.length; i += 32768) s += String.fromCharCode.apply(null, px.subarray(i, i + 32768));
      return btoa(s);
    };
    G.drop = () => { G.fx.dispose(); G.post.dispose(); };
    G.build = () => { G.post = buildPost(renderer, scene, camera, G.look.post); rig.cam = G.look.cam; rig.snap(); G.fx = buildFx({ scene, camera, renderer, world: G.world, board, skater, look: G.look }); };
    G.swap = async (to) => {
      G.drop();
      G.world.dispose(); kept.length = 0; // the park's own dispose, as main.js does it
      G.look = LOOKS[to]; G.v = to;
      G.world = (await loadPark(renderer, scene, G.look))();
      renderer.toneMappingExposure = G.look.exposure ?? 1; skin.value = G.look.glow ?? G.plain ?? skin.value;
      skater.terrain = G.world.terrain;
      G.build();
    };
    /** Everything these two could have changed on things that are not theirs. */
    G.state = () => {
      const o = { kids: scene.children.map((c) => c.type + ':' + c.name).join(), env: scene.environmentIntensity, back: scene.backgroundIntensity, fog: String(scene.fog), lens: 'lens' in scene.userData, camKids: camera.children.length, boardKids: board.root.children.length, handKids: hand.root.children.length, layers: camera.layers.mask, tone: renderer.toneMapping, exposure: renderer.toneMappingExposure, auto: renderer.autoClear, target: String(renderer.getRenderTarget()), alpha: renderer.getClearAlpha(), clear: renderer.getClearColor(new THREE.Color()).getHex(), shadows: renderer.shadowMap.type };
      const lights = [], glow = {};
      scene.traverse((q) => { if (q.isLight) lights.push([q.type, q.intensity, q.visible, q.castShadow]); if (q.material?.emissiveIntensity !== undefined) glow[q.material.name || q.name] = q.material.emissiveIntensity; });
      return JSON.stringify({ ...o, kids: o.kids.split(',').sort().join(), lights, glow: Object.fromEntries(Object.entries(glow).sort()) });
    };
    G.count = () => ({ ...Object.fromEntries(Object.entries(window.__live).map(([k, s]) => [k, s.size])), geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures, programs: renderer.info.programs.length });
  }, v);
  return page;
}
const shots = async (page) => { const out = []; for (const s of SPOTS) out.push(Buffer.from(await page.evaluate((s) => window.__g.picture(s), s), 'base64')); return out; };
const compare = (a, b) => a.map((x, i) => { const y = b[i]; let most = 0, sum = 0, off = 0; for (let j = 0; j < x.length; j++) { const d = Math.abs(x[j] - y[j]); if (d) { sum += d; if (d > most) most = d; if (d > 3) off++; } } return { most, mean: +(sum / x.length).toFixed(4), over3: +(off / x.length * 100).toFixed(3) + '%' }; });
const save = (buf, file) => execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W * DPR}x${H * DPR}`, '-i', '-', '-vf', 'vflip', '-q:v', '2', file], { input: buf });

const fresh = {}, again = {};
for (const v of 'ABC') { let p = await open(v); fresh[v] = await shots(p); await p.close(); p = await open(v); again[v] = await shots(p); await p.close(); console.log('fresh', v, 'against itself', JSON.stringify(compare(fresh[v], again[v]))); }
console.log('fresh A against fresh B (must be far apart)', JSON.stringify(compare(fresh.A, fresh.B)));

const page = await open('A');
await shots(page);
console.log('control: the same page photographed twice, nothing swapped', JSON.stringify(compare(await shots(page), fresh.A)));
for (const v of ['B', 'C', 'A']) {
  await page.evaluate((v) => window.__g.swap(v), v);
  const got = await shots(page);
  console.log('swapped to', v, 'against fresh', JSON.stringify(compare(got, fresh[v])));
  if (prefix) got.forEach((g, i) => { save(g, `${prefix}_${v}${i}_swapped.png`); save(fresh[v][i], `${prefix}_${v}${i}_fresh.png`); });
}
for (let r = 1; r <= 4; r++) for (const v of ['B', 'C', 'A']) {
  await page.evaluate((v) => window.__g.swap(v), v); await shots(page);
  console.log('round', r, v, JSON.stringify(await page.evaluate(() => window.__g.count())));
}
for (const v of ['A', 'B', 'C']) { // only the lens and the effects, the park left standing
  const p = await open(v); await shots(p);
  const r = await p.evaluate((s) => {
    const G = window.__g, seen = [];
    for (let i = 0; i < 5; i++) { G.drop(); seen.push([G.state(), JSON.stringify(G.count())]); G.build(); G.picture(s); seen.at(-1).push(JSON.stringify(G.count())); }
    return seen;
  }, SPOTS[0]);
  console.log('only lens and effects', v, 'what others own comes back the same each time:', r.every((x) => x[0] === r[0][0]), '\n  state', r[0][0], '\n  left after dispose', r.map((x) => x[1]).join('\n                     '), '\n  while in use', r.at(-1)[2]);
  console.log('  state of a park nobody has touched:', await p.evaluate(async () => { const G = window.__g; G.drop(); const s = G.state(); const { loadPark } = await import(new URL('src/park.js', location.href).href); const { scene, renderer } = window.__fb; G.world.dispose(); G.world = (await loadPark(renderer, scene, G.look))(); const t = G.state(); return s === t ? 'the same' : 'DIFFERENT ' + t; }));
  await p.close();
}
console.log('logs', JSON.stringify(logs));
await browser.close();
