"""Sculpt everything at its final size and write it for Blender:  python alien/export.py fine|low head|rest   (the halves can run at the same time)
fine = what the camera sees (us, and our reflection). low = a light copy that only throws shadows."""
from kit import *
import sys, skeleton as sk, parts as pt
from body import Body, EYES, from_hand
from head import Head, EYE, HUB
rigid = lambda v, bone: (np.full((len(v), 1), sk.IDX[bone], np.int32), np.ones((len(v), 1), np.float32))
def cull(v, q, hide):
    """Drop the faces whose corners are all hidden, and the points nothing uses any more. Returns points, quads and which points stay."""
    q = q[~hide[q].all(1)]; used = np.zeros(len(v), bool); used[q.ravel()] = True; return v[used], (np.cumsum(used) - 1)[q], used
def ear_root(v, H):
    """Faces of the head that lie inside the ear sheets, or graze them from below."""
    hide = np.zeros(len(v), bool); form = H.form(v)
    for h in H.halo: d, r = h.field(v); hide |= (r > 5.9) & (d < .07) & (d > -.8) & (form > .30)
    return hide
def kept(name, files, make):
    """The sculpted mesh from the last run, as long as the files it depends on have not changed."""
    import hashlib; key = hashlib.md5(b"".join((HERE / f).read_bytes() for f in files)).hexdigest()[:12]; f = CACHE / f"kept_{name}.npz"
    if f.exists():
        z = np.load(f)
        if str(z["key"]) == key: print(f"{name}: kept from last time", flush=True); return z["v"], z["q"]
    v, q = make(); np.savez(f, v=v, q=q, key=key); return v, q
def own_muzzle(H):
    """The tip of our own muzzle and three feelers as the eyes see them. In the eye's frame (origin between the eyes, y ahead, z up); the numbers: how solid, light along its upper edge, pale."""
    import parts; v, q = mesh(lambda P: np.maximum(H.field(P, halo=False), 9.0 - P[:, 1]), A(-5, 8.2, -21), A(5, 16, -7), .14, lmax=3, say="muzzle_view"); N = normals(v, q); q = q[((v * N).sum(1) < 0)[q].all(1)]; used = np.zeros(len(v), bool); used[q.ravel()] = True; v, q = v[used], (np.cumsum(used) - 1)[q]; az, el = np.degrees(np.arctan2(v[:, 0], v[:, 1])), np.degrees(np.arcsin(v[:, 2] / np.linalg.norm(v, axis=1))); b = np.arange(-24, 25); top = np.array([np.max(np.where(np.abs(az - c) < .8, el, -90)) for c in b]); top = np.convolve(np.pad(top, 2, mode="edge"), np.ones(5) / 5, "valid"); g = np.interp(az, b, top) - el; w = np.abs(az).max(); a = smooth(-.3, 2.4, g) * smooth(w + .3, w - 4, np.abs(az)); n = np.stack([a, np.exp(-(np.maximum(g, 0) / 1.7) ** 2) * lerp(.30, 1, smooth(9, -13, az)), .55 * smooth(1.5, .5, np.abs(v[:, 0]) + .3 * noise(v, 1.2, 3)) + .1], 1); L = [(v, q)]; M = [n]
    for C in ([(-1.9, 11.8, -13.9), (-3.3, 13.9, -13.4), (-4.7, 15.2, -12.9), (-6.1, 16.0, -12.1)], [(2.0, 11.6, -14.1), (3.9, 13.4, -13.4), (5.9, 14.3, -12.3), (7.7, 14.6, -10.9)], [(1.6, 12.1, -13.6), (2.6, 14.4, -13.3), (3.3, 16.2, -12.9), (3.8, 17.5, -12.0)]): t = np.linspace(0, 1, 30); c = curve(C, 30)[0]; x = parts.tube(c, .070 * (1 - .75 * t), 6); L.append(x); M.append(np.tile(A(.95, .55, .95), (len(x[0]), 1)))
    v, q, _ = parts.join(L); print(f"own muzzle: upper edge {top.max():.1f} degrees", flush=True); return v, q, np.concatenate(M), float(top.max())
def ear_numbers(v, uv, h): return dict(ray=uv[:, :3], rest=v + EYES, plane=np.stack([(v[:, 0] - h.hub[0]) * h.side, v[:, 2] - h.hub[2], 0 * uv[:, 0]], 1))
def build(detail, what):
    H, B, out = Head(), Body(), {}; fine = detail == "fine"
    if what == "head":
        v, q = kept("head", ("kit.py", "head.py"), lambda: H.mesh(.06, size=H.cell)) if fine else H.mesh(.6)
        if not fine: out["head"] = (v + EYES, q, sk.head_weights(v, H)); return save(detail, what, out)
        import paint, coat; v, q, _ = cull(v, q, ear_root(v, H)); N = normals(v, q); mask, more = paint.head(v, N, H); w = sk.head_weights(v, H); out["head"] = (v + EYES, q, w, dict(rest=v + EYES, **mask)); print(f"painted, {time.time() - t0:.0f} s", flush=True)
        for h in H.halo: n = "R" if h.side > 0 else "L"; x, y, uv = h.sheet(.3); hw = sk.halo_weights(h, uv); out["halo_" + n] = (x + EYES, y, hw, ear_numbers(x, uv, h)); c = coat.fuzz_ear(x + EYES, y, hw, uv, h.side); c[3].pop("normal"); out["fuzz_" + n] = (c[0], None, c[1:3], c[3])
        c = coat.thin(coat.fur_head(v + EYES, q, w, mask, more, lambda P: B.neck(P)), "coat of the head"); out["fur_head"] = (c[0], None, c[1:3], c[3]); print(f"coat, {time.time() - t0:.0f} s", flush=True); return save(detail, what, out)
    if what == "rest": from body import spread; spread(B, 20 if fine else 8)
    if not fine:
        for h in H.halo: v, q, uv = h.sheet(1.1); out["halo_" + ("R" if h.side > 0 else "L")] = (v + EYES, q, sk.halo_weights(h, uv), ear_numbers(v, uv, h))
    v, q = kept("body" if fine else "low_body", ("kit.py", "head.py", "body.py", "arm.py", "mesher.py"), lambda: B.mesh(.12 if fine else .4)); w = sk.body_weights(v, B.arm); out["body"] = (v, q, w)
    if fine:
        import paint, coat, eye; mask, more = paint.body(v, normals(v, q), B); out["body"] = (v, q, w, dict(rest=v, **mask)); c = coat.thin(coat.fur_body(v, q, w, mask, more, lambda P: H.form(P - EYES)), "coat of the body"); out["fur_body"] = (c[0], None, c[1:3], c[3]); print(f"body coat, {time.time() - t0:.0f} s", flush=True)
        for sd, n in ((1, "R"), (-1, "L")):
            for part, fn in (("eye", eye.globe), ("iris", eye.iris), ("lens", eye.lens), ("grain", eye.grains)): r = fn(sd); out[f"{part}_{n}"] = (r[0], r[1], rigid(r[0], "eye_" + n), *r[2:])
            v, q = eye.tears(sd); out["tear_" + n] = (v, q, rigid(v, "head")); v, q, g = pt.haw(sd); out["haw_" + n] = (v, q, rigid(v, "haw_" + n), g); L = []; W = []
            for d, (v, q) in B.arm.nails().items(): L.append((from_hand(v) * A(sd, 1, 1), q if sd > 0 else q[:, ::-1])); W.append(rigid(v, f"{d}_3_{n}"))
            v, q, _ = pt.join(L); out["nails_" + n] = (v, q, tuple(np.concatenate(k) for k in zip(*W)))
        for k, (v, q, r) in (("feelers", pt.feelers(H)), ("bristles", pt.bristles(H))): out[k] = (v + EYES, q, sk.head_weights(r, H))
        for k, (v, q) in pt.cord(B.arm).items(): out[k + "_R"] = (v, q, rigid(v, "fore3_R")); out[k + "_L"] = (v * A(-1, 1, 1), q[:, ::-1], rigid(v, "fore3_L"))        # worn on the right; the left set is there in case the film raises that hand
        v, q, n, top = own_muzzle(H); out["muzzle_view"] = (v, q, rigid(v, "head"), dict(soft=n, top=np.full(len(v), top)))          # not on the rig: it hangs on the eyes
    import toes; b = out["body"]; b = toes.shape(*b, h=.12 if fine else .4); out["body"] = b if fine else b[:3]          # last, because the hair is made from the body before it; the foot has none
    return save(detail, what, out)
def save(detail, what, out):
    """Per part: v points (cm), q quads (a triangle repeats its last corner; hairs have none, three points each), i bones, w weights, and named numbers per point."""
    d = {}
    for k, t in out.items():
        d[k + "/v"], d[k + "/i"], d[k + "/w"] = t[0].astype(np.float32), t[2][0].astype(np.int32), t[2][1].astype(np.float32)
        if t[1] is not None: d[k + "/q"] = clean(t[1]).astype(np.int32)
        for a, x in (t[3] if len(t) > 3 else {}).items(): d[f"{k}/at_{a}"] = np.asarray(x, np.float32)
    if detail == "fine" and what == "rest": import lap; lap.cover(d)          # the inner thighs, dark
    np.savez(CACHE / f"listener_{detail}_{what}.npz", names=list(out), bones=sk.NAMES, **d); return out
if __name__ == "__main__":
    t0 = time.time(); o = build(sys.argv[1], sys.argv[2]); print({k: f"{(t[1][:, 2] != t[1][:, 3]).sum() + len(t[1]):,}" if t[1] is not None else f"{len(t[0]) // 3:,} hairs" for k, t in o.items()}); print(f"{sys.argv[1]} {sys.argv[2]}: {sum((t[1][:, 2] != t[1][:, 3]).sum() + len(t[1]) for t in o.values() if t[1] is not None):,} triangles, {time.time() - t0:.0f} s")
