"""Eleven double bass recordings for the new octave travel the same way.  python flacbank.py pack | unpack"""
import sys, subprocess, pathlib, numpy as np
H = pathlib.Path(__file__).resolve().parent; B = H / 'in/bank'; F = H / 'in/bankflac'; L = 'cb_vE1_1 cb_vE1_3 cb_of2_pp_up cb_of2_pp_down cb_od2_pp_up cb_vFs1_3 cb_vE2_1 cb_vE2_3 cb_oe3_pp_up cb_oe3_pp_down cb_vCs2_1'.split()
if sys.argv[1] == 'pack':
    F.mkdir(exist_ok=True)
    for n in L: x = np.load(B / f'{n}.npy'); assert np.abs(x).max() < 3.9; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's32le', '-ar', '48000', '-ac', '2', '-i', '-', '-sample_fmt', 's32', '-c:a', 'flac', str(F / f'{n}.flac')], input=(np.round(x.astype('f8') / 4 * 2 ** 23).astype('<i4') << 8).tobytes(), check=True); print(n, len(x), x.dtype, f'{(F / (n + ".flac")).stat().st_size / 1e6:.1f} MB')
else:
    B.mkdir(exist_ok=True, parents=True)
    for n in L:
        if not (F / f'{n}.flac').exists() or (B / f'{n}.npy').exists(): continue
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(F / f'{n}.flac'), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').reshape(-1, 2) * np.float32(4); np.save(B / f'{n}.npy', x); print(n, len(x))
