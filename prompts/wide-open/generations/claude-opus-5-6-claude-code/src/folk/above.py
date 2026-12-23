"""bash folk/py above.py who_kind[+held-file] degrees ...    grey picture without a card: how a face looks from a camera that flies over (seen from that many degrees above) -> look/folk/above.jpg"""
import sys, numpy as np, quick, cv2
from looks import WEAR, HAIR
NEAR = 'near' in sys.argv; BOX = (-.17, -.22, .17, .14) if NEAR else (-.45, -.55, .45, 1.0); its = []; deg = [float(a) for a in sys.argv[1:] if a.replace(".", "").isdigit()]
for a in [a for a in sys.argv[1:] if not a.replace(".", "").isdigit() and a != "near"]:
    for e in deg:
        V, F, C, hr = [], [], [], []; n = 0
        for nm in a.split("+"):
            O = np.load(f"/root/work/wideopen/folk/cache/{nm}.npz"); who = nm.split("_")[0]; k = 5; im = cv2.imread(f"/root/work/wideopen/folk/tex/{who}_colour.png")[..., ::-1] / 255.; m = im.shape[0]; fu = np.zeros((O["head_v"].shape[1], 2)); fu[O["head_f"].ravel()] = O["head_uv"].reshape(-1, 2); hc = im[np.clip(((1 - fu[:, 1]) * m).astype(int), 0, m - 1), (fu[:, 0] % 1 * m).astype(int) % m] ** 2.2
            eo = O["eye_o"]; rad = np.hypot(eo[:, 0], eo[:, 2])[:, None]; ec = np.where((rad < 2.6) & (eo[:, 1:2] > 0), .004, np.where((rad < 6.) & (eo[:, 1:2] > 0), O["iris"], (.62, .58, .54)))
            if not V:
                c = O["eye_v"][k].mean(0); R = np.array([[1, 0, 0], [0, np.cos(np.radians(e)), -np.sin(np.radians(e))], [0, np.sin(np.radians(e)), np.cos(np.radians(e))]])
            T = lambda x: (x.reshape(-1, 3) - c) @ R
            for v, f, col in [(O["skin_v"][k], O["skin_f"], O["skin_c"]), (O["head_v"][k], O["head_f"], hc), (O["eye_v"][k], O["eye_f"], ec), (O["teeth_v"][k], O["teeth_f"], np.full((O["teeth_v"].shape[1], 3), .7))] + [(O[f"c_{g}_v"][k], O[f"c_{g}_f"], np.tile(np.array(WEAR[who]["cols"].get(str(g), (.6, .5, .4)), float), (O[f"c_{g}_v"].shape[1], 1))) for g in O["cloths"]]:
                V.append(T(v)); F.append(f + n); C.append(col); n += len(v)
            hr += [(T(O[f"h_{q}_v"][k]).reshape(O[f"h_{q}_v"][k].shape), HAIR[who]["col"]) for q in O["hairs"]]
        its.append(dict(V=np.concatenate(V), F=np.concatenate(F), C=np.concatenate(C), hair=hr, yaw=0, box=BOX))
quick.sheet("/root/work/wideopen/look/folk/above.jpg", its, len(its), 450, 476 if NEAR else 775)
