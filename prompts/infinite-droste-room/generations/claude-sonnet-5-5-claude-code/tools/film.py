"""Drive the film in headless Chrome (GPU) with a throwaway local server.

  python tools/film.py shots 0 1.5 4.5 [--w 1280] [--out out/shots]
  python tools/film.py video [--fps 60] [--w 1920] [--crf 18] [--out out/infinite-droste-room.mp4]

Windows uses the installed Chrome. Elsewhere set CHROME_PATH, or have chromium on PATH.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import functools
import http.server
import os
import shutil
import subprocess
import sys
import threading
import time
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FILM = HERE.parent / "film"
MUSIC = FILM / "audio" / "waltz.m4a"  # written by tools/score.py; 0.5 s of padding in front
DURATION = 45


class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


@contextlib.contextmanager
def serve(root: Path):
    # the film loads many modules at once; the default queue of 5 refuses some of them
    http.server.ThreadingHTTPServer.request_queue_size = 64
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()


def launch_options() -> dict:
    """The browser and the flags that put WebGL on the real GPU for this system."""
    common = ["--enable-gpu", "--ignore-gpu-blocklist"]
    if sys.platform == "win32":
        return {"channel": "chrome", "args": common + ["--use-angle=d3d11", "--force_high_performance_gpu"]}
    exe = os.environ.get("CHROME_PATH") or shutil.which("chromium") or shutil.which("google-chrome-stable")
    backend = os.environ.get("ANGLE", "vulkan")  # "gl-egl" where the machine has no working Vulkan
    return {"executable_path": exe, "args": common + [f"--use-angle={backend}", "--use-gl=angle"] + (["--enable-features=Vulkan"] if backend == "vulkan" else [])}


def gpu_name(page) -> str:
    return page.evaluate(
        "() => { const g = window.__film.pipeline.renderer.getContext(); const e = g.getExtension('WEBGL_debug_renderer_info');"
        " return g.getParameter(e.UNMASKED_RENDERER_WEBGL); }"
    )


def free_ram_gb() -> float:
    if sys.platform == "win32":
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total", "free", "tpf", "apf", "tv", "av", "ave")]

        m = Status(length=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.free / 2**30
    with open("/proc/meminfo") as f:
        return next(int(line.split()[1]) for line in f if line.startswith("MemAvailable")) / 2**20


@contextlib.contextmanager
def gpu_lock():
    """One film render at a time on this machine, across every copy of these tools."""
    if os.environ.get("DROSTE_PARALLEL"):  # a render VM with room for several browsers at once
        yield
        return
    path = Path(tempfile.gettempdir()) / "droste-gpu.lock"
    with open(path, "a+b") as f:
        while True:
            try:
                if sys.platform == "win32":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                time.sleep(0.5)
        try:
            # a render takes 1 to 2 GB; leave 4 GB free for other work
            while free_ram_gb() < 5.5:
                print(f"waiting for memory: {free_ram_gb():.1f} GB free", file=sys.stderr, flush=True)
                time.sleep(15)
            yield
        finally:
            if sys.platform == "win32":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


@contextlib.contextmanager
def film(width=1920, height=1080, query="render=1", viewport=None, root: Path = FILM):
    """Yields (page, errors) once every reality is built."""
    errors: list[str] = []
    with gpu_lock(), serve(root) as url, sync_playwright() as p:
        browser = p.chromium.launch(headless=True, **launch_options())
        page = browser.new_page(viewport=viewport or {"width": width, "height": height})
        page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.goto(f"{url}/index.html?{query}&w={width}&h={height}")
        try:
            page.wait_for_function("window.__film && window.__film.ready", timeout=120_000)
        except Exception:
            print("\n".join(errors[:40]), file=sys.stderr)
            raise
        try:
            yield page, errors
        finally:
            browser.close()


def grab(page, t: float, fmt="image/png", quality=0.95) -> bytes:
    data = page.evaluate(
        "([t, f, q]) => { window.__film.setTime(t); return document.getElementById('view').toDataURL(f, q); }",
        [t, fmt, quality],
    )
    return base64.b64decode(data.split(",", 1)[1])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["shots", "video"])
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--w", type=int)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--out")
    a = ap.parse_args()
    width = a.w or (1280 if a.mode == "shots" else 1920)
    height = width * 9 // 16

    with film(width, height) as (page, errors):
        gpu = gpu_name(page)
        print("GPU:", gpu)
        if "SwiftShader" in gpu and a.mode == "video":
            raise SystemExit("software rendering; refusing to render the film")
        print("switch times:", [round(s, 3) for s in page.evaluate("window.__film.switches")])
        if a.mode == "shots":
            out = Path(a.out or "out/shots")
            out.mkdir(parents=True, exist_ok=True)
            for t in a.times:
                (out / f"t{t:06.2f}.png").write_bytes(grab(page, t))
        else:
            out = Path(a.out or "out/infinite-droste-room.mp4")
            out.parent.mkdir(parents=True, exist_ok=True)
            ff = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(a.fps), "-i", "-",
                 "-ss", "0.5", "-t", str(DURATION), "-i", str(MUSIC), "-map", "0:v", "-map", "1:a",
                 # the captured JPEGs are full-range BT.601; HD players expect limited BT.709
                 "-vf", "scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                 "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-c:a", "aac", "-b:a", "192k",
                 "-movflags", "+faststart", str(out)],
                stdin=subprocess.PIPE,
            )
            total = DURATION * a.fps
            for i in range(total):
                ff.stdin.write(grab(page, i / a.fps, "image/jpeg", 0.97))
                if i % 300 == 0:
                    print(f"frame {i}/{total}", flush=True)
            ff.stdin.close()
            if ff.wait() != 0:
                raise SystemExit("ffmpeg failed")
        for line in errors[:30]:
            print(line)
        print("console errors/warnings:", len(errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
