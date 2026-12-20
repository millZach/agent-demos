# What a listening model (CLAP, runs here, free) makes of every take, for someone who cannot hear them: the best matching descriptions out of one shared list.
# usage: uv run --no-project --with torch --with transformers --with numpy python audio/recognise.py <folder> [name-part...]
import glob, os, subprocess, sys
import numpy as np, torch
from transformers import ClapModel, ClapProcessor
SAY = {
 'roll': 'small toy car wheels rolling on a plastic track', 'booster': 'small electric motor whirring', 'room': 'quiet room with birds outside', 'purr': 'a cat purring', 'launch': 'a fast mechanical zip',
 'bump': 'two small metal objects knocking together', 'land': 'a small object hitting hard plastic', 'wreck': 'small metal and plastic objects clattering on a wooden table', 'scrape': 'plastic scraping', 'skid': 'small wheels skidding and chattering',
 'rocket': 'a firework rocket whooshing away', 'boom': 'a firecracker bang', 'marbles': 'glass marbles dropping and bouncing', 'shock': 'a blast of compressed air', 'nitro': 'a gas torch roaring flame',
 'jaw_wind': 'a ratchet clicking', 'jaw_snap': 'a loud plastic snap', 'chomp': 'plastic crunching', 'hiss': 'a cat hissing', 'swipe': 'a soft whoosh', 'swat': 'a thud and a rattle', 'pickup': 'a plastic lid popping open',
 'sticks': 'drumsticks clicking together', 'gate': 'a gate slamming open', 'bell': 'a small bell ringing', 'popper': 'a party popper', 'whoosh': 'something swinging fast through the air',
 'vac': 'a vacuum cleaner', 'vac_hit': 'a hard plastic knock and clatter', 'clang': 'a loud metal clang', 'tip': 'a squeaky hinge', 'pour': 'many glass marbles pouring and bouncing', 'topple': 'books sliding and falling', 'thud': 'a heavy book slamming on a table',
 '-voice': 'a person speaking', '-music': 'music', '-beep': 'an electronic beep', '-synth': 'a synthesizer sound effect', '-silence': 'silence', '-hum': 'static noise', '-meow': 'a cat meowing', '-gun': 'a gunshot', '-engine': 'a real car engine',
}
name = 'laion/clap-htsat-unfused'; M, P = ClapModel.from_pretrained(name).eval(), ClapProcessor.from_pretrained(name)
keys = list(SAY); feats = lambda r: r if torch.is_tensor(r) else r.pooler_output; norm = lambda v: v / v.norm(dim=-1, keepdim=True)
with torch.no_grad():
    T = norm(feats(M.get_text_features(**P(text=['This is a sound of ' + SAY[k] for k in keys], return_tensors='pt', padding=True))))
    for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.mp3'))):
        n = os.path.basename(f)[:-4]
        if len(sys.argv) > 2 and not any(a in n for a in sys.argv[2:]): continue
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); x = x * (.8 / max(1e-5, np.abs(x).max()))
        try: i = P(audio=x, sampling_rate=48000, return_tensors='pt')
        except TypeError: i = P(audios=x, sampling_rate=48000, return_tensors='pt')
        s = (norm(feats(M.get_audio_features(**i))) @ T.T)[0].numpy(); o = np.argsort(-s); k = n.rsplit('_', 1)[0]
        mine = keys.index(k) if k in keys else None
        print(f"{n:12s} " + (f"own {s[mine]:+.2f} rank {int(np.where(o == mine)[0][0]) + 1:2d} | " if mine is not None else '') + ', '.join(f'{keys[j]} {s[j]:+.2f}' for j in o[:4]), flush=True)
