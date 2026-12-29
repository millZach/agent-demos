"""The original spell: a spinning folded sky, glistening arcs and spiral condensation."""

import math

import cv2 as cv
import numpy as np
from cauldron import C
from cues import HIT
from elixir import HOT, MINT
from matter import luminous_stream, unit
from numba import njit
from stage import PI, TAU, V, bump, cos, gate, hue, sin, smooth


@njit(cache=True, fastmath=True)
def _vault(img, t, charge, trip, impact):
    # Map a ray into a 14-fold volume around the vanishing point. Each point
    # samples three different virtual depths of a turning, expanding rosette.
    h, w = img.shape[:2]
    for y in range(h):
        for x in range(w):
            u = 2.0 * (x + 0.5) / w - 1.0
            v = 2.0 * (y + 0.5) / h - 0.87
            radius = math.sqrt(u * u + v * v) + 0.0001
            a = math.atan2(v, u)
            original = math.sqrt(u * u + (v - 0.39) ** 2)
            # The wave leaves the cauldron before reaching the rafters.
            crest = (t - HIT) * 3.15
            opening = min(1.0, max(0.0, (crest - original + 0.07) * 3.1))
            ray = math.exp(-(((original - crest) * 13) ** 2)) * impact * 0.67
            energy = 0.28 * charge + trip * opening
            if energy < 0.002 and ray < 0.002:
                continue
            pulse = 0.97 + 0.07 * math.cos(t * TAU * 1.6)
            glowR = 0.0
            glowG = 0.0
            glowB = 0.0
            for layer in range(3):
                z = 0.205 * layer
                aa = (
                    a
                    + 0.068 * math.sin(6 * radius - t * 2.2 + z)
                    + 0.16 * math.sin(0.84 * t + z)
                    + 0.101 * layer * t
                )
                logr = math.log(radius + 0.13) - 0.34 * (t - HIT) + z
                spoke = 0.5 + 0.5 * math.cos(14 * aa + layer * 0.61)
                fract = (
                    logr * 4.56
                    + 0.46 * math.sin(aa * 7.0 + 2.2 * logr)
                    + 0.18 * math.sin(aa * 21.0 - 2.88 * logr)
                )
                f = fract - math.floor(fract)
                petal = 0.5 + 0.5 * math.cos(TAU * f)
                line = abs(petal - (spoke * 0.82 + 0.08))
                field = math.exp(-line * line * 562.0) * 0.61 + math.exp(-line * line * 58.0) * 0.36
                mid = (spoke * petal) ** 5
                wire = math.exp(-(((line - 0.14) * 61) ** 2)) * 0.37
                l = (field * (0.38 + 0.56 * spoke) + 0.46 * mid + wire + 0.105 * petal) / (
                    (layer + 1) ** 0.65
                )
                k = (
                    logr * 0.51 + 0.121 * layer + 0.155 * math.cos(aa * 7.0) + 0.43 * t + 0.13 * spoke
                ) * TAU
                glowR += l * (0.5 + 0.5 * math.cos(k)) ** 1.47
                glowG += l * (0.5 + 0.5 * math.cos(k - 2.0944)) ** 1.47
                glowB += l * (0.5 + 0.5 * math.cos(k + 2.0944)) ** 1.47
            ring = math.exp(-(((radius - 0.53 - 0.22 * math.sin(6 * a - 0.3 * t)) / 0.026) ** 2))
            img[y, x, 0] = energy * pulse * (glowR * 153 + 19 + 28 * ring) + ray * 125
            img[y, x, 1] = energy * pulse * (glowG * 126 + 6 + 9 * ring) + ray * 172
            img[y, x, 2] = energy * pulse * (glowB * 175 + 42 + 34 * ring) + ray * 193


def backdrop(st, c):
    if (c.charge + c.trip + c.impact) < 0.001:
        return
    n = min(720, max(480, st.n // 2))
    img = np.zeros((n, n, 3), "f")
    _vault(img, c.t, c.charge, c.trip, c.impact)
    # Dissolve real shelf lights into the apparition but keep their connection
    # to the room. The wizard and workbench are rendered in front of this light.
    st.frame *= 1.0 - 0.82 * c.trip - 0.38 * c.charge
    st.frame += cv.resize(img, (st.n, st.n), interpolation=cv.INTER_CUBIC)


def beam(st, c, hero, fx):
    t = c.t
    o = hero.orbpoint
    fx.light(o + V(0, 0, 70), 84, V(157, 184, 255), 0.18 + 0.065 * c.pulse + 0.31 * c.casting)
    fx.light(o + V(0, 0, 70), 39, V(162, 217, 255), 0.21 + 0.30 * c.casting, 4.7, c.loop)
    fx.light(o + V(0, 0, 98), 21, V(164, 211, 255), 0.09 + 0.35 * c.flash, 8.3, c.loop + 0.82)
    arc = gate(t, 5.97, 6.83, 8.45, 9.06)
    for j in range(33):
        u = (j * 0.61737 + c.loop * (2 + j % 3) / TAU) % 1
        v = j * 5.2 + u * 2.7 + c.loop
        r = 76 + 55 * u + sin(v * 7.0) * 14
        pos = o + V(r * cos(v), r * sin(v) * 0.89 - 29 * u, r * sin(2 * v + u))
        fx.light(
            pos,
            1.23 + 1.54 * (j % 5 == 0),
            MINT if j % 3 else HOT,
            (sin(PI * u) ** 2) * (0.52 + arc),
            3.9 if j % 8 == 2 else 0.0,
            v,
        )
    if not 6.02 < t < 9.24:
        return
    # An anticipatory spark travels around the wooden crook before the cast.
    fx.light(o + V(0, 0, 75), 55, V(118, 173, 255), 1.25 * bump(t, 6.85, 0.245), 4.23, -0.9 * t)
    first = smooth(8.33, 9.17, t)
    last = smooth(6.49, 7.5, t)
    if last - first < 0.012:
        return
    u = np.linspace(first, last, 170, dtype="f")
    dst = V(560, 749, 429)
    ctrl = V(168, 595, 286)
    ctrl2 = V(464, 508, 486)
    p = u[:, None]
    center = (1 - p) ** 3 * o + 3 * (1 - p) ** 2 * p * ctrl + 3 * (1 - p) * p * p * ctrl2 + p**3 * dst
    center[:, 0] += np.sin(u * 14.0 - 5.0 * t) * 18 * np.sin(PI * u)
    center[:, 1] += np.sin(u * 9.3 - 6.0 * t) * 29 * np.sin(PI * u)
    perp = unit(np.cross(np.gradient(center, axis=0), V(0, 0, 1)))
    fade = np.clip(np.sin(PI * np.linspace(0, 1, len(u), dtype="f")), 0, 1) ** 0.65
    width = fade * (18 + 12 * np.sin(PI * u)) * (0.89 + 0.19 * cos(2 * c.bar))
    for j in range(3):
        a = 17 * u - 9.31 * t + j * TAU / 3.0
        curve = center + (perp * np.cos(a[:, None]) + V(0, 0, 1) * np.sin(a[:, None])) * width[:, None]
        tint = V(26, 124, 255) if j == 0 else [MINT, V(255, 72, 244)][j - 1]
        luminous_stream(
            st,
            curve,
            (3.25 + 0.65 * j) * fade * (1.0 + 0.15 * np.cos(48 * u - 16 * t)),
            tint,
            0.91,
            0.75,
            t + j,
        )
        for k in range(27):
            v = (k * 0.813 + t * 1.77 + j * 0.13) % 1.0
            q = curve[round((len(u) - 1) * v)] + V(1, 1, 6)
            fx.light(q, (1.2 + k % 4 * 0.93) * sin(PI * v), tint, 1.2, 5.2 if k % 8 == 0 else 0.0, t)
    for j in range(18):
        v = (j * 0.4192 + t * 1.11) % 1.0
        q = center[round((len(u) - 1) * v)]
        fx.light(q, 21, V(76, 103, 238), 0.12 * sin(PI * v))
    fx.light(center[-1], 29, V(181, 202, 252), 0.74 + 1.9 * bump(t, 7.50, 0.119), 5.1, c.bar * 0.25)


def condensate(st, c, fx):
    """A pearl of liquid lifts from the whirlpool, then falls into its own crown."""
    t = c.t
    if not 6.35 < t < 9.63:
        return
    alive = gate(t, 6.35, 7.65, 9.36, 9.61)
    lift = gate(t, 6.99, 8.57, 9.014, 9.346)
    radius = (8.5 + 48.5 * lift + 7.15 * c.pulse) * alive
    center = C + V(18 * sin(c.bar) * lift, -24 * alive - 179 * lift, 59 + 8 * cos(2 * c.bar))
    u = np.linspace(0.0, 1.0, 130, dtype="f")
    for j in range(3):
        a = j * TAU / 3 - 9.4 * t + TAU * u * (0.62 + 0.63 * lift) + 0.13 * np.sin(u * 13.0 + 9 * t)
        r = (135 + 19 * np.sin(3 * a)) * (1 - u) ** 0.67 + np.sin(u * PI) * 26
        q = C + (center - C) * u[:, None]
        q[:, 0] += r * np.cos(a)
        q[:, 1] += r * np.sin(a) * 0.248 - 33 * np.sin(PI * u) + 30.0 * np.exp(-19 * u)
        q[:, 2] += r * np.sin(a)
        width = (
            (0.4 + 0.6 * np.clip(u * 6.3, 0, 1))
            * alive
            * (1 + lift)
            * (0.65 + 0.42 * np.sin(9 * u - 7.1 * t) ** 2)
            * (0.64 + 8.8 * (1.0 - u) ** 1.1)
        )
        dye = hue(0.52 + 0.26 * np.sin(3.0 * u + t) + 0.15 * j) * 263 + V(8, 16, 15)
        luminous_stream(st, q, width, dye, 0.9, 0.89, t)
        for k in range(20):
            v = (k * 0.618 + 1.12 * t) % 1
            at = q[round(v * 129)] + V(15 * cos(k * 23.0 + t), -14 * sin(t * 5 + k * 1.7), 7)
            fx.glass(at, (1.35 + k % 6) * alive * sin(PI * v) ** 0.65, dye[round(v * 129)], 0.91)
    fx.glass(center, radius, V(109, 224, 255), 0.965, kind=1, phase=4.0)
    # A miniature five-arm galaxy is suspended inside the ball.
    for j in range(5):
        u = np.linspace(0, 1, 56, dtype="f")
        theta = u * 5 + 3 * t + j * TAU / 5
        r = (0.04 + u * 0.906) * radius
        strand = center + np.stack(
            (
                r * np.cos(theta),
                r * np.sin(theta),
                np.sqrt(np.maximum(0.0, radius * radius - r * r)) + 0.04,
            ),
            axis=-1,
        )
        width = (2.9 + 0.8 * sin(c.bar)) * np.clip(np.sin(u * PI), 0, 1) ** 0.6
        tint = hue(0.15 * t + 0.2 * j + u * 0.27) * 230
        luminous_stream(st, strand, width, tint, 0.86 * alive, 0.64, t)
    fx.light(center + V(0, 0, radius + 0.5), radius * 0.85, V(104, 79, 223), 0.86 * alive)
    fx.light(center + V(0, 0, radius + 1), radius * 0.21, V(225, 231, 255), 2.13 * alive, 5, t * 1.75)
    for j in range(84):
        f = (j * 0.618034 + t * 0.79) % 1.0
        a = j * 2.4 - 3.7 * t + f * 1.4
        r = 48 + (1.0 - f) ** 1.8 * 342
        at = center + V(cos(a) * r, sin(a) * r * 0.68 + 33 * f, 22 * cos(a * t * 0.7) + 31)
        fx.light(
            at,
            1.2 + 1.1 * (j % 3),
            V(194, 215, 255),
            sin(f * PI) * alive,
            4.67 if j % 5 == 0 else 0.0,
            t * 0.8,
        )
    fx.flush()
