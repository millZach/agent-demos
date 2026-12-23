"""A stand-in ear: scores audio against written descriptions (open CLAP model, only for checking).
/root/work/grass/sound/ear/bin/python ear.py bank | file.wav [seconds per window]"""
import sys, numpy as np, torch; torch.set_num_threads(12)
from transformers import ClapModel, ClapProcessor
from lib import *
C = "/root/work/grass/sound/clap"; m = ClapModel.from_pretrained(C).eval(); p = ClapProcessor.from_pretrained(C)
TX = ["marbles rolling on glass", "a marble rolling on a hard floor", "many marbles rattling together", "a single sharp click", "a cracking sound", "ice cracking", "glass shattering", "pieces of glass falling on the floor", "metal hitting metal", "metal scraping", "metal groaning and creaking under stress", "a metal bucket being hit", "wooden furniture falling over", "hail falling on a roof", "a deep low rumble", "an explosion", "thousands of small balls falling on a concrete floor", "mechanical clicking of gears", "a comb being plucked", "an empty quiet room", "electrical hum or hiss", "a person speaking", "footsteps", "birds singing", "traffic", "an electronic synthesizer", "handpan music", "a string orchestra", "a solo cello", "gentle beautiful calm music", "tense music", "music out of tune", "rain", "a gunshot"]
f = lambda o: o if torch.is_tensor(o) else o.pooler_output
with torch.no_grad(): T = torch.nn.functional.normalize(f(m.get_text_features(**p(text=["the sound of " + t for t in TX], return_tensors="pt", padding=True))), dim=-1)
def score(X):
    out = []
    for i in range(0, len(X), 16):
        with torch.no_grad(): a = torch.nn.functional.normalize(f(m.get_audio_features(**p(audio=[x.astype("f4") for x in X[i:i + 16]], sampling_rate=48000, return_tensors="pt"))), dim=-1)
        out.append((a @ T.T).numpy())
    return np.concatenate(out)
top = lambda s, k=5: ", ".join(f"{TX[i]} {s[i]:.2f}" for i in np.argsort(-s)[:k])
if sys.argv[1] == "bank":
    B = np.load(HERE + "/bank.npz"); X, Nn = [], []
    for k in sorted({q.split("/")[0] for q in B.files}):
        S = [str(s) for s in B[k + "/src"]]
        for g in dict.fromkeys(S):
            I = [i for i, s in enumerate(S) if s == g][:8]; z = np.concatenate([np.r_[B[f"{k}/{i}"].mean(1)[:480000], np.zeros(5000)] for i in I])
            for a in range(0, min(len(z), 1440000), 480000):
                y = z[a:a + 480000]
                if len(y) > 48000 or a == 0: y = np.tile(y, int(np.ceil(144000 / len(y)))) if len(y) < 144000 else y; X.append(y * .4); Nn.append(f"{k:11s}{g[:26]:27s}{a // 48000:3d}s")
    for n, s in zip(Nn, score(X)): print(n, "|", top(s, 4), "  <<< VOICE" if s[21] > .3 else "")
else:
    x = load(sys.argv[1]).mean(1); w = float(sys.argv[2]) if len(sys.argv) > 2 else 4.; n = int(w * SR); X = [x[i:i + n] for i in range(0, len(x) - n // 2, n)]; S = score([y / max(np.abs(y).max(), 1e-6) * .5 for y in X])
    for i, s in enumerate(S): print(f"{i * w:5.1f}-{min((i + 1) * w, len(x) / SR):4.1f} | {top(s, 5)} || synth {s[25]:.2f} out of tune {s[31]:.2f} voice {s[21]:.2f}")
