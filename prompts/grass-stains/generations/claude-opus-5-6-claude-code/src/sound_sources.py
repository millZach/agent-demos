"""Writes the list of every recording that is really in the mix, with its page, author and licence -> sources.md"""
import re, json, os; H = "/work/grass/sound/"; D = json.load(open(H + "meta/ok.json")); here = os.path.dirname(os.path.abspath(__file__))
mix = open(here + "/sound_mix.py", encoding="utf8").read(); import sound_bank as SB, html
MK = {}
for f in os.listdir(H + "meta"):
    if f.startswith("mk_") and f.endswith(".html"):
        t = open(H + "meta/" + f, errors="ignore").read(); ids = list(dict.fromkeys(re.findall(r"sfx/(\d+)/", t))); ti = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", m))).strip() for m in re.findall(r"item-grid-card__title[^>]*>(.*?)</h", t, flags=re.S)]; MK.update({a: (b, f[3:-5]) for a, b in zip(ids, ti)})
use = {}
for k, v in SB.KIND.items():
    if re.search(rf'["\(]{k}["/]', mix):
        for f in v: use.setdefault(f[0], set()).add(k)
for l in mix.splitlines():
    m = re.search(r'(pair|bed|read)\(', l)
    if m:
        for f in re.findall(r'"([fm]\d{3,6})(?:\.wav)?"', l): use.setdefault(f, set()).add("long texture")
F = sorted((k for k in use if k[0] == "f"), key=lambda k: (D[k[1:]][0], int(k[1:]))); M = sorted((k for k in use if k[0] == "m"), key=lambda k: int(k[1:]))
o = ["# Recordings used in Grass Stains", "", "Every sound is a real recording. Nothing is generated. No paid service was used. Freesound recordings came as single files from FSD50K (the research copy of Freesound, Zenodo record 4060432), which keeps each author's licence.", "", "## Credit that must be shown (CC BY 3.0, creativecommons.org/licenses/by/3.0)", ""]
by = [k for k in F if D[k[1:]][0] == "by"]; o += [f'- "{D[k[1:]][1]}" by {D[k[1:]][2]}, freesound.org/s/{k[1:]}, CC BY 3.0' for k in by]
o += ["", "One line for the description: Sound recordings by " + ", ".join(dict.fromkeys(D[k[1:]][2] for k in by)) + " (freesound.org, CC BY 3.0). More recordings from freesound.org (CC0) and Mixkit.", "", f"## All {len(F)} from Freesound", "", "| page | recording | author | licence | used for |", "|---|---|---|---|---|"]
o += [f"| https://freesound.org/s/{k[1:]}/ | {D[k[1:]][1].replace('|', '/')} | {D[k[1:]][2]} | {'CC BY 3.0' if D[k[1:]][0] == 'by' else 'CC0'} | {', '.join(sorted(use[k]))} |" for k in F]
o += ["", f"## All {len(M)} from Mixkit", "", "Mixkit Sound Effects Free License (https://mixkit.co/license/): free in commercial and non-commercial videos, no credit needed. The files must not be passed on by themselves.", "", "| file | recording | found on | used for |", "|---|---|---|---|"] + [f"| {k[1:]} | {MK.get(k[1:], ('?', ''))[0]} | https://mixkit.co/free-sound-effects/{MK.get(k[1:], ('', '?'))[1]}/ | {', '.join(sorted(use[k]))} |" for k in M]
open(H + "sources.md", "w", encoding="utf8").write("\n".join(o) + "\n"); print(len(F), "Freesound,", len(by), "need credit,", len(M), "Mixkit")
