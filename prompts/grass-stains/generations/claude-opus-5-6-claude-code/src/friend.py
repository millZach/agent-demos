"""Grass Stains: the friend who holds the phone. Only ever seen as a small reflection in the robot's eye and as a shadow on the hill, so: right proportions, right clothes, no fine detail.
The camera never sees this figure directly (visible_camera is off)."""
import bpy, numpy as np
from mathutils import Matrix
from geo import MB, unit
import terrain

def _mat(name, col, rough=0.8, metal=0.0, spec=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec; return m
SKIN, SHIRT, JEANS, HAIR, SHOE, PHONE, GLASS, EYE = range(8)
L_TH, L_SH, L_UA, L_FA = 0.44, 0.43, 0.29, 0.26

class Friend:
    def __init__(s):
        M = [_mat("f skin", (0.52, 0.30, 0.20), 0.5), _mat("f shirt", (0.055, 0.13, 0.26), 0.9), _mat("f trousers", (0.30, 0.22, 0.13), 0.9), _mat("f hair", (0.035, 0.020, 0.012), 0.45), _mat("f shoe", (0.45, 0.43, 0.40), 0.7), _mat("f phone", (0.02, 0.02, 0.022), 0.25), _mat("f lens", (0.005, 0.005, 0.01), 0.03), _mat("f eye", (0.02, 0.012, 0.01), 0.2)]
        s.o = {}
        def part(name, f): m = MB(); f(m); o = m.object("friend " + name, M); o.visible_camera = False; s.o[name] = o
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        part("hips", lambda m: m.loft([(0, 0, -0.10), (0, 0, 0.0), (0, 0, 0.12)], [0.30, 0.34, 0.30], [0.21, 0.23, 0.20], JEANS, e=2.4, r=0.04))
        part("chest", lambda m: (m.loft([(0, 0, -0.09), (0, 0, 0.05), (0, 0.01, 0.22), (0, 0.005, 0.36), (0, -0.01, 0.43)], [0.32, 0.32, 0.37, 0.38, 0.20], [0.22, 0.22, 0.24, 0.20, 0.13], SHIRT, e=2.5, r=0.03), m.loft([(0, -0.01, 0.40), (0, 0.005, 0.50)], 0.115, 0.12, SKIN, r=0.01), m.lathe([(0, .068), (0.018, .066), (0.03, .058)], SHIRT, (0, -.008, .415), Z)))
        def head(m):
            m.ball(0.1, SKIN, (0, 0.012, 0.115), 40, (0.76, 0.93, 1.16)); m.ball(0.1, HAIR, (0, -0.012, 0.138), 40, (0.84, 1.00, 1.08)); m.loft([(0, 0.098, 0.125), (0, 0.116, 0.092)], [0.018, 0.030], 0.02, SKIN, r=0.006); m.loft([(0, -0.085, 0.10), (0, -0.115, 0.00), (0, -0.105, -0.12)], [0.09, 0.075, 0.035], [0.05, 0.05, 0.03], HAIR, r=0.015)
            for k in (-1, 1): m.ball(0.011, EYE, (k * 0.031, 0.098, 0.128), 14); m.ball(0.022, SKIN, (k * 0.077, 0.0, 0.115), 14, (.4, .8, 1.3)); m.loft([(k * .018, .106, .146), (k * .046, .097, .147)], .007, .007, HAIR, ref=Z, r=.002)
        part("head", head)
        for k, n in ((1, "R"), (-1, "L")):
            part("thigh" + n, lambda m: m.loft([(0, 0, 0.03), (0, 0, -0.2), (0, 0, -L_TH - 0.03)], [0.175, 0.155, 0.125], [0.19, 0.165, 0.13], JEANS, r=0.04)); part("shin" + n, lambda m: m.loft([(0, 0, 0.03), (0, -0.012, -0.13), (0, 0, -L_SH)], [0.125, 0.125, 0.115], [0.13, 0.14, 0.12], JEANS, r=0.03))
            part("shoe" + n, lambda m: m.loft([(0, -0.07, -0.045), (0, 0.05, -0.05), (0, 0.18, -0.062)], [0.075, 0.09, 0.085], [0.09, 0.085, 0.055], SHOE, r=0.025)); part("upper" + n, lambda m: m.loft([(0, 0, 0.03), (0, 0, -0.14), (0, 0, -L_UA - 0.02)], [0.125, 0.108, 0.095], [0.13, 0.108, 0.095], SHIRT, r=0.03))
            part("fore" + n, lambda m: (m.loft([(0, 0, 0.02), (0, 0, -0.10)], [0.092, 0.092], [0.092, 0.092], SHIRT, r=0.012), m.loft([(0, 0, -0.08), (0, 0, -L_FA)], [0.074, 0.052], [0.072, 0.044], SKIN, r=0.012)))
            part("hand" + n, lambda m: (m.loft([(0, 0, 0.01), (0, 0, -0.05), (0, 0, -0.09)], [0.05, 0.082, 0.078], [0.035, 0.03, 0.026], SKIN, e=2.6, r=0.012), [m.loft([(x, 0, -0.08), (x, 0.012, -0.115), (x, 0.03, -0.135)], 0.0175, 0.0165, SKIN, r=0.007) for x in (-.03, -.01, .01, .03)]))
        def phone(m):   # x along the long side, y out of the back (towards the robot), z up
            m.loft([(-0.0785, 0, 0), (0.0785, 0, 0)], 0.0745, 0.0082, PHONE, ref=Z, e=8, n=48, r=0.003); m.loft([(-0.068, 0.005, 0.014), (-0.034, 0.005, 0.014)], 0.034, 0.0035, PHONE, ref=Z, e=5, r=0.001)
            for x, z in ((-0.060, 0.022), (-0.042, 0.022), (-0.051, 0.006)): m.lathe([(0.0, 0.0075), (0.0022, 0.0075), (0.0024, 0.0062)], GLASS, (x, 0.0066, z), Y, 28)
        part("phone", phone); s.cache = None
    @staticmethod
    def _frame(z_down, front):
        z = -unit(z_down); x = unit(np.cross(front, z)); return np.column_stack([x, np.cross(z, x), z])
    def _set(s, n, R, p):
        X = np.eye(4); X[:3, :3] = R; X[:3, 3] = p; s.o[n].matrix_world = Matrix(X.tolist())
    @staticmethod
    def _ik(a, b, l1, l2, pole):
        d = b - a; L = min(np.linalg.norm(d), (l1 + l2) * 0.999); u = unit(d); c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); p = unit(pole - (pole @ u) * u); return a + u * l1 * c + p * l1 * np.sqrt(max(0, 1 - c * c)), a + u * L
    def pose(s, cam_pos, cam_R, yaw, phase, speed, height):
        """height: phone height over the soil. yaw: heading of the body."""
        f = np.array([np.sin(yaw), np.cos(yaw), 0.0]); r = np.array([f[1], -f[0], 0]); up = np.array([0, 0, 1.0]); lens = np.array([-0.051, 0.010, 0.014]); PR = np.column_stack([cam_R[:, 0], -cam_R[:, 2], cam_R[:, 1]]); pp = cam_pos - PR @ lens - PR[:, 1] * 0.002; s._set("phone", PR, pp)
        k = float(np.clip((1.30 - height) / 0.55, 0, 1)); k = k * k * (3 - 2 * k)                              # 0 standing .. 1 kneeling
        base = cam_pos - f * (0.44 + 0.03 * k); g = float(terrain.height(base[0], base[1])); hip = np.array([base[0], base[1], 0]) - f * 0.10 * k; hip[2] = min(g + 0.93 - 0.45 * k, cam_pos[2] - 0.50 + 0.10 * k) if k > 0 else g + 0.92 - 0.03 * min(speed / 5, 1)
        lean = 0.10 + 0.06 * min(speed / 5, 1) + 0.10 * k; B = s._frame(-(up * np.cos(lean) + f * np.sin(lean)), f); s._set("hips", B, hip); ch = hip + B[:, 2] * 0.16; s._set("chest", B, ch); neck = ch + B[:, 2] * 0.485; look = unit(pp + up * 0.03 - (neck + up * 0.12)); hd = unit(look * (1, 1, 0.6)); hz = unit(up - (up @ hd) * hd); s._set("head", np.column_stack([np.cross(hd, hz), hd, hz]), neck)
        for sg, n in ((1, "R"), (-1, "L")):
            sh = ch + B @ np.array([sg * 0.185, 0, 0.345]); hand = pp + PR @ np.array([sg * 0.088, -0.012, -0.012]); el, h = s._ik(sh, hand + (-0.075 * f - 0.02 * up + sg * 0.01 * r), L_UA, L_FA, np.array([0, 0, -1.0]) + r * sg * 0.45 - f * 0.2); s._set("upper" + n, s._frame(el - sh, f + up * .3), sh); s._set("fore" + n, s._frame(h - el, up), el); s._set("hand" + n, s._frame(unit(hand - h) + f * .2, up), h)
            hp = hip + B @ np.array([sg * 0.095, 0, -0.03]); a = 2 * np.pi * (phase / 2 + (0 if sg > 0 else 0.5)); st = 0.12 + 0.11 * speed; w = min(speed / 0.8, 1)
            ft = hip + r * sg * (0.11 + 0.03 * k) + f * (w * st * np.cos(a) + (1 - w) * 0.03 * sg); lift = w * (0.05 + 0.03 * speed) * max(0, np.sin(a)); ft[2] = float(terrain.height(ft[0], ft[1])) + 0.09 + lift
            if k > 0: q = hip + r * sg * 0.13 + f * (0.30 if sg < 0 else -0.26); q[2] = float(terrain.height(q[0], q[1])) + (0.09 if sg < 0 else 0.10); ft = ft * (1 - k) + q * k
            kn, an = s._ik(hp, ft, L_TH, L_SH, f + up * 0.05 - (up * 0.6 * k if sg > 0 else 0)); s._set("thigh" + n, s._frame(kn - hp, f), hp); s._set("shin" + n, s._frame(an - kn, f + up * .2), kn); n_ = terrain.normal(an[0], an[1]); s._set("shoe" + n, s._frame(-n_, f), an + n_ * 0.0)
