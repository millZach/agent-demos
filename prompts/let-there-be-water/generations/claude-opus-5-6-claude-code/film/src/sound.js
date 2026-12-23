// The sound track, and the clock it keeps. Without a track the film's own clock runs alone.
export class Sound {
  constructor(url) { this.url = url; this.base = 0; this.muted = false; }
  /** Fetch and unpack the track. False when there is none. */
  async load() { try { const r = await fetch(this.url); if (!r.ok) return false; this.buf = await new OfflineAudioContext(2, 1, 48000).decodeAudioData(await r.arrayBuffer()); this.ready(); return true; } catch { return false; } }
  /** Make the way to the loudspeakers, closed for now: opening it takes a moment, and the click should not feel it. */
  ready() { const c = this.ctx = new AudioContext({ latencyHint: 'playback' }); this.gain = c.createGain(); this.gain.gain.value = this.muted ? 0 : 1; this.gain.connect(c.destination); c.suspend().catch(() => {}); }
  /** Call from a click or a key press; browsers keep a page silent until then. */
  open() { if (this.buf && this.ctx?.state === 'suspended') this.ctx.resume(); }
  play(at) { this.stop(); if (!this.ctx) return; const c = this.ctx, n = this.node = c.createBufferSource(), g = c.createGain(); n.buffer = this.buf; n.connect(g).connect(this.gain); this.from = c.currentTime + .04; g.gain.setValueAtTime(0, this.from); g.gain.linearRampToValueAtTime(1, this.from + (at > .1 ? .25 : .005)); this.tail = g; n.start(this.from, Math.max(at, 0)); this.base = at; c.resume(); }
  stop() { if (!this.node) return; const c = this.ctx, n = this.node; this.tail.gain.cancelScheduledValues(c.currentTime); this.tail.gain.setTargetAtTime(0, c.currentTime, .05); n.stop(c.currentTime + .3); this.node = null; }
  hold(on) { if (this.ctx) on ? this.ctx.suspend() : this.ctx.resume(); }
  mute(on) { this.muted = on; if (this.gain) this.gain.gain.setTargetAtTime(on ? 0 : 1, this.ctx.currentTime, .03); }
  /** The second of the track that is being heard now, or null when nothing plays. */
  where() { const c = this.ctx; if (!this.node || c.state !== 'running' || c.currentTime < this.from) return null; const s = this.base + c.currentTime - this.from - (c.outputLatency || 0); return s < this.buf.duration ? s : null; }
}
