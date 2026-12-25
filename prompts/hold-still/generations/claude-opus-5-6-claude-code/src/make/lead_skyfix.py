"""Hold Still: during the two large turns of the sun (36.55 to 37.05 and 38.30 to 39.05 s) every sky photograph keeps its own direction; before, both turned to the new direction in one picture (a step of light of 1.5).
py lead_skyfix.py <folder with light.py and roll.py>"""
import sys, ast, os
d = sys.argv[1]
def change(name, pairs):
    p = os.path.join(d, name); s = open(p, encoding="utf-8").read()
    for a, b in pairs:
        if b in s: print(name, "already changed"); continue
        assert s.count(a) == 1, (name, a, s.count(a)); s = s.replace(a, b)
    ast.parse(s); open(p, "w", encoding="utf-8", newline="\n").write(s); print(name, "ok")
change("light.py", [("return dict(a=a[1], b=b[1], mix=w, az=", "return dict(a=a[1], b=b[1], mix=w, aza=(a[2] + (0 if jump else d * u)) % 360, azb=(b[2] if jump else a[2] + d * u) % 360, az=")])
change("roll.py", [('for (m, e_, g), n in zip(E, (L["a"], L["b"])): i = INFO[n]; e_.image = IMG[n]; m.inputs["Rotation"].default_value = (0, 0, math.radians(az) -', 'for (m, e_, g), n, z in zip(E, (L["a"], L["b"]), (L["aza"], L["azb"])): i = INFO[n]; e_.image = IMG[n]; m.inputs["Rotation"].default_value = (0, 0, math.radians(z) -')])
