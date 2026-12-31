"""The one stance in which every garment is settled = the middle picture of what the film shows of this person.
    ./W -p -m 1 -t 2 src/crowd2/stances.py [ids]     writes cache/crowd2/stance_<seed>.npy (read by form.recorded / form.stand) and the table src/crowd2/STANCES.md
matrices (23, 3, 4), rest pose -> as the person stands, feet on z = 0, over the origin, looks to +Y. people/ draws standing people with exactly these at film second 0.0."""
import os
import sys

if os.environ.get("PEOPLE_DEV", "1") == "1" and os.path.isdir("/root/worlds/cache/people/dev/people"):
    sys.path.insert(0, "/root/worlds/cache/people/dev")
sys.path.append("/root/worlds/src")
import numpy as np

MID = 240                                                              # of the take at 60 a second: film second 0.0 (the take begins at -4.0)


def matrices(i):
    """all frames of a person as people/ draws them, and which one is the middle"""
    from crowd2 import cast2, join
    from people import anim, body, person
    from people.mocap import J
    cast2.READY.add("all")
    c = cast2.old_style(cast2.BY[i])
    p = c["p"]
    c = dict(c, hold=join.grips(p, c))
    clip, loop = person.motion(c)
    h = c.get("hold")
    M, v = anim.solve(p, clip, loop, h, c.get("lean", 0), None, c.get("head"), rest=c.get("rest"))
    if loop:
        S = body.skeleton(p)
        q = [np.einsum("fab,b->fa", M[:, J[n], :, :3], S[J[n]]) + M[:, J[n], :, 3] for n in ("LeftFoot", "RightFoot")]
        d = np.abs(q[0][:, 1] - q[1][:, 1]) + 3 * np.abs(q[0][:, 2] - q[1][:, 2])
        k = int(d.argmin())                                             # the legs pass each other
    else:
        k = min(MID, len(M) - 1)
    return M, v, loop, k, c


def one(i):
    from people import body
    M, v, loop, k, c = matrices(i)
    p = c["p"]
    Z = M[k, :23].copy()
    r = Z[0, :, :3] @ body.skeleton(p)[0] + Z[0, :, 3]
    Z[:, :2, 3] -= r[:2]
    f = f"/root/worlds/cache/crowd2/stance_{p['seed']}.npy"
    old = np.load(f) if os.path.exists(f) else None
    new = old is None or old.shape != Z.shape or np.abs(old - Z).max() > .004
    if new:
        np.save(f, Z.astype("f8"))
    s = c["clip"]
    if isinstance(s, str):
        row = (i, f"{s} (walks, closed ring)", 0, len(M) - 1, k, v)
    elif s[0] == "ring":
        row = (i, f"{s[1]} (moves on the spot)", int(s[2] * 60), int(s[2] * 60) + s[3], int(s[2] * 60) + k, 0)
    elif s[0] == "go":
        row = (i, f"{s[1]}, sets off at {s[4]:.1f} s with {s[3]}", int(s[2] * 60), int(s[2] * 60) + 738, int(s[2] * 60) + k, 1.2)
    else:
        row = (i, s[0], int(s[1] * 60), int(s[1] * 60) + 738, int(s[1] * 60) + k, 0)
    return row, new


if __name__ == "__main__":
    from crowd2 import cast2
    a = [x for x in sys.argv[1:] if x in cast2.BY]
    rows, changed = {}, []
    for i in cast2.BY:
        if a and i not in a:
            continue
        rows[i], n = one(i)
        if n:
            changed.append(i)
    if not a:
        t = ["# Stances: which picture of the recording every garment is settled in", "", "Frames at 60 a second of the CMU recordings. The file is `cache/crowd2/stance_<seed>.npy`: the matrices of the MIDDLE frame, exactly as people/ draws them (with hand positions, resting leg, head turn). `form.recorded(p)` finds them by `p[\"seed\"]`.",
             "Standing people are drawn with these at 0.0 s, so the garment looks exactly as it was settled. Please do not write these files with form.stance any more: run `./W -p -m 1 -t 2 src/crowd2/stances.py <id>` if one is missing.", "", "| id | seed | recording | first | last | MIDDLE | m/s |", "|---|---|---|---|---|---|---|"]
        t += [f"| {r[0]} | {cast2.P[r[0]]['seed']} | {r[1]} | {r[2]} | {r[3]} | **{r[4]}** | {r[5]:.2f} |" for r in rows.values()]
        open("/root/worlds/src/crowd2/STANCES.md", "w").write("\n".join(t) + "\n")
    print(len(rows), "stances, new or changed:", *changed)
