"""Grass Stains: shared clock. 30 fps, 1440 frames numbered 0..1439. t = frame / 30."""
FPS = 30
FRAMES = 1440
T = dict(                 # seconds
    gust_seen=0.0,        # gust front is already climbing the hill
    ear_turn=1.0,         # one ear turns to the friend's voice ("Okay, whenever you're ready.")
    gust_hits=2.2,        # front reaches the robot at the brow
    look_arm=2.7,
    go=3.9,               # weight tips over the edge
    careful=4.0,
    decide=8.3,           # the moment it could still stop
    fast=9.0,
    trip=19.0,            # foot lands in the hollow
    tumble_end=22.6,      # body has come to rest in the dandelions
    ear_up=26.2, ear2_up=27.2,
    sit_up=28.2, seated=30.4,
    knee=31.4, touch=32.6, rub=34.2, look_fingers=35.2, look_friend=36.6, aperture=37.4,
    look_hill=38.9, again=39.5,
    scramble=40.0, passes_camera=41.6, climbing=43.0, end=48.0)

def f(name): return int(round(T[name] * FPS))
