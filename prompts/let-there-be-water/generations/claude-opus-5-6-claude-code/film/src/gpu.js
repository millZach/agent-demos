// A thin layer over the WebGPU device that Three.js renders with: named resources, kernels that declare
// what they bind by name, cached bind groups, and per-pass GPU timings.
let uid = 0;
const ALIGN = { f32: [4, 4], u32: [4, 4], i32: [4, 4], vec2f: [8, 8], vec3f: [16, 12], vec4f: [16, 16], mat4x4f: [16, 64] };

/** One uniform block described as { name: type }. Gives the WGSL struct and typed setters. */
export class Uniforms {
  constructor(device, spec) {
    let at = 0; this.at = {}; let body = '';
    for (const [name, type] of Object.entries(spec)) {
      const m = /^array<(\w+),\s*(\d+)>$/.exec(type), [al, sz] = ALIGN[m ? m[1] : type];
      at = Math.ceil(at / al) * al; this.at[name] = { i: at / 4, type: m ? m[1] : type, n: m ? +m[2] : 0 };
      at += m ? Math.ceil(sz / al) * al * +m[2] : sz; body += `  ${name}: ${type},\n`;
    }
    this.size = Math.ceil(at / 16) * 16; this.wgsl = `struct Uni {\n${body}}\n`;
    this.data = new ArrayBuffer(this.size); this.f = new Float32Array(this.data); this.u = new Uint32Array(this.data); this.i = new Int32Array(this.data);
    this.device = device; this.buffer = device.createBuffer({ label: 'U', size: this.size, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    this.id = ++uid;
  }
  set(name, v) {
    const a = this.at[name]; if (!a) throw new Error('no uniform ' + name);
    if (a.type === 'u32') this.u[a.i] = v; else if (a.type === 'i32') this.i[a.i] = v; else if (typeof v === 'number') this.f[a.i] = v;
    else if (v.isMatrix4) this.f.set(v.elements, a.i); else if (v.isVector4 || v.isQuaternion) this.f.set([v.x, v.y, v.z, v.w], a.i); else if (v.isVector3) this.f.set([v.x, v.y, v.z], a.i); else if (v.isColor) this.f.set([v.r, v.g, v.b], a.i); else this.f.set(v, a.i);
    return this;
  }
  assign(o) { for (const k in o) this.set(k, o[k]); return this; }
  upload() { this.device.queue.writeBuffer(this.buffer, 0, this.data); }
}

export class GPU {
  constructor(device, spec) {
    this.device = device; this.res = {}; this.groups = new Map(); this.pipes = []; this.late = []; this.took = {};
    this.built = 0; this.U = new Uniforms(device, spec); this.marks = []; this.times = {}; this.timing = false;
    if (device.features.has('timestamp-query')) {
      this.maxQ = 256; this.qs = device.createQuerySet({ type: 'timestamp', count: this.maxQ });
      this.qb = device.createBuffer({ size: this.maxQ * 8, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC }); this.qpool = [];
    }
  }
  buffer(name, bytes, type, usage = 0) {
    const buffer = this.device.createBuffer({ label: name, size: Math.max(16, Math.ceil(bytes / 4) * 4), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST | usage });
    return this.res[name] = { id: ++uid, buffer, type, bytes };
  }
  /** kind: '2d' | '3d' | 'cube' ... */
  texture(name, { size, format, dim = '2d', mips = 1, usage = 0, layers = 1 }) {
    const texture = this.device.createTexture({ label: name, size: dim === '3d' ? size : [size[0], size[1], layers], format, dimension: dim === '3d' ? '3d' : '2d', mipLevelCount: mips, usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_SRC | GPUTextureUsage.COPY_DST | usage });
    return this.wrap(name, texture, { format, dim: dim === '3d' ? '3d' : layers > 1 ? '2d_array' : '2d', mips });
  }
  wrap(name, texture, { format, dim = '2d', mips = 1 }) {
    const d = dim === '2d_array' ? '2d-array' : dim, unf = /^(r32float|rg32float|rgba32float)$/.test(format) && !this.device.features.has('float32-filterable'), scalar = /uint$/.test(format) ? 'u32' : /sint$/.test(format) ? 'i32' : 'f32';
    return this.res[name] = { id: ++uid, texture, format, dim, scalar, unf, view: texture.createView({ dimension: d }), store: mips > 1 ? texture.createView({ dimension: d, baseMipLevel: 0, mipLevelCount: 1 }) : null, size: [texture.width, texture.height, texture.depthOrArrayLayers] };
  }
  sampler(name, desc) { return this.res[name] = { id: ++uid, sampler: this.device.createSampler(desc) }; }
  swap(a, b) { [this.res[a], this.res[b]] = [this.res[b], this.res[a]]; }

  /** binds: 'name', 'name:rw', 'var=res:rw@array<atomic<u32>>', 'tex:t', 'tex:s' (storage write), 'samp:p' */
  kernel(label, binds, code, { entry = 'main', constants, stage = 'compute', later = false } = {}) {
    const vis = stage === 'compute' ? GPUShaderStage.COMPUTE : GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT, fragOnly = GPUShaderStage.FRAGMENT;
    let head = this.U.wgsl + '@group(0) @binding(0) var<uniform> U: Uni;\n'; const entries = [{ binding: 0, visibility: vis, buffer: { type: 'uniform' } }], names = [];
    binds.forEach((b, k) => {
      const m = /^(\w+)(?:=(\w+))?(?::(\w+))?(?:@(.+))?$/.exec(b), v = m[1], r = m[2] ?? v, mode = m[3] ?? 'r', R = this.res[r], n = k + 1; if (!R) throw new Error(`${label}: no resource ${r}`); names.push(r);
      const at = `@group(0) @binding(${n}) var`;
      if (R.sampler) { head += `${at} ${v}: sampler;\n`; entries.push({ binding: n, visibility: stage === 'compute' ? vis : fragOnly, sampler: {} }); }
      else if (R.texture && mode === 's') { head += `${at} ${v}: texture_storage_${R.dim}<${R.format}, write>;\n`; entries.push({ binding: n, visibility: stage === 'compute' ? vis : fragOnly, storageTexture: { access: 'write-only', format: R.format, viewDimension: R.dim === '2d_array' ? '2d-array' : R.dim } }); }
      else if (R.texture) { head += `${at} ${v}: texture_${R.dim}<${R.scalar}>;\n`; entries.push({ binding: n, visibility: vis, texture: { sampleType: R.scalar === 'u32' ? 'uint' : R.scalar === 'i32' ? 'sint' : R.unf ? 'unfilterable-float' : 'float', viewDimension: R.dim === '2d_array' ? '2d-array' : R.dim } }); }
      else { const rw = mode === 'rw'; head += `${at}<storage, ${rw ? 'read_write' : 'read'}> ${v}: ${m[4] ?? R.type};\n`; entries.push({ binding: n, visibility: rw && stage !== 'compute' ? fragOnly : vis, buffer: { type: rw ? 'storage' : 'read-only-storage' } }); }
    });
    const src = head + code, module = this.device.createShaderModule({ label, code: src });
    const layout = this.device.createBindGroupLayout({ label, entries }), pl = this.device.createPipelineLayout({ bindGroupLayouts: [layout] });
    const K = { id: ++uid, label, names, layout, pl, module, src, modes: binds.map(b => /:s\b/.test(b)) };
    const t0 = performance.now(); if (stage === 'compute') { K.ready = this.device.createComputePipelineAsync({ label, layout: pl, compute: { module, entryPoint: entry, constants } }).then(p => { K.pipe = p; this.built++; this.took[label] = performance.now() - t0; }, async e => { K.error = await this.explain(K, e); throw new Error(K.error); }); (later ? this.late : this.pipes).push(K.ready); if (later) K.ready.catch(e => console.error(e.message)); }
    return K;
  }
  /** Raster pipeline that shares a kernel's bindings. */
  raster(K, desc) { K.ready = this.device.createRenderPipelineAsync({ label: K.label, layout: K.pl, ...desc(K.module) }).then(p => { K.pipe = p; this.built++; }, async e => { K.error = await this.explain(K, e); throw new Error(K.error); }); this.pipes.push(K.ready); return K; }
  async explain(K, e) { const info = await K.module.getCompilationInfo(), lines = K.src.split('\n'); return `${K.label}: ${e.message}\n` + info.messages.slice(0, 6).map(m => `${m.lineNum}: ${m.message}\n   > ${lines[m.lineNum - 1]}`).join('\n'); }
  async ready() { const r = await Promise.allSettled(this.pipes); const bad = r.filter(x => x.status === 'rejected'); if (bad.length) throw new Error(bad.map(b => b.reason.message).join('\n\n')); }

  group(K) {
    let key = K.id; const rs = K.names.map(n => this.res[n]); for (const r of rs) key += '|' + r.id;
    let g = this.groups.get(key);
    if (!g) { g = this.device.createBindGroup({ label: K.label, layout: K.layout, entries: [{ binding: 0, resource: { buffer: this.U.buffer } }, ...rs.map((r, i) => ({ binding: i + 1, resource: r.sampler ?? (r.buffer ? { buffer: r.buffer } : K.modes[i] && r.store ? r.store : r.view) }))] }); this.groups.set(key, g); }
    return g;
  }
  begin() { this.enc = this.device.createCommandEncoder(); this.marks.length = 0; return this.enc; }
  stamp(label) { if (!this.timing || !this.qs || this.marks.length * 2 + 2 > this.maxQ) return undefined; const i = this.marks.push(label) - 1; return { querySet: this.qs, beginningOfPassWriteIndex: i * 2, endOfPassWriteIndex: i * 2 + 1 }; }
  pass(label, fn) { this.p = this.enc.beginComputePass({ label, timestampWrites: this.fine ? undefined : this.stamp(label) }); fn(); this.p.end(); this.p = null; }
  /** For tests (`fine`): give every kernel a pass of its own, so that each is timed. */
  own(K) { this.p.end(); this.p = this.enc.beginComputePass({ label: K.label, timestampWrites: this.stamp(K.label) }); }
  run(K, x, y = 1, z = 1) { if (x <= 0) return; if (this.fine) this.own(K); this.p.setPipeline(K.pipe); this.p.setBindGroup(0, this.group(K)); this.p.dispatchWorkgroups(Math.ceil(x), y, z); }
  indirect(K, args, at = 0) { if (this.fine) this.own(K); this.p.setPipeline(K.pipe); this.p.setBindGroup(0, this.group(K)); this.p.dispatchWorkgroupsIndirect(this.res[args].buffer, at); }
  end() {
    let rb = null; const n = this.marks.length;
    if (n && this.timing) { this.enc.resolveQuerySet(this.qs, 0, n * 2, this.qb, 0); rb = this.qpool.pop() ?? this.device.createBuffer({ size: this.maxQ * 8, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST }); this.enc.copyBufferToBuffer(this.qb, 0, rb, 0, n * 16); }
    this.device.queue.submit([this.enc.finish()]); this.enc = null; if (this.after) { this.after(); this.after = null; }
    if (rb) { const labels = this.marks.slice(); rb.mapAsync(GPUMapMode.READ, 0, n * 16).then(() => { const t = new BigUint64Array(rb.getMappedRange(0, n * 16)), sum = {}; labels.forEach((l, i) => { sum[l] = (sum[l] ?? 0) + Number(t[i * 2 + 1] - t[i * 2]) / 1e6; }); rb.unmap(); this.qpool.push(rb); for (const l in sum) this.times[l] = this.times[l] === undefined ? sum[l] : this.times[l] * .85 + sum[l] * .15; this.last = sum; }).catch(() => {}); }
  }
  /** Copy a small buffer out without waiting for it; `cb` gets the bytes a few frames later. Call before end(). */
  peek(name, bytes, cb) { this.spare ??= []; const b = this.spare.pop() ?? this.device.createBuffer({ size: 256, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST }); this.enc.copyBufferToBuffer(this.res[name].buffer, 0, b, 0, bytes); this.after = () => b.mapAsync(GPUMapMode.READ, 0, bytes).then(() => { const o = b.getMappedRange(0, bytes).slice(0); b.unmap(); this.spare.push(b); cb(o); }).catch(() => {}); }
  async read(name, bytes, at = 0) {
    const r = this.res[name]; bytes ??= r.bytes; const b = this.device.createBuffer({ size: bytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST }), e = this.device.createCommandEncoder();
    e.copyBufferToBuffer(r.buffer, at, b, 0, bytes); this.device.queue.submit([e.finish()]); await b.mapAsync(GPUMapMode.READ); const out = b.getMappedRange().slice(0); b.destroy(); return out;
  }
  write(name, data, at = 0) { this.device.queue.writeBuffer(this.res[name].buffer, at, data); }
}
