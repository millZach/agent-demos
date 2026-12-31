# woman: what did not come from our own code

- Motion capture recording 56_02 (yawn and stretch), from the Carnegie Mellon University Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu, BVH version by Bruce Hahne taken from https://github.com/una-dinosauria/cmu-mocap (data/056/56_02.bvh). License as written in its READMEFIRST.txt: "free for use in research and commercial projects worldwide", no restrictions added by the converter. Used for: how fast her arms rise and fall in the stretch (8.43 to 10.9 s), typed as a few numbers into src/woman/take.py. The recording itself is not in the model and need not be published.
- Motion capture recording 56_05, same place, same license. Used for: to compare the timing of the same stretch.
- Recordings 13_04 and 42_01, same place, same license: only looked at, nothing of them is in her.
- They ask for this text in the acknowledgments: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- Programs that computed, nothing of them is in the model: Blender 5.2, Python with numpy, numba, scipy, scikit-image.

Everything else is ours: body, head, hands, hair, down, hoodie (pattern, sewing, cloth solver), shirt, leggings, socks, glasses, pencil, hair tie, chair, all materials, the knit (computed from yarn curves). No downloaded models, scans, photographs, textures or fonts, no AI pictures. The hand kit (src/woman/handkit) and the first idea for head and body come from our own older film (src/older/bubbles/girl).
