import os
"""fc30.py: faces of the two riders, on the ICT Face Model Light (USC, MIT licence): bone structure and expressions measured from scans of real people, own identities, own surface.
  import fc30;  f = fc30.Face("woman" | "man", col);  f.pose(j, k, H, N)       j instant 0,1,2; k step of the film's clock (120 a second); H, N 4x4 to world as in hd30.Head
  H: origin at the joint between neck and head, +y face, +x to the person's right, +z up;  N: base of the neck
  Draws skin of face, ears, scalp and neck, lips, mouth, teeth, tongue, eyes, lashes, brows, stubble, vellus.  Helmet, straps, glasses, head hair: hd30.Head(who, col, face=False)"""
import bpy, math, numpy as np
from mathutils import Matrix
from fc30_nodes import *
from fc30_act import weights, breath as laugh          # laugh(who, k) -> (mouth open 0..1, push of breath -1..1); without Blender: from fc30_act import breath
import fc30_skin as SK
NECK = {"woman": (0., -.0416, -.1162), "man": (0., -.0318, -.0988)}
# largest radius of the neck by height over N (m), and how much less at the throat: only what the collar hides gets slim
SLIM = {"man": ([-.005, .012, .025, .045, .070], [.045, .052, .062, .075, .200], [-.005, .012, .022, .034], [.026, .024, .010, 0.]),
        "woman": ([-.020, .000, .010, .025], [.050, .060, .075, .200], [-.005, .008], [.004, 0.])}
if os.environ.get("FC30_W"): SLIM["woman"] = eval(os.environ["FC30_W"])


class Face:
    def __init__(s, who, col, data=None, hair=True):
        s.who, s.col = who, col; D = s.D = data if data is not None else {k: v for k, v in np.load(L + "fc30_%s.npz" % who).items()}; s.v = D["v"].astype(np.float32); s.e = D["e"].astype(np.float32); s.names = {str(n): i for i, n in enumerate(D["en"])}; s.t = D["t"].astype(np.float32)
        s.left_high = bool(D["uvleft"]) if "uvleft" in D else True; s.root = bpy.data.objects.new("fc30_%s" % who, None); s.root.rotation_mode = "QUATERNION"; col.objects.link(s.root); s.q = None; s.parts = []; s.hairs = []
        for p in ("skin", "mouth", "eyes", "lash"):
            ix = D[p + "_ix"]; q = D[p + "_q"]; me = mesh("fc30_%s_%s" % (who, p), s.v[ix], D[p + "_lt"], q, D[p + "_uv"]); fattr(me, "rest", D["rest"][ix] if "rest" in D else s.v[ix])
            for a in D:
                if a.startswith("a_") and p in ("skin", "mouth"): fattr(me, a[2:], D[a][ix])
            if p == "skin": fattr(me, "nt", s.t[ix])
            for m in SK.materials(s, p): me.materials.append(m)
            me.polygons.foreach_set("material_index", D[p + "_mi"].astype(np.int32)); o = bpy.data.objects.new(me.name, me); col.objects.link(o); o.parent = s.root; threekeys(o); s.parts.append((o, ix))
            if p != "lash": m = o.modifiers.new("S", "SUBSURF"); m.levels = 1; m.render_levels = 2 if p == "skin" else 1; m.uv_smooth = "PRESERVE_BOUNDARIES"
        s.skin = s.parts[0][0]
        s.glass = None
        try: z = np.load(L + "hd30_%s_partsf.npz" % who)["lens_v"].astype(np.float32).reshape(2, 160, 30, 3)
        except Exception: z = np.load(L + "hd30_fit.npz")[who + "_lens_v"].astype(np.float32).reshape(2, 160, 30, 3)
        # cheeks that rise in the laugh stop behind the glasses: the lens as a grid, widened by 5 mm beyond its lower rim, so that the skin rolls in under it and never over it
        fr, bk = z[0, ::2, ::2], z[1, ::2, ::2]; n = fr - bk; n /= np.linalg.norm(n, axis=2)[..., None]; lowend = 0 if bk[40, 0, 2] < bk[40, -1, 2] else -1; e0, e1 = bk[:, lowend], bk[:, 1 if lowend == 0 else -2]; o = e0 - e1; o /= np.linalg.norm(o, axis=1)[:, None]; ex = np.stack([e0 + o * q for q in (.0024, .0048, .0072, .0096)], 1); ez = np.stack([np.full(len(e0), g, np.float32) for g in (1., .80, .42, .10)], 1); B = np.concatenate([bk.reshape(-1, 3), ex.reshape(-1, 3)]); Nn = np.concatenate([n.reshape(-1, 3), np.repeat(n[:, lowend][:, None], 4, 1).reshape(-1, 3)]); G = np.concatenate([np.ones(bk.shape[0] * bk.shape[1], np.float32), ez.ravel()]); v = s.v[:9409]; i = np.flatnonzero((v[:, 1] > .020) & (v[:, 2] > bk[..., 2].min() - .030) & (v[:, 2] < bk[..., 2].max() + .004)); d = np.min([np.linalg.norm(v[i][:, None] - q[None], axis=2).min(1) for q in np.array_split(B, 6)], 0); s.glass = (i[d < .028], B.astype(np.float32), Nn.astype(np.float32), G)
        if hair:
            import fc30_hair; fc30_hair.build(s)
    def shape(s, w):
        n = [a for a, v in w.items() if a in s.names and abs(v) > 1e-4]; return s.v + (np.tensordot(np.array([w[a] for a in n], np.float32), s.e[[s.names[a] for a in n]], 1) if n else 0)
    def behind(s, p):
        """soft contact: place, direction and strength are means of the lens around the point, so nothing jumps from picture to picture"""
        i, b, n, gg = s.glass; q = p[i].astype(np.float32); d2 = ((q * q).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * q @ b.T); lo = d2.min(1); w = np.exp(-(d2 - lo[:, None]) / (2 * .0024 ** 2)); w /= w.sum(1)[:, None]; bb = w @ b; nn = w @ n; nn /= np.linalg.norm(nn, axis=1)[:, None]; e = q - bb; h = (e * nn).sum(1); side = np.linalg.norm(e - h[:, None] * nn, axis=1); u = np.clip((.0110 - side) / .0080, 0, 1); g = u * u * (3 - 2 * u) * (w @ gg); x = h + (.0050 if s.who == "man" else .0034); push = .0012 * np.logaddexp(0, np.clip(x / .0012, -40, 40)) * g; p = p.copy(); p[i] = q - push[:, None] * nn; return p
    def pose(s, j, k, H, N, w=None):
        H, N = np.asarray(H, float), np.asarray(N, float); m = Matrix(H.tolist()); q = m.to_quaternion()
        if s.q is not None and q.dot(s.q) < 0: q.negate()
        s.q = q; s.root.location = m.to_translation(); s.root.rotation_quaternion = q; s.root.keyframe_insert("location", frame=j); s.root.keyframe_insert("rotation_quaternion", frame=j); linear(s.root); w = weights(s.who, k) if w is None else w; p = s.behind(s.shape(w)); p = s.bend(p, s.t, np.linalg.inv(H) @ N)
        for o, ix in s.parts: setkey(o, j, p[ix])
        if j == 1: SK.moment(s, w)
        for h in s.hairs: h.pose(j, p)
        return p
    def bend(s, p, t, M):
        """t 0: rides with the base of the neck, 1: with the head (same bending as hd30.Head)"""
        o = t < .9995; q = p[o].astype(float); tt = t[o].astype(float)[:, None]; N0 = np.array(NECK[s.who]); c0 = N0 * (1 - tt); a = Matrix(M[:3, :3].tolist()).to_quaternion()
        if a.w < 0: a.negate()
        ax, an = np.array(a.axis), a.angle; al = an * (1 - tt); r = q - c0; ca, sa = np.cos(al), np.sin(al); r = r * ca + np.cross(ax, r) * sa + ax * (r @ ax)[:, None] * (1 - ca)
        n = M[:3, 3]; ln = np.linalg.norm(N0); d0 = M[:3, :3] @ (-N0 / ln) * ln; d1 = -N0; u = tt; c = (2*u**3 - 3*u**2 + 1) * n + (u**3 - 2*u**2 + u) * d0 + (u**3 - u**2) * d1; p = p.copy(); r = c + r
        # below the collar the neck gets slim (45 mm), so that no skin comes through the jacket (rule measured by rd30_neck3.py)
        l = (r - n) @ M[:3, :3]; zr, rr, zf, fr = SLIM[s.who]; rm = np.interp(l[:, 2], zr, rr) + .2 * np.clip((tt[:, 0] - .45) / .4, 0, 1); hy = np.hypot(l[:, 0], l[:, 1]) + 1e-9; rm = rm - np.interp(l[:, 2], zf, fr) * np.clip(l[:, 1] / hy, 0, 1) ** 2; f = np.minimum(1, rm / hy); l[:, :2] *= f[:, None]; p[o] = l @ M[:3, :3].T + n; return p
