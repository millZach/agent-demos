// The hand: a skinned mesh driven from the fingertips.
//
// Hand space (three.js, at rest): fingers point -Z, back of the hand +Y, thumb -X,
// wrist at the origin, forearm runs back along +Z.
// Every bone: local Y runs along the bone, local +X rotation is flexion, local Z is the palm side.
import * as THREE from 'three';

const FINGER_NAMES = ['thumb', 'index', 'middle', 'ring', 'pinky'];
const DEG = Math.PI / 180;

const _v1 = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _v3 = new THREE.Vector3();
const _q1 = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _m1 = new THREE.Matrix4();

function basisQuat(x, y, z, out) {
  _m1.makeBasis(x, y, z);
  return out.setFromRotationMatrix(_m1);
}

export class Hand {
  constructor(gltf, info) {
    this.root = gltf.scene;
    this.info = info;
    this.bones = {};
    this.meshes = [];
    this.root.traverse((o) => {
      if (o.isBone) this.bones[o.name] = o;
      if (o.isSkinnedMesh) this.meshes.push(o);
    });
    this.armature = this.bones.forearm.parent;
    this.root.updateMatrixWorld(true);

    // rest pose, kept so every frame starts from the same place
    this.rest = {};
    const inv = new THREE.Matrix4().copy(this.armature.matrixWorld).invert();
    for (const [name, b] of Object.entries(this.bones)) {
      const m = new THREE.Matrix4().multiplyMatrices(inv, b.matrixWorld);
      const pos = new THREE.Vector3();
      const quat = new THREE.Quaternion();
      m.decompose(pos, quat, new THREE.Vector3());
      this.rest[name] = { q: b.quaternion.clone(), p: b.position.clone(), armQ: quat, armP: pos };
    }

    // world placement of the hand: wrist position and hand orientation
    this.wrist = new THREE.Vector3(0, 0.06, 0.1);
    this.handQuat = new THREE.Quaternion();
    this.elbow = new THREE.Vector3(0.12, 0.14, 0.45);

    // finger state
    this.curl = { thumb: 0.2, ring: 0.75, pinky: 0.8, index: 0.2, middle: 0.2 };
    this.spread = { thumb: 0, index: 0, middle: 0, ring: 0, pinky: 0 };
    this.targets = { index: null, middle: null }; // { point, normal, tilt } in world space
    this.solved = {};

    for (const m of this.meshes) {
      m.frustumCulled = false;
      m.castShadow = true;
      m.receiveShadow = true;
      this._thinWebs(m);
    }
  }

  /**
   * Where two knuckles bend differently the skin between them folds, and its far side comes through in the shadow map as a jagged black crack.
   * The shadow is cast by a hand up to 2.2 mm thinner there; everywhere else, fingertips above all, by the hand itself.
   */
  _thinWebs(mesh) {
    const { skeleton, geometry } = mesh, head = (name) => {
      const i = skeleton.bones.findIndex((b) => b.name === name);
      return i < 0 ? null : new THREE.Vector3().setFromMatrixPosition(_m1.copy(skeleton.boneInverses[i]).invert()).applyMatrix4(mesh.bindMatrixInverse);
    };
    const webs = [];
    for (const [a, b] of [['index', 'middle'], ['middle', 'ring'], ['ring', 'pinky']]) {
      const k1 = head(a + '1'), k2 = head(b + '1'), e1 = head(a + '2'), e2 = head(b + '2');
      if (!k1 || !k2 || !e1 || !e2) return; // the sleeve
      const ahead = e1.add(e2).sub(k1).sub(k2).normalize();
      webs.push(k1.add(k2).multiplyScalar(0.5).addScaledVector(ahead, 0.008));
    }
    const at = geometry.attributes.position, thin = new Float32Array(at.count), p = new THREE.Vector3();
    for (let i = 0; i < at.count; i++) {
      p.fromBufferAttribute(at, i);
      thin[i] = 0.0022 * (1 - THREE.MathUtils.smoothstep(Math.min(...webs.map((w) => w.distanceTo(p))), 0.022, 0.036));
    }
    geometry.setAttribute('aThin', new THREE.BufferAttribute(thin, 1));
    const depth = new THREE.MeshDepthMaterial();
    depth.onBeforeCompile = (s) => { s.vertexShader = 'attribute float aThin;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed -= normalize( normal ) * aThin;'); };
    depth.customProgramCacheKey = () => 'hand-depth';
    mesh.customDepthMaterial = depth;
  }

  /** Curl a finger by forward kinematics. amount 0 = straight, 1 = tucked into the palm. */
  _applyCurl(name) {
    const c = this.curl[name];
    const s = this.spread[name] * DEG;
    if (name === 'thumb') {
      this._setLocal('thumb1', 10 + 22 * c, -8 * c + s / DEG, 0);
      this._setLocal('thumb2', 6 + 38 * c, 0, 0);
      this._setLocal('thumb3', 8 + 46 * c, 0, 0);
      return;
    }
    if (this.bones[name + '0']) this._setLocal(name + '0', (name === 'pinky' ? 12 : 7) * c, 0, 0);
    this._setLocal(name + '1', 4 + 82 * c, 0, this.spread[name]);
    this._setLocal(name + '2', 6 + 98 * c, 0, 0);
    this._setLocal(name + '3', 4 + 62 * c, 0, 0);
  }

  _setLocal(bone, flexDeg, twistDeg, spreadDeg) {
    const b = this.bones[bone];
    _q1.setFromEuler(new THREE.Euler(flexDeg * DEG, twistDeg * DEG, spreadDeg * DEG, 'ZXY'));
    b.quaternion.copy(this.rest[bone].q).multiply(_q1);
  }

  _setWorldQuat(bone, qWorld) {
    const b = this.bones[bone];
    b.parent.updateWorldMatrix(true, false);
    b.parent.getWorldQuaternion(_q2);
    b.quaternion.copy(_q2.invert()).multiply(qWorld);
    b.updateMatrixWorld(true);
  }

  /**
   * Plant one finger: put the pad of its last segment on `point`, resting on a surface with `normal`.
   * Solved in the plane the finger naturally curls in, so the knuckles always bend the right way.
   */
  _solveFinger(name, target) {
    const f = this.info.fingers[name];
    const [L1, L2, L3] = f.lengths;
    const b1 = this.bones[name + '1'];
    b1.parent.updateWorldMatrix(true, false);
    const M = b1.position.clone().applyMatrix4(b1.parent.matrixWorld); // knuckle in world space

    // palm-side direction of this knuckle at rest, carried by the hand's current orientation
    b1.parent.getWorldQuaternion(_q1);
    const restWorldQ = _q1.clone().multiply(this.rest[name + '1'].q);
    const palm = new THREE.Vector3(0, 0, 1).applyQuaternion(restWorldQ);
    const restDir = new THREE.Vector3(0, 1, 0).applyQuaternion(restWorldQ);

    const T = target.point;
    const N = target.normal;
    const toT = new THREE.Vector3().subVectors(T, M);
    // curl plane: holds the palm direction and the line to the target, limited sideways swing
    let fAxis = new THREE.Vector3().crossVectors(toT, palm);
    const restAxis = new THREE.Vector3().crossVectors(restDir, palm).normalize();
    if (fAxis.lengthSq() < 1e-10) fAxis.copy(restAxis);
    fAxis.normalize();
    const maxSwing = 30 * DEG;
    const swing = fAxis.angleTo(restAxis);
    if (swing > maxSwing) fAxis.copy(restAxis).lerp(fAxis, maxSwing / swing).normalize();
    const u = new THREE.Vector3().crossVectors(palm, fAxis).normalize(); // forward in the plane

    // along the surface, in the plane
    const along = new THREE.Vector3().copy(u).addScaledVector(N, -u.dot(N));
    if (along.lengthSq() < 1e-8) along.copy(u);
    along.normalize();

    let best = null;
    const padAlong = f.padAlong * L3;
    const padR = f.padDepth * 0.88; // a little squashed against the deck
    const want = target.tilt ?? 38;
    for (let a = 10; a <= 86; a += 4) {
      const ar = a * DEG;
      const d3 = new THREE.Vector3().copy(along).multiplyScalar(Math.cos(ar)).addScaledVector(N, -Math.sin(ar));
      d3.addScaledVector(fAxis, -d3.dot(fAxis)).normalize();
      const p3 = new THREE.Vector3().crossVectors(fAxis, d3);
      // the fingertip is a soft ball: flat on its pad at low angles, rolling up onto the tip as the finger stands up
      const k = THREE.MathUtils.smoothstep(a, 24, 80);
      const ballAlong = padAlong + (L3 - padR - padAlong) * k;
      const dip = new THREE.Vector3().copy(T).addScaledVector(N, padR).addScaledVector(d3, -ballAlong);
      const v = new THREE.Vector3().subVectors(dip, M);
      const ax = v.dot(u);
      const by = -v.dot(palm);
      let dist = Math.hypot(ax, by);
      const reach = Math.min(Math.max(dist, Math.abs(L1 - L2) + 1e-4), L1 + L2 - 1e-4);
      const stretch = dist - reach;
      dist = reach;
      const phi = Math.atan2(by, ax);
      const A = Math.acos(THREE.MathUtils.clamp((L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist), -1, 1));
      const psi1 = phi + A;
      const d1 = new THREE.Vector3().copy(u).multiplyScalar(Math.cos(psi1)).addScaledVector(palm, -Math.sin(psi1));
      const pip = new THREE.Vector3().copy(M).addScaledVector(d1, L1);
      const dipSolved = new THREE.Vector3().copy(M).addScaledVector(u, Math.cos(phi) * dist).addScaledVector(palm, -Math.sin(phi) * dist);
      const d2 = new THREE.Vector3().subVectors(dipSolved, pip).normalize();
      // flexion angles, positive toward the palm
      const flex = (from, to) => Math.atan2(new THREE.Vector3().crossVectors(from, to).dot(fAxis), from.dot(to));
      const pipFlex = flex(d1, d2);
      const dipFlex = flex(d2, d3);
      const mcpFlex = flex(restDir.clone().addScaledVector(fAxis, -restDir.dot(fAxis)).normalize(), d1);
      let cost = Math.abs(stretch) * 4000;
      cost += Math.max(0, -pipFlex) * 40 + Math.max(0, pipFlex - 105 * DEG) * 40;
      cost += Math.max(0, -18 * DEG - dipFlex) * 60 + Math.max(0, dipFlex - 75 * DEG) * 40;
      cost += Math.max(0, -35 * DEG - mcpFlex) * 30 + Math.max(0, mcpFlex - 95 * DEG) * 30;
      cost += Math.abs(dipFlex - 0.45 * pipFlex) * 3.0; // the last two joints like to move together
      cost += Math.abs(a - want) * DEG * 0.8;
      if (!best || cost < best.cost) best = { cost, d1, d2, d3, a, pipFlex, dipFlex, mcpFlex, stretch };
    }

    const q = new THREE.Quaternion();
    for (const [i, d] of [[1, best.d1], [2, best.d2], [3, best.d3]]) {
      const z = new THREE.Vector3().crossVectors(fAxis, d).normalize();
      const x = new THREE.Vector3().crossVectors(d, z).normalize();
      basisQuat(x, d, z, q);
      this._setWorldQuat(name + i, q);
    }
    this.solved[name] = best;
  }

  /** Call once per frame after setting wrist, handQuat, curl and targets. */
  update() {
    // forearm: runs from the elbow to the wrist, rolled to follow the hand
    const fwd = _v1.subVectors(this.elbow, this.wrist).normalize(); // armature +Z
    const handUp = _v2.set(0, 1, 0).applyQuaternion(this.handQuat);
    const x = _v3.crossVectors(handUp, fwd).normalize();
    const y = new THREE.Vector3().crossVectors(fwd, x).normalize();
    basisQuat(x, y, fwd.clone(), this.armature.quaternion);
    this.armature.position.copy(this.wrist);
    this.armature.updateMatrixWorld(true);

    // start every bone from rest
    for (const [name, b] of Object.entries(this.bones)) b.quaternion.copy(this.rest[name].q);
    this.bones.forearm.updateMatrixWorld(true);

    // hand bone: world orientation = handQuat applied to its rest orientation in hand space
    _q1.copy(this.handQuat).multiply(this.rest.hand.armQ);
    this._setWorldQuat('hand', _q1.clone());

    for (const name of FINGER_NAMES) {
      const t = this.targets[name];
      if (t) continue;
      this._applyCurl(name);
    }
    this.bones.hand.updateMatrixWorld(true);
    for (const name of ['index', 'middle']) {
      if (this.targets[name]) this._solveFinger(name, this.targets[name]);
    }
    this.armature.updateMatrixWorld(true);
  }

  /** World position of a knuckle (for placing the wrist sensibly). */
  knuckleWorld(name, out = new THREE.Vector3()) {
    return out.setFromMatrixPosition(this.bones[name + '1'].matrixWorld);
  }
}

export async function loadHand(loader, base = './assets/') {
  const [gltf, info] = await Promise.all([
    loader.loadAsync(base + 'hand.glb'),
    fetch(base + 'hand.json').then((r) => r.json()),
  ]);
  return new Hand(gltf, info);
}
