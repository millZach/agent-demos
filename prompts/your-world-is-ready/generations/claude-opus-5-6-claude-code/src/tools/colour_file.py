"""colour_file.py   (plain python3 + numpy + ffmpeg) Does the film file keep the colours? Encodes known colours with the same settings as src/film/join.py and reads them back with the formula every player uses for HD (BT.709)."""
import subprocess
import sys

import numpy as np

C = np.array([(200, 60, 40), (40, 160, 60), (30, 60, 200), (230, 190, 40), (120, 120, 120), (250, 160, 90), (20, 110, 130), (180, 60, 150)], np.float32)
W, H = 64 * len(C), 64
im = np.repeat(np.repeat(C[None].astype(np.uint8), 64, 1), 64, 0)
for name, extra in (("as join.py had it", []), ("with -vf scale=out_color_matrix=bt709:out_range=tv", ["-vf", "scale=out_color_matrix=bt709:out_range=tv"])):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", *extra, "-c:v", "libx264", "-crf", "8", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "/tmp/colour_test.mp4"]
    subprocess.run(cmd, input=im.tobytes() * 5, check=True)
    r = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "/tmp/colour_test.mp4", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout, np.uint8)
    y = r[:W * H].reshape(H, W).astype(np.float32)[32, 32::64]
    u = r[W * H:W * H * 5 // 4].reshape(H // 2, W // 2).astype(np.float32)[16, 16::32]
    v = r[W * H * 5 // 4:W * H * 3 // 2].reshape(H // 2, W // 2).astype(np.float32)[16, 16::32]
    Y, U, V = (y - 16) * 255 / 219, (u - 128) * 255 / 224, (v - 128) * 255 / 224
    B = np.stack([Y + 1.5748 * V, Y - .1873 * U - .4681 * V, Y + 1.8556 * U], 1)
    print(name)
    for a, b in zip(C, B):
        print("   ", a.astype(int), "->", np.round(b).astype(int), " off by", int(np.abs(a - b).max().round()))
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
