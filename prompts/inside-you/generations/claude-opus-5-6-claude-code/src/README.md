# Code of Inside You

- `facts/`: size, number and source of every part. `CONTRACT.md`: shared rules for units and export. `NOTES.md`: lessons.
- `blender/neuron`, `spine`, `membrane`, `mito`: the four models. `blender/film`: camera, light, one script per scene, the drawer (`final.py`) and the checks. `blender/look.py`: light and material of everything.
- `web/`: the viewer (`src/main.js`, `tissue.js`, `micro.js`) and its test tools.
- `rebuild/`: makes everything again on an empty Linux machine with an NVIDIA card: put this folder at `/root/work/insideyou/src`, copy `rebuild/` to `/root/work/insideyou/rebuild` and run `bash rebuild/setup.sh` there. It fetches Blender, the Python packages and the protein structures. The sound mix `sound/mix_B3.wav` is not included; without it leave out the last step or give your own.
- `rebuild/models_blend.py`: makes the Blender files in `../models`.

## The viewer on your own computer

    cd web
    npm init -y && npm install three@0.188.0 esbuild
    bash build.sh
    mkdir -p dist/parts && cp -r ../../models/browser/* dist/parts/
    npx serve dist

## Credits

Protein structures: Protein Data Bank and Orientations of Proteins in Membranes (OPM); the entries are listed in the fact sheets. Three.js (MIT), Blender (GPL).
