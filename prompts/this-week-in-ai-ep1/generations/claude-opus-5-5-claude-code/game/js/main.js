// main.js — browser runner: live play (keyboard + touch, Web Audio) and the frame-by-frame record API.
(function () {
  'use strict';
  const q = new URLSearchParams(location.search);
  const canvas = document.getElementById('c'), ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  const A = G.buildAssets();
  const TRACK = (G.TRACK || '').split('').map(c => c.charCodeAt(0) - 48);
  const PRE = G.SIMC.PRE;

  function fresh(mode) {
    const s = G.newGame({ mode });
    s.bossMax = G.BOSS_MAX || 160;
    for (let i = 0; i < PRE; i++) G.step(s, TRACK[i] || 0); // scripted leap-in (pre-roll)
    return s;
  }

  // ---------------- record mode ----------------
  if (q.has('record')) {
    let s = null, idx = 0;
    window.REC = {
      init() { s = fresh('video'); idx = PRE; G.render(ctx, s, A); return s.f; },
      // advance to the next n frames; returns PNG data URLs (frame 0 = the state right after the pre-roll)
      frames(n, first) {
        const out = [];
        for (let k = 0; k < n; k++) {
          if (!(first && k === 0)) G.step(s, TRACK[idx++] || 0);
          G.render(ctx, s, A);
          out.push(canvas.toDataURL('image/png'));
        }
        return out;
      },
      skipTo(f) { while (s.f < f) G.step(s, TRACK[idx++] || 0); G.render(ctx, s, A); return canvas.toDataURL('image/png'); },
      log() { return s.log; },
      state() { return { f: s.f, phase: s.phase, heroX: s.hero.x, hp: s.boss ? s.boss.hp : null }; },
    };
    window.READY = true;
    return;
  }

  // ---------------- live play ----------------
  document.getElementById('hint').style.display = 'block';
  function fit() {
    const k = Math.min(innerWidth / 360, innerHeight / 450);
    const kk = k >= 1 ? Math.floor(k) || k : k;
    canvas.style.width = Math.round(360 * kk) + 'px'; canvas.style.height = Math.round(450 * kk) + 'px';
  }
  addEventListener('resize', fit); fit();
  const keys = { L: 0, R: 0, U: 0, J: 0, F: 0 };
  const MAP = { ArrowLeft: 'L', KeyA: 'L', ArrowRight: 'R', KeyD: 'R', ArrowUp: 'U', KeyW: 'U', Space: 'J', KeyZ: 'J', KeyK: 'J', KeyX: 'F', KeyJ: 'F', ShiftLeft: 'F' };
  addEventListener('keydown', e => { const k = MAP[e.code]; if (k) { keys[k] = 1; e.preventDefault(); startAudio(); } });
  addEventListener('keyup', e => { const k = MAP[e.code]; if (k) { keys[k] = 0; e.preventDefault(); } });
  const touch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
  if (touch) { document.getElementById('pad').style.display = 'block'; document.getElementById('hint').style.display = 'none'; }
  for (const el of document.querySelectorAll('.b')) {
    const k = el.dataset.k;
    const on = e => { keys[k] = 1; el.classList.add('on'); e.preventDefault(); startAudio(); };
    const off = e => { keys[k] = 0; el.classList.remove('on'); e.preventDefault(); };
    el.addEventListener('pointerdown', on); el.addEventListener('pointerup', off); el.addEventListener('pointercancel', off); el.addEventListener('pointerleave', off);
  }
  const mask = () => (keys.L ? G.IN.L : 0) | (keys.R ? G.IN.R : 0) | (keys.U ? G.IN.U : 0) | (keys.J ? G.IN.J : 0) | (keys.F ? G.IN.F : 0);

  // audio: everything synthesized by G.Synth on first input
  let ac = null, bufs = {}, songBufs = {}, musicNode = null, wantSong = null, master = null;
  function toBuf(f32) { const b = ac.createBuffer(1, f32.length, G.Synth.SR); b.copyToChannel(f32, 0); return b; }
  function startAudio() {
    if (ac) { if (ac.state === 'suspended') ac.resume(); return; }
    ac = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: G.Synth.SR });
    master = ac.createGain(); master.gain.value = 0.9; master.connect(ac.destination);
    for (const n of G.Synth.SFX_NAMES) bufs[n] = toBuf(G.Synth.renderSfx(n));
    songBufs.run = toBuf(G.Synth.renderSong('run')); songBufs.boss = toBuf(G.Synth.renderSong('boss'));
    if (wantSong) playSong(wantSong);
  }
  function playSong(name) {
    stopSong(); wantSong = name; if (!ac) return;
    musicNode = ac.createBufferSource(); musicNode.buffer = songBufs[name]; musicNode.loop = true; musicNode.connect(master); musicNode.start();
  }
  function stopSong() { if (musicNode) { try { musicNode.stop(); } catch (e) {} musicNode = null; } wantSong = null; }
  function sfx(n) {
    if (!ac || !bufs[n]) return;
    const src = ac.createBufferSource(); src.buffer = bufs[n];
    const g = ac.createGain(); g.gain.value = G.Synth.GAIN[n] || 1; src.connect(g); g.connect(master); src.start();
  }

  let s = fresh('play');
  wantSong = 'run';
  let acc = 0, last = performance.now(), prevF = 0;
  function frame(now) {
    acc += Math.min(100, now - last); last = now;
    while (acc >= 1000 / 60) {
      acc -= 1000 / 60;
      const inp = mask();
      if (s.phase === 'end' && s.phaseT > 140 && (inp & G.IN.F) && !(prevF & G.IN.F)) { s = fresh('play'); playSong('run'); }
      prevF = inp;
      G.step(s, inp);
      for (const e of s.ev) {
        if (e.n === 'music') playSong(e.song);
        else if (e.n === 'musicStop') stopSong();
        else sfx(e.n);
      }
    }
    G.render(ctx, s, A);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
