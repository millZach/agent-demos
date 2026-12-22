// Capture side of the film (used by tools/film.mjs, on a ?capture=1 page). Owner: film maker.
// A finished frame is the average of `samples` renders: each one a little later (motion blur)
// and shifted by a fraction of a pixel (anti-aliasing). The world is a pure function of t, so
// any frame can be made on its own.
import { evaluate } from './path.js';
import { createStage } from './stage.js';

const VERT = `#version 300 es
void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
const ADD = `#version 300 es
precision highp float; uniform sampler2D tSrc; uniform float uWeight; out vec4 o;
void main(){ o = vec4(texelFetch(tSrc, ivec2(gl_FragCoord.xy), 0).rgb * uWeight, uWeight); }`;
const RESOLVE = `#version 300 es
precision highp float; uniform sampler2D tSrc; out vec4 o;
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main(){
  vec4 c = texelFetch(tSrc, ivec2(gl_FragCoord.xy), 0);
  o = vec4(c.rgb / max(c.a, 1e-4) + (ign(gl_FragCoord.xy) - 0.5) / 255.0, 1.0);
}`;

function createAccumulator(width, height) {
  const canvas = new OffscreenCanvas(width, height);
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true });
  if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('no float colour buffers');
  const full = gl.getExtension('EXT_float_blend');
  const compile = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const program = (frag) => {
    const p = gl.createProgram();
    gl.attachShader(p, compile(gl.VERTEX_SHADER, VERT));
    gl.attachShader(p, compile(gl.FRAGMENT_SHADER, frag));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  };
  const texture = () => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    return t;
  };
  const source = texture();
  const sum = texture();
  gl.texImage2D(gl.TEXTURE_2D, 0, full ? gl.RGBA32F : gl.RGBA16F, width, height, 0, gl.RGBA, full ? gl.FLOAT : gl.HALF_FLOAT, null);
  const fbo = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, sum, 0);
  if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('accumulation buffer incomplete');
  const add = program(ADD), resolve = program(RESOLVE);
  const uWeight = gl.getUniformLocation(add, 'uWeight');
  gl.viewport(0, 0, width, height);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  return {
    canvas,
    clear() {
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.disable(gl.BLEND);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
    },
    add(image, weight) {
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, source);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.useProgram(add);
      gl.uniform1f(uWeight, weight);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
    async encode(type, quality) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.disable(gl.BLEND);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, sum);
      gl.useProgram(resolve);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      const blob = await canvas.convertToBlob({ type, quality });
      return new Promise((done) => { const r = new FileReader(); r.onload = () => done(r.result); r.readAsDataURL(blob); });
    },
  };
}

const halton = (i, base) => {
  let f = 1, r = 0;
  while (i > 0) { f /= base; r += f * (i % base); i = Math.floor(i / base); }
  return r;
};

export function install({ width, height }) {
  const W = window.__world;
  const stage = createStage(W);
  const acc = createAccumulator(width, height);
  const canvas = W.renderer.domElement;

  /** Render `count` samples of the picture `at(offsetSeconds)` returns and average them. */
  async function accumulate(at, { samples = 12, shutter = 0.5, fps = 60, q = 0.96 }) {
    acc.clear();
    for (let i = 0; i < samples; i++) {
      const offset = samples > 1 ? (((i + 0.5) / samples - 0.5) * shutter) / fps : 0;
      const view = at(offset);
      // the jitter is in drawing-buffer pixels, which are the output pixels unless ?ss is set
      if (samples > 1) W.camera.setViewOffset(canvas.width, canvas.height, halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5, canvas.width, canvas.height);
      else W.camera.clearViewOffset();
      stage.apply(view);
      window.__render({ cam: [...view.pos, ...view.target], fov: view.fov, t: view.t, width, height });
      acc.add(canvas, 1 / samples);
    }
    W.camera.clearViewOffset();
    return acc.encode('image/jpeg', q);
  }

  window.__film = {
    stage,
    /** Film frame at `film` seconds. All samples come from the same shot, so a cut never ghosts. */
    frame(film, opts) {
      const shot = evaluate(film).shot;
      return accumulate((offset) => evaluate(film + offset, shot), opts);
    },
    /** A free camera for scouting: {cam, fov, t, focus, exposure, meter}. Set `still` for no motion blur. */
    scout(job, opts) {
      return accumulate((offset) => ({ pos: job.cam.slice(0, 3), target: job.cam.slice(3, 6), fov: job.fov || 45, t: (job.t || 0) + (job.still ? 0 : offset), focus: job.focus || null, exposure: job.exposure ?? 1, meter: job.meter ?? 1, shadowFocus: job.shadowFocus }), opts);
    },
  };
}
