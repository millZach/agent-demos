# Wide Open: music and sound

Nobody has listened to any of this while it was made. Every choice comes from measurements and pictures of the sound.

## The three versions (70.000 s, 48 kHz, 24 bit, -14 LUFS, true peak -1.2 dB)
- `A.wav` **Classic uplifting trance**: wide synth chords, driving kick and bass, a short bright tune that comes back all the time. The last drop goes up into a new key.
- `B.wav` **Organic and earthy**: plucked wood tones, hand-drum style beat, deep warm bass, long open singing. The most human and the least electronic.
- `C.wav` **Psychedelic and shimmering**: fast rolling bass, bubbling synths, glittering plucks, her voice floating high above.

All three share the clock (137 beats a minute, drops at 28.03 and 56.06 s), D major with the last drop a whole tone higher, dry leaves alone for the first 5.7 s, her voice from 5.7 s, one beat of complete silence before the first drop, new keys at 42.0 / 43.8 / 45.6 / 47.3 s, only voice and chord 49.05 to 56.06 s.

## How they were made
Six ElevenLabs takes (`takes/A1 ... C2`, `music_v2_5`, the plans lie next to them), two for each version, which is the limit we were given. No single take followed the whole plan, so `tools/tracks.py` cuts every version from the takes bar by bar, stretches each piece to 137 and shifts its pitch. A few pieces are shared: B borrows plucks, roll and riser from C1; A borrows small layers from B and C; the noise riser before the last drop is from B1 in all three. The key changes and the echo of the melody at 35 to 42 s are done there too. Nothing plays notes by code.
`python tools/tracks.py A` rebuilds one version and `beats_A.json`.

`beats_<v>.json`: `beats` (160), `bars` (40), `drops`, `silence`, `sections` (bar numbers), and `env_all`, `env_low`, `env_mid`, `env_high`: 4200 values each, one per film frame, 0 to 1. They describe the music only, without effects.

## Mix
```
python mix.py A                                  -> mix/wide-open_A.wav, mix/A_music.wav, mix/A_effects.wav (the two add up to the mix)
python mix.py A --shift laughter=+0.2 man=-0.1   move sounds, in seconds; a film part moves as a whole: --shift worlds=0.15
python mix.py A --gain effects=-2 rafters=3      in dB; also music, or a film part
python mix.py A --music-shift 0.05
```
`cues.py` is the table of all sounds on film time. Shifts that should stay go into `offsets.json` (see the head of `mix.py`). `mix/cue_sheet.json` lists what plays when.

## Checks
`tools/check_track.py A.wav`, `tools/check_mix.py A`, `tools/audible.py A B C` (does each effect stand out of the rest), `tools/ears.py`, `tools/tones.py`, `tools/words.sh` (speech recogniser, listens for words).

## Where the sounds come from
- ElevenLabs effect generator, prompts in `tools/gen_sfx.py`: everything in `sfx/*.mp3`. Not used: `sfx/unused`, `leaves`, `leave`.
- Real recordings in `sfx/real` that the mix uses, kept from two earlier films:
  - `cloth_shake`, `leather`, `animal_drinks`: USC sound archive, CC0 1.0
  - `tree_bass`: Peter Cusack, creaking tree, Public Domain Mark 1.0
  - `water_drops_1`: angeloyazar on OpenGameArt, CC0
- The other files in `sfx/real` are spares and not in the mix (one of them, `mixkit_2432`, is under the Mixkit free licence, not CC0).

## Weak or unknown
- The two takes of a version were sung separately, so her voice may sound like two women, and the tune before the first drop is not the tune of the drop (A and C most). B is closest to one voice.
- A and C are not pure voice at 49 to 56 s: soft ticks (A) and faint plucks (C) remain under her, and a riser comes in for the last bar.
- C has little voice at 47.3 to 49 s.
- Whether she sounds old and warm, whether the laughs sound real, and whether the key changes please: only ears can tell.

# Second round: D, E, F (22 December, evening)
Zach on A, B, C: "The songs are a little too high bpm for me and I prefer more instrumental like string style instruments or handpan trance style." So: 102.75 BPM, no singing in the music, 33 bars = 77.000 s, drops at 28.029 and 63.066 s, one silent beat 27.445 to 28.029 s. A, B, C and their `cues.py` / `mix.py` are unchanged.
- `D.wav` **Handpan**: the handpan carries everything, a little bowed string sound behind it in the big moments.
- `E.wav` **Strings**: plucked strings (kora and harp) carry the pattern, bowed strings sing the tune.
- `F.wav` **Both**: handpan pattern, bowed strings on top. Built from the material of D and E.
- All three share the soft kick, deep bass, hand drums and shakers, the build, and the chords of the worlds (G, A, F, C, G, home to D).

## How they were made
- Two new ElevenLabs takes only (`takes/D1.mp3`, `takes/E1.mp3`, `music_v2_5`, plans beside them). Neither followed its plan: D1 is a handpan alone, without drums or drops; E1 has its best string tune in a part without drums.
- **Borrowed:** kick, bass, hand drums and shakers are filtered pieces of three takes made for the film Endless Worlds on the same account.
- `tools/tracks2.py D` cuts and stretches everything bar by bar and writes `D.wav` and `beats_D.json` (4620 values per curve, one per film frame). No code plays notes in the music.
- The handpan pattern was recorded in D minor. It is moved down three semitones over a D bass, which makes it D major with a sixth and a seventh. Slow single notes stay at their own pitch, without the low F.

## Mix
```
python mix2.py D E F                 same options as mix.py; names and times in cues2.py
python mix2.py D --gain voice=-60    without the hum of the healer
```
- `STARS` at the top of `cues2.py`: the moments a finger opens a star. **Provisional** (37.08 to 38.25 s = the touches in `space/sphand.py` at 17:57 plus 2.336 s).
- `GATES`: a quick run of four handpan notes into every gate, last note on the gate.
- `voice`: the healer hums from 4.7 s and is gone by 12.9 s. It is the solo voice of take B2, slowed to exactly three quarters (`tools/hum.py`), notes D and A.
- Leaves: hard stroke on each beat, soft one between, 0 to 14 s and 70.1 to 73.6 s.
- The two rushes of air now swell instead of hitting. World sounds overlap by about half a second.
- New recorded sound: `sfx/real/handpan_*.mp3`, "HandPan 1st model" by GAMEDRIX974, CC0, https://freesound.org/people/GAMEDRIX974/packs/33041/ (the recordings were already here from another film). Used for stars and gates only.

## Measured (`tools/check2.py D`, `tools/check_mix2.py D`, `tools/audible2.py D E F`; results in `listen/`)
- Length 77.000 s, 48 kHz, 24 bit, -14.0 LUFS, true peak -1.3 dB, stems add up to the mix (-138 dB).
- Attacks sit within 4 ms of the beat in every part with a pulse. Drop 1 at 28.022 to 28.023 s, drop 2 at 63.057 to 63.067 s. Silent beat -180 dB, music and effects.
- Leaves on the beat within 3 ms, soft strokes within 21 ms. No clicks found at the bar lines.
- Loudness by part (mix of D, music only): evening -26.5, blue -20.0, bloom -16.7, build -15.9, drop 1 -12.9, time -12.9, worlds -12.8, alone -20.1, drop 2 -12.2, sunrise -20.9 LUFS.

## Weak or unknown
- Nobody has listened to it.
- The pattern of D stays much the same from 7 to 56 s. It changes by layers and chords, not by a new tune.
- In the worlds every bar is the same material moved to another key; up to 10 semitones up, so handpan and strings may sound small or unnatural there.
- The handpan leans on B and C sharp over the D bass. By the notes that is a warm major colour, but it could be heard as slightly wistful.
- "No voice" in D, E, F was judged from the prompts and pictures, not with the speech recogniser: it costs credits.

## Third round (22 December, after the lead's note of 18:24): D, E, F are now 79.333 s (4,760 frames)
**Where this section and the one above differ, this one counts.** Mixing only, no new takes. The versions before are `old/v1_*.wav`, `old/tracks2_v1.py`, `old/cues2_v1.py`.
- One bar more at the end: the last chord rings out, river and birds stay, the healer hums far away from 73.6 s (layer `voice`, both hums switch off together).
- Worlds: a new key exactly at every gate, G, A, F, C, G, B flat, C, A, home to D. Handpan, strings and bass move by five semitones at most, and so do the notes of stars and gate runs. (The soft octave layers outside the worlds go further, on purpose.)
- D grows about every two bars: 5 second handpan answers, 7 octave, 8 fewer notes and a long string, 10 echoes, 12 wide without shakers, 14 octave, second handpan, strings and more hands, 16 the tune follows itself over kick and shaker, 17 all drums, 18 only kick, tune and answer, then the worlds with a layer more every few gates. `tools/growth.py` (average difference between a pair of bars and the pair before, dB): bars 14-15 from 4.2 to 6.7, 18-19 from 4.9 to 7.3, 20-21 from 5.7 to 8.4. E and F got the same drum plan.
- Moved: cup, hand (72.45), his laugh (73.2 to 74.0), butterfly (75.25), hand and cup at the end. Air at the roof swells from 28.03, strongest at 29.3; it does not start at 27.7, because that is inside the silent beat. The gulp is gone, only slow pouring that swells from 63.5 to 64.5.
- Checked again as above: all within the same limits. `STARS` are still provisional.
- `tools/stops.py` (new) looks for sounds that are cut off instead of ringing out. It found the handpan of D and F cut at 77.99 s; mended. What it still lists in the music are the silent beat and ordinary drum or note decays (9 to 10 dB).

## Fourth round (22 December, lead's note of 18:26): effects only, the music files are unchanged
Star touches final (34.744 to 35.912 s, notes A D F# A D). New names in `cues2.py`: `laststar` (handpan tones and air that swell from 36.35 / 36.61 and ring into `time`), `rings` (soft air on the beats 29.78 to 32.70), `eyelid` (56.07). Laughter and wing storm at home now swell from 65.6. Cloth as our hands rise at 17.74. Before: `old/cues2_v2.py`.

## D46: the long film (22 December, evening), 46 bars, 6442 frames, 107.367 s
Zach picked D. Made with `tools/tracks46.py` (music, `beats_D46.json`), `cues46.py` (sounds; moves everything through `../src/film.py`, the lead's version of 21:57), `python mix46.py D46` (same options as before). No new takes; the old D, E, F and their scripts are unchanged.
- Beats from 0: drop 1 on 48, time 68, the lotus without drums 78 to 88, the flower open 88, chords and gate runs on 92, 98, 104, 110, 116, 122, 128, gold 133, melody alone 136 to 152, drop 2 on 152 (filtered, opens from 154), fullest on 160, sunrise 168.
- Keys: D for the open flower, then G, A, F, C, G, B flat, C, home to D on the gold. Colours: long strings, plucked kora, high handpan, hand drums, string tune, echoing slow handpan, everything together.
- If `film.py` changes again: `python mix46.py D46` moves the sounds; the music only depends on the beats. Times written out in seconds in `cues46.py` (lotus rings, last star, drop 2) have to be changed by hand.
- Checks: `tools/check46.py D46`, `tools/check_mix46.py D46`, `tools/audible46.py D46`, `tools/stops.py D46.wav`; results in `listen/`.
- Not listened to. High handpan in the glass forest is an octave above its recording, on purpose.
- Lotus polish (lead, about 22:35): `RINGS` in `cues46.py` holds loosens / moves fastest / lies open of the seven rings; each breath is loudest at the fastest moment (measured within .15 s). `throughpetals` = the sea of the first world, from 47.9 s. Before: `old/cues46_v1.py`, `old/v1_wide-open_D46.wav`.
