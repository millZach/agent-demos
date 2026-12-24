# Bubbles All the Way Up by Claude Opus 5.6

[Read the prompt](https://github.com/millZach/agent-demos/blob/main/prompts/bubbles-all-the-way-up/prompt.md) · [Source code](https://github.com/millZach/agent-demos/tree/main/prompts/bubbles-all-the-way-up/generations/claude-opus-5-6-claude-code/source) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/bubbles-all-the-way-up/generations/claude-opus-5-6-claude-code/models)

Claude Opus 5.6 made this film on December 23 and 24, 2026, in Claude Code, run from T3 Code. It is one endless backward move of 57.6 seconds in 2560x1440 at 60 pictures a second, from the smallest thing there is to all the galaxies, and at every size something is blowing bubbles. The film itself is not in this repository, only the prompt, the code and the models.

## The way out

- **0:00 Foam:** Wet soap foam from very close. It stands for the foam that space itself may be made of.
- **0:05 Proton and atom:** Three glass beads in a trembling skin, twelve such balls packed together, and then a great emptiness with a faint haze around it.
- **0:12 A planet:** A ringed giant full of storms. It turns out to be a reflection on a soap bubble.
- **0:20 The girl:** She blows the bubble from a wire loop, in the cabin of a spaceship.
- **0:25 The window:** Out through it, along the hull, to the real planet with its ring.
- **0:35 Star, cloud and galaxy:** The star has blown a bubble into the gas around it, and dying stars have blown holes into the galaxy.
- **0:48 The web:** All galaxies sit on the walls of huge empty rooms. The walls turn wet, and it is the foam of the first frame again.

## How it is made

- **Separate worlds, one camera:** No single scene can hold sizes from 10⁻³⁵ to 10²⁶ meters. So every place is a world of its own in its own unit of length, and `source/src/path.py` gives all of them the same backward move.
- **Layers of light:** Each place is drawn as a see-through picture that still holds the full range of light. Where one place sits inside the next, the larger one is drawn in two halves, behind and in front.
- **Joined at the end:** `source/tools/join.py` lays the layers over each other from the largest to the smallest and only then turns light into a picture, with one white balance and contrast for all.
- **Soap:** The colors come from the thickness of the film alone, as in real soap. The currents on it are a computed flow. The foam is packed from bubbles that pull their walls tight while each keeps its volume.
- **Girl, cabin and ship:** Everything is modeled by scripts. No downloaded models, photos or skies, and no AI pictures. She is invented. Her hands come from the hand kit of [Wide Open](https://github.com/millZach/agent-demos/tree/main/prompts/wide-open), an earlier film by the same model.
- **Planet, gas and galaxy:** The weather of the planet is a computed flow. The galaxy grew from three million stars and a sheet of gas under their own gravity.

## What was measured

- The sound is exactly 57.6 seconds long (2,764,800 samples), so it loops without a gap. Loudness is -15.1 LUFS with a -1.5 dB peak.
- The girl's hand-over from the cabin to the ship at 0:28.4 is equal to the pixel in both scenes.
- Grain in the cabin used to stand still on the screen like dirt on a pane. Half of it sat in the same place in the next picture, now 3 percent does.
- All 3,456 pictures were read completely; none is missing, broken or black. The finished file has 2560x1440 pixels, 3,456 pictures in even steps of 1/60 second, and 644 MB.
- From one picture to the next, nothing changes more than 1.4 times as much as in the pictures around it, so there is no jump. The step from the last picture to the first is as large as the steps beside it (4.53 against 4.56 and 4.46), so the loop does not show.
- Blender can drop lamps by chance when they light only chosen things. All 564 pictures of the girl were compared with their neighbors, and no lamp is missing.
- The code in this folder was set up from nothing in an empty folder, and the star at 38 seconds was drawn with it at 960x540. It matches the film's own code to within one part in 80,000 of full white. The other places were not drawn from this copy.
- The code was copied by a script that follows every import and stops when a private word is left. The copies of the models are rounded to steps of 0.015 millimeters, so that they take less space.

## What is not perfect

- Nobody has seen the foam of space, and nobody can photograph a proton or an atom. Those places are inventions that follow what is known. That everything ends as soap is made up.
- The movement of the foam is not the same twice: threads add up in a different order. A new build gives a very similar foam, not this one.
- A new build also gives a similar planet, not the same one.
- The recordings, the sound effects and the computed data are not included, so the exact film cannot be rebuilt from this folder alone.

## Drawing a picture yourself

`source/README.md` has the whole way. The star at 38 seconds needs no models:

```bash
bash star/all.sh
tools/b src/render.py -- star 38 38.01 fps=30 size=1280x720 spp=64 view=jpg
```

The files in `models/` open in Blender 5.2 as they are: `cabin`, `girl`, `window`, `hull` and `ship`. `girl` holds only what the camera sees of her: head and neck down to the collar, hands from the cuffs on, and a part of her hair.

## Credits of all sound (A2, the version of the film)
The music was written for this film by Claude, note by note (`scores.py`), and is played from real recordings (`player.py`); no music generator was used. **The sound effects were made with GPT-6.3 Astra (its Sound plugin)**, except seven real recordings listed below. Every recording is CC0, given to the public domain by its maker: no credit has to be shown, nothing was paid. Naming them is a matter of thanks.

### Sound effects made with GPT-6.3 Astra
| file in `sound/in/astra` | where it is heard |
|---|---|
| `01_foam_bed.wav` | the bed of foam, 52.8 to 5 s |
| `03_pops_small.wav` | the small bubbles that burst at 54.9, 57.3, 0.6 and 1.8 s, and the droplet that lands at 1.5 s |
| `04_wall_snaps.wav` | the large wall that snaps at 56.4 s |
| `05_tunnel_drop.wav` | the tunnel that closes at 1.2 s |
| `07_deep_pop.wav` | the fizz after the pop at 3.6 s |
| `11_slips_out.wav` | the pair slips out at 6.9 s |
| `12_swallowed.wav` | the neighbour swallows it at 7.5 s |
| `13_wheat.wav` | the straw at the sides, 11.5 to 17 s |
| `14_huge_bubble_shakes.wav` | the planet that trembles at 19.35 and shakes at 19.8 s |
| `16_leaves_the_wire.wav` | the bubble that leaves the wire at 22.5 s |
| `18_ship.wav` | the ship, under the recorded hum |
| `21_giant_breath_out.wav` | the depth of the gigantic breath, 55.0 to 59.6 s |
| `22_skin_is_stretched.wav` | the skin is pulled, 3.1 to 4.4 s |
| `23_skin_lets_go.wav` | the skin lets go at 4.5 s |
| `24_two_bubbles_become_one.wav` | two bubbles become one at 3.0 s |
| `25_soft_deep_pop.wav` | the dull pop at 3.6 s, and the push of air under the large wall |
| `26_honey_pulled.wav` | honey is drawn out, 5.4 to 6.1 s |
| `27_strand_parts.wav` | the strand that parts at 6.3 s |
| `28_wheat_even.wav` | the wind and the straw, 11.5 to 17 s |

### Sound effects from real recordings
| what | recording | page | licence |
|---|---|---|---|
| she blows; also the air of the gigantic breath, slowed down | Inflating a party balloon (slow), by xkeril | https://freesound.org/s/760345/ | CC0 1.0 |
| the air of the gigantic breath, slowed down | blowing.wav, by Freeman213SG | https://freesound.org/s/326047/ | CC0 1.0 |
| a small breath in before the laugh | Girl, female, inhale, exhale, sigh, breathing.wav, by SpliceSound | https://freesound.org/s/218309/ | CC0 1.0 |
| she laughs | giggles_girl_daughter, by 3LMN_audio | https://freesound.org/s/754382/ | CC0 1.0 |
| hum of the ship | G45-32-Submarine Big Interior.wav, by craigsmith | https://freesound.org/s/438734/ | CC0 1.0 |
| hum of the ship: a fan | Humming of a fan, by edhutschek | https://freesound.org/s/219247/ | CC0 1.0 |
| hum of the ship: air | Ambient Industrial Ventilation Soundscape, by amenhotepIV | https://freesound.org/s/166014/ | CC0 1.0 |

### Instruments of the music
| what | recording | page | licence |
|---|---|---|---|
| violins, violas, cellos, solo violin, some double bass | VSCO 2 Community Edition, by Versilian Studios (Sam Gossner) | https://github.com/sgossner/VSCO-2-CE | CC0 1.0 |
| cello, one player inside the section | Karoryfer x bigcat cello | https://github.com/sfzinstruments/karoryfer-bigcat.cello | CC0 1.0 |
| double basses | D. Smolken's double bass | https://github.com/sfzinstruments/dsmolken.double-bass | CC0 1.0 |
| wine glasses, rubbed with a finger | Versilian Community Sample Library (VCSL) | https://github.com/sgossner/VCSL | CC0 1.0 |
| handpan, twelve notes of one instrument | "Handpan" notes 587407 to 587418, by GAMEDRIX974 | https://freesound.org/people/GAMEDRIX974/packs/33041/ | CC0 1.0 |
| wine glasses, struck | Wine Glass Tuned To 400Hz, by Kinoton | https://freesound.org/s/352063/ | CC0 1.0 |
| wine glasses, struck | Wine Glass Tones, by Zott820 | https://freesound.org/s/209581/ | CC0 1.0 |
| wine glasses, struck | Wine Glass Medium Low, by +Elias+ | https://freesound.org/s/716907/ | CC0 1.0 |
| wine glasses, struck | 200809-WINE GLASS STRIKES 2.WAV, by tbsounddesigns | https://freesound.org/s/530243/ | CC0 1.0 |
| wine glasses, struck | Wine glass tinkles, by jhumbucker | https://freesound.org/s/193823/ | CC0 1.0 |
| wine glasses, struck | Glass and chrystal ping ding, by bozerikje | https://freesound.org/s/478038/ | CC0 1.0 |

### Rooms (recorded echoes of real halls)
| what | recording | page | licence |
|---|---|---|---|
| the hall of the music | IR Hall Close, by ana.conser | https://freesound.org/s/853195/ | CC0 1.0 |
| the large hall from the window on | IR_ST_Hall_05.wav, by Tim_Verberne | https://freesound.org/s/537651/ | CC0 1.0 |
| the small room of the near sounds | IR OrchestraRoom, by ana.conser | https://freesound.org/s/853196/ | CC0 1.0 |
| the wide room of the breath and the deep sounds | IR_Cathedral_5m_Stereo.wav, by Nox_Sound | https://freesound.org/s/648945/ | CC0 1.0 |

### Only in the first round (A, B and C, not in A2)
Also CC0, no longer in the film: WIND, Wind through Wheatfield.wav by Uganda (38976), Wobble_plastic_7.wav by deleted_user_2104797 (148991), Jelly Wobbling on Plate 2.wav by lolamadeus (181918), JrF_D_AquaSelzer_test.wav by blaukreuz (240574), Wheat in the Wind by bdvictor (240914), Wobbly Platic by stomachache (251699), mouth pops - dry.flac by cbenci (325584), Hair Gel tube noises.wav by Mrthenoronha (371540), sticky smack by ssierra1202 (391962), pop.aiff by sebtv (431592), Tiny Bubbles.wav by joewrightmusic (434636), SOAPING by SamuelGremaud (520926), Drop - Water by mattfinarelli (533146), Single drip - dripping by Mega-X-stream (546279), Rubber Mask Stretch, Wet.wav by bmacphail (569533), Shaving foam on hand (version1) by MicheleFalleri (578460), Shaving foam on face by MicheleFalleri (578461), Shaving foam on hand (version2) by MicheleFalleri (578463), Jabon en espuma .aif by Fbela2001 (586061), Gel Squelches.wav by mincedbeats (593990), Mouth pop 2 by hollandm (691907), Slime stretching and squeezing by greenlinker (794270), Sodacan fizz (RAW) by Sadiquecat (817048), Shaving Brush by decadylan (825812).
