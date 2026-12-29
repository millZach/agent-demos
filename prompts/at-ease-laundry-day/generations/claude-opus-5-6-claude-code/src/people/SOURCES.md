# Sources of the two people
- Bodies, body shapes and the two skin pictures (old and young caucasian female): MakeHuman / MPFB, CC0.
- Poses: CMU Graphics Lab Motion Capture Database, free for any use; BVH conversion by B. Hahne, from github.com/una-dinosauria/cmu-mocap. Stills use 15_06 (24.6 s), 14_10 (6.0 s), 142_07 (13.5 s), 142_19 (4.0 s).
- Clothes, hair, boots, sock, rope, wheel: made and simulated by our own scripts (`src/people*.py`, `src/sock.py`). Their materials are procedural, no other pictures.

## Step 3: the two scenes of movement (people_act.py)
Recordings from the CMU Graphics Lab Motion Capture Database (free to use), cut, slowed and joined; hands and feet corrected by IK:
- woman, balcony: 79_02 (hauling a rope), 62_13 (turn), 142_14 (quick run)
- child, balcony: 14_10 (standing), 80_34 (reaching and pulling), 142_01 (turn), 142_14 (quick run)
- woman, after the rain: 111_36 (walk), 142_07 (turn)
- child, after the rain: 142_19 mirrored (walk and look round)
