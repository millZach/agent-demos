"""Drive the film in headless Chrome (GPU) with a throwaway local server.

  python tools/film.py shots 0 1.5 4.5 [--w 1280] [--out out/shots]
  python tools/film.py video [--fps 60] [--w 1920] [--out out/infinite-droste-room.mp4]
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import functools
import http.server
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FILM = HERE.parent / "film"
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
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()


@contextlib.contextmanager
def film(width=1920, height=1080, query="render=1", viewport=None, root: Path = FILM):
    """Yields (page, errors) once every reality is built."""
    errors: list[str] = []
    with serve(root) as url, sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            channel="chrome",
            args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--force_high_performance_gpu"],
        )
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
    ap.add_argument("--out")
    a = ap.parse_args()
    width = a.w or (1280 if a.mode == "shots" else 1920)
    height = width * 9 // 16

    with film(width, height) as (page, errors):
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
                 "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
                stdin=subprocess.PIPE,
            )
            total = DURATION * a.fps
            for i in range(total):
                ff.stdin.write(grab(page, i / a.fps, "image/jpeg", 0.97))
                if i % 300 == 0:
                    print(f"frame {i}/{total}", flush=True)
            ff.stdin.close()
            ff.wait()
        for line in errors[:30]:
            print(line)
        print("console errors/warnings:", len(errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
