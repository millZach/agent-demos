# Hanagasumi by Claude Sonnet 5.6

A floating island city at golden hour that you can fly around in the browser (Three.js, WebGL2, no build step), plus a 20 second film drawn by the same code.

- [Watch the film with sound](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/hanagasumi/generations/claude-sonnet-5-6-claude-code/final.mp4) (1920x1080, 60 fps)
- The page needs a desktop-class graphics card. It opens with view buttons and a "Watch the tour" button that flies the film's path with its music.

## In the world

A city with a castle and pagodas, a festival square with a drum tower and bon dancers, a village with rice terraces and a water wheel, a lake with fishing boats, a giant cherry tree, groves in bloom, waterfalls off the rim and flocks of cranes.

## The film

| Time | Shot |
|---|---|
| 0.00 to 2.77 | A woman casts from a boat on the lake |
| 2.77 to 5.44 | Down a street into the festival square |
| 5.44 to 6.79 | Rice terraces |
| 6.79 to 8.12 | The water wheel |
| 8.12 to 10.81 | The giant cherry |
| 10.81 to 13.50 | Up past the pagoda into the sun |
| 13.50 to 20.00 | The whole island, pulling back as the cranes follow |

Cuts fall on the beats of the music.

## How it was made

One lead Claude Sonnet 5.6 session at extra high effort, with every subagent also Claude Sonnet 5.6 at extra high effort: a foundation builder, separate builders for the city, village, water, nature, people and light, a harsh critic, an integrator, a music maker and a film maker. A check of the subagent logs found no other model and no server tools.

The work took about 370 minutes of wall time, not counting a pause of about 105 minutes that the owner asked for while another render finished. The final render of 1200 frames took 5 minutes 36 seconds on an RTX 4060, and the two-pass encode 40 seconds.

## Music

Three 20 second instrumentals were made with ElevenLabs Music (`music_v2_5`). The owner picked the second, koto and fingerpicked guitar at about 89.5 BPM. About 2,920 credits were used across all takes.

## Checks

- The MP4: 1920x1080, 60 fps, 1200 frames, 20.000 s, H.264 and AAC, -14.1 LUFS, true peak -1.6 dBFS.
- Frames are identical whatever order they are drawn in.
- The camera stays at least 1.17 m clear of geometry.
- On a Windows laptop with an RTX 5070 in headless Chrome at 1080p, the explorable world ran at a median of about 60 fps across 14 views, dipping to 30 fps on three of them.

## Known limits

- The live tour has no motion blur and less distant detail than the film.
- The tour has a short hitch on its first frame.
- Not tried in Safari, Firefox or on a real phone.

## Rebuild

The page is plain files: serve this folder with any static web server and open `index.html`. `tools/` holds the screenshot and film scripts. They expect a Linux machine reachable over SSH for rendering (set `SHOT_HOST`), with Node, Chromium and ffmpeg.
