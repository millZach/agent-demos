"""Stage 2 of the skin: paint colour, relief and surface response for the hand, texel by texel.

Run on work/hand_final.blend after skin_bake_maps.py. Everything is computed from the
rest-pose position and normal of each texel plus the skeleton, so it has no seams and
no hand-painted input. Writes game/assets/tex/skin_color.jpg, skin_orm.jpg, skin_normal.png.

Hand space: fingers +Y, back of hand +Z, thumb -X, metres.
"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

TEX = os.environ.get("SKIN_TEX") or os.path.join(lib.GAME_ASSETS, "tex")  # SKIN_TEX writes them somewhere else first
os.makedirs(TEX, exist_ok=True)
d = np.load(os.path.join(lib.WORK, "skin_maps.npz"))
POS, NRM, NAILF, COVER = d["pos"], d["nrm"], d["nail"], d["cover"]
RES = POS.shape[0]
BONES = json.load(open(os.path.join(lib.WORK, "skin_bones.json")))
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]
MM = 0.001

valid = np.abs(POS).sum(axis=2) > 1e-9
P = POS[valid].astype(np.float32)
N = NRM[valid].astype(np.float32)
N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
nail_face = NAILF[valid] > 0.5
n_tex = P.shape[0]
print("texels", n_tex)


# --- noise ------------------------------------------------------------------
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 1274126177 + seed * 974711) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / 16777216.0


def vnoise(p, seed=0):
    """Smooth value noise in [-1, 1]. p: (n, 3) in noise-cell units."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    u = f * f * (3 - 2 * f)
    out = np.zeros(p.shape[0], dtype=np.float32)
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                out += wx * wy * wz * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out * 2 - 1


def fbm(p, octaves=4, seed=0, gain=0.5):
    out = np.zeros(p.shape[0], dtype=np.float32)
    amp, tot = 1.0, 0.0
    q = p.copy()
    for o in range(octaves):
        out += amp * vnoise(q, seed + o * 17)
        tot += amp
        amp *= gain
        q = q * 2.03 + 11.7
    return out / tot


def worley(p, seed=0):
    """Distance to the nearest and second nearest feature point, plus a random value per cell."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f1 = np.full(p.shape[0], 9.0, dtype=np.float32)
    f2 = np.full(p.shape[0], 9.0, dtype=np.float32)
    cid = np.zeros(p.shape[0], dtype=np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cx, cy, cz = i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz
                ox = dx + _hash(cx, cy, cz, seed) - f[:, 0]
                oy = dy + _hash(cx, cy, cz, seed + 1) - f[:, 1]
                oz = dz + _hash(cx, cy, cz, seed + 2) - f[:, 2]
                dist = np.sqrt(ox * ox + oy * oy + oz * oz)
                closer = dist < f1
                f2 = np.where(closer, f1, np.minimum(f2, dist))
                cid = np.where(closer, _hash(cx, cy, cz, seed + 3), cid)
                f1 = np.where(closer, dist, f1)
    return f1, f2, cid


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(x, s):
    return np.exp(-(x / s) ** 2)


# --- where is each texel on the hand ------------------------------------------
def bone_frame(name):
    b = BONES[name]
    return (np.array(b["head"], np.float32), np.array(b["x"], np.float32), np.array(b["y"], np.float32),
            np.array(b["z"], np.float32), np.float32(b["len"]))


best_d = np.full(n_tex, 9.0, dtype=np.float32)
finger = np.full(n_tex, -1, dtype=np.int8)
seg = np.zeros(n_tex, dtype=np.int8)
s_along = np.zeros(n_tex, dtype=np.float32)  # distance along the finger from the knuckle
lx = np.zeros(n_tex, dtype=np.float32)  # across the finger
lz = np.zeros(n_tex, dtype=np.float32)  # toward the palm side
tloc = np.zeros(n_tex, dtype=np.float32)  # along the current bone
dn = N[:, 2].copy()  # +1 = faces the back of the hand
chain = {}
for fi, fname in enumerate(FINGERS):
    acc = 0.0
    joints = []
    for k in (1, 2, 3):
        h, bx, by, bz, L = bone_frame(f"{fname}{k}")
        rel = P - h
        t = rel @ by
        tc = np.clip(t, 0, L)
        dist = np.linalg.norm(rel - tc[:, None] * by, axis=1)
        if k == 1:
            dist = dist + np.maximum(0, -t - 0.004) * 2.0  # behind the knuckle belongs to the hand
        take = dist < best_d
        best_d = np.where(take, dist, best_d)
        finger = np.where(take, fi, finger)
        seg = np.where(take, k, seg)
        s_along = np.where(take, acc + np.clip(t, -0.012, L + 0.012), s_along)
        lx = np.where(take, rel @ bx, lx)
        lz = np.where(take, rel @ bz, lz)
        tloc = np.where(take, t, tloc)
        dn = np.where(take, -(N @ bz), dn)
        joints.append(acc)
        acc += float(L)
    chain[fname] = {"joints": joints, "len": acc}
on_finger = (best_d < 0.0135) & ~((seg == 1) & (tloc < -0.006))
finger = np.where(on_finger, finger, -1)
fw = np.where(on_finger, sstep(-0.006, 0.006, np.where(seg == 1, tloc, 1.0)), 0.0).astype(np.float32)  # 0 hand .. 1 finger
dn = np.where(on_finger, dn, N[:, 2])
back = sstep(-0.05, 0.55, dn)  # 1 on the back of the hand and fingers
palm = 1 - sstep(-0.55, 0.05, dn)
forearm = sstep(0.0, -0.03, P[:, 1])

height = np.zeros(n_tex, dtype=np.float32)
cavity = np.zeros(n_tex, dtype=np.float32)
red = np.zeros(n_tex, dtype=np.float32)  # extra blood colour
nail = np.zeros(n_tex, dtype=np.float32)
nail_t = np.zeros(n_tex, dtype=np.float32)  # 0 cuticle .. 1 free edge
nail_u = np.zeros(n_tex, dtype=np.float32)  # -1 .. 1 across
fold = np.zeros(n_tex, dtype=np.float32)
warp = fbm(P * 260.0, 3, seed=5)

# --- nails ----------------------------------------------------------------------
for fi, fname in enumerate(FINGERS):
    m = (finger == fi) & (seg == 3)
    nf = m & nail_face
    if nf.sum() < 20:
        continue
    x0, x1 = np.percentile(lx[nf], [1.5, 98.5])
    t0, t1 = np.percentile(tloc[nf], [1.5, 98.5])
    xc, hw = (x0 + x1) / 2, (x1 - x0) / 2
    u = (lx - xc) / hw
    t_prox = t0 + 0.0011 * u * u  # the cuticle curves forward at the sides
    t_dist = t1 - 0.0016 * u * u + 0.0003  # the free edge follows the fingertip
    side = hw * (1 - 0.06 * sstep(t0, t1, tloc)) - np.abs(lx - xc)
    d_in = np.minimum(np.minimum(side, tloc - t_prox), t_dist - tloc)
    inside = sstep(-0.00008, 0.00008, d_in) * (dn > 0.0) * m
    nail = np.maximum(nail, inside)
    nail_t = np.where(m, np.clip((tloc - t_prox) / np.maximum(t_dist - t_prox, 1e-5), 0, 1), nail_t)
    nail_u = np.where(m, np.clip(u, -1.2, 1.2), nail_u)
    near = m & (dn > -0.2)
    # skin folds round the nail: a soft ridge, then a groove where skin meets the plate
    prox_or_side = np.minimum(side, tloc - t_prox)
    outer = np.where(near & (tloc < t_dist), prox_or_side, 9.0)
    ridge = gauss(outer + 0.00075, 0.00055) * (outer < 0.0002)
    groove = gauss(outer + 0.00003, 0.00013)
    fold = np.maximum(fold, ridge * near)
    height += near * (0.00022 * ridge - 0.00016 * groove)
    cavity += near * groove * 0.9
    # under the free edge the fingertip drops away
    drop = near * sstep(0.0, 0.0005, tloc - t_dist) * (np.abs(u) < 1.05) * gauss(tloc - t_dist - 0.0004, 0.0006)
    height -= 0.00022 * drop
    cavity += drop * 0.5
    red += near * 0.35 * gauss(outer + 0.0009, 0.0012) * (outer < 0.0003)
plate_ridges = 0.5 + 0.5 * np.sin(lx / 0.00042 * 2 * np.pi + 3.0 * vnoise(P * 900.0, 3))
height += nail * (0.00012 + 0.000006 * plate_ridges)

# --- knuckle wrinkles on the fingers -----------------------------------------------
skin = 1 - nail
for fi, fname in enumerate(FINGERS):
    m = finger == fi
    if not m.any():
        continue
    j = chain[fname]["joints"]
    for which, s0 in (("pip", j[1]), ("dip", j[2])):
        along = s_along - s0
        big = which == "pip" and fname != "thumb"
        sig = (0.0058 if big else 0.0038) * (1.15 if fname == "thumb" else 1.0)
        hw = 0.0078 if fname != "pinky" else 0.0064
        zone = gauss(along, sig) * np.exp(-((lx / hw) ** 4)) * back * m * skin
        # creases bow away from the middle of the joint, and never run perfectly straight
        bowed = along * (1 + 0.55 * (lx / hw) ** 2) + 0.00035 * warp
        spacing = 0.00145 if big else 0.00105
        phase = bowed / spacing + 0.25 * vnoise(P * 520.0, 31 + fi)
        crease = (0.5 + 0.5 * np.cos(2 * np.pi * phase)) ** 5
        strength = 0.55 + 0.45 * vnoise(np.stack([np.floor(phase + 0.5) * 3.7, lx * 300, fi + np.zeros_like(lx)], 1), 77)
        depth = 0.00030 if big else 0.00019
        height -= depth * crease * zone * strength
        height += 0.00010 * zone * (1 - crease)  # skin bunches up between the creases
        cavity += crease * zone * strength
        red += zone * 0.55
        # palm side: a soft valley where the finger folds, with a few fine broken lines lying in it.
        # They run round to the side of the finger and fade out there; they are never a drawn line that stops dead.
        round_ = sstep(0.30, -0.80, dn) * m
        wander = along + 0.0007 * vnoise(P * 130.0, 141 + fi) + 0.00022 * warp
        valley = gauss(wander, 0.0017 if big else 0.0013) * round_
        height -= 0.00017 * valley
        red += 0.30 * valley
        for li, (off, dd, w) in enumerate(((0.0, 0.00013, 1.0), (0.0016, 0.00009, 0.7), (-0.0013, 0.00006, 0.5), (0.0029 if big else 9.0, 0.00006, 0.45))):
            broken = 0.30 + 0.70 * sstep(-0.55, 0.45, vnoise(P * 210.0, 151 + 7 * fi + li))
            line = gauss(wander - off - 0.0003 * vnoise(P * 300.0, 171 + li), 0.00036) * round_ * broken
            height -= dd * line
            cavity += 0.34 * w * line
    # the big knuckles on the back of the hand
if True:
    for fi, fname in enumerate(FINGERS[1:], start=1):
        h, bx, by, bz, L = bone_frame(f"{fname}1")
        centre = h - bz * 0.0085 + by * 0.001
        rel = P - centre
        r = np.linalg.norm(rel, axis=1)
        zone = gauss(r, 0.0105) * back * skin
        # loose skin over the knuckle: short irregular creases across the finger line, never rings
        phase = (rel @ by) / 0.0021 + 1.4 * warp + 0.8 * vnoise(P * 330.0, 91 + fi)
        crease = (0.5 + 0.5 * np.cos(2 * np.pi * phase)) ** 5 * (0.5 + 0.5 * vnoise(P * 190.0, 95 + fi))
        zone = gauss(r, 0.0085) * back * skin
        height -= 0.00011 * crease * zone
        height += 0.00044 * gauss(r, 0.008) * back  # the knuckle itself stands a little proud
        cavity += 0.6 * crease * zone
        red += zone * 0.5
    # thumb's middle knuckle
    h, bx, by, bz, L = bone_frame("thumb2")
    r = np.linalg.norm(P - (h - bz * 0.008), axis=1)
    red += gauss(r, 0.011) * back * 0.45

# --- tendons and veins on the back of the hand ----------------------------------------
def dist_polyline(pts2):
    """Top-view distance from every texel to a polyline (x, y)."""
    best = np.full(n_tex, 9.0, dtype=np.float32)
    px, py = P[:, 0], P[:, 1]
    for (ax, ay), (bx_, by_) in zip(pts2[:-1], pts2[1:]):
        vx, vy = bx_ - ax, by_ - ay
        t = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        best = np.minimum(best, np.hypot(px - (ax + t * vx), py - (ay + t * vy)))
    return best


mcp = {f: np.array(BONES[f"{f}1"]["head"], np.float32) for f in FINGERS[1:]}
hand_back = back * (1 - fw) * (finger != 0)
top = sstep(0.25, 0.8, N[:, 2])
wob = 0.0016 * fbm(P * 70.0, 2, seed=9)
tendon = np.zeros(n_tex, dtype=np.float32)
for f in FINGERS[1:]:
    k = mcp[f]
    line = dist_polyline([(k[0], k[1] - 0.004), (k[0] * 0.62, k[1] * 0.5), (k[0] * 0.22, 0.004)])
    fade = sstep(0.0, 0.03, P[:, 1]) * sstep(k[1] + 0.002, k[1] - 0.02, P[:, 1])
    tendon = np.maximum(tendon, gauss(line, 0.0026) * fade)
height += 0.00062 * tendon * top * (1 - fw)

between = lambda a, b, back_by: ((mcp[a][0] + mcp[b][0]) / 2, (mcp[a][1] + mcp[b][1]) / 2 - back_by)  # noqa: E731
v_rp, v_mr, v_im = between("ring", "pinky", 0.006), between("middle", "ring", 0.004), between("index", "middle", 0.006)
vein_paths = [
    ([v_rp, (0.020, 0.052), (0.026, 0.028), (0.029, 0.002), (0.031, -0.04), (0.027, -0.09)], 1.0),
    ([v_mr, (0.006, 0.058), (0.020, 0.052)], 0.8),
    ([v_im, (-0.019, 0.054), (-0.013, 0.034), (-0.021, 0.012), (-0.026, -0.02), (-0.029, -0.09)], 1.0),
    ([(-0.019, 0.054), (-0.004, 0.047), (0.006, 0.058)], 0.7),
    ([(-0.013, 0.034), (0.004, 0.022), (0.003, -0.012), (-0.002, -0.05), (0.005, -0.09)], 0.75),
    ([(0.026, 0.028), (0.014, 0.014), (0.003, -0.012)], 0.6),
]
vein = np.zeros(n_tex, dtype=np.float32)
for pts, w in vein_paths:
    dl = dist_polyline(pts)
    vein = np.maximum(vein, w * gauss(dl + wob, 0.0017))
vein *= top * (1 - fw)
height += 0.00048 * vein

# --- fine skin relief ------------------------------------------------------------------
f1, f2, cid = worley(P / 0.00085, seed=40)
crackle = np.exp(-(f2 - f1) / 0.09)
height -= 0.000035 * crackle * skin * (0.45 + 0.55 * (1 - fw))
cavity += 0.25 * crackle * skin * (1 - fw)
# fingers: fine lines run across the finger
aniso = np.stack([lx / 0.0030, s_along / 0.00034, lz / 0.0030], 1) + 0.6 * warp[:, None]
fine = vnoise(aniso, 12)
height += 0.000028 * fine * fw * skin * back
# hair follicles on the forearm, the back of the hand and the first finger segments
g1, g2, gid = worley(P / 0.0016, seed=60)
hairy = back * skin * np.clip((1 - fw) + fw * ((seg == 1) & (finger > 0)) * 0.7, 0, 1) * (gid > 0.35)
follicle = gauss(g1, 0.085) * hairy
height += 0.00005 * follicle

# --- colour ------------------------------------------------------------------------------
def srgb(r, g, b):
    c = np.array([r, g, b], np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


C_BACK, C_PALM = srgb(203, 151, 124), srgb(222, 166, 146)
C_RED, C_VEIN = srgb(196, 104, 92), srgb(150, 152, 150)
C_FRECKLE = srgb(146, 96, 70)
C_NAILBED, C_LUNULA, C_EDGE = srgb(219, 152, 140), srgb(234, 204, 192), srgb(226, 210, 190)
col = C_BACK[None, :] * back[:, None] + C_PALM[None, :] * (1 - back[:, None])
mott = fbm(P / 0.009, 3, seed=21)
mott2 = fbm(P / 0.0035, 3, seed=22)
col *= (1 + 0.085 * mott + 0.05 * mott2)[:, None]
col[:, 0] *= 1 + 0.05 * mott2
col[:, 2] *= 1 - 0.06 * mott
# blood shows at the knuckles, the fingertips and around the nails
tip = sstep(0.55, 1.0, np.where(seg == 3, tloc / 0.02, 0.0)) * fw
red_all = np.clip(red * 0.52 + tip * 0.34 + palm * fw * 0.18 + follicle * 0.25 + 0.07 * fw * back, 0, 0.8)
col = col * (1 - red_all[:, None]) + C_RED[None, :] * red_all[:, None]
col = col * (1 - 0.30 * vein[:, None]) + C_VEIN[None, :] * (0.30 * vein[:, None])
# skin over the tendons is stretched and a little paler
col *= (1 + 0.05 * (tendon * top * (1 - fw)))[:, None]
# freckles and a couple of moles
h1, h2, hid = worley(P / 0.0105, seed=80)
freck = gauss(h1, 0.045 + 0.05 * hid) * (hid > 0.62) * back * skin * (1 - 0.6 * fw)
col = col * (1 - 0.5 * freck[:, None]) + C_FRECKLE[None, :] * (0.5 * freck[:, None])
# creases are darker and warmer
cav = np.clip(cavity, 0, 1)
col *= (1 - cav[:, None] * np.array([0.26, 0.36, 0.40], np.float32)[None, :])
# cuticle and folds are a touch paler and drier
col = col * (1 - 0.18 * fold[:, None]) + srgb(226, 180, 156)[None, :] * (0.18 * fold[:, None])
# nail plate
lun = sstep(0.19, 0.07, nail_t + 0.10 * nail_u * nail_u) * 0.3
edge = sstep(0.905, 0.95, nail_t - 0.03 * nail_u * nail_u) * 0.8
ncol = C_NAILBED[None, :] * (1 + 0.04 * (nail_t - 0.5))[:, None]
ncol = ncol * (1 - lun[:, None]) + C_LUNULA[None, :] * lun[:, None]
ncol = ncol * (1 - edge[:, None]) + C_EDGE[None, :] * edge[:, None]
ncol *= (1 - 0.10 * sstep(0.75, 1.0, np.abs(nail_u)))[:, None]
col = col * (1 - nail[:, None]) + ncol * nail[:, None]
col = np.clip(col, 0, 1)

# --- surface response: R = crease shading, G = roughness, B = how thin the flesh is ---------
rough = 0.40 + 0.05 * palm + 0.10 * np.clip(cav, 0, 1) + 0.035 * mott2 + 0.08 * fold - 0.03 * tip
rough = rough * (1 - nail) + (0.20 + 0.03 * plate_ridges) * nail
ao = 1 - 0.55 * cav
thin = np.clip(0.28 + 0.72 * fw + 0.25 * gauss(best_d - 0.02, 0.008) * (1 - fw), 0, 1)
orm = np.stack([ao, np.clip(rough, 0.05, 1), thin], 1)

# --- write --------------------------------------------------------------------------------
def full_frame(values, channels):
    full = np.zeros((RES, RES, 4), dtype=np.float32)
    full[:, :, 3] = 1.0
    if channels == 1:
        full[valid, 0] = full[valid, 1] = full[valid, 2] = values
    else:
        full[valid, :3] = values
    if not valid.all():  # fill the unused area with the mean so mip levels stay clean
        full[~valid, :3] = full[valid, :3].mean(axis=0)
    return full


def save_8bit(values, filename, encode_srgb, quality=93):
    full = full_frame(values, 3)
    if encode_srgb:
        c = np.clip(full[:, :, :3], 0, 1)
        full[:, :, :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    img = bpy.data.images.new(filename, RES, RES, alpha=False, float_buffer=False, is_data=not encode_srgb)
    img.pixels.foreach_set(np.clip(full, 0, 1).ravel())
    img.update()
    img.filepath_raw = os.path.join(TEX, filename)
    img.file_format = "JPEG" if filename.endswith(".jpg") else "PNG"
    img.save(quality=quality)
    print("WROTE", filename, os.path.getsize(img.filepath_raw))


scene = bpy.context.scene
save_8bit(col, "skin_color.jpg", True)
save_8bit(orm, "skin_orm.jpg", False)

# relief -> tangent-space normal map, baked by Cycles so it matches the mesh tangents exactly
h_tmp = bpy.data.images.new("skin_height_tmp", RES, RES, alpha=False, float_buffer=True, is_data=True)
h_tmp.pixels.foreach_set(full_frame(height, 1).ravel())
h_tmp.update()
h_path = os.path.join(lib.WORK, "skin_height.exr")
h_tmp.filepath_raw = h_path
h_tmp.file_format = "OPEN_EXR"
h_tmp.save()
h_img = bpy.data.images.load(h_path)
h_img.colorspace_settings.name = "Non-Color"
hand = bpy.data.objects["hand"]
for m in hand.modifiers:
    m.show_viewport = m.show_render = False
mat = bpy.data.materials.new("relief")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = h_img
tex.interpolation = "Cubic"
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 1.0
bump.inputs["Distance"].default_value = 1.0
nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
target = nt.nodes.new("ShaderNodeTexImage")
n_img = bpy.data.images.new("skin_normal", RES, RES, alpha=False, float_buffer=False, is_data=True)
target.image = n_img
nt.nodes.active = target
hand.data.materials.clear()
hand.data.materials.append(mat)
lib.use_gpu_cycles(scene, samples=4, denoise=False)
scene.render.bake.margin = 16
scene.render.bake.use_clear = True
lib.activate(hand)
bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
scene.view_settings.view_transform = "Raw"
n_img.filepath_raw = os.path.join(TEX, "skin_normal.png")
n_img.file_format = "PNG"
n_img.save()
print("WROTE skin_normal.png")

manifest_path = os.path.join(TEX, "manifest.json")
manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
manifest["skin"] = {"map": "skin_color.jpg", "normal": "skin_normal.png", "rough": "skin_orm.jpg"}
json.dump(manifest, open(manifest_path, "w"), indent=1)
print("SKIN_DONE height range mm", round(float(height.min() * 1000), 3), round(float(height.max() * 1000), 3))
