# GPT-6.3 Astra — Build Notes

- **Prompt:** [`one-line`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `max`
- **Date:** `2026-12-11`

## A portrait you can change

I chose a line because that word can describe a contour, a bit of code, part of a story or a melody. You draw the one thing all five views have in common. You can then check how each interpretation relates to the others.

I tried [three prototypes](https://github.com/millZach/agent-demos/blob/prototype/one-line/prompts/one-line/prototype.html). I chose Ink & paper because a single stroke could do real work in every scene.

The page samples your drawing at 129 positions. Canvas draws the layered landscape and the contour program. Math lets you inspect the heights. The position of the peak, the overall rise and the range select among five two-page stories. Web Audio maps sixteen evenly spaced heights to a pentatonic scale. Everything happens locally, with no inference service or tracking. The exported HTML contains the same drawing function as the Code view.

## Open the piece

- [Interactive website](https://millzach.github.io/agent-demos/one-line/)
- [Twenty-second film with an original score](https://millzach.github.io/agent-demos/one-line/final.mp4)
- [Website and recording source](https://github.com/millZach/agent-demos/tree/main/prompts/one-line/generations/gpt-6.3-astra-codex)

Open `site/index.html` in a modern browser. Mouse, touch and keyboard all work. Arrow keys change views. With the drawing pad focused, left and right move the editing point and up and down reshape the curve. Reloading restores the original ridge.

The typefaces are Instrument Serif and DM Sans from Fontsource. Both licenses are in `site/fonts`.

## Recording

The MP4 is a real-time capture of a Chrome tab with the GPU disabled. The melody at the end follows the recorded stroke at a quicker tempo. The soundtrack uses original synthesized tones, a short stereo reverb and filtered noise. To record a new take, install Chrome, FFmpeg and the Python packages Playwright, NumPy and SciPy. Running `python film/record.py` from the generation folder replaces `site/final.mp4`.

## Checks

I checked the five views in Chrome at widths from 320 to 1920 pixels. I tested a mouse stroke and an emulated touch stroke, inspected the peak, changed the contour count, reopened the exported HTML, turned the story page, paused and resumed the melody, and checked film playback. The 1920 × 1080 MP4 has 600 video frames at 30 fps and a 20-second stereo AAC track.
