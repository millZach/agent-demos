"""Optional narration rebuild. Use the Kokoro v1.0 ONNX model and voices."""
from pathlib import Path
import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly

import sys
out = Path(__file__).resolve().parent
models = Path(sys.argv[1])
opts = ort.SessionOptions()
opts.intra_op_num_threads = 4
opts.inter_op_num_threads = 1
session = ort.InferenceSession(str(models/'kokoro-v1.0.onnx'), opts, providers=['CPUExecutionProvider'])
tts = Kokoro.from_session(session, str(models/'voices-v1.0.bin'))
voice = .72*tts.get_voice_style('af_heart') + .28*tts.get_voice_style('af_bella')
rate = 48000
takes = {
    "vanish": [
        (.06,2.66,"Can you make all three yellow dots disappear?",1.06),
        (2.79,5.33,"Keep your eyes on the white cross.",1.0),
        (5.82,8.86,"Notice the yellow dots without looking at them.",1.0),
        (11.19,13.75,"How many can you still see?",.96),
        (14.77,16.74,"Keep watching the cross.",.99),
        (17.01,19.86,"All three dots were there the whole time.",.98),
    ],
    "faces": [
        (.12,2.68,"Which of these faces looks distorted?",.99),
        (2.82,5.06,"Stare at the cross in the middle.",1.03),
        (6.3,9.66,"Keep your eyes still as the faces change.",.96),
        (10.45,12.64,"Do any of them look strange?",1.0),
        (13.01,15.5,"Now look directly at the faces.",.99),
        (16.92,19.81,"Pause anywhere. None of the faces were warped.",1.09),
    ],
    "curveball": [
        (.08,2.27,"Can you bend this ball's path?",1.02),
        (2.42,4.75,"Follow the ball with your eyes.",1.0),
        (4.98,7.38,"Now stare at the red cross.",1.0),
        (7.63,9.80,"Does the ball drift sideways?",1.0),
        (10.02,12.32,"Look back at the ball.",.98),
        (12.47,14.84,"Back to the red cross.",.98),
        (15.12,17.26,"Watch the white line.",.96),
        (17.46,19.83,"It fell straight down every time.",.97),
    ]
}
for slug,lines in takes.items():
    if len(sys.argv)>2 and slug not in sys.argv[2:]:
        continue
    mix = np.zeros(20*rate)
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
    sf.write(out/(slug+'.wav'),mix,rate,subtype='PCM_16')
