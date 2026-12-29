"""The alchemist's articulated relief rig, painted underlayers and facial controls."""

import cv2 as cv
import numpy as np
import shapes as S
from stage import (
    ART,
    TAU,
    Relief,
    V,
    cos,
    dome,
    gate,
    hue,
    mask,
    pigment,
    radial,
    rgb_alpha,
    sin,
    texture,
    turn,
)


def _rigid_then_hinge(pts, pivot, angles, shift, bone, hinge, blend):
    a = turn(pts, bone, hinge)
    return turn(pts + (a - pts) * blend[:, None], pivot, angles, shift)


def mix(a, b, w):
    return a * (1 - w) + b * w


def relight(layer, c, power, front=0.0, cast=0.0):
    pts = layer.rest
    x, y, _z = pts.T
    lamp = radial(x, y, 626, 780, 467, 455)
    spell = radial(x, y, 901, 420, 165, 198) * c.palm_light
    breath = 0.86 + 0.14 * c.pulse + 0.06 * sin(c.bar + 0.1)
    fire = 0.035 + 0.105 * c.charge + 0.35 * c.trip + 0.25 * c.impact
    color = 2.1 * c.tint - V(0.26, 1.24, 1.52)
    k = layer.shade
    k[:, :3] = 1 - 0.115 * c.collapse - 0.05 * c.casting + front * (0.04 * c.pulse - 0.017)
    k[:, :3] += (lamp * power * breath)[:, None] * (0.4 * fire + c.chroma * 0.365 * color)
    k[:, :3] += (spell * 0.25 * power)[:, None] * V(1.0, -0.45, 0.43)
    k[:, 3:] = (lamp * power)[:, None] * (
        c.tint * (4 + 42 * fire + 11 * c.charge) * breath + c.neon * cast * 27 * c.trip
    ) + spell[:, None] * V(38, 0, 18) * power
    k[:, 3:] += (c.wham * 32 + 3 * c.pulse) * power


def wrist_bridge(st, c, inset, exit_point, heel, side):
    """Continuous round forearm skinned between the sleeve socket and palm.
    The cuff and palm are separately hinged. Each end of this bridge is defined
    in its own parent bone's coordinates so it stays seated during a wrist flick.
    """
    from matter import unit

    u = np.linspace(0.0, 1.0, 28, dtype="f")[:, None]
    curve = (1 - u) ** 2 * inset + 2 * u * (1 - u) * exit_point + u * u * heel
    direct = unit(np.gradient(curve, axis=0))
    across = unit(np.cross(direct, V(0, 1, 0)))
    vertical = unit(np.cross(across, direct))
    angle = np.linspace(0, TAU, 47, dtype="f")[None, :]
    n = across[:, None, :] * np.cos(angle)[..., None] + vertical[:, None, :] * np.sin(angle)[..., None]
    r = (30.4 - 4.5 * u + 1.3 * np.cos(u * 6.2)) * (1.0 - 0.026 * np.sin(18 * u))
    r *= np.sqrt(np.clip((1.0 - u) * 4.0, 0, 1))
    if side < 0:
        r *= 1.24
    world = curve[:, None, :] + n * r[..., None]
    # The projected palm shares the same volume as the round wrist. Reserve
    # the front of that volume for the continuous painted hand surface.
    world[:, :, 2] = curve[:, None, 2] + n[:, :, 2] * r * 0.24
    e = np.maximum(0, n @ V(-0.71, -0.46, 0.52))
    fresnel = np.maximum(0.0, n[..., 0] * side)
    rim = fresnel**9
    value = np.clip((u - 0.23) * 1.26, 0, 1.0)
    shade = 0.34 + 0.6 * value + 0.19 * e + 0.046 * np.sin(u * 27 + np.cos(angle) * 2.0)
    body = V(1, 11, 39) + shade[..., None] * V(5, 94, 178)
    body += value[..., None] * (e[..., None] * V(27, 50, 33) + rim[..., None] * V(111, 7, 68))
    body += (0.035 * np.sin(27 * angle + 13 * u) + 0.027 * np.sin(8 * angle - 30 * u))[..., None] * V(
        14, 65, 101
    )
    body += np.maximum(0.0, -n[..., 0:1]) ** 12 * V(14, 61, 52)
    body += np.maximum(0.0, n[..., 0:1]) ** 10 * V(62, 8, 64)
    body += np.exp(-(((u - 0.43) / 0.046) ** 2))[..., None] * V(1, 19, 25)
    body *= np.clip(u * 2.35 + 0.05, 0.14, 1.0)[..., None]
    body *= 1 - 0.32 * c.collapse
    body += c.tint * 21 * c.chroma
    st.mesh(world, rgb_alpha(body))
    return curve


def wristband(st, c, pose, right):
    """Curved brass and enamel trim where the lit hand rolls into shadow."""
    from matter import metal, tube

    u = np.linspace(0.0, 1.0, 45, dtype="f")
    if right:
        a, b, d, e = V(832, 565, 145), V(835, 600, 194), V(867, 612, 193), V(887, 599, 149)
        step = V(-1.1, 5, 0)
    else:
        a, b, d, e = V(335, 607, 81), V(370, 634, 138), V(355, 679, 131), V(318, 699, 94)
        step = V(4.1, 1.75, 0)
    f = u[:, None]
    mid = (1 - f) ** 3 * a + 3 * (1 - f) ** 2 * f * b + 3 * (1 - f) * f * f * d + f**3 * e
    for offset, width, material in ((0.15, 3.9, "teal"), (-0.46, 1.33, "gold"), (0.7, 1.58, "gold")):
        curve = pose(mid + step * offset)
        points, n = tube(curve, width * np.clip(13.0 * u * (1.0 - u), 0.0, 1.0), 14)
        st.mesh(points, rgb_alpha(metal(n, material, c.tint * 14.0)))


class Alchemist:
    def __init__(self, master, under, shop, n):
        self.n = n
        self.k = n / ART
        # A fitted color map covers every visible edge of the original artwork.
        # Only previously obscured regions need independent exposure plates.
        paint = texture(master, n)
        outside = texture(shop, n)
        clean = texture(under, n)
        room_cut = mask(n, [S.HAT, S.FACE, S.ROBE, S.PALM, S.HOLD, S.ROD, S.ORB], 0)
        # The tilted staff and sleeve can uncover some of the surrounding glow.
        room_cut = cv.dilate(room_cut, cv.getStructuringElement(cv.MORPH_ELLIPSE, (41, 41)))
        room_cut = cv.GaussianBlur(room_cut, (0, 0), 6 * self.k)
        # Take unobstructed shadows from the empty plate, including the old light
        # cast on the neighboring bottles. The surrounding detail uses the fit.
        clear = mask(
            n,
            """M 41 44 L 287 64 410 253 650 -15 776 -20 1037 293
                       1014 409 1030 581 955 641 906 732 896 837 334 883
                       232 702 205 520 159 421 9 283 Z""",
            10,
        )
        background = pigment(paint, outside, cv.max(clear, room_cut).astype("f") / 255)
        # Matching unworn tunic projected on one deforming shoulder / sleeve mesh.
        # Its extra cloth is necessary as the beard and hands swing independently.
        from pathlib import Path

        cape = texture(Path(shop).with_name("robe.png"), n)
        matte = mask(n, S.ROBE, 0.42)

        def folds(x, y):
            return (
                -185
                + 67 * dome(x, y, 618, 692, 235, 258)
                + 166 * dome(x, y, 320, 665, 194, 110)
                + 153 * dome(x, y, 920, 580, 161, 124)
                + 13 * np.sin(x * 0.036 + 0.45 * np.cos(y * 0.02))
            )

        self.chest = Relief(cape, folds, matte, 3.65)
        arm = self.chest.rest
        xx, yy, _ = arm.T

        def weight(d):
            u = np.clip(d, 0.0, 1.0)
            return (u * u * (3 - 2 * u))[:, None]

        self.sleeveL = weight((505 - xx) / 114) * weight((yy - 483) / 91)
        self.sleeveR = weight((xx - 748) / 105) * weight((yy - 474) / 66)
        arm += self.sleeveL * V(40, -31, 30) + self.sleeveR * V(-45, 22, 36)
        # The upper cuff is a hollow oblique ring. Its front edge has to
        # occlude the wrist, while the wrist occludes the back edge.
        dx, dy = xx - 873.0, yy - 579.0
        long = 0.825 * dx - 0.565 * dy
        short = 0.565 * dx + 0.825 * dy
        rimdist = short - 34.5 * np.sqrt(np.clip(1.0 - (long / 61.0) ** 2, 0, 1))
        lip = (
            weight((rimdist + 3.6) / 7.2)
            * weight((68.0 - np.abs(long)) / 8.0)
            * weight((72 - short) / 21.0)
        )
        arm[:, 2] += 80.0 * lip[:, 0]
        dx, dy = xx - 339.0, yy - 644.0
        rimdist = dx - (40.0 * np.sqrt(np.clip(1.0 - (dy / 64.0) ** 2, 0, 1)) + 0.21 * dy)
        lip = (
            weight((rimdist + 4.0) / 7.5) * weight((68.0 - np.abs(dy)) / 9.0) * weight((90.0 - dx) / 34.0)
        )
        arm[:, 2] += 59.0 * lip[:, 0]
        self.hold = Relief(paint, lambda x, y: 61 + 53 * dome(x, y, 295, 646, 67, 76), S.HOLD, 6)
        self.rod = Relief(paint, lambda x, y: 39.0 + 0.037 * (620 - y), S.ROD, 7)
        ob = mask(n, S.ORB, 2.0)
        self.orb = Relief(paint, lambda x, y: 61 + 95 * dome(x, y, 174, 237, 109, 120), ob, 6)
        self.hand = Relief(
            paint, lambda x, y: 123 + 44 * dome(x, y, 905, 547, 98, 58) + 0.30 * (x - 897), S.PALM, 5
        )
        hat_depth = lambda x, y: (
            -98 + 128 * dome(x, y, 641, 329, 385, 111) + 50 * dome(x, y, 693, 180, 213, 156)
        )
        self.hat = Relief(paint, hat_depth, S.HAT, 8)
        head_mat = mask(n, S.FACE, 0.95)
        # Hide the straight top of the face behind the wavy underside of the brim.
        hairline = mask(
            n,
            """M 492 398 Q 510 398 511 377 Q 511 331 567 334
            Q 601 317 625 350 Q 648 345 660 345 Q 706 305 756 339
            Q 781 345 794 395 L 831 401 852 730 417 730 418 378 Z""",
            1.7,
        )
        head_mat = cv.min(head_mat, hairline)
        beard = pigment(paint, clean, mask(n, S.CHIN, 12).astype("f") / 255)

        def head_depth(x, y):
            return (
                -25
                + 95 * dome(x, y, 642, 481, 193, 224)
                + 52 * dome(x, y, 645, 545, 130, 189)
                + 74 * dome(x, y, 582, 399, 61, 59)
                + 74 * dome(x, y, 717, 399, 61, 59)
                + 58 * dome(x, y, 651, 412, 24, 29)
                + 25 * radial(x, y, 632, 654, 54, 64)
            )

        self.face = Relief(beard, head_depth, head_mat, 4.8)
        self.eyes = []
        for cx, cy in ((582, 396), (717, 396)):
            box = (cx - 45, cy - 45, 90, 90)
            area = self.face.field(*box)
            field = area.copy()
            sample = clean[
                round((cy - 45) * self.k) : round((cy + 45) * self.k),
                round((cx - 45) * self.k) : round((cx + 45) * self.k),
            ].copy()
            h, w = area.shape[:2]
            yy, xx = np.mgrid[:h, :w].astype("f")
            u = (xx + 0.5) * 90 / w - 45
            v = (yy + 0.5) * 90 / h - 45
            self.eyes.append((area, field.astype("f"), sample.astype("f"), u, v))
        self.mouth = self.face.field(615, 439, 76, 55)
        self.open = self.mouth.copy().astype("f")
        self.smile = clean[
            round(439 * self.k) : round(494 * self.k), round(615 * self.k) : round(691 * self.k)
        ].astype("f")
        sy, sx = np.mgrid[: self.open.shape[0], : self.open.shape[1]].astype("f")
        self.mx = (sx + 0.5) / self.k - 38
        self.my = (sy + 0.5) / self.k - 26.0
        self.mouthmask = np.clip((1.0 - (self.mx / 36) ** 2 - (self.my / 23) ** 2) * 3.7, 0, 1)[..., None]
        # Paint the stationary props on separate depth surfaces, with the liquid
        # and ladle placed physically between the back wall and near lip.
        blocker = mask(n, [S.TABLE, S.POT], 0.45)
        basin = mask(
            n,
            """M 330 735 Q 400 665 590 654 Q 886 641 904 748
                    L 867 839 Q 618 886 350 824 Z""",
            7.0,
        )
        obscured = mask(n, """M 293 798 L 351 777 365 876 322 913 Z""", 3.0)
        top = pigment(background, outside, cv.max(basin, obscured).astype("f") / 255.0)
        self.room = Relief(top, -580.0, step=19)
        self.bench = Relief(top, lambda x, y: 124.0 + np.clip((y - 750) * 2.5, 0.0, 499.0), blocker, 12)
        self.rim = Relief(top, lambda x, y: 674 + 54 * dome(x, y, 630, 844, 258, 94), S.RIM, 6)
        # The table edge, body and elliptical lip share one projection but
        # separate occlusion depths, as on a real hollow vessel.
        for obj in (self.room, self.bench, self.rim):
            obj.stage_rest = obj.rest.copy()
            xx, yy, zz = obj.stage_rest.T
            v = np.clip((yy - 404) / 329, 0, 1)
            zz[:] = -464 + v * v * (3 - 2 * v) * (850 + 0.96 * (yy - 750))
        # Light lobe positions on the stationary glass and hanging lamps.
        self.lights = [
            (35, 145, 40, 66),
            (543, 131, 48, 47),
            (600, 45, 58, 51),
            (1132, 34, 65, 70),
            (1099, 141, 60, 70),
            (960, 217, 45, 38),
            (1071, 383, 67, 65),
            (990, 220, 65, 50),
        ]
        self.candles = [
            (1012, 696, 54, 63),
            (150, 937, 136, 122),
            (232, 834, 82, 76),
            (1184, 683, 143, 162),
            (79, 811, 62, 97),
            (630, 949, 66, 80),
        ]
        for l, regions in ((self.room, self.lights), (self.bench, self.candles)):
            xx, yy, _ = l.rest.T
            l.lamps = np.stack([radial(xx, yy, *location) for location in regions])
        # The owl shuts its eyes ahead of the shockwave. The owl on the
        # open page catches that light a few frames later.
        self.witnesses = []
        for page, x, y in [
            (False, 423, 139.5),
            (False, 447.5, 139.5),
            (True, 1041, 1059),
            (True, 1092.5, 1067),
        ]:
            for layer in [self.bench, self.room] if page else [self.room]:
                half = 21 if page else 13
                eye = layer.field(round(x - half), round(y - half), half * 2, half * 2)
                rows, cols = eye.shape[:2]
                yy, xx = np.mgrid[:rows, :cols].astype("f")
                dx = (xx + 0.5) / self.k + round(x - half) - x
                dy = (yy + 0.5) / self.k + round(y - half) - y
                self.witnesses.append((page, eye, eye.astype("f"), dx, dy))
        self.spellpoint = V(920, 415, 80)
        self.orbpoint = V(185, 232, 130)

    def expression(self, c):
        for i, (area, original, shut, x, y) in enumerate(self.eyes):
            d2 = x * x + y * y
            r = np.sqrt(d2)
            edge = np.clip((42.5 - r) * 0.64, 0, 1.0)
            # The eyelids meet over a moving pupil below a stationary specular lens.
            px = (1 - 2 * i) * 6.55 + c.gaze[0] * 10
            py = 2.2 + c.gaze[1] * 6.0
            radius = 1.0 + 0.078 * c.recoil + 0.046 * c.pulse + 0.07 * c.gather - 0.13 * c.trip
            er = np.hypot((x - px) / (25.5 * radius), (y - py) / (37.2 * radius))
            iris = np.clip((1.014 - er) * 24, 0, 1)
            # Glass is lit from below. Lift the lower edge and retain a bright rim.
            bg = V(6, 112, 168) + V(8, 80, 89) * np.clip(
                0.52 + 0.36 * y[..., None] / 39 + 0.38 * (r[..., None] / 44) ** 3, 0.0, 1.0
            )
            rim = np.exp(-(((er - 0.924) * 10.0) ** 2))
            inside = V(1.5, 18, 35) + V(3, 24, 48) * np.clip(0.51 + y[..., None] / 80, 0, 1)
            inside += V(0, 32, 51) * rim[..., None]
            if c.trip > 0.002 or c.charge > 0.05:
                phi = np.arctan2(y - py, x - px)
                wave = TAU * er * 1.42 - phi - 3 * c.bar
                gold = hue(er * 1.2 - phi / TAU - 0.55 * c.t + i * 0.2)
                inside += (
                    gold * ((0.5 + 0.5 * np.cos(wave)) ** 4 * (170 * c.trip + 22 * c.charge))[..., None]
                )
            mixed = mix(bg, inside, iris[..., None])
            blink = c.shut
            if blink > 0.0001:
                curve = 9 + 0.0055 * x * x
                lid = 1 - np.clip((56 * (1 - blink) - np.abs(y - curve)) * 1.33, 0, 1.0)
                mixed = mix(mixed, shut, lid[..., None])
            hx = -10.5 + 1.8 * c.gaze[0]
            hy = -3.5 + 2 * c.gaze[1] - 1.4 * c.pulse
            glint = np.exp(-((x - hx) ** 2 + (y - hy) ** 2) / (2 * (5.3 + 1.4 * i) ** 2))
            color = V(106, 242, 255) if not i else V(255, 38, 172)
            mixed += (0.57 * glint + 1.63 * glint**3)[..., None] * (1 - 0.89 * blink) * color
            mixed += np.clip((glint - 0.61) * 7, 0, 1)[..., None] * (1 - 0.95 * blink) * V(239, 220, 231)
            mixed += (
                130 * np.exp(-((x - px + 9.0) ** 2 + (y - py - 5.0) ** 2) / 5.8)[..., None] * (1 - blink)
            )
            sheen = np.clip(
                ((x + 24.0 + 0.75 * (y + 22.0)) / 4.5) ** 2 + ((y + 22.0) / 8.0) ** 2, 0.0, 1.0
            )
            mixed += V(188, 190, 192) * (1 - sheen[..., None]) * (1 - 0.2 * i)
            # Grain is attached to the pigment and stays stable from frame to frame.
            mixed += 0.14 * (original - cv.GaussianBlur(original, (0, 0), 1.75))
            area[:] = np.clip(mix(original, mixed, edge[..., None]), 0, 255).astype("uint8")
        smile = max(0.88 * c.laugh, 0.73 * c.focus, gate(c.t, 6.15, 6.65, 7.07, 7.7), 0.95 * c.shut)
        self.mouth[:] = np.clip(mix(self.open, self.smile, self.mouthmask * smile), 0, 255).astype(
            "uint8"
        )

    def companions(self, c):
        blink = max(gate(c.t, t, t + 0.070, t + 0.128, t + 0.242) for t in (0.88, 3.03, 5.67, 13.91))
        blink = max(blink, gate(c.t, 9.225, 9.342, 9.69, 9.83))
        enchanted = gate(c.t, 9.53, 9.82, 12.46, 13.79)
        for page, eye, original, dx, dy in self.witnesses:
            if page:
                u = dx + 0.10 * dy
                v = dy - 0.10 * dx
                rad = np.hypot(u / 14.3, v / 12.2)
                ring = np.exp(-(((rad - 0.79) * 9.5) ** 2)) + 0.16 * np.exp(-(rad**2) * 1.95)
                sheen = np.exp(-0.15 * ((u + 3.0) ** 2 + (v + 3.8) ** 2))
                energy = (0.71 + 0.29 * c.pulse) * enchanted
                tint = c.neon * V(127, 170, 180) + V(30, 31, 28)
                light = ring[..., None] * tint + sheen[..., None] * V(173, 212, 201)
                color = original + energy * light
            else:
                edge = np.clip(11.65 - np.hypot(dx, dy), 0, 1)
                line = 1.7 - 0.029 * dx * dx
                cover = np.clip(abs(dy - line) - (1.0 - blink) * 14.0 + 0.8, 0.0, 1.0) * edge
                # Light on the eyelids falls off away from the curved lash.
                lid = (
                    V(30, 19, 21)
                    + np.exp(-(((dy - line) * 0.40) ** 2))[..., None] * V(32, 14, 2)
                    + np.exp(-(((dy - line + 0.95) * 1.28) ** 2))[..., None] * V(121, 77, 12)
                )
                color = mix(original, lid, cover[..., None])
            eye[:] = np.clip(color, 0, 255).astype("uint8")

    def play(self, st, c):
        self.expression(c)
        self.companions(c)
        b, p = c.bar, c.loop
        for layer, amp, boost in ((self.room, 0.47, 0), (self.bench, 0.58, 0.5)):
            relight(layer, c, amp, boost)
            # Quasi-random periodic flicker. All lamps come back to their initial state.
            idx = np.arange(len(layer.lamps), dtype="f")
            v = (
                0.076 * np.sin((18 + idx) * p + 2.7 * idx)
                + 0.041 * np.sin((32 + idx) * p - 2 * idx)
                + 0.11 * c.pulse
                + 0.18 * c.trip * np.sin(2 * b + idx)
            )
            layer.shade[:, :3] += (v @ layer.lamps)[:, None]
        st.paint(self.room)
        from astral import backdrop

        backdrop(st, c)
        # Shoulder and neck bones move in counterphase with the stirring stick.
        bob = (
            5.5 * sin(b - 0.7)
            + 3.2 * c.groove
            + 6.0 * sin(3 * p)
            - 23 * c.recoil
            + 14 * c.gather
            + 12 * c.dip
        )
        lean = 14 * sin(2 * p) + 14 * c.focus - 21 * c.casting + 7 * sin(b) * c.trip
        shoulders = V(
            0.018 * sin(b), 0.038 * sin(2 * p) + 0.076 * c.focus, 0.017 * sin(b + 0.15) - 0.034 * c.focus
        )
        move = V(lean, bob, 13 * sin(b) + 23 * c.focus)
        base = V(627, 738, -166)
        chest = turn(self.chest.rest, base, shoulders, move)
        relight(self.chest, c, 0.87)

        # His right wrist guides the staff, its head describes a visible arc.
        fulcrum = V(450, 573, -110)
        reach = V(
            0.035 * sin(2 * b),
            0.065 * sin(b) + 0.15 * c.casting,
            0.084 * sin(b - 0.41) + 0.211 * c.casting - 0.12 * c.recoil - 0.05 * c.dip,
        )
        wrist = V(289, 641, 55)
        wristangle = V(
            0.019 * sin(b + 0.22),
            0.015 * sin(b),
            0.049 * sin(b + 0.2) + 0.22 * c.casting - 0.064 * c.recoil,
        )

        def staff(points):
            return turn(turn(points, wrist, wristangle), fulcrum, reach, move)

        self.orbpoint = staff(V(185, 229, 129))
        self.staff_pose = staff
        left_forearm = turn(self.chest.rest, fulcrum, reach, move)

        wristband(st, c, staff, False)
        # A two-joint lift and flick of the opposite forearm releases the flask.
        elbow = V(809, 639, -68)
        fore = V(
            0.16 * c.toss + 0.052 * sin(b),
            -0.10 * c.focus + 0.08 * sin(2 * p),
            -0.05
            - 0.082 * sin(b + 0.41)
            - 0.19 * c.conjure
            - 0.14 * c.toss
            + 0.20 * c.dip
            + 0.20 * c.recoil
            + 0.15 * c.casting,
        )
        plift = move + V(
            35 * c.conjure + 10 * sin(b), -3 - 25 * c.conjure + 7 * sin(b + 0.15), 15 * c.conjure
        )
        right_forearm = turn(self.chest.rest, elbow, fore, plift)
        skin = chest + (left_forearm - chest) * self.sleeveL + (right_forearm - chest) * self.sleeveR
        st.paint(self.chest, skin)

        def glove(p):
            return turn(V(*p), fulcrum, reach, move)

        self.left_wrist = wrist_bridge(
            st, c, glove((397, 650, -13)), glove((360, 646, 34)), staff(V(305, 641, 45)), -1
        )
        for layer in [self.rod, self.hold, self.orb]:
            relight(layer, c, 0.85, 0.7)
            if layer == self.orb:
                layer.shade[:, :3] *= 1 + 0.105 * sin(2 * b) + 0.29 * c.casting
            st.paint(layer, staff(layer.rest))
        wh = V(863, 580, 121)
        angles = V(
            -0.046 * sin(b),
            0.15 * c.toss - 0.1 * c.casting,
            -fore[2] * 0.72 + 0.058 * sin(2 * b - 0.2) - 0.10 * c.pour,
        )

        def lift(pts):
            return turn(turn(pts, wh, angles) + V(14, -1, 1), elbow, fore, plift)

        def cuff(p):
            return turn(V(*p), elbow, fore, plift)

        self.right_wrist = wrist_bridge(
            st, c, cuff((867, 628, -13)), cuff((871, 603, 46)), lift(V(861, 555, 76)), 1
        )
        palm = lift(self.hand.rest)
        self.spellpoint = lift(V(917, 487, 210))
        self.hand_pose = lift
        relight(self.hand, c, 1.0, 0.7)
        st.paint(self.hand, palm)
        wristband(st, c, lift, True)
        # A soft neck turn, a physical recoil and delayed droop of the felt brim.
        target = V(642, 607, -65)
        hroll = (
            0.029 * sin(b + 0.63)
            - 0.059 * c.focus
            + 0.073 * c.casting
            + 0.05 * c.recoil
            + 0.047 * c.trip * cos(b)
        )
        hairangles = V(
            0.058 * sin(b - 0.4) + 0.082 * c.gather - 0.14 * c.recoil,
            0.099 * c.look - 0.085 * c.casting + 0.035 * sin(2 * p),
            hroll,
        )
        neckmove = move + V(
            7 * sin(b) + 22 * c.look,
            3 * c.groove + 13 * c.gather - 19 * c.recoil + 17 * c.jolt,
            24 * c.gather - 38 * c.recoil,
        )
        hat = self.hat.rest.copy()
        x, y, z = hat.T
        y += np.clip(np.abs(x - 626) / 347.0, 0.0, 1.0) ** 2 * (
            5.1 * sin(b - 1.1) + 9 * c.gather - 21 * c.recoil
        )
        # The flexible tall cone drags a little behind the head motion.
        x += np.clip((268 - y) / 249, 0.0, 1.0) ** 2 * (-19 * sin(b - 0.62) + 43 * c.recoil)
        h = turn(hat, target, hairangles, neckmove)
        relight(self.hat, c, 0.61, 0.2, 0.6)
        st.paint(self.hat, h)
        face = self.face.rest.copy()
        x, y, z = face.T
        fall = np.clip((y - 511) / 195, 0.0, 1.0) ** 2
        x += fall * (10 * sin(b - 1.3) + 16 * sin(2 * b) * c.trip + 7 * c.jolt)
        y -= fall * (6 * c.groove + 34 * c.recoil + 11 * c.trip)
        z += fall * 25 * sin(b - 1.1)
        relight(self.face, c, 0.65, 0.43, 0.52)
        st.paint(self.face, turn(face, target, hairangles, neckmove))
        st.paint(self.bench)
        self.lip(st, c)

    def lip(self, st, c):
        relight(self.rim, c, 0.58, 0.5)
        st.paint(self.rim)
