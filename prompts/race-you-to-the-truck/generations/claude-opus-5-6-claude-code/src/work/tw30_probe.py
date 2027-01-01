"""numbers from the film's scene (no picture): ground, trees, his path and the camera around the high log and the jump -> cache/tw30_probe.npz"""
import os, sys, math, time; os.environ["FPS"] = "120"; sys.path.insert(0, "/root/collie/work"); T9 = time.time()
sys.argv = ["x", "--", "--frames", "1-1", "--size", "1600x900", "--spp", "8", "--open", "--noown", "--exr", "--nat", "--fogl", "260", "--foge", ".012", "--horizon", ".013", "--out", "/root/collie/cache/tw30_none", "--cpu"]
P_ = "/root/collie/work/scene30.py"; S_ = open(P_, encoding="utf-8").read(); S_ = S_[:S_.index("WOOD30 = {}")]; __file__ = P_
exec(compile(S_, P_, "exec")); print("PROBE built %.0f s, memory %.1f GB" % (time.time() - T9, int(open("/proc/self/statm").read().split()[1]) * 4096 / 2 ** 30), flush=True)
lc = Apt + (Ppt - Apt) * .40
def grid(cx, cy, hx, hy, st): x, y = np.arange(cx - hx, cx + hx, st), np.arange(cy - hy, cy + hy, st); X, Y = np.meshgrid(x, y, indexing="ij"); q = np.c_[X.ravel(), Y.ravel()]; return x, y, np.concatenate([ground(q[k:k + 4000])[0] for k in range(0, len(q), 4000)]).reshape(X.shape)
gx, gy, gz = grid(lc[0], lc[1], 10, 6, .1); lip = C.at(C.S_LIP); jx, jy, jz = grid(lip[0], lip[1], 2.2, 5.5, .04)
tr = trees[np.hypot(trees[:, 0] - lc[0], trees[:, 1] - lc[1]) < 16]; Q = np.array([[a, l] for a in np.arange(C.S_LIP - 4.4, C.S_LIP + 2., .04) for l in np.arange(-1.6, 1.61, .04)]); tz_ = trail_z(Q[:, 0], Q[:, 1], "Z").reshape(-1, 81)
k = slice(3400, 3800); np.savez("/root/collie/cache/tw30_probe.npz", lc=lc, Apt=Apt, Ppt=Ppt, gx=gx, gy=gy, gz=gz, jx=jx, jy=jy, jz=jz, lip=lip, trees=tr, trail=tz_, cam_pos=np.array(C.cam_pos), cam_rot=np.array(C.cam_rot), lens=np.array(C.lens), eye=np.array(C.eye), dog=np.array(C.dog), s_d=np.array(C.s_d), kick=C.kick(np.arange(C.S_LIP - 4.4, C.S_LIP + 2., .04)))
print("PROBE saved", lc, len(tr), flush=True)
