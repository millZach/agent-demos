# Inside You

Zach's messages, in order:

> Okay Can you help me make a prompt to fully model a human cell in blender and then make a browser view of it so I could explore the cell functions. I want it to be extremley detailed and high quality and show as much of Cell functionality as possible. I want to be able to look at different cross sections, and parts of the cell. I want it to be hyper realistic. Help me with prompt for this.

> Um I guess I was thinking of a different cell, what is the most amazing cell in the human body or the most ccomplex?

> Could we do all of these? and let users pick? How many different cells are there?

> add the heart muscle cell and the eye cell too. Write a prompt to do all of these.

Claude Opus 5.6 wrote the prompt below and then started on it. The follow-ups while it was being built:

> I will also want a demo video made that is 20-30 seconds long. for sound effects and music use Astra 6.3 and have it help with making the video as far as how the video flows

> Okay one thing that would be nice is a little more color and contrast right now the color is kind of lame. I know that's not realistic but it helps make it look better when it's being shown. We can have a toggle in browser that turns on realistic colors

> Much better make sure the lighting is good as well for showing all the fine detail and making it pop in the video

This entry covers the first cell, the Purkinje neuron, and the demo video. The other six cells are not built yet.

## The prompt Claude wrote


Model seven living human cells in Blender, then put them in the browser as places I can explore. They must be hyper-realistic, scientifically right and working. I don't want models with labels on them. I want each cell doing its real job while I look around inside.

### The choice screen

All seven cells float together in dark, cloudy fluid at their true sizes relative to each other, alive and moving, with a human hair beside them for scale. The neuron spreads like a tree, the egg hangs like a moon, the heart cell beats, the eye cell is as thin as a thread. Pointing at a cell shows its name and one line about its job. Choosing it flies the camera straight in, with no loading screen or cut. I can pull back out to the group at any time.

Only finished cells appear here. Adding an eighth cell later should mean adding its own folder of models, facts and behaviour, without changing the rest of the site.

### The seven cells

Each cell has one main control, a chain of events where every step causes the next, one ride, and its own experiments.

#### 1. Purkinje neuron: the thinker
**Control: signals**, from a few to a storm.
**Chain:** nearby fibres release their messenger at the spines. Channels open and small voltage changes run down the branches and add up. The cell already fires in a steady rhythm, and the signals speed it up or slow it down. Each pulse starts at the root of the output fibre and jumps from gap to gap in its insulation. At the far end calcium enters, vesicles fuse, and the messenger that calms the next cell comes out. Pumps then reset the voltage, burning ATP.
**Ride:** one signal, from a single spine to the far end of the fibre.
**Experiments:** block the sodium channels with pufferfish poison and the fast pulses stop. Strip the insulation and the pulse slows and fails. Teach it: when a climbing fibre fires together with a small connection again and again, that connection gets weaker as its receptors are pulled in.
**Must have:** the huge flat fan of branches, spines in great number, stacked ER in the cell body, motors hauling cargo both ways along the fibre, and the insulating cells wrapped around it. Shorten the fibre if needed and say so.

#### 2. Heart muscle cell: the engine
**Control: heart rate**, from deep sleep to a sprint.
**Chain:** a pulse arrives from the neighbouring cell through the joints between them. Sodium channels open and the voltage flips. The pulse dives into the cell through deep tunnels in its membrane. A little calcium enters there and sets off a much larger release from the stores inside. Calcium uncovers the actin filaments, myosin heads grab and pull, and the whole cell shortens. Pumps take the calcium back, the cell relaxes, and the pulse has already moved on to the next cell.
**Ride:** one calcium ion, out of its store, onto a filament, and back into the store.
**Experiments:** block the calcium release and the pulse still comes, but the cell barely contracts. Take away the ATP and the myosin heads lock in place, so the cell goes stiff. Add adrenaline and it beats faster and harder.
**Must have:** striped bundles of filaments that truly slide past each other without getting shorter, the membrane tunnels, the net of calcium stores around every bundle, tightly packed rows of mitochondria, and stepped joints to the neighbouring cells, which beat with it.

#### 3. Macrophage: the hunter
**Control: bacteria.** I drop them in.
**Chain:** the cell picks up their chemical trail. Actin builds at its front edge and it crawls towards them. Receptors grip a bacterium, the membrane wraps around it and closes. Lysosomes fuse with the bubble, and acid and enzymes take the bacterium apart. The cell then shows pieces of it on its surface, switches on alarm genes and releases alarm signals.
**Ride:** one bacterium, from capture to fragments.
**Experiments:** freeze the actin and it can neither crawl nor swallow. Stop the lysosomes making acid and it swallows bacteria but hardly digests them.
**Must have:** a ruffled, constantly changing surface, thin feelers, and a body that truly changes shape and squeezes past obstacles.

#### 4. Egg: the beginning
**Control: time**, starting when sperm arrive.
**Chain:** sperm push through the cloud of helper cells and the clear outer shell. One fuses with the egg. Waves of calcium sweep across it. Granules under the surface empty, and the shell and membrane shut out the rest. The egg finishes its last halving of chromosomes and pushes out the spare set. The two sets of DNA move together, and the cell divides into two, four, then eight.
**Ride:** the father's DNA, from the sperm's head to the first shared division.
**Experiments:** block the calcium waves and the egg never wakes. Stop the blocking step and several sperm get in, so the first division goes wrong.
**Must have:** the clear shell, helper cells, the large grainy interior, the small round mitochondria typical of eggs, and a full, correct division with spindle and chromosomes.

#### 5. Rod cell from the eye: the watcher
**Control: light**, from total darkness and a single photon up to full daylight.
**Chain:** this cell works backwards, so make that clear. In the dark its channels are open and it releases its messenger all the time. A photon hits one pigment molecule in a disc and a small part of it snaps into a new shape. That one molecule switches on many helper proteins, which break down the signal that holds the channels open. Channels close, the voltage drops, and the cell releases less messenger. That drop is what the next cell reads as light. The cell then switches the pigment off and resets.
**Ride:** one photon, through the length of the cell to the pigment it hits, then the signal it starts, back down to the synapse. Show the photon as a faint point and mark it as a symbol.
**Experiments:** flood it with bright light and it stops responding, then slowly recovers in the dark. Cut off its vitamin A supply and used pigment cannot be renewed, so its sensitivity fades.
**Must have:** the tall stack of hundreds of discs packed with pigment, the narrow bridge joining the two halves of the cell, mitochondria crowded just below it, the ribbon synapse at the base, neighbouring rods and a cone beside it, and the pigment layer above that eats old discs shed from the tip.

#### 6. Inner ear hair cell: the listener
**Control: sound**, with pitch and loudness. The browser plays a plain tone that matches what moves the cell.
**Chain:** the bristles tilt with the vibration. Fine links between their tips pull channels open. Potassium flows in and the voltage shifts. Calcium enters at the base, vesicles leave the synaptic ribbons, and the hearing nerve fires. The cell answers best at its own pitch and weakly at others.
**Ride:** one vibration, from bristle tip to nerve.
**Experiments:** play it far too loud and the tip links break, so the response stops. Links can grow back, but note on screen that a lost human hair cell is not replaced.
**Must have:** bristles in stepped rows, visible tip links, supporting cells around it, ribbons with their vesicles, and nerve endings below.

#### 7. Beta cell: the sugar sensor
**Control: sugar.**
**Chain:** glucose enters and is broken down. Mitochondria raise ATP. ATP closes potassium channels, the voltage shifts, and calcium rushes in. Insulin granules fuse with the membrane and empty towards the capillary. The cell then restocks: gene, RNA, ribosome, ER, Golgi, new granule.
**Ride:** one insulin, from its gene to the blood.
**Experiments:** block ATP synthase and no insulin goes out. Close the potassium channels with a diabetes drug and insulin goes out without added sugar.
**Must have:** thousands of granules with dark crystal cores, neighbouring cells pressed close, and a capillary with red blood cells passing.

Run each cell from one simple model of its state (such as voltage, calcium and ATP), so what I see anywhere in it always agrees. Show the few values that matter as small live traces.

### Shared parts, different cells

All seven need the inner machinery of life: outer membrane with two layers and real thickness, nucleus with pores and loose chromatin down to the DNA helix, rough and smooth ER, ribosomes, Golgi, mitochondria with folded inner membranes and ATP synthase, lysosomes, peroxisomes, proteasomes, microtubules, actin, and walking motor proteins.

Build these once as a high-quality kit, then change their shape, number and position to suit each real cell. The seven must never look like one cell in seven costumes.

Any part can be compared: choose a mitochondrion and see it side by side in all finished cells, with a sentence on why they differ.

Avoid textbook mistakes: an ER that stops near the nucleus, X-shaped chromosomes in a resting cell, paper-thin membranes, big empty spaces. Real cells are packed. Fill them with proteins at a believable density, and give me a slider that thins the crowd so I can see through it.

### The look

Living tissue photographed by an impossibly small camera. Surfaces are wet, soft, slightly uneven and translucent, with light passing through and scattering. Depth fades into cloudy fluid. Use quiet, natural colours: ivory, amber, pale rose, liver brown, grey. No neon, no glowing outlines, no plastic, no candy colours. Show electrical signals through what really moves, such as channels opening and ions crossing, not through lightning. Nothing is ever perfectly still, because heat at this size never stops.

Give each cell its own light and mood within this one style. Things this small have no true colour. Say so once on the info page and explain which choices are yours.

### Cutting them open

- A cutting plane I can drag, tilt and turn through a whole cell or any single part, plus ready-made cuts: half, quarter wedge, thin slice, and through the middle of the nucleus.
- Cut faces are solid and show what is really inside. Never a hollow shell, a gap or a flat single-colour cap.
- Cuts keep working while the cell beats, crawls or divides.
- An electron microscope view that turns the current slice into a realistic grey micrograph, live, as I drag the plane.
- Peel layers away, isolate one part and fade the rest, or pull a part out, turn it in front of me and put it back.

### Moving around

- Zoom without a cut from the group of cells down to single proteins. Finer models stream in as I approach, with no visible popping. A scale bar is always on screen.
- Orbit, free flight, and a list of parts that flies me to each one on a smooth path, never through a surface unless it is a real opening.
- Pointing at something names it. Clicking opens a short card: what it is, what it does in two plain sentences, its real size, and what it is doing right now.
- A time control that always shows how much the view is slowed down or sped up. Events here take from less than a trillionth of a second (the pigment in the eye) to days (the egg).
- On entering a cell I see only the living cell, its main control and one line of text. Everything else stays out of the way until I need it.

### Building it

- Before modelling a cell, write its fact sheet: size, number, shape and speed of every part, each with a reliable source. Build from it. Where science is unsure or you simplify, mark it.
- Model everything yourself with Blender scripts that can be run again. For proteins, build surfaces from published structures in the Protein Data Bank and credit each one. No bought or downloaded cell models.
- Every membrane is closed geometry with real thickness. Parts never pass through each other, including while they move.
- Make high-detail originals, then browser versions with that detail baked in. Use instancing for anything that appears in large numbers.
- Use Three.js, with WebGPU where available and WebGL 2 as the fallback. Match the browser's light and materials to the Blender renders.
- Load only the cell I am in at full detail, and free its memory when I leave.
- Aim for 60 frames a second at 2560x1440 on a good laptop graphics card, and never below 30. Show the choice screen within 5 seconds on a home connection. Phones get lighter models and touch controls.
- No text smaller than 23 px at 2560x1440. No sound except the hair cell's tone.

### Order of work

1. Write the Purkinje fact sheet. Finish one mitochondrion, one patch of membrane and one spine with its connection, in Blender and in the browser.
2. **Stop and show me.** Send Blender and browser pictures side by side: those three parts whole and cut, and a rough whole neuron in final light. Continue only after I say yes to the look.
3. Finish the Purkinje neuron completely: signals, zoom, cutting, microscope view, ride and experiments. **Stop and show me.**
4. Build the choice screen, then the heart muscle cell, macrophage, egg, rod cell, hair cell and beta cell, one at a time in that order. Reuse what carries over: the neuron's channels and calcium for the heart, and the rod's ribbon synapse for the hair cell. Show me each cell before starting the next.
5. Add the side-by-side comparison last.

One finished cell is worth more than seven rough ones. If you have to cut something, leave out the last cells, never the quality.

### Finished means, for every cell

- You have used it in a real browser, looked at every part from far, near and cut open, and fixed what looked fake, empty or broken.
- Cuts at twenty random angles, at rest and in motion, show no holes, hollow shells or flickering.
- Microscope slices hold up beside real micrographs of that cell type.
- The main control gives the right order of events every time, and every experiment gives the result listed above.
- You give me measured frame rates and loading times, and a plain list of what is simplified, uncertain or unfinished.
