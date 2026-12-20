# What can be measured about a song without ears: length, tempo, loudness, silence at the ends, level through the song, and the words sung (ElevenLabs speech to text) against the words written.
# Needs ELEVENLABS_API_KEY. usage: python3 check_music.py <list.json> <file.mp3...>     File names are <song>_<take>.mp3. WORDS=0 skips the transcript, which costs credits.
import json, os, re, subprocess, sys, difflib, uuid, urllib.request
import numpy as np
from concurrent.futures import ThreadPoolExecutor
songs = {s['name']: s for s in json.load(open(sys.argv[1], encoding='utf-8'))['songs']}
key = os.environ['ELEVENLABS_API_KEY']
SR, HOP = 22050, 110
def heard(f):
    b = uuid.uuid4().hex; body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (('model_id', 'scribe_v1'), ('language_code', 'en'), ('tag_audio_events', 'false')))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="song.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode() + open(f, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/speech-to-text', body, {'xi-api-key': key, 'Content-Type': f'multipart/form-data; boundary={b}'})
    return json.load(urllib.request.urlopen(rq, timeout=300))['text']
def look(f):
    name = os.path.basename(f)[:-4].rsplit('_', 1)[0]; song = songs[name]
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    n = 1024; w = np.hanning(n); k = (len(x) - n) // HOP; S = np.log1p(30 * np.abs(np.fft.rfft(np.stack([x[i * HOP:i * HOP + n] * w for i in range(k)]), axis=1)))
    e = np.maximum(np.diff(S, axis=0), 0).sum(1); e -= e.mean(); ac = np.correlate(e, e, 'full')[len(e) - 1:]; fps = SR / HOP
    best = max(np.arange(140, 200, .25), key=lambda b: sum(ac[int(round(60 / b * m * fps))] for m in (1, 2, 4, 8)))
    db = lambda v: 20 * np.log10(np.sqrt(np.mean(np.square(v))) + 1e-9); env = np.array([db(x[i:i + SR // 10]) for i in range(0, len(x) - SR // 10, SR // 10)])
    loud = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', loud)[-1]; pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', loud)[-1]
    at = np.cumsum([0] + [p[1] / 1000 for p in song['parts']]); parts = [f"{p[0]} {db(x[int(a * SR):int(b * SR)]):.0f}" for p, a, b in zip(song['parts'], at, at[1:])]
    quiet = [round(i / 10, 1) for i in range(len(env)) if env[i] < -45]
    out = f"{f}: {len(x) / SR:.1f} s, tempo {best:.1f} (asked {next(s for s in song['styles'] if 'BPM' in s)}), {I} LUFS, peak {pk} dB\n   level by part: {', '.join(parts)}\n   near silent at (s): {quiet[:14]}{' ...' if len(quiet) > 14 else ''}; last sound at {np.max(np.nonzero(env > -45)) / 10:.1f}"
    if os.environ.get('WORDS') != '0':
        clean = lambda t: re.sub(r"[^a-z' ]", ' ', t.lower().replace('-', ' ')).split()
        want, got = clean(' '.join(p[3] for p in song['parts'])), heard(f); share = sum(m.size for m in difflib.SequenceMatcher(None, want, clean(got), autojunk=False).get_matching_blocks()) / len(want)
        out += f"\n   {share * 100:.0f}% of the written words heard in order. Heard: {got}"
    return out
with ThreadPoolExecutor(2) as ex:
    for line in ex.map(look, sys.argv[2:]): print(line, flush=True)
