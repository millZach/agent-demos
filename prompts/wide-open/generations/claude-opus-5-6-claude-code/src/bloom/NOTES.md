# bloom: the room comes alive, and the burst of joy when we come home

**For the lead, 18:43: `room/scene.py` loads bloom only to 67.2 s.** Petals lie in the picture until 71 s (about 1300 at 67.7 s, 1800 at 70.0, 190 at 70.6, 10 at 71.0, none at 71.7). A run that starts after 67.2 has none, a run that starts before keeps them: they would vanish between two runs. Please make it `(58.1, 71.5)`.

**READY, 18:22, 22 December.** `assets/bloom.blend` is the new one (the one before: `assets/bloom_1730.blend`). Births and light fit to 29.8 s: last petal passes at 29.4 s, sky empty of mine from 29.5; no face is covered between 58.5 and 64.4 s; petals lie on the floor to the end of the film. **Petals fly on other ways than before: do not mix frames of 20.4 to 29.8 s or 58.3 s to the end from before and after 18:22.**

**17:30, 22 December: in.** The stranger's cord ends at `face.chest(f / 60)`, on the cloth of his shirt; the threads are only light now (they hide nothing), asset saved. Names and calls are the same since 15:55.

```python
import parts; bloom = parts.get("bloom")
h = bloom.load("final")            # takes only what look.RANGE shows. Or name parts: load(q, trees=(1, 2), sky=False, joy=False, mats=False, trails=False)
bloom.animate(h, f0, f1)           # any stretch, may be called again. maloca must be in the scene (gold in its rafters), people too (hearts for the trails)
```
No update() needed. Everything is keyed node values, so motion blur works and any frame can be rendered alone.

## What there is (collections in assets/bloom.blend)
| Collection | What | When |
|---|---|---|
| `bloom_tree0` .. `7` | bark, roots, limbs, leaves, ferns, orchids on `maloca_post_in_0..7` | grow 14.0 to 21, back into the posts 62.9 to 66.7. 2 = front left, 1 = front right |
| `bloom_tree8`, `9`, `10` | the branches that come close to us: 8 (right) and 9 (left) only in the first act, 10 (left, higher) only in the last one, because people stand where 8 and 9 were. `api.load` picks | |
| `bloom_mats`, `bloom_mats_late` | the floor of woven tiles that become flowers; the late one is light | 16.1 to 20.3; 58 to 58.7 and 63.6 to 65.8 |
| `bloom_sky` | petals, seeds, pollen rising (20.4 on), gold coming down (27.4 on), rays, lamp `bloom_gold` | 20.4 to 29.5 |
| `bloom_joy` | petals, flowers, seeds, blue scales, gold drops, lamps `bloom_joy_near`, `bloom_joy_far` | 58.3 to the end: **the petals lie on the floor to the end (72.4 s), so load bloom to the last frame** |
| `bloom_trails` | 14 threads of light from heart to heart (list `TRAILS` in threads.py), with sparks and tiny petals that run along them, one swarm a beat | 60 to 63.4 |
| `bloom_light` | `bloom_tree_back`, `bloom_tree_front`, `bloom_up`: warm lights that shine on the plants only (light linking, set in `api.handle`) | with the trees |
| `bloom_bits` | the small things that are instanced, parked far below the floor | |

Gold in the rafters: extra nodes in the material `maloca_rafter` (glow.py). Call animate after `air.infect`.

## How it works
- `plant.py` grows skeletons in numpy and gives every point its hour of birth; `grow.py` has the node groups that turn (birth, clock) into shape; `flight.py` flies; `weave.py` folds; `threads.py` joins hearts; `tex.py` paints; `mats.py` materials; `build.py` saves the asset.
- Clock `T` (api.growth) is film time while things grow and runs backwards from 62.9 s. `t` is always film time (sway, flight).
- Never call a point attribute `uv`: Cycles takes that name for itself and the textures vanish.

- Buds never come before their branch: `flowerat(come=...)` is when the stalk has arrived, a bud waits for it. The big orchids (one a beat) are listed in `plan()` as `bigs = (place on the limb 0 to 1, beat, kind, size, drop, how many)`; beat 32 = 14.015 s, 33 = 14.45, ... Kinds: 0 magenta, 1 white, 2 gold, 3 spotted green, 4 violet, 5 coral.
- The opening of the roof: `api.hole()` asks maloca's own curve (`maloca/api.py _want`, from `eyes.HOLE_T, HOLE_A`), nothing to copy. The climb (`eyes.LIFT`) is baked into the flights (`flight.lift`, `aside`, `through`): **if LIFT or HOLE change, save again.** Nothing flies above 14.6 m, so the sky is empty from 29.6 s. While we shoot up, whatever is at our height makes way (at least 42 cm), so nothing flashes across the lens.
- **A save writes `assets/bloom_try.blend`.** Look at it with `BLOOM_TRY=_try` in front of the call, then `mv assets/bloom_try.blend assets/bloom.blend`.

- The faces stay free: `flight.hides()` flies every petal, leaf and seed of the last burst in numpy and leaves out those that come between our eyes and a head, with room for the size of each piece. `flight.heads(t)` asks the real head bones (`people/cast.world`, `face/manbody.frame`), dancing and all. **If their dance or our eyes change, save again.**

- Hearts of the trails: `api.hearts()`; people from `people/cast.chest(k, t, out)`, the stranger from `face.chest(t)`. Keyed at load, no save needed when they move.
- The threads (`mats.silk()`): alpha .16 for the core, .12 for the hairs, .03 for the glow, and strong emission. With a high alpha motion blur turns them into satin ribbon.
- The blue thing that winds round the front right post is maloca's own brew vine, coloured by air: it belongs there.

## Memory (22 December, 17:14, `bash bloom/measure.sh`, 640x360, 12 samples, highest value)
| Run | whole process | of that bloom |
|---|---|---|
| empty scene (`ONLY=none`, room 900) | 0.7 GB | |
| `ONLY=bloom` room 870,930 | 1.2 GB | 0.5 GB (was 1.9) |
| `ONLY=bloom` room 1000,1050 (floor of flowers) | 1.5 GB | 0.8 GB |
| `ONLY=bloom` room 3560,3700 | 1.3 GB | 0.6 GB |

Whole film at final quality (2560x1440, 64 samples, blur, one frame per job): frame 1290 17.5 s, 3.7 GB; frame 3672 38 s, 6.4 GB. Before the diet: frame 1020 22 s, 7.8 GB; frame 3715 28 s, 7.2 GB.

How: a leaf has 21 points (18 on the trees behind us, 50 on the three branches near us), a small orchid about 200, a big one 550 to 850; petals, seeds and moss are instances; textures 1024 to 1536 wide. A run loads only what its frames show: `FIRST` and `_trees()` in api.py. The floor for the last act (`bloom_mats_late`) has a quarter of the points and is left out from 58.7 to 63.6 s, when we look over it.

## Checks in numbers, without a card, 10 s each
`bash -c "CUDA_VISIBLE_DEVICES= BLOOM_TRY=_try nice blender -b --factory-startup -t 4 -P bloom/<name>.py"`: `probe.py` the climb (pieces in the picture, the largest, the nearest), `heartgold.py` how dense the gold is in the middle, `faces.py` what covers a face. A save works the same way: `-P bloom/shots.py -- save`, 50 s.

## Commands
```
python tools/farm.py --who bloom -- py/bin/python bloom/tex.py                                              textures (once)
python tools/farm.py --who bloom -- tools/b bloom/build.py                                                  the asset, about 40 s
python tools/farm.py --who bloom --get look/bloom -- tools/b light bloom/shots.py -- post 14.6,15.8 trees=2 room=frame,roof      from our eyes, in the maloca
   add fresh to build in place instead of loading the asset; then name what else you want: sky joy floor trails; trees=- for none
   several sets in one job with + between them; `save` builds the asset; `film room 872,928 --res 960x540 --spp 24 --out look/bloom/room --force` renders the lead's assembled film
python bloom/sheet.py out 2 new_14.20 new_14.50                                                              contact sheet, on the laptop
```
