"""Full 70 s takes for Wide Open, 137 BPM, exact section lengths. Reads the key from ELEVENLABS_API_KEY.
python3 gen_music.py <out_dir> A1 [B1 ...]    the letter is the version, the number the attempt; attempt 3 and up are refused"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
V = "Aah, ooh-ah,\naah-oh, aah.\nAah, ooh-ah,\nooh, aah."       # vowels only: she sings, she says nothing
VOICE = ['lead: one warm elderly woman singing solo', 'aged husky grandmother voice, smiling', 'wordless vowels only']
MEL = 'the same simple rising and falling major melody'
# name, bars, direction, vowels, first styles, last styles, avoid, voice?
SECT = [
 ('Intro', 4, 'only a dry leaf bundle shaken in time, one shake on every beat, night insects, a quiet river', '', ['only a dry leaf rattle shaker on every beat', 'nothing else plays', 'night insects and river ambience', 'very sparse'], [], ['kick drum', 'bass', 'synth', 'chords', 'melody', 'drums', 'loud'], 0),
 ('Verse', 4, 'soft kick pulse and a warm rolling bass start on the first beat, she begins to sing', V, ['soft four on the floor pulse', 'warm rolling bassline enters', 'she sings the melody quietly, close'], ['leaf shaker keeps time'], ['big drums', 'loud', 'breakdown'], 1),
 ('Verse 2', 4, 'hand drums and bright plucks, one more layer with every bar', V, ['hand drums join', 'bright plucked arpeggio joins', 'a new layer every bar', 'growing joy'], [MEL], ['breakdown', 'quiet'], 1),
 ('Build', 2, 'the build: rising snare and hand drum roll, everything climbs', "Aah, aah,\naah, aah!", ['uplifting build-up', 'accelerating drum roll', 'rising pitch', 'filter opening'], ['anticipation'], ['drop', 'relaxed groove'], 1),
 ('Build peak', 2, 'no kick, the riser climbs to the top, then a complete stop on the last beat', "Aaaah!", ['no kick drum', 'huge riser', 'climbing to the peak', 'complete silence on the last beat'], ['anticipation'], ['kick drum', 'bass line', 'steady groove', 'drop'], 1),
 ('Drop', 4, 'the drop lands on the first beat, wide and euphoric, she sings the big melody', V, ['euphoric drop on beat one', 'full kick and rolling offbeat bass from the first beat', 'wide joyful hands in the air', 'she sings the main melody loud and free'], [MEL], ['slow build', 'quiet', 'breakdown'], 1),
 ('Drop 2', 4, 'full energy, her melody overlaps itself in canon, echo upon echo', V, ['full kick and bass continue', 'the vocal melody overlaps itself as a canon', 'long tempo-synced vocal echoes', 'counter-melody'], [MEL], ['quiet', 'breakdown'], 1),
 ('Drop 3', 4, 'full energy, new bright colours with every bar', V, ['full kick and bass continue', 'fast bright arpeggios', 'a new colour every bar', 'soaring'], [MEL], ['quiet', 'breakdown'], 1),
 ('Breakdown', 4, 'all drums and bass stop at once, only her voice over one warm sustained chord', "Aah, ooh,\naah.", ['no drums at all', 'only the solo voice and one warm held chord', 'intimate, close, tender', 'still'], ['happy and loving'], ['kick drum', 'percussion', 'bass line', 'riser', 'snare', 'loud', 'sad'], 1),
 ('Final Drop', 4, 'the biggest and happiest drop lands on the first beat, everything plays', V, ['the biggest happiest moment', 'massive drop on beat one', 'full kick and rolling bass from the first beat', 'all layers together', 'ecstatic joy'], [MEL], ['slow build', 'quiet', 'breakdown'], 1),
 ('Outro', 5, 'the beat falls away, only her voice, a soft chord, the river and first morning birds', "Aah, ooh-ah,\naah.", ['no drums', 'only her voice and a soft warm chord', 'river and first morning birds', 'peaceful, sunrise'], ['gentle natural ending'], ['kick drum', 'bass line', 'loud', 'new melody'], 1)]
# Second attempts. The first ones showed: the model plays at 136.0 whatever is asked, lets the first quiet section run on for 8 bars, holds one long note instead of a tune,
# and carries the drop straight through the break. So: bar lengths at 136, no leaves-only opening (the first takes have it), a tune with a note on every beat, a longer break and last drop to cut from.
L1 = "La la lay-oh, la-la lay,\noh la-la lay-oh, ah.\nLa la lay-oh, la-la lay,\nah la-la, oh-ah."
TUNE = ['lively singable folk-like tune with a new note on every beat', 'rising and falling major melody, easy to hum']
HELD = ['one long held note', 'vocal drone', 'long intro']
SECT2 = [
 ('Verse', 4, 'starts at once on the first beat: soft kick pulse, warm rolling bass, dry leaf shaker, she sings the tune', L1, ['she sings the tune from the first beat, close and clear', 'soft four on the floor kick', 'warm rolling bassline', 'dry leaf shaker'], TUNE, ['big drums', 'silence'] + HELD, 1, 'medium'),
 ('Verse 2', 4, 'hand drums and bright plucks join, one more layer with every bar, she keeps singing', L1, ['hand drums join', 'bright plucked arpeggio joins', 'she keeps singing the tune'], TUNE + ['growing joy'], ['breakdown', 'quiet'] + HELD, 1, 'medium'),
 ('Build', 2, 'the build: snare and hand drum roll gets faster, everything climbs', "La la lay-oh, la la lay-oh!", ['uplifting build-up', 'accelerating snare roll', 'rising riser', 'filter opening'], ['anticipation'], ['drop', 'relaxed groove'], 1, 'medium'),
 ('Build peak', 2, 'no kick, fastest roll, the riser reaches the top, dead stop on the last beat', "Lay-oh, lay-oh, aaah!", ['no kick drum', 'huge riser', 'fastest snare roll', 'dead stop on the last beat'], ['anticipation'], ['bass line', 'steady groove', 'drop'], 1, 'medium'),
 ('Drop', 4, 'the drop lands on the first beat, wide and euphoric, she sings the tune loud and free', L1, ['euphoric drop on beat one', 'full kick and rolling bass', 'wide joyful lead synth doubles her tune', 'she sings the tune loud and free'], TUNE, ['slow build', 'quiet', 'breakdown'] + HELD, 1, 'medium'),
 ('Drop 2', 4, 'full energy, her tune overlaps itself in canon, echo upon echo', L1, ['full kick and bass continue', 'her tune overlaps itself as a canon', 'tempo-synced vocal echoes', 'counter-melody'], TUNE, ['quiet', 'breakdown'] + HELD, 1, 'medium'),
 ('Drop 3', 4, 'full energy, fast bright arpeggios, soaring', L1, ['full kick and bass continue', 'fast bright arpeggios', 'soaring'], TUNE, ['quiet', 'breakdown'] + HELD, 1, 'medium'),
 ('Breakdown', 6, 'every drum and the bass stop at once. A cappella: only her voice, slow and tender, over one soft warm held chord', "Lay-oh, la-la lay,\nah, oh-ah.\nLay-oh, la-la lay, ah.", ['a cappella solo voice over one soft held pad chord', 'no drums at all', 'no bass', 'very quiet, intimate, tender'], ['happy and loving'], ['drums', 'kick drum', 'percussion', 'hi-hat', 'bass line', 'arpeggio', 'riser', 'snare', 'loud', 'energetic', 'sad'], 1, 'low'),
 ('Final Drop', 6, 'the biggest and happiest drop lands on the first beat, everything plays at once', L1, ['massive euphoric drop on beat one', 'the biggest happiest moment', 'full kick and rolling bass from the first beat', 'all layers together', 'clapping'], TUNE, ['slow build', 'quiet', 'breakdown'] + HELD, 1, 'medium'),
 ('Outro', 5, 'the drums and bass are gone, only her voice and one soft chord, river and first morning birds', "La la lay-oh, la-la lay,\nah, oh-ah.", ['no drums', 'only her solo voice and a soft warm pad', 'river and first morning birds', 'peaceful, sunrise'], ['gentle natural ending'], ['drums', 'kick drum', 'bass line', 'loud', 'energetic'], 1, 'low')]
TAKES = {
 'A': ['classic euphoric uplifting trance', 'wide supersaw chords', 'shimmering gated plucks', 'driving offbeat bass', 'big emotional major chord progression', 'A major'],
 'B': ['organic earthy tribal trance', 'live djembe, congas and frame drums', 'wooden flute answers', 'deep warm sub bass', 'kalimba and marimba plucks', 'acoustic and human', 'D major'],
 'C': ['happy psychedelic trance', 'fast rolling sixteenth-note psytrance bass', 'bubbling liquid acid synths', 'shimmering opal arpeggios', 'crystalline bells', 'playful, swirling', 'E major']}
NEG = ['lyrics', 'words', 'spoken word', 'rap', 'male vocals', 'choir', 'young pop vocal', 'autotune', 'dark', 'sad', 'aggressive', 'minor key', 'fade in', 'tempo changes', 'lo-fi quality', 'distorted']
def make(tag):
    if tag[1:] not in ('1', '2') or os.path.exists(f'{OUT}/{tag}.mp3'): return f'{tag}: refused, over the limit or already made'
    base = ['137 BPM', '4/4', 'steady tempo', 'studio quality production'] + TAKES[tag[0]]; ch = []; done = 0.; BAR = 240000 / (137 if tag[1] == '1' else 136)
    fix = json.load(open(f'{OUT}/{tag}.fix.json')) if os.path.exists(f'{OUT}/{tag}.fix.json') else {}
    for name, bars, cue, vow, first, last, bad, sing, *adh in (SECT if tag[1] == '1' else SECT2):
        ms = round((done + bars) * BAR) - round(done * BAR); done += bars; f = fix.get(name, {})
        # the opening carries only its own sound, not the style of the drop
        body = (['137 BPM', 'steady tempo', 'field recording', TAKES[tag[0]][-1]] if not sing else ((VOICE if tag[1] == '1' else VOICE[:2] + ['wordless la-la vocalise']) if name not in ('Build', 'Build peak') else VOICE[:1]) + base)
        ch.append(dict(text=f'[{name}]\n{{{f.get("cue", cue)}}}' + (f'\n{vow}' if vow else ''), duration_ms=ms, positive_styles=first + f.get('add', []) + body + last,
                       negative_styles=[n for n in NEG if sing or n != 'lyrics'] + bad + f.get('bad', []) + ([] if sing else ['vocals', 'singing']), context_adherence=adh[0] if adh else 'medium'))
    plan = dict(model_id='music_v2_5', composition_plan=dict(chunks=ch)); json.dump(plan, open(f'{OUT}/{tag}.plan.json', 'w'), indent=1)
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(plan).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=420) as r: d = r.read()
    except urllib.error.HTTPError as e: return f'{tag}: HTTP {e.code} {e.read()[:700].decode(errors="replace")}'
    open(f'{OUT}/{tag}.mp3', 'wb').write(d); return f'{tag}: {len(d) / 1e6:.2f} MB'
def left(): d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=20)); return d['character_limit'] - d['character_count']
print('credits before', left(), flush=True)
with ThreadPoolExecutor(2) as ex:
    for l in ex.map(make, sys.argv[2:]): print(l, flush=True)
print('credits left', left())
