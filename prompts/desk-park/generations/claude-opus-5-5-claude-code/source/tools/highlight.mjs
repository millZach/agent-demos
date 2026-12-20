// A film of the game cut to one of its songs: scripted rides in the real game, filmed shot by shot with their own cameras, every cut on a beat. Shots are in highlight_shots.mjs.
// usage: node tools/highlight.mjs <url> <out-folder> sheet|film [shot,shot]      sheet: a contact sheet of every shot   film: every frame (frames/00000.jpg) and what is heard when (cues.json)
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import http from 'node:http';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, mode = 'sheet', only = ''] = process.argv.slice(2), film = mode === 'film', FPS = 60, SS = film ? Number(process.env.SS || 2) : 1;
mkdirSync(out + '/frames', { recursive: true });
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, '$1')), '..');
const { SHOTS, FROM, SONG } = await import(pathToFileURL(process.env.SHOTS || root + '/tools/highlight_shots.mjs'));
const beats = JSON.parse(readFileSync(root + '/tools/highlight_beats.json', 'utf8')), at = (b) => { const i = Math.min(beats.length - 2, FROM + Math.floor(b)); return beats[i] + (beats[i + 1] - beats[i]) * (b - Math.floor(b)) - beats[FROM]; };
let b0 = 0; const total = Math.round(SONG.secs * FPS);
const shots = SHOTS.map((s, i) => { const from = Math.round(at(b0) * FPS); b0 += s.beats; const to = i === SHOTS.length - 1 ? total : Math.round(at(b0) * FPS); return { ...s, first: from, frames: to - from, ride: { ...s.ride, play: s.ride.play?.toString() } }; });
console.log(b0 + ' beats, ' + (total / FPS).toFixed(2) + ' s: ' + shots.map((s) => `${s.name} ${(s.frames / FPS).toFixed(2)}`).join(', '));
const take = http.createServer((q, r) => { const parts = []; q.on('data', (d) => parts.push(d)).on('end', () => { writeFileSync(out + '/frames/' + path.basename(q.url), Buffer.concat(parts)); r.writeHead(200, { 'Access-Control-Allow-Origin': '*' }).end(); }); });
await new Promise((r) => take.listen(0, '127.0.0.1', r)); const post = 'http://127.0.0.1:' + take.address().port + '/';
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), logs = [], cues = [];
const want = shots.filter((s) => !only || only.split(',').some((n) => s.name.includes(n)));
for (const look of [...new Set(want.map((s) => s.look))]) {
  const p = await (await b.newContext({ viewport: { width: 960, height: 540 }, deviceScaleFactor: 1 })).newPage();
  p.on('pageerror', (e) => logs.push(look + ' pageerror ' + e.message)); p.on('console', (m) => { if (m.type() === 'error') logs.push(look + ' ' + m.text().slice(0, 200)); });
  await p.addInitScript(() => { let s = 7; Math.random = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; localStorage.setItem('fb.music', '0'); });
  await p.goto(`${url}?variant=${look}`); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
  const err = await p.evaluate(() => window.__error || null); if (err) { console.log('INIT ERROR', err); process.exit(1); }
  for (const shot of want.filter((s) => s.look === look)) {
    const t0 = Date.now(), r = await p.evaluate(async ({ shot, film, FPS, SS, post }) => {
      const fb = __fb, k = fb.skater, I = k.input, { Edit } = await import('./src/edit.js'), clamp = (x, a, b) => Math.min(b, Math.max(a, x)); fb.state.paused = true;
      if (shot.deck) await fb.wear(shot.deck);
      // --- the ride: the trick `do` at `at` seconds, the stick held by a steady hand. play() may do anything else.
      const R0 = shot.ride, [x, z, h] = R0.from, play = R0.play ? (0, eval)('(' + R0.play + ')') : null, place = () => k.respawn({ x, z, heading: h * Math.PI / 180 });
      Object.assign(I, { throttle: 0, steer: 0, lean: 0, crouch: 0, pop: false, flick: '' }); place(); for (let i = 0; i < 12; i++) fb.step(1 / 120);
      place(); k.speed = R0.v ?? 0.4; fb.rider.ready = false; fb.step(1 / 120); fb.tape.gap(); const rec = fb.tape, first = rec.n, begin = rec.time, mem = {}; let railT = 0;
      for (let i = 0; i < 120 * (R0.secs ?? 4); i++) {
        const t = i / 120, r = k.rail; railT = r ? railT + 1 / 120 : 0; Object.assign(I, { throttle: R0.throttle ?? 1, steer: 0, lean: R0.lean ?? 0, crouch: 0 });
        if (R0.hold !== undefined && t >= R0.hold && (R0.until === undefined || t < R0.until)) I.crouch = 1;
        if (R0.at !== undefined && t >= R0.at && t - 1 / 120 < R0.at) { I.pop = true; I.popPower = R0.power ?? (R0.do === 'tre' ? 1 : 0.8); }
        I.flick = R0.at !== undefined && R0.do && t >= R0.at && t < R0.at + 0.2 ? R0.do : '';
        if (r) I.steer = R0.slide && railT < 0.16 ? R0.slide : clamp(r.bal * 2.2 + r.balV * 0.5, -1, 1);
        play?.({ t, k, I, r, railT, mem, clamp }); fb.step(1 / 120);
      }
      // --- what was recorded, as a tape (replay.js)
      const keep = rec.rows.length / rec.wide, n = rec.n - first, rows = new Float32Array(n * rec.wide), times = new Float64Array(n);
      for (let i = 0; i < n; i++) { const f = ((first + i) % keep) * rec.wide; rows.set(rec.rows.subarray(f, f + rec.wide), i * rec.wide); times[i] = rec.times[(first + i) % keep] - rec.times[first % keep]; }
      const off = rec.times[first % keep], Tape = (window.__Tape ??= (() => { const q = rec.cut(rec.time - 1, { value: 0 }, null); return q.constructor; })());
      const tape = new Tape(rows, times, rec.wide, rec.events.filter((q) => q.t >= off).map(({ t, e }) => ({ t: t - off, e })), { value: 0 }, null);
      const did = tape.events.filter((q) => q.e.type !== 'knock').map((q) => q.t.toFixed(2) + ' ' + q.e.type + (q.e.name ? ':' + q.e.name : '')).join(', ');
      // --- time: the moment `on` (a kind of event, the nth) is at film beat `hit`; speed is a list of [seconds from it, speed]
      const A = shot.on ?? ['pop', 0], got = tape.events.filter((q) => q.e.type === A[0])[A[1] ?? 0]; if (!got) return { bad: 'no ' + A[0], did };
      const tA = got.t + (A[2] ?? 0), F = shot.hit * 60 / 172, sp = shot.speed ?? [[0, 1]], N = Math.ceil(tape.secs * 240) + 1;
      const v = Array.from({ length: N }, (_, i) => { const d = i / 240 - tA; let j = sp.findIndex((q) => q[0] > d); if (j === 0) return sp[0][1]; if (j < 0) return sp.at(-1)[1]; const [a, b] = [sp[j - 1], sp[j]], u = (d - a[0]) / (b[0] - a[0]), w = u * u * (3 - 2 * u); return a[1] * (b[1] / a[1]) ** w; });
      const filmT = new Float64Array(N); for (let i = 1; i < N; i++) filmT[i] = filmT[i - 1] + 2 / (v[i - 1] + v[i]) / 240;
      const iA = tA * 240, fA = filmT[Math.floor(iA)] + (filmT[Math.min(N - 1, Math.floor(iA) + 1)] - filmT[Math.floor(iA)]) * (iA % 1); for (let i = 0; i < N; i++) filmT[i] += F - fA;
      const len = shot.frames / FPS, warn = []; if (filmT[0] > 0) warn.push(`starts ${filmT[0].toFixed(2)} s too late`); if (filmT[N - 1] < len) warn.push(`ends ${(len - filmT[N - 1]).toFixed(2)} s too soon`);
      const tapeAt = (s) => { let lo = 0, hi = N - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (filmT[m] <= s) lo = m; else hi = m; } return (lo + clamp((s - filmT[lo]) / Math.max(1e-9, filmT[hi] - filmT[lo]), 0, 1)) / 240; };
      // --- the camera. follow: { az, dist, up, look, orbit, push, rise } in the board's directions, or at: [x, y, z] and to: [x, y, z] in the park. wide: metres across at the board
      const C = shot.cam, path = new Edit(tape, k.terrain, 16 / 9).path, P = (l, t) => { const f = clamp(t * 60, 0, l.length - 1), i = Math.floor(f), j = Math.min(l.length - 1, i + 1); return l[i] + (l[j] - l[i]) * (f - i); };
      const drift = (t, a) => Math.sin(t * 1.13 + a) * 0.5 + Math.sin(t * 2.37 + a * 2.3) * 0.32 + Math.sin(t * 5.9 + a * 3.7) * 0.18, to = fb.camera.position.clone(), tmp = to.clone(), seed = shot.first * 0.37, hand = C.hand ?? 1;
      const aim = (cam, t, s) => {
        const uu = clamp(s / len / (C.by ?? 1), 0, 1), u = C.ease ? uu * uu * (3 - 2 * uu) : uu, px = P(path.x, t), pz = P(path.z, t), pv = P(path.v, t), hop = P(path.hop, t), mix = (a, b) => a + ((b ?? a) - a) * u; let x, y, z;
        if (C.at) { const b = C.to ?? C.at; x = mix(C.at[0], b[0]); y = mix(C.at[1], b[1]); z = mix(C.at[2], b[2]); }
        else {
          const h = C.heading !== undefined ? C.heading * Math.PI / 180 : P(path.h, t), az = (C.az + (C.orbit ?? 0) * (u - 0.5)) * Math.PI / 180, d = C.dist * (1 - (C.push ?? 0) * u), c = Math.cos(az), q = Math.sin(az);
          x = px + (-Math.sin(h) * c - Math.cos(h) * q) * d; z = pz + (-Math.cos(h) * c + Math.sin(h) * q) * d; y = pv + C.up + hop * (C.rise ?? 0.3);
        }
        const g = k.terrain.height(x, z); if (g > -0.5) y = Math.max(y, g + (C.clear ?? 0.01));
        cam.position.set(x, y, z); const L = C.aside ?? [0, 0]; // aside: metres along and across the board that it looks past it
        const h = P(path.h, t); to.set(px - Math.sin(h) * L[0] - Math.cos(h) * L[1], pv + (C.look ?? 0.03) + hop * (C.eye ?? 0.75), pz - Math.cos(h) * L[0] + Math.sin(h) * L[1]);
        if (C.target) to.lerp(tmp.set(...C.target), mix(C.hold ?? 1, C.holdTo)); // looks at a place in the park instead, or partly
        const d = cam.position.distanceTo(to); cam.position.x += drift(s, 0.4 + seed) * 0.005 * d * hand; cam.position.y += drift(s * 1.2, 2.1 + seed) * 0.0035 * d * hand; cam.position.z += drift(s * 0.9, 4.4 + seed) * 0.005 * d * hand;
        cam.lookAt(to); cam.rotateX(drift(s * 1.1, 7.7 + seed) * 0.005 * hand); cam.rotateY(drift(s, 5.2 + seed) * 0.006 * hand); cam.rotateZ(drift(s * 0.8, 1.3 + seed) * 0.008 * hand + (C.roll ?? 0) * Math.PI / 180);
        cam.aspect = 16 / 9; cam.fov = C.fov ? mix(C.fov, C.fovTo) : clamp(2 * Math.atan(mix(C.wide, C.wideTo) / 2 / Math.max(0.08, (C.zoom ?? 1) * d + (1 - (C.zoom ?? 1)) * 0.3) / (16 / 9)) * 180 / Math.PI, 8, 88); cam.userData.open = 0; cam.updateProjectionMatrix(); return 0;
      };
      // --- filming: half a second unseen first, so that sparks and dust are already in the air
      const W = film ? 1920 : 960, H = film ? 1080 : 540, pre = 0.5, f = fb.film; fb.stage.size(W * SS, H * SS);
      f.on = true; f.tape = tape; f.edit = { secs: 1e9, tapeAt: (s) => tapeAt(s - pre), speedAt: (t) => v[clamp(Math.round(t * 240), 0, N - 1)], aim: (cam, t, s) => aim(cam, t, s - pre), filmAt: () => 0 };
      f.seek(0); const heard = [], c = document.createElement('canvas'), g = c.getContext('2d', { alpha: false }); g.imageSmoothingQuality = 'high';
      const keepCue = (s, e, slow) => { if (s >= -0.02) heard.push({ s: Math.max(0, s), slow, e: { type: e.type, key: e.key, kind: e.kind, power: e.power, impact: e.impact, flip: e.flip, grind: e.grind, y: e.y } }); };
      const roll = []; const S = 12; let picked; if (film) { c.width = W; c.height = H; } else { c.width = 4 * 480; c.height = 3 * 270; picked = Array.from({ length: S }, (_, i) => Math.round(i * (shot.frames - 1) / (S - 1))); }
      const jobs = [], send = async (i) => { const blob = await new Promise((r) => c.toBlob(r, 'image/jpeg', 0.97)); while (jobs.length > 5) await jobs.shift(); jobs.push(fetch(post + String(shot.first + i).padStart(5, '0') + '.jpg', { method: 'POST', body: blob, mode: 'no-cors' })); };
      for (let i = -Math.round(pre * FPS); i < shot.frames; i++) {
        f.step(1 / FPS, (e, slow) => keepCue(i / FPS, e, slow)); if (i < 0) continue;
        roll.push([k.speed, k.pos.y, k.air ? 1 : 0, k.manual ? 1 : 0, k.fallT > 0 ? 1 : 0, k.rail ? k.rail.style : '', k.rail ? k.rail.r.kind : '', k.rail ? k.rail.bal : 0, f.slow].map((q) => typeof q === 'number' ? +q.toFixed(3) : q));
        if (film) { fb.stage.draw((shot.first + i) / FPS); g.drawImage(fb.renderer.domElement, 0, 0, W, H); await send(i); }
        else { const n = picked.indexOf(i); if (n >= 0) { fb.stage.draw((shot.first + i) / FPS); g.drawImage(fb.renderer.domElement, (n % 4) * 480, Math.floor(n / 4) * 270, 480, 270); } }
      }
      await Promise.all(jobs); f.on = false; f.tape = null; fb.stage.size(null);
      return { did, warn, heard, roll, from: tapeAt(0).toFixed(2), till: tapeAt(len).toFixed(2), on: heard.filter((q) => ['trick', 'grind', 'pop'].includes(q.e.type)).map((q) => `${q.e.type} on ${(q.s * 172 / 60).toFixed(2)}`).join(', '), sheet: film ? null : c.toDataURL('image/jpeg', 0.9) };
    }, { shot, film, FPS, SS, post });
    if (r.bad) { console.log(`BAD ${shot.name}: ${r.bad} | ${r.did}`); continue; }
    if (r.sheet) writeFileSync(`${out}/${shot.name}.jpg`, Buffer.from(r.sheet.split(',')[1], 'base64'));
    cues.push({ name: shot.name, first: shot.first, frames: shot.frames, heard: r.heard, roll: r.roll });
    console.log(`${r.warn.length ? 'WARN' : 'ok  '} ${shot.name.padEnd(12)} ${look} tape ${r.from} to ${r.till} s, ${((Date.now() - t0) / 1000).toFixed(0)} s to make ${r.warn.join(', ')} | beats: ${r.on}${process.env.TELL ? ' | ' + r.did : ''}`);
  }
  await p.close();
}
if (film) writeFileSync(out + (only ? '/cues_part.json' : '/cues.json'), JSON.stringify({ fps: FPS, total, shots: cues }));
await b.close(); take.close(); console.log('LOGS', JSON.stringify([...new Set(logs)]));
