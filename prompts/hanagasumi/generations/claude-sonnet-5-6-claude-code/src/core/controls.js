// Orbit and free-fly exploring. F toggles; WASD moves, Q/E down/up, shift is faster.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export function createControls(camera, dom, layout) {
  const orbit = new OrbitControls(camera, dom);
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.08;
  orbit.maxDistance = 1600;
  orbit.minDistance = 2;
  orbit.zoomSpeed = 0.9;
  orbit.zoomToCursor = true;
  let mode = 'orbit';
  let tween = null;
  const keys = new Set();
  const euler = new THREE.Euler(0, 0, 0, 'YXZ');
  const fwd = new THREE.Vector3(), right = new THREE.Vector3(), move = new THREE.Vector3();
  let drag = null;

  const typing = (e) => /INPUT|SELECT|TEXTAREA/.test(e.target.tagName);
  addEventListener('keydown', (e) => {
    if (typing(e)) return;
    if (e.code === 'KeyF') api.setMode(mode === 'orbit' ? 'fly' : 'orbit');
    keys.add(e.code);
    tween = null;
  });
  addEventListener('keyup', (e) => keys.delete(e.code));
  addEventListener('blur', () => keys.clear());
  dom.addEventListener('pointerdown', (e) => { tween = null; if (mode === 'fly') { drag = [e.clientX, e.clientY]; dom.setPointerCapture(e.pointerId); } });
  dom.addEventListener('pointerup', () => (drag = null));
  dom.addEventListener('wheel', () => (tween = null), { passive: true });
  dom.addEventListener('pointermove', (e) => {
    if (mode !== 'fly' || !drag) return;
    euler.setFromQuaternion(camera.quaternion);
    euler.y -= (e.clientX - drag[0]) * 0.0028;
    euler.x = THREE.MathUtils.clamp(euler.x - (e.clientY - drag[1]) * 0.0028, -1.5, 1.5);
    camera.quaternion.setFromEuler(euler);
    drag = [e.clientX, e.clientY];
  });

  const api = {
    orbit,
    get mode() { return mode; },
    onMode: null,
    setMode(m) {
      mode = m;
      orbit.enabled = m === 'orbit';
      if (m === 'orbit') {
        camera.getWorldDirection(fwd);
        orbit.target.copy(camera.position).addScaledVector(fwd, 40);
      }
      api.onMode?.(m);
    },
    /** view = {pos:[x,y,z], target:[x,y,z], fov}. smooth = seconds of easing (interactive only). */
    setView(view, smooth = 0) {
      api.setMode('orbit');
      const to = { pos: new THREE.Vector3(...view.pos), target: new THREE.Vector3(...view.target), fov: view.fov || 45 };
      if (!smooth) {
        camera.position.copy(to.pos);
        orbit.target.copy(to.target);
        camera.fov = to.fov;
        camera.lookAt(to.target);
        camera.updateProjectionMatrix();
        tween = null;
      } else tween = { k: 0, dur: smooth, from: { pos: camera.position.clone(), target: orbit.target.clone(), fov: camera.fov }, to };
    },
    update(dt) {
      if (tween) {
        tween.k = Math.min(1, tween.k + dt / tween.dur);
        const e = tween.k * tween.k * (3 - 2 * tween.k);
        camera.position.lerpVectors(tween.from.pos, tween.to.pos, e);
        camera.position.y += Math.sin(Math.PI * e) * tween.from.pos.distanceTo(tween.to.pos) * 0.12;
        orbit.target.lerpVectors(tween.from.target, tween.to.target, e);
        camera.fov = tween.from.fov + (tween.to.fov - tween.from.fov) * e;
        camera.updateProjectionMatrix();
        camera.lookAt(orbit.target);
        if (tween.k >= 1) tween = null;
        return;
      }
      const has = (...c) => c.some((k) => keys.has(k));
      move.set(0, 0, 0);
      camera.getWorldDirection(fwd);
      if (mode === 'orbit') { fwd.y = 0; fwd.normalize(); }
      right.crossVectors(fwd, camera.up).normalize();
      if (has('KeyW', 'ArrowUp')) move.add(fwd);
      if (has('KeyS', 'ArrowDown')) move.sub(fwd);
      if (has('KeyD', 'ArrowRight')) move.add(right);
      if (has('KeyA', 'ArrowLeft')) move.sub(right);
      if (has('KeyE', 'Space')) move.y += 1;
      if (has('KeyQ', 'KeyC')) move.y -= 1;
      if (move.lengthSq() > 0) {
        const speed = (mode === 'fly' ? 16 : Math.max(10, camera.position.distanceTo(orbit.target) * 0.6)) * (has('ShiftLeft', 'ShiftRight') ? 4 : 1);
        move.normalize().multiplyScalar(speed * dt);
        camera.position.add(move);
        orbit.target.add(move);
      }
      if (mode === 'orbit') orbit.update();
      const floor = layout.heightAt(camera.position.x, camera.position.z);
      if (floor > -190 && camera.position.y < floor + 1.2 && camera.position.y > floor - 8) camera.position.y = floor + 1.2;
    },
  };
  return api;
}
