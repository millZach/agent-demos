# claude-sonnet-5-5 (claude-code) — Build Notes

- **Prompt:** [`tell-me-a-story`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `15`
- **Date:** `2026-12-09`

## Approach & Architecture
Summarize how the agent planned, structured, and implemented the deliverable.

## Deliverables
- List the key output files (HTML demo, shaders, scripts, renders, stills, tests).

## Verification & Observations
- What worked well on the first try?
- Any visual artifacts, edge cases, performance notes, or manual interventions?

## Imported Run Notes

# "&": a short film about holding on

A 3:39 film in one self-contained HTML file. The ampersand was once recited as the 27th letter of the alphabet. It gets dropped, takes up holding things together, and spends a lifetime with two people, June and Arlo, until a full stop comes for each of them.

## How it is made

- Every frame is drawn with Canvas 2D as a pure function of time, so scrubbing lands on the same picture every time.
- The ampersand is one calligraphic stroke through 24 points, so it can be written, bent, slumped, split in two and stretched into a thread.
- The house, tree, rain, leaves, sun and moon are made of the words that name them.
- The score and sound effects are synthesised in JavaScript when the page loads. The alphabet types itself in the rhythm of the alphabet song, which stops short of its last note where the ampersand arrives.
- Open-licensed fonts (EB Garamond, Playfair Display, Jost, Caveat) are embedded. There are no other assets and no network calls.

## Run conditions

- One agent, no sub-agents, no human edits.
- The reasoning effort is the numeric value the session reported.

## What was checked

- Played in headless Chrome through the real play button, 58 to 60 frames per second at three heavy points, no page errors.
- Frame-by-frame sweep for unintended jumps; the remaining ones are deliberate cuts, lightning and fades.
- Score measured at -14.9 LUFS, -1.7 dBFS peak, no clipping, no silent gaps. Nobody has listened to it as part of this run.
