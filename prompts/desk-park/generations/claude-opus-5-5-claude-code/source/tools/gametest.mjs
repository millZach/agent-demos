// Play the game with real touches and keys, phone held sideways. usage: node tools/gametest.mjs <base-url> <out-prefix> [script]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, prefix, script = 'basic'] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ': ' + r.url()); });
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const err = await page.evaluate(() => window.__error || null);
if (err) { console.log('INIT ERROR', err); await browser.close(); process.exit(1); }
const cdp = await ctx.newCDPSession(page);
const pts = new Map();
const send = (type) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: [...pts.values()] });
const down = async (id, x, y) => { pts.set(id, { x, y, id }); await send('touchStart'); };
// touchEnd names the finger being lifted; the others stay down
const up = async (id) => { const p = pts.get(id); pts.delete(id); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [p] }); };
const move = async (moves, ms, steps = 8) => {
  const from = {}; for (const id in moves) from[id] = { ...pts.get(+id) };
  for (let i = 1; i <= steps; i++) {
    for (const id in moves) { const p = pts.get(+id); p.x = from[id].x + (moves[id][0] - from[id].x) * i / steps; p.y = from[id].y + (moves[id][1] - from[id].y) * i / steps; }
    await send('touchMove'); await page.waitForTimeout(ms / steps);
  }
};
const stats = () => page.evaluate(() => { const k = window.__fb.skater, r = (v, n = 2) => +v.toFixed(n); return { x: r(k.pos.x), z: r(k.pos.z), y: r(k.pos.y * 1000, 0), head: r(k.heading * 180 / Math.PI, 0), v: r(k.speed), air: k.air, grind: !!k.rail, last: k.stats.last, lands: k.stats.lands, camYaw: r(window.__fb.rig.yaw * 180 / Math.PI, 0) }; });
const wait = (ms) => page.waitForTimeout(ms);
const shot = (n) => page.screenshot({ path: `${prefix}_${n}.png` });
const say = async (label) => console.log(label.padEnd(34), JSON.stringify(await stats()));
const flick = async (dx) => { await down(2, 640, 200); await move({ 2: [640, 270] }, 180); await move({ 2: [640 + dx, 180] }, 60, 5); };
const pace = async () => console.log('frame ms', JSON.stringify(await page.evaluate(() => new Promise((res) => { const ts = []; const f = (t) => { ts.push(t); if (ts.length < 150) requestAnimationFrame(f); else { const d = ts.slice(1).map((v, i) => v - ts[i]).sort((a, b) => a - b); res({ median: +d[d.length >> 1].toFixed(1), p95: +d[Math.floor(d.length * 0.95)].toFixed(1), worst: +d[d.length - 1].toFixed(1) }); } }; requestAnimationFrame(f); }))));

if (script === 'basic') {
  await say('start'); await shot('1_start');
  await down(1, 200, 250); await move({ 1: [275, 250] }, 150); await wait(900); await say('stick right');
  await move({ 1: [260, 190] }, 150); await wait(1200); await say('stick up-right (turn)'); await shot('2_turn');
  await move({ 1: [275, 250] }, 100); await wait(500);
  await flick(0); await wait(140); await say('pull down, flick up: in the air'); await shot('3_ollie'); await up(2); await wait(700); await say(' after landing');
  await flick(-70); await wait(150); await say('flick up-left: in the air'); await shot('4_kickflip'); await up(2); await wait(700); await say(' after landing');
  await move({ 1: [260, 310] }, 150); await wait(1500); await say('stick down-right (turn other way)');
  await move({ 1: [130, 250] }, 150); await wait(1500); await say('stick left (brake, then backward)');
  await up(1); await wait(1200); await say('thumb off (coasting)');
  await pace();
  console.log('Keyboard:');
  await page.keyboard.down('d'); await wait(600); await page.keyboard.down('w'); await wait(800); await say(' D then W'); await page.keyboard.up('w');
  await page.keyboard.down(' '); await wait(250); await page.keyboard.up(' '); await wait(150); await say(' Space: in the air'); await wait(600);
  await page.keyboard.press('f'); await wait(170); await say(' F: in the air'); await wait(700); await say(' after landing');
  await wait(6000); await say(' still holding D (should fall off, come back)'); await shot('5_after_fall');
  await page.keyboard.up('d');
}
if (script === 'park') {
  // every input here is a real touch: left thumb is the stick, right thumb pulls down and flicks up
  const pos = () => page.evaluate(() => { const k = window.__fb.skater; return { x: k.pos.x, z: k.pos.z, y: k.pos.y, h: k.heading, v: k.speed, air: k.air, grind: !!k.rail, last: k.stats.last, lands: k.stats.lands }; });
  const trail = []; const until = async (test, ms = 6000) => { const t0 = Date.now(); trail.length = 0; for (;;) { const p = await pos(); trail.push(`${((Date.now() - t0) / 1000).toFixed(2)} x=${(p.x * 1000).toFixed(0)} z=${(p.z * 1000).toFixed(0)} y=${(p.y * 1000).toFixed(0)} v=${p.v.toFixed(2)}${p.air ? ' air' : ''}${p.grind ? ' grind' : ''} ${p.last}`); if (test(p)) return p; if (Date.now() - t0 > ms) return null; await wait(8); } };
  const stick = async (throttle, steer) => { pts.get(1).x = 200 + 68 * throttle; pts.get(1).y = 250 - 68 * steer; await send('touchMove'); };
  // steer with the stick toward a heading chosen from where the board is, as a player would, until the test passes
  const drive = async (want, done, ms = 7000) => {
    const t0 = Date.now();
    for (;;) {
      const p = await pos();
      if (done(p)) return p;
      if (Date.now() - t0 > ms) return null;
      let e = want(p) - p.h;
      e = Math.atan2(Math.sin(e), Math.cos(e));
      await stick(1, Math.max(-1, Math.min(1, e * 3)));
      await wait(25);
    }
  };
  const DEG = Math.PI / 180;
  await say('start'); await shot('p1_start');
  console.log('--- main line: hold the stick right, one ollie at the laptop');
  await down(1, 200, 250); await move({ 1: [268, 250] }, 120);
  await until((p) => p.x < 0.68); await down(2, 640, 200); await move({ 2: [640, 262] }, 120);      // pull down early
  await until((p) => p.x < 0.505); await move({ 2: [640, 170] }, 50, 4); await up(2);               // flick up
  await until((p) => p.air, 800); await wait(90); await say('in the air at the laptop'); await shot('p2_ollie');
  await until((p) => !p.air && p.y > 0.014, 1500); await say('landed on the laptop'); await wait(250); await shot('p3_laptop');
  await until((p) => p.x < -0.12, 4000); await say('on the clipboard ramp'); await shot('p4_ramp');
  await until((p) => p.x < -0.33, 4000); await say('on the book'); await shot('p5_book');
  await until((p) => p.x < -0.70, 4000); await say('on the quarter pipe'); await shot('p6_pipe');
  await until((p) => p.x < -0.80 && !p.air, 3000); await wait(500); await say('on the deck, against the bookend'); await shot('p7_deck');
  await pace();
  console.log('--- stick left: back down the pipe, tail first');
  await stick(-1, 0); await until((p) => p.x > -0.66, 4000); await say('rolled back down'); await shot('p8_fakie');
  await up(1); await wait(600);
  console.log('--- reload, steer to the wedge and ride it onto the pencil');
  await page.reload(); await page.waitForFunction(() => window.__ready, null, { timeout: 60000 }); await wait(700);
  pts.clear(); await down(1, 200, 250); await move({ 1: [268, 250] }, 120);
  const lands0 = (await pos()).lands;
  // swing over to the rail's line (z = 0.315) and straighten up along it
  const g = await drive((p) => (90 + Math.max(-50, Math.min(50, (0.315 - p.z) * 600))) * DEG, (p) => p.grind, 6000);
  console.log(g ? 'grinding' : 'NO GRIND'); await wait(60); await say('on the pencil');
  await down(2, 640, 200); await move({ 2: [640, 262] }, 100); await move({ 2: [600, 170] }, 50, 4); await up(2);   // kickflip off the rail
  await until((p) => p.air, 800); await wait(110); await say('kickflip off the rail'); await shot('p10_flip_out');
  await until((p) => !p.air, 1500); await wait(200); await say('landed'); console.log('tricks landed since the rail line began:', (await pos()).lands - lands0);
  console.log('--- back out, turn toward the player and ride off the front of the desk');
  await stick(-1, 0); await wait(700);
  const f = await drive(() => 180 * DEG, (p) => p.last === 'fell off', 9000); console.log(f ? 'fell off and came back' : 'DID NOT FALL'); await wait(300); await say('after the fall'); await shot('p11_respawn');
  await up(1);
  await pace();
}
if (script === 'keys') {
  // desktop: hold D, tap Space at the laptop, then F in the air off the far side
  const pos = () => page.evaluate(() => { const k = window.__fb.skater; return { x: k.pos.x, y: k.pos.y, air: k.air, last: k.stats.last }; });
  const trail = []; const until = async (test, ms = 6000) => { const t0 = Date.now(); trail.length = 0; for (;;) { const p = await pos(); trail.push(`${((Date.now() - t0) / 1000).toFixed(2)} x=${(p.x * 1000).toFixed(0)} z=${(p.z * 1000).toFixed(0)} y=${(p.y * 1000).toFixed(0)} v=${p.v.toFixed(2)}${p.air ? ' air' : ''}${p.grind ? ' grind' : ''} ${p.last}`); if (test(p)) return p; if (Date.now() - t0 > ms) return null; await wait(8); } };
  await page.keyboard.down('d');
  await until((p) => p.x < 0.56); await page.keyboard.down(' '); await wait(90); await page.keyboard.up(' ');
  await until((p) => !p.air && p.y > 0.014, 2000); await say('D held, Space at the laptop');
  await until((p) => p.x < 0.14, 3000); await page.keyboard.down(' '); await wait(60); await page.keyboard.up(' '); await wait(80); await page.keyboard.press('f');
  await until((p) => p.air, 800); await until((p) => !p.air, 1500); await say('Space then F off the laptop');
  await page.keyboard.up('d'); await page.keyboard.down('a'); await wait(900); await say('A held (backward)'); await page.keyboard.up('a');
}
if (script === 'skatepark') {
  // variant A (camera across the desk): screen right is the main line. Every input is a real touch.
  const pos = () => page.evaluate(() => { const k = window.__fb.skater; return { x: k.pos.x, z: k.pos.z, y: k.pos.y, h: k.heading, v: k.speed, air: k.air, grind: !!k.rail, last: k.stats.last, lands: k.stats.lands }; });
  const trail = []; const until = async (test, ms = 6000) => { const t0 = Date.now(); trail.length = 0; for (;;) { const p = await pos(); trail.push(`${((Date.now() - t0) / 1000).toFixed(2)} x=${(p.x * 1000).toFixed(0)} z=${(p.z * 1000).toFixed(0)} y=${(p.y * 1000).toFixed(0)} v=${p.v.toFixed(2)}${p.air ? ' air' : ''}${p.grind ? ' grind' : ''} ${p.last}`); if (test(p)) return p; if (Date.now() - t0 > ms) return null; await wait(8); } };
  const stick = async (sx, sy) => { pts.get(1).x = 200 + 68 * sx; pts.get(1).y = 250 - 68 * sy; await send('touchMove'); };
  const ok = (label, v) => { console.log((v ? 'PASS ' : 'FAIL ') + label); if (!v) console.log(trail.filter((_, i) => i % Math.ceil(trail.length / 30) === 0).map((l) => '      ' + l).join('\n')); };
  await wait(600); await say('start'); await shot('s1_start');
  console.log('--- push the stick right and keep the right thumb held: no timing at all');
  await down(1, 200, 250); await stick(1, 0);
  await until((p) => p.x < 0.36); await down(2, 640, 220);
  const g = await until((p) => p.grind, 4000); ok('held thumb: popped onto the handrail by itself', !!g); await wait(60); await shot('s2_handrail');
  const l = await until((p) => !p.grind && !p.air && p.x < -0.17, 3000); ok('came off the rail and landed', !!l); await say('after the handrail');
  await up(2); await wait(150); ok('letting go after an automatic pop does not pop again', !(await pos()).air);
  const d = await until((p) => p.x < -0.80 && !p.air && p.y > 0.04, 5000); ok('over the pyramid and up the quarter pipe to its deck', !!d); await wait(300); await say('on the left deck'); await shot('s3_deck');
  await pace();
  console.log('--- stick left: back down, tail first; a quick tap is an ollie, a sideways swipe is a kickflip');
  await stick(-1, 0); await until((p) => p.x > -0.66 && !p.air, 4000); await say('rolled back down');
  await until((p) => p.x > -0.63, 3000); // on the open floor between the pipe and the pyramid (further on, an ollie lands on the handrail)
  await down(2, 640, 220); await wait(70); await up(2);
  const a1 = await until((p) => p.air, 600); ok('tap: ollie', !!a1); await wait(120); await shot('s4_ollie'); await until((p) => !p.air, 1500); await wait(250);
  await stick(0, 1); const z0 = (await pos()).z; await wait(900); const z1 = (await pos()).z; ok('stick up moves the board up the screen (away from the camera)', z1 > z0 + 0.05); await say('after stick up');
  await stick(1, 0); await wait(500);
  await down(2, 640, 220); await move({ 2: [596, 224] }, 60, 4); await up(2);
  const a2 = await until((p) => p.air, 600); await wait(110); await shot('s5_kickflip'); const l2 = await until((p) => !p.air && /^kickflip/i.test(p.last), 1500); ok('swipe: kickflip landed', !!a2 && !!l2); if (!a2 || !l2) await say('  kickflip did not land: took off ' + !!a2);
  console.log('--- into the side of the box with no thumb, then away again');
  await stick(0, -1); await wait(1800); await say('pushed toward the camera for 1.8 s');
  await stick(-1, 0); const p0 = await pos(), t0 = Date.now(); const off = await until((p) => Math.hypot(p.x - p0.x, p.z - p0.z) > 0.08, 2500); ok('not stuck: moves off when the stick changes' + (off ? ' (' + ((Date.now() - t0) / 1000).toFixed(1) + ' s to go 8 cm)' : ''), !!off && Date.now() - t0 < 1500);
  await up(1); await wait(400);
  await pace();
}
// where the checks put the board: the 4x park (desk, sill and table) or the first one
const BIG = await page.evaluate(() => window.__fb.skater.terrain.spawn.x > 0.7);
const AT = BIG ? { rolled: 0.78, rail: [0.84, 0.265, 90], open: [0.74, 0.30, 0], corner: [0.05, -0.41, 270], curb: [0.30, 0.455] } : { rolled: 0.5, rail: null, open: [0.52, 0.30, 0], corner: [-0.6, -0.06, 90], curb: [-0.12, 0.375] };
if (script === 'drive') {
  // variant C (camera behind the board): left thumb held rolls, sliding it sideways steers. Every input is a real touch.
  // The start and the handrail line are played from the real start; after that the board is put down in open floor for each check.
  const pos = () => page.evaluate(() => { const k = window.__fb.skater; return { x: k.pos.x, z: k.pos.z, y: k.pos.y, h: k.heading * 180 / Math.PI, v: k.speed, air: k.air, grind: !!k.rail, last: k.stats.last, lands: k.stats.lands }; });
  const trail = []; const until = async (test, ms = 6000) => { const t0 = Date.now(); trail.length = 0; for (;;) { const p = await pos(); trail.push(`${((Date.now() - t0) / 1000).toFixed(2)} x=${(p.x * 1000).toFixed(0)} z=${(p.z * 1000).toFixed(0)} y=${(p.y * 1000).toFixed(0)} v=${p.v.toFixed(2)}${p.air ? ' air' : ''}${p.grind ? ' grind' : ''} ${p.last}`); if (test(p)) return p; if (Date.now() - t0 > ms) return null; await wait(8); } };
  const put = (x, z, hd) => page.evaluate(({ x, z, hd }) => { const fb = window.__fb; fb.skater.respawn({ x, z, heading: hd * Math.PI / 180 }); fb.rig.snap(); }, { x, z, hd });
  const ok = (label, v) => { console.log((v ? 'PASS ' : 'FAIL ') + label); if (!v) console.log(trail.filter((_, i) => i % Math.ceil(trail.length / 30) === 0).map((l) => '      ' + l).join('\n')); };
  await wait(600); await say('start'); await shot('d1_start');
  await down(1, 200, 250); await wait(700);
  const a = await pos(); ok('thumb down: rolls forward', a.v > 0.1 && a.x < AT.rolled); await say('rolling');
  await down(2, 640, 220);
  if (AT.rail) { // the first ride of a new player: both thumbs down from the real start, no steering
    const f = await until((p) => p.x < -0.2 && !p.air && !p.grind, 6000); ok('both thumbs held from the start: rides the whole first piece' + (f ? ' (' + f.last + ', ' + f.lands + ' landings)' : ''), !!f); await shot('d1b_first'); await put(...AT.rail);
  }
  const g = await until((p) => p.grind, 4000); ok('held right thumb: popped onto the handrail by itself', !!g); await wait(60); await shot('d2_handrail');
  await until((p) => !p.grind && !p.air && p.x < -0.17, 3000); await up(2); await say('after the handrail'); await up(1);
  console.log('--- steering, on open floor');
  await put(...AT.open); await down(1, 200, 250); await wait(250);
  const h0 = (await pos()).h; await move({ 1: [262, 250] }, 60); await wait(300); const h1 = (await pos()).h; await shot('d3_turn'); const h1b = (await pos()).h; // it keeps turning while the picture is taken
  ok('slide right: the board turns right (' + Math.round(h1 - h0) + ' deg)', h1 - h0 < -15);
  await move({ 1: [138, 250] }, 60); await wait(400); const h2 = (await pos()).h; ok('slide left: turns left (' + Math.round(h2 - h1b) + ' deg)', h2 - h1b > 15);
  await move({ 1: [200, 250] }, 40);
  console.log('--- tricks');
  await put(...AT.open); await wait(250);
  await down(2, 640, 220); await wait(70); await up(2);
  const a1 = await until((p) => p.air, 600); await wait(110); await shot('d4_ollie'); const l1 = await until((p) => !p.air && p.last === 'Ollie', 1500); ok('tap: ollie landed', !!a1 && !!l1);
  await put(...AT.open); await wait(250);
  await down(2, 640, 220); await move({ 2: [596, 224] }, 60, 4); await up(2);
  const a2 = await until((p) => p.air, 600); const l2 = await until((p) => !p.air && /^kickflip/i.test(p.last), 1500); ok('swipe: kickflip landed', !!a2 && !!l2); if (!a2 || !l2) await say('  kickflip did not land: took off ' + !!a2);
  console.log('--- into the far corner, then steer');
  await put(...AT.corner); await wait(1600); const c0 = await pos(); await say('in the corner');
  await move({ 1: [262, 250] }, 60); await wait(1800); const c1 = await pos(); await say('after steering for 1.8 s'); await shot('d5_corner');
  ok('not stuck in a corner: steering backs it out and round', Math.hypot(c1.x - c0.x, c1.z - c0.z) > 0.05 || Math.abs(c1.h - c0.h) > 60);
  await up(1); await wait(300);
  await pace();
}
if (script === 'combo') {
  // one line with real touches: hop onto the curb, change the grind, keep the thumb down into a manual, swipe out of it, let it bank
  const game = () => page.evaluate(() => { const { skater: k, score: s, sound: a } = window.__fb, t = (c) => document.querySelector('#hud ' + c).textContent; return { x: +k.pos.x.toFixed(2), state: k.rail ? k.rail.style : k.manual ? 'manual' : k.air ? 'air' : 'ground', names: t('.names'), pts: t('.pts'), mult: t('.mult'), total: s.total, open: s.open, bank: t('.bank'), tip: document.getElementById('hint').textContent, audio: a.ctx ? a.ctx.state + (Object.keys((a.kit ?? a).loops ?? {}).length ? ' loaded' : '') : 'none' }; });
  const until = async (test, ms) => { const t0 = Date.now(); for (;;) { const g = await game(); if (test(g)) return g; if (Date.now() - t0 > ms) { console.log('      last', JSON.stringify(g)); return null; } await wait(8); } };
  const ok = (label, v) => console.log((v ? 'PASS ' : 'FAIL ') + label);
  await wait(700); await shot('c0_tip');
  await page.evaluate(([x, z]) => { const fb = window.__fb; fb.skater.respawn({ x, z, heading: Math.PI / 2 }); fb.rig.snap(); const k = fb.skater, was = k._event.bind(k), t0 = performance.now(); window.__seen = []; k._event = (type, d) => { window.__seen.push(`${((performance.now() - t0) / 1000).toFixed(2)}s ${type} ${d?.name ?? ''} x=${k.pos.x.toFixed(2)}`); was(type, d); }; }, AT.curb);
  await down(1, 200, 250); await down(2, 640, 220);
  ok('held thumb: grinds the curb', await until((g) => /fifty|board|five0|nose/.test(g.state), 2500)); await wait(200); // about as late as a player sees that it has landed; no picture in between, it takes too long
  await move({ 1: [262, 250] }, 20, 2); ok('stick sideways as it lands on the rail: boardslide', await until((g) => g.state === 'board', 700)); await wait(60); await shot('c2_boardslide');
  for (let i = 0; i < 40; i++) { const bal = await page.evaluate(() => __fb.skater.rail?.bal ?? null); if (bal === null) break; await move({ 1: [200 - Math.max(-1, Math.min(1, bal * 1.6)) * 60, 250] }, 16, 1); } // the thumb keeps it upright
  await move({ 1: [200, 250] }, 20, 1);
  ok('thumb still down off the end: manual', await until((g) => g.state === 'manual', 1500)); await wait(80); await shot('c3_manual');
  // the picture just taken can hold the browser up, and a swipe that arrives late is a slow drag to the game: wait for even frames first, and say how fast the swipe was (SWIPE_MS=600 shows what a slow one does)
  await page.evaluate(() => new Promise((done) => { let was = performance.now(), n = 0; const t0 = was, f = (now) => { n = now - was < 22 ? n + 1 : 0; was = now; n >= 4 || now - t0 > 600 ? done() : requestAnimationFrame(f); }; requestAnimationFrame(f); }));
  await page.evaluate(() => { window.__swipe = []; addEventListener('pointermove', (e) => { if (e.clientX > innerWidth / 2) __swipe.push([performance.now(), e.clientY]); }, { capture: true, passive: true }); });
  await up(2); await wait(30); await down(2, 640, 200); await move({ 2: [642, 262] }, Number(process.env.SWIPE_MS || 50), 4);
  const f = await until((g) => /Shove-it/.test(g.names), 1500), sw = await page.evaluate(() => __swipe), fast = sw.length > 1 ? (sw.at(-1)[1] - sw[0][1]) / (sw.at(-1)[0] - sw[0][0]) : 0; ok('swipe down: shove-it in the same combo', f); console.log(`      swipe at ${fast.toFixed(2)} pixels a ms, the game wants more than 0.2`); await shot('c4_combo'); if (f) console.log('      ' + f.names + ' | ' + f.pts + ' ' + f.mult);
  await up(2); await up(1);
  const b = await until((g) => !g.open && g.total > 0, 6000); ok('combo banked' + (b ? ': ' + b.bank + ', total ' + b.total : ''), b); await wait(150); await shot('c5_bank');
  console.log('      events: ' + (await page.evaluate(() => window.__seen)).join(' | '));
  const s = await game(); ok('sound is running (' + s.audio + ')', /running loaded/.test(s.audio));
  await wait(1500); await shot('c6_after'); await pace();
}
console.log('tip', await page.evaluate(() => { const h = document.getElementById('hint'); return h.classList.contains('gone') ? '(hidden)' : h.textContent; }));
console.log('LOGS', JSON.stringify(logs));
await browser.close();
