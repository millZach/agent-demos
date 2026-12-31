"""chkfilm.py FILM PICTURES [FIRST]: the film file against the finished pictures: number, order, brightness, colour, black or frozen pictures (320x180, all pictures)"""
import sys, subprocess, json, cv2, numpy as np; from multiprocessing import Pool
F, D = sys.argv[1], sys.argv[2]; A = int(sys.argv[3]) if len(sys.argv) > 3 else 0; R = "/root/collie/raw/"; w, h = 320, 180
def pic(n): cv2.setNumThreads(1); x = cv2.imread(R + D + "/%04d.jpg" % n); return cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA)[..., ::-1]
if __name__ == "__main__":
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", F], capture_output=True, text=True).stdout)
    for s in j["streams"]: print({k: s.get(k) for k in ("codec_name", "profile", "level", "width", "height", "pix_fmt", "r_frame_rate", "nb_frames", "duration", "start_time", "bit_rate", "color_range", "color_space", "color_transfer", "color_primaries", "sample_rate", "channels") if s.get(k) is not None})
    print("size %s bytes, %s s, %.1f Mb/s" % (j["format"]["size"], j["format"]["duration"], float(j["format"]["bit_rate"]) / 1e6))
    p = subprocess.run(["ffmpeg", "-v", "error", "-threads", "12", "-i", F, "-map", "0:v:0", "-fps_mode", "passthrough", "-vf", "scale=%d:%d:flags=area+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv:out_range=pc" % (w, h), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True); print("decode errors:", p.stderr.decode()[:300] or "none")
    v = np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w, 3); N = len(v)
    with Pool(10) as P: q = np.array(P.map(pic, range(A, A + N), 8))
    d = v.astype(np.int16) - q; m = np.abs(d).mean((1, 2, 3)); c = d.mean((1, 2)); print(N, "pictures | mean difference %.2f, worst %.2f at %d | brightness and colour shift R %.2f G %.2f B %.2f, worst picture %.2f" % (m.mean(), m.max(), A + m.argmax(), *c.mean(0), np.abs(c).max()))
    s = [np.abs(v[max(0, -o):N - max(0, o)].astype(np.int16) - q[max(0, o):N - max(0, -o)]).mean() for o in (-1, 0, 1)]; print("order: difference one picture early %.2f, in place %.2f, one late %.2f" % tuple(s))
    e = np.abs(np.diff(v.astype(np.int16), axis=0)).mean((1, 2, 3)); b = v.mean((1, 2, 3)); print("darkest picture %.1f at %d, least change to the next %.2f at %d" % (b.min(), A + b.argmin(), e.min(), A + e.argmin()))
