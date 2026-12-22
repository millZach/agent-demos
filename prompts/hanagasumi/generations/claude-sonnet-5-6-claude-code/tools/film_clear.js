// Film maker's lens check, run in the page by tools/film.mjs --eval. For samples along every shot it
// renders the frame, reads the depth buffer the look module drew and reports how near anything comes
// to the lens, plus the exposure the auto meter would have chosen (the film locks it per shot).
(async () => {
  const THREE = await import('three');
  const { SHOTS, evaluate } = await import('./src/film/path.js');
  const W = window.__world, F = window.__film, { renderer, camera, look } = W;
  const w = 192, h = 108;
  const target = new THREE.WebGLRenderTarget(w, h, { type: THREE.FloatType, depthBuffer: false });
  const copy = new THREE.ShaderMaterial({
    uniforms: { tDepth: { value: null } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tDepth; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tDepth, vUv).x); }',
    depthTest: false, depthWrite: false,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), copy);
  const flat = new THREE.Scene();
  flat.add(quad);
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const pixels = new Float32Array(w * h * 4);
  const one = new Float32Array(4);
  const out = {};
  for (const shot of SHOTS) {
    const rows = [];
    const n = Math.max(2, Math.round((shot.to - shot.from) * 12));
    for (let i = 0; i <= n; i++) {
      const film = shot.from + ((shot.to - shot.from - 1e-3) * i) / n;
      const v = evaluate(film, shot);
      F.stage.apply({ ...v, exposure: 1, meter: 1 });
      // twice: the first render after a jump can still carry the previous camera's culling
      for (let pass = 0; pass < 2; pass++) window.__render({ cam: [...v.pos, ...v.target], fov: v.fov, t: v.t, width: 1920, height: 1080 });
      copy.uniforms.tDepth.value = look.post.materials.combine.uniforms.tDepth.value;
      renderer.setRenderTarget(target);
      renderer.render(flat, ortho);
      renderer.readRenderTargetPixels(target, 0, 0, w, h, pixels);
      renderer.readRenderTargetPixels(look.post.mean, 0, 0, 1, 1, one);
      renderer.setRenderTarget(null);
      const near = camera.near, far = camera.far;
      let min = 1e9, at = 0, close = 0;
      for (let k = 0; k < w * h; k++) {
        const d = pixels[k * 4];
        if (d >= 0.999999) continue;
        const z = (2 * near * far) / (far + near - (2 * d - 1) * (far - near));
        if (z < min) { min = z; at = k; }
        if (z < 3) close++;
      }
      rows.push({ film: +film.toFixed(2), min: +min.toFixed(2), where: [Math.round((at % w) / w * 100), Math.round((1 - Math.floor(at / w) / h) * 100)], under3m: +((close / (w * h)) * 100).toFixed(1), meter: +Math.min(1.75, Math.max(0.86, Math.sqrt(0.13 / Math.exp(one[0])))).toFixed(3) });
    }
    out[shot.name] = rows;
  }
  // people and animals move too fast for those samples: the nearest one ahead of the lens, per shot
  // (anything under the 0.5 m near plane is clipped away, so 0.5 to 2 m ahead is what shows badly)
  const actors = window.__life.actors.filter((A) => !A.parent);
  out.figures = {};
  for (const shot of SHOTS) {
    let best = { m: 1e9 };
    for (let film = shot.from; film < shot.to; film += 1 / 60) {
      const v = evaluate(film, shot);
      const f = [v.target[0] - v.pos[0], v.target[1] - v.pos[1], v.target[2] - v.pos[2]], fl = Math.hypot(...f);
      for (const A of actors) {
        if (A.mover) A.mover(A, v.t);
        const y = A.kind === 'human' ? Math.max(A.y + 0.2, Math.min(A.y + 1.7, v.pos[1])) : A.y;
        const q = [A.x - v.pos[0], y - v.pos[1], A.z - v.pos[2]], m = Math.hypot(...q);
        if (m > 0.5 && m < best.m && (q[0] * f[0] + q[1] * f[1] + q[2] * f[2]) / (m * fl) > 0.66) best = { m: +m.toFixed(2), film: +film.toFixed(2), what: A.act || A.geo };
      }
    }
    out.figures[shot.name] = best;
  }
  return out;
})()
