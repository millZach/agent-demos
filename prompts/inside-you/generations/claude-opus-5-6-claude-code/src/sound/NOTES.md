# Inside You · sound for the 26.25-second preview

## Version 2

**Use mix_B2.wav for the preview.** Both new mixes start at frame zero and run 26.250 s at 48 kHz, 24-bit stereo. B2 measures −16.07 LUFS and −3.47 dBTP. A2 measures −16.11 LUFS and −4.19 dBTP.

- The branches expand fastest at frame 62 (2.583 s). I moved the water crest two frames later and kept the earlier sideways sweep audible.
- The second glass slide now spans 15.60–17.90 s. I stretched the existing slide, blended in the softer glass texture and lowered its crest by 2 dB. It peaks at 16.75 s as the branch opens.
- The vesicle opens gently at 8.75 s, so I lowered the pop by 3 dB. I softened the foreground tick at 23.75 s by 2 dB to keep it part of the moving row.

The current cues.json builds version 2 from the unchanged music and 13 effects. The old mixes, effects and cues_v1.json remain available. Both mixes match version 1 sample for sample outside the four edited cues. The preview video is unchanged.

**Picture note.** Let the 23.75 s shaft step lead straight into the turn along the ridge. The row only becomes easy to read in the last second. Starting the turn about half a second earlier would give that reveal more time.

## Version 1 · original listening notes

**Cut with mix_B.wav first.** The lower cello enters clearly against the water. It leaves room for the first glass slide, then the bow carries through the grey slice and the tune returns as the ridge appears. A is brighter and its first swell covers more of the dive.

### Delivery

Start either mix at picture zero. Each mix and each music stem contains 1,260,000 stereo sample frames at 48 kHz, 24-bit PCM. That is 26.250 seconds or 630 frames at 24 fps. Both mixes use the same 13 effects.

| File | Integrated loudness | True peak | Loudness range |
|---|---:|---:|---:|
| mix_A.wav | −16.10 LUFS | −4.07 dBTP | 11.3 LU |
| mix_B.wav | −16.07 LUFS | −3.47 dBTP | 8.9 LU |

All sound came from OpenAI Sound. I auditioned each take and the final edits. I trimmed the pickups, narrowed B for mono playback, stretched each recorded bow decay under the grey slice and shaped the effects with filtering, timing and gain edits. The 96 BPM grid gives two beats of pickup and ten bars in 4/4. The players’ phrasing floats around it.

To change a cue, start with music_A.wav or music_B.wav at unity and add the effects according to cues.json. Each start_s includes the lead-in. The sync_s value marks the action. Fades use half-cosine amplitude curves. Both rebuilt mixes matched the exported audio within one 24-bit sample value. All files begin and end at zero.

### What to check against moving picture

Timing follows the approved sound order. I have not seen the moving cut yet.

- **Dive and glass.** The rush peaks at 2.50 s. The three slides crest at 5.95, 16.30 and 19.15 s. The second has a coarse scrape. If the plane looks effortless, lower that slide by 2 dB.
- **Fusion and gate.** The release at 8.75 s still suggests a tiny bubble. If it makes the vesicle look as if it bursts, lower fusion by 3 dB and keep the scatter. Check that the seed sound at 11.50 s meets the first visible gate movement.
- **Grey and colour.** Check the held bow across the still image and the cello’s return at 21.25 s. Leave the short breath before the return.
- **Motors.** The neighbours move independently. Align only the foreground tick at 23.75 s to the shaft step. If it reads as a mechanical latch, lower step by 2 dB.

For the timing check I used the loudest 100 ms window for water and glass, and 5 ms for fusion, gate and shaft. Each window is centred on the specified time. The effects suggest magnified touch and are interpretive.
