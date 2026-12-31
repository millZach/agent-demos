# The code of Your World Is Ready

This is the working folder of the film with everything the finished pictures need. It ran in `/root/worlds` on a rented Linux machine, and that path stands in many files. Test scripts and earlier attempts are left out.

It is not a kit that runs with one command. The parts were made side by side, and some hand each other data that is too large for this archive. That data is computed by the scripts here.

| Folder | What is in it |
|---|---|
| `src/common` | Clock, camera and the one long zoom (`film.py`), look, the post on every laptop |
| `src/city`, `src/people`, `src/crowd2`, `src/signs`, `cache/wallc/light` | The square, its crowd and clothes, its signs and its light |
| `src/kitchen`, `src/woman` | The apartment with the cat, and the woman |
| `src/moth`, `src/reef` | The moth and the cuttlefish |
| `src/wall`, `src/wallb`, `src/wallc` | The wall with its fifteen rooms |
| `src/silicon`, `src/cosmos`, `src/pixel` | Chip and chip city, galaxies, the billboard's pixel and the Earth |
| `src/film`, `cache/joins` | Drawing many pictures, joining them into the film |
| `g4` | The list of all pictures and the program that draws them |
| `tools` | Checks |
| `sources` | One text per part: what did not come from our own code (`*.md`) and which files run in which order (`*_code.txt`) |

**Start with** `sources/film_code.txt`. It explains how the parts become one film. The other `_code.txt` files say how each place is built.

**Not included:** the typefaces, the motion capture recordings and the sound files. [SOURCES.md](SOURCES.md) says where they come from.

Every job starts through `W`, a small gate that watches memory, for example `./W -m 6 -t 4 src/common/shot.py kitchen 6.0` for a single picture.
