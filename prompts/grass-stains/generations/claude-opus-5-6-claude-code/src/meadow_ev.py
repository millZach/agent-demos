import json, sys
for e in json.load(open("/work/grass/cache/events.json")):
    if e["t"] > 18: print(e["kind"], e["part"], "f%.0f" % (e["t"] * 30), {k: round(v, 2) for k, v in e.items() if isinstance(v, (int, float))})
