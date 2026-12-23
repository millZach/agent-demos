"""Writes sound/SOURCES.md for the recordings the mix really opens, and keeps short copies of just those stretches.
    python -I sound/sources.py            SOURCES.md from sound/used.json (written by mix.py) and the list in fetch.py
    python -I sound/sources.py clips      also cuts sound/clips/<name>.flac with a second to spare on each side; the mix can be rebuilt from these alone"""
import json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import fetch
U = json.loads((HERE / "used.json").read_text()); S = {s["key"]: s for s in fetch.S}; FOR = json.loads((HERE / "for.json").read_text()) if (HERE / "for.json").exists() else {}
def size(d): return sum(f.stat().st_size for f in d.glob("*")) / 1e6 if d.exists() else 0
if "clips" in sys.argv:
    from concurrent.futures import ThreadPoolExecutor
    C = HERE / "clips"; C.mkdir(exist_ok=True); [f.unlink() for f in C.glob("*")]; ix = {}
    def cut(k):
        a, b = U[k]; a = max(a - 1.0, 0); f = next((HERE / "raw").glob(k + ".*")); subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", f"{a}"] + (["-t", f"{b - a + 1.0}"] if b < 5000 else []) + ["-i", str(f), "-map", "a:0", "-map_metadata", "-1", "-sample_fmt", "s32", "-c:a", "flac", "-compression_level", "8", str(C / f"{k}.flac")], check=True); n = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(C / f"{k}.flac")], capture_output=True, text=True).stdout; return k, [round(a, 4), round(float(n), 4)]
    with ThreadPoolExecutor(6) as ex: ix = dict(ex.map(cut, sorted(U)))
    (C / "index.json").write_text(json.dumps(ix, indent=1)); print(len(ix), "clips,", f"{size(C):.0f} MB")
WHY = {"PDM": "the item's record on archive.org carries `licenseurl` creativecommons.org/publicdomain/mark/1.0 (Public Domain Mark), set by the recordist on radio aporee", "CC0": "the item's record on archive.org carries `licenseurl` creativecommons.org/publicdomain/zero/1.0 (CC0). Digitised tapes of the USC sound effects archive"}
o = ["# Where every sound comes from", "", f"{len(U)} real recordings. No music, no voices, nothing made by code, nothing made by a model. `sound/mix.py` cuts, slows, filters and places them.", "", "Only recordings whose own page says public domain or CC0. Four kinds of page:", "",
     "- **radio aporee recordings on archive.org**: " + WHY["PDM"] + ".", "- **USC Sound Effects Archive on archive.org** (Red Library, Gold Tapes, SSE Library): " + WHY["CC0"] + ".", "- **Yellowstone Sound Library**, U.S. National Park Service. Its page says: \"The files available here were recorded in the park and are in the public domain. They may be downloaded and used without limitation; however, please credit the 'National Park Service'\".", "- **National Park Service, Natural Sounds gallery**. Author NPS. https://www.nps.gov/aboutus/disclaimer.htm says NPS material \"unless otherwise indicated, is generally considered in the public domain\".", "", "Credit asked for, not required: **National Park Service** (Yellowstone and Natural Sounds recordings).", "",
     "| Name in the script | Title | By | Licence | Page | File | Seconds used | Used for |", "|---|---|---|---|---|---|---|---|"]
for k in sorted(U): s = S[k]; a, b = U[k]; o.append(f"| `{k}` | {s['title']} | {s['who']} | {s['lic']} | {s['page']} | {s['url']} | {a:.0f} to {b:.0f} | {FOR.get(k, '')} |")
(HERE / "SOURCES.md").write_text("\n".join(o) + "\n", encoding="utf-8"); print("SOURCES.md:", len(U), "recordings;", "raw", f"{size(HERE / 'raw'):.0f} MB;", "not used:", " ".join(sorted(f.stem for f in (HERE / "raw").glob("*") if f.stem not in U)))
