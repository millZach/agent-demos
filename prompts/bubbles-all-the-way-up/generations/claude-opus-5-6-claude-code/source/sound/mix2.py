"""A2: the music of A exactly as the director chose it (same notes, same players, same conductor, same level), with the new sounds.  python mix2.py   -> out/A2.wav, music_A2.wav, sounds2.wav, phone/A2.mp3, twice_A2.mp3
Only two things happen to the music, both listed in CHANGE: the strings give way by 2 dB while she laughs, and from 48.0 to 52.8 s the two basses that sing the tune one octave higher are 3 dB stronger, so that a small speaker keeps the ground.
Tried and left out: the deepest line doubled one octave higher as well (render2.py). Its E2 lies a third under the tune's G2: a third to twice rougher, and hardly anything more on a phone (web2.py)."""
import sys, json, subprocess, numpy as np
import mix as M
from mix import *
LAUGH = (23.34, 23.98)
CHANGE = [('solo violin', 'yield', -2.), ('violins 2', 'yield', -2.), ('violas', 'yield', -2.), ('handpan near', 'yield', -1.), ('bass high', 'lift', 3.)]
def bend_(a, b, up=.16, dn=.30):
    """0 .. 1 .. 0 : goes there softly before a, comes back after b"""
    t = np.arange(N) / SR; u = np.clip((t - a + up) / up, 0, 1) * np.clip((b + dn - t) / dn, 0, 1); return (u * u * (3 - 2 * u)).astype('f4')
ONLY = curve([(0, 0), (79, 0), (80, 1), (87, 1), (88.2, 0), (96, 0)])[:, None]          # 48.0 .. 52.8 s
def effects2(rooms, near='sounds2_near', far='sounds2_far'):
    """the sounds in their rooms, as M.effects does it"""
    near, far = np.load(S / f'{near}.npy'), np.load(S / f'{far}.npy'); b = curve([(0, .10), (7, .10), (14, .16), (26, .16), (31, .10), (42, .10), (86, .1), (96, .1)]); r = near + far * .6 + ring(cross(near) * b[:, None] + cross(far) * .35, rooms[2]) + ring(cross(far) * .8, rooms[3]); a, z = int(25.2 * SR), int(25.56 * SR); g = np.ones(N, 'f4'); g[a:z] = np.cos(np.linspace(0, np.pi / 2, z - a)); g[z:int(52.6 * SR)] = 0; return r * g[:, None]
def hall_(d, a, b, g, rooms): g = g[:, None].astype('f4'); return middle(d * g + ring(a * g, rooms[0]) + ring(b * g, rooms[1]))
def base(rooms): dry, s1, s2, T, now, g, gdb = M.music('A', rooms); return hall_(dry, s1, s2, g, rooms), g, T
def delta(changes, g, rooms):
    """what the changes add to the music or take away from it; the conductor does not react, so nothing else moves"""
    W, D = curve(WET), curve(WIDE); P, _ = ALL['A'](); d, a, b = (np.zeros((N, 2), 'f4') for _ in range(3)); y = bend_(*LAUGH)[:, None]
    for n, how, q in changes:
        inst = P[n].inst if n in P else 'cb'; x = np.load(S / f"A_{n.replace(' ', '_')}.npy") * np.float32(10 ** (GAIN['A'].get(n, 0) / 20)); x = ring(x, SOFT) if inst in ('vn1', 'vn2', 'va') else x + (ring(x, SING) - x) * WEB if n == 'basses alone' else x; x = cross(x, .32) if inst == 'cb' else x
        x = {'yield': lambda: x * np.float32(10 ** (q / 20) - 1) * y, 'lift': lambda: x * np.float32(10 ** (q / 20) - 1) * ONLY, 'sing': lambda: (ring(x, SING) - x) * np.float32(q) * ONLY, 'new': lambda: x * np.float32(10 ** (q / 20))}[how](); fr = np.float32(.55 + INST[inst]['far']); d += x; x = cross(x) * (W * fr)[:, None]; a += x * (1 - D * .75)[:, None]; b += x * D[:, None]
    return hall_(d, a, b, g, rooms)
def halls(): return [hall(853195, 2.4) * resp(bell(277, -11, 14))[:, None], hall(537651, 4.2, 70, 7500), hall(853196, .7, 160, 10000), hall(648945, 3., 60, 8000)]
if __name__ == '__main__':
    rooms = halls(); fx1 = effects2(rooms, 'sounds_near', 'sounds_far'); fx = effects2(rooms); old, g, T = base(rooms); new = old + delta(CHANGE, g, rooms); u = np.float32(10 ** ((-15 - integrated(kpow(old + fx1, 576))) / 20)); print(f'the level of A: {20 * np.log10(u):+.2f} dB, taken over unchanged')
    y, dip, sec = limit((new + fx) * u); print(f'A2: {integrated(kpow(y, 576)):.2f} LUFS, limiter at most {dip:.1f} dB, {sec:.1f} s in all:', ' '.join(f'{t:.1f}s {v:.1f}' for t, v in WHERE)); wav(O / 'A2.wav', y); wav(O / 'music_A2.wav', limit(new * u)[0]); wav(O / 'sounds2.wav', limit(fx * u)[0]); wav(O / 'look/A1.wav', limit((old + fx1) * u)[0]); wav(O / 'look/music_A1.wav', limit(old * u)[0]); wav(O / 'look/sounds1.wav', limit(fx1 * u)[0])
    d = kpow(new - old); print('what changed in the music, beat by beat (dB below the music):', ' '.join(f'{i}:{lufs(d[i]) - lufs(kpow(old)[i]):.0f}' for i in range(96) if lufs(d[i]) > lufs(kpow(old)[i]) - 30))
    for a, f in ((['-i', str(O / 'A2.wav')], 'phone/A2.mp3'), (['-stream_loop', '1', '-i', str(O / 'A2.wav')], 'twice_A2.mp3')): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a, '-c:a', 'libmp3lame', '-b:a', '256k', str(O / f)], check=True)
    print('loudness of every place, music A / A2 / sounds before / sounds now'); [print('   ' + ' '.join(f'{v:7.1f}' for v in per_place(kpow(x * u)))) for x in (old, new, fx1, fx)]
