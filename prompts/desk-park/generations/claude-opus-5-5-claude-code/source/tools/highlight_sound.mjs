// What is heard in the highlight film: the game's own board sounds at the moments the shots have them (cues.json from highlight.mjs), and the song, mixed the way the game mixes a clip.
// usage: node tools/highlight_sound.mjs <url> <folder of cues.json>     writes mix.wav, and board.wav and song.wav by themselves. GAME=<n> louder or softer board sounds (1 is the game's own balance)
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, dir] = process.argv.slice(2), root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, '$1')), '..');
const { SONG, FROM } = await import(pathToFileURL(root + '/tools/highlight_shots.mjs')), from = JSON.parse(readFileSync(root + '/tools/highlight_beats.json', 'utf8'))[FROM], cues = JSON.parse(readFileSync(dir + '/cues.json', 'utf8'));
const b = await chromium.launch({ channel: 'msedge', headless: true }), p = await b.newPage(), logs = []; p.on('pageerror', (e) => logs.push(e.message));
await p.route('**/blank.html', (r) => r.fulfill({ contentType: 'text/html', body: '<!doctype html><title>mix</title>' })); await p.goto(url + 'blank.html');
for (const what of ['mix', 'board', 'song']) {
  const r = await p.evaluate(async ({ cues, SONG, from, what, GAME }) => {
    let seed = 11; Math.random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; // the same takes of every sound each time
    const { Kit, limiter } = await import('./src/sound.js'), { LEVEL } = await import('./src/music.js'), rate = 48000, ctx = new OfflineAudioContext(2, SONG.secs * rate, rate), out = ctx.createGain();
    out.connect(limiter(ctx)).connect(ctx.destination);
    const info = await (await fetch('./assets/sfx/sfx.json')).json(), bufs = {}; await Promise.all(Object.entries(info).map(async ([n, s]) => { bufs[n] = await Promise.all(s.files.map(async (f) => ctx.decodeAudioData(await (await fetch('./assets/sfx/' + f)).arrayBuffer()))); }));
    let n = 0;
    if (what !== 'song') {
      const g = ctx.createGain(); g.gain.value = GAME; g.connect(out); const kit = new Kit(ctx, g, { info, bufs });
      for (const shot of cues.shots) {
        const t0 = shot.first / cues.fps; for (const { s, slow, e } of shot.heard) { kit.on(e, Math.min(1, slow), t0 + s); n++; }
        shot.roll.forEach(([speed, y, air, manual, fall, style, kind, bal, slow], i) => { if (i % 2 === 0) kit.roll({ speed, pos: { y }, air, manual, fallT: fall, rail: style ? { style, bal, r: { kind } } : null }, Math.min(1, slow), t0 + i / cues.fps); });
      }
      const end = SONG.secs; g.gain.setValueAtTime(GAME, end - 0.35); g.gain.linearRampToValueAtTime(0, end);
    }
    if (what !== 'board') { const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = await ctx.decodeAudioData(await (await fetch('./assets/music/' + SONG.file)).arrayBuffer()); g.gain.setValueAtTime(0, 0); g.gain.linearRampToValueAtTime(LEVEL, 0.012); src.connect(g).connect(out); src.start(0, from - 0.004); }
    const a = await ctx.startRendering(), L = a.getChannelData(0), R = a.getChannelData(1), d = new Float32Array(a.length * 2); let peak = 0; for (let i = 0; i < a.length; i++) { d[2 * i] = L[i]; d[2 * i + 1] = R[i]; peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i])); }
    const bytes = new Uint8Array(d.buffer); let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return { data: btoa(s), n, peak };
  }, { cues, SONG, from, what, GAME: Number(process.env.GAME || 1) });
  const pcm = Buffer.from(r.data, 'base64'), h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(3, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(48000, 24); h.writeUInt32LE(48000 * 8, 28); h.writeUInt16LE(8, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
  writeFileSync(`${dir}/${what}.wav`, Buffer.concat([h, pcm])); console.log(what, r.n + ' hits', 'peak', r.peak.toFixed(3));
}
await b.close(); console.log('LOGS', JSON.stringify(logs));
