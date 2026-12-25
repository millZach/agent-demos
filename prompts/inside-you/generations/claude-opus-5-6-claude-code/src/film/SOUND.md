# Sound for the preview of "Inside You": order for Astra

Zach approved the look at 14:00 today ("Yes, this look": strong colours). The film is being built from your plan `flow.md`. Its times moved a little; these are the binding ones. Length exactly 26.25 s, 48 kHz stereo.

| Seconds | On screen | Sound |
|---|---|---|
| 0.00 to 1.25 | whole orange fan of the neuron in dark blue water, slow arc | fluid from the first instant, bowed pickup |
| 1.25 to 4.20 | dive through hundreds of branches to one bump, scale doubles about three times a second, fastest at 2.5 | air of the dive as rushing water under cloth, falls away by 4.0 |
| 5.35 to 6.55 (middle 5.95) | a section plane opens the blue nerve ending and the bump: vesicles, organelles | wet glass over glass |
| 7.0 to 8.6 | flight into the gap, one vesicle presses against the membrane | tension, held note, near silence |
| 8.75 | vesicle fuses, messenger streams out, spreads until 10.2 | damp soft release, then scattered muted grains |
| 11.50 | receptor gate opens; ions hurry through until 14 | a seed settles; brushing grains, one after another |
| 13.2 to 15.5 | fast draw back along the cut edge of the membrane, down the neck | drag returns, strings broaden |
| 15.60 to 17.00 (middle 16.3) | near wall of the branch clears, whole mitochondrion lies in it | section sound, lower and larger |
| 18.55 to 19.75 (middle 19.15) | section moves into the mitochondrion | section sound, close |
| 19.45 to 19.95 | the slice turns grey: a microscope picture, flat and still until 21.05 | everything thins to one held bow, hush |
| 21.05 to 21.95 | colour returns, camera tips over a dark hook, a ridge of motors appears | melody returns at 21.25 |
| 22.5 to 26.25 | rows of ATP motors, shafts turn in small steps; one clear step in profile at 23.75 | irregular padded ticks under damp silk; harmony settles at 23.75; let it ring to the end |

Music: 96 BPM, 4/4, two pickup beats and ten bars, as in your plan: solo cello with a long melody over changing string harmony, slow, tender, wonder instead of threat. Instrumental, no voices, no synthesiser, no drums. Zach's taste: slower, strings or handpan.

## Deliver to `sound/`
- `music_A.wav` and `music_B.wav`: two different takes of the music, each 26.25 s or a little longer.
- one file per effect (`fluid.wav`, `dive.wav`, `section_1.wav` ... `ticks.wav`), one event per file, and `cues.json` with file, start second, gain in dB, fade in and out.
- `mix_A.wav` and `mix_B.wav`: finished mixes of exactly 26.25 s, music in front, effects felt more than heard, true peak below -1 dBFS, about -16 LUFS, no clicks at start or end.
- `NOTES.md`: what is weak, what you would change once the moving picture is there.
Use the Sound plugin (skill audiogen:generate-audio), Zach's normal sign-in, no other paid service. Listen to every result yourself and redo the weak ones once. Order continuous friction with "no regular pulses, no motor, no tone, no two seconds alike". Start no subagents, write nowhere else, nothing on drives D:, E: or G:. After the moving preview exists you get it once more for a check of the timing.
