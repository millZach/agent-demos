"""Processor half of the build: sculpt, muscles, maps, every hair. Writes out/face/<who>.npz and three maps.
  py/bin/python face/make.py us [fine .5] [size of the maps 4096] [form | maps | all]      form and maps can run side by side"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np
import shape, muscles, inside, hair, paint, shirt


def main(who, fine=.5, size=4096, parts="all"):
    import cv2
    t0 = time.time(); h = shape.head(who); m = int(who == "stranger"); fine = max(fine, .8) if parts == "maps" else fine; r = shape.mesh(h, fine, 1.45 if fine < .7 else 2.0, 4 if fine < .7 else 2); v, f, S = r["v"], r["f"], r["sym"]; D = {}; say = lambda x: print(f"  {time.time() - t0:5.1f} s {x}", flush=True)
    world = lambda P: shape.to_world(P.reshape(-1, 3), m).reshape(P.shape); muscles.CHIN = (8.5, .40) if who == "stranger" else muscles.CHIN; muscles.JOY = who == "stranger"; use = [k for k in muscles.NAMES if who == "us" or k not in ("pucker", "press", "flare", "down")]; inside.LIMB, inside.CORNEA, inside.ARC = (6.5, 8.4, .0065) if who == "stranger" else (inside.LIMB, inside.CORNEA, inside.ARC); F = muscles.fields(S, h.a); say("muscles")
    D["skin_v"], D["skin_f"], D["skin_uv"] = v.astype("f4"), f.astype("i4"), paint.corners(S, f).astype("f4"); D["keys"] = np.array(use); D["skin_k"] = np.stack([F[k] for k in use]).astype("f2")
    ax, L = np.abs(S[:, 0]), h.a[shape.LIPZ]; yl = muscles._mouth(ax, h.a)[:, 5]; yb = yl - 8.2 - .9 * np.maximum(0, ax - h.a[shape.W_]) - 1.7 * np.maximum(0, L - 5 - S[:, 2]) - .35 * np.maximum(0, S[:, 2] - L - 7); D["skin_in"] = (muscles.ss(yb + 3.2, yb + .4, S[:, 1]) * (ax < 32) * (np.abs(S[:, 2] - L) < 20) * (S[:, 1] > -46)).astype("f4")
    beard = hair.beardmask(S, h) if who == "stranger" else np.zeros(len(S)); hl = hair.hairline(S, who); bw = hair.browmask(S, who)[0] * (1 - hl); say("masks")
    if parts != "form":
        R, C, M = paint.maps(who, h, v, S, f, np.clip(hl + .50 * beard ** 1.4, 0, 1), bw, size); os.makedirs(f"{HERE}/out/face", exist_ok=True)
        for n, i in (("relief", R), ("colour", C)):
            cv2.imwrite(f"{HERE}/out/face/{who}_{n}.png", i[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        cv2.imwrite(f"{HERE}/out/face/{who}_mask.png", cv2.resize(M, (size // 2, size // 2), interpolation=cv2.INTER_AREA)[..., ::-1]); say("maps")
    if parts == "maps":
        return
    N = hair.normals(S, f)
    sets = dict(hair=hair.curls(h, S, f, N, hl * (S[:, 2] > -46)) if who == "us" else hair.short(h, S, f, N, hl), brows=hair.brows(h, who, S, f, N), lashes=hair.lashes(h, who), down=hair.down(h, who, S, f, N, 1 - np.clip(hl + bw, 0, 1)))
    if who == "stranger":
        sets["beard"] = hair.beard(h, S, f, N)
    from scipy.spatial import cKDTree
    T = cKDTree(S)
    for k, s in sets.items():                                          # every hair hangs on the nearest point of the skin
        near = T.query(s["root"], workers=4)[1]; P = world(s["P"]); D[f"h_{k}_p"], D[f"h_{k}_r"], D[f"h_{k}_t"], D[f"h_{k}_i"] = P.astype("f4"), s["r"].astype("f4"), s["tone"].astype("f4"), near.astype("i4"); say(f"{k}: {P.shape[0]} hairs, {P.shape[0] * P.shape[1]} points")
    # inside the mouth and the eyes
    for up, name in ((True, "up"), (False, "low")):
        for n, P, fc, val in inside.jaw(up, h.a):
            D[f"m_{name}_{n}_v"], D[f"m_{name}_{n}_f"], D[f"m_{name}_{n}_t"] = world(P).astype("f4"), fc.astype("i4"), val.astype("f4")
    P, fc = inside.tongue(h.a); D["m_low_tongue_v"], D["m_low_tongue_f"], D["m_low_tongue_t"] = world(P).astype("f4"), fc.astype("i4"), np.zeros(len(P), "f4")
    A = [inside.tears(h.a, s) for s in (1, -1)]; P = np.concatenate([A[0][0], A[1][0]]); fc = np.concatenate([A[0][1], A[1][1] + len(A[0][0])]); G = muscles.fields(P, h.a); D["tears_v"], D["tears_f"], D["tears_k"] = world(P).astype("f4"), fc.astype("i4"), np.stack([G[k] for k in use]).astype("f2")
    P, fc = inside.ball(); D["ball_v"], D["ball_f"] = P.astype("f4"), fc.astype("i4"); P, fc, val, U = inside.iris(1.85 if who == "us" else 1.9); D["iris_v"], D["iris_f"], D["iris_t"], D["iris_u"] = P.astype("f4"), fc.astype("i4"), val.astype("f4"), U.astype("f4"); P, fc = inside.backing(); D["back_v"], D["back_f"] = P.astype("f4"), fc.astype("i4")
    if who == "us":
        P, fc, own = shirt.mesh(2.4 if fine < .7 else 4.0); D["shirt_v"], D["shirt_f"], D["shirt_o"] = P.astype("f4"), fc.astype("i4"), own.astype("f4"); say(f"shirt {len(P)}")
    D["eyes"] = shape.to_world([[shape.EX, 0, 0], [-shape.EX, 0, 0]], m).astype("f4"); D["hinge"] = muscles.JAW.astype("f4"); os.makedirs(f"{HERE}/out/face", exist_ok=True); np.savez(f"{HERE}/out/face/{who}{os.environ.get('OUT_AS', '')}.npz", **D); say("saved")
    if os.environ.get("OUT_AS") == "_far":                             # the far version uses the same maps at half their size
        for n in ("colour", "relief", "mask"):
            i = cv2.imread(f"{HERE}/out/face/{who}_{n}.png", cv2.IMREAD_UNCHANGED); k = 2048 if n != "mask" else 1024; cv2.imwrite(f"{HERE}/out/face/{who}_far_{n}.png", cv2.resize(i, (k, k), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 1])


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else .5, int(sys.argv[3]) if len(sys.argv) > 3 else 4096, sys.argv[4] if len(sys.argv) > 4 else "all")
