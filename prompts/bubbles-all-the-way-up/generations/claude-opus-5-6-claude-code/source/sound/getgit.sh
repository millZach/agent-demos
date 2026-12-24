#!/usr/bin/env bash
# free instrument recordings from GitHub (all CC0): wine glasses (VCSL), solo violin (VSCO 2 CE), double bass played with a bow (dsmolken). bash getgit.sh
cd "$(dirname "$0")/in"; python - <<'P' > lists/get.txt
import json, urllib.parse as u
a=json.load(open("lists/sgossner_VCSL_master.json"))["tree"]; b=json.load(open("lists/sgossner_VSCO-2-CE_master.json"))["tree"]; c=json.load(open("lists/sfzinstruments_dsmolken.double-bass_master.json"))["tree"]
for x in a:
    if "Wine Glasses" in x["path"] and x["path"].endswith(".wav"): print("glass/"+x["path"].split("Wine Glasses/")[1].replace("/","_").replace("#","s"), "https://raw.githubusercontent.com/sgossner/VCSL/master/"+u.quote(x["path"]), sep="\t")
for x in b:
    if "Solo Violin/Arco Vib/" in x["path"]: print("violin/"+x["path"].split("/")[-1], "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/"+u.quote(x["path"]), sep="\t")
for x in c:
    if x["path"].startswith("arco/") and "_ff_" not in x["path"]: print("bass/"+x["path"].split("/")[-1], "https://raw.githubusercontent.com/sfzinstruments/dsmolken.double-bass/master/"+u.quote(x["path"]), sep="\t")
P
tr -d '\r' < lists/get.txt | tr '\t\n' '\0\0' | xargs -0 -n 2 -P 16 bash -c '[ -s "$0" ] || curl -sfL -m 300 -A Mozilla/5.0 -o "$0" "$1" || echo FAIL "$0"'; echo DONE; du -sh glass violin bass
