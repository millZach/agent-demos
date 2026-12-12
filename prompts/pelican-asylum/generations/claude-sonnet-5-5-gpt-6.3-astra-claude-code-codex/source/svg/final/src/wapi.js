// the world as one object: a layer behind the rider, a layer in front, and its own clock
const WB0 = 2.55, WB1 = 3.5; // the colour of the world floods the page

// an inky, uneven circle that everything blooms out of
function blobD(seed) {
  const r = rng(seed), pts = [];
  for (let i = 0; i < 26; i++) pts.push(polar([0, 0], 100 * (.9 + r() * .2), i / 26 * TAU));
  return smooth(pts, true);
}

let worldClip, behind, scene, fore, over;

return {
  buildBack(parent) {
    worldDefs();
    worldClip = clip('worldBloom', blobD(9));
    behind = G(parent);
    scene = G(behind);
    sky(scene);
    rainbow(scene);
    sun(scene);
    weather(scene);
    airborne(scene);
    horizonLands(scene);
    sea(scene);
    seaLife(scene);
    pier(scene);
    seaNear(scene);
    headland(scene);
    kite(scene);
    seaLifeNear(scene);
    beach(scene);
    road(scene);
    corgi(G(scene, { transform: 'translate(-52 6)' }));
    bloomRim(behind, blobD(9));
    halo(behind);
    wash(behind);
    confetti(behind);
    contact(behind);
  },
  buildFront(parent) {
    over = G(parent);
    fore = G(over);
    meadow(fore);
    joy(over);
  },
  show(on) {
    for (const g of [behind, over]) {
      if (on) g.removeAttribute('display'); else g.setAttribute('display', 'none');
    }
  },
  // t in seconds, travel = distance the road has rolled, live = how far into the ride we are
  render(t, travel) {
    const lt = ((((t - 4) % 3) + 3) % 3);
    let u = (t - 4) / 3;
    if (t >= 4) u = ((u % 1) + 1) % 1;
    const S = { t, u, travel, lt, live: ss(prog(t, 3, 4)) };

    for (const d of DRAWS) {
      const p = prog(t, d.t0, d.t0 + d.dur);
      set(d.e, 'visibility', p <= 0 ? 'hidden' : null);
      set(d.e, 'stroke-dasharray', p > 0 && p < 1 ? '1 1' : null);
      set(d.e, 'stroke-dashoffset', p > 0 && p < 1 ? (1 - ss(p)).toFixed(4) : null);
    }
    for (const f of FADES) {
      const p = prog(t, f.t0, f.t0 + f.dur), o = f.to === 0 ? 1 - p : p * f.to;
      set(f.e, 'display', o <= 0 ? 'none' : null);
      set(f.e, 'opacity', o >= 1 ? null : n(o));
    }
    for (const q of POPS) {
      const p = prog(t, q.t0, q.t0 + q.dur);
      set(q.e, 'display', p <= 0 ? 'none' : null);
      if (p <= 0 || p >= 1) { set(q.e, 'transform', null); set(q.e, 'opacity', null); continue; }
      if (q.rise) {
        set(q.e, 'transform', 'translate(0 ' + n(q.rise * (1 - eob(p))) + ')');
        set(q.e, 'opacity', n(clamp(p * 2.5)));
      } else {
        set(q.e, 'transform', 'translate(' + q.x + ' ' + q.y + ') scale(' + n(Math.max(0, eob(p))) + ') translate(' + (-q.x) + ' ' + (-q.y) + ')');
      }
    }
    for (const f of ANIMS) f(t, S);

    const wp = prog(t, WB0, WB1);
    set(worldClip.path, 'transform', 'translate(990 380) scale(' + n(eio(wp) * 15) + ')');
    for (const g of [scene, fore]) {
      set(g, 'display', wp <= 0 ? 'none' : null);
      set(g, 'clip-path', wp > 0 && wp < 1 ? worldClip.url : null);
    }
  },
};
