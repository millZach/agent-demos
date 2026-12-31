"""The Moonbloom portrait projected onto the dancer's articulated relief.

Distances are in units of the approved 1672-line study. The silhouette is traced
once. The projection is evaluated in model space before the spine rotates.
"""

from __future__ import annotations

import cv2 as cv
import numpy as np

from light import points
from orbit import active
from pose import ease, spine_weights
from shoulder import Axilla
from stage import TAU, Relief, V, cos, mask, path, radial, sin, texture

# Cutouts are in the study plane. Secondary locks and the hanging ornaments
# get a separate pass so their ends can trail the skull.
OUTLINE = """
M 284 167 C 298 137 306 101 341 89 Q 358 76 386 76
C 395 72 402 66 415 65 C 430 58 449 69 476 93
L 487 93 L 494 109 L 503 109 L 512 124 L 513 129
Q 536 131 546 139 L 540 154
C 556 159 583 181 595 207 Q 617 222 624 250
Q 632 262 638 273 Q 619 264 601 255 Q 625 281 644 296
Q 627 296 609 290 Q 625 310 621 330 L 606 315
C 605 339 602 352 586 356 L 578 371 C 575 403 572 465 582 493
Q 593 518 620 526 Q 665 539 685 544
C 719 552 729 579 722 617 Q 721 628 718 640
C 781 711 749 774 691 804 Q 672 836 641 889
C 603 951 618 969 638 1041 L 649 1040 L 646 1065
Q 657 1078 656 1100 Q 663 1123 655 1151
C 677 1282 606 1454 515 1676 L 302 1676 L 299 1619
C 240 1511 137 1342 170 1227
Q 153 1201 178 1175 C 166 1141 165 1118 199 1109
Q 221 1071 244 1019 Q 261 986 312 947
Q 355 916 380 879 L 389 855 Q 387 815 359 757
L 359 743 Q 337 699 332 650 C 329 618 336 595 334 570
C 332 543 295 522 316 477 Q 340 437 389 454 Q 420 471 447 476
Q 469 478 473 461 Q 475 421 460 391 Q 431 397 414 370
C 386 356 367 375 353 396 Q 339 421 294 450
Q 324 413 321 349 Q 289 397 243 429 C 293 363 301 306 303 251
Q 288 294 251 342 Q 275 278 273 220 Q 279 179 284 167 Z
"""
STRANDS = [
    "M 291 156 C 322 88 352 80 400 75 Q 365 55 337 98 C 353 59 393 31 434 70 Q 385 35 351 80 Q 318 98 291 156 Z",
    "M 310 123 C 261 171 287 201 226 292 C 282 243 249 296 239 357 Q 220 308 264 221 Q 265 199 310 123 Z",
    "M 304 143 C 244 174 250 241 226 314 Q 256 249 263 205 Q 269 167 304 143 Z",
    "M 391 373 Q 424 384 441 379 L 460 391 L 473 443 C 458 400 406 433 391 373 Z",
    "M 379 320 Q 359 376 370 404 Q 376 423 400 423 Q 368 431 363 402 Q 354 372 379 320 Z",
    "M 398 336 Q 384 454 451 466 Q 412 465 398 428 Q 389 396 398 336 Z",
    "M 424 359 C 405 448 478 421 478 466 C 472 429 400 447 414 351 Z",
    "M 301 303 Q 317 383 257 455 Q 283 441 300 395 Q 317 357 312 311 Z",
]
LOCKS = [
    "M 585 292 Q 637 325 650 431 Q 657 492 610 524 C 645 479 635 412 612 363 Q 610 342 585 325 Z",
    "M 609 323 Q 662 434 598 480 Q 646 430 605 332 Z",
    "M 613 301 C 675 305 680 377 643 364 C 670 372 667 327 627 312 Z",
    "M 588 262 Q 616 291 642 294 Q 681 303 672 342 Q 677 305 634 301 Q 605 294 588 262 Z",
    "M 557 179 C 634 255 636 195 625 199 Q 646 229 593 217 Z",
    "M 569 201 Q 654 254 644 288 Q 637 257 602 241 Z",
    "M 551 178 Q 646 229 647 287 Q 637 229 551 178 Z",
    "M 615 358 C 648 427 574 443 557 469 C 573 438 639 435 615 358 Z",
    "M 627 365 C 694 476 577 453 605 519 C 575 460 686 471 627 365 Z",
]
FILAMENTS = [
    "M 410 65 Q 376 31 340 90 Q 375 34 410 65 Z",
    "M 352 98 C 262 154 299 189 237 277 C 303 201 266 154 352 98 Z",
    "M 406 403 Q 408 426 454 440 Q 403 433 406 403 Z",
]


def sculpt(x, y):
    # Continuous cross-sections for hair, brow, jaw, throat, bodice, hips and legs.
    keys = np.array(
        [
            (60, 416, 40, 25, 40),
            (113, 416, 91, 17, 65),
            (178, 437, 151, 35, 79),
            (246, 469, 161, 43, 106),
            (313, 484, 133, 44, 116),
            (375, 501, 92, 42, 89),
            (410, 522, 68, 44, 52),
            (443, 524, 56, 18, 48),
            (488, 508, 99, 11, 56),
            (525, 497, 143, 7, 67),
            (596, 519, 181, 10, 73),
            (695, 536, 208, 9, 85),
            (753, 538, 192, 14, 99),
            (814, 531, 157, 8, 94),
            (859, 519, 136, 5, 83),
            (929, 484, 137, 10, 83),
            (1014, 432, 198, 2, 124),
            (1080, 417, 234, 8, 125),
            (1179, 408, 249, 12, 127),
            (1320, 409, 236, 0, 112),
            (1672, 405, 120, 4, 101),
        ],
        "f",
    )
    mid, wide, base, h = [
        np.interp(y, keys[:, 0], keys[:, i]).astype("f") for i in range(1, 5)
    ]
    major = base + h * np.sqrt(np.clip(1 - ((x - mid) / wide) ** 2, 0, 1))
    z = major + 29 * radial(x, y, 504, 314, 16, 23) + 9 * radial(x, y, 514, 345, 36, 13)
    z += 88 * radial(x, y, 520, 665, 82, 98) + 74 * radial(x, y, 656, 675, 83, 88)
    z += 28 * radial(x, y, 409, 1103, 242, 62)
    split = np.interp(y, [1140, 1300, 1465, 1672], [366, 419, 453, 493])
    a = np.interp(y, [1140, 1350, 1672], [179, 166, 299])
    b = np.interp(y, [1140, 1350, 1672], [656, 632, 517])
    left = np.exp(
        -(((x - 0.5 * (a + split)) / np.maximum(70, (split - a) * 0.47)) ** 2)
    )
    right = np.exp(
        -(((x - 0.5 * (b + split)) / np.maximum(61, (b - split) * 0.52)) ** 2)
    )
    leg = 20 + 117 * left + 81 * right
    z += ease(1130, 1325, y) * (leg - z)
    return z.astype("f")


class Eyelid:
    """A moving lid covers a separately sampled iris. The lashes ride the moving lid."""

    def __init__(self, layer, left):
        l, t, w, h = (407, 278, 74, 41) if left else (509, 248, 72, 42)
        self.patch = layer.field(l, t, w, h)
        self.open = self.patch.copy()
        self.left = left
        y, x = np.indices(self.patch.shape[:2], dtype="f")
        self.grid = x, y
        k = layer.k
        xx = l + (x + 0.5) / k - 0.5
        yy = t + (y + 0.5) / k - 0.5
        # u runs from outer to inner corner on both lids.
        u = (xx - 422.5) / 54 if left else (568.8 - xx) / 51.8
        q = np.clip(u, 0, 1)
        span = 4 * q * (1 - q)
        base = (306.7 - 14.6 * u) if left else (264.0 + 16.2 * u)
        self.top = base - (10.15 if left else 10.7) * span
        self.bottom = base + (9.36 if left else 8.42) * span
        self.fold = base - (13 if left else 14) * span - 2
        self.u, self.y, self.span = u, yy, span
        self.sclera = (
            ease(-0.017, 0.17, u)
            * ease(1.02, 0.81, u)
            * ease(self.top, self.top + 2.2, yy)
            * ease(self.bottom, self.bottom - 2.1, yy)
        )
        self.skin = (
            V(244, 180, 159)
            + (q - 0.44)[..., None] * V(4, 8, 8)
            + ((yy - self.top) * 0.50)[..., None] * V(0.28, 0.95, 0.92)
        )
        self.skin -= ((1 - q) ** 2)[..., None] * V(12, 21, 24)
        self.x = xx
        self.k = k
        self.iris = (451.5, 297.6) if left else (542.8, 270.3)

    def draw(self, c, ray):
        amount = c.closed
        x, y = self.grid
        u = self.u
        offset = 0.85 * c.look + 0.68 * sin(2 * c.phase - 0.47)
        eye = cv.remap(
            self.open,
            x - self.k * self.sclera * offset,
            y + self.k * self.sclera * (0.64 * c.tuck - 0.39 * c.breathe),
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_REPLICATE,
        )
        # A moving reflection in the iris follows the illuminated hands.
        ix, iy = self.iris
        dx = self.x - ix - offset
        dy = self.y - iy + 0.64 * c.tuck - 0.39 * c.breathe
        r2 = dx * dx + dy * dy
        gleam = 0.34 + 0.66 * c.spell
        arc = np.exp(-(((r2 - 31) / 18) ** 2)) * ease(-0.86, 4.3, dy)
        # The reflection travels across the cornea with the actual pearl.
        # Keep the pupils on the viewer while the reflected light moves.
        sx, sy = 1.53 + 3.21 * ray[0], -2.61 + 3.15 * ray[1]
        pin = np.exp(-((dx - sx) ** 2 + (dy - sy) ** 2) * 0.49)
        arc *= 1 + 0.4 * c.spell
        bounce = np.exp(-r2 / 38)
        add = (
            arc[..., None] * V(48, 30, 88)
            + pin[..., None] * V(135, 108, 150)
            + bounce[..., None] * V(26, 3, 32)
        ) * self.sclera[..., None]
        eye = np.clip(eye.astype("f") + add * gleam, 0, 255).astype("uint8")
        if amount < 0.003:
            self.patch[:] = eye
            return
        yy = self.y
        v = self.top + (self.bottom - self.top + 1.08) * amount
        top = self.top - 4.8 - 3.15 * (1 - u)
        edge = ease(-0.12, 0.039, u) * ease(1.05, 0.941, u)
        cover = edge * ease(top - 2, top + 1.9, yy) * ease(v + 1.7, v - 0.31, yy)
        cover *= ease(0.003, 0.26, amount)
        shade = np.exp(-(((yy - v + 2.7) / 3.06) ** 2)) * 0.76 + 0.26 * np.exp(
            -(((yy - v + 5.6) / 6.15) ** 2)
        )
        pigment = self.skin - shade[..., None] * V(29, 60, 60)
        pigment += np.exp(-(((yy - v + 6.1) / 1.21) ** 2))[..., None] * V(13, 15, 11)
        # Move the main ink stroke and tapered outer lash points over the lid.
        width = (0.59 + 1.82 * (1 - np.clip(u, 0, 1)) + 0.93 * self.span) * (
            1 - 0.34 * amount
        )
        stroke = np.exp(-np.minimum(15, np.abs((yy - v + 0.26) / width) ** 3))
        stroke *= ease(-0.22, 0.042, u) * ease(1.04, 0.89, u)
        for loc, slope, reach in [
            (0.087, -0.50, 6.2),
            (0.185, -0.65, 6.6),
            (0.279, -0.56, 6.0),
        ]:
            k = (loc - u) * 52
            t = yy - v - k * slope * (1 - 1.6 * amount)
            stroke = np.maximum(
                stroke, ease(-2.0, 0.5, k) * ease(reach, 0, k) * np.exp(-t * t / 2)
            )
        fresh = eye.astype("f") + cover[..., None] * (pigment - eye)
        fresh += stroke[..., None] * ease(0.002, 0.23, amount) * (V(55, 21, 39) - fresh)
        self.patch[:] = np.clip(fresh, 0, 255).astype("uint8")


class Figure:
    def __init__(self, painting):
        im = texture(painting / "portrait.png", 3344)
        alpha = mask(len(im), [OUTLINE] + STRANDS + FILAMENTS, feather=0.55)
        self.body = body = Relief(im, sculpt, alpha, step=6.0)
        self.axilla = Axilla(body)
        self.locks = Relief(im, 145, mask(len(im), LOCKS, 0.5), step=4.0)
        self.eyes = [Eyelid(body, True), Eyelid(body, False)]
        x, y, z = body.rest.T
        # The lower legs continue below the original frame on the pullback.
        below = ease(1402, 1849, y)
        y += 626 * below * below
        self.weights = spine_weights(body.rest)
        # The far shoulder is behind the outside seam of the wrap. Bind the
        # occluding seam to the SAME surface as the neckline, including breath.
        seam = path(
            "M 562 459 L 649 523 C 655 561 685 613 724 640 L 788 664 L 787 862 L 539 852 Z"
        )
        texcoord = (seam + 0.5) * body.k - np.asarray(body.off, "f") - 0.5
        uv = texcoord / body.uv[-1] * V(body.cols - 1, body.rows - 1)
        self.seam = np.clip(uv, 0, V(body.cols - 1.001, body.rows - 1.001)).astype("f")
        self.dy = radial(x, y, 541, 661, 163, 161)
        self.fabric = ease(830, 977, y) * ease(1240, 1149, y)
        self.flounce = ease(937, 1105, y) * ease(1219, 1169, y) * ease(626, 347, x)
        self.gloss = ease(455, 478, y) * ease(1297, 1160, y)
        self.bodice = radial(x, y, 535, 772, 168, 147)
        self.hair = ease(474, 400, y) * (1 - radial(x, y, 497, 303, 114, 142))
        self.side = ease(395, 140, x)
        self.outer = 1 - ease(0, 66, z)
        self.sway = radial(x, y, 410, 415, 54, 82)
        # Local smile and brow shapes are attached to the sculpt, under the
        # eyes and above the jaw. Their weights do not move with the camera.
        self.smile_l = radial(x, y, 489, 355, 15, 12)
        self.smile_r = radial(x, y, 541, 340, 13.5, 11)
        self.lower_lip = radial(x, y, 517, 354, 18, 7)
        self.brow_l = radial(x, y, 449, 265, 28, 9)
        self.brow_r = radial(x, y, 534, 242, 25, 9)
        self.cheeks = radial(x, y, 461, 328, 27, 21) + radial(x, y, 556, 301, 22, 18)
        self.gem = V(575, 579, 129)
        self.butterfly = V(609, 1074, 115)

    def draw(self, st, pose, focus=None):
        c = pose.c
        a = c.phase
        s = self.body
        ray = V(0, 0, 0)
        current = float(active(c.b)) if focus is not None else 0.0
        if current:
            delta = focus - pose.head(V(497, 286, 130))
            ray = current * delta / max(1.0, np.linalg.norm(delta))
        for lid in self.eyes:
            lid.draw(c, ray)
        x, y, _z = s.rest.T
        p = pose.deform(s.rest, self.weights)
        flutter = np.sin(0.019 * x + 6 * a - 0.014 * y) + 0.48 * np.sin(
            0.04 * x - 10 * a + 0.006 * y
        )
        lifting = self.flounce * (0.43 + 0.93 * c.wave)
        lag = cos(4 * a - 0.34)
        p[:, 0] += self.fabric * (5.4 * lag + 3.25 * flutter) + lifting * 3.6 * flutter
        p[:, 1] += lifting * 9.8 * flutter + self.fabric * (
            2.5 * np.sin(0.012 * x - 8 * a)
        )
        p[:, 2] += self.fabric * 6.2 * flutter + lifting * 16 * flutter
        p[:, 1] -= self.dy * (3.23 * c.breathe + 2.41 * c.rise)
        p[:, 2] += self.dy * 4.9 * c.breathe
        # A private smile grows through the second phrase. Release gently
        # during the closed-eye gather, then lift the far brow on the reveal.
        smile = 0.5 - 0.5 * cos(2 * a)
        lower = 0.73 * c.tuck + 0.33 * (1 - cos(4 * a))
        p[:, 0] += (0.86 * self.smile_r - 1.28 * self.smile_l) * smile
        p[:, 1] -= (
            2.3 * self.smile_l + 1.85 * self.smile_r + 0.64 * self.cheeks
        ) * smile
        p[:, 1] += self.lower_lip * (1.32 * lower - 0.44 * smile)
        p[:, 2] += self.lower_lip * (0.82 * lower + 0.74 * smile) + self.cheeks * (
            1.27 * smile
        )
        p[:, 1] += self.brow_l * (1.14 * c.closed - 0.64 * smile - 1.21 * c.wave)
        p[:, 1] += self.brow_r * (0.88 * c.closed - 2.13 * c.wave - 1.55 * smile)
        # Reflections follow the sheen of the moving wrap and hair.
        glint = (
            0.5 + 0.5 * np.sin(0.013 * x + 0.011 * y - 4 * a + 0.18 * flutter)
        ) ** 6
        hair_high = (0.5 + 0.5 * np.cos(0.016 * x + 0.031 * y + 2 * a)) ** 7 * self.hair
        spec = glint * (0.49 * self.bodice + 0.66 * self.fabric)
        lit = (
            1.0
            + 0.089 * c.flash
            + 0.019 * c.dawn
            - 0.074 * c.tuck
            + 0.011 * c.breathe
            - 0.053 * c.spell
        )
        s.shade[:, :3] = lit * V(1.0, 0.993, 0.998) + spec[:, None] * V(
            0.068, 0.056, 0.116
        )
        s.shade[:, 3:] = (
            hair_high[:, None] * V(13, 14, 22)
            + spec[:, None] * V(5, 3, 14)
            + (self.outer * (c.open * 0.74 + 0.15 * c.beat))[:, None] * V(18, 10, 7)
            + (self.side * self.hair * c.flare)[:, None] * V(26, 16, 9)
        )
        if current:
            # The moving pearl casts a small pool of color on the relief.
            # Distance is measured in model space, so the highlight stays
            # registered when the camera pulls back for the wingbeat.
            dx, dy, dz = (focus - p).T
            spread = (dx * dx + dy * dy + 0.18 * dz * dz) / (185.0**2)
            pool = 1 / (1 + spread) ** 2
            receive = ease(-45, 118, dz) * (
                0.71 + 0.69 * self.bodice + 0.49 * self.hair
            )
            falloff = pool * receive * current * (0.79 + 0.14 * c.beat + 0.48 * c.tuck)
            bias = 0.5 + 0.5 * sin(TAU * c.b / 8 - 0.39)
            radiance = V(29 + 24 * bias, 5 + 6 * bias, 72 - 13 * bias)
            s.shade[:, 3:] += falloff[:, None] * radiance
        self.axilla.pose(s, p, pose)
        st.paint(s, p)
        uv = self.seam[:, None, :]
        geom = p.reshape(s.rows, s.cols, 3)
        edge = cv.remap(geom, uv, None, cv.INTER_LINEAR).reshape(-1, 3)
        st.wrap = st.project(edge)[:, :2]
        layer = self.locks
        v = layer.rest
        u = ease(280, 530, v[:, 1])
        q = pose.head(v)
        q[:, 0] += u * (
            11 * sin(4 * a - 0.53) + 8 * np.sin(4 * a - 5 * u) + 16 * c.wave
        )
        q[:, 1] += 6.1 * u * sin(4 * a + 0.51)
        q[:, 2] -= 22 * u
        layer.shade[:, :3] = lit * V(1, 0.984, 1.015)
        st.paint(layer, q)
        # The gold work has tiny sharp highlights in addition to the broad silk lamp.
        jew = pose.chest(self.gem)
        hair = pose.head(V(439, 137, 127))
        sash = pose.waist(self.butterfly)
        pos = np.stack(
            (jew + V(-2, -8, 28), hair + V(-12, -6, 40), sash + V(-7, 5, 28))
        )
        amps = (0.5 + 0.5 * np.sin(V(0.91, 1.79, 4.46) + 6 * a)) ** 8
        points(st, pos, amps[:, None] * V(209, 160, 124), [3.2, 3.8, 3.7], 1)
