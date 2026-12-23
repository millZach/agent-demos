# air: lit air, dust, the blue, lace in the smoke, jewels

**READY 19:13 (22 December): the breath of the healer. Changed frames: 612 to 918, nothing else.** It lies in `air/next/` and is NOT switched on, because the rough film still has pieces waiting (728 to 818, 820 to 918) that would pick it up in the middle. To switch it on, on the laptop in the project folder:
```
cp air/next/{lace,thin,api,petals,mouth}.py air/ && python tools/farm.py --who air -- true
```
- The stems begin between the healer's lips at every moment. `mouth.py` asks `people/cast.py` for the head at load, nothing is baked, so **a change of `cast.py` needs nothing here**. The first metre of every stem goes along with the head (`lip x/y/z` in `values()`).
- One pale thin breath leaves the lips, sinks a little and drifts to the right in the picture, parts below the chin at different depths, and the vine comes out of it beside the head (`breath()` in `lace.py`). The big flower over the head gets a stem from each side.
- Eyes and brows stay free by a field in the geometry nodes: seen from our eyes every thread flows round them, also when the lace comes apart (`face x/y/z`, `face free`).
- `air/next/face.py` counts threads in front of the eyes (processor only): none, the whole range in steps of 1 to 14 frames. The old stems, as a test of the count: 12 to 40 pieces at 671, 730, 789 and 848.
- `air/next/same.py`: dust, pot smoke, petals and the high lace of the dance are the same to the last digit (frames 600, 930, 1000, 3500, 3600, 3780). At most 20 layers behind one another.
- Looked at: 624, 648, 690, 740, 800, 860, 902, 920 at 1280x720 with the real healer in the river's light on a plain floor (`air/next/shot.py`, 1.5 GB, light): `look/air/sheet_lips.jpg`, `sheet_lips2.jpg`. Not looked at: in the whole room, at 2560x1440, and in movement.
- Tried and dropped: stems that part at the height of the lips (a moustache), a dense puff (a white beard).

## Calls (stand since 16:05, 22 December; names stay)
```python
import parts; air = parts.get("air")
h = air.load("final")                  # the scene's camera must exist. Loads only what look.RANGE shows (lace 10-19 and 57.9-65.5 s, jewels 9.2-30.2 and 57.9-64.8 s, petals 14-19.7 s, the smoke column and its riders 20.6-30.2 s)
air.infect(objects)                    # the blue, worked into the materials of these objects. Once, if the run touches 6.9-28.8 s or 58.1-66.7 s. Kind is guessed from the names of materials
air.breathe(objects, f0, f1)           # floor (geometry nodes), mats, posts and what stands on them (delta channels, so your own keys stay untouched), 9 to 21.6 s
air.animate(h, f0, f1)                 # keys everything, after infect(). May be called for several stretches
air.set_time(h, t)                     # instead of animate, for one still
air.values(t)                          # all numbers at time t. The lead's faders are in here: amount (the blue, 0 to 1), rich, lace, lace_gain, jewels, dust, haze, smoke
```
Override for single materials: `air.infect([obj], "cloth", ground=.8, most=.7, until=14, after=.25)`: ground = how much of the real colour stays between the figures, most = strength, until = plain again from that second on, after = strength at 58 to 66.5 s, metal, relief, size (m of a scale), motif (m of a rosette), flow = direction of the grain.

## Kinds
| kind | materials | what happens |
|---|---|---|
| floor, post, mat | plank, post, bark, straw, wicker | scales flip over one by one, rosettes open on the beat, the real grain (attribute `st`) starts to run. After 58 s half as strong |
| cloth | cloth, linen, shirt, tunic, people_top, trousers, blanket, cushion, hammock | woven figures, ground stays, a little stronger on every beat; after 58 s a quarter |
| man | face_man_shirt, face_man_trousers, face_man_blanket | the stranger: as cloth, but deep blue, turquoise and gold (`scheme=1`) and .58 after 58 s |
| hand | hands_skin_us | 7.6 to 13 s, plain skin from 14.5 s on and at the end |
| face | people_skin, people_face, face_*, skin_him | a shimmer at the edges only, gone by 14 s. None at all after 58 s, also none on hair, teeth, eyes, arms and hands |
| iris | rafter, leaf, cord (the roof) | long fibres down the slope: amber at the hole, green, teal, blue, violet; rafters pale. From the eaves 13.2 s to the hole 19 s; drains 63.2 to 66 s |
| cup | hands_wood | as wood, fine |
**Left plain** (name contains): brew, glass, eye, iris, cornea, sclera, pupil, flame, ember, candle, teeth, tooth, tongue, gum, water, sky, thread, cotton, bubble, curl, wax, brass, iron, steel, cap, clay, bowl, petal, green, moss, wick, leather, sole, nail, lash, brow, hair, glow, lamp, light. Also anything clear or shining by itself.

## How it works
- `thin.py`: ONE object `air thin` holds the pane 5 mm in front of the camera, the dust discs and the lace, because the Raycast node can only leave out things of the same object (`Self Hit`). It hangs on whatever camera the scene has.
- `visor.py`: the pane's shader finds how far the ray goes, takes 7 points on the way and asks for each if the sun reaches it. Real posts, people and thatch cut the shafts. No volume. The sun comes from `river/sky.py`.
- `blue.py` + `infect.py`: node groups `air blue`, `air iris`, `air flow`, `air flow st`, with keyed Value nodes (time, amount, rich, flow, beat, pulse). `arrival()` says when the blue gets to a point of the room.
- `lace.py`: FLOWERS is the list of lace flowers (direction and distance from our eyes, radius, petals, start). `python air/lace.py` draws the plan to `look/air/lace_plan.png` without Blender.
- `jewels.py`: NEAR is the list of stones close to our eyes. `breathing.py`, `dust.py`.
- `blender -b --factory-startup -t 4 -P air/check.py` builds everything in 8 s on the processor (no card, no queue). `air/t4.py` renders my stand-in room.
- Dust and lace threads are see-through for the air; other people's see-through sheets are not: the air ends at them.

## State, 22 December, 17:05
- **FRAME 1674 IS READY for the still** as far as `air` is concerned (seen at 1920x1080, 64 samples, in the whole room: `out/air/still/1674.jpg`). The spiral in the opening is soft smoke with width and drift now, the thatch behind it is crisp. No black: 0 pixels differ between 32 and 200 transparent bounces.
- **Even haze gone.** `haze` is .002 (was .007), but most of the beige veil was the pane's own smoke body: `smoke_density` in `visor.py` had a thin even layer everywhere and a broad body towards us. Both are cut. Measured with `python air/veil.py <with> <without> 0330 0660` (whole room, same build, nothing missing): the darkest 2 percent have the value 1.9 at frame 200, 2.6 at 330, 1.8 at 660; without air .7 to .9. `air/terms.py` tells what each part of the pane adds.
- **The river builder's first test (haze adds only 1 to 3 levels) was made while the pane was blocked:** `hands_head_face` stands 5 to 8 mm in front of the lens and ended every depth ray. `visor.SKIP` now starts the ray 3 cm out. Anything see-through that is put nearer than that is ignored by the air, anything further out ends it.
- **Black blots, 14.5 to 20.5 s: found and fixed.** Our strips lay up to 40 deep behind one another, also the ones that showed nothing. Each takes one of the scene's 32 transparent bounces, and beyond the limit Cycles paints black. Now what shows nothing has no width, the smoke has fewer strands and calmer paths, and its fine folds are painted. `air/depth.py` counts the layers (processor only), `air/room200.py` renders every frame with 32 and with 200 bounces, and `air/black.py` compares them. Keep our own layers under about 20: leaves, hair and petals of the others need the rest.
- **Smoke of the clay pot:** one soft blue-grey ribbon at the mouth, wide and thin from half a metre up, about a third as dense as before.
- **Smoke column, from 20.7 s, never switched off** (`helix`, `pulses` in `thin.py`, `riders.py`): 11 strands wind up into the roof hole, tighter until 27.5 s; one pulse of light starts up on every beat; 120 glowing petals and stones ride along. Faders in `values()`: column, column_up, tight, column_spin.
- **Lace** comes apart from 14.015 s, wisps until 15.8 s, nothing after 16.6 s.
- **The stranger's clothes, 17:20:** they had no pattern because the word "face" in `face_man_shirt` came before "shirt" in the list (`WORDS` in `infect.py`). Garment words are asked first now. The builder's code loads him only from 3.0 to 5.5 s in the early room, so his early clothes never show the pattern.
- **Blue specks at 66 s are not ours:** they are `bloom_burst_scales` of the `bloom` builder. `air/whois.py` tells whose thing is at a point of the picture (processor only, about 15 s).
- **Breath, checked by measuring (`air/breathtest.py`):** the floor rises up to 21 mm, starts after 9 s and is back at exactly 0 by 21.5 s. Mats and the altar cloth follow the wave point by point; bowls, candles, pots and drum rise by what the floor does under them. Before 17:30 the floor could come 11 mm through the cloth, now .6 mm at most (the stiff drum 2 mm).
- **Lace break-up at 14.7 s at film settings** (2560x1440, 64 samples, motion blur, whole room): 18 to 33 s a frame, 6.7 GB. `air` itself adds about .05 GB when loaded.
- **New ends, 18:10 (room to 29.8 s and to 72.3 s):** nothing of ours switches off. We rise past the column, riders, jewels and dust; from 29.2 s none of it is in the picture (counted with `air/leftover.py`), and haze and smoke of the pane are exactly 0 from 28.5 s on. All numbers from `values(t)` run without a jump to 72.35 s and hold after 70 s. The blue is out of everything by 66.7 s, when the room stops putting it in.
- **Tried and dropped:** fewer and brighter sun shafts (`visor.py`, 2.9 instead of 1.35). In the real room they were hardly easier to see.
- **Open: the room itself got lighter in the dark parts.** At 17:41 and 17:55 the darkest 2 percent were 8.2 at frame 330 and 6.7 at 660, with the same thin air that gave 2.6 and 1.8 at 16:43. There is no picture of that later room without air, so it is not known whether the air or something else did it (the people were rebuilt in between and lost hair). To find out: render 330 and 660 once with and once without `air` (`ONLY=`) from one build, then `python air/veil.py <with> <without> 0330 0660`.
- **Flight through the spiral looked at in the whole room** (`look/bloom/rise/1698` to `1752`, copies in `out/air/roof/`, together in `look/air/sheet_roof.jpg`): the arms open around us, are wide soft bands at 1728 and out of the picture by about 1740. Nothing switches off. Loading ends at 30.2 s, the room ends at 29.8 s.
- **Blue looked at in the rough film**, 480 to 618: hands, bowl, then floor, `look/air/sheet_rough.jpg`.
- **Never change `tools/b` while jobs wait in it.** Bash reads a script while it runs; one of my waiting jobs died that way.
