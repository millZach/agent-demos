// V2 Living World Entities:
// - 7 Zero-Clipping Subway Trains (4/5/6 Green, A/C/E Blue, 42nd St S-Shuttle) with Real Safe Yard Bounds
// - Continuous CLOSED-LOOP NYC Traffic (Ring Highway, Midtown Grid Loops & Brooklyn Bridge Loop — ZERO vanishing!)
// - Continuous River-Loop Vessels (Hudson -> Battery -> East River -> Bridges!)
// - Wildlife Mobs on Minecraft Wilderness, Grand Central Commuters, Clouds, Sunbeams & Cutaway Overlays
import * as THREE from '../vendor/three.module.js';
import {
  WORLD_X, WORLD_Z, STREET_Y, WATER_Y, SUBWAY_FLOOR_Y,
  RING_ROAD, LANDMARKS, SUBWAY,
} from './config.js';
import { mulberry32 } from './noise.js';
import { createSunbeamMaterial } from './shaders.js';

function buildSubwayCar(lineHex) {
  const g = new THREE.Group();
  const bodyMat = new THREE.MeshStandardMaterial({ color: 0xd0d7e0, emissive: 0x1e2630, emissiveIntensity: 0.45, metalness: 0.25, roughness: 0.36 });
  const roofMat = new THREE.MeshStandardMaterial({ color: 0x868f9c, emissive: 0x121820, emissiveIntensity: 0.35, metalness: 0.2, roughness: 0.5 });
  const stripeMat = new THREE.MeshStandardMaterial({ color: lineHex, emissive: lineHex, emissiveIntensity: 0.35, roughness: 0.3 });
  const winMat = new THREE.MeshBasicMaterial({ color: 0xffe8b8 });
  const darkMat = new THREE.MeshStandardMaterial({ color: 0x20242a, roughness: 0.8 });

  // Car width 2.1 fits strictly inside [trackCenter - 1.05 .. trackCenter + 1.05]!
  const shell = new THREE.Mesh(new THREE.BoxGeometry(2.1, 2.7, 7.4), bodyMat);
  shell.position.y = 1.85;
  g.add(shell);

  const roof = new THREE.Mesh(new THREE.BoxGeometry(1.98, 0.26, 7.3), roofMat);
  roof.position.y = 3.3;
  g.add(roof);
  for (const az of [-2.0, 2.0]) {
    const ac = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.22, 1.3), darkMat);
    ac.position.set(0, 3.5, az);
    g.add(ac);
  }
  for (const sx of [-1.07, 1.07]) {
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.42, 7.35), stripeMat);
    stripe.position.set(sx, 1.35, 0);
    g.add(stripe);
    for (const wz of [-2.4, -0.8, 0.8, 2.4]) {
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.82, 1.12), winMat);
      win.position.set(sx, 2.22, wz);
      g.add(win);
    }
  }
  for (const bz of [-2.3, 2.3]) {
    const bog = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.55, 1.5), darkMat);
    bog.position.set(0, 0.35, bz);
    g.add(bog);
  }
  return g;
}

function buildTrain(lineHex, cars = 4) {
  const root = new THREE.Group();
  const spacing = 7.8;
  for (let i = 0; i < cars; i++) {
    const car = buildSubwayCar(lineHex);
    car.position.z = (i - (cars - 1) / 2) * spacing;
    root.add(car);
  }
  const frontZ = -((cars - 1) / 2) * spacing - 3.75;
  const backZ = ((cars - 1) / 2) * spacing + 3.75;
  const hlMat = new THREE.MeshBasicMaterial({ color: 0xfff8dc });
  const tlMat = new THREE.MeshBasicMaterial({ color: 0xff2634 });
  for (const hx of [-0.66, 0.66]) {
    const hl = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.22, 0.14), hlMat);
    hl.position.set(hx, 1.15, frontZ);
    root.add(hl);
    const tl = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.18, 0.14), tlMat);
    tl.position.set(hx, 1.15, backZ);
    root.add(tl);
  }
  const coneGeo = new THREE.ConeGeometry(2.4, 15, 12, 1, true);
  coneGeo.rotateX(-Math.PI / 2);
  coneGeo.translate(0, 0, -7.5);
  const cone = new THREE.Mesh(coneGeo, new THREE.MeshBasicMaterial({
    color: 0xffecc0, transparent: true, opacity: 0.11, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  }));
  cone.position.set(0, 1.35, frontZ);
  root.add(cone);

  const bullet = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.64, 0.12), new THREE.MeshBasicMaterial({ color: lineHex }));
  bullet.position.set(0, 2.7, frontZ);
  root.add(bullet);

  return { group: root, halfLen: (cars * spacing) * 0.5 };
}

function makeVehicleMesh(kind) {
  const g = new THREE.Group();
  const isBus = kind === 'bus';
  const isTaxi = kind === 'taxi';
  const bodyCol = isTaxi ? 0xf5c028 : isBus ? 0xeaf0f6 : [0x38506e, 0x9e3434, 0xd8dce0, 0x262b32][Math.floor(Math.random() * 4)];
  const w = isBus ? 1.4 : 1.0;
  const h = isBus ? 1.5 : 0.7;
  const l = isBus ? 4.2 : 2.05;

  const base = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, l),
    new THREE.MeshStandardMaterial({ color: bodyCol, roughness: 0.35, metalness: 0.35 })
  );
  base.position.y = h * 0.5 + 0.25;
  g.add(base);

  if (isBus) {
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(w + 0.04, 0.28, l + 0.04), new THREE.MeshBasicMaterial({ color: 0x1d68c4 }));
    stripe.position.y = 0.62;
    g.add(stripe);
  } else {
    const cab = new THREE.Mesh(
      new THREE.BoxGeometry(w * 0.88, 0.44, l * 0.56),
      new THREE.MeshStandardMaterial({ color: isTaxi ? 0xf5c028 : 0x1f2836, roughness: 0.2, metalness: 0.5 })
    );
    cab.position.set(0, h + 0.4, -0.05);
    g.add(cab);
    if (isTaxi) {
      const sign = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.14, 0.2), new THREE.MeshBasicMaterial({ color: 0xfff0a8 }));
      sign.position.set(0, h + 0.68, 0);
      g.add(sign);
    }
  }
  const hl = new THREE.Mesh(new THREE.BoxGeometry(w * 0.72, 0.15, 0.08), new THREE.MeshBasicMaterial({ color: 0xfff4cf }));
  hl.position.set(0, 0.48, -l * 0.5 - 0.02);
  g.add(hl);
  const tl = new THREE.Mesh(new THREE.BoxGeometry(w * 0.72, 0.15, 0.08), new THREE.MeshBasicMaterial({ color: 0xff2b36 }));
  tl.position.set(0, 0.48, l * 0.5 + 0.02);
  g.add(tl);
  return g;
}

function makeMinecraftMob(kind) {
  const g = new THREE.Group();
  const bodyCol = kind === 'sheep' ? 0xf4f2ec : kind === 'pig' ? 0xf2a8ad : 0xffffff;
  const headCol = kind === 'sheep' ? 0xdecbb8 : kind === 'pig' ? 0xf2a8ad : 0xffe49c;
  const s = kind === 'chicken' ? 0.55 : 1.0;
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.75 * s, 0.65 * s, 1.05 * s), new THREE.MeshStandardMaterial({ color: bodyCol, roughness: 0.9 }));
  body.position.y = 0.65 * s; g.add(body);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.5 * s, 0.48 * s, 0.52 * s), new THREE.MeshStandardMaterial({ color: headCol, roughness: 0.85 }));
  head.position.set(0, 0.85 * s, -0.62 * s); g.add(head);
  for (const lx of [-0.22 * s, 0.22 * s]) {
    for (const lz of [-0.35 * s, 0.35 * s]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.2 * s, 0.38 * s, 0.2 * s), new THREE.MeshStandardMaterial({ color: headCol, roughness: 0.9 }));
      leg.position.set(lx, 0.19 * s, lz); g.add(leg);
    }
  }
  return g;
}

// Helper to sample exact distance along a closed polyline loop (cars NEVER teleport!)
function buildClosedLoop(points) {
  const pts = points.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
  const segLen = [];
  let total = 0;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % pts.length];
    const d = a.distanceTo(b);
    segLen.push(d);
    total += d;
  }
  return {
    pts,
    segLen,
    total,
    sample(dist, outPos, outDir) {
      let d = ((dist % total) + total) % total;
      for (let i = 0; i < pts.length; i++) {
        const l = segLen[i];
        if (d <= l || i === pts.length - 1) {
          const a = pts[i];
          const b = pts[(i + 1) % pts.length];
          const t = l > 0.0001 ? d / l : 0;
          outPos.lerpVectors(a, b, t);
          outDir.subVectors(b, a).normalize();
          return;
        }
        d -= l;
      }
    },
  };
}

export class WorldEntities {
  constructor(scene, world) {
    this.scene = scene;
    this.world = world;
    this.rng = mulberry32(42027);
    this.group = new THREE.Group();
    this.scene.add(this.group);

    this.trains = [];
    this.vehicles = [];
    this.vessels = [];
    this.mobs = [];
    this.pedestrians = [];
    this.smokeParticles = [];
    this.dustPoints = null;
    this.sunbeamMats = [];
    this.cloudGroup = new THREE.Group();
    this.chunkOverlay = null;
    this.subwayOverlay = null;
    this._tmpP = new THREE.Vector3();
    this._tmpD = new THREE.Vector3();

    this.buildSubwayTrains();
    this.buildClosedLoopTraffic();
    this.buildRiverLoopVessels();
    this.buildWildlifeAndPedestrians();
    this.buildClouds();
    this.buildGrandCentralSunbeams();
    this.buildParticles();
    this.buildDiagnosticOverlays();
  }

  buildSubwayTrains() {
    const y = SUBWAY_FLOOR_Y + 1.05;
    // Green Line 4/5/6 (4-car trains, halfLen = 15.6, safe range Z = 64..424, tunnels open 44..444!)
    const greenStops = [76, 146, 262, 334, 408];
    const mk = (id, label, color, hex, axis, fixedX, fixedZ, pos, dir, min, max, stops, cars = 4, speed = 22) => {
      const t = buildTrain(hex, cars);
      this.group.add(t.group);
      this.trains.push({ id, label, color, axis, fixedX, fixedZ, y, pos, dir, min, max, speed, stops, dwell: 0, lastStop: -1, mesh: t.group, halfLen: t.halfLen });
    };

    mk('4-south', '4 Express · Wall St', '#00933C', 0x00933C, 'z', SUBWAY.greenXSouth, 0, 250, 1, SUBWAY.greenSafeMin, SUBWAY.greenSafeMax, greenStops, 4, 22);
    mk('5-north', '5 Express · 110th St', '#00933C', 0x00933C, 'z', SUBWAY.greenXNorth, 0, 355, -1, SUBWAY.greenSafeMin, SUBWAY.greenSafeMax, greenStops, 4, 22);
    mk('6-local', '6 Local · Grand Central', '#00933C', 0x00933C, 'z', SUBWAY.greenXSouth, 0, 118, 1, SUBWAY.greenSafeMin, SUBWAY.greenSafeMax, greenStops, 4, 19);

    // Blue Line A/C/E (tunnels open 66..442, safe range 86..422!)
    const blueStops = [98, 180, 262, 350, 408];
    mk('A-south', 'A Express · WTC', '#2850AD', 0x2850AD, 'z', SUBWAY.blueXSouth, 0, 290, 1, SUBWAY.blueSafeMin, SUBWAY.blueSafeMax, blueStops, 4, 21);
    mk('E-north', 'E Local · Columbus Cir', '#2850AD', 0x2850AD, 'z', SUBWAY.blueXNorth, 0, 370, -1, SUBWAY.blueSafeMin, SUBWAY.blueSafeMax, blueStops, 4, 20);
    mk('C-local', 'C Local · 110th St', '#2850AD', 0x2850AD, 'z', SUBWAY.blueXNorth, 0, 145, -1, SUBWAY.blueSafeMin, SUBWAY.blueSafeMax, blueStops, 4, 18);

    // 42nd St S-Shuttle (2-car train, halfLen = 7.8, chamber X = 197..263, safe range 208..252!)
    mk('S-shuttle', 'S Shuttle · 42nd St', '#7b8186', 0x889096, 'x', 0, SUBWAY.shuttleZ, 230, 1, SUBWAY.shuttleSafeMin, SUBWAY.shuttleSafeMax, [208, 252], 2, 16);
  }

  buildClosedLoopTraffic() {
    const roadY = STREET_Y + 1.02;
    // 1. Full Manhattan Perimeter Ring Highway — Outer Counter-Clockwise Lane (FDR North -> Harlem West -> West Side South -> Battery East!)
    const ringOuter = buildClosedLoop([
      [RING_ROAD.eastX + 1.3, roadY, RING_ROAD.southZ + 1.3],
      [RING_ROAD.eastX + 1.3, roadY, RING_ROAD.northZ - 1.3],
      [RING_ROAD.westX - 1.3, roadY, RING_ROAD.northZ - 1.3],
      [RING_ROAD.westX - 1.3, roadY, RING_ROAD.southZ + 1.3],
    ]);
    // 2. Full Manhattan Perimeter Ring Highway — Inner Clockwise Lane
    const ringInner = buildClosedLoop([
      [RING_ROAD.westX + 1.3, roadY, RING_ROAD.southZ - 1.3],
      [RING_ROAD.westX + 1.3, roadY, RING_ROAD.northZ + 1.3],
      [RING_ROAD.eastX - 1.3, roadY, RING_ROAD.northZ + 1.3],
      [RING_ROAD.eastX - 1.3, roadY, RING_ROAD.southZ - 1.3],
    ]);
    // 3. Midtown Crosstown Rectangle Loop (57th/190 -> Lexington/304 -> 14th/334 -> 8th/166!)
    const midtownLoop = buildClosedLoop([
      [167.2, roadY, 191.2],
      [305.2, roadY, 191.2],
      [305.2, roadY, 332.8],
      [167.2, roadY, 332.8],
    ]);
    // 4. Lower Manhattan / FiDi Rectangle Loop (14th/334 -> FDR/322 -> Battery/434 -> 10th/166!)
    const downtownLoop = buildClosedLoop([
      [165.0, roadY, 335.2],
      [320.8, roadY, 335.2],
      [320.8, roadY, 432.8],
      [165.0, roadY, 432.8],
    ]);
    // 5. East Midtown/Downtown Loop (6th Ave <-> Lexington Ave, clear of Washington Sq & Grand Central!)
    const aveLoop = buildClosedLoop([
      [237.2, roadY, 215.2],
      [305.2, roadY, 215.2],
      [305.2, roadY, 381.0],
      [237.2, roadY, 381.0],
    ]);
    // 6. Central Park West -> 59th St -> 11th Ave -> 110th Loop (Southbound/Northbound!)
    const westLoop = buildClosedLoop([
      [164.8, roadY, 188.8],
      [164.8, roadY, 41.2],
      [145.2, roadY, 41.2],
      [145.2, roadY, 188.8],
    ]);
    // 7. Upper East Side Loop (FDR -> 110th -> 3rd Ave -> 59th)
    const eastLoop = buildClosedLoop([
      [302.8, roadY, 188.8],
      [302.8, roadY, 41.2],
      [320.8, roadY, 41.2],
      [320.8, roadY, 188.8],
    ]);

    const loopConfigs = [
      [ringOuter, 12, 13.5],
      [ringInner, 10, 12.8],
      [midtownLoop, 10, 9.8],
      [downtownLoop, 8, 9.5],
      [aveLoop, 6, 8.8],
      [westLoop, 4, 10.5],
      [eastLoop, 4, 10.5],
    ];

    let idx = 0;
    for (const [loop, count, baseSpeed] of loopConfigs) {
      for (let i = 0; i < count; i++) {
        const kind = (idx % 7 === 0) ? 'bus' : (idx % 3 === 0 ? 'car' : 'taxi');
        const mesh = makeVehicleMesh(kind);
        this.group.add(mesh);
        this.vehicles.push({
          loop,
          dist: (i / count) * loop.total,
          speed: baseSpeed * (kind === 'bus' ? 0.78 : (0.94 + (idx % 3) * 0.08)),
          mesh,
        });
        idx++;
      }
    }
  }

  buildRiverLoopVessels() {
    // Full unbroken harbor loop: down Hudson -> around Battery Park -> up East River under all 3 bridges -> clear around NE corner!
    const harborLoop = buildClosedLoop([
      [111, WATER_Y + 0.85, 80],
      [111, WATER_Y + 0.85, 476],
      [352, WATER_Y + 0.85, 476],
      [352, WATER_Y + 0.85, 16],
      [111, WATER_Y + 0.85, 16],
    ]);

    // Iconic Orange Staten Island Ferry!
    const ferry = new THREE.Group();
    const fHull = new THREE.Mesh(new THREE.BoxGeometry(4.0, 1.35, 12.0), new THREE.MeshStandardMaterial({ color: 0xec681e, roughness: 0.45 }));
    fHull.position.set(0, 0.65, 0); ferry.add(fHull);
    const fDeck = new THREE.Mesh(new THREE.BoxGeometry(3.3, 1.65, 8.6), new THREE.MeshStandardMaterial({ color: 0xf6f6f0, roughness: 0.5 }));
    fDeck.position.set(0, 2.0, 0); ferry.add(fDeck);
    const fBridge = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.9, 2.3), new THREE.MeshStandardMaterial({ color: 0x1e2c3e, roughness: 0.25 }));
    fBridge.position.set(0, 3.2, 0); ferry.add(fBridge);
    const fGlow = new THREE.Mesh(new THREE.BoxGeometry(3.38, 0.5, 7.6), new THREE.MeshBasicMaterial({ color: 0xffe4a0 }));
    fGlow.position.set(0, 2.05, 0); ferry.add(fGlow);
    this.group.add(ferry);
    this.vessels.push({ mesh: ferry, loop: harborLoop, dist: 240, speed: 6.2 });

    // Sailboat cruising the same harbor channel opposite side!
    const boat = new THREE.Group();
    const bHull = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.6, 3.8), new THREE.MeshStandardMaterial({ color: 0xe6e0d4, roughness: 0.45 }));
    bHull.position.set(0, 0.35, 0); boat.add(bHull);
    const bMast = new THREE.Mesh(new THREE.BoxGeometry(0.16, 4.6, 0.16), new THREE.MeshStandardMaterial({ color: 0x8b6a48 }));
    bMast.position.set(0, 2.6, 0); boat.add(bMast);
    const bSail = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.4, 2.2), new THREE.MeshStandardMaterial({ color: 0xfcfaf2, roughness: 0.8 }));
    bSail.position.set(0, 2.9, 0.8); boat.add(bSail);
    this.group.add(boat);
    this.vessels.push({ mesh: boat, loop: harborLoop, dist: 720, speed: 4.5 });
  }

  buildWildlifeAndPedestrians() {
    const rng = this.rng;
    const mobSpecs = [
      ['sheep', 62, 242], ['sheep', 66, 250], ['sheep', 72, 286],
      ['pig', 58, 294], ['pig', 76, 232],
      ['chicken', 64, 272], ['chicken', 54, 256],
    ];
    for (const [kind, mx, mz] of mobSpecs) {
      const m = makeMinecraftMob(kind);
      const gy = this.world.heightMap[mz * WORLD_X + mx] || 22;
      m.position.set(mx + 0.5, gy + 1.0, mz + 0.5);
      this.group.add(m);
      this.mobs.push({ mesh: m, homeX: mx + 0.5, homeZ: mz + 0.5, y: gy + 1.0, phase: rng() * 6.28, radius: 4.0, speed: 0.45 + rng() * 0.35 });
    }

    // Commuters strolling inside expanded Grand Central Main Concourse!
    const clothes = [0x263242, 0x7c3832, 0x2c5642, 0x9e7a3c, 0x3b4860, 0xc2b6a4];
    for (let i = 0; i < 24; i++) {
      const p = new THREE.Mesh(new THREE.BoxGeometry(0.45, 1.35, 0.35), new THREE.MeshStandardMaterial({ color: clothes[i % clothes.length], roughness: 0.8 }));
      const px = 256 + rng() * 32;
      const pz = 250 + rng() * 24;
      p.position.set(px, 18.68, pz);
      this.group.add(p);
      this.pedestrians.push({ mesh: p, x0: px, z0: pz, y: 18.68, dx: (rng() - 0.5) * 16, dz: (rng() - 0.5) * 12, phase: rng() * 6.28, speed: 0.16 + rng() * 0.16 });
    }
  }

  buildClouds() {
    const rng = this.rng;
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffe4be, emissiveIntensity: 0.22, roughness: 0.95, transparent: true, opacity: 0.85 });
    this.cloudMat = mat;
    for (let i = 0; i < 34; i++) {
      const c = new THREE.Mesh(new THREE.BoxGeometry(22 + rng() * 34, 3.6 + rng() * 2.4, 14 + rng() * 24), mat);
      c.position.set(rng() * (WORLD_X + 80) - 40, 162 + rng() * 18, rng() * (WORLD_Z + 60) - 30);
      this.cloudGroup.add(c);
    }
    this.group.add(this.cloudGroup);
  }

  buildGrandCentralSunbeams() {
    const beamMat = createSunbeamMaterial(0xffe1a2, 0.16);
    this.sunbeamMats.push(beamMat);
    const { x1, z0, z1, floorY } = LANDMARKS.grandCentral;
    const midZ = Math.floor((z0 + z1) / 2);

    for (const wz of [z0 + 9, midZ, z1 - 9]) {
      const geo = new THREE.PlaneGeometry(6.4, 28);
      const b1 = new THREE.Mesh(geo, beamMat);
      b1.position.set(x1 - 12, floorY + 9.0, wz + 0.5);
      b1.rotation.z = -0.62;
      this.group.add(b1);

      const b2 = new THREE.Mesh(geo, beamMat);
      b2.position.set(x1 - 12, floorY + 9.0, wz + 0.5);
      b2.rotation.z = -0.62;
      b2.rotation.y = Math.PI / 2;
      this.group.add(b2);
    }

    const valleyMat = createSunbeamMaterial(0xffdfa8, 0.05);
    this.sunbeamMats.push(valleyMat);
    for (const [bx, bz] of [[44, 260], [66, 274]]) {
      const shaft = new THREE.Mesh(new THREE.PlaneGeometry(11, 52), valleyMat);
      shaft.position.set(bx, 48, bz);
      shaft.rotation.z = -0.58;
      this.group.add(shaft);
    }
  }

  buildParticles() {
    const rng = this.rng;
    const smokeMat = new THREE.MeshBasicMaterial({ color: 0xe8e8ee, transparent: true, opacity: 0.42, depthWrite: false });
    const smokeGeo = new THREE.BoxGeometry(0.95, 0.95, 0.95);
    const sources = [
      [190, 17.5, 240], // Times Sq steam vent
      [266, 17.5, 284], // Grand Central / 42nd St steam
      [230, 17.5, 412], // Wall St steam
    ];
    for (const [sx, sy, sz] of sources) {
      for (let i = 0; i < 6; i++) {
        const m = new THREE.Mesh(smokeGeo, smokeMat);
        m.position.set(sx, sy + i * 1.6, sz);
        this.group.add(m);
        this.smokeParticles.push({ mesh: m, sx, sy, sz, age: (i / 6) * 5.0, life: 5.0 });
      }
    }
    const count = 280;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      if (i < 140) {
        pos[i * 3] = 252 + rng() * 40;
        pos[i * 3 + 1] = 19 + rng() * 16;
        pos[i * 3 + 2] = 246 + rng() * 34;
      } else {
        pos[i * 3] = 28 + rng() * 68;
        pos[i * 3 + 1] = 20 + rng() * 24;
        pos[i * 3 + 2] = 220 + rng() * 100;
      }
    }
    const dg = new THREE.BufferGeometry();
    dg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.dustPoints = new THREE.Points(dg, new THREE.PointsMaterial({ color: 0xffe4a8, size: 0.14, transparent: true, opacity: 0.45, depthWrite: false, blending: THREE.AdditiveBlending }));
    this.group.add(this.dustPoints);
  }

  buildDiagnosticOverlays() {
    const pts = [];
    for (let x = 16; x <= WORLD_X; x += 32) {
      pts.push(x, 16, 16, x, 16, WORLD_Z - 16);
      pts.push(x, 16, 260, x, 144, 260);
    }
    for (let z = 16; z <= WORLD_Z; z += 32) pts.push(16, 16, z, WORLD_X - 16, 16, z);
    for (let y = 16; y <= 144; y += 16) {
      pts.push(136, y, 240, 330, y, 240);
    }
    const cg = new THREE.BufferGeometry();
    cg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    this.chunkOverlay = new THREE.LineSegments(cg, new THREE.LineBasicMaterial({ color: 0x38f2ff, transparent: true, opacity: 0.48, depthWrite: false }));
    this.chunkOverlay.visible = false;
    this.scene.add(this.chunkOverlay);

    this.subwayOverlay = new THREE.Group();
    const mkLine = (points, hex) => new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color: hex, transparent: true, opacity: 0.92 }));
    this.subwayOverlay.add(mkLine([new THREE.Vector3(SUBWAY.greenCenterX, 13.5, SUBWAY.greenZ0), new THREE.Vector3(SUBWAY.greenCenterX, 13.5, SUBWAY.greenZ1)], 0x20ff78));
    this.subwayOverlay.add(mkLine([new THREE.Vector3(SUBWAY.blueCenterX, 13.5, SUBWAY.blueZ0), new THREE.Vector3(SUBWAY.blueCenterX, 13.5, SUBWAY.blueZ1)], 0x4ca2ff));
    this.subwayOverlay.add(mkLine([new THREE.Vector3(SUBWAY.shuttleX0, 13.5, SUBWAY.shuttleZ), new THREE.Vector3(SUBWAY.shuttleX1, 13.5, SUBWAY.shuttleZ)], 0xffffff));
    for (const st of SUBWAY.stations) {
      const beacon = new THREE.Mesh(
        new THREE.CylinderGeometry(0.28, 0.28, 16, 10),
        new THREE.MeshBasicMaterial({ color: st.color, transparent: true, opacity: 0.24, depthWrite: false, blending: THREE.AdditiveBlending })
      );
      beacon.position.set(st.x, 17, st.z);
      this.subwayOverlay.add(beacon);
    }
    this.subwayOverlay.visible = false;
    this.scene.add(this.subwayOverlay);
  }

  getDynamicPointLights() {
    const pos = [];
    const col = [];
    const rad = [];
    const idxs = [0, 1, 3, 4];
    for (const i of idxs) {
      const tr = this.trains[i];
      if (!tr) continue;
      if (tr.axis === 'z') pos.push(new THREE.Vector3(tr.fixedX, tr.y + 1.8, tr.pos + tr.dir * (tr.halfLen + 0.5)));
      else pos.push(new THREE.Vector3(tr.pos + tr.dir * (tr.halfLen + 0.5), tr.y + 1.8, tr.fixedZ));
      col.push(new THREE.Vector3(3.8, 3.3, 2.3));
      rad.push(26.0);
    }
    // Grand Central core warm pool
    pos.push(new THREE.Vector3(272, 24.5, 263));
    col.push(new THREE.Vector3(2.8, 2.1, 1.2));
    rad.push(32.0);
    // Waterfall cave diamond/torch glint in Minecraft wilderness
    pos.push(new THREE.Vector3(31, 23.5, 266));
    col.push(new THREE.Vector3(2.2, 1.6, 0.85));
    rad.push(22.0);
    return { pos, col, rad };
  }

  update(dt, time, nightFactor) {
    // Update Subway Trains cleanly strictly inside [tr.min, tr.max]!
    for (const tr of this.trains) {
      if (tr.dwell > 0) {
        tr.dwell = Math.max(0, tr.dwell - dt);
      } else {
        let spd = tr.speed;
        for (const s of tr.stops) {
          const d = (s - tr.pos) * tr.dir;
          if (d > 0 && d < 10) spd = Math.max(4.5, tr.speed * (d / 10));
          if (d >= 0 && d < 0.75 && tr.lastStop !== s) {
            tr.pos = s; tr.dwell = 2.4; tr.lastStop = s; break;
          }
        }
        if (tr.dwell <= 0) {
          tr.pos += tr.dir * spd * dt;
          if (tr.pos >= tr.max) { tr.pos = tr.max; tr.dir = -1; tr.lastStop = -1; tr.dwell = 1.6; }
          if (tr.pos <= tr.min) { tr.pos = tr.min; tr.dir = 1; tr.lastStop = -1; tr.dwell = 1.6; }
        }
      }
      if (tr.axis === 'z') {
        tr.mesh.position.set(tr.fixedX, tr.y, tr.pos);
        tr.mesh.rotation.y = tr.dir > 0 ? Math.PI : 0;
      } else {
        tr.mesh.position.set(tr.pos, tr.y, tr.fixedZ);
        tr.mesh.rotation.y = tr.dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      }
    }

    // Update Closed-Loop City Traffic (zero disappearing / zero teleporting!)
    for (const v of this.vehicles) {
      v.dist = (v.dist + v.speed * dt) % v.loop.total;
      v.loop.sample(v.dist, this._tmpP, this._tmpD);
      v.mesh.position.copy(this._tmpP);
      v.mesh.rotation.y = Math.atan2(-this._tmpD.x, -this._tmpD.z);
    }

    // Update Closed-Loop Harbor Vessels
    for (const v of this.vessels) {
      v.dist = (v.dist + v.speed * dt) % v.loop.total;
      v.loop.sample(v.dist, this._tmpP, this._tmpD);
      v.mesh.position.set(this._tmpP.x, this._tmpP.y + Math.sin(time * 1.6 + v.dist) * 0.08, this._tmpP.z);
      v.mesh.rotation.y = Math.atan2(-this._tmpD.x, -this._tmpD.z);
    }

    for (const m of this.mobs) {
      const a = time * m.speed + m.phase;
      const nx = m.homeX + Math.sin(a) * m.radius;
      const nz = m.homeZ + Math.cos(a * 0.72) * m.radius;
      m.mesh.rotation.y = Math.atan2(-(nx - m.mesh.position.x), -(nz - m.mesh.position.z));
      m.mesh.position.set(nx, m.y + Math.abs(Math.sin(time * 3.8 + m.phase)) * 0.06, nz);
    }

    for (const p of this.pedestrians) {
      const s = Math.sin(time * p.speed + p.phase) * 0.5 + 0.5;
      p.mesh.position.set(p.x0 + p.dx * s, p.y + Math.abs(Math.sin(time * 6.5 + p.phase)) * 0.06, p.z0 + p.dz * s);
    }

    this.cloudGroup.position.x = Math.sin(time * 0.008) * 22;
    if (this.cloudMat) {
      this.cloudMat.color.setHex(nightFactor > 0.6 ? 0x2a3650 : 0xffffff);
      this.cloudMat.emissive.setHex(nightFactor > 0.6 ? 0x162238 : 0xffdfae);
      this.cloudMat.emissiveIntensity = nightFactor > 0.6 ? 0.12 : 0.28;
    }

    for (const m of this.sunbeamMats) {
      m.uniforms.uTime.value = time;
      m.uniforms.uOpacity.value = (m === this.sunbeamMats[0] ? 0.16 : 0.05) * (1.0 - nightFactor * 0.85);
    }

    for (const sp of this.smokeParticles) {
      sp.age = (sp.age + dt) % sp.life;
      const t = sp.age / sp.life;
      sp.mesh.position.set(sp.sx + Math.sin(time * 0.7 + t * 5) * t * 1.4, sp.sy + t * 8.5, sp.sz + t * 1.1);
      const s = 0.6 + t * 1.45;
      sp.mesh.scale.set(s, s, s);
    }
    if (this.dustPoints) {
      this.dustPoints.position.y = Math.sin(time * 0.5) * 0.5;
      this.dustPoints.position.x = Math.cos(time * 0.35) * 0.3;
    }
  }
}
