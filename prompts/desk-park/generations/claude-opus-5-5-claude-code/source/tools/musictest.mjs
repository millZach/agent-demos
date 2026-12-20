// The music, driven with real taps: starts in the menu, opens up on Skate, dips on a bail, skips, switches off and stays off after a reload. Records what the page really plays and measures it.
// usage: node tools/musictest.mjs <url> [folder for pictures and recordings=work/shots/music]
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out = 'work/shots/music'] = process.argv.slice(2); mkdirSync(out, { recursive: true });
let bad = 0; const check = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await b.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true });
const p = await ctx.newPage(); p.setDefaultTimeout(8000); const logs = [], parts = [];
p.on('pageerror', (e) => logs.push(e.message)); p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(m.text()); });
p.on('response', (r) => { if (/\.mp3/.test(r.url()) && /music/.test(r.url())) parts.push(r.status()); });
const open = async () => { await p.goto(url); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }); await p.waitForFunction(() => window.__fb.music.song); };
const wait = (ms) => p.waitForTimeout(ms), now = () => p.evaluate(() => { const m = __fb.music; return { on: m.on, paused: m.el.paused, at: m.el.currentTime, title: m.song?.title, shown: document.querySelector('#menu .song span').textContent, card: document.querySelector('#hud .song').textContent, cardUp: +getComputedStyle(document.querySelector('#hud .song')).opacity, menu: __fb.menu.open }; });
/** Records the page's own sound for some seconds and says how loud it is: all of it, and above 3 kHz. */
async function rec(name, secs) {
  const data = await p.evaluate(async (secs) => {
    const s = __fb.sound, d = s.ctx.createMediaStreamDestination(); s.out.connect(d);
    const r = new MediaRecorder(d.stream, { audioBitsPerSecond: 256000 }), bits = []; r.ondataavailable = (e) => bits.push(e.data);
    await new Promise((done) => { r.onstop = done; r.start(); setTimeout(() => r.stop(), secs * 1000); }); s.out.disconnect(d);
    const a = new Uint8Array(await new Blob(bits).arrayBuffer()); let t = ''; for (let i = 0; i < a.length; i += 32768) t += String.fromCharCode(...a.subarray(i, i + 32768)); return btoa(t);
  }, secs);
  writeFileSync(`${out}/${name}.webm`, Buffer.from(data, 'base64'));
  const mean = (f) => +/mean_volume: (-?[\d.]+)/.exec(execFileSync('bash', ['-c', `ffmpeg -nostdin -hide_banner -i "${out}/${name}.webm" -af "${f}volumedetect" -f null - 2>&1`]).toString())?.[1];
  const r = { all: mean(''), high: mean('highpass=f=3000,highpass=f=3000,') }; console.log(`  ${name}: ${r.all} dB, above 3 kHz ${r.high} dB`); return r;
}
await open();
let s = await now(); check(s.paused && s.menu && s.shown === s.title, `before any touch: silent, the menu names the song (${s.shown})`);
await p.touchscreen.tap(412, 340); await wait(1800); // a tap on nothing
s = await now(); check(!s.paused && s.at > 0.5, `one tap starts it (${s.at.toFixed(1)} s in)`);
await p.screenshot({ path: `${out}/menu.png` });
const menu = await rec('menu', 5);
await p.tap('#menu .skip'); await wait(1500); let t = await now(); check(t.title !== s.title && !t.paused && t.at > 0.2 && t.shown === t.title, `skip: ${s.title} -> ${t.title}`);
const heard = new Set([s.title, t.title]); for (let i = 0; i < 3; i++) { await p.tap('#menu .skip'); await wait(350); heard.add((await now()).title); }
check(heard.size === 5, `five songs before any comes round again (${heard.size})`);
await wait(700); await p.tap('#menu .go'); await wait(900);
s = await now(); check(!s.menu && s.card === s.title && s.cardUp > 0.9, `Skate: the card says ${s.card}`); await p.screenshot({ path: `${out}/card.png` });
await wait(600); const play = await rec('play', 5); check(play.high - menu.high > 8, `opens up on Skate: ${(play.high - menu.high).toFixed(0)} dB more treble than behind the menu`);
await p.keyboard.down('w').catch(() => {}); await wait(700); const roll = await rec('rolling', 4); await p.keyboard.up('w');
await p.evaluate(() => __fb.music.react({ type: 'bail' })); const dip = await rec('bail', 0.6); check(play.high - dip.high > 8, `a bail knocks it back: ${(play.high - dip.high).toFixed(0)} dB less treble`);
await wait(1800); const back = await rec('after', 3); check(Math.abs(play.high - back.high) < 6, 'and it comes back');
await wait(1500); check((await now()).cardUp < 0.05, 'the card has gone again');
await p.tap('#hud .mute'); await wait(300); const mute = await rec('muted', 1.5); check(!(mute.all > -70), `the sound switch silences the music too (${mute.all} dB)`); await p.tap('#hud .mute');
await p.tap('#open-menu'); await wait(500); await p.tap('#menu .band'); await wait(300); s = await now(); check(s.paused && !s.on && s.shown === 'Music off', 'the note switches the music off'); await p.screenshot({ path: `${out}/off.png` });
await open(); await p.touchscreen.tap(412, 340); await wait(900); s = await now(); check(s.paused && !s.on, 'still off after a reload'); await p.tap('#menu .band'); await wait(1200); s = await now(); check(!s.paused && s.on, 'and on again');
await p.evaluate(() => { __fb.music.el.currentTime = __fb.music.el.duration - 0.6; }); t = s.title; await wait(2600); s = await now(); check(s.title !== t && !s.paused && s.at > 0.2, `the end of a song starts the next (${t} -> ${s.title})`);
for (const [name, w, h] of [['upright', 390, 844], ['desktop', 1440, 810]]) { await p.setViewportSize({ width: w, height: h }); await wait(700); await p.screenshot({ path: `${out}/${name}.png` }); }
check(parts.length && parts.every((c) => c === 206 || c === 200), `song requests answered ${[...new Set(parts)].join(', ')}`);
check(!logs.length, 'no messages in the console ' + logs.join(' | ').slice(0, 300));
await b.close(); console.log(bad ? `${bad} FAILED` : 'ALL PASS');
