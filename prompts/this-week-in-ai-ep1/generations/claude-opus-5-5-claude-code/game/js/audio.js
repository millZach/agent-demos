// audio.js — chiptune synth (pulse, triangle, noise like an old console). Pure JS sample generation:
// the same code renders live sound in the browser and the offline soundtrack for the video.
(function (G) {
  'use strict';
  const SR = 48000;
  const FRAME = SR / 60; // 800 samples per game frame
  const STEP = 6 * FRAME; // one 16th note at 150 BPM = 6 frames
  const mtof = n => 440 * Math.pow(2, (n - 69) / 12);
  const NOTE = { C: 0, 'C#': 1, D: 2, 'D#': 3, E: 4, F: 5, 'F#': 6, G: 7, 'G#': 8, A: 9, 'A#': 10, B: 11 };
  function nm(s) { const m = /^([A-G]#?)(-?\d)$/.exec(s); return 12 * (+m[2] + 1) + NOTE[m[1]]; }
  // "E5:2 G5:2 -:4" -> [[step, len, midi|null]]
  function seq(str, start) {
    let st = start || 0; const out = [];
    for (const tok of str.trim().split(/\s+/)) { const [n, l] = tok.split(':'); const len = +l; if (n !== '-') out.push([st, len, nm(n)]); st += len; }
    return out;
  }

  // ---------- oscillators (write/add into buf) ----------
  function polyblep(t, dt) {
    if (t < dt) { t /= dt; return t + t - t * t - 1; }
    if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; }
    return 0;
  }
  // pulse: f(t) Hz, duty, v(t) volume, t in seconds since start
  function pulse(buf, off, len, f, duty, v) {
    let ph = 0;
    for (let i = 0; i < len; i++) {
      const t = i / SR, fr = f(t), dt = fr / SR, vol = v(t);
      let y = ph < duty ? 1 : -1;
      y += polyblep(ph, dt);
      y -= polyblep((ph - duty + 1) % 1, dt);
      const j = off + i; if (j >= 0 && j < buf.length) buf[j] += y * vol;
      ph += dt; if (ph >= 1) ph -= 1;
    }
  }
  // NES-style 32-step triangle
  function tri(buf, off, len, f, v) {
    let ph = 0;
    for (let i = 0; i < len; i++) {
      const t = i / SR, fr = f(t), vol = v(t);
      const step = Math.floor(ph * 32), lvl = step < 16 ? step : 31 - step;
      const j = off + i; if (j >= 0 && j < buf.length) buf[j] += (lvl / 7.5 - 1) * vol;
      ph += fr / SR; if (ph >= 1) ph -= 1;
    }
  }
  // 15-bit LFSR noise, clocked at rate(t) Hz; short mode gives metallic tone
  function noise(buf, off, len, rate, v, short, seed) {
    let reg = seed || 1, acc = 0, out = 1;
    for (let i = 0; i < len; i++) {
      const t = i / SR; acc += rate(t) / SR;
      while (acc >= 1) { acc -= 1; const fb = (reg & 1) ^ ((reg >> (short ? 6 : 1)) & 1); reg = (reg >> 1) | (fb << 14); out = (reg & 1) ? 1 : -1; }
      const j = off + i; if (j >= 0 && j < buf.length) buf[j] += out * v(t);
    }
  }
  const env = (a, d, s, r, len) => t => { // simple ADSR in seconds; len = gate time
    if (t < a) return t / a;
    if (t < a + d) return 1 - (1 - s) * (t - a) / d;
    if (t < len) return s;
    return Math.max(0, s * (1 - (t - len) / r));
  };
  const dec = (k) => t => Math.exp(-t * k);
  const K = (x) => () => x;

  // ---------- music ----------
  const RUN = {
    bars: 8,
    lead: seq('E5:2 G5:2 B5:3 A5:1 G5:2 F#5:2 E5:2 D5:2  E5:2 G5:2 C6:3 B5:1 G5:2 E5:2 C5:4  D5:2 F#5:2 A5:3 G5:1 F#5:2 A5:2 D6:4  B5:4 A5:2 G5:2 F#5:4 D#5:4 ' +
      'B5:2 A5:2 G5:2 E5:2 B5:3 A5:1 G5:4  C6:2 B5:2 G5:2 E5:2 C6:3 D6:1 E6:4  D6:2 C6:2 A5:2 F#5:2 D6:3 E6:1 F#6:4  D#6:4 B5:4 F#5:4 -:4'),
    bass: seq(('E2:2 E2:2 B2:2 E2:2 E3:2 E2:2 B2:2 D3:2  C2:2 C2:2 G2:2 C2:2 C3:2 C2:2 G2:2 B2:2  D2:2 D2:2 A2:2 D2:2 D3:2 D2:2 A2:2 C3:2  B1:2 B1:2 F#2:2 B1:2 B2:2 B1:2 A2:2 D#3:2 ').repeat(2)),
    arp: [['E4', 'G4', 'B4', 'G4'], ['C4', 'E4', 'G4', 'E4'], ['D4', 'F#4', 'A4', 'F#4'], ['B3', 'D#4', 'F#4', 'D#4']],
    kick: [0, 8, 10], snare: [4, 12], hat: [0, 2, 4, 6, 8, 10, 12, 14], fill: true, duty: 0.25,
  };
  const BOSS = {
    bars: 4,
    lead: seq('E5:3 E5:3 F5:2 E5:3 D5:3 B4:2  F5:3 F5:3 G5:2 A5:3 G5:3 F5:2  E5:3 E5:3 F5:2 G5:3 B5:3 C6:2  B5:6 A5:2 G5:4 F#5:4'),
    bass: (() => { const roots = ['E2', 'F2', 'E2', 'G2']; let s = ''; roots.forEach((r, b) => { for (let k = 0; k < 4; k++) { const rr = (b === 3 && k >= 2) ? 'F#2' : r; const o = rr.replace('2', '3'); s += `${rr}:1 ${rr}:1 ${o}:1 ${rr}:1 `; } }); return seq(s); })(),
    arp: [['E4', 'G4', 'B4', 'E5'], ['F4', 'A4', 'C5', 'F5'], ['E4', 'G4', 'B4', 'E5'], ['G4', 'B4', 'D5', 'F#4']],
    kick: [0, 3, 6, 8, 11, 14], snare: [4, 12], hat: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], fill: false, duty: 0.5,
  };
  function kick(buf, off) {
    tri(buf, off, Math.floor(SR * 0.13), t => 150 * Math.exp(-t * 28) + 42, t => 0.55 * Math.exp(-t * 18));
    noise(buf, off, Math.floor(SR * 0.012), K(30000), t => 0.18 * (1 - t / 0.012), false, 3);
  }
  function snare(buf, off, v) {
    noise(buf, off, Math.floor(SR * 0.16), K(14000), t => (v || 0.26) * Math.exp(-t * 22), false, 7);
    tri(buf, off, Math.floor(SR * 0.06), t => 190 - t * 600, t => 0.2 * Math.exp(-t * 40));
  }
  function hat(buf, off, open) {
    noise(buf, off, Math.floor(SR * (open ? 0.12 : 0.03)), K(42000), t => (open ? 0.07 : 0.06) * Math.exp(-t * (open ? 25 : 120)), true, 5);
  }
  function renderSong(song) {
    const steps = song.bars * 16, len = steps * STEP, buf = new Float32Array(len);
    for (const [st, l, n] of song.lead) {
      const gate = l * STEP / SR - 0.02;
      pulse(buf, st * STEP, Math.floor(l * STEP + SR * 0.03), t => mtof(n) * (1 + (t > 0.12 ? 0.006 * Math.sin(t * 34) : 0)), song.duty, t => 0.15 * env(0.002, 0.09, 0.62, 0.025, gate)(t));
    }
    for (const [st, l, n] of song.bass) {
      const gate = l * STEP / SR - 0.012;
      tri(buf, st * STEP, Math.floor(l * STEP), K(mtof(n)), t => (t < gate ? 0.3 : 0));
    }
    for (let bar = 0; bar < song.bars; bar++) {
      const ch = song.arp[bar % song.arp.length];
      for (let k = 0; k < 16; k++) {
        const st = bar * 16 + k, n = nm(ch[k % 4]);
        pulse(buf, st * STEP, Math.floor(STEP * 0.9), K(mtof(n)), 0.125, t => 0.05 * Math.exp(-t * 14));
      }
      const last = bar === song.bars - 1;
      for (const k of song.kick) kick(buf, (bar * 16 + k) * STEP);
      for (const k of song.snare) snare(buf, (bar * 16 + k) * STEP);
      for (const k of song.hat) hat(buf, (bar * 16 + k) * STEP, k === 14 && song.fill);
      if (last && song.fill) for (const k of [13, 14, 15]) snare(buf, (bar * 16 + k) * STEP, 0.18);
    }
    return buf;
  }

  // ---------- sound effects ----------
  const SFX = {
    shoot: (b) => { pulse(b, 0, SR * 0.05 | 0, t => 1500 - t * 16000, 0.5, t => 0.07 * (1 - t / 0.05)); },
    jump: (b) => { pulse(b, 0, SR * 0.11 | 0, t => 260 + t * 5000, 0.25, t => 0.1 * (1 - t / 0.11)); },
    land: (b) => { noise(b, 0, SR * 0.07 | 0, K(3000), t => 0.14 * Math.exp(-t * 50), false, 9); },
    hit: (b) => { noise(b, 0, SR * 0.04 | 0, K(24000), t => 0.1 * Math.exp(-t * 80), true, 11); },
    hurt: (b) => { pulse(b, 0, SR * 0.25 | 0, t => 600 - t * 1800, 0.5, t => 0.16 * (1 - t / 0.25)); },
    split: (b) => { // "cha-ching": price doubles
      pulse(b, 0, SR * 0.07 | 0, K(mtof(nm('B5'))), 0.25, t => 0.16); pulse(b, SR * 0.07 | 0, SR * 0.22 | 0, K(mtof(nm('E6'))), 0.25, t => 0.16 * Math.exp(-t * 9));
      pulse(b, SR * 0.07 | 0, SR * 0.22 | 0, K(mtof(nm('B6'))), 0.125, t => 0.07 * Math.exp(-t * 9));
      noise(b, 0, SR * 0.1 | 0, K(20000), t => 0.12 * Math.exp(-t * 30), true, 13);
    },
    boom: (b) => { noise(b, 0, SR * 0.4 | 0, t => 9000 - t * 18000, t => 0.32 * Math.exp(-t * 9), false, 17); tri(b, 0, SR * 0.2 | 0, t => 120 - t * 300, t => 0.3 * Math.exp(-t * 14)); },
    gpuThrow: (b) => { noise(b, 0, SR * 0.22 | 0, t => 4000 + t * 40000, t => 0.1 * Math.sin(Math.PI * t / 0.22), false, 19); pulse(b, 0, SR * 0.12 | 0, t => 200 + t * 1500, 0.125, t => 0.06 * (1 - t / 0.12)); },
    gpuBounce: (b) => { tri(b, 0, SR * 0.1 | 0, t => 110 - t * 400, t => 0.38 * Math.exp(-t * 30)); noise(b, 0, SR * 0.03 | 0, K(16000), t => 0.12 * (1 - t / 0.03), true, 23); },
    shatter: (b) => {
      noise(b, 0, SR * 0.35 | 0, K(30000), t => 0.24 * Math.exp(-t * 12), false, 29);
      const notes = ['E7', 'B6', 'G7', 'D7', 'A6', 'F#7'];
      notes.forEach((n, i) => pulse(b, (SR * 0.03 * i) | 0, SR * 0.08 | 0, K(mtof(nm(n))), 0.125, t => 0.06 * Math.exp(-t * 30)));
    },
    bighit: (b) => { noise(b, 0, SR * 0.3 | 0, K(8000), t => 0.34 * Math.exp(-t * 12), false, 31); tri(b, 0, SR * 0.3 | 0, t => 160 - t * 400, t => 0.4 * Math.exp(-t * 9)); },
    gate: (b) => { // metal shutter slam
      noise(b, 0, SR * 0.5 | 0, K(12000), t => 0.28 * Math.exp(-t * 9), true, 37);
      pulse(b, 0, SR * 0.5 | 0, K(mtof(nm('C3'))), 0.5, t => 0.1 * Math.exp(-t * 6)); pulse(b, 0, SR * 0.5 | 0, K(mtof(nm('F#3'))), 0.5, t => 0.08 * Math.exp(-t * 6));
      tri(b, 0, SR * 0.25 | 0, t => 90 - t * 120, t => 0.4 * Math.exp(-t * 12));
    },
    bossTitle: (b) => { // low brass stab + rising alarm
      for (const n of ['E3', 'A#3', 'E4']) pulse(b, SR * 0.12 | 0, SR * 0.8 | 0, K(mtof(nm(n))), 0.25, t => 0.07 * env(0.005, 0.2, 0.6, 0.3, 0.45)(t));
      tri(b, SR * 0.12 | 0, SR * 0.8 | 0, K(mtof(nm('E2'))), t => 0.3 * env(0.005, 0.2, 0.7, 0.3, 0.45)(t));
    },
    bossLand: (b) => { noise(b, 0, SR * 0.6 | 0, t => 5000 - t * 6000, t => 0.36 * Math.exp(-t * 7), false, 41); tri(b, 0, SR * 0.45 | 0, t => 80 - t * 80, t => 0.55 * Math.exp(-t * 7)); },
    barFill: (b) => { for (let i = 0; i < 14; i++) pulse(b, (i * FRAME * 2.8) | 0, (FRAME * 2) | 0, K(mtof(52 + i * 2)), 0.25, t => 0.07); },
    resign: (b) => { // soft alert as the bar flashes
      pulse(b, 0, SR * 0.14 | 0, K(mtof(nm('B5'))), 0.5, t => 0.09 * (1 - t / 0.14)); pulse(b, SR * 0.16 | 0, SR * 0.3 | 0, K(mtof(nm('E5'))), 0.5, t => 0.09 * Math.exp(-t * 6));
    },
    jacketLand: (b) => { noise(b, 0, SR * 0.22 | 0, K(1800), t => 0.3 * Math.exp(-t * 18), false, 43); tri(b, 0, SR * 0.12 | 0, t => 70 - t * 100, t => 0.3 * Math.exp(-t * 20)); },
    rename: (b) => { pulse(b, 0, SR * 0.06 | 0, K(mtof(nm('A5'))), 0.25, K(0.07)); pulse(b, SR * 0.07 | 0, SR * 0.06 | 0, K(mtof(nm('D6'))), 0.25, K(0.07)); },
    refill: (b) => { for (let i = 0; i < 16; i++) pulse(b, (SR * 0.25 + i * FRAME * 3.2) | 0, (FRAME * 2) | 0, K(mtof(57 + i * 1.5)), 0.125, t => 0.06); },
    sting: (b) => { // uneasy: minor seconds over a low drone, wobbling
      const L = SR * 3.2 | 0;
      tri(b, 0, L, K(mtof(nm('E2'))), t => 0.28 * env(0.3, 0.5, 0.8, 1.2, 2.0)(t));
      const pat = [['F4', 0], ['E4', 0.4], ['F4', 0.8], ['E4', 1.2], ['A#4', 1.6], ['A4', 2.1]];
      for (const [n, at] of pat) pulse(b, (at * SR) | 0, (0.55 * SR) | 0, t => mtof(nm(n)) * (1 + 0.012 * Math.sin(t * 30)), 0.125, t => 0.08 * env(0.02, 0.1, 0.7, 0.15, 0.38)(t));
      pulse(b, (0.8 * SR) | 0, (2.2 * SR) | 0, t => mtof(nm('B5')) * Math.pow(2, -t * 0.08), 0.5, t => 0.025 * env(0.4, 0.2, 0.8, 0.8, 1.4)(t));
    },
    tbc: (b) => { // slam + held unresolved chord that rings into the end card
      noise(b, 0, SR * 0.4 | 0, K(7000), t => 0.32 * Math.exp(-t * 10), false, 47);
      tri(b, 0, SR * 2.4 | 0, K(mtof(nm('E2'))), t => 0.36 * env(0.002, 0.3, 0.6, 0.6, 1.8)(t));
      for (const n of ['E4', 'G4', 'C5']) pulse(b, 0, SR * 2.4 | 0, t => mtof(nm(n)) * (1 + 0.004 * Math.sin(t * 28)), 0.25, t => 0.055 * env(0.002, 0.25, 0.55, 0.6, 1.8)(t));
    },
    ambience: (b) => { // near-silence after the music cut: faint low hum + air
      const L = SR * 3.2 | 0;
      tri(b, 0, L, K(55), t => 0.035 * env(0.25, 0.1, 1, 0.6, 2.6)(t));
      noise(b, 0, L, K(900), t => 0.012 * env(0.4, 0.1, 1, 0.6, 2.6)(t), false, 59);
    },
    wipe: (b) => { noise(b, 0, SR * 0.25 | 0, t => 2000 + t * 30000, t => 0.12 * Math.sin(Math.PI * t / 0.25), false, 53); },
    jingle: (b) => { // short end-card jingle that ends on a question
      const lead = seq('E5:2 G5:2 B5:2 E6:2 D6:2 B5:2 G5:2 A5:2 B5:12');
      for (const [st, l, n] of lead) pulse(b, st * STEP, (l * STEP + SR * 0.05) | 0, t => mtof(n) * (1 + (t > 0.2 ? 0.008 * Math.sin(t * 32) : 0)), 0.25, t => 0.14 * env(0.003, 0.08, 0.65, 0.2, l * STEP / SR - 0.02)(t));
      for (const [st, l, n] of seq('E3:4 C3:4 B2:16')) tri(b, st * STEP, (l * STEP) | 0, K(mtof(n)), t => 0.3 * (t < l * STEP / SR - 0.02 ? 1 : 0));
      for (const [st, l, n] of seq('D#5:16', 16)) pulse(b, st * STEP, (l * STEP) | 0, K(mtof(n)), 0.125, t => 0.05 * Math.exp(-t * 1.5));
      for (const [st, l, n] of seq('F#4:16', 16)) pulse(b, st * STEP, (l * STEP) | 0, K(mtof(n)), 0.125, t => 0.05 * Math.exp(-t * 1.5));
      kick(b, 0); snare(b, 8 * STEP); kick(b, 16 * STEP);
    },
  };
  const SFX_LEN = { ambience: 3.2, sting: 3.3, tbc: 2.5, jingle: 3.0, bossTitle: 1.0, gate: 0.6, bossLand: 0.7, barFill: 0.75, refill: 1.2, resign: 0.5, boom: 0.45, shatter: 0.4, bighit: 0.35 };
  function renderSfx(name) {
    const len = Math.floor(SR * (SFX_LEN[name] || 0.3)), b = new Float32Array(len);
    SFX[name](b);
    return b;
  }
  const GAIN = { shoot: 0.6, hit: 0.8 };

  // mix a whole soundtrack from the event log: events [{f, n, song}], total frames
  function mixTrack(events, frames) {
    const len = Math.ceil(frames * FRAME) + SR, out = new Float32Array(len);
    const songs = { run: renderSong(RUN), boss: renderSong(BOSS) }, cache = {};
    let cur = null, curStart = 0;
    const stopAt = (endF) => {
      if (!cur) return;
      const src = songs[cur], a = Math.round(curStart * FRAME), b = Math.round(endF * FRAME);
      for (let i = a; i < b && i < len; i++) out[i] += src[(i - a) % src.length];
      // 6 ms declick at the cut
      const fadeN = 288; for (let k = 0; k < fadeN; k++) { const i = b + k; if (i < len) out[i] += src[(i - a) % src.length] * (1 - k / fadeN); }
      cur = null;
    };
    for (const e of events) {
      if (e.n === 'music') { stopAt(e.f); cur = e.song; curStart = e.f; continue; }
      if (e.n === 'musicStop') { stopAt(e.f); continue; }
      if (!SFX[e.n]) continue;
      const b = cache[e.n] || (cache[e.n] = renderSfx(e.n)), g = GAIN[e.n] || 1, a = Math.round(e.f * FRAME);
      for (let i = 0; i < b.length && a + i < len; i++) out[a + i] += b[i] * g;
    }
    stopAt(frames);
    return out.subarray(0, Math.ceil(frames * FRAME));
  }

  G.Synth = { SR, FRAME, renderSong: (n) => renderSong(n === 'boss' ? BOSS : RUN), renderSfx, mixTrack, SFX_NAMES: Object.keys(SFX), GAIN };
})(typeof window !== 'undefined' ? window.G : global.G);
