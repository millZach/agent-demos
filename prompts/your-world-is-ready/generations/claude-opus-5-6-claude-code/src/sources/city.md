# city (the square): what did not come from our own code

- Streets, buildings, rooms, wet ground, sky, steam, street furniture, traffic lights, cars, carts, bicycle, dog, pigeons, traffic: nothing. Built from numbers by `src/city` and `src/people`. No downloaded models, scans, photographs, textures, skies or HDRIs, no AI pictures. Neither code nor notes name a map, plan, photo or car as a source. The order asked for "a crowded square like Times Square"; plan and houses are invented.
- Advertising: see `signs.md`.
- Names of shops, hotels and theatres: invented by us; nobody has checked them against registers of real names. The street signs do carry real New York names: Broadway, W 46 ST, W 47 ST.
- The Earth on the big sign: nothing. Coasts, rivers and towns were typed by hand from general knowledge (`src/pixel/geo.py`), clouds and land are computed (`src/pixel`).
- How people walk and stand: motion capture recordings from the Carnegie Mellon University Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu, BVH version by Bruce Hahne taken from https://github.com/una-dinosauria/cmu-mocap. License as written in its READMEFIRST.txt: "This data is free for use in research and commercial projects worldwide", no restrictions added by the converter. Used for: the movement of the whole crowd, fitted to our own bodies by `src/people/mocap.py` and `anim.py`. The recordings are not our work; whoever builds the crowd again fetches them there. The code names these 61 (not every one of them is seen in the film):
  02_01 05_01 07_04 07_06 07_12 08_04 10_04 12_01 13_04 16_15 16_31 18_08 20_04 22_08 22_13 26_01 27_01 35_01 35_12 35_28 37_01 39_01 40_10 40_11 40_12 41_10 41_11 43_01 45_01 49_01 55_04 56_01 70_10 77_02 80_61 81_03 81_17 82_08 82_11 82_12 86_15 91_22 104_19 104_35 111_28 111_34 113_21 113_25 136_21 137_19 137_23 137_28 137_32 137_37 137_41 142_01 142_07 142_08 142_12 142_13 142_15
- They ask for this text in the acknowledgments: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- How large people are: averages from ANSUR II, the 2012 Anthropometric Survey of US Army Personnel, https://www.openlab.psu.edu/ansur2/ (OPEN Design Lab, Penn State), license of the files unknown, see `clothes.md`. Used for: the table `ANSUR` in `src/crowd2/form.py`. No data of single persons are in our code.
- Faces, hair, hands, clothes, shoes, hats, bags: nothing. Heads and hands grow out of those of our own woman (see `woman.md`), the faces are invented, about 35 measures each. Where the usual sizes of a face in `src/crowd2/heads.py` come from is not noted: unknown. The clothes are our own patterns, sewn and settled by our own cloth program.
- Typefaces on shops, street signs, cars and the ribbon under the big sign, all under the SIL Open Font License 1.1 (read from the font files themselves; the license text is not beside them in `src/common/fonts` and has to be added if the fonts are published). Every file is the same, byte for byte, as the one in https://github.com/google/fonts. Those on the advertising stand in `signs.md`:
  - Abril Fatface, TypeTogether, http://www.type-together.com : a shop
  - Anton, The Anton Project Authors, https://github.com/googlefonts/AntonFont : shops
  - Archivo Black, The Archivo Black Project Authors, https://github.com/Omnibus-Type/ArchivoBlack : a shop, lettering on the cars
  - Barlow Condensed SemiBold and Medium, The Barlow Project Authors, https://github.com/jpt/barlow : street signs, shops, boards inside, the ribbon
  - Bebas Neue, The Bebas Neue Project Authors, https://github.com/dharmatype/Bebas-Neue : shops
  - Jost, The Jost Project Authors, https://github.com/indestructible-type/Jost : shops
  - Libre Baskerville, The Libre Baskerville Project Authors, https://github.com/impallari/Libre-Baskerville : shops
  - Limelight and Rye, Nicole Fally, Sorkin Type Co, http://sorkintype.com : shops
  - Pacifico, The Pacifico Project Authors, https://github.com/googlefonts/Pacifico : shops
  - Playfair Display and its italic, The Playfair Display Project Authors, https://github.com/clauseggers/Playfair-Display : shops
  - Poppins SemiBold, The Poppins Project Authors, https://github.com/itfoundry/Poppins : a shop
  - Yeseva One, The Yeseva One Project Authors, http://jovanny.ru : a shop
- Programs that computed: Blender 5.2.6 (GPL) with Cycles, Python with numpy 2.5 (BSD-3-Clause and others), scipy 1.18 (BSD-3-Clause), numba 0.68 (BSD), torch 2.12 (BSD-3-Clause) and Pillow 13 (MIT-CMU). Nothing of theirs is in our files except Blender's own shader nodes.
