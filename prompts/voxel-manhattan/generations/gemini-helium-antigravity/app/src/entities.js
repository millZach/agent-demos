// Living World Entities: Working MTA Subway Trains, City Traffic, Harbor Vessels,
// Minecraft Mobs, Pedestrians, Volumetric Sunbeams, Voxel Clouds, Smoke/Steam & Chunk Wireframes
import * as THREE from '../vendor/three.module.js';
import {
  WORLD_X, WORLD_Z, STREET_Y, WATER_Y, SUBWAY_FLOOR_Y,
  AVENUES_X, STREETS_Z, LANDMARKS, SUBWAY,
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

  // Main stainless car body (fits inside tunnel clearance cleanly!)
  const shell = new THREE.Mesh(new THREE.BoxGeometry(2.3, 2.7, 7.6), bodyMat);
  shell.position.y = 1.85;
  g.add(shell);

  // Roof cap + AC pods
  const roof = new THREE.Mesh(new THREE.BoxGeometry(2.15, 0.28, 7.5), roofMat);
  roof.position.y = 3.3;
  g.add(roof);
  for (const az of [-2.0, 2.0]) {
    const ac = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.24, 1.4), darkMat);
    ac.position.set(0, 3.5, az);
    g.add(ac);
  }

  // Colored MTA line stripe along both flanks
  for (const sx of [-1.17, 1.17]) {
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.42, 7.55), stripeMat);
    stripe.position.set(sx, 1.35, 0);
    g.add(stripe);
    // Warm glowing passenger windows!
    for (const wz of [-2.5, -0.85, 0.85, 2.5]) {
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.82, 1.15), winMat);
      win.position.set(sx, 2.22, wz);
      g.add(win);
    }
  }

  // Bogie wheel undercarriage
  for (const bz of [-2.4, 2.4]) {
    const bog = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.55, 1.6), darkMat);
    bog.position.set(0, 0.35, bz);
    g.add(bog);
  }
  return g;
}

function buildTrain(lineHex, cars = 4) {
  const root = new THREE.Group();
  const spacing = 8.0;
  for (let i = 0; i < cars; i++) {
    const car = buildSubwayCar(lineHex);
    car.position.z = (i - (cars - 1) / 2) * spacing;
    root.add(car);
  }
  // Bright front headlights & red taillights!
  const frontZ = -((cars - 1) / 2) * spacing - 3.85;
  const backZ = ((cars - 1) / 2) * spacing + 3.85;
  const hlMat = new THREE.MeshBasicMaterial({ color: 0xfff8dc });
  const tlMat = new THREE.MeshBasicMaterial({ color: 0xff2634 });
  for (const hx of [-0.72, 0.72]) {
    const hl = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.24, 0.14), hlMat);
    hl.position.set(hx, 1.15, frontZ);
    root.add(hl);
    const tl = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.20, 0.14), tlMat);
    tl.position.set(hx, 1.15, backZ);
    root.add(tl);
  }
  // Subtle additive volumetric headlight beam cone projecting forward inside dark tunnels!
  const coneGeo = new THREE.ConeGeometry(2.8, 16, 12, 1, true);
  coneGeo.rotateX(-Math.PI / 2);
  coneGeo.translate(0, 0, -8);
  const coneMat = new THREE.MeshBasicMaterial({
    color: 0xffecc0, transparent: true, opacity: 0.11, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const cone = new THREE.Mesh(coneGeo, coneMat);
  cone.position.set(0, 1.35, frontZ);
  root.add(cone);

  // Illuminated line route bullet above front windshield
  const bullet = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.68, 0.12), new THREE.MeshBasicMaterial({ color: lineHex }));
  bullet.position.set(0, 2.7, frontZ);
  root.add(bullet);

  return { group: root, length: cars * spacing };
}

function makeVehicleMesh(kind) {
  const g = new THREE.Group();
  const isBus = kind === 'bus';
  const isTaxi = kind === 'taxi';
  const bodyCol = isTaxi ? 0xf5c028 : isBus ? 0xeaf0f6 : [0x38506e, 0x9e3434, 0xd8dce0, 0x262b32][Math.floor(Math.random() * 4)];
  const w = isBus ? 1.45 : 1.05;
  const h = isBus ? 1.55 : 0.72;
  const l = isBus ? 4.4 : 2.1;

  const base = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, l),
    new THREE.MeshStandardMaterial({ color: bodyCol, roughness: 0.35, metalness: 0.35 })
  );
  base.position.y = h * 0.5 + 0.25;
  g.add(base);

  if (isBus) {
    const stripe = new THREE.Mesh(
      new THREE.BoxGeometry(w + 0.04, 0.3, l + 0.04),
      new THREE.MeshBasicMaterial({ color: 0x1d68c4 })
    );
    stripe.position.y = 0.65;
    g.add(stripe);
  } else {
    const cab = new THREE.Mesh(
      new THREE.BoxGeometry(w * 0.88, 0.45, l * 0.56),
      new THREE.MeshStandardMaterial({ color: isTaxi ? 0xf5c028 : 0x1f2836, roughness: 0.2, metalness: 0.5 })
    );
    cab.position.set(0, h + 0.42, -0.05);
    g.add(cab);
    if (isTaxi) {
      const sign = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.16, 0.22), new THREE.MeshBasicMaterial({ color: 0xfff0a8 }));
      sign.position.set(0, h + 0.7, 0);
      g.add(sign);
    }
  }
  const hl = new THREE.Mesh(new THREE.BoxGeometry(w * 0.75, 0.16, 0.08), new THREE.MeshBasicMaterial({ color: 0xfff4cf }));
  hl.position.set(0, 0.5, -l * 0.5 - 0.02);
  g.add(hl);
  const tl = new THREE.Mesh(new THREE.BoxGeometry(w * 0.75, 0.16, 0.08), new THREE.MeshBasicMaterial({ color: 0xff2b36 }));
  tl.position.set(0, 0.5, l * 0.5 + 0.02);
  g.add(tl);
  return g;
}

function makeMinecraftMob(kind) {
  const g = new THREE.Group();
  const bodyCol = kind === 'sheep' ? 0xf4f2ec : kind === 'pig' ? 0xf2a8ad : 0xffffff;
  const headCol = kind === 'sheep' ? 0xdecbb8 : kind === 'pig' ? 0xf2a8ad : 0xffe49c;
  const s = kind === 'chicken' ? 0.55 : 1.0;
  const body = new THREE.Mesh(
    new THREE.BoxGeometry(0.75 * s, 0.65 * s, 1.05 * s),
    new THREE.MeshStandardMaterial({ color: bodyCol, roughness: 0.9 })
  );
  body.position.y = 0.65 * s;
  g.add(body);
  const head = new THREE.Mesh(
    new THREE.BoxGeometry(0.5 * s, 0.48 * s, 0.52 * s),
    new THREE.MeshStandardMaterial({ color: headCol, roughness: 0.85 })
  );
  head.position.set(0, 0.85 * s, -0.62 * s);
  g.add(head);
  for (const lx of [-0.22 * s, 0.22 * s]) {
    for (const lz of [-0.35 * s, 0.35 * s]) {
      const leg = new THREE.Mesh(
        new THREE.BoxGeometry(0.2 * s, 0.38 * s, 0.2 * s),
        new THREE.MeshStandardMaterial({ color: headCol, roughness: 0.9 })
      );
      leg.position.set(lx, 0.19 * s, lz);
      g.add(leg);
    }
  }
  return g;
}

export class WorldEntities {
  constructor(scene, world) {
    this.scene = scene;
    this.world = world;
    this.rng = mulberry32(42026);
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

    this.buildSubwayTrains();
    this.buildTraffic();
    this.buildVessels();
    this.buildMobsAndPedestrians();
    this.buildClouds();
    this.buildGrandCentralSunbeams();
    this.buildParticles();
    this.buildDiagnosticOverlays();
  }

  buildSubwayTrains() {
    // Realistic looping stations along each line
    const y = SUBWAY_FLOOR_Y + 1.05;

    // 1. Green Line 4/5/6 Southbound (X=210.5) & Northbound (X=206.5)
    const greenStops = [80, 176, 228, 288];
    const gSouth = buildTrain(0x00933C, 4);
    gSouth.group.rotation.y = Math.PI; // faces +Z
    this.group.add(gSouth.group);
    this.trains.push({
      id: '4-south', label: '4 Express · Downtown', color: '#00933C', axis: 'z',
      fixedX: 210.5, fixedZ: 0, y, pos: 168, dir: 1, min: 76, max: 292,
      speed: 20, stops: greenStops, dwell: 0, lastStop: -1, mesh: gSouth.group,
    });

    const gNorth = buildTrain(0x00933C, 4);
    gNorth.group.rotation.y = 0; // faces -Z
    this.group.add(gNorth.group);
    this.trains.push({
      id: '5-north', label: '5 Express · Uptown', color: '#00933C', axis: 'z',
      fixedX: 206.5, fixedZ: 0, y, pos: 248, dir: -1, min: 76, max: 292,
      speed: 20, stops: greenStops, dwell: 0, lastStop: -1, mesh: gNorth.group,
    });

    // 2. Blue Line A/C/E Southbound (X=142.5) & Northbound (X=138.5)
    const blueStops = [112, 174, 244, 284];
    const bSouth = buildTrain(0x2850AD, 4);
    bSouth.group.rotation.y = Math.PI;
    this.group.add(bSouth.group);
    this.trains.push({
      id: 'A-south', label: 'A Express · WTC', color: '#2850AD', axis: 'z',
      fixedX: 142.5, fixedZ: 0, y, pos: 198, dir: 1, min: 108, max: 288,
      speed: 19, stops: blueStops, dwell: 0, lastStop: -1, mesh: bSouth.group,
    });

    const bNorth = buildTrain(0x2850AD, 4);
    bNorth.group.rotation.y = 0;
    this.group.add(bNorth.group);
    this.trains.push({
      id: 'E-north', label: 'E Local · Columbus Cir', color: '#2850AD', axis: 'z',
      fixedX: 138.5, fixedZ: 0, y, pos: 266, dir: -1, min: 108, max: 288,
      speed: 19, stops: blueStops, dwell: 0, lastStop: -1, mesh: bNorth.group,
    });

    // 3. Iconic 42nd St S-Shuttle crosstown link (Times Sq <-> Grand Central!)
    const shuttle = buildTrain(0x889096, 2);
    shuttle.group.rotation.y = -Math.PI / 2;
    this.group.add(shuttle.group);
    this.trains.push({
      id: 'S-shuttle', label: 'S Shuttle · 42nd St Crosstown', color: '#7b8186', axis: 'x',
      fixedX: 0, fixedZ: SUBWAY.shuttleZ + 0.5, y, pos: 168, dir: 1, min: 152, max: 196,
      speed: 16, stops: [152, 196], dwell: 0, lastStop: -1, mesh: shuttle.group,
    });
  }

  buildTraffic() {
    const rng = this.rng;
    // Avenue vehicles
    for (let i = 0; i < 20; i++) {
      const av = AVENUES_X[i % AVENUES_X.length];
      const dir = i % 2 === 0 ? 1 : -1;
      const laneX = av + (dir > 0 ? 1.2 : -1.2);
      const kind = i % 6 === 0 ? 'bus' : i % 3 === 0 ? 'car' : 'taxi';
      const mesh = makeVehicleMesh(kind);
      mesh.rotation.y = dir > 0 ? Math.PI : 0;
      const z = 132 + rng() * 170;
      mesh.position.set(laneX, STREET_Y + 1.02, z);
      this.group.add(mesh);
      this.vehicles.push({ axis: 'z', pos: z, fixed: laneX, dir, min: 126, max: 306, speed: (kind === 'bus' ? 6.5 : 9.5 + rng() * 4.5), mesh });
    }
    // Crosstown street taxis
    for (let i = 0; i < 10; i++) {
      const sz = STREETS_Z[i % STREETS_Z.length];
      const dir = i % 2 === 0 ? 1 : -1;
      const mesh = makeVehicleMesh(i % 4 === 0 ? 'car' : 'taxi');
      mesh.rotation.y = dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      const x = 118 + rng() * 116;
      mesh.position.set(x, STREET_Y + 1.02, sz + (dir > 0 ? 1.1 : -1.1));
      this.group.add(mesh);
      this.vehicles.push({ axis: 'x', pos: x, fixed: sz + (dir > 0 ? 1.1 : -1.1), dir, min: 112, max: 238, speed: 7.5 + rng() * 4, mesh });
    }
  }

  buildVessels() {
    // Vibrant orange Staten Island-style Ferry gliding on the Hudson River!
    const ferry = new THREE.Group();
    const hull = new THREE.Mesh(new THREE.BoxGeometry(3.8, 1.3, 11.5), new THREE.MeshStandardMaterial({ color: 0xec681e, roughness: 0.45 }));
    hull.position.y = 0.65;
    ferry.add(hull);
    const deck = new THREE.Mesh(new THREE.BoxGeometry(3.2, 1.6, 8.2), new THREE.MeshStandardMaterial({ color: 0xf6f6f0, roughness: 0.5 }));
    deck.position.y = 2.0;
    ferry.add(deck);
    const bridge = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.9, 2.2), new THREE.MeshStandardMaterial({ color: 0x1e2c3e, roughness: 0.25 }));
    bridge.position.y = 3.2;
    ferry.add(bridge);
    const glow = new THREE.Mesh(new THREE.BoxGeometry(3.26, 0.5, 7.2), new THREE.MeshBasicMaterial({ color: 0xffe4a0 }));
    glow.position.y = 2.05;
    ferry.add(glow);
    ferry.position.set(88, WATER_Y + 0.85, 250);
    this.group.add(ferry);
    this.vessels.push({ mesh: ferry, x: 88, z: 250, minZ: 90, maxZ: 325, speed: 5.2, dir: -1 });

    // Sailboat cruising the East River near Brooklyn Bridge!
    const boat = new THREE.Group();
    const bHull = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.6, 3.6), new THREE.MeshStandardMaterial({ color: 0xe6e0d4, roughness: 0.45 }));
    bHull.position.y = 0.35;
    boat.add(bHull);
    const mast = new THREE.Mesh(new THREE.BoxGeometry(0.16, 4.4, 0.16), new THREE.MeshStandardMaterial({ color: 0x8b6a48 }));
    mast.position.y = 2.5;
    boat.add(mast);
    const sail = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.2, 2.1), new THREE.MeshStandardMaterial({ color: 0xfcfaf2, roughness: 0.8 }));
    sail.position.set(0, 2.8, 0.8);
    boat.add(sail);
    boat.position.set(260, WATER_Y + 0.85, 290);
    this.group.add(boat);
    this.vessels.push({ mesh: boat, x: 260, z: 290, minZ: 180, maxZ: 332, speed: 3.6, dir: -1 });
  }

  buildMobsAndPedestrians() {
    const rng = this.rng;
    // Grazing classic Minecraft mobs on the starter meadow!
    const mobSpecs = [
      ['sheep', 44, 212], ['sheep', 49, 206], ['sheep', 35, 195],
      ['pig', 46, 198], ['pig', 32, 209],
      ['chicken', 42, 202], ['chicken', 47, 215],
    ];
    for (const [kind, mx, mz] of mobSpecs) {
      const m = makeMinecraftMob(kind);
      const gy = this.world.heightMap[mz * WORLD_X + mx] || 24;
      m.position.set(mx + 0.5, gy + 1.0, mz + 0.5);
      this.group.add(m);
      this.mobs.push({ mesh: m, homeX: mx + 0.5, homeZ: mz + 0.5, y: gy + 1.0, phase: rng() * 6.28, radius: 3.2, speed: 0.5 + rng() * 0.4 });
    }

    // Commuters inside Grand Central Main Concourse!
    const clothes = [0x263242, 0x7c3832, 0x2c5642, 0x9e7a3c, 0x3b4860, 0xc2b6a4];
    for (let i = 0; i < 18; i++) {
      const p = new THREE.Mesh(
        new THREE.BoxGeometry(0.45, 1.35, 0.35),
        new THREE.MeshStandardMaterial({ color: clothes[i % clothes.length], roughness: 0.8 })
      );
      const px = 191 + rng() * 26;
      const pz = 163 + rng() * 21;
      p.position.set(px, 18.68, pz);
      this.group.add(p);
      this.pedestrians.push({
        mesh: p, x0: px, z0: pz, y: 18.68,
        dx: (rng() - 0.5) * 14, dz: (rng() - 0.5) * 12,
        phase: rng() * 6.28, speed: 0.16 + rng() * 0.16,
      });
    }
  }

  buildClouds() {
    // Iconic flat-bottomed sunlit volumetric Minecraft voxel clouds high over the skyline!
    const rng = this.rng;
    const mat = new THREE.MeshStandardMaterial({
      color: 0xffffff, emissive: 0xffe4be, emissiveIntensity: 0.22,
      roughness: 0.95, metalness: 0.0, transparent: true, opacity: 0.86,
    });
    this.cloudMat = mat;
    for (let i = 0; i < 24; i++) {
      const w = 18 + rng() * 26;
      const d = 12 + rng() * 20;
      const h = 3.2 + rng() * 2.2;
      const c = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
      c.position.set(rng() * (WORLD_X + 60) - 30, 148 + rng() * 16, rng() * (WORLD_Z + 40) - 20);
      this.cloudGroup.add(c);
    }
    this.group.add(this.cloudGroup);
  }

  buildGrandCentralSunbeams() {
    // Dramatic golden volumetric sunbeams slanting straight through Grand Central's triple arched windows!
    const beamMat = createSunbeamMaterial(0xffe1a2, 0.16);
    this.sunbeamMats.push(beamMat);
    const { x0, x1, z0, z1, floorY } = LANDMARKS.grandCentral;
    const midZ = Math.floor((z0 + z1) / 2);

    for (const wz of [z0 + 8, midZ, z1 - 8]) {
      const geo = new THREE.PlaneGeometry(5.8, 25);
      const beam = new THREE.Mesh(geo, beamMat);
      beam.position.set(x1 - 10, floorY + 8.5, wz + 0.5);
      beam.rotation.z = -0.62;
      this.group.add(beam);

      const beam2 = new THREE.Mesh(geo, beamMat);
      beam2.position.set(x1 - 10, floorY + 8.5, wz + 0.5);
      beam2.rotation.z = -0.62;
      beam2.rotation.y = Math.PI / 2;
      this.group.add(beam2);
    }

    // Subtle aerial golden shafts above the Minecraft valley overlook!
    const valleyMat = createSunbeamMaterial(0xffdfa8, 0.055);
    this.sunbeamMats.push(valleyMat);
    for (const [bx, bz] of [[34, 208], [50, 200]]) {
      const sGeo = new THREE.PlaneGeometry(9, 44);
      const shaft = new THREE.Mesh(sGeo, valleyMat);
      shaft.position.set(bx, 42, bz);
      shaft.rotation.z = -0.58;
      this.group.add(shaft);
    }
  }

  buildParticles() {
    const rng = this.rng;
    // Cottage chimney smoke + Manhattan steam vent puffs
    const smokeMat = new THREE.MeshBasicMaterial({ color: 0xe8e8ee, transparent: true, opacity: 0.42, depthWrite: false });
    const smokeGeo = new THREE.BoxGeometry(0.95, 0.95, 0.95);
    const sources = [
      [LANDMARKS.minecraftValley.cottageX - 2.5, 34.5, LANDMARKS.minecraftValley.cottageZ + 3.5],
      [146, 17.5, 162], // Times Sq steam vent
      [196, 17.5, 194], // Grand Central / 42nd St steam
      [172, 17.5, 290], // Wall St steam
    ];
    for (const [sx, sy, sz] of sources) {
      for (let i = 0; i < 6; i++) {
        const m = new THREE.Mesh(smokeGeo, smokeMat);
        m.position.set(sx, sy + i * 1.6, sz);
        this.group.add(m);
        this.smokeParticles.push({ mesh: m, sx, sy, sz, age: (i / 6) * 5.0, life: 5.0 });
      }
    }

    // Golden floating dust motes shimmering inside Grand Central & Minecraft meadow!
    const count = 260;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      if (i < 130) {
        // Grand Central interior motes
        pos[i * 3] = 188 + rng() * 32;
        pos[i * 3 + 1] = 19 + rng() * 14;
        pos[i * 3 + 2] = 160 + rng() * 30;
      } else {
        // Minecraft meadow motes
        pos[i * 3] = 24 + rng() * 44;
        pos[i * 3 + 1] = 24 + rng() * 16;
        pos[i * 3 + 2] = 186 + rng() * 48;
      }
    }
    const dg = new THREE.BufferGeometry();
    dg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.dustPoints = new THREE.Points(
      dg,
      new THREE.PointsMaterial({ color: 0xffe4a8, size: 0.14, transparent: true, opacity: 0.45, depthWrite: false, blending: THREE.AdditiveBlending })
    );
    this.group.add(this.dustPoints);
  }

  buildDiagnosticOverlays() {
    // 1. Live 16x16x16 Minecraft Chunk Grid Overlay (toggled in "How It Works" chapter!)
    const pts = [];
    for (let x = 16; x <= WORLD_X; x += 32) {
      pts.push(x, 16, 16, x, 16, WORLD_Z - 16);
      pts.push(x, 16, 180, x, 128, 180);
    }
    for (let z = 16; z <= WORLD_Z; z += 32) {
      pts.push(16, 16, z, WORLD_X - 16, 16, z);
    }
    for (let y = 16; y <= 112; y += 16) {
      pts.push(104, y, 160, 246, y, 160);
      pts.push(104, y, 160, 104, y, 224);
      pts.push(246, y, 160, 246, y, 224);
    }
    const cg = new THREE.BufferGeometry();
    cg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    this.chunkOverlay = new THREE.LineSegments(
      cg,
      new THREE.LineBasicMaterial({ color: 0x38f2ff, transparent: true, opacity: 0.55, depthWrite: false })
    );
    this.chunkOverlay.visible = false;
    this.scene.add(this.chunkOverlay);

    // 2. Glowing Underground Subway Route Spine Tubes (revealed during X-Ray Cutaway!)
    this.subwayOverlay = new THREE.Group();
    const mkLine = (points, hex) => {
      const g = new THREE.BufferGeometry().setFromPoints(points);
      return new THREE.Line(g, new THREE.LineBasicMaterial({ color: hex, transparent: true, opacity: 0.92 }));
    };
    this.subwayOverlay.add(mkLine([
      new THREE.Vector3(208.5, 13.5, SUBWAY.greenZ0),
      new THREE.Vector3(208.5, 13.5, SUBWAY.greenZ1),
    ], 0x20ff78));
    this.subwayOverlay.add(mkLine([
      new THREE.Vector3(140.5, 13.5, SUBWAY.blueZ0),
      new THREE.Vector3(140.5, 13.5, SUBWAY.blueZ1),
    ], 0x4ca2ff));
    this.subwayOverlay.add(mkLine([
      new THREE.Vector3(140.5, 13.5, SUBWAY.shuttleZ + 0.5),
      new THREE.Vector3(208.5, 13.5, SUBWAY.shuttleZ + 0.5),
    ], 0xffffff));
    // Vertical glowing station marker beacons in X-Ray mode!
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
    // Feed moving subway train headlights + Grand Central warm glow + Minecraft cottage hearth into voxel shaders!
    const pos = [];
    const col = [];
    const rad = [];

    // 4 moving subway headlights!
    for (let i = 0; i < 4; i++) {
      const tr = this.trains[i];
      if (!tr) continue;
      if (tr.axis === 'z') {
        const noseZ = tr.pos + tr.dir * 16.5;
        pos.push(new THREE.Vector3(tr.fixedX, tr.y + 1.8, noseZ));
      } else {
        pos.push(new THREE.Vector3(tr.pos + tr.dir * 9.0, tr.y + 1.8, tr.fixedZ));
      }
      col.push(new THREE.Vector3(3.6, 3.1, 2.2));
      rad.push(24.0);
    }
    // 5th light: Grand Central Main Concourse brass clock chandelier core
    pos.push(new THREE.Vector3(204, 24.5, 175));
    col.push(new THREE.Vector3(2.4, 1.85, 1.05));
    rad.push(28.0);
    // 6th light: Minecraft starter cottage porch lantern
    pos.push(new THREE.Vector3(LANDMARKS.minecraftValley.cottageX + 5.5, 26.5, LANDMARKS.minecraftValley.cottageZ + 0.5));
    col.push(new THREE.Vector3(2.4, 1.55, 0.72));
    rad.push(18.0);

    return { pos, col, rad };
  }

  update(dt, time, nightFactor) {
    // Update Subway Trains with realistic station dwell pauses!
    for (const tr of this.trains) {
      if (tr.dwell > 0) {
        tr.dwell = Math.max(0, tr.dwell - dt);
      } else {
        // Gentle braking near upcoming station!
        let spd = tr.speed;
        for (const s of tr.stops) {
          const d = (s - tr.pos) * tr.dir;
          if (d > 0 && d < 9) spd = Math.max(4.5, tr.speed * (d / 9));
          if (d >= 0 && d < 0.7 && tr.lastStop !== s) {
            tr.pos = s;
            tr.dwell = 2.4;
            tr.lastStop = s;
            break;
          }
        }
        if (tr.dwell <= 0) {
          tr.pos += tr.dir * spd * dt;
          if (tr.pos >= tr.max) { tr.pos = tr.max; tr.dir = -1; tr.lastStop = -1; }
          if (tr.pos <= tr.min) { tr.pos = tr.min; tr.dir = 1; tr.lastStop = -1; }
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

    // Update Manhattan street traffic
    for (const v of this.vehicles) {
      v.pos += v.dir * v.speed * dt;
      if (v.pos > v.max) v.pos = v.min;
      if (v.pos < v.min) v.pos = v.max;
      if (v.axis === 'z') v.mesh.position.set(v.fixed, STREET_Y + 1.02, v.pos);
      else v.mesh.position.set(v.pos, STREET_Y + 1.02, v.fixed);
    }

    // Update Harbor vessels
    for (const v of this.vessels) {
      v.z += v.dir * v.speed * dt;
      if (v.z < v.minZ) v.z = v.maxZ;
      if (v.z > v.maxZ) v.z = v.minZ;
      v.mesh.position.set(v.x, WATER_Y + 0.85 + Math.sin(time * 1.6 + v.x) * 0.08, v.z);
    }

    // Update grazing Minecraft mobs
    for (const m of this.mobs) {
      const a = time * m.speed + m.phase;
      const nx = m.homeX + Math.sin(a) * m.radius;
      const nz = m.homeZ + Math.cos(a * 0.72) * m.radius;
      m.mesh.rotation.y = Math.atan2(-(nx - m.mesh.position.x), -(nz - m.mesh.position.z));
      m.mesh.position.set(nx, m.y + Math.abs(Math.sin(time * 3.8 + m.phase)) * 0.06, nz);
    }

    // Update Grand Central pedestrians
    for (const p of this.pedestrians) {
      const s = Math.sin(time * p.speed + p.phase) * 0.5 + 0.5;
      p.mesh.position.set(p.x0 + p.dx * s, p.y + Math.abs(Math.sin(time * 6.5 + p.phase)) * 0.06, p.z0 + p.dz * s);
    }

    // Drift voxel clouds slowly east-west
    this.cloudGroup.position.x = Math.sin(time * 0.008) * 18;
    if (this.cloudMat) {
      this.cloudMat.color.setHex(nightFactor > 0.6 ? 0x2a3650 : 0xffffff);
      this.cloudMat.emissive.setHex(nightFactor > 0.6 ? 0x162238 : 0xffdfae);
      this.cloudMat.emissiveIntensity = nightFactor > 0.6 ? 0.12 : 0.28;
    }

    // Animate Grand Central sunbeams & chimney/steam puffs
    for (const m of this.sunbeamMats) {
      m.uniforms.uTime.value = time;
      m.uniforms.uOpacity.value = (m === this.sunbeamMats[0] ? 0.16 : 0.055) * (1.0 - nightFactor * 0.85);
    }

    for (const sp of this.smokeParticles) {
      sp.age = (sp.age + dt) % sp.life;
      const t = sp.age / sp.life;
      sp.mesh.position.set(sp.sx + Math.sin(time * 0.7 + t * 5) * t * 1.4, sp.sy + t * 8.5, sp.sz + t * 1.1);
      const s = 0.6 + t * 1.45;
      sp.mesh.scale.set(s, s, s);
    }

    if (this.dustPoints) {
      this.dustPoints.position.y = Math.sin(time * 0.5) * 0.55;
      this.dustPoints.position.x = Math.cos(time * 0.35) * 0.35;
    }
  }
}
