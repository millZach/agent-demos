// Does the camera keep the board in sight? Random play in fixed steps at several distances: how often something in the park stands between the camera and the board,
// how often the camera is inside something, how often it had to rise, and how big the board is in the picture.
// usage: node tools/camcheck.mjs <url> [sim-seconds=150] [seeds=1,2,3] [distances=1,1.3] [looks=A,B,C]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, secs = 150, seeds = '1,2,3', dist = '1,1.3', looks = 'A,B,C'] = process.argv.slice(2), q = url.includes('?') ? '&' : '?';
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
for (const look of looks.split(',')) for (const d of dist.split(',')) {
  const all = await Promise.all(seeds.split(',').map(async (seed) => {
    const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage(); page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
    await page.goto(`${url}${q}variant=${look}&back=${d}`); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
    const o = await page.evaluate(({ secs, seed }) => {
      const fb = window.__fb, k = fb.skater, cam = fb.rig.camera, V = fb.THREE.Vector3; fb.state.paused = true;
      let a = seed >>> 0; const rnd = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      const r = { n: 0, hidden: 0, inside: 0, high: 0, out: 0, size: 0, spell: 0, longest: 0, at: '', round: 0, whip: 0 }, p = new V(), e = new V(); let t = 0, i = 0, last = null;
      k.respawn(k.terrain.spawn); fb.rig.snap();
      while (t < secs) {
        const len = 0.35 + rnd() * 1.3, hold = rnd() < 0.3, tap = rnd() < 0.2, steer = rnd() < 0.4 ? 0 : rnd() * 2 - 1, back = rnd() < 0.1, lean = rnd() < 0.5 ? 0 : rnd() * 2 - 1;
        for (let j = 0; j < len * 120 && t < secs; j++, i++) {
          Object.assign(k.input, { throttle: back ? -0.6 : 1, steer, lean: back ? -1 : lean, crouch: hold ? 1 : 0 }); if (j === Math.floor(len * 60) && tap) { k.input.pop = true; k.input.popPower = 0.6; }
          fb.step(1 / 120); t += 1 / 120; if (i % 4 || k.fallT > 0) continue;
          cam.updateMatrixWorld(true); k.board.root.updateMatrixWorld(true); r.n++;
          const c = cam.position; if (k.terrain.height(c.x, c.z) > c.y - 0.004) r.inside++;
          if (c.y - fb.rig.y > Math.abs(fb.rig.cam.oy) * (fb.rig.cam.back ?? 1) * 1.6) r.high++;
          if (Math.abs(fb.rig.swing ?? 0) > 0.2) r.round++; const dir = Math.atan2(c.x - k.pos.x, c.z - k.pos.z); if (last !== null) r.whip = Math.max(r.whip, Math.abs(Math.atan2(Math.sin(dir - last), Math.cos(dir - last))) * 30 * 57.3); last = dir;
          let seen = 0; const ends = [];
          for (const z of [-0.044, 0, 0.044]) {
            p.set(0, 0.016, z).applyMatrix4(k.board.root.matrixWorld); let clear = true;
            for (let u = 0.04; u < 0.97; u += 0.02) { e.copy(p).lerp(c, u); if (k.terrain.height(e.x, e.z) > e.y + 0.001) { clear = false; break; } }
            const s = e.copy(p).project(cam); ends.push([s.x * 422, s.y * 195]); if (clear) seen++; if (z === 0 && Math.max(Math.abs(s.x), Math.abs(s.y)) > 0.92) r.out++;
          }
          r.size += Math.hypot(ends[2][0] - ends[0][0], ends[2][1] - ends[0][1]);
          if (seen < 2) { r.hidden++; r.spell += 1 / 30; if (r.spell > r.longest) { r.longest = r.spell; r.at = `t=${t.toFixed(1)} x=${k.pos.x.toFixed(2)} z=${k.pos.z.toFixed(2)} y=${(k.pos.y * 1000).toFixed(0)} head=${(k.heading * 57.3 % 360).toFixed(0)}`; } } else r.spell = 0;
        }
      }
      return r;
    }, { secs: +secs, seed: +seed });
    await page.context().close(); return o;
  }));
  const n = all.reduce((s, o) => s + o.n, 0), pc = (f) => (100 * all.reduce((s, o) => s + o[f], 0) / n).toFixed(2) + '%', w = all.sort((p, q) => q.longest - p.longest)[0];
  console.log(`${look} back ${d}: board hidden ${pc('hidden')} (longest ${w.longest.toFixed(2)} s ${w.at}), camera inside something ${pc('inside')}, raised ${pc('high')}, board off the edge of the picture ${pc('out')}, swung round ${pc('round')}, fastest turn ${Math.max(...all.map((o) => o.whip)).toFixed(0)} deg/s, board about ${(all.reduce((s, o) => s + o.size, 0) / n).toFixed(0)} px long`);
}
await browser.close();
