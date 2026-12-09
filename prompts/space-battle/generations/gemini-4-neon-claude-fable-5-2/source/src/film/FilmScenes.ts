import * as THREE from 'three';
import type { ShipId } from '../types';
import type { CitadelShape } from '../types';
import { fireAt, shatterActor, type Actor, type PointCloud } from './FilmActors';
import { FILM_FPS, type FilmScene, type SceneCtx, type TimelineEntry } from './FilmApp';
import { CamRig } from './FilmCamera';
import { detonate, installShockClip, type ShockClip } from './FilmDestruction';
import { AURORA_BOLT, OBSIDIAN_BOLT, capital, citadel, fighter, isAurora, type CapitalActor, type CitadelActor, type FighterActor } from './cast';
import { Path3, Spline1, clamp01, drift, easeOutCubic, lerp, smoother } from './curves';
import { Rng } from './rng';

/**
 * The highlight film, shot by shot. Every shot is choreographed: craft and cameras ride splines,
 * every bolt is aimed with an exact lead, and every kill is scheduled, so each frame is composed
 * on purpose and the whole film is repeatable.
 */

/** The score runs at 137.41 BPM (measured); every cut lands on a beat. */
export const BEAT = 60 / 137.41;
const beatFrame = (beats: number): number => Math.round(beats * BEAT * FILM_FPS);
/** First frame of each shot, on beats 0, 8, 16, 22, 28, 36 and 41, then the end of the film. */
export const CUTS = [0, beatFrame(8), beatFrame(16), beatFrame(22), beatFrame(28), beatFrame(36), beatFrame(41), 1200];
/** Scene time at which the film opens: the first burst is already in the air. */
const OPEN_AT = 0.14;
/** Scene time the opening world is simulated from, before anything in it has fired. */
const WORLD_START = -2.56;

const v3 = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z);
const _t1 = new THREE.Vector3();
const _t2 = new THREE.Vector3();
const _t3 = new THREE.Vector3();
const _o = new THREE.Vector3();
const _d = new THREE.Vector3();
const _dv = { x: 0, y: 0, z: 0 };

interface BurstOptions {
  from: Actor;
  target: Actor;
  t0: number;
  shots: number;
  interval: number;
  color: THREE.Color;
  /** Aim error of the first shot in world units; the burst walks onto the target. */
  spread: number;
  speed?: number;
  /** Called at the instant the last bolt lands. */
  onHit?: (t: number, dir: THREE.Vector3) => void;
  side: 'aurora' | 'obsidian';
}

/** A burst that walks onto a moving target; the final bolt connects. */
function burst(ctx: SceneCtx, o: BurstOptions): void {
  const speed = o.speed ?? 760;
  for (let i = 0; i < o.shots; i++) {
    const last = i === o.shots - 1;
    const miss = last ? 0 : o.spread * (1 - i / o.shots);
    const ex = ctx.rng.signed() * miss;
    const ey = ctx.rng.signed() * miss;
    ctx.at(o.t0 + i * o.interval, (t) => {
      if (!o.from.alive) return;
      o.from.muzzle(i, _o);
      const path = o.target.path;
      const aim = (time: number, out: THREE.Vector3): THREE.Vector3 => {
        if (path) path.pos(time, out);
        else out.copy(o.target.root.position);
        out.x += ex;
        out.y += ey;
        return out;
      };
      const tHit = fireAt(ctx.fx, _o, t, aim, { speed, length: 15, width: 0.62, color: o.color, intensity: 7.5 }, last ? 0 : 0.35);
      ctx.event('laser', { side: o.side });
      ctx.fx.glow(_o, null, 3.2, 1.2, o.color, 3.2, 0.07, 1);
      if (last && o.onHit) {
        aim(tHit, _d).sub(_o).normalize();
        const dir = _d.clone();
        ctx.at(tHit, (th) => o.onHit?.(th, dir));
      }
    });
  }
}

// ---------------------------------------------------------------------------------------------
// Shot 1 (and the end card that loops into it): head-on dogfight over the Dreadnought
// ---------------------------------------------------------------------------------------------

function dogfight(opts: { name: string; startTime: number; endCard: boolean }): FilmScene {
  let rig: CamRig;
  return {
    name: opts.name,
    // The end card and the opening shot are the same world on the same random streams, simulated
    // from the same instant, so the last frame of the film flows into the first.
    seed: 101,
    preroll: opts.startTime - WORLD_START,
    warp: (tf) => opts.startTime + tf,
    build(ctx) {
      ctx.sky.setPlanet(v3(-0.5, -0.28, 0.82), 0.5);
      ctx.sky.setDust(0.55, 260, 0.42);

      // The Aurora line holds station off the Dreadnought's bow, trading fire with it.
      const carrier = capital(ctx, 'dawnbreaker', 'carrier', 'Dawnbreaker');
      carrier.root.position.set(-210, 150, -1050);
      carrier.root.rotation.set(0.12, -1.05, 0.06);
      const frigate = capital(ctx, 'meridian', 'frigate', 'Meridian');
      frigate.root.position.set(190, 60, -640);
      frigate.root.rotation.set(-0.05, 0.75, -0.08);
      for (let i = 0; i < 40; i++) {
        const t = -2.4 + i * 0.17 + ctx.rng.next() * 0.08;
        const fromCarrier = i % 2 === 0;
        const src = fromCarrier ? carrier : frigate;
        const gun = ctx.rng.int(Math.max(1, src.muzzles.length));
        const aim = v3(ctx.rng.signed() * 60, -10 + ctx.rng.signed() * 25, ctx.rng.signed() * 120);
        ctx.at(t, () => {
          src.muzzle(gun, _o);
          _d.copy(aim).sub(_o).normalize();
          ctx.fx.bolt(_o, _d, { speed: 1500, length: 46, width: 2.2, color: AURORA_BOLT, intensity: 5, life: 0.5 });
        });
      }
      // The Dreadnought sits at the origin, bow toward -Z. Its twin hulls leave a 58-wide gap with
      // the spinal cannon along the bottom; the gun bridge crosses the gap at z = -60..-36 and the
      // command tower stands at (0, 31, 30).
      const dread = capital(ctx, 'basalt', 'dreadnought', 'Basalt');
      dread.root.position.set(0, 0, 0);

      // The run: in over the bow, down between the prows, up over the gun bridge, round the
      // starboard side of the command tower and out over the stern.
      const ZC = -75;
      const SPEED = 128;
      const T_PASS = 1.3;
      const bx = new Spline1([[-5, 6], [0, 2], [0.73, 0], [1.3, 5], [1.7, 15], [2.12, 27], [2.55, 17], [3.0, 7], [3.6, -3], [6, -20]]);
      const by = new Spline1([[-5, 120], [-3, 72], [0, 14], [0.73, 1.5], [1.03, 0.5], [1.42, 19], [1.7, 27], [2.12, 31], [2.6, 25], [3.0, 23], [3.6, 31], [6, 60]]);
      const base = (t: number, out: THREE.Vector3): THREE.Vector3 => out.set(bx.at(t), by.at(t), ZC + SPEED * (t - T_PASS));

      const kestrel = fighter(ctx, 'hero', 'kestrel', 'hero');
      kestrel.path = Path3.sample(base, -5, 6, 0.125);
      kestrel.bankGain = 0.045;
      // A victory roll as it clears the stern.
      kestrel.roll = (t) => -Math.PI * 2 * smoother((t - 2.72) / 0.8);

      const shrikeA = fighter(ctx, 'a', 'shrike', 'hero');
      shrikeA.path = Path3.sample(
        (t, o) => base(t + 0.5, o).add(_t1.set(13 + 4 * Math.sin(2.1 * t), -1 + 2 * Math.sin(1.7 * t + 2), 0)),
        -5, 6, 0.125
      );
      shrikeA.bankGain = 0.06;

      const shrikeB = fighter(ctx, 'b', 'shrike', 'hero');
      const leadB = (t: number): number => lerp(0.44, 0.29, smoother((t - 1.0) / 1.4));
      shrikeB.path = Path3.sample(
        (t, o) => base(t + leadB(t), o).add(_t1.set(-1 + 5 * Math.sin(1.9 * t + 1), 5 + 2.5 * Math.sin(2.3 * t), 0)),
        -5, 6, 0.125
      );
      shrikeB.bankGain = 0.06;

      // Camera: waits low in the mouth of the gap, lets the chase blast past, then swings round
      // and accelerates in behind the Kestrel.
      const kPath = kestrel.path;
      const camPath = Path3.sample(
        (t, o) => {
          const k = smoother((t - 0.95) / 1.5);
          _t2.set(-13, 5.5, ZC + 2 * t);
          kPath.pos(t - 0.24, _t3).add(_t1.set(-6, 3.6, 0));
          return o.copy(_t2).lerp(_t3, k);
        },
        -5, 6, 0.1
      );
      const aPath = shrikeA.path;
      const bPath = shrikeB.path;
      rig = new CamRig(
        camPath,
        (t, out) => {
          aPath.pos(t, _t1);
          bPath.pos(t, _t2);
          kPath.pos(t, _t3);
          // Before the first shot the eye rests between the hunter and the hunted.
          _t1.lerp(_t3, 0.35 * (1 - smoother((t + 0.2) / 0.5)));
          out.copy(_t1).lerp(_t2, smoother((t - 0.5) / 0.4));
          return out.lerp(_t3, 0.5 * smoother((t - 0.95) / 0.6));
        },
        new Spline1([[-5, 24], [-1, 25], [0, 27], [0.8, 40], [1.6, 58], [2.6, 52], [3.6, 48], [6, 48]]),
        0
      );
      rig.handheld = 0.004;

      burst(ctx, {
        from: kestrel, target: shrikeA, t0: 0.03, shots: 7, interval: 0.065, color: AURORA_BOLT, spread: 6, side: 'aurora',
        onHit: (t, dir) => {
          shatterActor(ctx.fx, shrikeA, { power: 30, push: dir, flash: 0.8, size: 0.55 });
          rig.shake(t, 0.01, 0.3, 12);
          ctx.event('explosion', { size: 'fighter', near: 0.8 });
        },
      });
      // Shrike B snaps off a few rounds back past the camera.
      for (let i = 0; i < 5; i++) {
        ctx.at(0.1 + i * 0.1, () => {
          if (!shrikeB.alive) return;
          shrikeB.muzzle(i, _o);
          shrikeB.forward(_d);
          ctx.fx.bolt(_o, _d, { speed: 700, length: 14, width: 0.6, color: OBSIDIAN_BOLT, intensity: 7, life: 0.55 });
          ctx.event('laser', { side: 'obsidian' });
        });
      }
      ctx.at(0.84, () => ctx.event('flyby', { side: 'obsidian' }));
      ctx.at(1.27, () => {
        ctx.event('flyby', { side: 'aurora' });
        rig.shake(1.27, 0.008, 0.25, 9);
      });
      // The Dreadnought's turrets track the Kestrel and miss behind it.
      for (let i = 0; i < 14; i++) {
        const tt = 1.15 + i * 0.13;
        const turret = (i * 5 + 2) % dread.muzzles.length;
        const lag = 0.06 + 0.05 * ctx.rng.next();
        ctx.at(tt, (t) => {
          dread.muzzle(turret, _o);
          const tHit = fireAt(ctx.fx, _o, t, (time, out) => kPath.pos(time - lag, out), { speed: 620, length: 22, width: 1.0, color: OBSIDIAN_BOLT, intensity: 6, impact: false }, 0.6);
          void tHit;
          ctx.fx.glow(_o, null, 6, 2, OBSIDIAN_BOLT, 3, 0.08, 1);
          ctx.event('laser', { side: 'turret' });
        });
      }
      burst(ctx, {
        from: kestrel, target: shrikeB, t0: 1.98, shots: 7, interval: 0.065, color: AURORA_BOLT, spread: 5, side: 'aurora',
        onHit: (t, dir) => {
          shatterActor(ctx.fx, shrikeB, { power: 36, push: dir, flash: 1.5 });
          rig.shake(t, 0.022, 0.4, 11);
          ctx.event('explosion', { size: 'fighter', near: 1 });
        },
      });
    },
    pose(ctx, ts) {
      rig.apply(ctx.camera, ts);
    },
    grade: opts.endCard ? (tf) => ({ fade: Math.max(0, 1 - tf / 0.32) ** 2, fadeColor: 0xfff3e2 }) : undefined,
    overlay(o, tf, duration) {
      if (opts.endCard) {
        o.endCard('SPACE BATTLE', 'PLAY IT IN YOUR BROWSER', tf / 0.9, (tf - (duration - 0.45)) / 0.4);
      } else {
        o.caption('PLAYABLE IN YOUR BROWSER', tf, 0.75, duration - 0.2);
      }
    },
  };
}

// ---------------------------------------------------------------------------------------------
// Shot 2: fleet clash. The Dreadnought's siege cannon lances the Aurora frigate.
// ---------------------------------------------------------------------------------------------

const EMBER = new THREE.Color(1.0, 0.36, 0.1);
const WHITE_HOT = new THREE.Color(1.0, 0.9, 0.74);
const RIFT = new THREE.Color(0.62, 0.3, 1.0);
const RIFT_CORE = new THREE.Color(0.86, 0.74, 1.0);

/** Point a model's nose (-Z) along `dir`. */
function aimNose(root: THREE.Object3D, dir: THREE.Vector3): void {
  _t1.copy(root.position).sub(dir);
  root.lookAt(_t1);
}

/** A straight, constant-speed course. */
function course(from: THREE.Vector3, dir: THREE.Vector3, speed: number, t0 = -2, t1 = 8): Path3 {
  const d = dir.clone().normalize();
  const p = (t: number): [number, number, number, number] => [t, from.x + d.x * speed * t, from.y + d.y * speed * t, from.z + d.z * speed * t];
  return new Path3([p(t0), p((t0 + t1) / 2), p(t1)]);
}

function fleetClash(): FilmScene {
  let rig: CamRig;
  let dread: CapitalActor;
  let clip: ShockClip;
  const T_FIRE = 4 * BEAT;
  const BEAM = 0.62;
  const SHOCK_SPEED = 170;
  const muzzleLocal = v3(0, -24, -126);
  const muzzle = new THREE.Vector3();
  const hit = new THREE.Vector3();
  return {
    name: 'fleet',
    build(ctx) {
      ctx.sky.setPlanet(v3(-0.5, 0.34, -0.8), 0.4);
      ctx.sky.setDust(0.45, 520, 0.8);

      // Depth staging for a portrait frame: the Carrier fills the foreground low on the right, the
      // Frigate holds the middle of the frame and the Dreadnought looms up-right behind it.
      const carrier = capital(ctx, 'dawnbreaker', 'carrier', 'Dawnbreaker');
      carrier.path = course(v3(104, -66, -232), v3(-0.15, 0.02, -1), 16);
      carrier.bankGain = 0;
      carrier.plume = 0.5;

      const F = v3(26, 30, -420);
      const D = v3(330, 262, -950);
      const frigate = capital(ctx, 'meridian', 'frigate', 'Meridian');
      frigate.root.position.copy(F);
      aimNose(frigate.root, _t2.set(0.78, 0.2, -0.6).normalize());
      frigate.root.rotateZ(-0.2);
      clip = ctx.cached('clip', () => installShockClip(frigate.root));
      clip.radius.value = 0;
      clip.glow.value = 0;

      dread = capital(ctx, 'basalt', 'dreadnought', 'Basalt');
      dread.root.position.copy(D);
      // Aim the spinal cannon itself (not the hull centreline) at the frigate.
      aimNose(dread.root, _t2.copy(F).sub(D).normalize());
      dread.root.updateMatrixWorld(true);
      dread.local(muzzleLocal, muzzle);
      hit.copy(F);

      // Aurora strike wing sweeps in from behind the lens toward the Dreadnought.
      const wing: Array<[string, ShipId, 'hero' | 'ai', number, number, number, number]> = [
        ['marlin', 'marlin', 'hero', 2, -10, 0.0, 190],
        ['dartA', 'dart', 'ai', -17, -4, 0.2, 205],
        ['dartB', 'dart', 'ai', 17, 2, 0.36, 200],
        ['halberd', 'halberd', 'ai', -8, 8, 0.55, 190],
      ];
      for (const [key, id, detail, ox, oy, delay, speed] of wing) {
        const a = fighter(ctx, key, id, detail);
        const sx = ox, sy = oy;
        a.path = Path3.sample(
          (t, o) => {
            const u = t - delay;
            return o.set(sx + 150 * smoother(u / 3.4) + 4 * Math.sin(1.3 * u + sx), sy + 120 * smoother(u / 3.6), 90 - speed * u);
          },
          -2, 6, 0.2
        );
        a.bankGain = 0.03;
        ctx.at(delay + 0.4, () => ctx.event('flyby', { side: 'aurora' }));
      }

      // Obsidian interceptors cut across in front of the Frigate.
      for (let i = 0; i < 6; i++) {
        const a = fighter(ctx, `shrike${i}`, i % 3 === 2 ? 'talon' : 'shrike', 'ai');
        const row = i;
        a.path = Path3.sample(
          (t, o) => o.set(300 - 170 * (t + row * 0.17), 110 + row * 9 - 40 * Math.sin(0.7 * t + row), -520 + row * 24 + 40 * Math.sin(0.5 * t + row * 1.3)),
          -2, 6, 0.25
        );
        a.bankGain = 0.03;
      }

      // The gun line: heavy bolts both ways all shot long.
      const carrierPath = carrier.path;
      for (let i = 0; i < 46; i++) {
        const t = -0.4 + i * 0.085 + ctx.rng.next() * 0.05;
        const side = i % 3;
        const gun = ctx.rng.int(12);
        const sx = ctx.rng.signed(), sy = ctx.rng.signed(), sz = ctx.rng.signed();
        ctx.at(t, (now) => {
          if (side === 0) {
            carrier.muzzle(gun, _o);
            _d.copy(D).add(_t1.set(sx * 60, sy * 30, sz * 110)).sub(_o).normalize();
            ctx.fx.bolt(_o, _d, { speed: 1250, length: 44, width: 2.0, color: AURORA_BOLT, intensity: 6, life: 0.62, impact: true });
            if (now > 0) ctx.event('laser', { side: 'heavy' });
          } else if (side === 1) {
            dread.muzzle(gun, _o);
            carrierPath.pos(now + 0.6, _t1).add(_t2.set(sx * 50, sy * 40, sz * 90));
            _d.copy(_t1).sub(_o).normalize();
            ctx.fx.bolt(_o, _d, { speed: 1250, length: 46, width: 2.2, color: OBSIDIAN_BOLT, intensity: 6, life: 0.66, impact: true });
            if (now > 0) ctx.event('laser', { side: 'heavy' });
          } else if (now < T_FIRE) {
            frigate.muzzle(gun, _o);
            _d.copy(D).add(_t1.set(sx * 50, sy * 30, sz * 100)).sub(_o).normalize();
            ctx.fx.bolt(_o, _d, { speed: 1250, length: 40, width: 1.8, color: AURORA_BOLT, intensity: 6, life: 0.3, impact: true });
          }
        });
      }

      // Siege cannon: charge, fire, and the frigate comes apart from the point of impact.
      ctx.at(T_FIRE - 0.85, () => ctx.event('charge', { length: 0.85 }));
      ctx.at(T_FIRE, () => {
        ctx.event('siege_beam', { length: BEAM });
        rig.shake(T_FIRE, 0.012, 0.5, 9);
        ctx.fx.light(muzzle, EMBER, 60000, 0.2);
      });
      ctx.at(T_FIRE + 0.14, (t) => {
        clip.origin.copy(hit);
        const frigCloud = frigate.cloud;
        if (frigCloud) detonate(ctx.fx, frigate.root, frigCloud, { origin: hit, shockSpeed: SHOCK_SPEED, power: 46, brickScale: 1.5, life: 4.5, scatter: 0.5, hot: 0.4 });
        ctx.fx.glow(hit, null, 20, 64, WHITE_HOT, 6, 0.2, 1, 0, 1.3);
        ctx.fx.glow(hit, null, 44, 150, EMBER, 0.9, 0.8, 0, 0, 1.6);
        ctx.fx.sparks(hit, null, 90, 240, EMBER, 4, 1.4, 2.4);
        ctx.fx.shock(hit, 6, 300, 1.25, WHITE_HOT, 1.5, { flat: true, normal: v3(0.25, 0.8, 0.55) });
        ctx.fx.light(hit, WHITE_HOT, 900000, 0.3);
        rig.shake(t, 0.03, 0.55, 8);
        ctx.event('explosion', { size: 'capital', near: 0.7 });
        frigate.engineGain = 0;
      });
      for (let i = 0; i < 9; i++) {
        const dx = ctx.rng.signed() * 55, dy = ctx.rng.signed() * 18, dz = ctx.rng.signed() * 55;
        ctx.at(T_FIRE + 0.26 + i * 0.1, () => {
          _t1.copy(hit).add(_t2.set(dx, dy, dz));
          ctx.fx.glow(_t1, null, 10, 40, WHITE_HOT, 5, 0.2, 1, 0, 1.3);
          ctx.fx.glow(_t1, null, 24, 84, EMBER, 1.5, 0.6, 0, 0, 1.8);
          ctx.fx.sparks(_t1, null, 26, 150, EMBER, 3, 1.0, 1.6);
        });
      }

      rig = new CamRig(
        new Path3([[-1, -18, -5, 30], [0, -10, -2, 0], [1.75, 4, 4, -46], [3.5, 16, 8, -84], [5, 24, 11, -112]]),
        (t, out) => out.set(120 - 12 * t, 96 - 8 * t, -650),
        new Spline1([[-1, 47], [0, 47], [1.75, 45], [3.5, 42], [5, 41]]),
        new Spline1([[-1, -0.06], [0, -0.05], [3.5, 0.03], [5, 0.04]])
      );
      rig.handheld = 0.003;
    },
    step(_ctx, ts, dt) {
      if (ts + dt > T_FIRE + 0.14) {
        clip.radius.value = Math.max(0, (ts + dt - T_FIRE - 0.14) * SHOCK_SPEED);
        clip.glow.value = 3 * Math.exp(-(ts - T_FIRE) * 1.2);
      }
    },
    pose(ctx, ts) {
      rig.apply(ctx.camera, ts);
    },
    draw(ctx, ts) {
      // Charge: embers gather at the muzzle.
      const charge = clamp01((ts - (T_FIRE - 0.85)) / 0.85);
      if (charge > 0 && ts < T_FIRE + BEAM) {
        const flick = 1 + 0.12 * drift(ts, 31, 4.2);
        ctx.fx.halo(muzzle, 10 + 46 * charge * charge, EMBER, 2.2 * charge * flick, 0);
        ctx.fx.halo(muzzle, 5 + 16 * charge, WHITE_HOT, 3.5 * charge * charge * flick, 1);
      }
      const k = (ts - T_FIRE) / BEAM;
      if (k >= 0 && k < 1) {
        const env = Math.min(1, k / 0.05) * (1 - smoother((k - 0.55) / 0.45));
        const w = (7.5 + 2.5 * drift(ts, 27, 1.3)) * (0.35 + 0.65 * env);
        ctx.fx.streak(hit, muzzle, EMBER, 9 * env, w * 2.6, 0);
        ctx.fx.streak(hit, muzzle, WHITE_HOT, 14 * env, w, 0);
        ctx.fx.halo(muzzle, 70 * env, WHITE_HOT, 5 * env, 1);
        ctx.fx.halo(hit, 64 * env, WHITE_HOT, 3.2 * env, 1);
      }
    },
    overlay(o, tf, duration) {
      o.caption('CAPITAL SHIP BATTLES', tf, 0.3, duration - 0.2, { accent: '#ff6a3a' });
    },
  };
}

// ---------------------------------------------------------------------------------------------
// Shot 3: all ten ships. The whole roster bears down on the lens and streams past it.
// ---------------------------------------------------------------------------------------------

function roster(frames: number): FilmScene {
  let rig: CamRig;
  const duration = frames / FILM_FPS;
  // [ship, x, y, distance ahead of the lens at t = 0], nearest first.
  const line: Array<[ShipId, number, number, number]> = [
    ['shrike', -7.5, -12, 96],
    ['dart', 8.5, 9.5, 110],
    ['talon', -10, 14, 125],
    ['halberd', 10.5, -14, 140],
    ['breaker', -8, -3.5, 157],
    ['anvil', 9, 17.5, 174],
    ['revenant', -12, 5, 191],
    ['marlin', 11.5, -5.5, 208],
    ['stinger', -4, 19, 226],
    ['kestrel', 1.0, 2.6, 249],
  ];
  return {
    name: 'roster',
    build(ctx) {
      ctx.sky.setPlanet(v3(0.3, -0.12, -0.95), 0.52);
      ctx.sky.setDust(0.7, 320, 0.5);
      // Closing speed is set so the last ship, the Kestrel, sweeps over the lens on the cut.
      const closing = 249 / (duration + 0.02);
      const CAM_SPEED = 55;
      const SHIP_SPEED = CAM_SPEED + closing;
      line.forEach(([id, x, y, ahead], i) => {
        const a = fighter(ctx, id, id, 'hero');
        const phase = i * 1.7;
        a.path = Path3.sample(
          (t, o) => o.set(x + 0.9 * Math.sin(1.1 * t + phase), y + 0.7 * Math.sin(0.9 * t + phase * 1.3), -ahead + SHIP_SPEED * t),
          -1, duration + 2, 0.2
        );
        a.bankGain = 0.02;
        // A lazy roll as each craft passes the lens shows off its plan view.
        const pass = ahead / closing;
        const dirn = x > 0 ? -1 : 1;
        a.roll = (t) => dirn * (0.5 * smoother((t - pass + 0.55) / 0.5) + (id === 'kestrel' ? 0 : 0.25 * Math.sin(1.4 * t + phase)));
        ctx.at(Math.max(0.02, pass - 0.06), () => ctx.event('flyby', { side: isAurora(id) ? 'aurora' : 'obsidian', rank: i }));
      });
      rig = new CamRig(
        new Path3([[-1, 0, -0.6, -CAM_SPEED], [0, 0, 0, 0], [duration, 0.8, 0.5, CAM_SPEED * duration], [duration + 2, 1.2, 0.8, CAM_SPEED * (duration + 2)]]),
        (t, out) => out.set(1.5 * Math.sin(0.7 * t), 3.2 + 1.0 * Math.sin(0.5 * t + 1), CAM_SPEED * t - 200),
        new Spline1([[-1, 23], [0, 24], [duration * 0.45, 34], [duration, 52], [duration + 2, 56]]),
        new Spline1([[-1, 0.03], [0, 0.03], [duration, -0.05], [duration + 2, -0.06]])
      );
      rig.handheld = 0.0028;
    },
    pose(ctx, ts) {
      rig.apply(ctx.camera, ts);
    },
    overlay(o, tf, dur) {
      o.caption('10 PLAYABLE SHIPS', tf, 0.25, dur - 0.18);
    },
  };
}

// ---------------------------------------------------------------------------------------------
// Shot 4: the Stinger's rift mine. Implosion, a held breath, then the ring.
// ---------------------------------------------------------------------------------------------

function riftMine(): FilmScene {
  let rig: CamRig;
  const T_DROP = 0.95;
  const T_PULL = 3 * BEAT;
  const T_BURST = 4 * BEAT;
  const RING_SPEED = 300;
  const mine = new THREE.Vector3();
  let minePath: Path3;
  let pursuers: Actor[] = [];
  return {
    name: 'rift',
    build(ctx) {
      ctx.sky.setPlanet(v3(-0.5, 0.16, -0.85), 0.4);
      ctx.sky.setDust(0.6, 300, 0.5);
      const SPEED = 118;
      const dir = v3(0.42, 0.1, 1).normalize();
      const lead = (t: number, out: THREE.Vector3): THREE.Vector3 =>
        out.set(0, 0, 0).addScaledVector(dir, SPEED * (t - 2.25)).add(_t1.set(6 * Math.sin(1.5 * t), 3.5 * Math.sin(1.1 * t + 0.6), 0));

      const stinger = fighter(ctx, 'stinger', 'stinger', 'hero');
      stinger.path = Path3.sample(lead, -2, 6, 0.15);
      stinger.bankGain = 0.04;
      const sPath = stinger.path;

      // The mine leaves the Stinger's tail and coasts: the pursuers fly straight onto it.
      sPath.pos(T_DROP, _t2);
      sPath.vel(T_DROP, _t3);
      const drop = _t2.clone();
      const coast = _t3.clone().multiplyScalar(0.3);
      minePath = Path3.sample((t, o) => o.copy(drop).addScaledVector(coast, Math.max(0, t - T_DROP) * Math.exp(-Math.max(0, t - T_DROP) * 0.5)), 0, 6, 0.1);
      const mPath = minePath;

      const chasers: Array<[string, ShipId, number, number, number]> = [
        ['dartA', 'dart', 0.36, -10, 3],
        ['kestrelA', 'kestrel', 0.46, 9, -4],
        ['halberdA', 'halberd', 0.58, -3, 8],
        ['dartB', 'dart', 0.68, 14, 6],
      ];
      pursuers = chasers.map(([key, id, lag, ox, oy], i) => {
        const a = fighter(ctx, key, id, 'hero');
        a.path = Path3.sample(
          (t, o) => {
            lead(t - lag, o).add(_t1.set(ox + 3 * Math.sin(1.9 * t + i * 2), oy + 2.5 * Math.sin(1.6 * t + i), 0));
            // The rift drags them in: they lose their line and fall toward the mine.
            const drag = clamp01((t - T_PULL) / (T_BURST - T_PULL));
            return o.lerp(mPath.pos(Math.max(t, T_DROP), _t2), 0.62 * drag * drag);
          },
          -2, 6, 0.1
        );
        a.bankGain = 0.05;
        // Guns hot until the mine takes hold.
        for (let n = 0; n < 12; n++) {
          const tf = -0.25 + n * 0.14 + i * 0.045;
          if (tf > T_PULL - 0.05) break;
          const ex = ctx.rng.signed() * 5, ey = ctx.rng.signed() * 5;
          ctx.at(tf, (t) => {
            if (!a.alive) return;
            a.muzzle(n, _o);
            fireAt(ctx.fx, _o, t, (time, out) => sPath.pos(time, out).add(_t1.set(ex, ey, 0)), { speed: 760, length: 15, width: 0.6, color: AURORA_BOLT, intensity: 7.5, impact: false }, 0.45);
            if (t > 0) ctx.event('laser', { side: 'aurora' });
          });
        }
        return a;
      });

      ctx.at(T_DROP, () => ctx.event('mine_drop'));
      ctx.at(T_PULL, () => {
        minePath.pos(T_BURST, mine);
        ctx.event('implode', { length: T_BURST - T_PULL });
        // Motes of light fall into the rift from all round and arrive together on the burst.
        for (let n = 0; n < 46; n++) {
          ctx.rng.unitVector(_dv);
          const r = 46 + 120 * ctx.rng.next();
          _t1.set(mine.x + _dv.x * r, mine.y + _dv.y * r, mine.z + _dv.z * r);
          const sp = -r / (T_BURST - T_PULL);
          _t2.set(_dv.x * sp, _dv.y * sp, _dv.z * sp);
          ctx.fx.glow(_t1, _t2, 1.1, 0.5, RIFT_CORE, 3.5, T_BURST - T_PULL, 1);
        }
      });
      ctx.at(T_BURST, (t) => {
        minePath.pos(T_BURST, mine);
        ctx.event('rift_burst');
        ctx.fx.glow(mine, null, 6, 46, RIFT_CORE, 9, 0.2, 1, 0, 1.2);
        ctx.fx.glow(mine, null, 24, 170, RIFT, 1.5, 0.8, 0, 0, 1.7);
        // Tilt the rings toward the lens so they read as ellipses, never as edge-on bars.
        _t1.copy(ctx.camera.position).sub(mine).normalize();
        ctx.fx.shock(mine, 2, RING_SPEED * 1.3, 1.3, RIFT_CORE, 6, { flat: true, normal: v3(_t1.x * 0.6 + 0.1, _t1.y * 0.6 + 0.8, _t1.z * 0.6) });
        ctx.fx.shock(mine, 2, RING_SPEED * 0.8, 1.0, RIFT, 4, { flat: true, normal: v3(_t1.x * 0.7 - 0.5, _t1.y * 0.7 + 0.3, _t1.z * 0.7 + 0.3) });
        ctx.fx.sparks(mine, null, 120, 260, RIFT_CORE, 4, 1.1, 0.9);
        ctx.fx.light(mine, RIFT_CORE, 500000, 0.25);
        ctx.fx.field({ x: mine.x, y: mine.y, z: mine.z, strength: 240, radius: 200, t0: T_BURST, t1: T_BURST + 0.3 });
        rig.shake(t, 0.03, 0.5, 9);
        // Each pursuer breaks as the ring reaches it.
        for (const a of pursuers) {
          const d = a.root.position.distanceTo(mine);
          ctx.at(t + 0.02 + d / RING_SPEED, () => {
            _d.copy(a.root.position).sub(mine).normalize();
            shatterActor(ctx.fx, a, { power: 40, push: _d.clone(), flash: 0.7, size: 0.7, tint: RIFT, inherit: 0.12, light: false });
            ctx.event('explosion', { size: 'fighter', near: 0.9 });
          });
        }
      });

      // Camera rides ahead of the Stinger looking back down the chase, then eases off to let the
      // ring fill the frame.
      rig = new CamRig(
        Path3.sample(
          (t, o) => {
            const ease = smoother((t - T_PULL) / 1.1);
            sPath.pos(t + 0.3 + 0.04 * ease, o);
            return o.add(_t1.set(-15 - 3 * ease, 6.5 + 2 * ease, 4));
          },
          -1, 6, 0.1
        ),
        (t, out) => {
          sPath.pos(t - 0.1, _t1);
          minePath.pos(Math.max(t, T_DROP), _t2);
          // Eye goes to the mine while it arms, then comes back to the Stinger for the getaway.
          const toMine = smoother((t - T_DROP - 0.05) / 0.4) * (1 - 0.6 * smoother((t - T_BURST - 0.08) / 0.5));
          return out.copy(_t1).lerp(_t2, 0.4 * toMine);
        },
        new Spline1([[-1, 44], [0, 44], [T_PULL, 42], [T_BURST, 40], [T_BURST + 0.45, 50], [3, 54], [6, 54]]),
        new Spline1([[-1, 0.1], [0, 0.09], [T_BURST, 0.02], [3, -0.06], [6, -0.06]])
      );
      rig.handheld = 0.004;
    },
    pose(ctx, ts) {
      rig.apply(ctx.camera, ts);
    },
    draw(ctx, ts) {
      if (ts < T_DROP || ts >= T_BURST) return;
      minePath.pos(ts, mine);
      const pull = clamp01((ts - T_PULL) / (T_BURST - T_PULL));
      const pulse = 0.75 + 0.25 * Math.sin(ts * 38);
      // Armed mine: a hard violet point; during the pull, light collapses onto it.
      ctx.fx.halo(mine, 2.4 + 1.2 * pulse, RIFT_CORE, 5 * pulse, 1);
      ctx.fx.halo(mine, 9, RIFT, 0.8 * pulse, 0);
      if (pull > 0) {
        const r = 150 * (1 - easeOutCubic(pull)) + 3;
        ctx.fx.halo(mine, r * 2, RIFT, 1.5 * pull, 2);
        ctx.fx.halo(mine, r * 1.3, RIFT_CORE, 1.0 * pull, 2);
        ctx.fx.halo(mine, 6 + 26 * pull, RIFT_CORE, 6 * pull * pull, 1);
      }
    },
    grade(tf) {
      // The held breath: the picture dims and drains toward the mine, then snaps back on the burst.
      const pull = clamp01((tf - T_PULL) / (T_BURST - T_PULL));
      const after = clamp01((tf - T_BURST) / 0.25);
      const dip = tf < T_BURST ? smoother(pull) : 1 - after;
      return { exposure: 0.9 * (1 - 0.42 * dip), saturation: 1.08 - 0.5 * dip, vignette: 0.42 + 0.4 * dip };
    },
    overlay(o, tf) {
      o.caption('FLY EITHER FLEET', tf, 0.2, T_PULL + 0.05, { accent: '#b98cff' });
    },
  };
}

// ---------------------------------------------------------------------------------------------
// Shots 5 and 6: the Citadel. A run down the seam, a lance into the core, and the end of it.
// ---------------------------------------------------------------------------------------------

/** The film builds the Citadel larger than the game does, so the seam run has room to breathe. */
const CITADEL_R = 588;
const CK = CITADEL_R / 420;
const LANCE = new THREE.Color(0.2, 0.82, 1.0);
const LANCE_CORE = new THREE.Color(0.8, 0.97, 1.0);
const CORE_FIRE = new THREE.Color(1.0, 0.5, 0.16);
const CITADEL_TONES = [0x6c6e68, 0x6c6e68, 0x6c6e68, 0xa0a5a9, 0xa0a5a9, 0x54595c, 0x54595c, 0x1b1d22, 0x8b1d1b, 0x8b1d1b].map((h) => new THREE.Color(h));

/**
 * Debris for the Citadel: points on the faces and ledges of both pyramids, on the two decks that
 * face the seam, and through the solid interior, in station-local space.
 */
function citadelCloud(shape: CitadelShape, count: number, rng: Rng): PointCloud {
  const pos = new Float32Array(count * 3);
  const col = new Float32Array(count * 3);
  const steps = shape.steps;
  type Put = (out: THREE.Vector3) => void;
  const parts: Array<{ weight: number; put: Put }> = [];
  const annulus = (outer: number, inner: number, y: number): Put => (out) => {
    let x = 0, z = 0;
    do {
      x = rng.signed() * outer;
      z = rng.signed() * outer;
    } while (Math.abs(x) < inner && Math.abs(z) < inner);
    out.set(x, y, z);
  };
  steps.forEach((s, i) => {
    const hw = s.halfWidth;
    parts.push({
      weight: 8 * hw * (s.yMax - s.yMin),
      put: (out) => {
        const u = rng.signed() * hw;
        const y = lerp(s.yMin, s.yMax, rng.next());
        const face = rng.int(4);
        if (face === 0) out.set(u, y, hw);
        else if (face === 1) out.set(u, y, -hw);
        else if (face === 2) out.set(hw, y, u);
        else out.set(-hw, y, u);
      },
    });
    const inner = i + 1 < steps.length ? steps[i + 1].halfWidth : 0;
    parts.push({ weight: 4 * (hw * hw - inner * inner), put: annulus(hw, inner, s.yMax) });
    // The solid interior, so the cloud is a volume and not a shell.
    parts.push({
      weight: 0.012 * 4 * hw * hw * (s.yMax - s.yMin),
      put: (out) => out.set(rng.signed() * hw, lerp(s.yMin, s.yMax, rng.next()), rng.signed() * hw),
    });
  });
  parts.push({ weight: 4 * shape.baseHalfWidth * shape.baseHalfWidth, put: annulus(shape.baseHalfWidth, shape.coreRadius * 2.6, shape.seamHalfHeight) });
  let total = 0;
  for (const p of parts) total += p.weight;
  const p3 = new THREE.Vector3();
  for (let i = 0; i < count; i++) {
    let pick = rng.next() * total;
    let part = parts[parts.length - 1];
    for (const p of parts) {
      pick -= p.weight;
      if (pick <= 0) {
        part = p;
        break;
      }
    }
    part.put(p3);
    if (rng.next() < 0.5) p3.y = -p3.y;
    pos[i * 3] = p3.x;
    pos[i * 3 + 1] = p3.y;
    pos[i * 3 + 2] = p3.z;
    const tone = CITADEL_TONES[rng.int(CITADEL_TONES.length)];
    const shade = 0.8 + 0.5 * rng.next();
    col[i * 3] = tone.r * shade;
    col[i * 3 + 1] = tone.g * shade;
    col[i * 3 + 2] = tone.b * shade;
  }
  return { pos, col, count };
}

function citadelRun(frames: number): FilmScene {
  const duration = frames / FILM_FPS;
  /** The lance leaves the rail on beat 4 and time stretches around it. */
  const T_REL = 4 * BEAT;
  const SLOW = 0.14;
  const EASE = 0.12;
  const warp = (tf: number): number => {
    if (tf <= T_REL) return tf;
    const u = tf - T_REL;
    const x = clamp01(u / EASE);
    // Integral of a playback rate easing from 1 down to SLOW over EASE seconds.
    const eased = u < EASE ? u - EASE * (x ** 6 - 3 * x ** 5 + 2.5 * x ** 4) : EASE * 0.5;
    return T_REL + SLOW * u + (1 - SLOW) * eased;
  };
  const TS_END = warp(duration);
  const T_HIT = TS_END - 0.006;
  const MOUTH = 300 * CK;
  const SHIELD = 46 * CK;

  let rig: CamRig;
  let tfNow = 0;
  let kPath: Path3;
  let trail = 0;
  let speedShake = 0;
  const torFrom = new THREE.Vector3();
  const torDir = new THREE.Vector3();
  const torHit = new THREE.Vector3();
  let torSpeed = 0;
  const tor = new THREE.Vector3();
  const torAt = (ts: number, out: THREE.Vector3): THREE.Vector3 => out.copy(torFrom).addScaledVector(torDir, torSpeed * clamp01((ts - T_REL) / (T_HIT - T_REL)) * (T_HIT - T_REL));
  const _c1 = new THREE.Vector3();
    const _l1 = new THREE.Vector3();

  return {
    name: 'run',
    warp,
    build(ctx) {
      trail = 0;
      ctx.sky.setPlanet(v3(0.62, 0.5, -0.6), 0.42);
      ctx.sky.setDust(0.55, 260, 0.36);
      const station = citadel(ctx, CITADEL_R);
      station.handle.setCoreExposed(false);

      // The run: in over the lower pyramid's lip, down into the seam, low along the lane.
      const kx = new Spline1([[-1, 12], [0, 7], [0.5, -5], [0.9, 3], [1.3, -6], [T_REL, 0], [T_REL + 0.12, 3], [T_REL + 0.3, 20], [3.2, 120]]);
      const ky = new Spline1([[-1, 110], [0, 58], [0.5, 16], [0.9, -12], [1.2, -21], [T_REL, -20], [T_REL + 0.12, -18], [T_REL + 0.3, -6], [3.2, 16]]);
      const kz = new Spline1([[-1, 1500], [0, 905], [0.45, 645], [0.9, 430], [1.3, 346], [T_REL, 262], [T_REL + 0.3, 208], [3.2, -260]]);
      const base = (t: number, out: THREE.Vector3): THREE.Vector3 => out.set(kx.at(t), ky.at(t), kz.at(t));

      const kestrel: FighterActor = fighter(ctx, 'hero', 'kestrel', 'hero');
      kestrel.path = Path3.sample(base, -1, 3.2, 0.1);
      kestrel.bankGain = 0.05;
      kPath = kestrel.path;

      // Two wingmen ahead of the leader. One will not make it; the other breaks off through the
      // colonnade to draw the fire away.
      const dart = fighter(ctx, 'dart', 'dart', 'hero');
      dart.path = Path3.sample((t, o) => base(t, o).add(_t1.set(-15 + 3 * Math.sin(2.2 * t), 5 + 2 * Math.sin(1.7 * t + 1), -31)), -1, 3.2, 0.1);
      dart.bankGain = 0.05;
      const halberd = fighter(ctx, 'halberd', 'halberd', 'hero');
      halberd.path = Path3.sample(
        (t, o) => base(t, o).add(_t1.set(14 + 2 * Math.sin(1.9 * t + 2) + 118 * smoother((t - 1.38) / 0.5), 3 + 1.5 * Math.sin(1.4 * t), -17)),
        -1, 3.2, 0.1
      );
      halberd.bankGain = 0.05;
      ctx.at(1.55, () => ctx.event('flyby', { side: 'aurora' }));

      // The lance: released from the Kestrel, straight down the lane into the core's shield.
      kPath.pos(T_REL, torFrom);
      torFrom.y -= 1.4;
      torFrom.z -= 2;
      torDir.copy(torFrom).multiplyScalar(-1).normalize();
      torHit.copy(torDir).multiplyScalar(-SHIELD);
      torSpeed = torFrom.distanceTo(torHit) / (T_HIT - T_REL);

      // Interceptors on their tail: never seen, but their fire rakes past the lens all the way in.
      const gunner = (i: number, t: number, out: THREE.Vector3): THREE.Vector3 =>
        base(t - 0.46 - 0.05 * i, out).add(_t1.set(i === 0 ? -10 : 11, 8 - 3 * i, 0));
      const dPath = dart.path;
      for (let n = 0; n < 15; n++) {
        const t0 = 0.22 + n * 0.1 + ctx.rng.next() * 0.03;
        const i = n % 2;
        const ex = ctx.rng.signed() * 9, ey = 3 + ctx.rng.signed() * 6;
        const atDart = n % 3 === 0;
        ctx.at(t0, (t) => {
          gunner(i, t, _o);
          const path = atDart && dart.alive ? dPath : kPath;
          fireAt(ctx.fx, _o, t, (time, out) => path.pos(time, out).add(_t1.set(ex, ey, 0)), { speed: 640, length: 18, width: 0.7, color: OBSIDIAN_BOLT, intensity: 8, impact: false }, 0.5);
          ctx.event('laser', { side: 'obsidian' });
        });
      }
      for (let n = 0; n < 4; n++) {
        const last = n === 3;
        ctx.at(1.1 + n * 0.055, (t) => {
          if (!dart.alive) return;
          gunner(0, t, _o);
          const miss = last ? 0 : 3.5 * (3 - n);
          const tHit = fireAt(ctx.fx, _o, t, (time, out) => dPath.pos(time, out).add(_t1.set(miss, miss * 0.4, 0)), { speed: 700, length: 18, width: 0.7, color: OBSIDIAN_BOLT, intensity: 8 }, last ? 0 : 0.5);
          ctx.event('laser', { side: 'obsidian' });
          if (last) {
            ctx.at(tHit, (th) => {
              shatterActor(ctx.fx, dart, { power: 34, push: v3(0.3, 0.2, -1), flash: 1.1, inherit: 0.8, size: 0.8 });
              rig.shake(th, 0.02, 0.4, 11);
              ctx.event('explosion', { size: 'fighter', near: 0.9 });
            });
          }
        });
      }
      // The Citadel's own guns: down from the face on the way in, then head-on along the lane.
      for (let n = 0; n < 12; n++) {
        const t0 = -0.3 + n * 0.09;
        const sx = n % 2 === 0 ? -1 : 1;
        const from = v3(sx * (70 + 40 * ctx.rng.next()) * CK, (n % 3 === 0 ? -1 : 1) * 58 * CK, MOUTH + 8);
        const ex = ctx.rng.signed() * 14, ey = ctx.rng.signed() * 9;
        ctx.at(t0, (t) => {
          fireAt(ctx.fx, from, t, (time, out) => kPath.pos(time, out).add(_t1.set(ex, ey, 0)), { speed: 560, length: 24, width: 1.1, color: OBSIDIAN_BOLT, intensity: 7, impact: false }, 0.6);
          if (t > 0) ctx.event('laser', { side: 'turret' });
        });
      }
      for (let n = 0; n < 7; n++) {
        const t0 = 0.86 + n * 0.13 + ctx.rng.next() * 0.04;
        const from = v3(ctx.rng.signed() * 26, ctx.rng.signed() * 16, 70 * CK);
        const ex = ctx.rng.signed() * 12, ey = ctx.rng.signed() * 8 + 3;
        ctx.at(t0, (t) => {
          fireAt(ctx.fx, from, t, (time, out) => kPath.pos(time, out).add(_t1.set(ex, ey, 0)), { speed: 520, length: 20, width: 0.9, color: OBSIDIAN_BOLT, intensity: 7, impact: false }, 0.5);
          ctx.event('laser', { side: 'turret' });
        });
      }

      // Camera. Chase rig: above and behind the Kestrel, eyes down the lane. When the lance goes
      // the camera keeps its own momentum in film time while the world slows: it sails over the
      // Kestrel's back, brakes, and lets the lance run on into the core.
      const chasePos = (ts: number, out: THREE.Vector3): THREE.Vector3 => {
        const settle = smoother((ts - 0.15) / 0.85);
        const lift = smoother((ts - (T_REL - 0.5)) / 0.5);
        return kPath.pos(ts - 0.09, out).add(_t1.set(lerp(5, 0, settle), lerp(11, 4.6, settle) + 2.6 * lift, lerp(40, 15, settle)));
      };
      const chaseLook = (ts: number, out: THREE.Vector3): THREE.Vector3 => {
        kPath.pos(ts + 0.03, out);
        return out.set(out.x * 0.55, out.y + 2.4, out.z - 90);
      };
      const p0 = chasePos(T_REL, new THREE.Vector3());
      const v0 = chasePos(T_REL - 0.05, new THREE.Vector3()).sub(p0).multiplyScalar(-1 / 0.05);
      const glide = new Path3([
        [-0.3, p0.x - v0.x * 0.3, p0.y - v0.y * 0.3, p0.z - v0.z * 0.3],
        [-0.15, p0.x - v0.x * 0.15, p0.y - v0.y * 0.15, p0.z - v0.z * 0.15],
        [0, p0.x, p0.y, p0.z],
        [0.5, -3, -9.5, p0.z - 82],
        [1.0, -6.5, -7.5, p0.z - 118],
        [duration - T_REL, -8.5, -6.5, p0.z - 134],
        [duration - T_REL + 0.5, -9, -6.2, p0.z - 139],
      ]);
      const camPos = (ts: number, out: THREE.Vector3): THREE.Vector3 => {
        const u = tfNow - T_REL;
        return u <= 0 ? chasePos(ts, out) : glide.pos(u, out);
      };
      const camLook = (ts: number, out: THREE.Vector3): THREE.Vector3 => {
        const u = tfNow - T_REL;
        chaseLook(ts, out);
        if (u <= 0) return out;
        // Hold the lance and the core together: the eye rides between them.
        torAt(ts, _l1).multiplyScalar(0.55);
        return out.lerp(_l1, smoother(u / 0.7));
      };
      rig = new CamRig({ pos: camPos } as unknown as Path3, camLook, 60, 0);
      rig.handheld = 0.0045;
      rig.shake(0.9, 0.012, 0.5, 13);
      rig.shake(T_REL, 0.009, 0.3, 10);

      // The colonnade: every pylon pair that goes by thumps the camera and cues the mix.
      let prev = 1e9;
      const rows = [270, 210, 150, 90].map((d) => d * CK);
      for (let t = 0; t < T_REL; t += 1 / 240) {
        const z = chasePos(t, _c1).z;
        for (const row of rows) {
          if (prev > row && z <= row) {
            rig.shake(t, 0.0055, 0.16, 15);
            ctx.at(t, () => ctx.event('pylon'));
          }
        }
        if (prev > MOUTH && z <= MOUTH) ctx.at(t, () => ctx.event('seam_enter'));
        prev = z;
      }

      ctx.at(T_REL, () => {
        ctx.event('lance', { length: duration - T_REL });
        ctx.fx.glow(torFrom, null, 3, 9, LANCE_CORE, 8, 0.05, 1);
      });
      ctx.at(T_HIT, () => {
        ctx.event('core_hit');
        ctx.fx.glow(torHit, null, 14, 120, LANCE_CORE, 16, 0.2, 1, 0, 1.2);
      });
    },
    pose(ctx, ts, tf) {
      tfNow = tf;
      const u = tf - T_REL;
      rig.fov = u <= 0 ? lerp(52, 70, smoother((ts - 0.3) / 0.8)) : lerp(70, 58, smoother(u / 1.4));
      kPath.vel(ts, _t2);
      rig.roll = THREE.MathUtils.clamp(-_t2.x * 0.0026, -0.14, 0.14) * (1 - smoother(u / 0.6));
      rig.apply(ctx.camera, ts);
      // Inside the seam the sun is gone: the craft are lit by the core and the lane's own lights.
      ctx.sky.setKey(lerp(0.16, 1, smoother((ctx.camera.position.z - (MOUTH - 40)) / 130)));
      speedShake = ts;
    },
    step(ctx, ts, dt) {
      if (ts < T_REL || ts >= T_HIT) return;
      // The lance sheds a wake of sparks; the rate is per second of scene time, so the wake is
      // just as dense in slow motion.
      trail += dt * 300;
      while (trail >= 1) {
        trail -= 1;
        torAt(ts, _t1);
        ctx.rng.unitVector(_dv);
        _t2.copy(torDir).multiplyScalar(torSpeed * 0.25).add(_t3.set(_dv.x * 9, _dv.y * 9, _dv.z * 9));
        ctx.fx.glow(_t1, _t2, 0.7 + 0.5 * ctx.rng.next(), 0.1, LANCE, 4, 0.07 + 0.09 * ctx.rng.next(), 1);
      }
    },
    draw(ctx, ts) {
      void speedShake;
      if (ts < T_REL || ts >= T_HIT) return;
      torAt(ts, tor);
      const grow = clamp01((ts - T_REL) / 0.03);
      const flick = 1 + 0.1 * drift(ts, 60, 3.3);
      _t1.copy(tor).addScaledVector(torDir, -26 * grow);
      ctx.fx.streak(tor, _t1, LANCE, 7 * flick, 1.7, 1);
      _t1.copy(tor).addScaledVector(torDir, -8 * grow);
      ctx.fx.streak(tor, _t1, LANCE_CORE, 13 * flick, 0.75, 1);
      ctx.fx.halo(tor, 3.0, LANCE_CORE, 10 * flick, 1);
      ctx.fx.halo(tor, 15, LANCE, 1.1, 0);
    },
    samples(tf) {
      return tf < T_REL + 0.35 ? 32 : 16;
    },
    grade(tf, dur) {
      const inside = smoother((tf - 0.8) / 0.4);
      const flash = clamp01((tf - (dur - 0.1)) / 0.1) ** 2;
      return { exposure: lerp(0.9, 1.08, inside), bloomStrength: lerp(0.46, 0.6, inside), fade: flash, fadeColor: 0xeafaff };
    },
    overlay(o, tf) {
      o.caption('DESTROY THE CITADEL', tf, 0.15, T_REL + 0.15, { accent: '#ff6a3a' });
    },
  };
}

function citadelFall(frames: number): FilmScene {
  const duration = frames / FILM_FPS;
  /** One beat of held breath, then it goes on the downbeat. */
  const T_DET = BEAT;
  const FRONT = 600 * CK;
  const MOUTH = 300 * CK;
  const core = new THREE.Vector3(0, 0, 0);
  const UP = v3(0, 1, 0);
  const LANES = [v3(1, 0, 0), v3(-1, 0, 0), v3(0, 0, 1), v3(0, 0, -1)];
  let rig: CamRig;
  let clip: ShockClip;
  return {
    name: 'detonation',
    build(ctx) {
      ctx.sky.setPlanet(v3(-0.74, 0.08, -0.66), 0.46);
      ctx.sky.setDust(0.5, 1200, 2.2);
      const station: CitadelActor = citadel(ctx, CITADEL_R);
      station.handle.setCoreExposed(true);
      const coreGroup = station.handle.reactorCore.mesh;
      coreGroup.visible = true;
      clip = ctx.cached('clip', () => installShockClip(station.root));
      clip.origin.copy(core);
      clip.radius.value = 0;
      clip.glow.value = 0;
      const cloud = ctx.cached('cloud', () => citadelCloud(station.shape, 17000, new Rng(4242)));

      const camPath = new Path3([
        [-0.5, 1118, 360, 2040],
        [0, 1135, 367, 2075],
        [T_DET, 1146, 372, 2096],
        [1.2, 1205, 402, 2205],
        [2.2, 1300, 440, 2380],
        [3, 1370, 466, 2510],
      ]);
      rig = new CamRig(
        camPath,
        (t, out) => out.set(0, 18 - 10 * smoother(t / 2), 0),
        new Spline1([[-0.5, 40], [0, 39.5], [T_DET, 38.5], [1.1, 43], [2.2, 49], [3, 51]]),
        new Spline1([[-0.5, -0.03], [0, -0.025], [2.2, 0.03], [3, 0.04]])
      );
      rig.handheld = 0.0022;

      // The Kestrel comes out of the lane mouth flat out and passes the lens just ahead of the blast.
      const kestrel = fighter(ctx, 'hero', 'kestrel', 'hero');
      const T_PASS = 1.82;
      camPath.pos(T_PASS, _t1);
      const pass = _t1.clone().add(v3(-20, -9, 0));
      const out0 = v3(3, -14, MOUTH + 150);
      const dir = pass.clone().sub(out0).multiplyScalar(1 / T_PASS);
      kestrel.path = new Path3([
        [-0.4, out0.x - dir.x * 0.4, out0.y - dir.y * 0.4, out0.z - dir.z * 0.4],
        [0, out0.x, out0.y, out0.z],
        [T_PASS * 0.5, out0.x + dir.x * T_PASS * 0.5 - 26, out0.y + dir.y * T_PASS * 0.5 + 16, out0.z + dir.z * T_PASS * 0.5],
        [T_PASS, pass.x, pass.y, pass.z],
        [T_PASS + 0.8, pass.x + dir.x * 0.8 + 10, pass.y + dir.y * 0.8 - 6, pass.z + dir.z * 0.8],
      ]);
      kestrel.bankGain = 0.02;
      kestrel.plume = 1.6;
      kestrel.roll = (t) => Math.PI * 2 * smoother((t - T_PASS + 0.75) / 0.9);
      ctx.at(T_PASS - 0.1, () => ctx.event('flyby', { side: 'aurora', fast: true }));

      ctx.at(0, () => ctx.event('core_breach', { length: T_DET }));
      ctx.at(T_DET, (t) => {
        ctx.event('explosion', { size: 'citadel' });
        coreGroup.visible = false;
        detonate(ctx.fx, station.root, cloud, { origin: core, shockSpeed: FRONT, power: 60, brickScale: 8.5, life: 7, scatter: 0.6, hot: 0.5, spread: 1.3, chunks: 0.1 });
        ctx.fx.glow(core, null, 90, 760, WHITE_HOT, 14, 0.42, 1, 0, 1.3);
        ctx.fx.glow(core, null, 320, 2000, EMBER, 1.0, 1.7, 0, 0, 1.6);
        ctx.fx.glow(core, null, 220, 1000, CORE_FIRE, 2.0, 2.4, 0, 0, 1.2);
        ctx.fx.shock(core, 40, 3600, 2.1, WHITE_HOT, 3.4, { flat: true, normal: UP });
        ctx.fx.shock(core, 40, 2300, 2.5, EMBER, 2.2, { flat: true, normal: v3(0.06, 1, 0.03) });
        ctx.fx.sparks(core, null, 260, 1500, EMBER, 5, 1.6, 7);
        ctx.fx.light(core, WHITE_HOT, 3.2e6, 0.4);
        rig.shake(t, 0.012, 0.5, 8);
        // The ring crosses the camera's range: the big jolt.
        rig.shake(t + 0.6, 0.034, 0.7, 9);
        ctx.at(t + 0.6, () => ctx.event('shockwave'));
        void t;
      });
      // Secondary detonations, each as the front reaches it.
      for (let i = 0; i < 18; i++) {
        const k = ctx.rng.int(cloud.count);
        const at = v3(cloud.pos[k * 3], cloud.pos[k * 3 + 1], cloud.pos[k * 3 + 2]);
        const when = T_DET + at.length() / FRONT;
        const size = 50 + 70 * ctx.rng.next();
        ctx.at(when, () => {
          ctx.fx.glow(at, null, size * 0.5, size * 2.4, WHITE_HOT, 7, 0.22, 1, 0, 1.3);
          ctx.fx.glow(at, null, size, size * 3.6, EMBER, 1.8, 0.8, 0, 0, 1.7);
          ctx.fx.sparks(at, null, 22, 520, EMBER, 4, 1.0, 5);
        });
      }
      // A handful of bricks thrown straight at the lens, for depth: they tumble past in the last second.
      for (let i = 0; i < 46; i++) {
        const arrive = T_DET + 0.85 + 0.95 * ctx.rng.next();
        const leave = T_DET + 0.2 + 0.2 * ctx.rng.next();
        ctx.rng.unitVector(_dv);
        const from = v3(_dv.x * 260, _dv.y * 260, Math.abs(_dv.z) * 260);
        camPath.pos(arrive, _t1);
        let ox = 0, oy = 0;
        do {
          ox = ctx.rng.signed() * 150;
          oy = ctx.rng.signed() * 170;
        } while (Math.hypot(ox, oy) < 26);
        const to = _t1.clone().add(v3(ox, oy, ctx.rng.signed() * 30));
        const vel = to.sub(from).multiplyScalar(1 / (arrive - leave));
        const tone = CITADEL_TONES[ctx.rng.int(CITADEL_TONES.length)];
        const scale = 1.5 + 2.2 * ctx.rng.next();
        const heat = ctx.rng.next() < 0.4 ? 1.5 : 0;
        ctx.at(leave, () => {
          ctx.fx.brick({ x: from.x, y: from.y, z: from.z, vx: vel.x, vy: vel.y, vz: vel.z, scale, r: tone.r * 1.2, g: tone.g * 1.2, b: tone.b * 1.2, life: 4, heat, spin: 2 + 4 * ctx.rng.next() });
        });
      }
    },
    step(_ctx, ts, dt) {
      const since = ts + dt - T_DET;
      if (since > 0) {
        clip.radius.value = since * FRONT;
        clip.glow.value = 2.6 * Math.exp(-since * 0.9);
      } else {
        clip.radius.value = 0;
        clip.glow.value = 0;
      }
    },
    pose(ctx, ts) {
      rig.apply(ctx.camera, ts);
    },
    draw(ctx, ts) {
      // The breach: the core's fire finds the four lanes and jets from every mouth.
      const out = easeOutCubic(ts / 0.4);
      const env = ts < T_DET ? 0.35 + 0.65 * out : Math.exp(-(ts - T_DET) * 5);
      if (ts < 0 || env < 0.01) return;
      const flick = 1 + 0.15 * drift(ts, 24, 7.7);
      for (const lane of LANES) {
        _t1.copy(lane).multiplyScalar(MOUTH - 24);
        _t2.copy(lane).multiplyScalar(MOUTH + 90 + 760 * out);
        ctx.fx.streak(_t1, _t2, CORE_FIRE, 5 * env * flick, 44, 1);
        ctx.fx.streak(_t1, _t2, WHITE_HOT, 7 * env * flick, 15, 1);
        ctx.fx.halo(_t1, 190, CORE_FIRE, 1.6 * env * flick, 0);
      }
    },
    samples(tf) {
      return tf > 1.25 ? 24 : 0;
    },
    grade(tf, dur) {
      const open = Math.max(0, 1 - tf / 0.13) ** 2;
      const since = tf - T_DET;
      const flash = since >= 0 ? 2.2 * Math.exp(-since * 6) : 0;
      const close = clamp01((tf - (dur - 0.24)) / 0.24) ** 2;
      return {
        exposure: 0.9 * (1 + flash) * (since < 0 ? 0.92 : 1),
        bloomStrength: 0.46 + 0.3 * Math.exp(-Math.max(0, since) * 3) * (since >= 0 ? 1 : 0),
        fade: Math.max(open, 0.97 * close),
        fadeColor: close > 0 ? 0xfff3e2 : 0xeafaff,
      };
    },
  };
}

export function buildTimeline(only: string[] | null): TimelineEntry[] {
  const all: TimelineEntry[] = [
    { scene: dogfight({ name: 'dogfight', startTime: OPEN_AT, endCard: false }), frames: CUTS[1] - CUTS[0] },
    { scene: fleetClash(), frames: CUTS[2] - CUTS[1] },
    { scene: roster(CUTS[3] - CUTS[2]), frames: CUTS[3] - CUTS[2] },
    { scene: riftMine(), frames: CUTS[4] - CUTS[3] },
    { scene: citadelRun(CUTS[5] - CUTS[4]), frames: CUTS[5] - CUTS[4] },
    { scene: citadelFall(CUTS[6] - CUTS[5]), frames: CUTS[6] - CUTS[5] },
    { scene: dogfight({ name: 'endcard', startTime: OPEN_AT - (CUTS[7] - CUTS[6]) / FILM_FPS, endCard: true }), frames: CUTS[7] - CUTS[6] },
  ];
  return only ? all.filter((e) => only.includes(e.scene.name)) : all;
}
