# kitchen: what did not come from our own code

- Room, windows, laptop, table, food, plant, washing, light: nothing. Built by the code in `src/kitchen`. The washing is our own cloth simulation in Blender.
- Textures (wood, grease, labels, post, notes, clock, stickers): nothing downloaded. Drawn by `src/kitchen/tex.py`. The names and brands on them are invented by us; nobody has checked them against registers of real names.
- Cat: see `cat.md`. Woman: see the file of the woman. City on the laptop's screen: see the file of the square.
- Typefaces on labels, post and screen, all under the SIL Open Font License 1.1 (read from the font files themselves; the license text is not beside them in `src/common/fonts` and has to be added if the fonts are published):
  - Inter, The Inter Project Authors, https://github.com/rsms/inter : the app on the laptop, small print
  - Barlow Condensed, The Barlow Project Authors, https://github.com/jpt/barlow : labels
  - Jost, The Jost Project Authors, https://github.com/indestructible-type/Jost : labels
  - Archivo Black, The Archivo Black Project Authors, https://github.com/Omnibus-Type/ArchivoBlack : labels
  - Bebas Neue, The Bebas Neue Project Authors, https://github.com/dharmatype/Bebas-Neue : labels
  - Pacifico, The Pacifico Project Authors, https://github.com/googlefonts/pacifico : print on the noodle box, everything written by hand (sticker, notes)
  - Abril Fatface, TypeTogether, http://www.type-together.com : labels
  - IBM Plex Mono, IBM Corp. : printed post
- Software: Blender 5.2 (GPL) with Cycles, Python with numpy (BSD), scipy (BSD) and Pillow (MIT-CMU).
