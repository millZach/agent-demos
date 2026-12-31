# pixel (one lamp of the big sign, the grid of lamps and the Earth on it, 33.2 to 37.3 s): what did not come from our own code

No map data, no satellite picture, no photograph, no scan, no weather data, no downloaded model, texture or HDRI, no typeface and no AI picture is in this part. The code opens no network address. In detail:

- The lamp (black cup, three crystals, gold wires, plates, resin, glue, dust, housing, rain on it) and the grid (1800 x 1012 lamps, 1 cm apart): nothing. Built from numbers typed by hand in `src/pixel/led.py` and `src/pixel/scene.py`. No data sheet or product is named in code or notes: exact source of the sizes unknown. Every lamp shows the mean light of our own picture of the Earth over its square centimeter. The blue crystal with the galaxies in it is the one of `cosmos` (see `cosmos.md`).
- Coasts, islands, lakes, shallow banks, crests of the mountains, rivers and towns: typed by hand from memory by the agent that wrote this part, as 1,665 points of longitude and latitude in `src/pixel/geo.py`. No map, atlas, table or data set (such as Natural Earth) was opened, copied or traced. `src/pixel/maps.py` then breaks the lines up by chance with fixed seeds so that they look like real coasts. So the outline is right only roughly and is no map to measure on.
- Colors of the land: 106 places with a color each, typed by hand (`LANDS` in `src/pixel/earth.py`), mixed between the places and broken up by noise. Snow, forest and towns: formulas and numbers of our own. A computed model of running water (`src/pixel/relief.py`) was made for a later land that is not on the sign; it touches the film only faintly, through the thin edges of the coast cloud below.
- Clouds: 21 lows and highs with their places typed by hand (`WHIRL` in `src/pixel/earth.py`). The air is followed back through their wind for up to 3.2 days, fronts and spirals come from that; small clouds are noise. It is the weather of no real day. The bank of low cloud off Peru and northern Chile (`src/pixel/coast.py`) stands where such cloud usually lies: general knowledge.
- Light of the Earth: sun from the upper left by choice, air worked out along every line of sight (`air` in `src/pixel/earth.py`). The numbers for scattering, haze and ozone were typed in by hand, neither code nor notes name a table: exact source unknown. The haze was turned down to .31 of its strength because known photographs from space look clearer; no photograph was opened for it.
- What the lamp mirrors (a blue evening with houses and signs): computed in `surroundings` of `src/pixel/scene.py`.

Known methods and numbers inside our code:

- Noise in `src/pixel/noise.py`: gradient noise as in Ken Perlin, "Improving Noise", SIGGRAPH 2002, reference program https://cs.nyu.edu/~perlin/noise/ (same twelve directions, same soft curve), the page says copyright 2002 Ken Perlin and names no license: unknown. Ours is a new program for PyTorch in the same form.
- The same file mixes numbers with three large primes (73856093, 19349663, 83492791) from Matthias Teschner and others, "Optimized Spatial Hashing for Collision Detection of Deformable Objects", VMV 2003 (the paper is named with these numbers in the source of VCGLib). The multiplier 1103515245 is the one of the example for `rand` in the C standard, 1640531527 is 2^32 less the usual number of the golden ratio. 1274126177 is in common use: source unknown.
- Cells in the same file (`worley`): the idea is Steven Worley's, "A Cellular Texture Basis Function", SIGGRAPH 1996; our own code.
- `sin(...) * 43758.547` in `src/pixel/earth.py`, for repeatable chance: in common use, source unknown.

Not of this part: the words under the globe and the frame of the sign (`signs.md`), the square (`city.md`).

Programs that computed: Blender 5.2.6 (GPL) with Cycles and its numpy 2.3.4 and OpenImageIO 3.1; outside of Blender Python 3.12 with numpy 2.5.4 (BSD-3-Clause and others), torch 2.12 (BSD-3-Clause) and Pillow 13 (MIT-CMU). The film's colors and the noise remover: see `film.md`.
