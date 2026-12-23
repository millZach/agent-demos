// Everything the GPU needs to know about this frame, in one block.
export const SPEC = {
  // time and particles
  time: 'f32', dt: 'f32', step: 'f32', frame: 'u32', n: 'u32', rest: 'f32', flip: 'f32', flipB: 'f32', drag: 'f32', ago: 'f32',
  grav: 'vec3f', stiff: 'f32', well: 'vec4f', wellR: 'f32', tension: 'f32', vort: 'f32', visc: 'f32',
  ball: 'vec4f', ballBump: 'f32', floorY: 'f32', nZones: 'u32', nRules: 'u32',
  heart: 'vec4f', bodyK: 'vec4f', bodyF: 'vec4f', shapeK: 'vec4f', shapeF: 'vec4f', shapeC: 'vec4f',
  nA: 'u32', nB: 'u32', headOn: 'f32', emitN: 'u32', emitA: 'vec4f', emitB: 'vec4f', emitC: 'vec4f', foamGen: 'vec4f', aer: 'vec4f', flowDir: 'vec4f', flowB: 'vec4f',
  // camera and picture
  viewProj: 'mat4x4f', invViewProj: 'mat4x4f', prevViewProj: 'mat4x4f', camPos: 'vec3f', focal: 'f32', camRight: 'vec3f', exposure: 'f32', camUp: 'vec3f', aspect: 'f32', camFwd: 'vec3f', tanHalf: 'f32',
  res: 'vec2f', out: 'vec2f', jitter: 'vec2f', shutter: 'f32', dbg: 'u32',
  // light and matter
  sunDir: 'vec3f', sunSize: 'f32', sunCol: 'vec3f', iso: 'f32', absorb: 'vec3f', scatter: 'f32', scatCol: 'vec3f', ripple: 'f32', emberCol: 'vec3f', emberR: 'f32', ember: 'vec4f', emberSpin: 'vec4f', smear: 'vec4f',
  rippleScale: 'f32', smoothK: 'f32', starAmt: 'f32', nebAmt: 'f32', skyAmt: 'f32', seaY: 'f32', seaR: 'f32', seaIn: 'f32', haze: 'vec4f', mist: 'vec4f', fill: 'vec4f', eyes: 'vec4f', eyeR: 'vec4f', eyeL: 'vec4f',
  spray: 'vec4f', planet: 'vec4f', planetK: 'vec4f', post: 'vec4f', post2: 'vec4f', user: 'vec4f', userV: 'vec4f', skyK: 'vec4f', cloudSun: 'vec4f', calm: 'f32', studio: 'f32', milk: 'f32', rim: 'f32',
  // sea, sky and the life and death of particles
  wave: 'vec4f', wind: 'vec4f', seaAmp: 'f32', wake: 'f32', seaAt: 'vec4f', warp2: 'vec4f', row: 'u32', air: 'f32', fate: 'f32', nSpawn: 'u32', gapA: 'vec4f', gapB: 'vec4f', seaFoam: 'vec4f', deepCol: 'vec3f', key: 'f32', amb: 'vec3f', cloud: 'f32', kill: 'vec4f', mistK: 'vec4f', sprayK: 'vec4f', lens: 'vec4f', vein: 'vec4f', eyeAx: 'vec4f', seaC: 'vec4f', seaEdge: 'f32', steep: 'f32', swell: 'vec4f', swellB: 'vec4f', swellC: 'vec4f', drip: 'vec4f', beads: 'vec4f', homeK: 'vec4f', krLo: 'vec3f', krRole: 'u32', krSz: 'vec3f', krPad: 'f32', pour: 'vec4f', pourB: 'vec4f', pourC: 'vec4f', pourK: 'f32', fly: 'vec4f', rise: 'vec4f', sink: 'vec4f', glow: 'f32', streak: 'vec4f', lids: 'vec4f', look: 'vec4f', vessel: 'vec4f', skin: 'vec4f', needLo: 'vec3f', need: 'f32', needSz: 'vec3f', needPad: 'f32', crest: 'f32', swellV: 'vec2f', neat: 'vec2f', whole: 'f32', thin: 'u32', turns: 'u32', glass: 'f32', mend: 'vec2f', still: 'f32', maw: 'vec4f', visage: 'vec4f', heave: 'vec4f', girth: 'vec4f', girthK: 'vec4f', headAt: 'vec4f', falls: 'vec4f', warp: 'vec4f', headQ: 'vec4f', tear: 'vec4f', loose: 'f32', fade: 'f32', ballV: 'f32', lace: 'f32', bare: 'f32', weep: 'f32', tail: 'vec4f', tearV: 'vec4f', lucid: 'vec4f', spiral: 'vec4f', handR: 'vec4f', handL: 'vec4f', elbowR: 'vec4f', elbowL: 'vec4f', graspR: 'vec4f', graspL: 'vec4f', spawn: 'array<vec4f, 48>', crests: 'array<vec4f, 65>', barrel: 'array<vec4f, 130>',
};
