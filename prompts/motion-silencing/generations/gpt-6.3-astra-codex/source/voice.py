"""Optional narration rebuild. Use the Kokoro v1.0 ONNX model and voices."""
from pathlib import Path
import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly

root = Path(__file__).resolve().parents[1]
models = root/'voice-model'
opts = ort.SessionOptions()
opts.intra_op_num_threads = 4
opts.inter_op_num_threads = 1
session = ort.InferenceSession(str(models/'kokoro-v1.0.onnx'), opts, providers=['CPUExecutionProvider'])
tts = Kokoro.from_session(session, str(models/'voices-v1.0.bin'))
voice = .72*tts.get_voice_style('af_heart') + .28*tts.get_voice_style('af_bella')
rate = 48000
mix = np.zeros(20*rate)
lines = [
    (.10, 2.17, 'Can you freeze these colors?', 1.01),
    (2.32, 4.29, 'Stare at the white cross.', 1.0),
    (4.93, 7.22, 'Did the colors just stop changing?', 1.01),
    (7.47, 9.52, 'Now follow the circled dot.', 1.04),
    (10.17, 12.29, 'See it changing color?', .98),
    (12.57, 14.82, 'Look back at the white cross.', .98),
    (17.02, 19.85, 'The colors never stopped changing.', .94),
]
for start,end,text,speed in lines:
    for attempt in range(4):
        x,sr = tts.create(text,voice=voice,lang='en-us',speed=speed)
        signal = np.flatnonzero(abs(x)>.004)
        x = x[max(0,signal[0]-int(sr*.035)):signal[-1]+int(sr*.072)]
        if len(x)/sr < end-start:
            break
        speed *= len(x)/sr/(end-start) * 1.04
    assert len(x)/sr < end-start
    print('%05.2f - %05.2f   %s'%(start,start+len(x)/sr,text),flush=True)
    x = resample_poly(x,rate,sr)
    x = sosfilt(butter(2,75,'highpass',fs=rate,output='sos'),x)
    x *= .154 / np.sqrt(np.mean(x*x))
    x = .86*np.tanh(x/.86)
    x[:240] *= np.linspace(0,1,240)
    x[-960:] *= np.linspace(1,0,960)
    offset = round(rate*start)
    mix[offset:offset+len(x)] += x
sf.write(root/'source'/'narration.wav',mix,rate,subtype='PCM_16')
