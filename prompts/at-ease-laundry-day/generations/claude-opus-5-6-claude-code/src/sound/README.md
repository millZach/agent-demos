# Laundry Day • sound handoff

Try **01 Pockets** with **b74 c1 beech**. The low plucks have a little spring to them. The two short bows at eight seconds answer the laundry without slowing the climb. When the pin closes, a bow enters from zero and gives the wood the first 120 ms. The clearest difference between the two peg sounds is the brittle splinter at 15 and the small, padded bite at 47.

## Load the minute

1. Use `cues.csv` for the 10 files in `a/` and 100 files in `b/`. Each WAV holds one event. All audio here is 48 kHz, two-channel, signed 16-bit PCM. Timeline zero is the first picture. Place the beginning of each file at `start_second`. Add `sync_inside_file_s` to get the picture mark. Some attacks have a short lead. `levels.csv` gives this sum and a suggested gain for each unnormalised import.
2. Choose exactly **one** of the five b74 files. They all start at 46.880 with the strike at 0.120 in the WAV. The attack is sample 5,760 in each file and sample 2,256,000 on the timeline, both counted from zero. That is frame 2821 at 60 fps with frame 1 at zero. The wood names identify takes. C1 has a little spring movement before contact. C2 is more like a latch, C3 drier, C4 quite sharp, C5 the smallest.
3. Leave a10 out of the full score. Its sole job is the short excerpt described in `A_READY.txt`. For that excerpt, use only the A files and their stated handles. The five seconds of picture and A files remain unchanged.
4. Add one `music/*_full.wav` at zero. I monitored Pockets at −14 dB clip gain. Each music master includes its own radio at 57.650, with the click left on the effects track. If cutting from parts, place `_one` at 2.000, `_two` at 47.000 and `_radio` at 57.650. Lengths are 18.750, 9.000 and 1.600 seconds. Each full master is sample-identical to the positioned parts with zero everywhere else.

## Levels and movement

`level_db_relative_to_bed` is a listening target. The reference bed is b01 at −35 dBFS stereo RMS. Apply only the suggested gain from `levels.csv` to start. It already includes the relative level. For sounds longer than eight seconds I measured the whole recording. For shorter ones I used the loudest 100 ms, in 5 ms steps. Suggested gains limit individual peaks to −4 dBFS. Allow headroom for sums. The balances are starting points from a sound-only audition.

- Open on a linen impact. Keep the little wheels below the fabric. Let the wind widen with the view. During the haul keep the child's steps clear of the wet rope.
- Crossfade b01, b28 and b30 down from 18 to 20 as a01 comes up, then back from 25 to 27. Use the A bed alone under the catch. The roots kill all music at 20.750. Let the water run off before the almost inaudible wool at 22.450. Skip any extra impact.
- Track b50 on the Ox side and b51 on the Heron side, then reverse the weight with b78 and b80. Keep the fibre and sleeve noises local. The brakes, stops and changes in load give the impression of size. Let the middle breathe.
- From 46.25 to 46.85 pull the active air and rain down 18 dB. Hold to 47.12, recover to 47.85. Let the jaws part at 47.50, the pad move at 47.58. Keep the returning arms well behind the strings.
- Runoff b81 is already low in the level sheet. Pull it down a further 4 dB from 53 to 55 and 13 dB total by 57.5. Let the distant feet and moss read together. Lower b01 by 8 dB from 55 to 57.45. Keep the radio barely over air. Cut the last iris sound in motion at 60.

## Three readings

All use an original D major figure at 80 BPM in 4/4. Bar one begins at 2 seconds. Bar 16 begins at 47 seconds. The score is completely silent from 20.750 to 47.000. The scored answer ends before 56.

| Version | What changes |
|---|---|
| 01 Pockets | Soft steel taps, low plucked replies, two lifted bow strokes then a longer lean into the catch. A little pluck comes back under the last answer. |
| 02 Skylight | Long overlapping bows, sustained low strings and a high muted violin. Most spacious, with a more wistful colour. |
| 03 Hopscotch | Short doubled attacks, offbeat plucks, bouncing bows and a lighter return. Most playful, also the easiest to overplay. |

| Phrase | D4 | E4 | B3 | F♯4 |
|---|---:|---:|---:|---:|
| First question | 2.000 | 2.375 | 2.750 | 3.500 |
| Strings | 8.000 | 8.750 | 9.500 | 11.000 |
| Flight | 17.000 | 17.375 | 17.750 | 18.500 |
| Release | 47.000 | 47.375 | 47.750 | 48.500 |
| Last answer | 53.000 | 53.375 | 53.750 | 54.500 |
| Radio, two octaves higher | 57.650 | 57.950 | 58.250 | 58.850 |

These are entry marks. The attacks of bowed notes take time to swell. `music/notes.csv` gives each entry and sample index for all three scores. Each radio is made from that version's own four opening handpan notes, sped up two octaves, narrowed to a small speaker band and folded towards mono. The shorter rhythm leaves the iris alone at the cut.

## What to listen for in picture

The large joint sounds are the least convincing solo. B45 and b72 share some hollow sliding metal texture. The cable in b46 can sound raspy, the rail is short and b77 has a little rolling grain. Keep them under weather and let the stops read. A04 has a hollow patch near 1.4 s, a06 a rubber edge. B81 can resemble water poured into a bowl. That is why it sits so far back. If the wool gets lost, duck runoff before boosting the contact. The bright short string attacks in Hopscotch can sound arranged by hand.

The Sound plugin supplied all recordings, including isolated acoustic instruments. The original performances were cut, tuned, filtered, balanced and arranged locally. No external samples or synthetic instruments. `_takes/` holds working material including rejected alternates and recovery files. Import from the delivery folders only. `python -B verify.py` checks file format, cue coverage, strike alignment, score assemblies, silent intervals and radio pitches. Add `--levels` to recalculate the gain sheet.
