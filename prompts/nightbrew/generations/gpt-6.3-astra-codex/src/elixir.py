"""Floating round-bottom flask, cork, gravity-fed jet and hand-cast sparks."""

import numpy as np
from cauldron import C
from matter import luminous_stream, metal, surface_of_revolution, unit
from stage import PI, TAU, V, bump, cos, gate, hue, rgb_alpha, rot, sat, sin, smooth

PINK = V(255, 14, 131)
HOT = V(253, 158, 73)
MINT = V(31, 228, 255)


def arc_stars(fx, point, t, amount, scale):
    if amount <= 0.001:
        return
    for j in range(27):
        u = (j * 0.61803 + 1.38 * t) % 1.0
        phase = 5.7 * u + j * 2.39996 + 5.3 * t
        rad = (58 + 17 * sin(j * 18.8)) * (0.57 + 0.43 * sin(PI * u)) * scale
        pos = point + V(rad * cos(phase), 62 - 139 * u + 10 * sin(phase), rad * sin(phase))
        fx.light(
            pos,
            (1.4 + 1.3 * cos(3 * j + 0.14 * t)) * scale,
            MINT if j % 3 == 1 else V(255, 156, 207),
            amount * sin(u * PI) ** 2,
            5 if j % 4 == 0 else 0,
            0.2 * t + 0.41 * j,
        )


def glass_pose(c, hand):
    t = c.t
    grow = gate(t, 0.68, 1.57, 5.88, 6.53)
    size = grow * (1 + 0.16 * bump(t, 1.6, 0.192) + 0.042 * sin(2 * c.bar))
    up = gate(t, 2.31, 2.83, 3.08, 3.6)
    tip = gate(t, 3.02, 3.93, 5.31, 6.035)
    lift = V(17 + 9 * sin(c.bar), -25 - 67 * grow - 23 * up + 7.5 * sin(2 * c.bar + 0.4), 85)
    target = V(885 + 10 * sin(c.bar), 394 + 18 * cos(2 * c.bar + 0.35), 349)
    # Gently move in front of the sleeve, then invert with a tiny overshoot.
    o = (hand + lift) * (1 - tip) + target * tip
    a = (
        0.14 * sin(c.bar + 0.3)
        - 0.09
        + 2.45 * tip
        + 0.13 * bump(t, 3.89, 0.18)
        - 0.154 * bump(t, 6.04, 0.12)
    )
    direction = unit(V(-sin(a), -cos(a), 0.16 * sin(c.bar + 0.75)))
    return o, direction, size, o + direction * 95 * size


def bottle(st, c, hand, fx):
    t = c.t
    if t < 0.25 or t > 6.9:
        return
    o, axis, s, lip = glass_pose(c, hand)
    power = gate(t, 0.25, 1.03, 6.0, 6.86)
    arc_stars(fx, hand + V(9, -65, 63), t, power * (1.0 - 0.35 * c.pour), 0.58 + 0.61 * power)
    fx.light(hand + V(1, -6, 33), 24, PINK, 0.36 * power)
    fx.light(o + V(0, 0, 60), 49, PINK, 0.33 * power)
    fx.light(
        o + V(0, 0, 61), 14, V(239, 138, 250), 1.28 * bump(t, 1.28, 0.16) + bump(t, 6.34, 0.13), 6.4, -t
    )
    if s < 0.007:
        fx.flush()
        return
    pp = (
        np.array(
            [
                (28, 29),
                (35, 26),
                (42, 17),
                (50, 13.5),
                (64, 13.5),
                (68, 15.5),
                (71, 16),
                (74, 13.5),
                (82, 13.5),
                (84, 18),
                (89, 18.6),
                (94, 18),
                (95, 14),
                (93, 10),
                (91, 9.6),
                (89, 0.2),
            ],
            "f",
        )
        * s
    )
    pts, n, y, _az = surface_of_revolution(o, axis, pp, 56)
    mat = metal(n, "teal", V(60, 13, 60))
    mat += V(117, 3, 73) * np.maximum(0, n[..., 2:3]) ** 3
    band = ((y / s > 66) & (y / s < 73)) | ((y / s > 82) & (y / s < 95.1))
    mat = np.where(band[..., None], metal(n), mat)
    mat = np.where(((y / s > 89) & (n @ axis > 0.61))[..., None], V(47, 12, 44), mat)
    st.mesh(pts, rgb_alpha(mat))
    # The colored charge drains as the bottle turns, with a rolling meniscus.
    fraction = 0.705 - 0.694 * smooth(3.63, 5.58, t)
    fx.glass(
        o,
        48.1 * s,
        PINK,
        kind=2,
        level=fraction,
        tilt=0.11 * sin(2 * c.bar) + 0.06 * sin(5 * c.bar),
        phase=3.0,
    )
    fx.flush()
    if fraction > 0.04:
        for j in range(10):
            h = (0.22 * j + 0.457 * t + 0.07 * sin(j)) % 1.0
            p = V(20 * sin(j * 3.78 + 0.3 * t) * s, (29 - 63 * h) * s, 47 * s)
            if p[1] > (1 - 2 * fraction) * 48 * s:
                fx.light(
                    o + p,
                    s * (1.1 + 2.1 * (j % 3 == 1)),
                    V(255, 138, 212),
                    sin(PI * h),
                    2.7,
                    0.6 * t + 0.38 * j,
                )
    # The cork arcs off the neck. Its initial momentum carries it clear of the hand.
    age = max(0, t - 2.8125)
    if age < 0.97:
        size = s * (1.0 - smooth(0.69, 0.97, age))
        place = lip + axis * 5 * s + V(310 * age, -694 * age + 878 * age**2, 77 * age)
        spin = rot(age * 4.7, age * 3.6, age * 10.4) @ axis
        profile = (
            np.array([(-10, 10), (-3, 10.1), (1, 13), (16, 15.2), (18, 14.6), (18.3, 0.1)], "f") * size
        )
        pts, n, h, a = surface_of_revolution(place, spin, profile, 38)
        oak = V(95, 41, 19) + V(125, 78, 42) * np.maximum(n @ V(-0.646, -0.679, 0.35), 0.0)[..., None]
        oak += V(15, 12, 5) * np.cos(17 * a + np.sin(h))[..., None]
        oak += V(77, 18, 47) * np.clip(n[..., 0:1], 0, 1)
        st.mesh(pts, rgb_alpha(oak))
        fx.light(lip + axis * 15, 14, V(255, 175, 104), 1.4 * bump(t, 2.83, 0.087), 5, 3 * t)

    if not (3.48 < t < 6.07):
        return
    # Model the participating section of a free jet. Successive drops leave the
    # neck with lateral momentum and fall down an accelerating parabolic arc.
    first = sat((t - 5.52) / 0.44)
    last = sat((t - 3.55) / 0.425)
    if last - first < 0.003:
        return
    s0 = np.linspace(first, last, 73, dtype="f")
    u = np.linspace(0, 1, 73, dtype="f")
    start = lip
    end = C + V(102, 0, 16)
    time = t - 0.43 * s0
    curve = start + (end - start) * s0[:, None]
    curve[:, 1] -= 254.0 * s0 * (1.0 - s0)
    curve[:, 0] -= 39.0 * s0 * (1.0 - s0)
    curve[:, 0] += np.sin(time * 21.0) * s0 * (2.0 + 2 * s0)
    curve[:, 2] += np.sin(time * 31.0) * 4 * s0
    width = 9.45 / (1 + 0.79 * s0) + 1.33 * np.sin(26 * time) + 0.82 * np.cos(36 * time + 4 * s0)
    if first > 0:
        width *= np.clip(u * 18.0, 0.0, 1.0)
    if last < 1:
        width *= np.clip((1 - u) * 15.0, 0.0, 1.0)
    width *= 1.0 - 0.44 * bump(t, 4.73, 0.102) - 0.31 * bump(t, 5.33, 0.071)
    tint = V(252, 14, 123) + V(0, 65, 85) * (0.53 + 0.47 * np.sin(time * 21.0))[:, None]
    luminous_stream(st, curve, width, tint, 0.95, 1.14, t)
    for j in range(21):
        uu = (t * 2.27 + j * 0.72705) % 1
        if first <= uu <= last:
            idx = min(len(curve) - 1, round((uu - first) / (last - first) * 72))
            q = curve[idx] + V((12 + 8 * uu) * sin(j * 3.1), 2, 10)
            fx.glass(q, (1.35 + 2.65 * (j % 4 == 0)) * sin(PI * uu), PINK, 0.95, aspect=1.4)
    hit = gate(t, 3.876, 4.10, 5.9, 6.04)
    fx.light(end + V(0, -8, 82), 31, PINK, hit * 0.84)
    for j in range(16):
        aa = (t * (1.67 + 0.068 * j) + j * 0.618) % 1.0
        q = end + V(
            53 * aa * sin(13 * j), -4 * aa * (1.0 - aa) * (25 + 15 * cos(6 * j)), 62 * aa * cos(j * 13)
        )
        fx.glass(q, (1.8 + 3 * (j % 5 == 1)) * hit, PINK, sin(PI * aa) ** 0.5)


def simmer(st, c, fx):
    # Seven flight durations, all integral numbers of cycles in 15 s.
    for j in range(45):
        cycle = 9 + j % 7
        u = (cycle * c.t / 15 + (0.61803398875 * j + 0.032)) % 1.0
        a = j * 2.39996 - c.spin * 0.333333333333 + 1.75 * u
        r = (57.0 + 137 * ((0.98123 + 1.4142 * j) % 1.0)) * (1 - 0.28 * u)
        height = 17.0 + (j % 8) * 6.1 + 20 * c.charge + 49 * c.trip
        p = C + V(r * sin(a), 0.25 * r * cos(a) + 1.0 - height * 4.0 * u * (1.0 - u), 0.968 * r * cos(a))
        dx = 1.0 + c.charge + c.trip
        size = (1.7 + 6.6 * (0.53 + 0.47 * cos(j * 3.7)) ** 3) * sin(u * PI) ** 0.46
        m = c.infuse
        color = (1 - m) * MINT + m * 246 * hue(0.87 + j * 0.036 + c.t * 0.39)
        fx.glass(p, size * dx, color, 0.88, aspect=1 + 0.3 * cos(TAU * u))
        if j % 6 == 1:
            fx.light(p + V(0, 0, 12), size * 0.48, color, 1.3 * sin(u * PI), 3.9, tangent(j, c))
    # Pinpoints of light spiral upward with the rising steam.
    for j in range(31):
        u = (c.loop * (2 + j % 4) / TAU + 0.78 + j * 0.61803399) % 1
        a = 10 * u - 2.4 * j + 3 * c.loop
        r = 88 + 86 * u + 22 * cos(j * 2.31)
        p = C + V(r * cos(a), -27.0 - u * (79 + 90 * (j % 3 == 0) + 115 * c.infuse), 100 * sin(a))
        fx.light(
            p,
            1.25 + 1.0 * sin(13 * j),
            MINT * (1 - c.infuse) + c.infuse * 245 * hue(a / TAU),
            0.89 * sin(u * PI) ** 1.5,
            5.6 if j % 4 == 1 else 0.0,
            -u + j * 0.1,
        )


def tangent(j, c):
    return c.loop * 2 + j * 1.72
