# Claude Fable 5.2 (high) — Build Notes

- **Prompt:** [`soap-cutting`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `high`
- **Date:** `2026-11-13`

## Original Build / Review Notes

# Opening trimmed after delivery (22:47, by the manager)

Zach asked for a shorter wait before the first cut. final.mp4 now starts at frame 109 (1.8 s in), so the blade starts cutting 1.0 s after the video begins. It is 18.2 s long (1,092 frames), encoded from the same finished frames with the settings in scripts/finish.sh and the same sound, cut by the same 1.8 s. Nothing was re-rendered. The full 20 s version is kept as final_20s.mp4.

# Sound changed after delivery (22:41, by the manager)

Zach found the cutting sound harsh ("nails on a chalkboard"), then picked a softer version by ear. final.mp4 now carries it; the picture stream is byte-identical.

- **Blade:** the toast and chalk strokes are gone from the top end. What is left is the old blade layer with everything above about 1.4 kHz removed, 3 dB quieter than before, heard as a low slide.
- **Cubes:** the same clicks, 6 dB quieter above about 5 kHz.
- **Loudness:** -16.1 LUFS, peak -1.8 dB in final.mp4.
- **Kept:** the previous file is final_sound_n4.mp4 and its mix is sound/mix_n4.wav. Every version Zach heard is in sound-options/, with the two scripts that made them.

# Soap cutting: final delivered

**final.mp4 (`final.mp4`)** (1080x1350, 60 fps, 20.0 s, 1,200 frames, H.264 High yuv420p, AAC stereo 48 kHz, 16.7 MB) and **contact-sheet.png (`contact-sheet.png`)** (12 frames) are in the project folder.

- **Look:** as accepted in notes 2. In the final frames the blade's face peaks at 217 of 255 during its turn, with no pixel at 250 or above.
- **Sound:** `sound/mix.wav` as it stands after notes 4 (the notes-3 mix with the looped room tone removed). In final.mp4 it measures -16.0 LUFS, peak -1.8 dB.
- **Render:** 1,200 frames in 3 h 17 min at 11 to 20 s a frame, in eight chunks, with no restarts.
- **One thing fixed after rendering.** A scan of the finished frames found five single frames where the blade was drawn wrongly for one frame: 317, 497, 659, 803 and 977. Each is the first frame after the blade stops at the end of a pass. Four were faint; 977 (16.27 s) showed the blade bright and tilted for one frame. Rendering each of those frames alone gave the correct picture, so it was a carry-over fault in the long render runs, not in the scene. All five were replaced, and the full scan of all 1,200 frames is now clean. The originals are kept in `frames/final_glitch/`.
- **Same fault in the previews.** preview.mp4 has the same one-frame fault at those moments; it is unchanged.
- **Checks on the finished file:** every frame present and readable; first frame is the bright bar (not black); colours within 1.6 levels of the source frames on average after encoding; no exact repeat in the quiet stretches of the sound.

Everything below is the review history.

# Review: soap cutting (after notes 4, the repeating background sound)

The looped room tone is gone, and nothing in the quiet stretches repeats any more. Everything else in the sound is as it was. Picture untouched. The final render has not been started. Reply "go" to start it, or send notes.

## Notes 4: the repeating "1, 2, 3" in the background

**Listen:** preview.mp4 (`preview.mp4`) carries the new sound (picture stream byte-identical). New mix: `sound/mix.wav`. Previous mix kept as `sound/mix_n3.wav`.

**Loudness and peak:** -15.9 LUFS, true peak -1.7 dB (in preview.mp4: -16.0 LUFS, -1.8 dB).

**1. Room tone: removed, not replaced.** You found it exactly: a 2 s lead-in of the beads recording, turned up and looped every 1.75 s. None of the downloaded recordings has a clean 20 s stretch (the longest unbroken quiet stretch in any of them is 3.0 s), so there is no background hush at all now. The quiet parts are true silence apart from the cube clicks.

**2. Pouring bed: no longer tiled.** The 13.5 s recording used to start again from the top at 13.5 s. Now no part of it is heard twice: after 13.5 s the bed draws on the recording's opening 3.3 s, which was silent the first time round because the bed is off until the first impacts. It needs 2.75 s of that.

**3. Proof.** Every 0.5 s snippet in the quiet stretches (stepping 0.05 s) was slid over the whole track and matched; 1.00 means the same sound again.

| Quiet stretch | Before: exact repeats / closest match | After |
|---|---|---|
| 0.3 to 2.7 s | 39 of 39 snippets repeat / 1.00 | digital silence |
| 5.35 to 6.2 s | 8 of 8 / 1.00 | digital silence |
| 8.35 to 9.15 s | 0 of 7 / 0.90 | 0 of 7 / 0.30 |
| 11.05 to 11.8 s | 0 of 6 / 0.63 | 0 of 6 / 0.26 |
| 13.45 to 15.15 s | 3 of 25 / 0.96 | 0 of 25 / 0.37 |
| 16.6 to 19.4 s | 36 of 47 / 1.00 | 0 of 12 / 0.33; the other 35 snippets are silent |

The same check on the audio as encoded inside preview.mp4 gives the same result. With shorter 0.25 s snippets the closest match anywhere is 0.56, still no repeat.

**Every sound in 0.3 to 2.7 s:** none. The mix is digital silence until 2.80 s.

| Time | Sound | Trigger |
|---|---|---|
| 2.80 s | blade stroke 1 begins | the blade starts cutting pass 1 |
| 3.35 s | first cube clicks | cubes 359 and 358 (layer 1, top row, columns 15 and 14), set free at 2.82 and 2.85 s, make their first impacts |

Clicks in the other quiet stretches, each one a physics impact: 5 in 8.35 to 9.15 s, 16 in 11.05 to 11.8 s, 26 in 13.45 to 15.15 s, 18 in 16.6 to 19.4 s (the last at 17.11 s). There are none between 5.35 and 6.2 s.

**Nothing else repeats exactly.** Inside the passes the closest match of any 0.5 s snippet of the mix to anywhere else is 0.49. Two things are reused by design and are not exact repeats: each recorded click is used many times at different moments, levels and positions, and each real stroke piece in the blade sound is used several times in a different order (never twice in a row).

**Unchanged:** level in every pass within 0.04 dB of the previous mix; energy above 6 and 10 kHz the same; blade stroke ripple the same; timing and stereo the same.

**What you will notice instead:** real silence where the room tone was. That is the first 2.8 s, about 0.9 s between passes 1 and 2, and from 17.2 s to the end. If that feels too dead against the picture, it needs a clean recorded room tone at least 20 s long, which I do not have.

## Notes 3: the sound

**Listen:** preview.mp4 (`preview.mp4`) now carries the new sound (picture stream is byte-identical to before). New mix: `sound/mix.wav`. Old mix kept as `sound/mix_n2.wav`.

**Loudness and peak:** -16.0 LUFS, true peak -1.7 dB (sample peak -1.9 dB). In preview.mp4 after AAC encoding: -16.1 LUFS, peak -1.8 dB.

### 1. Crisper

Nothing is cut off below 16 kHz any more on the blade strokes or the cube clicks, and no cube click is pitched down. Share of the energy in each pass:

| Pass | Above 6 kHz, before | after | Above 10 kHz, before | after |
|---|---|---|---|---|
| 1 | 1.5% | 15.1% | 0.16% | 7.5% |
| 2 | 2.4% | 18.6% | 0.14% | 9.4% |
| 3 | 2.6% | 16.2% | 0.21% | 6.6% |
| 4 | 1.4% | 11.4% | 0.10% | 4.6% |
| Top pass | 2.4% | 5.0% | 0.09% | 2.3% |

- All of that top end is what the recordings really contain. Nothing was added, boosted or synthesised.
- Most of it comes from the toast scrape, which is naturally very bright (40% of its own energy is above 6 kHz). If Zach finds the passes hissy rather than crisp, that one recording's level is the thing to turn down.
- The quiet stretches at the start and end have no more top end than before (-75 dB above 6 kHz, against -73 to -74 dB in the old mix), so no hiss was added there.
- There is no narrow whistle-like peak anywhere between 5 and 16 kHz.

### 2. A real soap-cutting recording

**None found.** Where I looked, with searches for soap cutting, soap carving, cutting soap, soap cubes, soap asmr, soap scraping, soap shaving, cutting wax, wax carving, candle carving and similar:

| Library | Result |
|---|---|
| Freesound, CC0 only | 29 searches. Soap results are hand washing, dispensers and bubbles; no soap, wax or candle cutting. It also needs a login to download, so it would have been skipped anyway. |
| Wikimedia Commons, audio files | 11 searches, no match. |
| Mixkit | 11 search terms. Four soap clips (bubble, dispenser, hands); nothing for wax or candle. |
| Pixabay sounds (earlier rounds) and Pixabay videos | No soap cutting. The soap videos are bubbles and hand washing. |
| BigSoundBank (CC0) | Nothing for soap, wax or scraping. |
| SoundBible, OpenGameArt | Nothing. |
| Web search | The only "soap slicing" clips that turned up are AI-generated (BudgetPixel, ElevenLabs), so I skipped them. |

So, as you said for this case, the blade keeps the two Pixabay recordings it had: "Scraping Toast" and "Chalk on sidewalk". No new recordings were added, so there is no new title, uploader, address or licence to list, and no credit line is needed. The full credit list is at the bottom of this file.

**How the blade is laid now.** One unbroken stroke per pass, running exactly while the blade cuts (same five time windows as before). Each stroke is the sounding parts of the real strokes in the recording, played as recorded, joined end to end with equal-power crossfades and held at a steady loudness. The old version stacked short overlapping pieces, which is what fluttered.

**Strongest repeat in the blade sound's loudness** (blade layer on its own; loudness measured in 20 ms steps against its own 0.4 s average):

| Pass | Before: strongest ripple | Before: at 10 to 12.5 per second | After: strongest ripple | After: at 10 to 12.5 per second |
|---|---|---|---|---|
| 1 | 39.9% of the loudness, every 0.40 s | 7.7% | 3.7%, every 0.05 s | 2.2% |
| 2 | 24.6%, every 0.30 s | 8.3% | 2.8%, every 0.05 s | 2.5% |
| 3 | 43.3%, every 0.25 s | 10.9% | 4.6%, every 0.06 s | 4.4% |
| 4 | 18.8%, every 0.28 s | 9.5% | 2.1%, every 0.07 s | 1.3% |
| Top pass | 19.3%, every 0.39 s | 9.7% | 3.6%, every 0.09 s | 3.6% |

The overall swing of the blade's loudness went from 20 to 50% down to 6 to 10%. My measurement puts the old track's biggest ripple at 2.5 to 4 times a second rather than the ten a second you measured; the column for 10 to 12.5 per second is the rate you named, and it fell there too.

### What stayed the same, and one thing that did not

- **Timing:** the same physics impacts trigger the cube clicks, and the strokes run over the same blade windows.
- **Cube level:** within 0.2 dB of before in every pass, measured below 6 kHz (the part the old track had).
- **Blade level:** within 0.2 dB of before, measured below 8 kHz.
- **Stereo:** unchanged (left-right balance within 0.1 dB of before; correlation 0.97 against 0.96).
- **Start and ending:** 1.3 dB quieter at that point, because the added top end counts toward loudness and the mix is held at -16 LUFS. (Since notes 4 the room tone there is gone altogether.)
- **Not opened up:** the quiet bed under the cube clicks keeps its old band limit, because it is neither a blade stroke nor a click and opening it would only add hiss.
- **Talking check:** the six recordings are the ones already checked on spectrograms, and the new mix's spectrogram shows no voice-like pattern (`sound/mix_before_after_spectrum.png`).

I still cannot hear any of this. The numbers say crisper and steady; whether it sounds like a blade through soap is for Zach's ears.

## Notes 2: the blade's turn, 14.0 to 14.6 s

**Test images** (final settings: 1080x1350, 160 samples, motion blur on):
`renders/n2r_sheet.png`

**The blade up close in the same four frames:**
`renders/n2r_blade_crops.png`

**Every frame from 14.35 to 14.62 s**, to show no single frame flashes:
`renders/n2r_every_frame.png`

**14.5 s before and after:**
`renders/n2r_before_after_145.png`

Full-size files: 14.0 s (`renders/n2r_f0841.png`) · 14.3 s (`renders/n2r_f0859.png`) · 14.5 s (`renders/n2r_f0871.png`) · 14.7 s (`renders/n2r_f0883.png`) · 16.0 s (`renders/n2r_f0960.png`)

**Brightest pixel on the blade's face** (0 to 255; the plate only, without handle or bevel):

| Time | Brightest | Average | Before this fix |
|---|---|---|---|
| 14.0 s | 188 | 164 | brightest 212, average 190 |
| 14.3 s | 187 | 168 | brightest 214, average 195 |
| 14.5 s | 216 | 192 | brightest 255, average 245, 57% of the face at 250 or above |
| 14.7 s | 202 | 140 | brightest 202, average 140 |
| 16.0 s | 189 | 131 | brightest 189, average 131 (last round's frame) |

Across all 17 frames from 14.35 to 14.62 s the brightest face pixel is 217, and no pixel reaches 250. The "before" figures for 14.0 to 14.7 s come from half-size test renders of last round's look.

**What caused it.** Two separate things.
- The white flash: at about 14.5 s the blade stands nearly upright and mirrors the out-of-frame light strip head-on (the strip the cut face reflects). I made that strip much stronger last round for the cut face and did not check the blade's turn against it.
- The pale cream before it: once the blade is clear of the pile, its face mirrors the brightly lit slab and floor, which are almost the backdrop's tone.

**What I changed.**
- The light strip is now two identical lights, one for everything except the blade and one for the blade alone. The blade's one drops to a tenth for the turn (13.95 to 14.68 s) and is back to full for the top pass. What is left is the glint: a soft lighter band that grows from the lower edge at 14.42 s and is gone by 14.6 s.
- For the half second of the turn (13.8 to 14.62 s) the blade's face is rendered 42% less reflective and very slightly cooler, so the mirrored floor reads as steel grey. This is a cheat in the material, not a change to the lighting; the brushing, ruler and maker's mark stay visible throughout.
- The blade's path, angle and timing are untouched, so the physics and the camera are exactly as they were.

**Unchanged elsewhere.** At 16.0 s the blade's face measures the same as last round (brightest 189, average 131). At 10.65 s it does too (brightest 224, average 161). The remaining pixel differences are render noise.

**Not re-rendered:** the low-quality video, as agreed. It still shows the old flash at 14.5 s.

Everything below is from notes 1 and still stands.

## Notes 1: what to look at

**This round's test images** (final settings: 1080x1350, 160 samples, motion blur on):
`renders/n1r_sheet.png`

Full-size files: 10.65 s (`renders/n1r_f0640.png`) · 13.15 s (`renders/n1r_f0790.png`) · 16.0 s (`renders/n1r_f0960.png`) · 18.3 s (`renders/n1r_f1100.png`) · 20 s (`renders/n1r_f1200.png`) · close-up, blade at its lowest in pass 4 (`renders/n1r_closeup_pass4_lowest.png`) · same moment from the side (`renders/n1r_closeup_pass4_side.png`)

**Before and after** (last round on the left of each pair):
`renders/n1r_before_after.png`

**Low-quality video** (movement and timing only): preview.mp4 (`preview.mp4`), 540x674, 30 fps, 40 samples, with sound. Banding on the cut face is the low sample count.
`renders/preview_sheet.png`

The target picture is unchanged: renders/target.png (`renders/target.png`).

## The six notes

1. **Top pass, blade cut off by the frame.** The camera now eases back and up from 13.4 s, holds while the blade works, and eases in again from 16.9 s for the ending. The whole blade, handle included, is in shot from 13.4 s until it lifts away at 17.2 s, with at least 6% of the frame clear around it. The black strip was a shading fault on the blade's cutting edge; that edge now reflects light like the rest of the bevel. To keep the blade in shot it also lifts less high after pass 4.

2. **Near-black blotch on the blade.** It was the crevice where the blade meets the pile. A real steel blade throws light back onto the soap in front of it; the renderer does not compute that bounce, so the crevice was unlit and mirrored as black. I added a weak soft light on the blade's front face to put that bounce back. In the blade area at 13.15 s the darkest pixel went from 23 to 71 (of 255), and pixels darker than 60 went from 235 to none. The cubes right against the blade are slightly brighter as a result.

3. **Pass-through check.** There is now a real box-against-box check on every frame: each cube against the blade plate, the handle, the block, the slab and every other cube.
   - On last round's physics it found what you suspected. The blade cut up to 22% of a cube deep into cubes at the bottom of passes 3 and 4. Cubes also sank up to 12% into the slab on fast impacts, and into each other up to 18%.
   - Fix: the physics now runs 40 steps per frame instead of 16. That left three single-frame slips. For each I moved that one cube by about a tenth of its size and tipped it a few degrees on that frame, then re-ran the whole check.
   - Result on all 1,200 frames: nothing overlaps by more than 6% of a cube (about 2.5 pixels). Worst cases: blade 6.0% on one frame and 3.3% otherwise, slab 5.3%, cube against cube 5.0%, block 0.6%, handle none.
   - The close-ups show the blade at its lowest point in pass 4 with cubes lying against it and none cut. The check finds no blade contact at all on that frame.

4. **Top-row strings.** Each top cube now stays attached to its column while the blade pushes it, then lets go at its own moment near the edge with its own small nudge and spin. The rows come off as a loose spill, back row last. Last round a falling row stayed within 0.2 of a cube size of a smooth line; now it scatters about 1.3 cube sizes.

5. **Cut face reads as plastic.** It now has faint vertical blade drag marks, a slight waviness and 12 small stuck crumbs, The marks and waviness are surface relief only, with no colour change, so they show mainly in the highlight. Reflections on the face are softer, and the light strip it reflects now fades out at its edges. The hard horizontal edge at 13.15 s was the blade's outline cutting into that reflection; the strip now ignores the blade, so only the key light's soft shadow of the blade remains.

6. **White specks on the cubes.** They are soap crumbs clinging to the cubes, not noise: they disappear when crumbs are switched off (comparison (`renders/n1r_crumbs_on_off.png`)). Left as they are.

## Things that changed beyond the notes

- **The low-quality video is re-rendered in full, not joined at 13 s.** The finer physics changed individual cube paths from the first pass on, so a join would have jumped at 13 s. The passes look and time the same; the exact tumble of each cube differs.
- **The sound was rebuilt by the same script from the same recordings**, so every cube sound still lands on a real impact. Level is -15.7 LUFS. The cube clatter differs in detail; the blade strokes are placed as before.
- **The block scatters light less deeply.** With the new pile shape a red glow where the pile meets the block grew to about four times its earlier area. Halving the scattering depth brings it back under last round's level, and the face colour is unchanged (same average pixel value).
- **During the top pass the bar is smaller in frame** (about half the frame height) because the whole blade has to fit above it.
- The first 13 s of the low-quality video were rendered before the last two small look changes (block scattering depth, face-crumb colour). They do not show at that size.

## Before saying go

- **I still cannot hear the sound.** It is not literal soap cutting (Pixabay has none); it is real recordings of the closest things, timed to the physics. Zach's ears decide.
- **The final render will take about 6 hours on a quiet machine** (about 18 s a frame, 1,200 frames). In this round's tests frames took 20 to 35 s because other jobs were running, which would make it nearer 10 hours. It runs in chunks and resumes by itself if the low-memory guard stops it.

## Earlier rounds, for reference

- **First look:** scene built from code; picture blown out, light levels cut.
- **Round 1:** camera path rebuilt, soap scattering changed, pile made to settle.
- **Round 2:** last pass became a sweep across the top; blade etched; crumbs remade.
- **Round 3:** block colour matched to cubes; cut face given a reflected light.
- **Final-settings check:** motion blur on, noise pattern fixed for steadiness.

## Sound credits (Pixabay Content License, no credit required)

"Scraping Toast", "Chalk on sidewalk", "Beads Falling Onto Wood", "Dice_Rolls_15cm", "Wooden blocks falling 2" and "LEGO Pour 3", all uploaded by freesound_community on Pixabay.
