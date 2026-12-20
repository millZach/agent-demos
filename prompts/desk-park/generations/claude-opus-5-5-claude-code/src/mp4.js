// Puts encoded pictures and sound into an MP4 file: H.264 and AAC, the index in front so it starts playing at once.
const bytes = (...parts) => {
  const list = parts.flat(9).map((p) => (typeof p === 'string' ? new TextEncoder().encode(p) : p instanceof Uint8Array ? p : Uint8Array.of(p)));
  const out = new Uint8Array(list.reduce((n, a) => n + a.length, 0)); let at = 0;
  for (const a of list) { out.set(a, at); at += a.length; }
  return out;
};
const u16 = (n) => Uint8Array.of(n >> 8 & 255, n & 255);
const u32 = (n) => { n = Math.round(n); return Uint8Array.of(n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255); };
const table = (list) => { const d = new DataView(new ArrayBuffer(list.length * 4)); list.forEach((n, i) => d.setUint32(i * 4, Math.round(n))); return new Uint8Array(d.buffer); };
const box = (type, ...body) => { const b = bytes(body); return bytes(u32(b.length + 8), type, b); };
const full = (type, version, flags, ...body) => box(type, version, [flags >> 16 & 255, flags >> 8 & 255, flags & 255].map((n) => Uint8Array.of(n)), ...body);
const zeros = (n) => new Uint8Array(n);
const MATRIX = bytes([0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000].map(u32));
const TICKS = 1000; // of the whole film, a second

/** Neighbours that are equal, as [how many, value]. */
const runs = (list) => { const out = []; for (const v of list) { const last = out.at(-1); if (last?.[1] === v) last[0]++; else out.push([1, v]); } return out; };
const descriptor = (tag, ...body) => { const b = bytes(body); return bytes(tag, b.length, b); };

function videoEntry(t) {
  const colour = t.colour ? box('colr', 'nclx', t.colour.slice(0, 3).map(u16), t.colour[3] ? 0x80 : 0) : zeros(0);
  return box('avc1', zeros(6), u16(1), zeros(16), u16(t.width), u16(t.height), u32(0x480000), u32(0x480000), u32(0), u16(1), zeros(32), u16(24), u16(0xffff), box('avcC', t.config), colour);
}
function audioEntry(t) {
  const es = descriptor(3, u16(0), 0, descriptor(4, 0x40, 0x15, zeros(3), u32(t.bitrate), u32(t.bitrate), descriptor(5, t.config)), descriptor(6, 2));
  return box('mp4a', zeros(6), u16(1), zeros(8), u16(t.channels), u16(16), u32(0), u32(t.scale * 65536 % 4294967296), full('esds', 0, 0, es));
}

/**
 * tracks: [{ kind: 'video' | 'audio', scale (ticks a second), config (avcC or AudioSpecificConfig), samples: [{ data, time, length, key }] in the order they were encoded,
 *   skip (ticks to leave out at the start), video: width, height, colour [primaries, transfer, matrix, full range]; audio: channels, bitrate }]
 */
export function mp4(tracks) {
  // half a second of one track, then half a second of the other
  const chunks = [];
  tracks.forEach((t, track) => { let dts = 0, c = null; t.samples.forEach((s) => { const at = Math.floor(dts / t.scale * 2); if (!c || c.at !== at) chunks.push(c = { at, track, samples: [] }); c.samples.push(s); dts += s.length; }); });
  chunks.sort((a, b) => a.at - b.at || a.track - b.track);

  const index = (start) => {
    let at = start; for (const c of chunks) { c.offset = at; for (const s of c.samples) at += s.data.length; }
    const secs = tracks.map((t) => (t.samples.reduce((n, s) => n + s.length, 0) - (t.skip ?? 0)) / t.scale);
    const traks = tracks.map((t, i) => {
      const mine = chunks.filter((c) => c.track === i), total = t.samples.reduce((n, s) => n + s.length, 0), video = t.kind === 'video';
      // pictures may be encoded in another order than they are shown in
      let dts = 0; const late = t.samples.map((s) => { const d = s.time - dts; dts += s.length; return d; }), shift = video ? Math.max(0, -Math.min(...late)) : 0, mixed = video && late.some((d) => Math.abs(d) > 1);
      const starts = []; mine.forEach((c, n) => { if (mine[n - 1]?.samples.length !== c.samples.length) starts.push(n + 1, c.samples.length, 1); });
      const times = runs(t.samples.map((s) => s.length)), keys = t.samples.flatMap((s, n) => (s.key ? [n + 1] : []));
      const stbl = box('stbl', full('stsd', 0, 0, u32(1), video ? videoEntry(t) : audioEntry(t)), full('stts', 0, 0, u32(times.length), table(times.flat())),
        mixed ? (() => { const r = runs(late.map((d) => Math.round(d + shift))); return full('ctts', 0, 0, u32(r.length), table(r.flat())); })() : zeros(0),
        video ? full('stss', 0, 0, u32(keys.length), table(keys)) : zeros(0),
        full('stsc', 0, 0, u32(starts.length / 3), table(starts)), full('stsz', 0, 0, u32(0), u32(t.samples.length), table(t.samples.map((s) => s.data.length))), full('stco', 0, 0, u32(mine.length), table(mine.map((c) => c.offset))));
      const skip = (t.skip ?? 0) + (mixed ? shift : 0);
      return box('trak',
        full('tkhd', 0, 3, u32(0), u32(0), u32(i + 1), u32(0), u32(secs[i] * TICKS), zeros(8), u16(0), u16(0), u16(video ? 0 : 0x100), u16(0), MATRIX, u32((t.width ?? 0) * 65536), u32((t.height ?? 0) * 65536)),
        skip ? box('edts', full('elst', 0, 0, u32(1), u32(secs[i] * TICKS), u32(skip), u32(0x10000))) : zeros(0),
        box('mdia', full('mdhd', 0, 0, u32(0), u32(0), u32(t.scale), u32(total), u16(0x55c4), u16(0)), full('hdlr', 0, 0, u32(0), video ? 'vide' : 'soun', zeros(12), video ? 'Pictures\0' : 'Sound\0'),
          box('minf', video ? full('vmhd', 0, 1, zeros(8)) : full('smhd', 0, 0, zeros(4)), box('dinf', full('dref', 0, 0, u32(1), full('url ', 0, 1))), stbl)));
    });
    return box('moov', full('mvhd', 0, 0, u32(0), u32(0), u32(TICKS), u32(Math.max(...secs) * TICKS), u32(0x10000), u16(0x100), zeros(10), MATRIX, zeros(24), u32(tracks.length + 1)), ...traks);
  };

  const type = box('ftyp', 'isom', u32(512), 'isomiso2avc1mp41'), size = chunks.reduce((n, c) => n + c.samples.reduce((m, s) => m + s.data.length, 0), 0);
  const head = type.length + index(0).length + 8;
  return new Blob([type, index(head), u32(size + 8), 'mdat', ...chunks.flatMap((c) => c.samples.map((s) => s.data))], { type: 'video/mp4' });
}
