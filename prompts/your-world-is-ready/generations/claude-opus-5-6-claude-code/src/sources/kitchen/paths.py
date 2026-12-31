"""all readable text inside a packed .blend that could give us away: ./W -m 1 -t 1 paths.py file.blend"""
import io, re, sys, zstandard
f = sys.argv[sys.argv.index("--") + 1:][0]
b = zstandard.ZstdDecompressor().stream_reader(open(f, "rb"), read_across_frames=True).read()
print("UNPACKED", len(b), b[:17])
W = {m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{5,}", b)}
print("FOUND", sorted(w for w in W if re.search(r"/root|/home|/tmp|zach|worlds|kitchen|\.ttf|\.exr|\.npz|\.png|\.jpg|\.blend|\.py|miller|render-box|\bagent", w, re.I))[:30])
