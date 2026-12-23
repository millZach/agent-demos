"""python lead/against_preview.py <final video at 60> [approved preview at 30]    every second picture of the final against the picture of the approved preview at the same moment (480 x 270, softened).
Prints the usual difference and the places that stand out. Fast rides differ because the final's exposure is half as long; anything else that stands out must be looked at."""
import subprocess, sys, numpy as np, cv2
F, P = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'review/film/preview_A.mp4'; W, H = 480, 270; N = W * H * 3
def video(p, vf): return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', vf + f'scale={W}:{H}:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=N * 4)
a, b = video(F, "select='not(mod(n,2))',setpts=N/30/TB,"), video(P, ''); R = []; soft = lambda x: cv2.GaussianBlur(np.frombuffer(x, np.uint8).reshape(H, W, 3).astype(np.float32), (0, 0), 1.6)
while True:
    x, y = a.stdout.read(N), b.stdout.read(N)
    if len(x) < N or len(y) < N: break
    x, y = soft(x), soft(y); e = np.abs(x - y).mean(2); R.append((e.mean(), x.mean() - y.mean(), np.median(e)))
R = np.array(R); print(f'{len(R)} pictures compared (final has {"more" if len(x) == N else "no more"}, preview has {"more" if len(y) == N else "no more"}); usual difference {np.median(R[:, 0]):.2f} of 255, brightness {np.median(R[:, 1]):+.2f}')
for i in range(0, len(R), 60): s = R[i:i + 60]; print(f'{i / 30:4.0f} s  difference {s[:, 0].mean():5.2f} (most {s[:, 0].max():5.2f} at {(i + s[:, 0].argmax()) / 30:5.2f})   brightness {s[:, 1].mean():+5.2f} (from {s[:, 1].min():+.1f} to {s[:, 1].max():+.1f})')
