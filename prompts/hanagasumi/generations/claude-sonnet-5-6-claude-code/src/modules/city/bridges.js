// Bridges over the canals and streams, the three bridges out to the islets, and the street walking routes that
// climb over them.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { FRONT, BACK } from './roofs.js';

export function createBridges({ ctx, kit, atlas, roofs, props, spots, pools, M, layout, rng }) {
  const mat = kit.mat;
  const fp = ctx.footprints;
  const RED = 0xffffff;

  const riseOf = (len) => Math.max(0.6, len * 0.09);

  /** An arched deck from a to b. Returns the walking height as a function of 0..1. */
  function archBridge(a, b, width, { style = 'city', rise = null, piers = true, waterLevel = 0, ornate = false, ribs = false } = {}) {
    const len = Math.hypot(b[0] - a[0], b[2] - a[2]);
    const r = rise ?? riseOf(len);
    const yaw = Math.atan2(b[0] - a[0], b[2] - a[2]);
    const F = M.frame((a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2, yaw);
    const Y = (k) => a[1] + (b[1] - a[1]) * k + Math.sin(Math.PI * k) * r;
    const Z = (k) => (k - 0.5) * len;
    const village = style === 'village';
    const main = village ? mat.wood : mat.lacquer;
    const mainTint = village ? 0xc8a080 : RED;
    const hw = width / 2;
    const n = Math.ceil(len / (len > 25 ? 0.62 : 0.44));
    const tones = village ? [0xc8a880, 0xb89870, 0xd8b890] : [0xb89478, 0xa8846a, 0xc4a080];
    for (let i = 0; i < n; i++) {
      const k0 = i / n, k1 = (i + 0.93) / n;
      F.beam(mat.woodLight, [0, Y(k0) + 0.04, Z(k0)], [0, Y(k1) + 0.04, Z(k1)], width, 0.13, tones[i % 3], { cast: false });
    }
    const seg = Math.max(8, Math.ceil(len / 1.4));
    const line = (x, dy) => Array.from({ length: seg + 1 }, (_, i) => [x, Y(i / seg) + dy, Z(i / seg)]);
    for (const s of [1, -1]) {
      // deep side girder
      F.tube(main, line(s * (hw - 0.02), -0.24), 0.13, 0.27, 4, mainTint, { phase: Math.PI / 4, caps: true });
      // rails
      F.tube(main, line(s * (hw - 0.12), 1.02), 0.085, 0.085, 6, mainTint, { caps: true });
      F.tube(main, line(s * (hw - 0.12), 0.6), 0.055, 0.055, 4, mainTint, { phase: Math.PI / 4 });
      const posts = Math.max(2, Math.round(len / (ornate ? 1.5 : 1.9)));
      for (let i = 0; i <= posts; i++) {
        const k = i / posts, end = i === 0 || i === posts;
        const x = s * (hw - 0.12), y = Y(k), z = Z(k);
        const th = end ? 0.24 : 0.14, h = end ? 1.3 : 1.08;
        F.box(main, x, y - 0.05, z, th, h, th, mainTint, { cast: !village || end });
        if (end || ornate) {
          const kk = end ? 1 : 0.7;
          F.lathe(village ? mat.wood : mat.gold, x, y + h - 0.05, z, [[0.13 * kk, 0], [0.09 * kk, 0.07 * kk], [0.15 * kk, 0.17 * kk], [0.13 * kk, 0.27 * kk], [0.04 * kk, 0.36 * kk], [0.001, 0.43 * kk]], 8, village ? 0xd8b890 : 0xc89c50, D);
        }
      }
    }
    // stone abutments tying the deck to the banks
    for (const [k, dir] of [[0, -1], [1, 1]]) {
      F.box(mat.stoneWall, 0, Y(k) - 1.9, Z(k) + dir * 0.1, width + 0.5, 1.85, 1.0, 0xffffff, {});
      F.box(mat.stone, 0, Y(k) - 0.12, Z(k) + dir * 0.45, width + 0.3, 0.16, 0.9, 0xd8d2c4, { cast: false });
    }
    if (piers) {
      const bents = len > 20 ? [0.18, 0.38, 0.62, 0.82] : len > 9.5 ? [0.3, 0.7] : [0.5];
      for (const k of bents) {
        const y = Y(k) - 0.3, z = Z(k), foot = waterLevel - 1.4;
        for (const s of [1, -1]) F.cyl(mat.woodDark, s * (hw - 0.35), foot, z, 0.14, 0.13, y - foot, 7, 0xffffff, { cast: true, capTop: false });
        F.box(mat.woodDark, 0, y - 0.18, z, width + 0.1, 0.18, 0.24, 0xffffff, { cast: false, grain: true });
      }
    }
    if (ribs) {
      // a great timber arch carrying the span between the cliffs
      const low = (k) => Y(0.5) - 0.9 - Math.pow(Math.abs(k - 0.5) * 2, 2) * (r + 5.5);
      for (const s of [1, -1]) {
        const x = s * (hw - 0.35);
        const pts = Array.from({ length: 25 }, (_, i) => [x, low(i / 24), Z(i / 24)]);
        F.tube(main, pts, 0.26, 0.34, 4, mainTint, { phase: Math.PI / 4, caps: true });
        for (let i = 1; i < 24; i++) {
          if (i === 12) continue;
          const k = i / 24;
          if (Y(k) - low(k) > 0.8) F.beam(main, [x, low(k), Z(k)], [x, Y(k) - 0.3, Z(k)], 0.17, 0.17, mainTint, { cast: false });
          if (i % 2 === 0 && Y(k) - low(k) > 1.6) F.beam(main, [x, low(k), Z(k)], [x, Y((i + 2) / 24) - 0.3, Z((i + 2) / 24)], 0.11, 0.11, mainTint, { fine: true, cast: false, ends: false });
        }
      }
      for (let i = 2; i < 24; i += 4) F.box(main, 0, low(i / 24) - 0.1, Z(i / 24), width - 0.3, 0.2, 0.2, mainTint, { cast: false });
    }
    // footprints keep planting off the approaches
    for (let i = 0; i <= 4; i++) fp.add({ x: a[0] + (b[0] - a[0]) * (i / 4), z: a[2] + (b[2] - a[2]) * (i / 4), r: hw + 0.4 }, 'prop');
    return { Y, len, yaw, frame: F, Z };
  }

  function bridges(rnd) {
    for (const br of layout.bridges) {
      const grand = br.road === 'grand-street' || br.road === 'sakura-dori';
      const res = archBridge(br.a, br.b, br.width, { style: br.kind === 'village' ? 'village' : 'city', waterLevel: br.waterLevel ?? 0, ornate: br.kind === 'city' });
      const F = res.frame, hw = br.width / 2;
      if (br.kind !== 'city') continue;
      for (const s of [1, -1]) for (const [k, dz] of [[0, -0.2], [1, 0.2]]) {
        if (grand) {
          props.andon(F, s * (hw + 0.28), res.Y(k), res.Z(k) + dz * 3, 1.7);
        } else if (rnd.chance(0.5)) {
          props.lantern(F, s * (hw - 0.12), res.Y(k) + 1.45, res.Z(k), 0.14, 0.34, 'lanWhite', { cord: 0 });
        }
      }
      const m = F.world(0, res.Y(0.5), 0);
      pools.push({ x: m[0], y: m[1] + 0.15, z: m[2], r: 2.4, color: 0xffb070 });
      // someone leaning on the rail to watch the boats
      if (rnd.chance(0.7)) {
        const s = rnd.sign();
        spots.add({ type: 'shop', position: F.world(s * (hw - 0.55), res.Y(0.45) + 0.11, res.Z(0.45)), yaw: res.yaw + s * Math.PI / 2, lean: true });
      }
    }
  }

  function ropeBridge(a, b, width, sag) {
    const len = Math.hypot(b[0] - a[0], b[2] - a[2]);
    const yaw = Math.atan2(b[0] - a[0], b[2] - a[2]);
    const F = M.frame((a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2, yaw);
    const Y = (k) => a[1] + (b[1] - a[1]) * k - Math.sin(Math.PI * k) * sag;
    const Z = (k) => (k - 0.5) * len;
    const hw = width / 2;
    const n = Math.ceil(len / 0.55);
    for (let i = 0; i < n; i++) {
      const k0 = i / n, k1 = (i + 0.72) / n;
      F.beam(mat.woodLight, [0, Y(k0), Z(k0)], [0, Y(k1), Z(k1)], width, 0.09, i % 3 ? 0xb89870 : 0xa88860, { cast: false });
    }
    const line = (x, dy) => Array.from({ length: 29 }, (_, i) => [x, Y(i / 28) + dy, Z(i / 28)]);
    for (const s of [1, -1]) {
      F.tube(mat.thatch, line(s * (hw + 0.04), 1.1), 0.065, 0.065, 5, 0xc8a870);
      F.tube(mat.thatch, line(s * (hw + 0.02), -0.08), 0.085, 0.085, 4, 0xb89860);
      for (let i = 1; i < n; i += 3) {
        const k = i / n;
        F.beam(mat.thatch, [s * (hw + 0.02), Y(k) - 0.08, Z(k)], [s * (hw + 0.04), Y(k) + 1.1, Z(k)], 0.035, 0.035, 0xc8a870, { fine: true, cast: false, ends: false });
      }
      for (const k of [0, 1]) {
        F.cyl(mat.lacquer, s * (hw + 0.14), Y(k) - 0.6, Z(k), 0.19, 0.16, 2.5, 10, RED);
        F.blob(mat.lacquerBlack, s * (hw + 0.14), Y(k) + 1.98, Z(k), 0.2, 0.12, 0.2, 0xffffff, DC);
        props.lantern(F, s * (hw + 0.14), Y(k) + 2.12, Z(k), 0.17, 0.4, 'lanRed', { cord: 0 });
      }
    }
    for (const k of [0, 1]) F.box(mat.lacquer, 0, Y(k) + 1.7, Z(k), width + 0.55, 0.16, 0.16, RED, { grain: true });
    // prayer flags of paper along one hand rope
    for (let i = 2; i < 26; i++) {
      const k = i / 28, y = Y(k) + 1.04, z = Z(k), x = hw + 0.06;
      const col = [0xf8f4ea, 0xe8a0b0, 0xf8f4ea, 0xd85038][i % 4];
      F.quad(atlas.cloth, [x, y - 0.3, z - 0.08], [x, y - 0.3, z + 0.08], [x, y, z + 0.08], [x, y, z - 0.08], col, { cast: false, uv: atlas.uv.white, sway: [0.09, 0.09, 0, 0] });
    }
    return { Y, len, frame: F, Z };
  }

  function path(frameRes, lift, from = 0, to = 1, side = 0) {
    const out = [];
    const steps = Math.max(6, Math.ceil(frameRes.len / 2.5));
    for (let i = 0; i <= steps; i++) {
      const k = from + ((to - from) * i) / steps;
      out.push(frameRes.frame.world(side, frameRes.Y(k) + lift, frameRes.Z(k)));
    }
    return out;
  }

  function isletBridges(rnd) {
    for (const br of layout.isletBridges) {
      let res;
      if (br.type === 'rope') res = ropeBridge(br.a, br.b, br.width, br.islet === 'west' ? 1.8 : 2.2);
      else {
        res = archBridge(br.a, br.b, br.width, { piers: false, ornate: true, ribs: true, rise: 3.6 });
        for (let k = 0.1; k < 0.95; k += 0.2) for (const s of [1, -1]) {
          const x = s * (br.width / 2 - 0.12);
          res.frame.box(mat.lacquer, x, res.Y(k), res.Z(k), 0.18, 2.1, 0.18, RED, { cast: false });
          props.lantern(res.frame, x, res.Y(k) + 2.22, res.Z(k), 0.24, 0.55, 'lanRed', { cord: 0, seg: 10 });
        }
      }
      spots.add({ type: 'walk', path: path(res, 0.14), loop: false, width: br.width - 0.9, bridge: true });
      spots.add({ type: 'shop', position: res.frame.world(br.width / 2 - 0.55, res.Y(0.55) + 0.11, res.Z(0.55)), yaw: Math.atan2(br.b[0] - br.a[0], br.b[2] - br.a[2]) + Math.PI / 2, lean: true });
    }
  }

  // ---------- walking routes along every paved street ----------
  function bridgeHeight(x, z) {
    for (const br of layout.bridges) {
      const d = layout.segDist(x, z, br.a[0], br.a[2], br.b[0], br.b[2]);
      if (d.d > br.width / 2 + 0.2) continue;
      const len = Math.hypot(br.b[0] - br.a[0], br.b[2] - br.a[2]);
      const k = ((x - br.a[0]) * (br.b[0] - br.a[0]) + (z - br.a[2]) * (br.b[2] - br.a[2])) / (len * len);
      if (k < 0 || k > 1) continue;
      return br.a[1] + (br.b[1] - br.a[1]) * k + Math.sin(Math.PI * k) * riseOf(len) + 0.11;
    }
    return null;
  }

  function streetWalks(rnd) {
    const posts = [];
    for (const road of layout.roads) {
      if (road.kind === 'path') continue;
      if (road.name === 'castle-approach') continue;
      const pts = road.pts;
      // resample
      const line = [];
      for (let i = 0; i + 1 < pts.length; i++) {
        const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
        const len = Math.hypot(bx - ax, bz - az);
        const n = Math.max(1, Math.ceil(len / 1.5));
        for (let j = 0; j < n; j++) line.push([ax + ((bx - ax) * j) / n, az + ((bz - az) * j) / n, (bx - ax) / len, (bz - az) / len]);
      }
      const wide = road.width >= 8;
      const lanes = wide ? [-road.width * 0.3, -road.width * 0.11, road.width * 0.12, road.width * 0.29] : [-road.width * 0.2, road.width * 0.2];
      for (const lane of lanes) {
        let run = [], target = rnd.float(28, 55), run_len = 0;
        const flush = () => {
          if (run.length > 6) spots.add({ type: 'walk', path: run, loop: false, width: wide ? 1.3 : 1.0, street: road.name });
          run = []; run_len = 0; target = rnd.float(28, 55);
        };
        for (const [x, z, tx, tz] of line) {
          const px = x - tz * lane, pz = z + tx * lane;
          if (!layout.pointInPolygon(px, pz, layout.CITY_ZONE) || layout.rimDistance(px, pz) < 2) { flush(); continue; }
          const bh = bridgeHeight(px, pz);
          if (bh === null && layout.waterAt(px, pz, 0.2)) { flush(); continue; }
          const y = bh ?? layout.heightAt(px, pz) + 0.04;
          if (run.length) run_len += Math.hypot(px - run[run.length - 1][0], pz - run[run.length - 1][2]);
          run.push([px, y, pz]);
          if (run_len > target) { const last = run[run.length - 1]; flush(); run.push(last); }
        }
        flush();
      }
    }
    return posts;
  }

  function extras(rnd) {
    // porters, kite flyers and cats in the open places
    const at = (x, z) => [x, layout.heightAt(x, z), z];
    for (const [x, z, yaw] of [[111.5, -20, 0], [105, 100, Math.PI], [60, 71, Math.PI / 2], [160, 77, -Math.PI / 2], [96, 32, Math.PI / 2], [205, 36, -Math.PI / 2], [112, 132, 0], [52, 40, 0]]) spots.add({ type: 'carry', position: at(x, z), yaw });
    for (const [x, z, yaw] of [[88, -54, 0.5], [130, 66, -2.4], [216, 112, 2.2], [100, -80, 1.0]]) spots.add({ type: 'kite', position: at(x, z), yaw });
    const court = layout.PLAZAS.find((p) => p.name === 'pagoda-court');
    spots.add({ type: 'walk', path: [[66, 9.24, -54], [90, 9.24, -54], [92, 9.24, -68], [90, 9.24, -82], [66, 9.24, -82], [64, 9.24, -68]], loop: true, width: 1.6 });
    spots.add({ type: 'walk', path: [[78, 8.04, -44], [78, 8.04, -49], [78, 9.24, -53], [78, 9.24, -57]], loop: false, width: 4 });
  }

  function build() {
    bridges(rng('bridges'));
    isletBridges(rng('islet-bridges'));
    streetWalks(rng('walks'));
    extras(rng('extras'));
  }

  return { build, archBridge };
}
