# Claude Sonnet 5.5 (xhigh, Claude Code) — Build Notes

- **Prompt:** [`starbloom-galaxy`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-11`

## Approach & Architecture
Summarize how the agent planned, structured, and implemented the deliverable.

## Deliverables
- List the key output files (HTML demo, shaders, scripts, renders, stills, tests).

## Verification & Observations
- What worked well on the first try?
- Any visual artifacts, edge cases, performance notes, or manual interventions?

## Imported Run Notes

## What this is

A 30-second, 1080x1350 (4:5), 30 fps Blender Cycles film with sound. The instrument, the galaxy, every texture and the song's
arrangement were built from code. Starbloom is a flower-shaped instrument of meteorite iron, aged silver and mother-of-pearl:
each petal is a tuned metal tongue, jointed stamens strike them, and silver strings run between the petal tips. A hidden inner
ring of organ pipes opens late in the film. It floats above a 3D spiral galaxy.

## How it was made

- **Manager:** Claude Sonnet 5.5 in Claude Code wrote the plan with the user, checked the builder's pictures and video at two
  stops, relayed notes, and ran the final render.
- **Builder:** one headless Claude Code session on Claude Sonnet 5.5 at xhigh effort (no other model, no web tools), working
  in Blender 5.2 (`blender -b`) and Python on a Linux box with an RTX 4060.
- **Final render:** shared Google Colab G4 (NVIDIA RTX PRO 6000 Blackwell), Cycles with OptiX, 192 samples (adaptive) plus
  denoising, 5.4 s a frame at the median (5.0 to 5.5 s). 900 frames in nine chunks of 100, each chunk checked (size, no black
  frame, no brightness jump, joins) on the way home. The run was paused once, at a chunk boundary, so another film could use the
  GPU, and nothing was lost.
- **Time and cost:** 7 hr 54 min from the first brief to the finished video (about 2 hr 15 min of that was waiting for the shared
  GPU and for review). The builder cost $22.17 at API prices (Sonnet 5.5: 13,117 input, 1,897,506 cache-write 1 h, 74,404,374
  cache-read, 711,097 output tokens; plus Haiku 5.5 web searches in the first turn, about $0.004).
- **Checks run by hand:** every one of the 115 tongue strikes in the score lands on a visible hammer, with 0.00 degrees of aim
  error; collision check between parts; frame check for black frames and brightness jumps across all 900 frames.
- **Known weak spot:** the left outer arm of the galaxy shows a little radial smear at full size.

## Sound

The song is "Deep Field" (C minor in 6/8, breaking into C major), composed for the film. It is made only from real recordings: no
synthesised sound and no AI-generated audio. The film is mastered to -16.0 LUFS integrated with a true peak of -1.7 dBTP.

- Instrument samples: Versilian Community Sample Library (VCSL), Creative Commons Zero 1.0, https://github.com/sgossner/VCSL
  (kalimba, vibraphone, hand chimes, marimba, concert harp, psaltery, pipe organ, recorders, glockenspiel).
- **Room (credit required, CC BY 4.0):** reverb from the York Minster Chapter House impulse response, from "The Acoustic
  Environment of York Minster's Chapter House" by Álvarez-Morales, L.; Lopez, M.; Álvarez-Corbacho, Á.,
  https://zenodo.org/records/4040994

## Editions

This folder's `final.mp4` is a smaller edition (1080x1350, H.264 crf 22, 38.5 MB) re-encoded from the master. The full-quality
master (H.264 crf 16, 94.6 MB) is on the GitHub Release linked in `generation.json`.

## Source

The scripts, the self-contained `final.blend` (164 MB, all textures packed) and the render driver stay with the run; this folder
holds the film, a contact sheet and these notes.
