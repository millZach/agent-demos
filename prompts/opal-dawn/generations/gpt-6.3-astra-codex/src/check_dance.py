"""Targeted rig checks on the actual key times, plus interpolated camera poses."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from anatomy import Armature, chain_frames
from cues import Cue
from gestures import Hand
from hands import polish_point
from kinematics import LIMITS, LOWER, UPPER
from pose import Pose
from stage import Stage, V


def marker_cloud(h):
    """Conservative collision probes on bones, palm and fingertips."""

    def segment(p, q, alpha):
        u = np.array(alpha, dtype="f")[:, None]
        return p + u * (q - p)

    u = segment(h.shoulder, h.elbow, np.linspace(0.10, 1, 16))
    f = segment(h.elbow, h.wrist, np.linspace(0.055, 1, 18))
    nails = polish_point(h)
    palm = (
        h.wrist
        + np.array(
            [[0, 25, 0], [15, 48, 3], [-13, 47, 0], [14, 70, 4], [-15, 73, -4]], "f"
        )
        @ np.stack((h.axis, h.direction, h.back))
        * h.scale
    )
    fingers = h.pins
    between = (fingers[:, 1:] + fingers[:, :-1]) * 0.5
    a = np.concatenate(
        [u, f, palm, fingers.reshape(-1, 3), between.reshape(-1, 3), nails], axis=0
    )
    radius = np.r_[
        np.linspace(49, 32, len(u)),
        np.linspace(33, 20, len(f)),
        np.array([23, 20, 19, 19, 18]) * h.scale,
        np.tile([11, 9.8, 8.9, 8.1], 5) * h.scale,
        np.tile([10, 9, 8], 5) * h.scale,
        np.full(5, 6.85 * h.scale),
    ]
    return a, radius


def finger_gap(h):
    """Segment samples distal to the webbing, evaluated in world space."""
    t = np.linspace(0, 1, 5, endpoint=False, dtype="f")
    inner = (
        h.pins[:, :3, None]
        + np.diff(h.pins, axis=1)[:, :, None] * t[None, None, :, None]
    )
    pos = np.concatenate(
        [inner.reshape(5, 15, 3), h.pins[:, 3:4], polish_point(h)[:, None]], axis=1
    )[:, 4:]
    radii = (np.r_[np.linspace(9.8, 8.8, 6), np.linspace(8.8, 7.5, 6), 6.33]) * h.scale
    m = np.array([1.21, 1, 1, 0.96, 0.88])
    gaps = []
    for i in range(4):
        q = (
            cdist(pos[i], pos[i + 1])
            - m[i] * radii[:, None]
            - m[i + 1] * radii[None, :]
        )
        gaps.append(q.min())
    return min(gaps)


def measure(path, samples=900, details=False):
    rig = Armature(path)
    trails = []
    bones = []
    angles = []
    bounds = []
    clearances = []
    lens = []
    times = []
    center = []
    finger_clearance = []
    for k in range(samples + 1):
        c = Cue(15 * k / samples)
        p = Pose(c)
        pair = [Hand(p.shoulder(side), c, side) for side in [-1, 1]]
        xyz = []
        dist = []
        hands = []
        rad = []
        wr = []
        st = Stage(16, c.zoom, c.pan, (0, 0, c.roll))
        for h in pair:
            chain_frames(h, rig.rest)
            v, r = marker_cloud(h)
            finger_clearance.append(finger_gap(h))
            hands.append(v)
            rad.append(r)
            q = np.stack([h.shoulder, h.elbow, h.wrist, *polish_point(h)])
            xyz.append(q)
            dist.append(
                [
                    np.linalg.norm(h.elbow - h.shoulder),
                    np.linalg.norm(h.elbow - h.wrist),
                ]
            )
            wr.append(h.controls)
        a, b = hands
        d = cdist(a, b) - rad[0][:, None] - rad[1][None, :]
        i, j = np.unravel_index(np.argmin(d), d.shape)
        clearances.append((np.min(d), i, j))
        pts = np.array(xyz)
        screen = (st.project(pts[:, 3:]) + V(0.5, 0.5, 0))[:, :, :2] * 1672 / 16
        over = np.minimum(screen, [940.5, 1672] - screen)
        bounds.append(over.min(axis=1))
        trails.append(pts)
        bones.append(dist)
        angles.append(wr)
        heights = np.linalg.norm(pts[:, 1, :2] - pts[:, 2, :2], axis=-1)
        lens.append(heights)
        times.append(c.b)
        center.append(np.linalg.norm(pts[0, 2] - pts[1, 2]))
    pts = np.asarray(trails)
    lengths = np.asarray(bones)
    angles = np.asarray(angles)
    margin = np.asarray(bounds)
    clear = np.array(clearances)
    px = np.linalg.norm(np.diff(pts, axis=0), axis=-1)
    speed = np.degrees(abs(np.diff(angles, axis=0))) * samples / 15.0
    delta = abs(lengths - [UPPER, LOWER]).max()
    assert delta < 0.001 and np.isfinite(pts).all()
    assert np.array_equal(pts[0], pts[-1])
    assert (angles >= LIMITS[:, 0] - 1e-6).all() and (
        angles <= LIMITS[:, 1] + 1e-6
    ).all()

    def intervals(bad):
        ids = np.flatnonzero(bad)
        groups = np.split(ids, np.flatnonzero(np.diff(ids) > 1) + 1)
        return [
            (round(times[r[0]], 3), round(times[r[-1]], 3)) for r in groups if len(r)
        ]

    if details:
        for i in range(2):
            print(
                "side",
                i,
                "closest frame edge (beats)",
                [np.round(times[np.argmin(margin[:, i, a])], 3) for a in range(2)],
            )
            print("short forearm", intervals(np.asarray(lens)[:, i] < 100))
            print(
                "peak speed beats",
                [round(float(times[np.argmax(speed[:, i, a])]), 2) for a in range(4)],
            )
            print(
                "peak motion beats",
                [round(float(times[np.argmax(px[:, i, a])]), 2) for a in range(8)],
            )
        print("overlap events at beats", intervals(clear[:, 0] < 0))
        for u, v in intervals(clear[:, 0] < 0):
            indices = np.where(
                (np.array(times) >= u - 0.001) & (np.array(times) <= v + 0.001)
            )[0]
            at = indices[np.argmin(clear[indices, 0])]
            print("worst beat", round(float(times[at]), 3), clear[at].round(2))
    target_left = np.array([[136, 332], [185, 369], [202, 413], [189, 447]])
    target_right = np.array([[827, 1021], [912, 1041], [855, 1074], [824, 1054]])
    target = np.stack([target_left, target_right])
    actual = np.stack([pts[0, 0, 4:, :2], pts[0, 1, 3:7, :2]])
    assert min(finger_clearance) > 0, "Possible contact between adjacent fingers"
    assert np.min(clear[:, 0]) > 0, "Possible contact between opposite arms or hands"
    assert margin.min() > 12, "Nail arc too close to camera edge"
    assert np.min(lens) > 100, "Forearm too foreshortened"
    return {
        "intervals": samples,
        "rig_loop_max_error": float(np.max(abs(pts[-1] - pts[0]))),
        "max_bone_length_error": round(float(delta), 7),
        "min_nail_edge_margin_xy": margin.min(axis=0).round(2).tolist(),
        "starting_pose_nail_offset_in_study_units": np.linalg.norm(
            target - actual, axis=-1
        )
        .round(2)
        .tolist(),
        "minimum_arm_clearance": round(float(np.min(clear[:, 0])), 3),
        "minimum_adjacent_finger_clearance": round(float(min(finger_clearance)), 3),
        "minimum_projected_forearm_length": round(float(np.min(lens)), 3),
        "minimum_wrist_center_distance": round(float(np.min(center)), 3),
        "max_angular_speeds_deg_per_second": speed.max(axis=0).round(1).tolist(),
        "control_range_deg": [
            np.rad2deg(angles.min(axis=(0, 1))).round(2).tolist(),
            np.rad2deg(angles.max(axis=(0, 1))).round(2).tolist(),
        ],
        "peak_marker_displacements": px.max(axis=0).round(2).tolist(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--samples", type=int, default=900)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    print(json.dumps(measure(args.data, args.samples, args.details), indent=1))
