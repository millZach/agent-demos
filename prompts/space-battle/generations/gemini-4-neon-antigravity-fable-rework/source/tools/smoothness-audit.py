#!/usr/bin/env python3
"""Frame-to-frame motion smoothness audit for a rendered video.

Usage: python3 tools/smoothness-audit.py <video.mp4> [--json out.json] [--cuts f1,f2,...]
           [--holds a-b,...] [--camera track.json] [--quiet]

Decodes the video to small grayscale frames and measures, for every consecutive pair:
  * mad      mean absolute pixel difference (0..255)
  * dx, dy   global image translation in source pixels, by phase correlation

From those series it reports:
  * duplicate frames   mad below the noise floor (a frozen/repeated frame)
  * stutter frames     a frame pair whose change collapses or spikes against its neighbours
                       inside a shot (the signature of a dropped or doubled simulation step)
  * cuts               hard scene changes (detected, or supplied with --cuts as first-frame indices)
  * luminance events   frames where overall brightness steps (an explosion, a beam, a flash cut).
                       They are listed, and are not stutter: a stutter leaves brightness alone.
  * camera jerk        frame-to-frame change of the global motion vector (px/frame^2),
                       i.e. how abruptly the picture's apparent velocity changes

With --camera (the per-frame camera pose written by `tools/record-film.mjs --camera`) it also audits
the camera itself, which is the ground truth for "did the camera jump": per shot, the camera's
angular speed and angular acceleration, and any frame where its position or aim steps.
Exit code is 0 when there are no duplicates, stutters or camera jumps, 1 otherwise.
"""
import argparse
import json
import subprocess
import sys

import numpy as np

W, H = 216, 270  # analysis size (1/5 of 1080x1350); keeps RAM tiny


def probe(path):
    out = subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
         'stream=width,height,r_frame_rate,avg_frame_rate,nb_frames', '-of', 'json', path])
    return json.loads(out)['streams'][0]


def frames(path):
    proc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W}:{H}:flags=area,format=gray',
         '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    n = W * H
    while True:
        buf = proc.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, dtype=np.uint8).reshape(H, W).astype(np.float32)
    proc.wait()


_win = None


def phase_shift(a, b):
    """Global translation (dx, dy) of b relative to a, in analysis pixels, plus peak strength."""
    global _win
    if _win is None:
        _win = np.outer(np.hanning(H), np.hanning(W)).astype(np.float32)
    fa = np.fft.rfft2((a - a.mean()) * _win)
    fb = np.fft.rfft2((b - b.mean()) * _win)
    cross = fa * np.conj(fb)
    cross /= np.abs(cross) + 1e-6
    corr = np.fft.irfft2(cross, s=(H, W))
    idx = int(np.argmax(corr))
    py, px = divmod(idx, W)
    peak = float(corr[py, px])

    def refine(c_m, c_0, c_p):
        d = c_m - 2 * c_0 + c_p
        return 0.0 if abs(d) < 1e-9 else 0.5 * (c_m - c_p) / d

    sx = refine(corr[py, (px - 1) % W], peak, corr[py, (px + 1) % W])
    sy = refine(corr[(py - 1) % H, px], peak, corr[(py + 1) % H, px])
    dx = px + sx
    dy = py + sy
    if dx > W / 2:
        dx -= W
    if dy > H / 2:
        dy -= H
    return -dx, -dy, peak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--json')
    ap.add_argument('--cuts', default='', help='comma list of first-frame indices of each new shot')
    ap.add_argument('--holds', default='', help='comma list of a-b frame ranges that are intentionally static')
    ap.add_argument('--camera', default='', help='camera track JSON from tools/record-film.mjs --camera')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()

    info = probe(args.video)
    scale = info['width'] / W
    mad, dxs, dys, peaks = [0.0], [0.0], [0.0], [1.0]
    lum = []
    prev = None
    count = 0
    for f in frames(args.video):
        lum.append(float(f.mean()))
        if prev is not None:
            mad.append(float(np.abs(f - prev).mean()))
            dx, dy, pk = phase_shift(prev, f)
            dxs.append(dx * scale)
            dys.append(dy * scale)
            peaks.append(pk)
        prev = f
        count += 1
    mad = np.array(mad)
    dxs = np.array(dxs)
    dys = np.array(dys)
    peaks = np.array(peaks)

    holds = []
    for part in filter(None, args.holds.split(',')):
        a, b = part.split('-')
        holds.append((int(a), int(b)))

    def in_hold(i):
        return any(a <= i <= b for a, b in holds)

    # --- cuts -------------------------------------------------------------
    if args.cuts:
        cuts = sorted(int(c) for c in args.cuts.split(',') if c)
    else:
        cuts = []
        for i in range(2, count - 1):
            local = np.median(mad[max(1, i - 6):i])
            after = np.median(mad[i + 1:min(count, i + 7)]) if i + 1 < count else local
            base = max(local, after, 0.6)
            if mad[i] > 9.0 and mad[i] > 4.0 * base and peaks[i] < 0.12:
                cuts.append(i)
    cut_set = set(cuts)
    bounds = [0] + cuts + [count]
    shots = [(bounds[k], bounds[k + 1]) for k in range(len(bounds) - 1) if bounds[k + 1] > bounds[k]]

    # --- luminance events --------------------------------------------------
    # A step in overall brightness is a lighting event (a blast, a beam, a flash cut), not a timing
    # fault: a doubled or dropped frame moves the picture, it does not relight it.
    lum = np.array(lum)
    dl = np.abs(np.diff(lum, prepend=lum[0]))
    lum_events = set()
    lum_list = []
    for s, e in shots:
        for i in range(s + 1, e):
            base = float(np.median(dl[max(s + 1, i - 8):i])) if i > s + 1 else 0.0
            if dl[i] > max(2.5, 5.0 * base):
                lum_list.append({'frame': i, 'sec': round(i / 60, 3), 'deltaLuma': round(float(dl[i]), 2)})
                # The frames just before and after a blast are part of it: its light is already
                # arriving through the shutter before the step, and it decays after.
                for j in range(i - 2, i + 6):
                    lum_events.add(j)

    # --- duplicates & stutter --------------------------------------------
    DUP = 0.02
    # Below this much frame-to-frame change the picture is all but still, and a ratio between two
    # near-zero numbers means nothing; true repeats there are still caught as duplicates.
    QUIET = 1.5
    duplicates, stutters = [], []
    for s, e in shots:
        for i in range(s + 1, e):
            if in_hold(i):
                continue
            if mad[i] < DUP:
                duplicates.append(i)
                continue
            if i in lum_events:
                continue
            lo, hi = max(s + 1, i - 4), min(e, i + 5)
            neigh = np.array([mad[j] for j in range(lo, hi) if j != i and j not in lum_events])
            if len(neigh) < 4:
                continue
            med = float(np.median(neigh))
            if med < QUIET:
                continue
            ratio = mad[i] / med
            if ratio < 0.33 or ratio > 3.0:
                stutters.append({'frame': i, 'mad': round(float(mad[i]), 3), 'neighbourMedian': round(med, 3),
                                 'ratio': round(float(ratio), 3)})

    # --- the camera itself ---------------------------------------------------
    camera = None
    camera_jumps = []
    if args.camera:
        with open(args.camera) as fh:
            track = json.load(fh)['track']
        pos = np.array([t['pos'] for t in track], dtype=np.float64)
        quat = np.array([t['quat'] for t in track], dtype=np.float64)
        fov = np.array([t['fov'] for t in track], dtype=np.float64)

        def rot_step(a, b):
            """Rotation from orientation a to b as a rotation vector in degrees (camera frame)."""
            # q = conj(a) * b
            ax, ay, az, aw = -a[0], -a[1], -a[2], a[3]
            bx, by, bz, bw = b
            x = aw * bx + ax * bw + ay * bz - az * by
            y = aw * by - ax * bz + ay * bw + az * bx
            z = aw * bz + ax * by - ay * bx + az * bw
            w = aw * bw - ax * bx - ay * by - az * bz
            if w < 0:
                x, y, z, w = -x, -y, -z, -w
            n = np.sqrt(x * x + y * y + z * z)
            if n < 1e-12:
                return np.zeros(3)
            ang = 2 * np.arctan2(n, w)
            return np.degrees(ang) * np.array([x, y, z]) / n

        cam_shots = []
        # An aim that swings this much harder from one frame to the next than the frames either
        # side of it is a jump. Planned impact shake peaks near 2 deg/frame^2.
        ACC_LIMIT = 4.0
        for s, e in shots:
            if e - s < 4 or e > len(pos):
                continue
            omega = np.array([rot_step(quat[i - 1], quat[i]) for i in range(s + 1, e)])
            alpha = np.linalg.norm(np.diff(omega, axis=0), axis=1)
            vel = np.diff(pos[s:e], axis=0)
            acc = np.linalg.norm(np.diff(vel, axis=0), axis=1)
            speed = np.linalg.norm(vel, axis=1)
            dfov = np.abs(np.diff(fov[s:e]))
            jumps = []
            for k in range(len(alpha)):
                i = s + 2 + k
                local = np.median(alpha[max(0, k - 6):k + 7])
                if alpha[k] > ACC_LIMIT and alpha[k] > 6 * max(local, 0.05):
                    jumps.append({'frame': i, 'kind': 'aim', 'degPerFrame2': round(float(alpha[k]), 3)})
            for k in range(len(acc)):
                i = s + 2 + k
                local = np.median(acc[max(0, k - 6):k + 7])
                ref = max(float(np.median(speed[max(0, k - 6):k + 7])), 1e-6)
                # A position step: acceleration many times its neighbours and a real fraction of the speed.
                if acc[k] > 8 * max(local, 1e-6) and acc[k] > 0.5 * ref and acc[k] > 0.05:
                    jumps.append({'frame': i, 'kind': 'position', 'unitsPerFrame2': round(float(acc[k]), 4),
                                  'speedUnitsPerFrame': round(ref, 4)})
            camera_jumps.extend(jumps)
            ang_speed = np.linalg.norm(omega, axis=1)
            cam_shots.append({
                'startFrame': s, 'endFrame': e - 1,
                'angSpeedDegPerFrame': {'mean': round(float(ang_speed.mean()), 4), 'max': round(float(ang_speed.max()), 4)},
                'angAccelDegPerFrame2': {'p50': round(float(np.percentile(alpha, 50)), 4),
                                         'p95': round(float(np.percentile(alpha, 95)), 4),
                                         'max': round(float(alpha.max()), 4)},
                'speedUnitsPerFrame': {'mean': round(float(speed.mean()), 4), 'max': round(float(speed.max()), 4)},
                'accelUnitsPerFrame2': {'p95': round(float(np.percentile(acc, 95)), 4), 'max': round(float(acc.max()), 4)},
                'fovStepDegMax': round(float(dfov.max()), 4),
                'jumps': len(jumps),
            })
        camera = {'accLimitDegPerFrame2': ACC_LIMIT, 'shots': cam_shots, 'jumps': camera_jumps}

    # --- camera jerk ------------------------------------------------------
    per_shot = []
    all_jerk = []
    for s, e in shots:
        idx = [i for i in range(s + 1, e) if peaks[i] > 0.05]
        vx = dxs[s + 1:e]
        vy = dys[s + 1:e]
        ok = peaks[s + 1:e] > 0.05
        jerk = []
        for k in range(1, len(vx)):
            if ok[k] and ok[k - 1]:
                jerk.append(float(np.hypot(vx[k] - vx[k - 1], vy[k] - vy[k - 1])))
        jerk = np.array(jerk) if jerk else np.zeros(1)
        all_jerk.extend(jerk.tolist())
        speed = np.hypot(vx, vy) if len(vx) else np.zeros(1)
        per_shot.append({
            'startFrame': s, 'endFrame': e - 1, 'frames': e - s,
            'startSec': round(s / 60, 3), 'durationSec': round((e - s) / 60, 3),
            'madMean': round(float(mad[s + 1:e].mean()) if e - s > 1 else 0.0, 3),
            'globalSpeedPxMean': round(float(speed.mean()), 2),
            'globalSpeedPxMax': round(float(speed.max()), 2),
            'jerkPxP50': round(float(np.percentile(jerk, 50)), 2),
            'jerkPxP95': round(float(np.percentile(jerk, 95)), 2),
            'jerkPxMax': round(float(jerk.max()), 2),
            'trackedPairs': len(idx),
        })
    all_jerk = np.array(all_jerk) if all_jerk else np.zeros(1)

    report = {
        'video': args.video,
        'frames': count,
        'frameRate': info.get('r_frame_rate'),
        'avgFrameRate': info.get('avg_frame_rate'),
        'cuts': cuts,
        'shots': per_shot,
        'duplicateFrames': duplicates,
        'stutterFrames': stutters,
        'luminanceEvents': lum_list,
        'camera': camera,
        'jerkPx': {
            'p50': round(float(np.percentile(all_jerk, 50)), 2),
            'p95': round(float(np.percentile(all_jerk, 95)), 2),
            'p99': round(float(np.percentile(all_jerk, 99)), 2),
            'max': round(float(all_jerk.max()), 2),
        },
        'verdict': 'PASS' if not duplicates and not stutters and not camera_jumps else 'FAIL',
    }
    if args.json:
        with open(args.json, 'w') as fh:
            json.dump({**report, 'series': {'mad': [round(float(v), 3) for v in mad],
                                            'dx': [round(float(v), 2) for v in dxs],
                                            'dy': [round(float(v), 2) for v in dys],
                                            'peak': [round(float(v), 3) for v in peaks]}}, fh)
    if not args.quiet:
        print(f"frames={count} rate={info.get('r_frame_rate')} avg={info.get('avg_frame_rate')}")
        print(f"cuts ({len(cuts)}): {cuts}")
        print(f"duplicate frames ({len(duplicates)}): {duplicates[:60]}")
        print(f"stutter frames ({len(stutters)}):")
        for st in stutters[:80]:
            print(f"   f{st['frame']} ({st['frame'] / 60:.3f}s) mad={st['mad']} vs {st['neighbourMedian']} ratio={st['ratio']}")
        print(f"luminance events ({len(lum_list)}): " + ', '.join(f"f{ev['frame']}" for ev in lum_list[:60]))
        if camera:
            print(f"camera jumps ({len(camera_jumps)}): {camera_jumps[:20]}")
            for sh in camera['shots']:
                print(f"   cam f{sh['startFrame']:>4}-{sh['endFrame']:<4} turn mean/max={sh['angSpeedDegPerFrame']['mean']}/{sh['angSpeedDegPerFrame']['max']} deg/f  "
                      f"turn accel p50/p95/max={sh['angAccelDegPerFrame2']['p50']}/{sh['angAccelDegPerFrame2']['p95']}/{sh['angAccelDegPerFrame2']['max']} deg/f^2  "
                      f"fov step max={sh['fovStepDegMax']} deg")
        print('shots:')
        for sh in per_shot:
            print(f"   f{sh['startFrame']:>4}-{sh['endFrame']:<4} {sh['durationSec']:>5.2f}s  mad={sh['madMean']:<6} "
                  f"speed mean/max={sh['globalSpeedPxMean']}/{sh['globalSpeedPxMax']} px/f  "
                  f"jerk p50/p95/max={sh['jerkPxP50']}/{sh['jerkPxP95']}/{sh['jerkPxMax']} px/f^2")
        print(f"jerk overall: {report['jerkPx']}")
        print(f"verdict: {report['verdict']}")
    sys.exit(0 if report['verdict'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
