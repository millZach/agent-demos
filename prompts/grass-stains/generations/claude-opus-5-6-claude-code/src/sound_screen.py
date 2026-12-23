"""Is there a person or a bird hidden in a source? ear/bin/python src/sound_screen.py   scores every 3 s of every recording used"""
import sys, re, os; sys.argv = ["x", "none", "/dev/null"]
import numpy as np, subprocess, torch; here = os.path.dirname(os.path.abspath(__file__)); src = open(here + "/sound_ear.py", encoding="utf8").read().split('if sys.argv[1] == "bank"')[0]; exec(src)
TX = ["a person speaking", "a person breathing or panting", "a person laughing or shouting", "a person grunting", "a dog", "birds chirping", "music", "footsteps in grass", "wood", "wind", "rustling", "a thud", "a click", "hiss"]
with torch.no_grad(): T = torch.nn.functional.normalize(feat(m.get_text_features(**p(text=["the sound of " + t for t in TX], return_tensors="pt", padding=True))), dim=-1)
F = sorted(set(re.findall(r"\| https://freesound.org/s/(\d+)/", open(H + "sources.md").read()))); X, N = [], []
for k in ["f" + f for f in F] + ["m532", "m1898", "m1920", "m1921", "m1922", "m1925", "m2432", "m3157"]:
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", H + f"raw/{k}.wav", "-f", "f32le", "-ar", "48000", "-ac", "1", "-"], capture_output=True).stdout, "f4")
    for i in range(0, max(1, len(x) - 48000), 144000): y = x[i:i + 144000]; X.append(y / max(np.abs(y).max(), 1e-6) * .5); N.append((k, i // 48000))
S = score(X); hum = S[:, :4].max(1) - S[:, 7:].max(1); bird = S[:, 5] - S[:, 7:].max(1)
print("people:"); [print("  ", N[i], TX[int(S[i, :4].argmax())], round(float(S[i, :4].max()), 2), "against", TX[7 + int(S[i, 7:].argmax())], round(float(S[i, 7:].max()), 2)) for i in np.argsort(-hum)[:22] if hum[i] > -.06]
print("birds:"); [print("  ", N[i], round(float(S[i, 5]), 2), "against", round(float(S[i, 7:].max()), 2)) for i in np.argsort(-bird)[:12] if bird[i] > 0]
