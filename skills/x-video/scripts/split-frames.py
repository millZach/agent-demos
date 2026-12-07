#!/usr/bin/env python3
"""Split a final render between `<build-host>` and the laptop so both finish together.

Usage:
  split-frames.py --sections "1-514:20.5:23.6,515-529:6.5:7,530-804:19:20.5" [--cuts 514,570]

Each section is <first>-<last>:<host seconds per frame>:<laptop seconds per frame>.
Leave the laptop figure out (1-514:20.5) and give --laptop-ratio R instead: the laptop
then takes R times the build host's seconds (default 1.15).
--cuts lists the last frame before each camera cut.

Prints the balanced split (any frame may be the seam) and the best split whose seam is a
camera cut, each both ways round, with how long each machine works. A seam at a cut can
never show; a seam inside a shot can show as a small change in grain.
"""
import argparse


def hms(s):
    s = int(round(s))
    return "%dh%02dm" % (s // 3600, (s % 3600) // 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sections", required=True)
    ap.add_argument("--cuts", default="")
    ap.add_argument("--laptop-ratio", type=float, default=1.15)
    a = ap.parse_args()

    host, laptop = {}, {}
    for part in a.sections.split(","):
        rng, *spf = part.strip().split(":")
        first, last = (int(x) for x in rng.split("-"))
        f = float(spf[0])
        l = float(spf[1]) if len(spf) > 1 else f * a.laptop_ratio
        for n in range(first, last + 1):
            host[n], laptop[n] = f, l
    frames = sorted(host)
    lo, hi = frames[0], frames[-1]
    if frames != list(range(lo, hi + 1)):
        raise SystemExit("FAILED: the sections leave a gap between frames %d and %d" % (lo, hi))

    def plan(seam, host_first):
        head = range(lo, seam + 1)
        tail = range(seam + 1, hi + 1)
        f_rng, l_rng = (head, tail) if host_first else (tail, head)
        tf = sum(host[n] for n in f_rng)
        tl = sum(laptop[n] for n in l_rng)
        return max(tf, tl), tf, tl, f_rng, l_rng

    def best(seams):
        return min((plan(s, ff) + (s,) for s in seams for ff in (True, False)), key=lambda p: p[0])

    def show(label, p):
        total, tf, tl, f_rng, l_rng, seam = p
        print("%s: seam %d/%d" % (label, seam, seam + 1))
        print("  host   %d-%d  %s" % (f_rng[0], f_rng[-1], hms(tf)))
        print("  laptop %d-%d  %s" % (l_rng[0], l_rng[-1], hms(tl)))
        print("  both done after %s" % hms(total))

    alone = sum(host.values())
    print("`<build-host>` alone: %d-%d  %s" % (lo, hi, hms(alone)))
    balanced = best(range(lo, hi))
    show("BALANCED", balanced)
    cuts = [int(c) for c in a.cuts.split(",") if c.strip()]
    cuts = [c for c in cuts if lo <= c < hi]
    if cuts:
        at_cut = best(cuts)
        show("AT A CUT", at_cut)
        print("the cut costs %s more than the balanced split" % hms(at_cut[0] - balanced[0]))


if __name__ == "__main__":
    main()
