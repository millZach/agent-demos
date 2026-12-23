"""plain Python: assets/dress.json = the parts of dress.blend, then one entry per cache with its place in the film.   times.py <parts.json>"""
import json, sys, os
A = '/root/work/alice/assets/'; D = '/root/work/alice/cache/dress/'
def c(name, blend, a, b, n, blend_in, blend_out, **k):
    f0 = round(a * 60); e = dict(name='DRS_cache_' + name, w=0, d=0, h=0, tris=0, kind='cache', moving=[], blend=A + blend, files={o: D + '%s_%s.abc' % (name, f) for o, f in (('DRS_skirt', 'skirt'), ('DRS_apron', 'apron2'), ('DRS_petti', 'petti'))},
             film_first_s=a, film_last_s=b, film_first_frame=f0, film_last_frame=round(b * 60), fps=60, cache_first_frame=1, cache_frames=n, cache_frame_at_film_last=1 + round(b * 60) - f0,
             formula='cache_frame = film_frame - %d  (film_frame = seconds * 60, cache_frame = scene frame inside this blend, first is 1)' % (f0 - 1), blend_in=blend_in, blend_out=blend_out); e.update(k); return e
L = json.load(open(sys.argv[1])) + [
 c('billow', 'dress.blend', 11.9, 20.8, 900, 'none needed', 'hard switch to float anywhere between 20.8 and 28.5 s, while the dress is out of view. The two do not match in shape', loop_frames=300, note='the 5 s loop is stored three times, so any start works: the film may begin at cache frame 1..300 and run on to 900'),
 c('float', 'dress_float.blend', 28.5, 33.0, 285, 'hard switch while out of view', 'hard cut to drop at film frame 1980 (33.0 s): float cache frame 271 = drop cache frame 1, no cross-fade', note='14 spare frames after 33.0 s, equal to the drop, for motion blur'),
 c('drop', 'dress_drop.blend', 33.0, 37.383, 264, 'takes over from float at film frame 1980, same shape', 'after cache frame 264 hold the last frame, the cloth is still', landing_cache_frame=145, landing_film_s=35.4, note='boots and stockings are keyframed objects in the same blend: take their keys from the same cache frame')]
json.dump(L, open(A + 'dress.json.tmp', 'w'), indent=1); os.replace(A + 'dress.json.tmp', A + 'dress.json'); print('dress.json', len(L), 'entries')
