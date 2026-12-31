"""dress.py (render-box, plain python3): the list of the dress rehearsal, made from the final's: every second picture (30 a second, even numbers), 1280x720, 48 samples, all other words, needs and the order as in the final. Then the wall:
    python3 g4/dress.py && python3 g4/wall_sets.py hold list=dress        (nothing is started by this)
Pictures go to raw/dress and raw/dress_real, clips to raw/dress/clips."""
import json
import os
import sys

R = os.environ.get("WORLDS", "/root/worlds")
sys.path.insert(0, R + "/g4")
import claims

# the rehearsal begins in parts (lead, 12-30 16:56): these sets wait until the file g4/dress_ok/<name> is there. Waiting sets count as missing, so nothing is joined before all are through
WAIT = dict(cosmos="cosmos", moth="moth", moth_w="moth", kitchen="kitchen", kitchen_w="kitchen", **{"wall_" + x: "wall" for x in "abcde"})
L = []
for s in json.load(open(R + "/g4/list/final.json")):
    w, h = map(int, s["words"][0].split("x"))
    few = 48 / float(s["words"][1])
    s["words"] = ["1280x720", "48", "fps=30"] + [x for x in s["words"][2:] if not x.startswith("fps=")]
    s["a"] += s["a"] % 2
    s["step"] = 2
    if s.get("clip_from"):
        s["clip_from"] += s["clip_from"] % 2                                   # only even clips are there: with 855 the shrimp would wait for ever (seen in the trial)
    s["env"].pop("QTREE", None)                                                 # the rehearsal draws the square from quick/, only the final from the frozen copy (lead, 12-30 18:13)
    s["cost"] = round(s["cost"] * (.15 + .85 * 1280 * 720 / (w * h) * min(1, few * 1.3)) + .5, 1)      # not every second of a picture is points and samples: guess
    s["guess"] = "from the final's seconds"
    s["env"] = {k: v.replace("raw/final/", "raw/dress/") for k, v in s["env"].items()}
    if s.get("to"):
        s["to"] = "dress_real"
    assert len(range(s["a"], s["b"] + 1, 2)) > 0, s["name"]
    if s["name"] in WAIT:
        s["wait"] = "g4/dress_ok/" + WAIT[s["name"]]
    L.append(s)
claims.write_list("dress", L)
print("DRESS", len(L), "sets", sum(len(range(s["a"], s["b"] + 1, 2)) for s in L), "pictures,", round(sum(len(range(s["a"], s["b"] + 1, 2)) * s["cost"] for s in L) / 3600, 2), "h of pictures")
