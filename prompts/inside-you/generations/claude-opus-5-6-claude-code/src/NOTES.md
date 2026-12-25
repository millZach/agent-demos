# Notes for later films and cells

## Tones that depend on the name of an object
Blender's Object Info "Random" (here: every copy a little lighter or darker, `vary` in `blender/film/stage.py`) comes from the **name** of the object that makes the copies, not from its place. When a scene replaces a crowd in the middle of a film and the old, hidden object still holds the name, the new one is called `sp_x.001` and all its copies get other tones. A program that starts after the change never had the old object, so its pictures look different.

- What it looked like: version 1 of the film flickered faintly from 6.8 to 7.2 s, 30 times a second, 2 to 6 levels of 255, because even and odd pictures came from programs with different starts. Every still looked right.
- Cure: rename the old object before the new one is made (`prepare()` in `scene_spine.py`), or give fixed names. Also possible: take the tone from an attribute of the points.
- The tone also depends on the number of the copy in its list: when copies are added or removed in the middle of the list, all later ones change.
- Test before a final: draw one picture from two programs with different starts and compare. Here 412 started at 390 and at 410: largest difference 1 of 255 after the cure.
- Test before joining: a flicker test on even and odd pictures (fields of 80 x 80 pixels), and `blender/film/single_pictures.py` for single odd pictures. Pictures from check runs do not belong in the final folder, or must be drawn again: four of mine had the same fault.
