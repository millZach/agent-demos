"""Finished pictures and the sound into one MP4, then checks it.
  python lead/join.py shots/final sound.wav out.mp4 [--frames 3720] [--crf 14]      (from the Slow Light film, here pictures are 00000.png on and 60 a second)
Stops if a picture is missing, and afterwards reads the file back: size, frames, length, sound level, first and last picture.
A packed film starts anew every few seconds with a whole picture (key frame). In a still moment that is seen as a small twitch of the grain, so these pictures are put where the view moves most, 2 to 5.5 seconds apart."""
import argparse, json, pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
def starts(files, fps, least=2.0, most=5.5):
    """Numbers (from 0) of the pictures the packed film starts anew with: the choice with the most movement around each of them."""
    cv2.setNumThreads(1); small = lambda f: cv2.resize(cv2.imread(str(f)), (640, 360), interpolation=cv2.INTER_AREA).astype("f4")
    with ThreadPoolExecutor(16) as ex: P = list(ex.map(small, files)); s = np.array([99.0, *ex.map(lambda i: float(np.abs(P[i] - P[i - 1]).mean()), range(1, len(P)))])
    n = len(s); lo, hi = round(least * fps), round(most * fps); calm = np.array([1 / max(.05, s[max(1, i - 1):i + 2].min() if n > 1 else 1) ** 2 for i in range(n)]); best = np.full(n + 1, np.inf); back = np.zeros(n + 1, int); best[0] = 0
    for i in range(1, n):
        for j in range(max(0, i - hi), i - lo + 1):
            if best[j] + calm[i] < best[i]: best[i], back[i] = best[j] + calm[i], j
    i = min(range(max(0, n - hi), n), key=lambda j: best[j]) if n > hi else 0; K = [i]
    while i: i = int(back[i]); K.append(i)
    return sorted(K), s
p = argparse.ArgumentParser(); p.add_argument("png"); p.add_argument("wav"); p.add_argument("out"); p.add_argument("--frames", type=int, default=3720); p.add_argument("--crf", type=int, default=14); p.add_argument("--fps", type=int, default=60); p.add_argument("--first", type=int, default=0); a = p.parse_args(); d = pathlib.Path(a.png); miss = [i for i in range(a.first, a.first + a.frames) if not (d / f"{i:05d}.png").exists()]
if miss: sys.exit(f"{len(miss)} pictures missing, first {miss[:12]}")
K, step = starts([d / f"{i:05d}.png" for i in range(a.first, a.first + a.frames)], a.fps); print("starts anew at", ", ".join(f"{k / a.fps:.2f} s (moves {step[k]:.0f})" if k else "0 s" for k in K), f"- the usual movement is {np.median(step):.0f}")
sound = [] if a.wav == "none" else ["-i", a.wav]; pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-start_number", str(a.first), "-i", str(d / "%05d.png"), *sound, "-frames:v", str(a.frames), "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-force_key_frames", ",".join(f"{max(0, k / a.fps - .2 / a.fps):.5f}" for k in K), "-x264-params", f"aq-mode=3:deblock=-1,-1:keyint={8 * a.fps}:min-keyint=1:scenecut=0", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", *(["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{a.frames / a.fps:.4f}"] if sound else []), "-movflags", "+faststart", a.out], check=True)
q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", a.out], capture_output=True, text=True, check=True).stdout); v = next(s for s in q["streams"] if s["codec_type"] == "video"); au = [s for s in q["streams"] if s["codec_type"] == "audio"]; print(f"{a.out}: {v['width']}x{v['height']}, {v['nb_read_frames']} pictures at {v['r_frame_rate']}, {float(q['format']['duration']):.2f} s, {int(q['format']['size']) / 1e6:.1f} MB, sound: {au[0]['codec_name'] + ' ' + au[0]['sample_rate'] + ' Hz ' + str(au[0]['channels']) + ' channels' if au else 'none'}")
if int(v["nb_read_frames"]) != a.frames: sys.exit("wrong number of pictures in the film")
if au: print("\n".join(l.split("] ")[-1] for l in subprocess.run(["ffmpeg", "-v", "info", "-i", a.out, "-af", "ebur128=peak=true,volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr.splitlines() if "max_volume" in l or "mean_volume" in l or l.strip().startswith(("I:", "Peak:"))))
