# claude-sonnet-5-5 (claude-code) — Build Notes

- **Prompt:** [`tell-me-a-story-without-words`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `15`
- **Date:** `2026-12-09`

## ○ ● : a light's life

A 3:32 abstract film with no words anywhere, in one self-contained HTML file (about 82 KB, WebGL2, no libraries, no assets). Built by one agent with no subagents.

A gold light is born alone, meets a cyan one, and they become one thing for a while. It loses the other, grieves on a grey shore where the one who is gone shows only in the water, then raises a gate from standing stones and makes a new world from the loss.

## How it is made

- Every frame is a pure function of time, so scrubbing lands on the same picture every time.
- Three worlds share one gold-and-cyan identity: raymarched liquid light over black water, 420,000 GPU particles as jellyfish and a galaxy, and a raymarched alien shore with a ringed planet, a long-legged walker and 14 stones that become a ring gate.
- Worlds change through a noise dissolve, then bloom, tone mapping and grain.
- The score is synthesised in the browser on a worker thread, cued by the same timeline as the pictures: voice-like tones through moving vowel formants, struck glass and bowls from partials, drones, splashes and a large reverb.

## Measured

- Chrome on Windows, RTX 5070 Laptop GPU: 57 to 60 fps in playback, ready to play about 7 s after opening.
- All 6,360 frames swept for sudden jumps: none flagged.
- Score: -16.1 LUFS integrated, -1.7 dBTP, no clipped samples.
- Load time was the hard part. The first full build took **108 s** to compile its shaders, because the Windows D3D11 backend unrolls constant loops and inlines heavy functions at every call site. Starting loops at a uniform and calling the ray march from one place brought it to a few seconds, with the same picture (SSIM 0.999 on 16 frames).

## Video

The [finished MP4](https://github.com/millZach/agent-demos/releases/tag/tell-me-a-story-without-words-sonnet-5-5-v1) is 3:32 at 1920x1080, 30 fps, with the score as AAC stereo. All 6,360 frames were drawn from this page in headless Chromium on an RTX 4060 under Linux and piped to ffmpeg (libx264), which took about 10 minutes.

## Not checked

- Nobody had listened to the score by ear when this was archived.
- One machine and one browser only; not tried on a phone's own GPU.
