"""Writes events.json from the clock in the brief. The simulation's own file replaces it: same fields, see README.md. Every field except t and kind may be left out."""
import json, os
T = [3.5, 7.0, 10.5, 14.0, 17.0, 20.0, 23.0, 25.5, 28.0, 30.5, 33.0, 36.0, 39.0]; E = []
SPREAD = [0, .05, .11, .19, .27, .35, .42, .49, .56, .63, .71, .80, 1.05]
near = lambda t: .03 if t < 13 else .25 if t < 27 else .18         # metres from the camera
def ev(t, kind, **k): E.append(dict(t=round(t, 4), kind=kind, **k))
for k, t in enumerate(T):
    per = (T[k + 1] - t) if k + 1 < len(T) else 3.; s = SPREAD[k]; d = near(t)
    ev(t, "crack", n=2 ** k, spread=s, dist=d, pan=.12)
    if k < 12:
        ev(t + s + .07, "gate_drop", dist=d, pan=.15); ev(t + s + .16, "counter", wheels=[1, 1, 1, 2, 1, 1, 3, 3, 3, 4, 4, 4][k], dist=d + .1, pan=-.15); ev(t + s + .12, "roll_out", n=2 ** (k + 1), dist=d, pan=.1)
        ev(t + s + .30, "gate_up", dist=d + .02, pan=.15); ev(t + .27 * per, "slats", dur=.21 * per, dist=d + .08, pan_from=.5, pan_to=-.4)
for i, t in enumerate([35.1, 37.0, 38.35]): ev(t, "glass_creak", loud=[-6, -3, 0][i], pan=[-.4, .3, 0][i])
ev(36.95, "arm_jerk"); ev(37.55, "arm_jerk"); ev(38.2, "arm_jerk"); ev(38.62, "arm_jerk")
ev(37.35, "bolt_groan", pan=.45); ev(38.0, "hair_crack", dur=.75, pan_from=-.6, pan_to=.5)
for i, t in enumerate([39.05, 39.13, 39.19, 39.235, 39.27, 39.30, 39.325, 39.35, 39.37, 39.39, 39.41, 39.43]): ev(t, "bolt", pan=[.1, .5, -.3, .7, -.6, .2, -.8, .4, -.1, .8, -.5, 0][i])
ev(39.24, "lid_breaks"); ev(39.30, "wall_tears", pan=.1); ev(39.0, "burst")
for t, what, a, b, l in [(41.3, "ball", .3, .3, 0), (42.6, "glass", -.8, .6, -2), (43.9, "metal", .7, -.3, -5), (45.0, "glass", .9, -.7, 0), (46.2, "ball", -.4, -.4, -2), (47.3, "glass", -.5, .8, -3), (48.3, "glass", .2, -.9, 0), (49.2, "ball", .15, .15, 3), (50.0, "metal", -.7, .7, 0), (50.9, "glass", .6, -.6, -2), (51.9, "ball", -.6, -.6, -4)]: ev(t, "pass", what=what, pan_from=a, pan_to=b, loud=l)
ev(53.92, "bucket", dist=3., pan=-.55); ev(54.12, "stool", dist=2.6, pan=.6)
for t, p, d in [(53.62, -.3, 2.2), (53.78, .5, 1.6), (54.0, 0, 2.8), (54.35, -.7, 3.)]: ev(t, "glass_lands", pan=p, dist=d)
for t, dur, a, b, d in [(55.3, 2.0, -.7, -.3, 1.8), (55.9, 2.2, .7, .3, 1.4), (56.6, 1.6, -.2, .2, 2.6), (57.2, 1.5, .5, .75, 2.2)]: ev(t, "stray_ball", dur=dur, pan_from=a, pan_to=b, dist=d)
ev(57.5, "last_roll", dur=3.45, pan_from=.35, pan_to=.03, dist_from=1.3, dist_to=.10)
ev(60.95, "last_tap", dist=.08); ev(61.2, "last_crack", dist=.08, n=1)
TR = dict(  # [second, value]; smooth in between
  balls=[[0, 1], [3.5, 1], [3.6, 2], [7.1, 4], [10.6, 8], [14.2, 16], [17.3, 32], [20.4, 64], [23.4, 128], [26, 256], [28.6, 512], [31.1, 1024], [33.7, 2048], [36.8, 4096], [39, 4096]],
  speed=[[0, 1], [3.1, 1], [3.45, .25], [3.8, .9], [14, 1], [28, 1], [33, .8], [36, .65], [37.5, .5], [39, .35]],          # 1 = the arm's normal pace
  load=[[0, .05], [14, .1], [25, .2], [30, .45], [33, .65], [36, .85], [39, 1]],                                          # how hard the arm has to push, 0 .. 1
  dist=[[0, .02], [9, .03], [13, .15], [16, .3], [20, .25], [27, .3], [30, .2], [39, .25]],                               # camera to the balls, metres
  behind_glass=[[0, 0], [14, 0], [17, .7], [26, .8], [28.5, .3], [39, .35]],                                              # 0 open air, 1 behind the thick glass
  out=[[0, 0], [10.5, .05], [14, .35], [18, .5], [27, .55], [30, .75], [39, 1]],                                          # 0 inside the drum, 1 out in the room
  timescale=[[39.5, 1], [40.0, .01], [53.0, .01], [53.8, 1]],
  landing=[[53.0, 0], [53.3, 500], [53.55, 3500], [53.8, 7500], [54.1, 8200], [54.5, 5600], [55, 2700], [55.6, 950], [56.2, 260], [56.8, 60], [57.4, 12], [58.2, 2], [58.8, 0]])   # ball hits per second, all bounces counted
json.dump(dict(fps=60, length=62.0, events=sorted(E, key=lambda e: e["t"]), tracks=TR), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.json"), "w"), indent=0); print(len(E), "events")
