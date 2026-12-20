// How far back the camera stands: the same moments (start, rolling, on a rail, in the air) at several distances, one sheet per look.
// usage: node tools/backshot.mjs <url> <out-folder> [distances=1,1.2,1.35,1.5] [looks=A,B,C] [WxH=844x390]
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, dist = '1,1.2,1.35,1.5', looks = 'A,B,C', size = '844x390'] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const [w, h] = size.split('x').map(Number), q = url.includes('?') ? '&' : '?', D = dist.split(',');
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
for (const look of looks.split(',')) {
  await Promise.all(D.map(async (d) => {
    const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage(); p.on('pageerror', (e) => console.log(look, d, 'pageerror', e.message));
    await p.goto(`${url}${q}variant=${look}&back=${d}`); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
    for (const when of ['start', 'roll', 'rail', 'air']) {
      const at = await p.evaluate((when) => {
        const fb = __fb, k = fb.skater, I = k.input; fb.state.paused = true; k.steady = true;
        const run = (s, f) => { for (let t = 0; t < s && !f?.(); t += 1 / 120) fb.step(1 / 120); };
        if (when === 'start') run(0.3);
        if (when === 'roll') { I.throttle = 1; run(0.5); }
        if (when === 'air') { k.respawn(k.terrain.spawn); fb.rig.snap(); I.throttle = 1; run(0.5); Object.assign(I, { pop: true, popPower: 0.8 }); run(0.17); }
        if (when === 'rail') {
          const r = k.terrain.rails.map((r) => ({ r, len: Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]) })).sort((a, b) => b.len - a.len)[0], ux = (r.r.b[0] - r.r.a[0]) / r.len, uz = (r.r.b[1] - r.r.a[1]) / r.len;
          k.respawn({ x: r.r.a[0] + ux * 0.02, z: r.r.a[1] + uz * 0.02, heading: Math.atan2(-ux, -uz) }); k.pos.y = r.r.ya; k.speed = 0.4; Object.assign(I, { throttle: 1, steer: 0, lean: 0, crouch: 0 });
          k._lockRail(k._railNear(0.03, 0.7), I); fb.rig.snap(); run(0.5, () => !k.rail);
        }
        fb.draw(); const at = { x: +k.pos.x.toFixed(2), z: +k.pos.z.toFixed(2), rail: !!k.rail, air: k.air }; return at;
      }, when);
      await p.waitForTimeout(200); await p.screenshot({ path: `${out}/${look}_${when}_${d}.png` }); if (d === D[0]) console.log(look, when, JSON.stringify(at));
    }
    await p.close();
  }));
  const f = ['start', 'roll', 'rail', 'air'].flatMap((m) => D.map((d) => `${out}/${look}_${m}_${d}.png`)), n = D.length;
  execFileSync('ffmpeg', ['-v', 'error', '-y', ...f.flatMap((x) => ['-i', x]), '-filter_complex', [0, 1, 2, 3].map((r) => `${D.map((_, c) => `[${r * n + c}]`).join('')}hstack=${n}[r${r}]`).join(';') + ';[r0][r1][r2][r3]vstack=4,scale=2000:-2', `${out}/${look}.jpg`]);
}
await b.close(); console.log('wrote', out);
