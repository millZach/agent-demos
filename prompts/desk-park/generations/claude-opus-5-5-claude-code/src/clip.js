// Saves a replay as a video. Every picture is drawn and encoded one after another, however long each takes, so a slow phone makes the same smooth clip as a fast one.
// The sound is mixed apart from that: the same effects the game plays, and the song that was on. A browser without the encoders gets the clip filmed off the screen instead.
import { Kit, limiter } from './sound.js';
import { LEVEL, songUrl } from './music.js';
import { mp4 } from './mp4.js';

export const SHAPES = { wide: [1920, 1080], tall: [1080, 1920] };
const AAC = { codec: 'mp4a.40.2', sampleRate: 48000, numberOfChannels: 2, bitrate: 192000 };
const CODES = { bt709: 1, bt470bg: 5, smpte170m: 6, 'iec61966-2-1': 13, rgb: 0, bt2020: 9, 'bt2020-ncl': 9, pq: 16, hlg: 18, linear: 8, smpte432: 12 };

/** The best this browser can encode: size and pictures a second. */
async function settings([w, h]) {
  if (!window.VideoEncoder || !window.AudioEncoder) return null;
  if (!(await AudioEncoder.isConfigSupported(AAC).catch(() => null))?.supported) return null;
  for (const [k, fps] of [[1, 60], [1, 30], [2 / 3, 60], [2 / 3, 30]]) for (const codec of ['avc1.64002a', 'avc1.4d002a', 'avc1.42002a']) {
    const c = { codec, width: Math.round(w * k), height: Math.round(h * k), framerate: fps, bitrate: Math.round(16e6 * k * k * (fps / 60) ** 0.5), latencyMode: 'quality', avc: { format: 'avc' } };
    if ((await VideoEncoder.isConfigSupported(c).catch(() => null))?.supported) return c;
  }
  return null;
}

/** The whole sound of the film, ready to encode. */
async function mix(player, sound, music) {
  await sound.ready;
  const { edit, tape, api } = player, rate = AAC.sampleRate, ctx = new OfflineAudioContext(2, Math.ceil(edit.secs * rate), rate), out = ctx.createGain();
  out.connect(limiter(ctx)).connect(ctx.destination);
  if (sound.set) {
    const kit = new Kit(ctx, out, sound.set), real = player.s;
    player.seek(0);
    for (let s = 0; s < edit.secs; s += 1 / 60) player.listen(1 / 60, (e, slow) => kit.on(e, slow, s), (slow) => kit.roll(api.skater, slow, s));
    player.seek(real);
  }
  if (tape.song && music.on) {
    const song = await (await fetch(songUrl(tape.song.song))).arrayBuffer().then((b) => ctx.decodeAudioData(b)).catch(() => null);
    if (song) {
      const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = song; src.loop = true;
      g.gain.setValueAtTime(0, 0); g.gain.linearRampToValueAtTime(LEVEL, 0.12);
      const end = edit.secs; g.gain.setValueAtTime(LEVEL, Math.max(0.12, end - 0.7)); g.gain.linearRampToValueAtTime(0, end);
      src.connect(g).connect(out); src.start(0, tape.song.at % song.duration);
    }
  }
  return ctx.startRendering();
}

async function encodeSound(pcm, fail) {
  const samples = []; let config = null, first = null;
  const enc = new AudioEncoder({ error: fail, output: (c, meta) => { config ??= meta?.decoderConfig?.description; first ??= c.timestamp; const data = new Uint8Array(c.byteLength); c.copyTo(data); samples.push({ data, length: 1024, time: 0, key: true }); } });
  enc.configure(AAC);
  const left = pcm.getChannelData(0), right = pcm.getChannelData(pcm.numberOfChannels - 1), N = 4800;
  for (let i = 0; i < pcm.length; i += N) {
    const n = Math.min(N, pcm.length - i), data = new Float32Array(n * 2); data.set(left.subarray(i, i + n)); data.set(right.subarray(i, i + n), n);
    const a = new AudioData({ format: 'f32-planar', sampleRate: pcm.sampleRate, numberOfFrames: n, numberOfChannels: 2, timestamp: Math.round(i / pcm.sampleRate * 1e6), data }); enc.encode(a); a.close();
  }
  await enc.flush(); enc.close();
  const view = config && new Uint8Array(config.buffer ?? config, config.byteOffset ?? 0, config.byteLength);
  return { kind: 'audio', scale: pcm.sampleRate, channels: 2, bitrate: AAC.bitrate, config: view ? view.slice() : Uint8Array.of(0x11, 0x90), samples };
}

const rest = () => new Promise((r) => setTimeout(r, 0)); // lets the page draw its progress and hear a tap on Cancel

/**
 * shape: 'wide' or 'tall'. stage: size(w, h) sets the picture's size in real pixels, null puts the screen's back; draw(); canvas. onProgress(0..1). stop: an AbortSignal.
 * Returns { blob, width, height, secs }, or null if it was stopped.
 */
export async function makeClip({ player, shape, stage, sound, music, onProgress, stop }) {
  const want = settings(SHAPES[shape]), set = await want, was = player.s;
  const [w, h] = set ? [set.width, set.height] : SHAPES[shape].map((n) => Math.round(n * 2 / 3));
  stage.size(w, h); player.cut(w / h);
  try { return set ? await encode({ player, set, stage, sound, music, onProgress, stop }) : await film({ player, w, h, stage, sound, music, onProgress, stop }); } finally { stage.size(null); player.cut(); player.seek(Math.min(was, player.secs)); }
}

async function encode({ player, set, stage, sound, music, onProgress, stop }) {
  let broke = null; const fail = (e) => { broke ??= e; };
  const audio = await encodeSound(await mix(player, sound, music), fail);
  const samples = [], fps = set.framerate, scale = fps * 512, total = Math.ceil(player.secs * fps); let config = null, space = null;
  const enc = new VideoEncoder({ error: fail, output: (c, meta) => {
    if (meta?.decoderConfig?.description) { const d = meta.decoderConfig.description; config ??= new Uint8Array(d.buffer ?? d, d.byteOffset ?? 0, d.byteLength).slice(); space ??= meta.decoderConfig.colorSpace; }
    const data = new Uint8Array(c.byteLength); c.copyTo(data); samples.push({ data, length: 512, time: Math.round(c.timestamp / 1e6 * fps) * 512, key: c.type === 'key' });
  } });
  enc.configure(set);
  player.seek(0);
  for (let i = 0; i < total; i++) {
    if (stop?.aborted) { enc.close(); return null; }
    if (broke) throw broke;
    if (i) player.step(1 / fps, null);
    stage.draw(i / fps);
    const frame = new VideoFrame(stage.canvas, { timestamp: Math.round(i * 1e6 / fps), duration: Math.round(1e6 / fps) });
    enc.encode(frame, { keyFrame: i % (fps * 2) === 0 }); frame.close();
    onProgress(i / total);
    do await rest(); while (enc.encodeQueueSize > 4 && !broke && !stop?.aborted);
  }
  await enc.flush(); enc.close(); if (broke) throw broke;
  const colour = space?.primaries ? [CODES[space.primaries] ?? 1, CODES[space.transfer] ?? 1, CODES[space.matrix] ?? 1, !!space.fullRange] : null;
  const blob = mp4([{ kind: 'video', scale, width: set.width, height: set.height, config, colour, samples }, audio]);
  return { blob, width: set.width, height: set.height, secs: total / fps };
}

/** Without encoders: the replay plays once, at its own pace, and is recorded off the canvas. */
async function film({ player, w, h, stage, sound, music, onProgress, stop }) {
  const type = ['video/mp4;codecs=avc1.64002a,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'].find((t) => window.MediaRecorder?.isTypeSupported(t));
  if (!type) throw new Error('this browser cannot make videos');
  const pcm = await mix(player, sound, music), ctx = sound.ctx, dest = ctx.createMediaStreamDestination(), src = ctx.createBufferSource(); src.buffer = pcm; src.connect(dest);
  const stream = stage.canvas.captureStream(60); for (const t of dest.stream.getAudioTracks()) stream.addTrack(t);
  const rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 12e6, audioBitsPerSecond: 192000 }), parts = [];
  rec.ondataavailable = (e) => e.data.size && parts.push(e.data);
  const done = new Promise((r) => { rec.onstop = r; });
  player.seek(0); stage.draw(0); rec.start(1000); const from = ctx.currentTime + 0.05; src.start(from);
  while (player.s < player.secs && !stop?.aborted) {
    await new Promise((r) => requestAnimationFrame(r));
    player.step(Math.max(0, ctx.currentTime - from - player.s), null); stage.draw(player.s); // the picture follows the sound onProgress(player.s / player.secs);
  }
  rec.stop(); src.stop(); await done; for (const t of stream.getTracks()) t.stop();
  return stop?.aborted ? null : { blob: new Blob(parts, { type: type.split(';')[0] }), width: w, height: h, secs: player.secs };
}
