# Ball 8,192: sound

`bash make_all.sh A B C` in `/root/work/ball/sound` turns `events.json` into everything (about 3 minutes, under 3 GB, processor only). `python check.py effects A B C` checks it. `events_default.py` writes the clock from the brief, only needed while the simulation has not delivered its own file.

- `out/mix_A.wav`, `mix_B.wav`, `mix_C.wav`: finished sound, 62.000 s, 48 kHz, 24 bit. `out/music_*.wav`: music alone. `out/effects.wav`: all sounds without music.
- `stems/`: roll, machine, cracks, burst, landing, room (all echoes and the quiet of the hall), music_A, music_B, music_C. All the same length, start at film second 0.

## events.json

```
{"fps": 60, "length": 62.0, "events": [ ... ], "tracks": { ... }}
```
All times are film seconds. Every event needs `t` and `kind`. The rest may be left out: `dist` metres to the camera, `pan` -1 left .. 1 right on screen, `loud` dB louder or softer than usual.

| kind | t is | extra fields |
|---|---|---|
| crack | the first ball splits. 13 of them, always | `n` balls before the split, `spread` seconds until the last one; better: `at` = list of n offsets in film seconds, one per ball, first 0, sorted, and to match it `x` = pan per ball, `d` = metres per ball |
| gate_drop, gate_up | the plate starts to move | |
| counter | first click | `wheels` 1 to 4 = how many wheels turn |
| roll_out | the new balls leave the channel | `n` |
| slats | first slat | `dur` seconds until the last one drops, or `at` = 26 offsets; `rise` seconds until each comes up again; `pan_from`, `pan_to` |
| arm_jerk, glass_creak, bolt_groan | start | |
| hair_crack | start | `dur`, `pan_from`, `pan_to` |
| burst | the thirteenth crack, 39.0 | |
| bolt | each bolt snaps, one event each | |
| lid_breaks, wall_tears | first break | |
| pass | the piece is closest to the camera | `what` glass, metal or ball (= a ball cracking open near us), `pan_from`, `pan_to` |
| bucket, stool, glass_lands | hit | |
| stray_ball | starts to roll | `dur`, `pan_from`, `pan_to` |
| last_roll | starts to roll | `dur`, `pan_from`, `pan_to`, `dist_from`, `dist_to` |
| last_tap, last_crack | hit | |

`tracks` are lists of [second, value], as many points as you like, smooth in between: `balls` how many exist, `speed` of the arm (1 = normal), `load` 0..1 how hard it pushes, `dist` camera to the nearest balls in metres, `behind_glass` 0..1, `out` 0 inside the drum .. 1 out in the room, `timescale` exactly four points (slowing starts, slow, speeding up starts, normal), `landing` ball hits per second on floor and walls (all bounces), 53 to 59.

The music hangs its bars on the 13 cracks and on the third point of `timescale`. Moving them by a few tenths is fine, the beat stretches. If a gap changes by more than about 5 percent, look at the tempo (below).

## Music

- A, D minor: the handpan sings, the strings come in desk by desk and take the tune over at 512.
- B, F major: a lullaby for one cello, the handpan rocks underneath, the violins take it an octave higher at 512.
- C, A minor to C major: flowing groups of three and two, plucked basses, solo violin. The bars get shorter as the ring fills.

Every doubling is the first beat of a bar. Tempo A and B: 94 beats a minute to 14 s (5.5 beats a bar with a breath at the end), 100 from 14 to 23 s, 96 to 33 s, 100 to the burst. C in quarters: 94, 90, 96, 90.
