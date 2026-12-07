// sim.js — deterministic game simulation. Fixed 60 Hz step, seeded RNG, plain-data state (cloneable).
(function (G) {
  'use strict';
  const L = G.LEVEL;
  const IN = { L: 1, R: 2, U: 4, D: 8, J: 16, F: 32 };
  G.IN = IN;
  const C = {
    GRAV: 0.32, JUMPV: -7.1, RUN: 2.0, MAXFALL: 8, HW: 10, HH: 58,
    FIRE_CD: 7, BOLT_V: 7.5, PRE: 22,
    CAM_LOCK_X: L.AX - 24, ARENA_R: L.AX + 336,
    BOSS_X: L.AX + 252,
  };
  G.SIMC = C;

  function rnd(s) { // mulberry32 on state
    let t = (s.seed = (s.seed + 0x6D2B79F5) >>> 0);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  const rr = (s, a, b) => a + (b - a) * rnd(s);
  function emit(s, name, data) { const e = Object.assign({ f: s.f, n: name }, data || {}); s.ev.push(e); if (s.f >= 0) s.log.push(e); }

  function solids(s) {
    const out = L.solids();
    if (s.gate) out.push({ x: L.AX - 8, y: -400, w: 16, h: L.GROUND + 400 });
    if (s.cam.lock) out.push({ x: C.ARENA_R, y: -400, w: 40, h: L.GROUND + 400 });
    return out;
  }
  const overlap = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;

  G.newGame = function (opts) {
    opts = opts || {};
    const s = {
      f: -C.PRE, seed: 1234567, ev: [], log: [], hitstop: 0, shake: { t: 0, T: 1, mag: 0 },
      phase: 'run', phaseT: 0, gate: false, gateY: -1, waveI: 0, pending: [],
      cam: { x: 0, lock: false },
      hero: { x: 52, y: L.GROUND, vx: 0, vy: 0, on: true, face: 1, aim: 0, cd: 0, jHeld: false, pose: 'stand', runD: 0, landT: 0, hurtT: 0, hp: 5, muzzleT: 0, fireN: 0, q: 0 },
      bolts: [], drones: [], gpus: [], parts: [], deb: [], boss: null, col: null, jacket: null,
      bar: { show: false, frac: 0, trail: 0, lines: [], mode: 'fight', flashT: 0 },
      title: null, tbc: null, endT: -1, mode: opts.mode || 'video', dead: 0,
    };
    return s;
  };

  // ---------------- hero ----------------
  function heroUpdate(s, inp, sol) {
    const h = s.hero;
    const cut = s.phase !== 'run' && s.phase !== 'fight';
    if (cut || s.dead) inp = 0;
    const dir = ((inp & IN.R) ? 1 : 0) - ((inp & IN.L) ? 1 : 0);
    h.vx = dir * C.RUN;
    if (dir) h.face = dir;
    if (s.phase === 'fight' && s.cam.lock) h.face = 1; // arena: keep facing the boss (backpedal)
    h.aim = (inp & IN.U) ? ((dir || !h.on) ? 1 : 2) : 0;
    const J = !!(inp & IN.J);
    if (J && !h.jHeld && h.on) { h.vy = C.JUMPV; h.on = false; emit(s, 'jump'); }
    if (!J && h.vy < -3) h.vy = -3;
    h.jHeld = J;
    if (h.hurtT > 0) { h.hurtT--; if (h.hurtT > 70) h.vx = -h.face * 1.5; }
    h.vy = Math.min(C.MAXFALL, h.vy + C.GRAV);
    // x
    h.x += h.vx;
    let box = { x: h.x - C.HW, y: h.y - C.HH, w: C.HW * 2, h: C.HH };
    for (const b of sol) if (overlap(box, b)) {
      if (h.vx > 0) h.x = b.x - C.HW; else if (h.vx < 0) h.x = b.x + b.w + C.HW;
      box.x = h.x - C.HW;
    }
    // y
    const vyBefore = h.vy;
    h.y += h.vy;
    const wasOn = h.on; h.on = false;
    box = { x: h.x - C.HW, y: h.y - C.HH, w: C.HW * 2, h: C.HH };
    for (const b of sol) if (overlap(box, b)) {
      if (h.vy > 0) { h.y = b.y; h.vy = 0; h.on = true; }
      else if (h.vy < 0) { h.y = b.y + b.h + C.HH; h.vy = 0; }
      box.y = h.y - C.HH;
    }
    if (h.on && !wasOn && vyBefore > 2) { h.landT = 7; if (vyBefore > 5) emit(s, 'land', { x: h.x }); dust(s, h.x, h.y, 4); }
    if (h.landT > 0) h.landT--;
    // pose
    if (h.on) {
      if (h.landT > 0) h.pose = 'land';
      else if (h.vx !== 0) { h.runD += h.vx * h.face; h.pose = 'run' + (((Math.floor(h.runD / 6.5) % 6) + 6) % 6); }
      else h.pose = 'stand';
    } else h.pose = h.vy < 0 ? 'jump' : 'fall';
    // fire
    if (h.cd > 0) h.cd--;
    if (h.muzzleT > 0) h.muzzleT--;
    if ((inp & IN.F) && h.cd <= 0) {
      h.cd = C.FIRE_CD;
      const m = G.heroMuzzle(h.pose, h.aim);
      const ang = h.aim === 0 ? 0 : h.aim === 1 ? -45 : -90;
      const deg = h.face > 0 ? ang : (ang === -90 ? -90 : 180 - ang);
      const a = deg * Math.PI / 180;
      s.bolts.push({ x: h.x + m[0] * h.face, y: h.y + m[1], vx: Math.cos(a) * C.BOLT_V, vy: Math.sin(a) * C.BOLT_V, deg: deg === 225 ? -135 : deg, life: 80 });
      h.muzzleT = 3; h.fireN++;
      emit(s, 'shoot');
      // shell casing ejected up and back
      s.deb.push({ k: 'casing', x: h.x - 2 * h.face, y: h.y - 44, vx: -h.face * rr(s, 0.8, 1.8), vy: rr(s, -3.4, -2.2), rest: false, i: 0, b: 0 });
    }
  }

  function hurtHero(s) {
    const h = s.hero;
    if (h.hurtT > 0 || s.dead || (s.phase !== 'run' && s.phase !== 'fight')) return false;
    h.hurtT = 90; h.hp--; h.vy = -3.5; h.on = false;
    emit(s, 'hurt'); s.shake = { t: 10, T: 10, mag: 3 }; s.hitstop = 4;
    if (h.hp <= 0) { s.dead = 90; }
    return true;
  }

  // ---------------- particles / debris ----------------
  function spark(s, x, y, n, col, sp) {
    for (let i = 0; i < n; i++) {
      const a = rr(s, 0, Math.PI * 2), v = rr(s, 1, sp || 3.5);
      s.parts.push({ k: 'spark', x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 1, life: Math.floor(rr(s, 8, 18)), max: 18, col: col || 0 });
    }
  }
  function dust(s, x, y, n) {
    for (let i = 0; i < n; i++) s.parts.push({ k: 'dust', x: x + rr(s, -10, 10), y: y - 2, vx: rr(s, -0.8, 0.8), vy: rr(s, -0.8, -0.2), life: 26, max: 26, col: 0 });
  }
  function smoke(s, x, y, n) {
    for (let i = 0; i < n; i++) s.parts.push({ k: 'smoke', x: x + rr(s, -8, 8), y: y + rr(s, -6, 6), vx: rr(s, -0.4, 0.4), vy: rr(s, -0.9, -0.4), life: 40, max: 40, col: 0 });
  }
  function partsUpdate(s) {
    for (const p of s.parts) {
      p.x += p.vx; p.y += p.vy; p.life--;
      if (p.k === 'spark') { p.vy += 0.18; p.vx *= 0.96; if (p.y > L.GROUND - 1) { p.y = L.GROUND - 1; p.vy = -p.vy * 0.3; } }
      else { p.vx *= 0.95; p.vy *= 0.97; }
    }
    s.parts = s.parts.filter(p => p.life > 0);
  }
  // debris: casings, chips, shards, PCB bits. Gravity, bounce, friction, settle on any solid top.
  function debUpdate(s, sol) {
    for (const d of s.deb) {
      if (d.rest) continue;
      d.vy = Math.min(7, d.vy + 0.26);
      d.x += d.vx;
      for (const b of sol) if (d.x >= b.x && d.x < b.x + b.w && d.y > b.y + 1 && d.y < b.y + b.h) { d.x -= d.vx; d.vx = -d.vx * 0.5; break; }
      const ny = d.y + d.vy;
      let landed = false;
      for (const b of sol) {
        if (d.x >= b.x && d.x < b.x + b.w && d.y <= b.y && ny >= b.y) {
          d.y = b.y; landed = true;
          if (d.vy > 1.2) { d.vy = -d.vy * (d.k === 'casing' ? 0.45 : 0.32); d.vx *= 0.6; d.b++; }
          else { d.vy = 0; d.vx *= 0.7; if (Math.abs(d.vx) < 0.15) { d.vx = 0; d.rest = true; } }
          break;
        }
      }
      if (!landed) d.y = ny;
      d.i++;
    }
    // drop debris far behind the camera (never on screen)
    if (s.deb.length > 260) s.deb = s.deb.filter(d => d.x > s.cam.x - 60);
  }

  // ---------------- drones ----------------
  function spawnDrone(s, spec) {
    const cks = ['b', 'r', 'y', 'g'];
    s.drones.push({ x: s.cam.x + (spec.x0 || 400), y: spec.y - 21, price: spec.price || 2, ck: spec.ck || cks[(s.waveI * 3 + s.drones.length) % 4], hp: spec.price === 4 ? 1 : 2,
      t: 0, sx: spec.sx || 250, sy: spec.y, vx: 0, vy: 0, fl: 0, ph: rnd(s) * 6, rf: 0 });
  }
  function dronesUpdate(s) {
    const h = s.hero;
    for (const d of s.drones) {
      d.t++; if (d.fl > 0) d.fl--;
      const D = G.DRONE_DIM[d.price];
      // hover point relative to the camera, bobbing; after a while swoop toward the hero
      let tx = s.cam.x + d.sx, ty = d.sy + Math.sin(d.t * 0.06 + d.ph) * 8;
      // after a short hover they drop into the hero's line of fire and press in
      if (d.t > 45) { const k = Math.min(1, (d.t - 45) / 55); ty = ty + ((h.y - 44 + (d.sy - 330) * 0.25) - ty) * k; tx = s.cam.x + d.sx - 50 * k; }
      if (d.t > 420) { tx = h.x + 30; ty = h.y - 40; }
      const ax = (tx - (d.x + D.W / 2)) * 0.012, ay = (ty - (d.y + D.H / 2)) * 0.012;
      d.vx = (d.vx + ax) * 0.92; d.vy = (d.vy + ay) * 0.92;
      d.x += d.vx; d.y += d.vy;
      d.rf = Math.floor(d.t / 3) % 3;
      if (h.hurtT <= 0 && !s.dead && overlap({ x: d.x + 6, y: d.y + 10, w: D.W - 12, h: D.H - 14 }, { x: h.x - C.HW, y: h.y - C.HH, w: C.HW * 2, h: C.HH })) hurtHero(s);
    }
  }
  function droneHit(s, d) {
    d.hp--; d.fl = 2;
    const D = G.DRONE_DIM[d.price], cx = d.x + D.W / 2, cy = d.y + D.H / 2;
    if (d.hp > 0) { spark(s, cx - 10, cy, 3, 1, 2); return; }
    s.drones.splice(s.drones.indexOf(d), 1);
    if (d.price === 2) {
      // price doubles: split into two $4 drones
      const cks = ['b', 'r', 'y', 'g'], i0 = cks.indexOf(d.ck);
      for (const k of [-1, 1]) {
        s.drones.push({ x: cx - 27, y: cy - 20, price: 4, ck: cks[(i0 + (k > 0 ? 1 : 2)) % 4], hp: 1, t: 20, sx: d.sx + k * 26, sy: d.sy + k * 46,
          vx: k * 1.2, vy: k * 3.2, fl: 0, ph: rnd(s) * 6, rf: 0 });
      }
      spark(s, cx, cy, 10, 1, 4);
      s.parts.push({ k: 'pop', x: cx, y: cy - 24, vx: 0, vy: -0.4, life: 40, max: 40, col: 0 });
      emit(s, 'split'); s.hitstop = 3; s.shake = { t: 6, T: 6, mag: 2 };
    } else {
      spark(s, cx, cy, 12, 1, 4.5); smoke(s, cx, cy, 4);
      for (let i = 0; i < 5; i++) s.deb.push({ k: 'shard', ck: d.ck, j: i % 3, x: cx + rr(s, -12, 12), y: cy + rr(s, -6, 6), vx: rr(s, -2.4, 2.4), vy: rr(s, -4.5, -1.5), rest: false, i: 0, b: 0 });
      s.deb.push({ k: 'rotor', x: cx, y: cy - 10, vx: rr(s, -1, 1), vy: -4, rest: false, i: 0, b: 0 });
      emit(s, 'boom'); s.shake = { t: 6, T: 6, mag: 2 };
    }
  }

  // ---------------- GPUs ----------------
  function gpusUpdate(s, sol) {
    const h = s.hero;
    for (const g of s.gpus.slice()) {
      g.t++;
      g.vy = Math.min(9, g.vy + 0.24);
      g.x += g.vx; g.ang += g.spin;
      if (g.x - 14 < L.AX + 8 && s.gate) { g.x = L.AX + 22; g.vx = Math.abs(g.vx) * 0.7; }
      if (g.x + 14 > C.ARENA_R) { g.x = C.ARENA_R - 14; g.vx = -Math.abs(g.vx) * 0.7; }
      g.y += g.vy;
      if (g.y + 9 > L.GROUND) {
        g.y = L.GROUND - 9;
        g.bounces++;
        if (g.bounces >= 3) { shatter(s, g); continue; }
        g.vy = -g.vy * 0.48; g.vx *= 0.9; g.spin = -g.vx * 0.05;
        emit(s, 'gpuBounce'); dust(s, g.x, L.GROUND, 3); s.shake = { t: 4, T: 4, mag: 1 };
      }
      if (h.hurtT <= 0 && !s.dead && overlap({ x: g.x - 13, y: g.y - 8, w: 26, h: 16 }, { x: h.x - C.HW + 2, y: h.y - C.HH + 4, w: C.HW * 2 - 4, h: C.HH - 4 })) { hurtHero(s); shatter(s, g); }
    }
  }
  function shatter(s, g) {
    const i = s.gpus.indexOf(g); if (i < 0) return;
    s.gpus.splice(i, 1);
    for (let k = 0; k < 14; k++) s.deb.push({ k: 'chip', j: k % 4, x: g.x + rr(s, -12, 12), y: g.y + rr(s, -5, 5), vx: rr(s, -2.6, 2.6), vy: rr(s, -5, -1.5), rest: false, i: 0, b: 0 });
    for (let k = 0; k < 3; k++) s.deb.push({ k: 'pcb', j: k, x: g.x + rr(s, -8, 8), y: g.y, vx: rr(s, -1.8, 1.8), vy: rr(s, -4, -2), rest: false, i: 0, b: 0 });
    spark(s, g.x, g.y, 10, 2, 4); smoke(s, g.x, g.y, 2);
    emit(s, 'shatter'); s.shake = { t: 6, T: 6, mag: 2 };
  }

  // ---------------- bolts ----------------
  function boltsUpdate(s, sol) {
    const B = s.boss;
    for (const b of s.bolts.slice()) {
      b.x += b.vx; b.y += b.vy; b.life--;
      let dead = b.life <= 0 || b.x < s.cam.x - 20 || b.x > s.cam.x + 380 || b.y < -20;
      if (!dead) for (const o of sol) if (b.x > o.x && b.x < o.x + o.w && b.y > o.y && b.y < o.y + o.h) { dead = true; spark(s, b.x - b.vx * 0.5, b.y - b.vy * 0.5, 3, 0, 2); break; }
      if (!dead) for (const d of s.drones) {
        const D = G.DRONE_DIM[d.price];
        if (b.x > d.x + 2 && b.x < d.x + D.W - 2 && b.y > d.y + 6 && b.y < d.y + D.H - 4) { dead = true; droneHit(s, d); break; }
      }
      if (!dead) for (const g of s.gpus) {
        if (Math.abs(b.x - g.x) < 15 && Math.abs(b.y - g.y) < 10) { dead = true; spark(s, b.x, b.y, 3, 2, 2); break; } // armoured: bolts ricochet
      }
      if (!dead && B && (B.st !== 'enter' && B.st !== 'walk') && b.x > B.x - 36 && b.x < B.x + 40 && b.y > B.y - 168 && b.y < B.y) {
        dead = true;
        if (B.vuln) bossHit(s, b); else spark(s, b.x, b.y, 3, 0, 2); // invulnerable: bolts spark off
      }
      if (dead) s.bolts.splice(s.bolts.indexOf(b), 1);
    }
  }

  // ---------------- boss: JENSEN ----------------
  function bossHit(s, b) {
    const B = s.boss;
    B.hp -= 1; B.fl = 2; B.hits++;
    spark(s, b.x, b.y, 3, 0, 2.5);
    if (s.f - (B.lastTick || -99) >= 12) { emit(s, 'hit'); B.lastTick = s.f; }
    if (B.hits % 14 === 0 && B.st !== 'stagger') {
      B.st = 'stagger'; B.t = 0; B.big = 3; s.hitstop = 5; s.shake = { t: 10, T: 10, mag: 3 };
      spark(s, B.x - 20, B.y - 90, 14, 0, 5); emit(s, 'bighit');
    }
    if (B.hp <= B.max / 2) startResign(s);
  }
  function bossUpdate(s) {
    const B = s.boss; if (!B) return;
    B.t++; if (B.fl > 0) B.fl--; if (B.big > 0) B.big--;
    if (B.st === 'enter') {
      B.vy += 0.5; B.y += B.vy;
      B.pose = 'hurt';
      if (B.y >= L.GROUND) { B.y = L.GROUND; B.vy = 0; B.st = 'land'; B.t = 0; emit(s, 'bossLand'); s.shake = { t: 16, T: 16, mag: 4 }; dust(s, B.x - 30, L.GROUND, 6); dust(s, B.x + 30, L.GROUND, 6); }
      return;
    }
    if (B.st === 'land') { B.pose = B.t < 8 ? 'hurt' : 'idle0'; if (B.t > 50) { B.st = 'idle'; B.t = 0; B.vuln = true; B.idleDur = 40; } return; }
    if (B.st === 'idle') {
      B.pose = (Math.floor(B.t / 16) % 2) ? 'idle1' : 'idle0';
      if (B.t >= B.idleDur) { B.st = 'windup'; B.t = 0; }
    } else if (B.st === 'windup') {
      B.pose = 'windup';
      if (B.t >= 26) {
        B.st = 'throw'; B.t = 0; B.pose = 'throw';
        const hand = [47, -140];
        const v = B.throwN % 3 === 2 ? [-2.0, -6.2] : B.throwN % 3 === 1 ? [-3.6, -3.2] : [-2.8, -4.4];
        s.gpus.push({ x: B.x + hand[0], y: B.y + hand[1], vx: v[0] + rr(s, -0.3, 0.3), vy: v[1], ang: 0, spin: -0.22, bounces: 0, hp: 2, t: 0 });
        B.throwN++;
        emit(s, 'gpuThrow');
      }
    } else if (B.st === 'throw') {
      B.pose = 'throw';
      if (B.t >= 16) { B.st = 'idle'; B.t = 0; B.idleDur = Math.floor(rr(s, 34, 60)); }
    } else if (B.st === 'stagger') {
      B.pose = 'hurt';
      if (B.t >= 24) { B.st = 'idle'; B.t = 0; B.idleDur = 20; }
    }
  }

  // ---------------- story beats ----------------
  function startResign(s) {
    if (s.phase !== 'fight') return;
    s.phase = 'resign'; s.phaseT = 0;
    const B = s.boss; B.vuln = false; B.st = 'resign'; B.t = 0; B.pose = 'calm';
    B.hp = Math.max(B.hp, Math.ceil(B.max / 2) - 0);
    s.bar.mode = 'resigned'; s.bar.lines = ['RESIGNED —', 'EFFECTIVE IMMEDIATELY']; s.bar.flashT = 0;
    emit(s, 'musicStop'); emit(s, 'resign'); emit(s, 'ambience');
  }
  function storyUpdate(s) {
    const B = s.boss;
    s.phaseT++;
    if (s.phase === 'run') {
      // drone waves
      const w = L.waves[s.waveI];
      if (w && s.cam.x >= w.cx) {
        for (const d of w.drones) s.pending.push({ at: s.f + (d.delay || 0), spec: d });
        s.waveI++;
      }
      // arena lock
      if (s.hero.x > L.AX + 34 && !s.cam.lock) {
        s.cam.lock = true; s.gate = true; s.gateY = 0; s.phase = 'fight'; s.phaseT = 0;
        s.title = { t: 0, text: 'BOSS: JENSEN HUANG' };
        s.boss = { x: C.BOSS_X, y: -220, vy: 0, st: 'enter', t: 0, hp: s.bossMax || 160, max: s.bossMax || 160, fl: 0, hits: 0, vuln: false, pose: 'hurt', throwN: 0, face: -1, walkT: 0 };
        s.bar = { show: true, frac: 0, trail: 0, lines: ['BOSS: JENSEN HUANG'], mode: 'fill', flashT: 0, fillT: 0 };
        emit(s, 'gate'); emit(s, 'music', { song: 'boss' }); emit(s, 'bossTitle');
      }
    }
    if (s.phase === 'fight') {
      if (s.phaseT === 30) emit(s, 'barFill');
    }
    if (s.phase === 'resign') {
      const t = s.phaseT;
      if (t === 34) B.pose = 'shrug';
      if (t === 46) {
        B.pose = 'teeShrug';
        s.jacket = { x: B.x - 6, y: B.y - 66, vx: 0.5, vy: -1.6, st: 'fall', t: 0, rest: false };
        emit(s, 'jacketOff');
      }
      if (t === 60) B.pose = 'tee';
      if (t === 70) B.pose = 'teeWave';
      if (t === 98) { B.face = 1; B.st = 'walk'; }
      if (B.st === 'walk') { B.x += 1.7; B.walkT++; B.pose = 'walk' + (Math.floor(B.walkT / 9) % 4); }
      if (t === 186) {
        s.phase = 'interim'; s.phaseT = 0; s.boss = null;
        s.bar.mode = 'refill'; s.bar.lines = ['INTERIM BOSS:', 'COLETTE KRESS (ALSO CFO)']; s.bar.frac = 0; s.bar.trail = 0; s.bar.fillT = 0;
        s.col = { x: C.ARENA_R + 60, y: L.GROUND, st: 'walk', t: 0, pose: 'walk0' };
        emit(s, 'rename'); emit(s, 'sting');
      }
    }
    if (s.phase === 'interim') {
      const t = s.phaseT, c = s.col;
      if (c.st === 'walk') { c.x -= 1.3; c.t++; c.pose = 'walk' + (Math.floor(c.t / 10) % 4); if (c.x <= L.AX + 238) { c.st = 'stand'; c.pose = 'stand'; c.t = 0; emit(s, 'colStop'); } }
      if (t === 150) s.tbc = { y: -30, vy: 0, landed: false, t: 0 };
      if (t === 300) { s.phase = 'end'; s.phaseT = 0; emit(s, 'wipe'); }
    }
    if (s.phase === 'end') {
      if (s.phaseT === 14) emit(s, 'jingle');
    }
    // bar animation
    const bar = s.bar;
    if (bar.show) {
      bar.flashT++;
      if (bar.mode === 'fill') { if (s.phaseT > 30) { bar.frac = Math.min(1, bar.frac + 1 / 40); bar.trail = bar.frac; if (bar.frac >= 1) bar.mode = 'fight'; } }
      else if (bar.mode === 'fight') { const target = B ? B.hp / B.max : 0; bar.frac = target; bar.trail = Math.max(target, bar.trail - 0.004); }
      else if (bar.mode === 'resigned') { bar.trail = Math.max(bar.frac, bar.trail - 0.004); }
      else if (bar.mode === 'refill') { if (s.phaseT > 8) { bar.frac = Math.min(1, bar.frac + 1 / 55); bar.trail = bar.frac; } }
    }
    if (s.title) { s.title.t++; if (s.title.t > 130) s.title = null; }
    if (s.tbc && !s.tbc.landed) {
      s.tbc.vy += 0.9; s.tbc.y += s.tbc.vy;
      if (s.tbc.y >= 176) { s.tbc.y = 176; if (s.tbc.vy > 3) { s.tbc.vy = -s.tbc.vy * 0.3; if (!s.tbc.hit) { s.tbc.hit = true; emit(s, 'tbc'); s.shake = { t: 10, T: 10, mag: 3 }; } } else { s.tbc.vy = 0; s.tbc.landed = true; } }
    }
    if (s.gate && s.gateY >= 0 && s.gateY < 1) { s.gateY = Math.min(1, s.gateY + 0.12); }
  }

  function jacketUpdate(s, sol) {
    const j = s.jacket; if (!j || j.rest) return;
    j.t++;
    j.vy = Math.min(8, j.vy + 0.28); j.x += j.vx; j.y += j.vy; j.vx *= 0.99;
    // jacket box bottom = j.y + 30 (fall sprite is 70 tall centred on j.y; heap sprite sits on its bottom)
    if (j.y + 30 >= L.GROUND) {
      j.y = L.GROUND - 30;
      if (j.st === 'fall') { j.st = 'heap'; j.vy = -1.4; j.vx *= 0.4; emit(s, 'jacketLand'); dust(s, j.x - 20, L.GROUND, 5); dust(s, j.x + 20, L.GROUND, 5); s.shake = { t: 5, T: 5, mag: 1 }; }
      else { j.vy = 0; j.vx = 0; j.rest = true; }
    }
  }

  // ---------------- camera ----------------
  function camUpdate(s) {
    const h = s.hero;
    if (s.cam.lock) { s.cam.x += (C.CAM_LOCK_X - s.cam.x) * 0.15; if (Math.abs(s.cam.x - C.CAM_LOCK_X) < 0.5) s.cam.x = C.CAM_LOCK_X; return; }
    const target = Math.max(0, Math.min(C.CAM_LOCK_X, h.x - 120 + h.face * 24));
    s.cam.x += (target - s.cam.x) * 0.1;
  }

  // ---------------- step ----------------
  G.step = function (s, inp) {
    s.f++;
    s.ev = [];
    if (s.f === 0) emit(s, 'music', { song: 'run' });
    const sol = solids(s);
    // timed drone spawns
    for (const p of s.pending.slice()) if (s.f >= p.at) { spawnDrone(s, p.spec); s.pending.splice(s.pending.indexOf(p), 1); }
    if (s.shake.t > 0) s.shake.t--;
    storyUpdate(s);
    if (s.hitstop > 0) { s.hitstop--; return s; }
    heroUpdate(s, inp, sol);
    camUpdate(s);
    dronesUpdate(s);
    bossUpdate(s);
    gpusUpdate(s, sol);
    boltsUpdate(s, sol);
    jacketUpdate(s, sol);
    if (s.col) s.col.t;
    debUpdate(s, sol);
    partsUpdate(s);
    if (s.dead > 0) { s.dead--; if (s.dead === 0) respawn(s); }
    return s;
  };
  function respawn(s) {
    const h = s.hero; h.hp = 5; h.hurtT = 60; h.vy = 0;
    if (s.cam.lock) { h.x = L.AX + 60; h.y = L.GROUND; } else { h.x = Math.max(40, s.cam.x + 60); h.y = 100; }
    s.drones = []; s.gpus = [];
  }
  G.cloneState = function (s) { return JSON.parse(JSON.stringify(s)); };
})(typeof window !== 'undefined' ? window.G : global.G);
