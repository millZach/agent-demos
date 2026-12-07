// bot.js — autopilot used once to author the scripted input track for the video (tools/maketrack.js).
(function (G) {
  'use strict';
  const IN = G.IN, L = G.LEVEL;
  function hurtsWithin(s0, plan, n) {
    const s = G.cloneState(s0); const hp = s.hero.hp;
    for (let i = 0; i < n; i++) {
      G.step(s, plan(i, s));
      if (s.hero.hp < hp) return i + 1;
      // in the arena keep the hero in his zone (never walk into the boss)
      if (s.phase === 'fight' && s.cam.lock && (s.hero.x < L.AX + 30 || s.hero.x > L.AX + 190)) return i + 1;
    }
    return 0;
  }
  G.makeBot = function () {
    const st = { jumpHold: 0, lastPlan: null };
    return function (s) {
      const h = s.hero;
      if (s.phase !== 'run' && s.phase !== 'fight') return 0;
      let inp = IN.F;
      if (s.f < 0) return IN.R | IN.J | IN.F; // pre-roll: leap in firing
      if (s.phase === 'run') {
        // pace the run so the arena locks at ~9.0 s
        const target = 52 + (L.AX + 40 - 52) * Math.min(1, (s.f + 6) / 540);
        if (h.x < target || !h.on) inp |= IN.R;
        for (const r of L.racks) {
          if (r.gate) continue;
          const top = L.GROUND - r.h;
          if (r.x - h.x > 4 && r.x - h.x < 34 && top < h.y - 4 && h.on && (inp & IN.R)) st.jumpHold = 16;
        }
        let best = null;
        for (const d of s.drones) { const D = G.DRONE_DIM[d.price]; const dx = d.x + D.W / 2 - h.x, dy = d.y + D.H / 2 - (h.y - 42); if (dx > 0 && dx < 300 && (!best || dx < best.dx)) best = { dx, dy }; }
        if (best && best.dy < -30) {
          if (Math.abs(best.dx + best.dy) < 30 && best.dx < 190) { inp |= IN.U | IN.R; } // diagonal line
          else if (h.on && best.dy > -90 && st.jumpHold === 0 && (s.f % 40) === 0) st.jumpHold = 14; // jump-shot
        }
      } else {
        // boss fight: hold near the left third, shoot forward, dodge GPUs
        const want = L.AX + 104;
        if (h.x < want - 4) inp |= IN.R; else if (h.x > want + 4) inp |= IN.L;
        inp &= ~IN.L; if (h.x > want + 4) inp |= IN.L;
        if (s.f % 2 === 0 && h.face < 0) inp |= IN.R;
      }
      if (st.jumpHold > 0) { inp |= IN.J; st.jumpHold--; }
      // hazard lookahead: follow a committed dodge plan while it stays safe, else search a new one
      if (s.drones.length || s.gpus.length) {
        const base = inp & ~IN.J & ~IN.L & ~IN.R & ~IN.U, mv = inp & (IN.L | IN.R | IN.U);
        const H = 70;
        if (st.plan) {
          const p0 = st.plan, k0 = st.planI;
          const rest = (i) => p0(k0 + i);
          if (k0 < 60 && !hurtsWithin(s, rest, H)) { st.planI++; st.jumpHold = 0; return p0(k0); }
          st.plan = null;
        }
        const keep = (i) => (i < st.jumpHold ? inp : inp & ~IN.J);
        if (hurtsWithin(s, keep, H)) {
          const moves = s.phase === 'fight' ? [0, IN.L, IN.R] : [mv, 0, IN.R, IN.L, IN.R | IN.U];
          const delays = [-1, 0, 4, 8, 14, 20, 28, 36];
          let found = null;
          outer: for (const m of moves) for (const d of delays) for (const hold of [18, 8]) {
            if (d < 0 && hold === 8) continue;
            const plan = (i) => base | m | (d >= 0 && i >= d && i < d + hold ? IN.J : 0);
            if (!hurtsWithin(s, plan, H)) { found = plan; break outer; }
          }
          if (found) { st.plan = found; st.planI = 1; st.jumpHold = 0; return found(0); }
        }
      }
      return inp;
    };
  };
})(typeof window !== 'undefined' ? window.G : global.G);
