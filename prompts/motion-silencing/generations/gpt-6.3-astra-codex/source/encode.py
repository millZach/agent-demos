"""Pipe the timed RGB artwork to an ordinary, full-rate H.264 MP4."""
from pathlib import Path
import subprocess

from illusion import FPS, SECONDS


def encode(draw, width, height, destination, audio=None):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{width}x{height}", "-framerate", str(FPS), "-i", "pipe:0"]
    if audio:
        cmd.extend(["-i", str(audio), "-map", "0:v", "-map", "1:a",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
    cmd.extend(["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:v", "libx264", "-threads", "5", "-preset", "fast", "-crf", "15",
                "-maxrate", "13M", "-bufsize", "20M", "-g", str(2*FPS),
                "-t", str(SECONDS), "-metadata", "title=Motion Silencing",
                "-movflags", "+faststart", str(destination)])
    Path(destination).parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for index in range(SECONDS*FPS):
            frame = draw(index/FPS)
            assert frame.shape == (height,width,3)
            encoder.stdin.write(memoryview(frame))
            if index%180 == 0:
                print(f"{index//FPS} / {SECONDS} s", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")
