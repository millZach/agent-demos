"""An ear for someone who cannot hear: scores real audio against written descriptions (CLAP, open model, used only for checking, never for making sound).
/work/grass/sound/ear/bin/python src/sound_ear.py bank | mix <file.wav> [seconds per window]"""
import sys, os, subprocess, numpy as np, torch
torch.set_num_threads(8)
from transformers import ClapModel, ClapProcessor
H = "/work/grass/sound/"; m = ClapModel.from_pretrained(H + "clap").eval(); p = ClapProcessor.from_pretrained(H + "clap")
TX = ["footsteps on grass", "a dull thud on soil", "a wooden knock", "wood creaking", "a plucked string", "a rope or leather creaking", "fabric rustling", "dry grass rustling", "wind blowing into a microphone", "wind in tall grass", "a skylark singing", "birds singing", "wings flapping", "a body falling on the ground", "hands rubbing together", "small mechanical clicks", "a camera shutter", "a person speaking", "a person laughing", "a person breathing heavily", "music", "an electronic synthesizer sound", "an engine", "rain", "water splashing", "crackling fire", "gunshots", "a door creaking", "metal clanking", "silence with faint hiss", "someone running through grass outdoors", "handling a microphone"]
def feat(o): return o if torch.is_tensor(o) else o.pooler_output
with torch.no_grad(): T = torch.nn.functional.normalize(feat(m.get_text_features(**p(text=["the sound of " + t for t in TX], return_tensors="pt", padding=True))), dim=-1)
def score(X):
    out = []
    for i in range(0, len(X), 16):
        with torch.no_grad(): a = torch.nn.functional.normalize(feat(m.get_audio_features(**p(audio=[x.astype("f4") for x in X[i:i + 16]], sampling_rate=48000, return_tensors="pt"))), dim=-1)
        out.append((a @ T.T).numpy())
    return np.concatenate(out)
def top(s, k=5): return ", ".join(f"{TX[i]} {s[i]:.2f}" for i in np.argsort(-s)[:k])
if sys.argv[1] == "bank":
    B = np.load(H + "bank.npz"); src = {q.split(":")[0]: q.split(":")[1].split(",") for q in B["src"]}; X, N = [], []
    for k, f in src.items():
        for g in dict.fromkeys(f):
            z = np.concatenate([np.r_[B[f"{k}/{i}"], np.zeros(6000)] for i in range(len(f)) if f[i] == g][:8]); z = np.tile(z, int(np.ceil(144000 / len(z)))) if len(z) < 144000 else z; X.append(z * .2); N.append(f"{k:10s}{g}")
    for n, s in zip(N, score(X)): print(n, "|", top(s, 4))
elif sys.argv[1] == "stems":
    for k, wins in dict(wind=[(2.4, 6), (14, 19)], grass_wind=[(0, 4)], place=[(23, 28), (31, 36)], robot_feet=[(4, 9), (12, 19), (42, 47)], robot_grass=[(5, 9), (12, 18)], robot_wood_cord=[(4, 9), (10, 14), (14, 19), (40, 43)], fall=[(19, 22.5)], robot_close=[(0, 4), (27, 30.5), (32, 35.4), (35.4, 38.8), (38.9, 40), (41, 42.3)], friend_feet=[(0.4, 1.4), (9, 19), (21, 31)], friend_cloth_hand=[(9, 19), (40, 43)]).items():
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", H + f"stems/{k}.wav", "-f", "f32le", "-ar", "48000", "-ac", "1", "-"], capture_output=True).stdout, "f4"); Y = [x[int(a * 48000):int(z * 48000)] for a, z in wins]; Y = [y / max(np.abs(y).max(), 1e-6) * .5 for y in Y]
        for w, s in zip(wins, score(Y)): print(f"{k:18s}{w[0]:4g}-{w[1]:<4g} |", top(s, 5), f"|| synth {s[TX.index('an electronic synthesizer sound')]:.2f} music {s[TX.index('music')]:.2f}")
else:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[2], "-f", "f32le", "-ar", "48000", "-ac", "1", "-"], capture_output=True).stdout; x = np.frombuffer(r, "f4"); w = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0; n = int(w * 48000); X = [x[i:i + n] for i in range(0, len(x) - n // 2, n)]; S = score([y / max(np.abs(y).max(), 1e-6) * .5 for y in X])
    for i, s in enumerate(S): print(f"{i*w:5.1f}-{min((i+1)*w, len(x)/48000):4.1f}", "|", top(s, 6))
    bad = [TX.index(b) for b in ("a person speaking", "a person laughing", "music", "an electronic synthesizer sound", "an engine", "rain")]; print("worst unwanted:", ", ".join(f"{TX[b]} {S[:, b].max():.2f} at {S[:, b].argmax()*w:.0f}s" for b in bad))
