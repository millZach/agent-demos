"""Puts pictures that were drawn again into the finished film. Everything outside of them stays as it is, bit for bit, up to the next key frame behind them.
  python take/repair.py old.mp4 out/r/R/png sound.wav new.mp4 --first 797 --last 1108 --fade 12 --keys 14.55,17.35
How: the packed film is kept from its start to the last place before the first new picture where a cut is clean, and again from the first key frame behind the last one. Between the two places it is packed anew, with the same settings:
old pictures come straight out of the packed film, new ones from the png folder, and at both ends the one fades into the other. The sound is packed anew as a whole from the wav."""
import argparse, fractions, json, pathlib, subprocess, sys, tempfile, time
import numpy as np, av
p = argparse.ArgumentParser(); p.add_argument("old"); p.add_argument("png"); p.add_argument("wav"); p.add_argument("out"); p.add_argument("--first", type=int, required=True); p.add_argument("--last", type=int, required=True); p.add_argument("--fade", type=int, default=12); p.add_argument("--keys", default=""); p.add_argument("--fps", type=int, default=60); p.add_argument("--crf", default="14"); p.add_argument("--boost", type=float, default=1.6, help="how many more bits the old pictures get in the part that is packed anew, so that the second packing takes nothing from them"); p.add_argument("--threads", type=int, default=24); a = p.parse_args(); t0 = time.time(); say = lambda *q: print(f"{time.time() - t0:5.1f} s", *q, flush=True)
W, H, N = 2560, 1440, 2560 * 1440 * 3 // 2; YUV = "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p"; tmp = pathlib.Path(tempfile.mkdtemp(dir=pathlib.Path(a.out).resolve().parent))
def packets(f):
    """Every packet of the picture track in the order it is decoded: (number of the picture it shows, key frame or not, bytes)."""
    with av.open(str(f)) as c: s = c.streams.video[0]; tick = s.time_base; L = [(int(round(float(q.pts * tick) * a.fps)), bool(q.is_keyframe), bytes(q)) for q in c.demux(s) if q.size]; return L, bytes(s.codec_context.extradata)
P, head = packets(a.old); total = len(P); show = np.array([q[0] for q in P]); top = np.maximum.accumulate(show); clean = [i for i in range(1, total) if top[i - 1] == i - 1]; f0, f1 = a.first - 1, a.last - 1          # clean: the first i packets are just the first i pictures
A = max(i for i in clean if i <= f0); Z = min((q[0] for q in P if q[1] and q[0] > f1), default=total); say(f"{total} pictures; kept: 0 to {A - 1} ({A / a.fps:.3f} s) and {Z} to the end ({Z / a.fps:.3f} s); packed anew: {Z - A} pictures")
j = next(i for i in range(total) if show[i] == Z and P[i][1]) if Z < total else total; assert j == Z and sorted(show[:A]) == list(range(A)) and sorted(show[j:]) == list(range(Z, total))
old = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.old, "-vf", f"select='between(n,{A},{Z - 1})'", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE, bufsize=N)
new = subprocess.Popen(["ffmpeg", "-v", "error", "-framerate", str(a.fps), "-start_number", str(a.first), "-i", f"{a.png}/%04d.png", "-frames:v", str(a.last - a.first + 1), "-vf", YUV, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE, bufsize=N)
keys = [0] + [int(round(float(k) * a.fps)) - A for k in a.keys.split(",") if k]; zones = "/".join(f"{x},{y},b={a.boost}" for x, y in ((0, f0 - A - 1), (f1 - A + 1, Z - A - 1)) if y > x)
seg = tmp / "seg.mp4"; enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-framerate", str(a.fps), "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", a.crf, "-threads", str(a.threads), "-force_key_frames", ",".join(f"{max(0, k / a.fps - .2 / a.fps):.5f}" for k in keys), "-x264-params", f"aq-mode=3:deblock=-1,-1:keyint={8 * a.fps}:min-keyint=1:scenecut=0" + (f":zones={zones}" if zones else ""), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", str(seg)], stdin=subprocess.PIPE)
s = lambda x: x * x * (3 - 2 * x); differ = []
for i in range(A, Z):
    o = old.stdout.read(N); assert len(o) == N, f"old picture {i}"
    if f0 <= i <= f1:
        n = new.stdout.read(N); assert len(n) == N, f"new picture {i + 1}"; w = 1.0
        if i - f0 < a.fade: w = s((i - f0 + 1) / (a.fade + 1))
        if f1 - i < a.fade: w = min(w, s((f1 - i + 1) / (a.fade + 1)))
        if w < 1: x, y = np.frombuffer(o, "u1").astype("f4"), np.frombuffer(n, "u1").astype("f4"); d = np.abs(x - y)[:W * H]; differ.append((i + 1, float(d.mean()), float(np.percentile(d, 99.9)))); n = np.rint(x * (1 - w) + y * w).astype("u1").tobytes()
        o = n
    enc.stdin.write(o)
enc.stdin.close(); assert enc.wait() == 0 and old.wait() == 0 and new.wait() == 0; say("shared pictures differ by (levels on average, 99.9 % under):", ", ".join(f"{k}: {x:.2f}, {y:.0f}" for k, x, y in differ))
Q, head2 = packets(seg); assert len(Q) == Z - A and sorted(q[0] for q in Q) == list(range(Z - A)); say("same packing data (SPS and PPS) in both:", head == head2, f"| packed anew: {sum(len(q[2]) for q in Q) / 1e6:.1f} MB, before {sum(len(q[2]) for q in P[A:Z]) / 1e6:.1f} MB; whole pictures at", ", ".join(f"{(q[0] + A) / a.fps:.2f} s" for q in Q if q[1]))
if head != head2: sys.exit(f"the two parts cannot be put together:\n{head.hex()}\n{head2.hex()}")
snd = tmp / "snd.m4a"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.wav, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{total / a.fps:.4f}", str(snd)], check=True)
ALL = P[:A] + [(q[0] + A, q[1], q[2]) for q in Q] + P[Z:]; tick = 256; mid = tmp / "video.mp4"
with av.open(a.old) as c, av.open(str(mid), "w") as o:
    v = c.streams.video[0]; w = o.add_stream_from_template(v); w.time_base = fractions.Fraction(1, a.fps * tick)
    late = max(k - q[0] for k, q in enumerate(ALL))                                       # how many pictures the decoder is ahead of the show
    for k, (n, key, b) in enumerate(ALL): q = av.Packet(b); q.stream = w; q.time_base = w.time_base; q.pts, q.dts, q.duration = n * tick, (k - late) * tick, tick; q.is_keyframe = key; o.mux(q)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mid), "-i", str(snd), "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", a.out], check=True); [f.unlink() for f in tmp.iterdir()]; tmp.rmdir(); say("written", a.out, f"{pathlib.Path(a.out).stat().st_size / 1e6:.1f} MB")
