# Ball 8,192

Okay I recently saw a really cool 2d video of a arm that swung in a circle and lead a ball down a path around the circle to a dead end each time the ball hit the dead end it doubled, so 1,2,4,8,etc, until all the balls were so filled in the space it exploded. Can you find this video for reference I have an idea for something I want to make with this as reference.

No it was a circle that had an opening in one area and then that ball was lead down a path to a dead end

Yes this is the one [One Spinning Arm vs Thousands of Balls, by OrbRush: https://www.youtube.com/shorts/JN45PEsm3lE]

Okay so my idea is to have you make a prompt that basically remakes this video but model everything in blender and make it look hyper realistic in three D so we can watch from all angles. The explosion would be the best part in 3D. Can you make a prompt for that?

## The brief

Claude Opus 5.6 wrote this brief from the words above, and the same agent then made the film from it.

Make a 62-second film in Blender, rendered in Cycles, that looks like real footage of a real machine. One ball goes around a ring, hits a dead end and becomes two. Two become four. The machine keeps turning until there is no room left, and then it bursts. The burst is the reason the film exists: time almost stops and we travel all the way around it and through it.

One continuous shot, no cuts. 2560x1440, 60 fps, 16:9.

### The machine

A round, flat drum lying level, like a very heavy glass-topped table. It stands waist-high on three slim steel legs in the middle of an empty floor, so the camera can go above, beside, underneath and inside it.

- **Drum:** 380 mm across inside and 63 mm deep. The wall is machined brass, the floor and lid are thick clear glass. Twelve steel bolts hold the lid down.
- **Inner rail:** a thin brass rail, 54 mm high, runs around just inside the wall and leaves a channel 14 mm wide. It has one opening, at the front. On one side of the opening the rail curls inward like a lip and guides balls into the channel. On the other side the channel ends at a steel gate with a short, blunt spike: the dead end.
- **Arm:** a steel arm turns clockwise on a hub in the centre, just under the lid. It passes over the rail. A paddle hangs from it inside the ring and a finger hangs from it into the channel.
- **How the arm gets past:** the lip and the gate drop into slots in the floor just before the arm reaches them and spring up again behind it. When the gate drops, the new balls spill back into the ring. Show this working. Nothing may pass through anything else.
- **Counter:** four engraved brass number wheels set into the drum's rim. They click over at every doubling: 0001, 0002, 0004. This is the only text in the film.

The balls are 12 mm across, solid and glossy, like tiny billiard balls: deep enamel colours, small scuffs, soft reflections of the room. Nothing glows.

### The doubling

The finger pushes the first ball in line against the spike. It cracks cleanly along its middle, the halves part, and each half swells into a full-size ball in about a tenth of a second. One keeps its old colour. The other takes the new colour of that round, so after every round half of all the balls are the new colour.

When there are many balls, the crack jumps from ball to ball: back along the queue in the channel, out through the opening and across the whole ring in a fast wave, until every ball has split exactly once. The numbers are always exact: 1, 2, 4, 8, up to 4,096.

The space is real too. Up to 512, the balls lie in one layer. At 1,024 they start climbing on each other. At 4,096 the drum is nearly full. About 4,900 fit. The next doubling needs room for 8,192.

### The place

An old brick workshop with a high ceiling, a worn concrete floor and tall windows on one side. Low, late sun comes in hard through the glass and throws the drum's shadow and coloured light across the floor. A few real things stand well back from the machine: a wooden stool, a coil of rope, a metal bucket, a ladder. The explosion will reach all of them. No people.

### The film

**0:00 to 0:14. One ball.** We are already moving, down in the channel right behind a single red ball, with the steel finger pushing it and brass sliding past on both sides. At 0:03.5 it meets the spike and becomes two. The gate drops, they roll out, and the arm collects them. The camera rises through the opening as it goes round, and by 16 balls we understand the whole machine.

**0:14 to 0:28. It becomes a crowd.** The camera glides down the side of the drum and underneath it. We look up through the glass floor at the balls rolling over us, with sun coming through the gaps. 32, 64, 128, 256, 512. Every wave of new colour is wider and louder than the last.

**0:28 to 0:39. No room.** We come up the other side, close to the rim. The balls stack higher. The arm slows and starts to shudder. At 4,096 they press flat against the lid. The glass bows, a bolt creaks, one hair-thin crack runs across the lid. The arm forces its way to the dead end one last time.

**0:39. The burst.** The thirteenth wave starts at the spike and there is nowhere for it to go. The counter's wheels jam between 4096 and 8192. Bolts shear off one after another, the lid lifts and breaks, the brass wall tears open at the gate and peels back.

**0:39.5 to 0:53. The best part.** Over half a second, time eases down to about one hundredth of its speed. Balls, glass, bolts and brass hang in the sunlight, still creeping outward. The wave of splitting carries on through the cloud, so balls are cracking into pairs in the air all around us. The camera makes one full, smooth circle around the explosion, dips below it to look up through it, then goes straight through the middle: past turning glass that bends the room, past a ball opening an arm's length away, close to the bent arm, and out the other side.

**0:53 to 0:57. Time comes back.** It eases back to full speed. Thousands of balls hit the floor, the walls and the windowsills. The bucket rings, the stool goes over, and a sheet of colour spreads across the concrete.

**0:57 to 1:02. One more.** The last balls roll to a stop. A piece of the rail lies on the floor with its dead end still attached. One red ball rolls slowly into it and taps the spike. It becomes two. Cut to black.

### What must be true

- Balls have weight. They roll, rub, jam and pile up. They never overlap, jitter, float or slide without rolling. Simulate everything together, and make the burst come from the pressure inside. Do not animate the balls outward from a point.
- Count the balls at every stage and check that the counter agrees. There are exactly 8,192 after the burst.
- Glass breaks like thick glass, with real edges and thickness. Brass bends and tears. Steel bolts snap.
- Give every ball a permanent ID so motion blur never joins the wrong balls together.
- Simulate the burst in steps fine enough that the slow motion is truly smooth, with no blending between frames.
- The camera eases in and out of every move, never passes through anything solid, and always has the important thing in view.
- Looks filmed: real lens depth, natural exposure, dust in the sun, fingerprints on the glass. No neon, glow effects, lens flares, fire or smoke.

### Sound

Use real recordings, not synthesised sounds. Rolling on glass and brass, the scrape of the arm, the click of the counter, and a sharp crack for each split that grows from one tick into a wave like hail. During the burst everything drops to a low, stretched rumble and close, separate glass sounds as pieces pass us. Then the full roar of 8,192 balls landing.

Under it, a slow instrumental piece for handpan and strings, about 95 beats a minute, properly composed for this film. It adds a layer as the ring fills, holds one long string chord through the frozen explosion, and leaves the last ball in silence.

### Order of work

1. Build the machine and show it working with 1 to 16 balls. Prove that the arm, lip and gate never collide.
2. Show five realistic stills: one ball in the channel, the view from underneath, 4,096 against the lid, the frozen burst, the last ball.
3. Simulate the whole run and the burst. Show a rough moving version of the full film with sound. Watch it yourself first, and fix anything that jumps, stalls or confuses.
4. Wait for my yes before the final render.
5. Render in blocks of 100 frames or fewer. Check every frame for black glass, flicker and missing pieces.

Save the finished simulation so any new camera can film the same explosion. Set up five extra cameras: straight above, straight below, floor level, riding on a flying ball, and fixed at the centre looking out. Give me a quick preview of the burst from each one.

## Follow-up instructions

yes your good to start on the farm [a rented machine with eight graphics cards]

yES, a [yes to the final render, after watching the rough film with sound, and music A of three]

[...] I just noticed an issue with the arm that moves the balls. It goes through the metal guide impossibly if that makes sense. Like the guide is curved but our arm passes through it.

Also make sure on the explosion the arm doesnt snap back right now it kind of does. Have astra 6.3 review the video as well and look for issues that need resolved.

Okay those look good. The only thing with the burst portion is the balls that spawn in look much smaller is that right? [after clips of the repairs, partly as a grey sketch that draws a splitting ball as a tiny one; in the film every new ball has full size]

Okay a couple issues with the finished film at 38 seconds it is zoomed in way to far, I would also like several seconds directly above the contraption so we can see them all doubling. Also at the end the red ball rolls toward the pin that doubles them but it misses it. That needs corrected as well. Lastly not all the balls are actually doubling each round because some of them dont actually go down the guided track, just want to make sure we are accounting accuratley

perfect thats ready for final [yes to the final render, after watching the whole corrected film as a preview with sound]
