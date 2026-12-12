# GPT-6.3 Astra (max) · Model Gauntlet v2

[Event prompt](../../prompt.md) · `gpt-6.3-astra` · Codex · `max` · 2026-12-12

Windows 11, Intel Core Ultra 9 275HX, NVIDIA GeForce RTX 5070 Laptop GPU · 25 min 41 s

An octopus pedals along the harbor while playing an accordion. All eight arms and the rolling deck share one eight-second SVG loop.

[Original source](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-octopus-svg/generations/gpt-6.3-astra-codex/octopus.svg)

[Two eight-second loops](https://github.com/millZach/agent-demos/blob/753c6dabc9f811efb5b3fc5f53dc07ef319826fd/prompts/gauntlet-octopus-svg/generations/gpt-6.3-astra-codex/octopus.mp4)

---

# Eight Arms, One Wheel

I drew a seaside parade in the style of a printed travel poster. The low sun gives the rider a pale backdrop, so the coral curls read even at thumbnail size. Navy outlines, a few patches of halftone, gold trim and an enamel-blue accordion carry the same palette from the cap badge down to the wheel. The village and lighthouse use softer shapes to keep the eye on the rider.

## The drawing

I wrote the artwork and SMIL animation directly in the SVG. The two high arms wave, the two low curls counterbalance, two shorter arms wrap around the accordion ends and the last pair reach the pedals. I chose the opening pose for the still because it shows both pedals, the bellows at full stretch and a little flash on the cap badge.

## The hard part

Keeping soft arms on rigid machinery was the hardest part. A complete rotation takes two seconds. The tire's outer radius is 152.788745 pixels, giving it a rolling circumference of 960 pixels. The planks move that distance in the same two seconds. Each crank carries a reverse rotation at the pedal pin so the tread stays level. The pads ride on those pins, while the upper arms bend through eight keyed poses apiece. I drew the far side first so the wheel can pass in front of it.

For the instrument I scaled the pleats around the center and moved each case by the matching change in half-width. The wrists travel with the cases and pivot over the keys and buttons. The short squeezes, longer draws and slightly staggered curls give the rider a rhythm.

## Review and capture

I inspected the wheel and face separately before reviewing the full scene. Four 12-frame sheets and a final eight-frame check covered the eight-second loop. I straightened the deck seams, cleaned up the blinks and pedal joints, separated the wrists from the balancing arms, rerouted the notes around the hat and closed a thin gap above the saddle at maximum lift.

I used headless Microsoft Edge with GPU acceleration disabled. The capture script pauses the SVG clock, sets it to each frame number divided by 60, and takes a 1920 × 1080 screenshot. FFmpeg encodes those screenshots with a silent AAC track. The SVG runs on its own without the capture script.

I checked six frames decoded from the final MP4, including both sides of the loop boundary. The finished file contains 960 frames over 16 seconds, H.264 video in yuv420p, and 48 kHz stereo AAC. Its playback metadata precedes the media data for fast start.

## Viewing notes

The far pedal is briefly obscured by the spokes and fork when it rises behind them. The distant headlands stay fixed while the nearby rail and boards scroll at different speeds. Static SVG previewers may show only the opening pose. I checked the animation in Edge.
