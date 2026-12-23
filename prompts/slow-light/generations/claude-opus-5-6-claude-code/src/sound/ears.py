"""Does each ear hear a thing first and louder on the side where it stands?   python -I sound/ears.py stem:from:to ...   (+ = left)"""
import pathlib, sys
import numpy as np, soundfile as sf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import dsp
O = pathlib.Path(__file__).resolve().parent.parent / "out" / "sound" / "stems"
for a in sys.argv[1:]:
    n, a, b = a.split(":"); x = sf.read(O / f"{n}.wav", start=int(float(a) * 48000), stop=int(float(b) * 48000))[0]; y = np.stack([dsp.band(x[:, c], 150, 1200) for c in (0, 1)]); N = 2 * y.shape[1]; q = np.fft.irfft(np.fft.rfft(y[1], N) * np.conj(np.fft.rfft(y[0], N)), N); w = np.r_[q[-60:], q[:61]]; j = int(w.argmax()) - 60; hi = [dsp.rms(dsp.band(x[:, c], 2500, 9000)) for c in (0, 1)]; print(f"{n:7s} {a} to {b} s: left hears it {j / 48:+.2f} ms earlier, {20 * np.log10((dsp.rms(y[0]) + 1e-9) / (dsp.rms(y[1]) + 1e-9)):+.1f} dB louder below 1.2 kHz, {20 * np.log10((hi[0] + 1e-9) / (hi[1] + 1e-9)):+.1f} dB above 2.5 kHz")
