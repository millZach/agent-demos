"""How fast the view turns and how suddenly that changes, picture by picture over the whole film, the old way against the new one. System Python, no Blender.
  python take/turns.py ../prev5 ../film look/take/turns.jpg [--fps 30]
Turning: degrees a second from one picture to the next (yaw, tilt and roll together). Change: by how many degrees a second the turning itself differs from one picture to the next (as an arrow, so a turn that swings round counts too); walking gives 1 to 3 all the time, a jerk stands out."""
import pathlib, subprocess, sys
import numpy as np
if sys.argv[1] == "one":          # inside one tree: its own path, in its own process
    R = pathlib.Path(sys.argv[2]).resolve(); sys.path[:0] = [str(R / "take"), str(R / "src")]; import path
    fps = float(sys.argv[4]); T = np.arange(0, 25 + .5 / fps, 1 / fps)[: int(25 * fps)]; M = np.array([np.asarray(path.matrix(t), float)[:3, :4] if np.asarray(path.matrix(t)).shape[1] == 4 else np.column_stack([np.asarray(path.matrix(t))[:3, :3], path.eye(t)[0]]) for t in T]); np.savez(sys.argv[3], T=T, M=M, eye=np.array([path.eye(t)[0] for t in T]), yaw=np.array([path.eye(t)[1] for t in T]), tilt=np.array([path.eye(t)[2] for t in T])); sys.exit()
def measure(z):
    M = z["M"][:, :3, :3]; T = z["T"]; f = 1 / (T[1] - T[0]); R = np.einsum("nji,njk->nik", M[:-1], M[1:]); c = np.clip((np.trace(R, axis1=1, axis2=2) - 1) / 2, -1, 1); a = np.arccos(c); w = np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], 1) / np.maximum(2 * np.sin(a), 1e-9)[:, None] * a[:, None]; w = np.degrees(w) * f
    v = np.diff(z["eye"], axis=0) * f; return dict(T=T, turn=np.linalg.norm(w, axis=1), change=np.linalg.norm(np.diff(w, axis=0), axis=1), go=np.linalg.norm(v, axis=1), gain=np.linalg.norm(np.diff(v, axis=0), axis=1), yaw=z["yaw"], tilt=z["tilt"], f=f)
if __name__ == "__main__":
    fps = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 30.0; Z = []; Q = [subprocess.Popen([sys.executable, __file__, "one", r, f"/dev/shm/turns_{i}.npz", str(fps)]) for i, r in enumerate(sys.argv[1:3])]; [q.wait() for q in Q]; A, B = (measure(np.load(f"/dev/shm/turns_{i}.npz")) for i in range(2))
    for n, X in (("old", A), ("new", B)):
        c, t = X["change"], X["turn"]; print(f"{n}: fastest turn {t.max():.0f} degrees a second at {X['T'][t.argmax()]:.2f} s; change from picture to picture: middle {np.median(c):.1f}, 99 % under {np.percentile(c, 99):.1f}, largest {c.max():.1f} at {X['T'][c.argmax() + 1]:.2f} s; fastest going {X['go'].max():.1f} m/s, its largest change {X['gain'].max():.2f} m/s at {X['T'][X['gain'].argmax() + 1]:.2f} s")
        k = c > (8 if fps == 30 else 4); i = np.flatnonzero(np.diff(np.r_[0, np.convolve(k, np.ones(5), "same") > 0, 0].astype(int)))
        for a, b in zip(i[::2], i[1::2]): j = a + c[a:b].argmax(); print(f"   {X['T'][a + 1]:5.2f} to {X['T'][min(b, len(c) - 1) + 1]:5.2f} s: change up to {c[j]:4.1f} at {X['T'][j + 1]:5.2f} s, turning {t[j]:.0f} -> {t[j + 1]:.0f} degrees a second, largest turn there {t[a:b].max():.0f}")
    import cv2; W, H = 2400, 1500; im = np.full((H, W, 3), 255, "u1"); x = lambda t: int(90 + t * (W - 120) / 25); y0 = 40
    for key, name, top in (("turn", "turning, degrees a second", 90), ("change", "change of the turning from picture to picture, degrees a second", 24), ("go", "going, metres a second", 8), ("yaw", "where we look: right +, left - (degrees)", 0), ("tilt", "how far down we look (degrees)", 0)):
        h = 250; lo, hi = (0, top) if top else (min(A[key].min(), B[key].min()) - 3, max(A[key].max(), B[key].max()) + 3); y = lambda v: int(y0 + h - (np.clip(v, lo, hi) - lo) / (hi - lo) * h); cv2.putText(im, name, (90, y0 - 8), 0, .8, (0, 0, 0), 2, cv2.LINE_AA)
        for g in np.linspace(lo, hi, 5): cv2.line(im, (90, y(g)), (W - 30, y(g)), (225, 225, 225), 1); cv2.putText(im, f"{g:.0f}", (20, y(g) + 8), 0, .7, (0, 0, 0), 1, cv2.LINE_AA)
        for s in range(26): cv2.line(im, (x(s), y0), (x(s), y0 + h), (215, 215, 215) if s % 5 else (150, 150, 150), 1); cv2.putText(im, str(s), (x(s) - 8, y0 + h + 22), 0, .6, (90, 90, 90), 1, cv2.LINE_AA)
        for X, col, w in ((A, (60, 60, 230), 2), (B, (190, 110, 0), 3)): v = X[key]; o = len(X["T"]) - len(v); cv2.polylines(im, [np.array([(x(X["T"][i + o]), y(v[i])) for i in range(len(v))], "i4")], False, col, w, cv2.LINE_AA)
        y0 += h + 42
    cv2.putText(im, "red: the preview (old path)   blue: the new path", (1500, 28), 0, .9, (0, 0, 0), 2, cv2.LINE_AA); cv2.imwrite(sys.argv[3], im, [1, 90]); print(sys.argv[3])
