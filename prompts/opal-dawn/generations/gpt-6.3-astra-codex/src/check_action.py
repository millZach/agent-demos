"""Read back the saved Blender action, check reach, foot locks and sampled triangle contacts."""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")


def region(mesh, arm):
    src = mesh.data
    groups = [g.name for g in mesh.vertex_groups]
    tags = []
    fingers = []
    for v in src.vertices:
        owned = [g for g in v.groups if groups[g.group] in arm.data.bones]
        key = groups[max(owned, key=lambda g: g.weight).group]
        bone = key[:-3]
        fingers.append(
            FINGERS.index(bone) + 5 * int(key.endswith(".L")) if bone in FINGERS else -1
        )
        # Ignore only the shared cap where the deltoid joins the chest.
        if key.startswith("UpperArm"):
            d = (v.co - arm.data.bones[key].head_local).length
            tags.append(-1 if d < 0.065 else (1 if key.endswith(".R") else 2))
        elif key.startswith("Clavicle"):
            tags.append(-1)
        elif key.startswith(
            (
                "Hand",
                "ArmTurn",
                "Forearm",
                "Thumb",
                "Index",
                "Middle",
                "Little",
                "Ring",
                "WristHalf",
                "ElbowHalf",
            )
        ):
            tags.append(1 if key.endswith(".R") else 2)
        elif v.co.z > 0.80:
            tags.append(0)
        else:
            tags.append(-1)
    idx = np.array(tags)
    src.calc_loop_triangles()
    faces = np.empty((len(src.loop_triangles), 3), "i")
    src.loop_triangles.foreach_get("vertices", faces.ravel())
    sel = idx[faces]
    pieces = []
    for k in (0, 1, 2):
        tri = faces[(sel == k).all(axis=1)]
        lookup, indices = np.unique(tri.ravel(), return_inverse=True)
        pieces.append((lookup, indices.reshape(-1, 3).tolist()))
    # Compare only triangles owned entirely by one finger. Exclude the
    # shared triangles in the web between the metacarpals.
    digits = np.array(fingers)[faces]
    for k in range(10):
        tri = faces[(digits == k).all(axis=1)]
        assert len(tri)
        lookup, indices = np.unique(tri.ravel(), return_inverse=True)
        pieces.append((lookup, indices.reshape(-1, 3).tolist()))
    return pieces


def positions(mesh, deps):
    ev = mesh.evaluated_get(deps)
    coords = np.empty((len(ev.data.vertices), 3), dtype="f")
    ev.data.vertices.foreach_get("co", coords.ravel())
    m = np.asarray(ev.matrix_world, dtype="f")
    return coords @ m[:3, :3].T + m[:3, 3]


def box(xyz):
    return xyz.min(axis=0) - 0.00001, xyz.max(axis=0) + 0.00001


def share(a, b):
    return not np.any((a[1] < b[0]) | (a[0] > b[1]))


def possible(xyz, faces, queries):
    """Conservative broad phase. Cull a face only if all three vertices
    fall outside the same box plane for each possible collision partner.
    """
    use = np.zeros(len(faces), bool)
    a, b, c = faces.T
    for _, _, (lo, hi) in queries:
        ok = np.ones(len(faces), bool)
        for axis in range(3):
            for outside in (xyz[:, axis] < lo[axis], xyz[:, axis] > hi[axis]):
                ok &= ~(outside[a] & outside[b] & outside[c])
        use |= ok
    if not use.any():
        return None
    ids, indices = np.unique(faces[use].ravel(), return_inverse=True)
    return BVHTree.FromPolygons(
        xyz[ids].tolist(), indices.reshape(-1, 3).tolist(), all_triangles=True
    )


def trees(mesh, pieces, deps):
    coords = positions(mesh, deps)
    return [
        BVHTree.FromPolygons(coords[ids].tolist(), tri, all_triangles=True)
        for ids, tri in pieces
    ]


def orbit_test(scene, arm, deps):
    stone = bpy.data.objects["Orbit   /   guiding light"]
    lines = [bpy.data.objects[k + " trail"] for k in ("Pearl", "Iris", "Honey")]

    def sample(f):
        scene.frame_set(int(f), subframe=float(f % 1))
        ob = stone.evaluated_get(deps)
        tip = np.array(ob.matrix_world.translation)
        spline = lines[0].evaluated_get(deps).data.splines[0]
        start = np.array(spline.points[0].co)[:3]
        assert np.linalg.norm(tip - start) < 0.0001
        return ob.matrix_world.copy(), np.array(
            [
                (*tuple(q.co), q.radius)
                for o in lines
                for q in o.evaluated_get(deps).data.splines[0].points
            ]
        )

    a, start = sample(1)
    b, end = sample(901)
    assert np.allclose(a, b, atol=0.00001) and np.allclose(start, end, atol=0.00001)
    errors = []
    for beat, side in zip((2, 6, 10, 14, 22, 26, 30), "RLRLRLR"):
        pose, _ = sample(1 + beat * 900 / 32)
        rig = arm.evaluated_get(deps)
        bone = rig.pose.bones["Index3." + side]
        index = rig.matrix_world @ (
            bone.tail + bone.matrix.to_3x3().col[2].normalized() * 0.002
        )
        offset = pose.translation - index
        horizontal = np.hypot(offset.x, offset.z) * 1920 / scene.camera.data.ortho_scale
        errors.append(round(float(horizontal), 3))
    return {
        "spline_count": len(lines),
        "closure": True,
        "index_catch_errors_px": errors,
    }


def inspect(step, spacing, soft=0):
    scene = bpy.context.scene
    arm = next(ob for ob in scene.objects if ob.type == "ARMATURE")
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 900, 60)
    assert scene.cycles.device == "CPU"
    assert arm.animation_data.action is not None
    assert not bpy.data.libraries
    skin = next(
        o for o in scene.objects if o.type == "MESH" and "seamless skin" in o.name
    )
    regions = region(skin, arm)
    silk = next(
        o for o in scene.objects if o.type == "MESH" and "Draped wrap" in o.name
    )
    silk.data.calc_loop_triangles()
    triangles = np.empty((len(silk.data.loop_triangles), 3), dtype="i")
    silk.data.loop_triangles.foreach_get("vertices", triangles.ravel())
    cloth = [(np.arange(len(silk.data.vertices)), triangles.tolist())]
    frames = np.unique(np.r_[np.arange(1, 902, step), 901])
    extra = []
    for ob in scene.objects:
        if (
            soft
            and ob.type == "MESH"
            and ob.name.startswith(
                (
                    "Ponytail",
                    "Remiges",
                    "Scapulars",
                    "Leading crest",
                    "Greater coverts",
                    "Median coverts",
                    "Lesser coverts",
                    "Alula",
                )
            )
        ):
            ob.data.calc_loop_triangles()
            faces = np.empty((len(ob.data.loop_triangles), 3), dtype="i")
            ob.data.loop_triangles.foreach_get("vertices", faces.ravel())
            extra.append((ob, faces))
    peripheral = []
    tail_contacts = []
    hips = []
    feet = []
    gaze = []
    wrists = []
    tips = []
    clear = []
    hits = []
    interdigit = []
    angles = []
    wrist_limits = []
    # Y is the local longitudinal axis on each authored hand bone.
    twists = []
    energy = []
    lids = []
    lacquer = [
        n
        for m in bpy.data.materials
        if m.name.startswith("Silk fire")
        for n in m.node_tree.nodes
        if n.type == "EMISSION"
    ]
    assert len(lacquer) == 10
    eyes = [
        key
        for keys in bpy.data.shape_keys
        for key in keys.key_blocks
        if key.name.startswith("Blink.")
    ]
    actions = arm.animation_data.action
    deps = bpy.context.evaluated_depsgraph_get()
    names = FINGERS
    orbit = orbit_test(scene, arm, deps)
    for frame in frames:
        scene.frame_set(int(frame))
        evaluated = arm.evaluated_get(deps)
        b = evaluated.pose.bones
        hips.append(tuple(b["Pelvis"].head))
        feet.append([tuple(b["Foot." + s].head) for s in ("R", "L")])
        gaze.append(tuple(b["Head"].head))
        wrists.append([tuple(b["Hand." + s].head) for s in ("R", "L")])
        hand = np.array(
            [[tuple(b[name + "3." + s].tail) for name in names] for s in ("R", "L")]
        )
        tips.append(hand)
        twists.append(
            [
                np.rad2deg(b["Hand." + side].rotation_quaternion.to_swing_twist("Y")[1])
                for side in ("R", "L")
            ]
        )
        lids.append([key.value for key in eyes])
        energy.append([n.inputs["Strength"].default_value for n in lacquer])
        for side in ("R", "L"):
            q = b["Forearm." + side]
            w = b["Hand." + side]
            wrist_limits.append(np.degrees((q.tail - q.head).angle(w.tail - w.head)))
        cam = scene.camera
        scale = cam.data.ortho_scale
        relative = hand - np.array(cam.location)
        x = 0.5 * 9 / 16 - abs(relative[:, :, 0]) / scale
        y = 0.5 - abs(relative[:, :, 2]) / scale
        clear.append(np.min([x, y]) * 1920)
        angles.append([tuple(bone.rotation_quaternion) for bone in b])
        if spacing and (frame - 1) % spacing == 0:
            torso, right, left, *digits = trees(skin, regions, deps)
            (wrap,) = trees(silk, cloth, deps)
            if soft and (frame - 1) % soft == 0:
                # Test the actual deformed vertices in world space, including
                # the fine hair tracery and each visible feather layer.
                cloud = positions(skin, deps)
                arms = [
                    ("R", right, box(cloud[regions[1][0]])),
                    ("L", left, box(cloud[regions[2][0]])),
                ]
                tails = []
                for ob, faces in extra:
                    if ob.name.startswith("Ponytail"):
                        xyz = positions(ob, deps)
                        tail = BVHTree.FromPolygons(
                            xyz.tolist(), faces.tolist(), all_triangles=True
                        )
                        tails.append((ob.name, tail, box(xyz)))
                        for side, part, _ in arms:
                            hits_here = part.overlap(tail)
                            if hits_here:
                                peripheral.append(
                                    [int(frame), side, ob.name, len(hits_here)]
                                )
                        for target, tr in (("torso", torso), ("silk", wrap)):
                            hits_here = tail.overlap(tr)
                            if hits_here:
                                tail_contacts.append(
                                    [int(frame), ob.name, target, len(hits_here)]
                                )
                for ob, faces in extra:
                    if ob.name.startswith("Ponytail"):
                        continue
                    xyz = positions(ob, deps)
                    edge = box(xyz)
                    queries = [item for item in arms + tails if share(edge, item[2])]
                    if not queries:
                        continue
                    skinning = possible(xyz, faces, queries)
                    if skinning is None:
                        continue
                    for name, part, _ in queries:
                        amount = len(part.overlap(skinning))
                        if amount:
                            record = [int(frame), name, ob.name, amount]
                            if name in ("R", "L"):
                                peripheral.append(record)
                            else:
                                tail_contacts.append(record)
            values = [
                len(torso.overlap(right)),
                len(torso.overlap(left)),
                len(right.overlap(left)),
                len(wrap.overlap(right)),
                len(wrap.overlap(left)),
            ]
            for k, side in enumerate(("R", "L")):
                hand_trees = digits[5 * k : 5 * k + 5]
                for i in range(5):
                    for j in range(i + 1, 5):
                        count = len(hand_trees[i].overlap(hand_trees[j]))
                        if count:
                            interdigit.append(
                                [int(frame), side, names[i], names[j], count]
                            )
            if any(values):
                hits.append([int(frame), *values])
    feet = np.array(feet)
    hips = np.array(hips)
    tip = np.array(tips)
    angles = np.array(angles)
    angles /= np.linalg.norm(angles, axis=-1, keepdims=True)
    angular = np.degrees(
        2 * np.arccos(np.clip(abs((angles[:-1] * angles[1:]).sum(-1)), 0, 1))
    )
    strength = np.array(energy)
    lids = np.asarray(lids)
    assert np.allclose(strength[0], strength[-1], atol=1e-5)
    assert np.allclose(lids[0], lids[-1], atol=1e-5)
    foot_drift = float(np.linalg.norm(feet - feet[:1], axis=-1).max())
    join = float(np.max(abs(tip[0] - tip[-1])))
    assert np.isfinite(tip).all() and join < 0.0001
    report = {
        "wrist_twist_range_deg": np.round(
            [np.min(twists, axis=0), np.max(twists, axis=0)], 2
        ).tolist(),
        "lit_nails": int(np.count_nonzero(np.ptp(strength, axis=0) > 0.12)),
        "eyelids": int(lids.shape[1]),
        "blink_peak": round(float(lids.max()), 3) if lids.size else 0,
        "angular_loop_error_deg": round(
            float(
                np.rad2deg(
                    np.max(
                        2
                        * np.arccos(
                            np.clip(abs((angles[0] * angles[-1]).sum(-1)), 0, 1)
                        )
                    )
                )
            ),
            4,
        ),
        "orbit": orbit,
        "finger_intersections": interdigit,
        "secondary_every_n_frames": soft,
        "secondary_meshes": len(extra),
        "hair_wing_intersections": peripheral,
        "ponytail_intersections": tail_contacts,
        "packed_sounds": sum(bool(s.packed_file) for s in bpy.data.sounds),
        "action": actions.name,
        "bones": len(arm.data.bones),
        "poses": len(frames),
        "sampled_geometry_every_n_frames": spacing,
        "skinned_intersections": hits,
        "columns": [
            "frame",
            "torso_right",
            "torso_left",
            "right_left",
            "silk_right",
            "silk_left",
        ],
        "anchor_error_mm": round(1000 * foot_drift, 5),
        "loop_error_mm": round(1000 * join, 6),
        "fingertip_margin_px": round(float(min(clear)), 2),
        "maximum_wrist_bend_degrees": round(float(max(wrist_limits)), 2),
        "maximum_local_rotation_step": round(float(angular.max()), 3),
        "hip_travel_mm": np.round(1000 * np.ptp(hips, axis=0), 3).tolist(),
        "minimum_wrist_distance_mm": round(
            float(
                1000 * np.linalg.norm(np.diff(np.array(wrists), axis=1), axis=-1).min()
            ),
            2,
        ),
    }
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--geometry", type=int, default=15)
    p.add_argument(
        "--soft",
        type=int,
        default=0,
        help="Check hair and feathers at this frame interval",
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    summary = inspect(args.step, args.geometry, args.soft)
    args.file.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print("Action audit", len(summary["skinned_intersections"]), "contact samples")
    print({k: v for k, v in summary.items() if not k.endswith("intersections")})
    print("Finger contacts", len(summary["finger_intersections"]))
    print("Feather / hair contacts", len(summary["hair_wing_intersections"]))
    print("Ponytail contacts", len(summary["ponytail_intersections"]))
    if summary["skinned_intersections"] or summary["finger_intersections"]:
        raise RuntimeError("Character mesh contact detected")
    if summary["secondary_every_n_frames"] and (
        summary["hair_wing_intersections"] or summary["ponytail_intersections"]
    ):
        raise RuntimeError("Contact with hair or feathers detected")
    if max(summary["orbit"]["index_catch_errors_px"]) > 4:
        raise RuntimeError("The light missed a fingertip")
    if (
        summary["fingertip_margin_px"] <= 0
        or summary["anchor_error_mm"] > 0.1
        or summary["lit_nails"] != 10
    ):
        raise RuntimeError("Check framing, planted feet and nail animation")
