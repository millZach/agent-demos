"""Turns on a card that other films use too. With CARDLOCK=<file> in the environment the Blender that has everything loaded draws for at most TURN seconds (110), lets go of the card for GAP seconds (12) and queues again; without it there are no turns.
Before every picture it also looks at the disk: with less than LEAST_GB (10) free no new picture is begun, the Blender waits without the card until there is room again.
    turn = turns.Turns(); ... turn.take(); render; turn.done() ... turn.free()"""
import os, shutil, time


class Turns:
    def __init__(s): s.path = os.environ.get('CARDLOCK'); s.f = None; s.longest = 0.; s.waited = 0.; s.most, s.gap = float(os.environ.get('TURN', 110)), float(os.environ.get('GAP', 12)); s.least = float(os.environ.get('LEAST_GB', 10))

    def disk(s):
        t = time.time(); left = lambda: shutil.disk_usage(os.path.dirname(os.path.abspath(__file__))).free / 2**30
        if left() >= s.least: return
        s.free(); print(f'[turn] only {left():.1f} GB of the disk are free, waits', flush=True)
        while left() < s.least + 1: time.sleep(15)
        s.waited += time.time() - t; print(f'[turn] goes on after {time.time() - t:.0f} s, {left():.1f} GB are free', flush=True)

    def take(s):
        s.disk()
        if not s.path: return
        import fcntl
        t = time.time()
        if s.f and t - s.since + 1.1 * s.longest > s.most: s.free(); time.sleep(s.gap)
        if s.f is None: s.f = open(s.path, 'a'); fcntl.flock(s.f, fcntl.LOCK_EX); s.since = time.time(); s.waited += s.since - t; print(f'[turn] mine after {s.since - t:.0f} s, waited {s.waited:.0f} s so far', flush=True)
        s.began = time.time()

    def done(s):
        if s.path: s.longest = max(s.longest * .8, time.time() - s.began)

    def free(s):
        if s.f: s.f.close(); s.f = None
