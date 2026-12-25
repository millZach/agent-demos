"""The nine riders of 1913, after the photograph.
   build one:   blender -b --factory-startup -P src/folk_1913.py -- one 3        -> out/r13_3.blend (heavy part: cloth), out/r13_3.json (what touches what)
   put together: blender -b --factory-startup -P src/folk_1913.py -- all          -> share/folk_1913.blend, collection folk_1913
In the still: import folk_1913; folk_1913.sixth(frame, shutter) after loading the collection: head and hat of the sixth man move while the shutter is open (needs motion blur on)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
CAM = 31.10                                    # film second of the photograph
#   x of the hat in the photograph, distance from the camera, yaw of the body (0 = looks into the lens, + = rump to our left)
#   look: head of the horse (turn to our left -, how high 0..1.3, nod); legs: hooves moved forward (-) or back (+) in metres (FL FR HL HR), FL is on our right
SOX = dict
R = {
    1: dict(x=462, d=13.9, yaw=-7, look=(-58, 1.6, 0), size=1.040, coat=("dark", SOX(HL=.13), None, 11), mane=(1, 0.2), legs=(-.05, .05, -.05, .08), hood=0, forelock=.12,
            man=dict(body=dict(age=.68, muscle=.62, weight=.56, height=1.73, seed=101), mous=.9, twist=2, lean=3, neck=(0, 0, 0), head=(3, 0, 1), gloves=1, glove="dark", hand_l=(0.1, -0.25, 0.2), hand_r=(-0.02, -0.27, 0.17), shirt=(.122, .098, .062), hat=2, leg_r=(.07, -.07, .05, .25))),
    2: dict(x=685, d=13.75, yaw=-24, look=(-55, 1.05, 6), size=1.034, coat=("black", SOX(), None, 12), mane=(1, 0.24), legs=(.04, -.03, .06, -.07), hood=1,
            man=dict(body=dict(age=.52, muscle=.6, weight=.42, height=1.77, seed=102), twist=10, lean=5, neck=(0, 0, -6), head=(-2, -3, -9), gloves=0, rolled=.42, hand_l=(0.05, -0.26, 0.24), hand_r=(-0.05, -0.27, 0.22), hat=-7, elbow_r=(-1., .5, -.6))),
    3: dict(x=838, d=13.6, yaw=-22, look=(-42, 1.2, 4), size=1.050, coat=("bay", SOX(HR=.17), "strip", 13), mane=(1, 0.23), legs=(.02, -.06, .08, -.05), hood=1,
            man=dict(body=dict(age=.5, muscle=.58, weight=.5, height=1.74, seed=103), twist=9, lean=3, side=-3, neck=(0, 0, 2), head=(-3, 6, 6), gloves=1, hat=-3, hand_l=(0.05, -0.25, 0.18), hand_r=(-0.05, -0.26, 0.18))),
    4: dict(x=965, d=13.45, yaw=-25, look=(-34, 1.05, 8), size=1.024, coat=("bay", SOX(), "star", 14), mane=(1, 0.21), legs=(-.02, .03, .10, -.06), hood=1, slack=.22,
            man=dict(body=dict(age=.5, muscle=.52, weight=.46, height=1.68, seed=104, race=(.8, 0, .2)), twist=5, leg_l=(.02, 0, .045), leg_r=(.02, 0, .045), lean=7, side=2, neck=(4, 0, 0), head=(4, -4, -1), gloves=2, rolled=.55, hat=3, hand_l=(0.06, -0.27, 0.17), hand_r=(-0.08, -0.25, 0.22))),
    5: dict(x=1120, d=13.0, yaw=-15, look=(-48, 0.6, 3), size=1.071, coat=("dark", SOX(HL=.16, HR=.27), None, 15), mane=(1, 0.24), legs=(.05, -.02, .05, -.08), hood=2,
            man=dict(body=dict(age=.53, muscle=.6, weight=.42, height=1.84, seed=105), twist=5, lean=0, neck=(-3, 0, -4), head=(-7, 3, -9), gloves=2, hat=-4, hand_l=(0.05, -0.25, 0.27), hand_r=(-0.07, -0.24, 0.27), leg_l=(.02, .02, .0, .05))),
    6: dict(x=1310, d=13.05, yaw=-6, look=(-14, 0.4, 16), size=1.050, coat=("brown", SOX(FL=.26), "blaze", 16), mane=(-1, 0.22), legs=(-.04, .06, .04, -.05), hood=1,
            man=dict(body=dict(age=.55, muscle=.64, weight=.47, height=1.80, seed=106), twist=0, lean=1, neck=(0, 0, 3), head=(0, 0, 4), gloves=2, hat=-2, hand_l=(0.085, -0.26, 0.35), hand_r=(-0.085, -0.28, 0.37), elbow_l=(1.3, .25, -.35), elbow_r=(-1.3, .25, -.35), point_l=((-.94, -.28, .02), (-.1, .45, -.9)), point_r=((.94, -.28, .02), (.1, .45, -.9)))),
    7: dict(x=1508, d=12.9, yaw=-10, look=(-30, 1.2, 4), size=1.050, coat=("bay", SOX(), "star", 17), mane=(1, 0.22), legs=(.03, -.05, -.02, .07), hood=1,
            man=dict(body=dict(age=.52, muscle=.62, weight=.5, height=1.77, seed=107), twist=4, lean=2, neck=(0, 0, 3), head=(2, 0, 5), gloves=2, hat=2, hand_l=(0.04, -0.23, 0.21), hand_r=(-0.06, -0.27, 0.19))),
    8: dict(x=1755, d=12.65, yaw=-18, look=(-32, 1.35, 5), size=1.071, coat=("brown", SOX(HL=.20, HR=.17), None, 18), mane=(1, 0.28), legs=(-.03, .04, .06, -.05), hood=1, slack=.20, forelock=.23,
            man=dict(body=dict(age=.6, muscle=.68, weight=.52, height=1.79, seed=108), mous=1.0, twist=9, lean=4, side=2, neck=(0, 0, 1), head=(2, 0, 1), gloves=1, hat=0, hand_l=(0.05, -0.25, 0.19), hand_r=(-0.02, -0.28, 0.17), hair=.022)),
    9: dict(x=1990, d=12.5, yaw=-9, look=(-28, 0.85, 6), size=1.060, coat=("brown", SOX(FR=.06), "star", 19), mane=(1, 0.2), legs=(.02, -.05, -.06, .05), hood=1,
            man=dict(body=dict(age=.53, muscle=.64, weight=.5, height=1.78, seed=109), twist=6, lean=5, neck=(0, 0, 0), head=(5, 2, -2), gloves=2, hat=-26, hatz=.018, hand_l=(0.1, -0.31, 0.26), hand_r=(-0.05, -0.25, 0.19), hair=.026))}


# 1903: two troopers of the Ninth Cavalry and the four horses before the freight wagon. "free" = built at the origin, looking to +Y, on level ground; src/folk.py moves them
TROOP = dict(free=1, yaw=0, legs=(0, 0, 0, 0), hood=1)
R.update({
    21: dict(TROOP, look=(6, .9, 6), size=1.050, coat=("bay", SOX(HL=.10), "star", 21), mane=(1, .22),
             man=dict(body=dict(age=.54, muscle=.62, weight=.46, height=1.78, seed=121, race=(0, 1, 0)), face="young_african_male", hc=(.010, .0085, .0075), tan=1.0, mous=.5, twist=0, lean=6, neck=(0, 0, 4), head=(2, 0, 10), gloves=1, hat=2, hand_l=(.05, -.27, .20), hand_r=(-.05, -.26, .19), shirt=(.022, .029, .055), hair=.008)),
    22: dict(TROOP, look=(-8, 1.0, 5), size=1.040, coat=("dark", SOX(HR=.14), None, 22), mane=(-1, .21),
             man=dict(body=dict(age=.60, muscle=.64, weight=.52, height=1.76, seed=122, race=(0, 1, 0)), face="middleage_african_male", hc=(.012, .010, .009), tan=1.0, mous=.9, twist=0, lean=5, neck=(0, 0, -6), head=(0, 0, -14), gloves=1, hat=-3, hand_l=(.05, -.26, .21), hand_r=(-.05, -.27, .18), shirt=(.020, .027, .050), hair=.008)),
    31: dict(TROOP, look=(5, .75, 8), size=1.075, coat=("bay", SOX(FL=.10), "blaze", 31), mane=(1, .24)), 32: dict(TROOP, look=(-6, .85, 6), size=1.080, coat=("brown", SOX(), None, 32), mane=(-1, .23)),
    33: dict(TROOP, look=(-5, .9, 5), size=1.060, coat=("dark", SOX(HL=.18, HR=.12), "star", 33), mane=(1, .22)), 34: dict(TROOP, look=(7, .7, 7), size=1.070, coat=("bay", SOX(HR=.10), None, 34), mane=(-1, .25))})

# 23 December, evening: lean riding horses of four builds, every head after the photograph. The new row counts as soon as share/folk_1913.lean lies beside the file (or FOLK_NEW is set, while building)
NEW = bool(os.environ.get("FOLK_NEW")) or os.path.exists("/root/work/holdstill/share/folk_1913.lean")
if NEW:
    for k_, q_ in {1: dict(build="slim", size=1.005, look=(-60, 1.30, 2)), 2: dict(build="lean", size=1.000, look=(-58, .70, 8)), 3: dict(build="mid", size=1.012, look=(-34, .85, 14)), 4: dict(build="slim", size=.990, look=(-47, .72, 1)), 5: dict(build="mid", size=1.030, look=(-56, .45, 5)), 6: dict(build="lean", size=1.012, look=(-11, .15, 19)),
                   7: dict(build="lean", size=1.015, look=(-27, 1.10, 3)), 8: dict(build="mid", size=1.030, look=(-42, 1.05, 9)), 9: dict(build="slim", size=1.028, look=(-24, .70, 12)), 21: dict(build="lean", size=1.02), 22: dict(build="mid", size=1.015), 31: dict(build="stout"), 32: dict(build="stout"), 33: dict(build="stout"), 34: dict(build="stout")}.items(): R[k_].update(q_)
    for k_, (x_, d_) in {1: (444, 13.90), 2: (634, 14.05), 3: (848, 14.30), 4: (969, 13.65), 6: (1314, 12.55), 7: (1508, 12.90), 8: (1742, 12.95), 9: (1996, 12.40)}.items(): R[k_].update(x=x_, d=d_)          # src/folk_room.py: smallest shifts so that no leg or stirrup touches a neighbour
    ALL = {"eyebrows/trans-forward": .45, "torso/torso-scale-horiz-decr": .25, "torso/measure-shoulder-dist-decr": .5}
    for k_, (f_, b_, m_) in {
        1: ({"head/square": .7, "head/fat-incr": .3, "head/age-incr": .5, "cheek/*volume-incr": .4, "nose/volume-incr": .6, "nose/scale-horiz-incr": .4, "chin/width-incr": .4, "neck/double-incr": .3}, dict(age=.74, squint=.30), dict(mous=1.15, brow=.85, tan=0.94, hc=(.030, .022, .016))),
        2: ({"head/oval": .5, "head/scale-horiz-decr": .5, "nose/scale-depth-incr": .7, "nose/hump-incr": .6, "nose/scale-vert-incr": .4, "chin/prominent-incr": .5, "cheek/*volume-decr": .6, "forehead/trans-backward": .4, "mouth/lowerlip-volume-decr": .4}, dict(age=.56, squint=.10), dict(brow=.70, tan=0.81, hc=(.085, .052, .028), hat=-3)),
        3: ({"head/invertedtriangular": .8, "ears/*wing-incr": .8, "ears/*scale-incr": .4, "chin/width-decr": .5, "chin/height-incr": .3, "mouth/scale-horiz-incr": .3, "eyebrows/angle-up": .3, "eyes/*scale-incr": .25}, dict(age=.50, squint=.05), dict(brow=.92, tan=0.76, hc=(.012, .009, .007), hat=-6)),
        4: ({"head/round": .6, "cheek/*bones-incr": .8, "nose/scale-vert-decr": .4, "nose/scale-depth-decr": .3, "mouth/scale-horiz-decr": .3, "chin/width-decr": .2, "eyes/*epicanthus-in": .5}, dict(age=.50, squint=.30, race=(.55, 0, .45)), dict(brow=.65, tan=0.90, hc=(.012, .010, .009), hat=4)),
        5: ({"head/rectangular": .6, "head/scale-vert-incr": .6, "head/scale-horiz-decr": .4, "neck/scale-vert-incr": .5, "nose/scale-vert-incr": .6, "nose/greek-incr": .4, "cheek/*inner-decr": .5, "chin/height-incr": .25}, dict(age=.57, squint=.15), dict(brow=.80, tan=0.83, hc=(.035, .021, .012))),
        6: ({"head/oval": .4, "nose/point-down": .4, "chin/width-incr": .3}, dict(squint=.20), dict(brow=.8, tan=0.86)),
        7: ({"head/diamond": .6, "cheek/*bones-incr": .7, "cheek/*volume-decr": .7, "eyebrows/trans-down": .6, "nose/width1-incr": .5, "chin/bones-incr": .5, "chin/cleft-incr": .5, "neck/scale-horiz-incr": .3}, dict(age=.58, squint=.12), dict(brow=.99, tan=0.97, hc=(.013, .010, .008), hat=-9)),
        8: ({"head/oval": .4, "head/scale-vert-incr": .4, "head/age-incr": .4, "eyebrows/trans-down": .4, "nose/curve-convex": .5, "nose/scale-depth-incr": .4, "cheek/*inner-decr": .5}, dict(age=.63, squint=.15), dict(mous=1.35, brow=.99, tan=0.86, hc=(.013, .010, .008), hat=-3)),
        9: ({"head/square": .5, "chin/width-incr": .7, "chin/prominent-incr": .4, "eyebrows/trans-down": .7, "eyebrows/angle-down": .5, "mouth/angles-down": .4, "nose/flaring-incr": .4, "nose/width3-incr": .5}, dict(age=.53, squint=.12), dict(brow=.98, tan=0.81, hair=.013, hc=(.016, .011, .008))),
        21: ({"head/oval": .4, "cheek/*bones-incr": .5}, dict(squint=.12), dict()), 22: ({"head/square": .4, "chin/width-incr": .5}, dict(squint=.15), dict())}.items():
        q_ = R[k_]["man"]; q_["body"].update(b_, face={**ALL, **f_}, wild=.35); q_.update(dict(peak=1., loose=.019, grow=.05, blouse=.85, folds=1.7, collar=.35, uneven=.45), **m_)
    R[2].update(look=(-41, 1.15, 5)); R[4].update(look=(-22, 1.10, 6)); R[7].update(rest="HL"); R[9].update(rest="HR")          # not all heads alike; two horses rest a hind leg on the toe
    [R[k_]["man"].update(flannel=False) for k_ in R if os.environ.get("FOLK_PLAIN") and "man" in R[k_]]                    # the shirts of before
    # close look (the film stops on this picture): own bones and own painted skin for each man, src/folk_face.py
    for k_, (f_, b_, m_, p_) in {
        1: ({"head/square": .6, "head/fat-incr": .3, "head/age-incr": .7, "cheek/*volume-incr": .3, "cheek/*trans-down": .4, "nose/volume-incr": .9, "nose/scale-horiz-incr": .7, "nose/point-width-incr": .7, "chin/width-incr": .25, "neck/double-incr": .4, "eyes/*bag-incr": .7, "eyes/*eyefold-down": .6, "ears/*scale-incr": .6, "ears/*lobe-incr": .7}, dict(age=.78, squint=.12), dict(mous=1.05, tan=.92, hc=(.085, .066, .050)), dict(line=1., stub=.45, sun=.9, sock=.75, hollow=.15, shine=.6, brows=dict(dens=1.1, thick=1.35, arch=.6, tilt=.002))),
        2: ({"head/rectangular": .5, "head/scale-horiz-decr": .8, "nose/scale-depth-incr": .9, "nose/hump-incr": 1., "nose/scale-vert-incr": .5, "chin/prominent-incr": .8, "cheek/*volume-decr": .9, "cheek/*bones-incr": .5, "forehead/trans-backward": .5, "mouth/lowerlip-volume-decr": .6, "eyes/*push1-in": .6, "ears/*wing-incr": .6}, dict(age=.60, squint=.10), dict(tan=.91, hc=(.070, .044, .025), hat=-3), dict(line=.75, stub=.75, sun=.8, sock=.9, hollow=.9, shine=.5, brows=dict(dens=.8, thick=.9, arch=.7, tilt=.001))),
        3: ({"head/oval": .7, "ears/*wing-incr": .9, "ears/*scale-incr": .35, "chin/bones-incr": .6, "nose/scale-vert-incr": .35, "cheek/*volume-decr": .4, "nose/width2-decr": .5, "nose/point-up": .2, "mouth/scale-horiz-incr": .7, "mouth/angles-up": .35, "chin/width-decr": .3, "eyes/*scale-incr": .5, "eyebrows/trans-up": .4}, dict(age=.55, squint=.05), dict(tan=.90, hc=(.022, .015, .010), hat=-6), dict(line=.25, stub=.5, sun=.7, sock=.6, hollow=.35, shine=.5, brows=dict(dens=.75, thick=.85, arch=1.3, z=.002))),
        4: ({"head/round": .5, "cheek/*bones-incr": 1., "nose/scale-vert-decr": .3, "nose/point-up": .3, "nose/width3-incr": .6, "chin/bones-incr": .7, "chin/width-incr": .3, "mouth/lowerlip-volume-incr": .3, "neck/scale-horiz-incr": .3, "eyes/*epicanthus-in": .5}, dict(age=.55, squint=.15, race=(.6, 0, .4)), dict(tan=.95, hc=(.014, .011, .009), hat=4), dict(line=.35, stub=.35, sun=.9, sock=.4, hollow=.0, shine=.7, freck=.5, brows=dict(dens=.55, thick=.75, arch=.5, long=.85, z=.001))),
        5: ({"head/rectangular": .5, "head/scale-vert-incr": .35, "head/scale-horiz-decr": .6, "nose/scale-vert-incr": .7, "nose/greek-incr": .5, "nose/point-down": .6, "cheek/*inner-decr": .9, "cheek/*volume-decr": .6, "chin/height-incr": .15, "chin/width-decr": .3, "ears/*scale-vert-incr": .8, "forehead/scale-vert-incr": .3, "eyes/*trans-in": .2, "neck/scale-vert-incr": .5}, dict(age=.63, squint=.08), dict(tan=.92, hc=(.040, .026, .015)), dict(line=.6, stub=.8, sun=.7, sock=.9, hollow=.5, shine=.5, brows=dict(dens=.7, thick=.85, arch=.4, tilt=-.002, gap=.9))),
        6: ({"head/oval": .4, "nose/point-down": .6, "nose/width2-incr": .6, "chin/width-incr": .5, "eyes/*trans-out": .4, "cheek/*bones-incr": .4}, dict(age=.55, squint=.15), dict(tan=.88), dict(line=.5, stub=.5, sun=.8, sock=.6, hollow=.5, shine=.5)),
        7: ({"head/diamond": .9, "cheek/*bones-incr": 1., "cheek/*volume-decr": .9, "eyebrows/trans-down": .8, "nose/width1-incr": 1., "nose/hump-incr": .5, "nose/trans-in": .3, "chin/bones-incr": 1., "chin/cleft-incr": .8, "neck/scale-horiz-incr": .5, "eyes/*eyefold-down": .6}, dict(age=.61, squint=.12), dict(tan=1.0, hc=(.018, .013, .010), hat=-9), dict(line=.8, stub=1., sun=.8, sock=.9, hollow=.4, shine=.6, brows=dict(dens=1.1, thick=1.25, arch=.3, gap=1.25, z=-.001))),
        8: ({"head/oval": .5, "head/scale-vert-incr": .6, "head/age-incr": .6, "eyebrows/trans-down": .4, "nose/curve-convex": .9, "nose/scale-depth-incr": .8, "cheek/*inner-decr": .9, "eyes/*bag-incr": .5}, dict(age=.68, squint=.10), dict(mous=1.35, tan=.90, hc=(.020, .015, .011), hat=-3), dict(line=1., stub=.7, sun=.8, sock=.85, hollow=.8, shine=.5, brows=dict(dens=1., thick=1.1, arch=.8))),
        9: ({"head/square": .65, "chin/width-incr": .6, "chin/prominent-incr": .5, "eyebrows/trans-down": .8, "eyebrows/angle-down": .6, "mouth/angles-down": .6, "nose/flaring-incr": .7, "nose/width3-incr": .8, "nose/scale-vert-decr": .3, "eyes/*trans-in": .4}, dict(age=.52, squint=.08), dict(tan=.92, hc=(.022, .015, .010)), dict(line=.35, stub=.55, sun=.7, sock=.7, hollow=.3, shine=.6, brows=dict(dens=1., thick=1.2, arch=.2, tilt=-.001, gap=1.1))),
        21: ({"head/oval": .4, "cheek/*bones-incr": .5}, dict(squint=.10), dict(), dict()), 22: ({"head/square": .4, "chin/width-incr": .5}, dict(squint=.10), dict(), dict())}.items():
        q_ = R[k_]["man"]; q_["body"].update(b_, face={**ALL, "eyebrows/trans-forward": .30, **f_}, wild=.2); q_.update(m_, brow=0, paint=p_)
    # calm faces (Thursday 01:05): men who look into bright light from under a brim. x/... = movements of the face; gaze (up -, to his left +) towards the lens; brows straight, thin, inner ends down
    for k_, (x_, s_, b_, g_, m_) in {
        1: (dict(down=.25, slit=.15), .20, dict(), (-2, 12), {}),
        2: (dict(down=.30, slit=.20), .22, dict(), (2, 6), {}),
        3: (dict(down=.45, slit=.25), .20, dict(dens=.65, arch=.55, tilt=-.0010, z=-.0010), (2.5, 11), {}),
        4: (dict(down=.35, slit=.10), .20, dict(tilt=-.0008, drop=.0014, z=-.0012, long=.95), (-2, 8), {}),
        5: (dict(down=.60, slit=.30), .26, dict(dens=.62, thick=.8, arch=.5, tilt=-.0016, drop=.0016, gap=.95, z=-.0014), (2.5, 14), dict(head=(-1, 3, -9))),
        6: (dict(down=.30, slit=.20), .22, dict(), (1, -3), {}),
        7: (dict(down=.60, slit=.30), .26, dict(dens=.60, thick=.85, arch=.5, tilt=-.0016, drop=.0016, gap=1.05, z=-.0022), (-0.5, -7), {}),
        8: (dict(down=.60, slit=.30), .26, dict(dens=.62, thick=.85, arch=.45, tilt=-.0014, drop=.0016, z=-.0028), (-0.5, -2.5), {}),
        9: (dict(down=.55, slit=.35), .28, dict(dens=.60, thick=.85, arch=.5, tilt=-.0016, drop=.0016, gap=1.0, z=-.0018), (-3, -9), {})}.items():
        q_ = R[k_]["man"]; f_ = q_["body"]["face"]; f_.update({"x/eyebrows-*-down": x_["down"], "x/eye-*-slit": x_["slit"], "x/mouth-compression": .15}); [f_.pop(n_, 0) for n_ in ("mouth/angles-down", "mouth/angles-up", "eyebrows/trans-up")]
        q_["body"]["squint"] = s_; q_["paint"].setdefault("brows", {}).update(b_); q_.update(m_, gaze=g_)
    # weather (Thursday 09:00): tone = own skin colour of each man; burn, dust, neck, blotch: folk_face.paint. Three men do not look at the lens: 3 at his neighbour, 7 far off to our right, 9 up at the tree
    for k_, (c_, w_, m_) in {
        1: ((1.02, .97, .95), dict(burn=.62, dust=.55, neck=.9, blotch=.8), {}),
        2: ((1.04, 1.00, .96), dict(burn=.55, dust=.50, neck=.8, blotch=.7), {}),
        3: ((.86, .83, .78), dict(burn=.55, dust=.8, neck=.8, blotch=.6), dict(head=(-2, 5, 13), gaze=(1, 27))),
        4: ((.90, .90, .86), dict(burn=.65, dust=.9, neck=.7, blotch=.5), {}),
        5: ((1.06, 1.06, 1.04), dict(burn=.85, dust=.55, neck=1., blotch=.7), {}),
        6: ((.96, .90, .86), dict(burn=.9, dust=.5, neck=.9, blotch=.7), {}),
        7: ((.80, .78, .75), dict(burn=.5, dust=.7, neck=.7, blotch=.7), dict(head=(1, 0, 10), gaze=(-3, 19))),
        8: ((.90, .87, .80), dict(burn=.7, dust=.6, neck=.9, blotch=.6), {}),
        9: ((1.06, 1.00, .95), dict(burn=.85, dust=.6, neck=.8, blotch=.7), dict(head=(-7, 3, -18), gaze=(-7, -25)))}.items():
        q_ = R[k_]["man"]; q_["paint"].update(w_); q_.update(m_, tone=c_)
    R[9]["man"]["body"].update(squint=.12); R[9]["man"]["body"]["face"]["x/eye-*-slit"] = .10          # who looks up opens his eyes
OUT = os.environ.get("FOLK_OUT", "/root/work/holdstill/folk/out") + "/r13%s_%%d.blend" % ("n" if NEW else "")


def flat(x, y): return 0. * np.asarray(x, float)


def frame():
    """camera, and the axes 'to our right' and 'away from us' on the ground"""
    import film
    at, yaw, pitch, lens = film.camera(CAM); f = film.polar(yaw % 360, 1); r = film.polar((yaw + 90) % 360, 1); return at, np.array([*r, 0]), np.array([*f, 0]), pitch, lens


def spot(k):
    """where the middle of the four hooves of horse k stands, and its turn M (own frame -> world)"""
    q = R[k]
    if q.get("free"): a = math.radians(180. + q["yaw"]); Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]]); return -(Z @ np.array([0, .62, 0])), Z
    at, X, Y, p, lens = frame(); u = (q["x"] - 1215) * 1.085 / (2560 * lens / 36); a = math.radians(q["yaw"]); D = q["d"]; c = at * [1, 1, 0] + Y * D + X * (u * D); A = np.stack([X, Y, [0, 0, 1.]], 1); s = math.sin(a), math.cos(a); Z = np.array([[s[1], -s[0], 0], [s[0], s[1], 0], [0, 0, 1.]]); return c, A @ Z


def stance(k, place=False):
    """horse k as it stands: (horse, places of the hooves, ground under them, mean height, middle, turn); place=True -> only (size, turn, middle, height) to go from the horse's own frame into the world"""
    import folk_horse as FH, ground
    q = R[k]; FH.use(q.get("build", "old")); G_ = flat if q.get("free") else ground.height; h = FH.Horse(); a, u, nod = q["look"]; sz = q["size"]; rng = np.random.default_rng(k); c, M = spot(k); c = c + M @ np.array([0, .62, 0])          # c was under the rider's hat: front hooves are nearer to us
    h.set(n1=(-13 * u, 0, a * .20), n2=(-9 * u, 0, a * .20), n3=(2, 0, a * .20), n4=(6, 0, a * .16), head=(10 * u + nod, rng.normal(0, 2), a * .24)); off = {}
    for l, d in zip(("FL", "FR", "HL", "HR"), q["legs"]): p = h.sole(l); off[l] = np.array([p[0] + rng.normal(0, .012), p[1] + d])
    gz = {l: G_(*(c + M @ np.array([*(p * sz), 0]))[:2]) for l, p in off.items()}; base = (gz["FL"] + gz["FR"] + gz["HL"] + gz["HR"]) / 4
    if place: return sz, M, c, base
    pitch = math.atan2((gz["HL"] + gz["HR"]) / 2 - (gz["FL"] + gz["FR"]) / 2, 1.28) * .6; h.R0 = FH.E(-math.degrees(pitch) * -1); h.root = np.array([0, 0, -.004]); h.fk(); return h, off, gz, base, c, M


def one(k, out):
    import bpy, json, time, folk_lib as L, folk_horse as FH, folk_tack as TK, folk_ride as RI, folk_mats as MT, ground; from folk_human import unit
    t0 = time.time(); S = L.new(); q = R[k]; FH.use(q.get("build", "old")); G_ = flat if q.get("free") else ground.height; b = FH.base(); h = FH.Horse(); a, u, nod = q["look"]; sz = q["size"]; rng = np.random.default_rng(k); c, M = spot(k); c = c + M @ np.array([0, .62, 0])          # c was under the rider's hat: front hooves are nearer to us
    h.set(n1=(-13 * u, 0, a * .20), n2=(-9 * u, 0, a * .20), n3=(2, 0, a * .20), n4=(6, 0, a * .16), head=(10 * u + nod, rng.normal(0, 2), a * .24)); off = {}
    for l, d in zip(("FL", "FR", "HL", "HR"), q["legs"]): p = h.sole(l); off[l] = np.array([p[0] + rng.normal(0, .012), p[1] + d])
    gz = {l: G_(*(c + M @ np.array([*(p * sz), 0]))[:2]) for l, p in off.items()}; base = (gz["FL"] + gz["FR"] + gz["HL"] + gz["HR"]) / 4; pitch = math.atan2((gz["HL"] + gz["HR"]) / 2 - (gz["FL"] + gz["FR"]) / 2, 1.28) * .6; h.R0 = FH.E(-math.degrees(pitch) * -1); h.root = np.array([0, 0, -.004]); h.fk()
    for l, p in off.items():
        e = h.plant(l, p, (gz[l] - base) / sz) if l != q.get("rest") else h.plant(l, p + [0, -.10], (gz[l] - base) / sz, tilt=FH.E(33), lift=.033); print("hoof", l, "off by %.1f mm" % (e * 1000), "ground %.3f" % (gz[l] - base))
    if "man" not in q:                                                 # a horse in harness, nobody on it
        hv = h.points(); T = TK.tree(hv, b["F"]); mt = MT.tack(); mt.update(horse=MT.horse(), mane=MT.hair(), collar=MT.leather("folk_collar", (.030, .017, .010), .55, .5, dirt=.4), strap=MT.leather("folk_harness", (.020, .012, .008), .5, .4)); names = list(mt); col = bpy.data.collections.new(f"folk_1903_{k}"); S.collection.children.link(col); wo = lambda p: (np.asarray(p) * sz) @ M.T + c + [0, 0, base]; pre = f"folk03_{k}_"; put = lambda n, v, F, m_, at=None: L.mesh(pre + n, wo(v), F, [mt[m_]] if isinstance(m_, str) else [mt[i] for i in names], None if isinstance(m_, str) else [names.index(i) for i in m_], None, at, col=col); cc = FH.coat(*q["coat"]); put("horse", hv, b["F"], "horse", dict(col=cc[0], rough=cc[1], mark=cc[3], hoof=cc[2].astype(np.float32), rest=b["v"], flow=FH.flow())); w = TK.headgear().moved(h.G[22], b["h"][22], h.P[22]).get(); put("bridle", w[0], w[1], w[2], dict(shade=w[3]))
        for n, v, F, m_ in TK.harness(h, T): put(n, v, F, m_)
        for n, p in TK.mane(h, T, q["mane"][0], q["mane"][1], k, forelock=.2).items(): L.curves(pre + n, wo(p.reshape(-1, 3)).reshape(p.shape), np.linspace(.00055, .00015, p.shape[1]), mt["mane"], col, dict(lock=TK.LOCK[n]) if n in TK.LOCK else None)
        for s_ in "LR": col["bit" + s_] = [float(x) for x in wo(h.G[22] @ (TK._t["bit" + s_] - b["h"][22]) + h.P[22])]
        L.save(out); print("BUILT horse", k, round(time.time() - t0, 1), "s"); return
    h.size = 1.0; hv = h.points(); T = TK.tree(hv, b["F"]); sa, z = TK.saddle(); sa.moved(h.G[4], b["h"][4], h.P[4]); sq = sa.get(); m = dict(q["man"]); m.setdefault("seed", 100 + k); m["body"] = {"squint": .30, **m["body"]}; m["body"]["height"] /= sz; m["body"]["muscle"] = .5 + (m["body"]["muscle"] - .5) * .35; m["body"]["weight"] = .43 + (m["body"]["weight"] - .5) * .5
    P, st, hu, S0 = RI.build(h, m, z, [(hv, b["F"].tolist()), (sq[0], sq[1])], f"r{k}"); print("MAN", m["say"], round(time.time() - t0, 1), flush=True); mt = MT.army(k, m)
    if "paint" in m:                                                   # the painted skin and its own map
        import folk_face as FC; i_ = [x[0] for x in P].index("skin"); uv2, files = FC.paint(hu, k, m["paint"], hu.skin_u, P[i_][2], P[i_][5]); mt["skin"] = FC.skin(f"folk_face_{k}", MT.skin_file(m.get("face") or MT.FACES[k % 10 - 1]), files, m.get("tan") or 1., mul=tuple(a_ * b_ for a_, b_ in zip((.405, .280, .200), m.get("tone", (1, 1, 1)))), hair=m["hc"] if "hc" in m else (.03, .02, .012)); w_ = hu.b["W"][:13380][hu.skin_u]; P[i_][4]["weath"] = (w_[:, [i for i, n in enumerate(hu.N) if n.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]].sum(1) + .55 * w_[:, [hu.I["lowerarm_l"], hu.I["lowerarm_r"]]].sum(1)).clip(0, 1); mt["eyeball"] = FC.eyeball(f"folk_ball_{k}", [(.07, .042, .022), (.06, .075, .085), (.055, .034, .018), (.045, .028, .016), (.07, .080, .070)][k % 5])
    names = list(mt); col = bpy.data.collections.new(f"folk_1913_{k}" if k < 20 else f"folk_1903_{k}"); S.collection.children.link(col); wo = lambda p: (np.asarray(p) * sz) @ M.T + c + [0, 0, base]; pre = f"folk13_{k}_" if k < 20 else f"folk03_{k}_"
    def put(n, v, F, mat, at=None, uv=None):
        o = L.mesh(pre + n, wo(v), F, [mt[mat]] if isinstance(mat, str) else [mt[i] for i in names], None if isinstance(mat, str) else [names.index(i) for i in mat], uv, at, col=col); return o
    cc = FH.coat(*q["coat"]); put("horse", hv, b["F"], "horse", dict(col=cc[0], rough=cc[1], mark=cc[3], hoof=cc[2].astype(np.float32), rest=b["v"], flow=FH.flow())); g = TK.headgear().moved(h.G[22], b["h"][22], h.P[22])
    for n, B in (("bridle", g), ("saddle", sa)): w = B.get(); put(n, w[0], w[1], w[2], dict(shade=w[3]))
    for n, v, F, mm, at, uv in P:
        o = put(n, v, F, mm, at, uv)
        if n == "skin" and "paint" in m: FC.add_uv(o, uv2)
        if n in ("skin", "gloves", "shoes") or (n in ("shirt", "breeches")): x = o.modifiers.new("s", "SUBSURF"); x.levels = 0; x.render_levels = 1
        if n in ("shirt", "breeches"): x = o.modifiers.new("t", "SOLIDIFY"); x.thickness = .0016; x.offset = 1
    H_ = lambda p: wo(p.reshape(-1, 3)).reshape(p.shape)
    if k == 6:                                                         # the man who did not keep still: second pose of neck and head as a shape key "moves" (0 = shutter opens, 1 = shutter closes)
        i, nk, hd = hu.I["head"], m["neck"], m["head"]; Ga, Pa = hu.G[i].copy(), hu.P[i].copy(); X0 = {"skin": P[[x[0] for x in P].index("skin")][1], "eyes": P[[x[0] for x in P].index("eyes")][1], "hat": P[[x[0] for x in P].index("hat")][1]}; T0 = hu.mats(); poses = []
        for g in (-1, 1): hu.set(neck_01=(-4 + nk[0], nk[1] + 7.2 * g, nk[2] + .7 * g), head=(hd[0] - 1 * g, hd[1] + .4 * g, hd[2] + 1. * g)); poses.append((hu.G[i].copy(), hu.P[i].copy(), hu.mats()))
        def moved(n, x, q):
            G, p, A = poses[q]
            if n != "skin": return ((x - Pa) @ Ga) @ G.T + p
            W = hu.b["W"][:13380][hu.skin_u]; f = lambda A_: (lambda q_: np.einsum("nij,nj->ni", q_[..., :3], hu.v0[hu.skin_u]) + q_[..., 3])(np.einsum("nb,bij->nij", W, A_)); return x + f(A) - f(T0)
        def keyed(o, a, b_):
            o.data.vertices.foreach_set("co", wo(a).astype(np.float32).ravel()); o.shape_key_add(name="Basis", from_mix=False); q_ = o.shape_key_add(name="moves", from_mix=False); q_.data.foreach_set("co", wo(b_).astype(np.float32).ravel()); q_.value = .5; o.cycles.motion_steps = 3; o["moves"] = 1
        for n, x in X0.items(): keyed(bpy.data.objects[pre + n], moved(n, x, 0), moved(n, x, 1))
        print("HAT of the sixth moves %.1f cm, head turns %.1f deg" % (np.linalg.norm(moved("hat", X0["hat"], 1) - moved("hat", X0["hat"], 0), axis=1).max() * 100, math.degrees(math.acos((np.trace(poses[1][0] @ poses[0][0].T) - 1) / 2))))
        for n in list(st):                                             # hair as thin strips, curves cannot carry shape keys
            p = st.pop(n); q_ = p.shape[1]; e = np.cross(np.gradient(p, axis=1), p - Pa); e = unit(e) * np.linspace(.00016, .00006, q_)[None, :, None]; x = np.stack([p - e, p + e], 2).reshape(-1, 3); F_ = [[s_ * q_ * 2 + a * 2, s_ * q_ * 2 + a * 2 + 1, s_ * q_ * 2 + a * 2 + 3, s_ * q_ * 2 + a * 2 + 2] for s_ in range(len(p)) for a in range(q_ - 1)]; keyed(L.mesh(pre + "man_" + n, wo(x), F_, [mt["manhair"]], None, None, None, col=col), moved("h", x, 0), moved("h", x, 1))
    for n, p in st.items(): L.curves(pre + "man_" + n, H_(p), np.linspace(.00012, .00005, p.shape[1]) * (1.4 if n == "mous" else (.75 if "paint" in m else 1.25) if n in ("brow", "lash") and NEW else 1), mt["browhair" if n == "brow" and "paint" in m else "manhair"], col)
    for s_, q_ in ((1, "l"), (-1, "r")):
        i, j = hu.I["foot_" + q_], hu.I["ball_" + q_]; G = hu.G[i]; r0 = unit((hu.J[j] - hu.J[i]) * [1, 1, 0]); up = unit(unit(hu.P[hu.I["calf_" + q_]] - hu.P[i]) * .85 + np.array([-s_ * .10, .10, .6])); Hd, top = (TK.hood if q["hood"] else TK.stirrup)(*((hu.P[j] - G[:, 2] * .030, up, G @ r0) + ((s_,) if q["hood"] else ()))); w = Hd.get(); w = (w[0], w[1], ["hoodlight" if q["hood"] == 2 and x == "hood" else x for x in w[2]], w[3]); put("stirrup", w[0], w[1], w[2], dict(shade=w[3]))
        knee = hu.P[hu.I["calf_" + q_]]; sb = h.G[4] @ (TK.body_point(-.17, s_ * 38, .040)[0] - b["h"][4]) + h.P[4]; ank = hu.P[i]; pv = [x for x in P if x[0] == "breeches"][0]; lg = [x for x in P if x[0] == "legging"][0 if s_ > 0 else 1]; TS = [T, TK.tree(sq[0], sq[1]), TK.tree(pv[1], pv[2]), TK.tree(lg[1], lg[2])]; p = TK.smooth([top, ank * .55 + knee * .45 + [-s_ * .05, -.075, 0], knee + [-s_ * .06, -.08, .03], sb], 30)
        for _ in range(14):
            for T_ in TS:
                for j_ in range(1, 29):
                    c_, m_, d_ = TK.near(T_, p[j_]); g_ = (p[j_] - c_) @ m_
                    if d_ < .09 and g_ < .007: p[j_] += m_ * (.007 - g_)
            p[1:-1] = p[1:-1] * .3 + (p[:-2] + p[2:]) * .35; n = np.tile(np.array([s_, 0, .2]), (len(p), 1)); w = TK.ribbon(p, n, .030, .004); put("leather", w[0], w[1], "leather")
        bit = h.G[22] @ (TK._t["bit" + q_.upper()] - b["h"][22]) + h.P[22]; hd = hu.P[hu.I["middle_01_" + ("l" if s_ > 0 else "r")]] * .5 + hu.P[hu.I["middle_02_" + ("l" if s_ > 0 else "r")]] * .5; p = TK.hang(bit, hd, q.get("slack", .13) + .06 * rng.random(), 44, [T]); w = TK.ribbon(p, np.tile([s_, 0, .0], (len(p), 1)), .015, .003); put("rein", w[0], w[1], "leather")
    A = TK.mane(h, T, q["mane"][0], q["mane"][1], k, forelock=q.get("forelock", .22))
    for n, p in A.items(): L.curves(pre + n, H_(p), np.linspace(.00055, .00015, p.shape[1]), mt["mane"], col, dict(lock=TK.LOCK[n]) if n in TK.LOCK else None)
    hm = np.eye(4); i = hu.I["head"]; col["neck"] = [float(x) for x in wo(hu.P[hu.I["neck_01"]])]; col["head"] = [float(x) for x in wo(hu.P[i])]
    L.save(out); import resource; print("BUILT", k, round(time.time() - t0, 1), "s", os.path.getsize(out) // 1000, "kB, most memory %.1f GB" % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))


def sixth(frame, shutter=.5, scene=None):
    """the sixth man moves head and hat while the shutter is open: keys around this frame (blur centred on the frame, `shutter` in frames). For the still of 1913 only; without it he sits still in the middle of his movement"""
    import bpy
    for o in bpy.data.objects:
        if not (o.name.startswith("folk13_6_") and o.type == "MESH" and o.data.shape_keys): continue
        q = o.data.shape_keys.key_blocks["moves"]; o.data.shape_keys.animation_data_clear()
        for f, v in ((-.5, 0.), (-.22, .10), (.10, .72), (.5, 1.)): q.value = v; q.keyframe_insert("value", frame=frame + f * shutter)
        o.cycles.use_motion_blur = o.cycles.use_deform_motion = True; o.cycles.motion_steps = 3


def all_(out, ks=range(1, 10), name="folk_1913"):
    import bpy, folk_lib as L, folk_mats as MT
    S = L.new(); C = bpy.data.collections.new(name); S.collection.children.link(C)
    for k in ks:
        f = OUT % k
        if not os.path.exists(f): print("missing", k); continue
        with bpy.data.libraries.load(f) as (a, b): b.collections = [f"{name}_{k}"]
        C.children.link(b.collections[0])
        for m in bpy.data.materials:
            if "|" not in m.name: m.name = "old|" + m.name            # L.M() throws away what has the same name
        mt = {m.name.split(".")[0]: m for m in (MT.army(k, R[k]["man"]).values() if "man" in R[k] else [MT.horse(), MT.hair()])}      # materials as src/folk_mats.py has them now
        for o in b.collections[0].all_objects:
            if o.name.endswith("_horse") and not o.data.attributes.get("hoof"):          # built before the hooves had their own grey
                import folk_horse as FH; h_ = (FH.base()["part"] == 1).astype(np.float32); assert len(h_) == len(o.data.vertices); o.data.attributes.new("hoof", "FLOAT", "POINT").data.foreach_set("value", h_)
            for i, m in enumerate(o.data.materials if o.data else []):
                n = m.name.split("|")[-1].split(".")[0] if m else ""
                if n in mt: o.data.materials[i] = mt[n]
                elif "man" in R[k] and not n.startswith(("folk_face", "folk_ball")): print("no material for", o.name, n)
        for m in mt.values(): m.name = f"r{k}|" + m.name.split("|")[-1]
    for m in list(bpy.data.materials):
        if m.name.startswith("old|") and not m.users: bpy.data.materials.remove(m)
    seen = {}                                                          # one copy of every material
    for m in list(bpy.data.materials):
        n = m.name.split("|")[-1].split(".")[0]
        if n in seen: m.user_remap(seen[n]); bpy.data.materials.remove(m)
        else: seen[n] = m
    for n, m in seen.items(): m.name = n
    tri = sum(len(o.data.polygons) for o in C.all_objects if o.type == "MESH"); print("ALL", len(C.all_objects), "objects", tri, "faces"); L.save(out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "one":
        for k in a[1:]: one(int(k), OUT % int(k))
    elif a[0] == "team": all_(a[1] if len(a) > 1 else "/root/work/holdstill/share/folk_1903.blend", (21, 22, 31, 32, 33, 34), "folk_1903")
    else: all_(a[1] if len(a) > 1 else "/root/work/holdstill/share/folk_1913.blend")
