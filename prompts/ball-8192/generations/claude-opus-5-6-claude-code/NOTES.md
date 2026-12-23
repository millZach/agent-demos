# Ball 8,192 by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/ball-8192.mp4) · [Download the 1440p60 master, 468 MB](https://github.com/millZach/agent-demos/releases/download/ball-8192-opus-5-6-v1/ball-8192-opus-5-6-1440p60.mp4) · [Download it in 1080p60, 210 MB](https://github.com/millZach/agent-demos/releases/download/ball-8192-opus-5-6-v1/ball-8192-opus-5-6-1080p60.mp4) · [Read the brief and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/ball-8192/prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22 and 23, 2026. It is one unbroken shot of 62 seconds. A ball goes round a ring, meets a dead end and becomes two. It remakes the idea of a 2D simulation, [One Spinning Arm vs Thousands of Balls](https://www.youtube.com/shorts/JN45PEsm3lE) by OrbRush, as a real machine of brass, steel and glass in an old brick workshop.

## The film

- **0:00 One ball:** The camera rides in the channel behind a single red ball that the steel arm pushes along. At 0:03.5 the ball meets the spike and becomes two.
- **0:05 The machine:** The camera leaves through the round port in the lid and rises until the whole machine is in view. Two, four, eight, sixteen.
- **0:17 Underneath:** It drops past the rim and slides under the glass floor. The balls roll over us and double at 0:17, 0:20, 0:23 and 0:25.6.
- **0:28 No room:** The camera comes up on the other side as the counter rolls over to 512. The heaps grow. At 4,096 hundreds of balls press against the lid, the arm jerks and hair-thin cracks run through the glass.
- **0:39 The burst:** The thirteenth doubling finds no room. The lid lifts and breaks, the bolts snap one after another and the brass wall tears open at the gate.
- **0:39.5 Almost no time:** Within half a second, time slows to a hundredth. The camera goes almost one and a half times round the cloud, dips below it and flies up through its middle, while balls still split in the air.
- **0:53 Time comes back:** Thousands of balls hit the floor. The bucket rings, and the stool goes over.
- **0:57 One more:** One red ball rolls to the piece of rail that still holds the dead end. It taps the spike at 1:01 and becomes two.

## How it was made

One lead wrote the simulation, the camera, the assembly and the checks. Four sub-agents, also Opus 5.6, each built one part: the machine and its balls, the workshop, the breaking glass and metal, and the sound. Every object is modelled in code. The photo textures of brick, concrete and wood are CC0 files from Poly Haven, listed in `src/workshop/NOTES.md`.

The movement comes from a simulation. A solver written in C++ for this film (`src/lead/sim.cpp`) moves every ball with friction, spin and contact, and an arm whose motor has limited strength. In the last round its gear cannot be turned backwards, so the arm stalls against the balls and stays there. The counts are exact after every doubling: 1, 2, 4, 8, up to 4,096. A second program (`src/lead/burst.cpp`) takes over at the thirteenth. It solves the balls together with 299 broken pieces of glass, brass and steel, the arm, the bucket and the stool. The splitting alone drives the cloud outward: each half needs room to grow. 8,192 balls leave the machine, and the red one makes it 8,193 in the last second.

Some of it is directed, because a film needs that:

- The bolts, the lid and the wall give way one after another on a fixed timetable.
- The piece of rail with the dead end is steered to the place of the last scene, another piece of rail is steered at the stool, and the red ball is guided to the spike.
- Balls and pieces that would hit the camera or block the red ball are pushed aside.
- The 4,350 smallest crumbs of glass and metal follow simple throwing curves.

The slow part is simulated at its real, slow times, so nothing is blended between frames. The camera path was planned from the same data and keeps clear of everything solid. The closest piece of glass passes 12 mm from the lens.

Five things were changed after the simulation, each by a small script that says what and why:

- The brass slats of the curved guide sink earlier and rise later than the simulation needs, so one can see them make way for the arm (`slats_wide.py`).
- The first doubling is slower. The camera is 6 cm away, and in the simulation both halves hopped out of the picture (`first_split.py`).
- Two of the 8,192 balls make way for the lens near the end (`nudge_balls.py`).
- One piece of glass that sprang out of the wreck during the last doubling, outside the picture, stays where it was (`wedge.py`).
- The stump of one snapped bolt stays inside its hole a moment longer. In the simulation it slid out through the solid brass rim (`stud.py`).

Blender 5.2.1 rendered 3,720 frames with Cycles at 2560x1440 and 48 samples, on a rented Linux machine with eight NVIDIA RTX 5090 cards that several other projects were using at the same time. The build time in the metadata runs from the first message to the finished film and includes waiting for those cards. The first rented machine went away during the night. The simulation was run again on the second one and gave the same numbers, bit for bit.

## Repairs after the first look

The final was already being rendered when Zach saw two faults: the arm seemed to cut through the curved guide, and it snapped back at the burst. The slats got more time, the arm got its one-way gear, and the last seconds in the drum and the whole burst were simulated and rendered again. Zach also asked for a second model as a reviewer. Astra 6.3 went through the film and found that the first ball left the picture while it doubled, that a ball streaked past the lens at 0:54, and that the two balls were out of view while the camera rises at 0:06. All three were repaired too. From 0:04 to 0:07 the camera keeps its path but now turns with the two balls, so one sees the arm push them round. Then it reviewed the repaired film from start to end. It found nothing that had to be repaired, but it noticed the stump of a bolt that showed through solid brass at 0:40. That was repaired as well.

## Sound

The music is an original piece for handpan and strings, written in `src/sound/music.py`. Every doubling falls on the first beat of a bar, and one long chord holds through the frozen burst. It is played with recordings of single notes: a real handpan, the VSCO 2 orchestra and a cello from the University of Iowa. Every other sound is cut from real recordings too, and starts from a list the simulation writes: which ball splits when, how far away it is, and on which side. `src/sound/SOURCES.md` lists every recording.

## Checks

- **Every picture:** a script checked all 3,720 frames for size, darkness, bright specks, grain, sudden changes against the frames before and after, and balls drawn in a wrong colour. The finished film was searched for black, repeated and jumping frames. Nothing was broken. The few frames that stood out were looked at one by one: balls that fall close past the lens, the shove of the last doubling, and sunlit metal in front of balls.
- **By eye:** the whole film as contact sheets, and at full size the doublings, all twelve passes of the arm, the change from whole to broken parts, the flight through the cloud and the ending. Nothing was left that had to be repaired. What could still be better is listed below.
- **Counts:** read from the simulation at every stage: exactly 1, 2, 4, and so on up to 4,096 in the machine, 8,192 after the burst and 8,193 at the end.
- **Arm and guide:** in all twelve passes every slat of the curved guide is fully down at least 0.17 seconds before the arm crosses it and stays down for at least 0.19 seconds after. In the last round the arm never moves backwards.
- **Camera:** its distance to every solid thing was measured in every frame. The closest glass is 12 mm away, the closest ball 28 mm.
- **Sound:** every effect starts within half a thousandth of a second of its event in the simulation. In the finished film the loudness is -16.2 LUFS and the highest peak -1.5 dB. The agent measured the sound but cannot hear it.
- **A second model:** Astra 6.3 reviewed the film twice in smaller copies, before the repairs and after them, from the pictures and the measured sound. After the repairs it listed nothing that had to be repaired.
- **The code in this folder:** it was unpacked on another computer and made the same drum and the same burst, bit for bit.

## Known limits

- How a ball splits is a rule, not physics: it opens along a slit, and each half swells to a full ball in about a tenth of a second. Everything around it reacts to that growth.
- The brief asked for a counter that jams between 4096 and 8192. In the film it reaches 8192 just before it is torn off, because the number is easier to read that way.
- The brief asked for a single layer of balls up to 512. In the simulation they already pile up from 128 on, where the arm pushes them.
- The glass and the brass break along lines laid out in advance, on a fixed timetable. The simulation decides where the pieces fly.
- The 4,350 smallest crumbs do not touch the balls.
- The five extra cameras from the brief exist and were shown as small previews. Only this film was rendered at full quality.
- Astra 6.3 would still like the camera to show how the arm picks up the first two balls at 0:05, and to hold the focus longer on one pair that splits close to the lens at 0:51.
- The copy that plays on the web page is squeezed to 34 MB, so the cloud of balls looks softer there than in the two downloads.

## Rebuild

The steps are in `src/README.md`. The simulation takes about five minutes on a processor. The photo textures are downloaded by a script. The sound recordings are not in the archive, but each one is linked. The burst is chaotic, so another compiler gives another burst with the same counts. The check sums of the run in the film are in `src/lead/sums.txt`.

**Master SHA-256**

`ddb6bef40282080ef3a69dba93bdd17f6da82cef3341fa3942ef5fecab3839d9`
