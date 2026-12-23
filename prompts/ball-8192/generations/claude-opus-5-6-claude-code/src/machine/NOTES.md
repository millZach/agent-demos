# machine: notes

No downloaded files. Everything, patterns included, comes from our own scripts.

- `materials.py`: brass(mode), steel(mode), glass(), enamel(), number_brass(), dark_fill(), set_rest(obj). Read the header for the vertex attributes.
- `machine.py`: build() -> {name: object}, pose(), key_film(). wall_section(), floor_loops(), lid_loops() and prism(), lathe() are for "breaking".
- `balls.py`: make_balls(n_max), load_frame(obj, npy).
- `fake.py` test cache, `view.py` test pictures, `check.py` clearances, `check_balls.py` shutter data.

## Meanings
- Wheel 0 is the leftmost digit (thousands). Digit d faces out at angle d * 36 degrees.
- Cover angle 0 = closed, machine.COVER_OPEN (112 degrees) = port free; it swings inward over the lid.
- Wheel digits are 8.2 mm + stroke = 9.4 mm high, not 11: 36 degrees of a 16.5 mm wheel are only 10.4 mm.
- Gate limits from check.py: height <= .85 from arm angle -2.5 degrees, <= .02 from -0.5 to +2.0 degrees, free from +2.5 degrees.
- The spike needs a small notch in the floor in front of the gate (6.3 mm long, 8.6 mm wide at the gate, 3 mm at the tip). It is open while the gate is down.
