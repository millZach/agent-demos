"""Two timed ballistic crowns, ribbons of dye, a galaxy in a bubble and falling spray."""

import numpy as np
from cauldron import C
from cues import HIT
from matter import luminous_stream, unit
from stage import PI, TAU, V, bump, cos, gate, hue, rgb_alpha, sin, smooth


def crown(st, c, fx, age, scale, offset):
    if not 0 < age < 1.31:
        return
    life = gate(age, 0, 0.23, 0.43, 1.31)
    if life < 0.005:
        return
    # A radial, decelerating wall tears into narrow spikes at its advancing lip.
    a = np.linspace(0, TAU, 289, dtype="f")[None, :]
    u = np.linspace(0, 1, 47, dtype="f")[:, None]
    co = np.cos(7 * a + offset + 0.44 * np.sin(3 * a + 1.1))
    tips = (0.5 + 0.5 * co) ** 5
    fine = 0.5 + 0.5 * np.sin(17 * a + offset + 2 * np.cos(5.0 * a))
    h = (
        scale
        * life
        * (62 + 106 * tips + 29 * fine + 18 * np.cos(3 * a + offset) + 18 * np.cos(4 * a + 1.0))
    )
    w = 0.25 + np.clip(age * 2.0, 0, 1.0)
    radius = 64 + (99 + 33 * tips + 13 * fine) * u**2.75 * w + 5 * np.sin(18 * a + 9 * u + offset)
    theta = a + age * 1.6 + 0.65 * u + 0.051 * np.cos(12.0 * a + u * 3)
    y = 782 + radius * np.sin(theta) * 0.251 - h * u - 0.24 * life * np.sin(3 * u) * 14 + 12 * (1 - u)
    xyz = np.stack(
        (624 + radius * np.cos(theta), y, 444 + radius * np.sin(theta) * 0.968 + h * u * 0.22), axis=2
    )
    du, da = np.gradient(xyz, axis=(0, 1))
    n = unit(np.cross(du, da))
    rim = np.abs(n[..., 2])
    shine = np.abs(n @ V(0.42, -0.64, 0.642)) ** 27
    stripes = (0.5 + 0.5 * np.cos(14 * a + 3.6 * u + 2.2 * fine)) ** 8
    tint = hue(2.0 * a / TAU + 0.18 * u + 0.17 * offset + 0.49 * c.t)
    val = 0.71 + 0.16 * np.sin(5 * a + 1.7 * u) + 0.25 * stripes + 0.17 * u
    rgb = 225 * tint * val[..., None] + V(5, 16, 29)
    rgb += (
        V(172, 224, 255)
        * (1.07 * shine + 0.33 * (1.0 - rim) ** 3 + 0.21 * stripes + 0.7 * u**13)[..., None]
    )
    st.mesh(xyz, rgb_alpha(rgb, 0.68 + 0.22 * u + 0 * a), min(1.0, life * 3))
    for j in range(27):
        index = round(j * 288 / 27)
        pos = xyz[-1, index]
        fx.glass(
            pos, scale * life * (3 + 5 * (0.5 + 0.5 * cos(j * 18.8))), rgb[-1, index], 0.92, aspect=1.34
        )


def trajectory(u, num, side, phase, amp):
    """A sheaf of parabolic jets. High outer arcs curl behind the head."""
    lift = [550, 410, 359, 234, 507, 170][num] * amp * (1.0 + 0.088 * cos(phase * 2.4))
    reach = [573, 716, 470, 635, 689, 437][num] * amp * (0.94 + 0.12 * sin(phase * 3.2))
    height = lift * 4 * u * (1 - u)
    bend = (45 + 5 * num) * np.sin(u * PI) * np.sin(10 * u + phase + 0.6 * num)
    r0 = 49 + 12 * num
    dx = r0 + reach * (1.0 - (1.0 - u) ** 1.73) + bend + 9 * np.sin(16 * u + phase) * u
    depth = (-535 - 80 * num) * np.minimum(u * 2.5, 1.0) if num in (0, 2, 4) else 136 * np.sin(PI * u)
    vz = np.sin(10 * u + phase) * 61 + depth + 19 * (num - 2)
    y = 0.22 * vz - height + u * u * 250 + 19 * (1.0 - u) + 31 * np.sin(11 * u + phase) * np.sin(u * PI)
    return C + np.stack((side * dx, y, vz), axis=-1)


def fountain(st, c, fx, age, scale, phase):
    if not 0 < age < 2.69:
        return
    for side in (-1, 1):
        for j in range(6):
            if scale < 0.8 and j in (2, 4):
                continue
            release = (j % 3) * 0.068 + 0.085 * (j // 3) + (0.07 if side > 0 else 0.0)
            speed = 1.425 + 0.221 * cos(11.4 * j + side) + 0.19 * (j % 2)
            span = 0.35 + 0.36 * abs(sin(1.4 * j + 0.67))
            q = (age - release) / speed
            start = max(0.0, q - span / speed)
            end = min(1.0, q)
            if end - start < 0.008:
                continue
            theta = phase + j * 1.27 + 1.7 * side
            u = np.linspace(start, end, 111, dtype="f")
            curve = trajectory(u, j, side, theta, scale)
            # Broad roots, thin broken crests, thicker rounded heads that can
            # separate from the stream. No random per-frame turbulence.
            f = (u - start) / (end - start)
            taper = np.clip(f * 9 + 0.48 * int(start == 0), 0, 1) * np.sqrt(
                np.clip((1.0 - f) * 8.0, 0.0, 1.0)
            )
            variation = (
                0.72 + 0.32 * np.sin(u * 42.0 - age * 19.0 + theta) + 0.21 * np.cos(u * 74.0 + age * 3.0)
            )
            variation += 0.08 * np.sin(u * 134.0 - 21 * age)
            width = (16.0 - 1.13 * j) * scale * (1.0 - u) ** 1.22 * variation * taper
            width *= gate(q, 0, 0.11, 0.90, 1.42)
            tint = hue(
                phase * 0.13
                + 0.105 * j
                + 0.09 * side
                + 0.55 * u
                + 0.225 * age
                + 0.045 * np.sin(22 * u + theta)
            ) * 226 + V(14, 19, 32)
            luminous_stream(st, curve, width, tint, 0.85, 0.94, c.bar * 0.41)
            if q < 0.99:
                size = scale * (9.1 - 0.83 * j) * gate(q, 0, 0.1, 0.68, 1)
                fx.glass(curve[-1], size, tint[-1], aspect=1.1)
                fx.light(curve[-1] + V(0, -1, 18), size * 0.66, V(172, 218, 255), 0.8, 4.2, tangent(q))
            if j % 3 != 1:
                # Narrow trails of reflected light break away from main stream.
                line = curve.copy()
                line[:, 0] += np.sin(theta + 11 * u + age * 2.2) * 22.0 * np.sin(PI * u)
                line[:, 1] += np.sin(theta + 14 * u) * 27.0 * np.sin(PI * u)
                luminous_stream(
                    st, line, width * 0.255, tint * 0.57 + V(48, 108, 176), 0.86, 1.32, age * 1.86
                )
            for m in range(23):
                loc = (
                    curve[m * 4 + 8]
                    + V(23 * sin(23 * m + theta), 26 * sin(13 * m + age * 5.0), 9 + 26 * cos(17 * m))
                    * scale
                )
                size = scale * (1.5 + 3.7 * (0.5 + 0.5 * sin(m * 21 + j)) ** 4) * taper[m * 4 + 8]
                fx.glass(loc, size, tint[m * 4 + 8], 0.87)


def tangent(t):
    return t * 2.78


def spray(c, fx, rng, age, scale):
    if not 0.0 < age < 3.45:
        return
    # Fixed launch parameters give each drop a persistent ballistic trajectory.
    t0, speed, direction, dz, up, size, bias, color, streak = rng
    flight = age - t0 * 0.55
    vx = (speed * 2 - 1.0) * 663.0 * scale
    vy = (385.0 + up * 919.0) * scale
    x = 624 + (direction - 0.5) * 191 + vx * flight
    z = 436 + (dz - 0.41) * (185 + 555 * flight)
    y = 773 - vy * flight + (502 + 209 * bias) * flight**2 + 0.231 * (z - 436)
    visible = np.flatnonzero(
        (flight > 0) & (x > -20) & (x < 1274) & (y < 1310) & (y > -30) & (flight < 2.83)
    )
    for j in visible:
        p = V(x[j], y[j], z[j])
        r = (1.34 + size[j] ** 3 * 11) * scale
        a = gate(float(flight[j]), 0.0, 0.06, 1.36, 2.32)
        # Keep the eyes clear of large, opaque globules.
        occlusion = (
            gate(float(x[j]), 423, 483, 800, 865)
            * gate(float(y[j]), 202, 261, 485, 552)
            * smooth(45, 100, float(z[j]))
        )
        a *= 1.0 - 0.87 * occlusion
        r *= 1.0 - 0.48 * occlusion
        if a < 0.003:
            continue
        tint = V(10, 14, 29) + hue(color[j] + c.hit * 0.19) * 262
        if streak[j] < 0.64:
            fx.glass(p, r, tint, a, aspect=1.0 + 0.23 * cos(3 * float(flight[j])))
        else:
            fx.light(p, r * 0.44, tint, a * 1.54, 4.83 if j % 5 == 0 else 0.0, age + j)
        if size[j] > 0.90:
            fx.light(p + V(-r / 3, -r / 2, r), r * 0.37, V(186, 231, 255), a, 5.0, j + age * 2.2)


def soap(c, fx):
    # Buoyant soap films are much slower than the droplets. Two drift close
    # enough to magnify the little lights reflected in their curved surfaces.
    if not (9.7 < c.t < 14.91):
        return
    for j in range(53):
        life = 2.11 + 1.08 * (0.5 + 0.5 * sin(42 * j))
        age = c.t - 9.74 - 0.031 * j
        u = age / life
        if not 0 < u < 1:
            continue
        s = 1 if j % 2 == 0 else -1
        side = 130 + 380 * (0.5 + 0.5 * sin(j * 29.6))
        x = 626 + s * (65.0 + side * (1 - (1 - u) ** 3)) + 38 * sin(9 * u + 2.7 * j)
        y = 782 - 905 * u + 21 * cos(j + 7.8 * u)
        z = 472 + 278 * sin(21.71 * j + u * 4.7)
        r = (11 + 51 * (0.5 + 0.5 * cos(29 * j)) ** 5) * smooth(0, 0.19, u)
        alpha = gate(u, 0, 0.10, 0.82, 0.984) * gate(c.t, 9.7, 10.05, 14.0, 14.9)
        shield = gate(x, 391, 524, 773, 882) * gate(y, 245, 332, 468, 573)
        alpha *= 1.0 - shield * 0.95
        if alpha < 0.004:
            continue
        tint = hue(0.23 * j - 0.15 * age) * 211
        fx.glass(V(x, y, z), r, tint, 0.79 * alpha, kind=1, phase=j * 0.95)
        fx.light(
            V(x - 0.44 * r, y - 0.62 * r, z + 0.8 * r), 0.102 * r, V(147, 225, 255), alpha, 5.4, j + 3 * u
        )


class Burst:
    def __init__(self):
        self.spray1 = np.random.default_rng(2523).random((9, 365)).astype("f")
        self.spray2 = np.random.default_rng(1220).random((9, 221)).astype("f")

    def play(self, st, c, fx):
        if c.t < HIT - 0.14 or c.t > 14.94:
            return
        for age, scale, offset, rng in (
            (c.t - HIT, 1.0, 0.3, self.spray1),
            (c.t - HIT - 1.40625, 0.73, 1.89, self.spray2),
        ):
            crown(st, c, fx, age, scale, offset)
            fountain(st, c, fx, age, scale, offset)
            spray(c, fx, rng, age, scale)
            a = bump(age, 0.068, 0.113) * scale
            if a > 0.005:
                fx.light(V(625, 734, 759), 128, V(147, 187, 242), a * 0.58, 3.8, 0.09)
                fx.light(V(625, 720, 761), 50, V(243, 214, 183), a * 0.83, 7.4, 1.3)
        soap(c, fx)
        fx.flush()
