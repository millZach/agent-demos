"""Makes the two people for one moment: pose out of a recording, clothes sewn and simulated on the moving body. Runs without Blender.
  people/py/bin/python src/people_make.py pose <haul|home>            -> people/tmp/pose_<moment>.npz   (head, hands, feet and sticks; a body is never drawn undressed)
Recordings: see POSES. World numbers: deck z = 7.7, balcony x 12.6..17, y -3.6..-1.4."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_body as B, people_human as H
from people_human import unit
ROOT = os.environ.get('ATEASE', '/work/atease'); OUT = ROOT + '/people'

# the rope: off the wheel on the muzzle, round a small wheel on a pole at the corner of the balcony, to her hands
W2 = np.array([11.935, -1.50, 8.985])
ROPE = np.array([[11.875, -.60, 9.0], [11.872, -1.46, 8.985], [11.895, -1.552, 8.985], [11.965, -1.565, 8.983]])
HAND_R, HAND_L = np.array([12.33, -1.755, 8.925]), np.array([12.52, -1.840, 8.880])
HERON_EYE, OX_EYE = np.array([-26., -6, 26]), np.array([19.5, 7, 21.5])
LIFT = [.055]                                                           # the left elbow a little higher, it must clear the rail
T = {}                                                                  # other moments to try: python people_make.py pose haul w=15_06@13.2


def moment(k, rec, t): return T[k] if k in T else (rec, t)


def woman_haul(h):
    p = B.Place(12.93, -2.05, -112)                                      # looks to -X and a little to +Y
    s = B.Pose(h, 'woman', *moment('w', '15_06', 24.6))
    s.add(neck_01=(-4, 0, 0)); s.stand()
    d = p.dir(ROPE[-1] - HAND_L)
    s.grip('r', p.inn(HAND_R), d, curl=(.80, .84, .87, .9)); s.grip('l', p.inn(HAND_L), d, curl=(.80, .84, .87, .9), lift=LIFT[0])
    s.look(p.inn([12.1, -1.4, 8.80]), .4); return s, p


def child_haul(h):
    p = B.Place(13.17, -2.69, -118)
    s = B.Pose(h, 'child', *moment('c', '14_10', 6.0)); s.stand(); h.curl('l', (.22, .30, .36, .42), .35)
    s.rest_hand('r', p.inn([13.13, -2.42, 8.69]), p.dir([.1, .35, -1]), bias=(0, 0, .1), curl=(.45, .5, .55, .6), thumb=.4)
    s.look(p.inn([12.45, -1.85, 8.92]), .45); return s, p


def woman_home(h):
    p = B.Place(15.33, -2.28, -84)
    s = B.Pose(h, 'woman', *moment('w', '142_07', 13.5)); s.stand(); h.curl('l', (.26, .34, .40, .46), .4); h.curl('r', (.30, .36, .44, .50), .4); s.look(p.inn(HERON_EYE), .5); return s, p


def child_home(h):
    p = B.Place(16.28, -3.45, -118)
    s = B.Pose(h, 'child', *moment('c', '142_19', 4.0)); s.stand(); h.curl('r', (.22, .30, .36, .42), .35)
    s.rest_hand('l', p.inn([15.965, -3.585, 8.50]), p.dir([-.75, -.35, -.2]), bias=(0, 0, .15), curl=.25); s.look(p.inn([14.6, -2.2, 9.7]), .45); return s, p


POSES = dict(haul=dict(woman=woman_haul, child=child_haul), home=dict(woman=woman_home, child=child_home))


def tris(h): return np.array([[f[0], f[i], f[i + 1]] for k, f in enumerate(h.b['F']) if h.b['G'][k] == 'body' for i in range(1, len(f) - 1)], np.int32)


FAT = dict(pelvis=.150, spine=.140, neck=.055, clavicle=.075, upperarm=.052, lowerarm=.042, thigh=.095, calf=.060, foot=.035)


def outline(who, h, p):
    """head, hands and feet as they are, everything else as a dressed-up dummy of round sticks"""
    W = h.b['W'][:13380]; keep = W[:, [i for i, n in enumerate(h.N) if n in ('head',) or n[:4] in ('hand', 'foot', 'ball') or n[:-5] in ('thumb', 'index', 'middle', 'ring', 'pinky')]].sum(1) > .55
    F = tris(h); F = F[keep[F].all(1)]; u, i = np.unique(F, return_inverse=True); S, R = [], []
    for k, n in enumerate(h.N):
        j = h.par[k]; m = h.N[j].split('_')[0] if j >= 0 else ''
        if m in FAT and n.split('_')[0] in ('spine', 'neck', 'head', 'clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot'): S.append((h.P[j], h.P[k])); R.append(FAT[m] * (1 if who == 'woman' else .62))
    return {who + 'body_v': p.out(h.body()[:13380][u]).astype('f4'), who + 'body_f': i.reshape(-1, 3), who + '_sticks': p.out(np.array(S)), who + '_fat': np.array(R)}


def report(who, s):
    h = s.h; v = h.body()[:13380]
    for q in 'lr':
        f = v[h.b['W'][:13380][:, [h.I['foot_' + q], h.I['ball_' + q]]].sum(1) > .5]; print(f'  {who} foot {q}: lowest {f[:, 2].min() * 1000:.1f} mm, at {f.mean(0).round(3)}')
    tk = h.P[h.I['neck_01']] - h.P[h.I['pelvis']]; print(f'  {who} trunk leans %.0f degrees,' % np.degrees(np.arctan2(-tk[1], tk[2])), 'reach', {k: round(float(x), 2) for k, x in getattr(s, 'reach', {}).items()}, 'top of the head %.2f m' % v[:, 2].max(), 'hips %.2f' % h.P[h.I['pelvis']][2])
    for q in 'lr':
        for j, a, b, lim in (('elbow', 'lowerarm_', 'hand_', 150), ('wrist', 'hand_', 'middle_01_', 75), ('knee', 'calf_', 'foot_', 140)):
            i = h.I[a + q]; p = h.P[h.par[i]]; m = h.P[i]; e = h.P[h.I[b + q]]; an = np.degrees(np.arccos(np.clip(unit(m - p) @ unit(e - m), -1, 1))); print(f'    {j}_{q} {an:.0f}', '<- TOO FAR' if an > lim else '', end='')
    print()


if __name__ == '__main__':
    what, mo = sys.argv[1], sys.argv[2]
    if what == 'pose':                                                   # pose <moment> [name w=rec@t c=rec@t]
        D = {}; nm = mo
        for q in sys.argv[3:]:
            if '=' in q: a, b = q.split('='); r, t = b.split('@'); T[a] = (r, float(t))
            else: nm = q
        print(nm, T)
        for who, f in POSES[mo].items():
            h = B.human(who); s, p = f(h); report(who, s); D.update(outline(who, h, p))
        if mo == 'haul': D['rope_line'] = np.concatenate([ROPE, [HAND_R, HAND_L]])
        np.savez(f'{OUT}/tmp/pose_{nm}.npz', **D)
