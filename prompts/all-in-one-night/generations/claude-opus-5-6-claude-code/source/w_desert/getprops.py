import json, urllib.request, os, concurrent.futures as cf
H={"User-Agent":"assets-client"}; W="/root/work/christmas/w_desert/props/"
g=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60).read()
P="brass_goblets ceramic_vase_03 wooden_lantern_01".split() if __import__("sys").argv[1:] else "brass_pot_01 brass_pot_02 brass_vase_01 brass_vase_03 brass_goblets treasure_chest tea_set_01 throw_pillows_01 ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 antique_ceramic_vase_01 brass_diya_lantern vintage_oil_lamp wicker_basket_01 wicker_basket_02 fir_sapling dry_branches_medium_01 namaqualand_boulder_02 namaqualand_boulder_05 namaqualand_stones_01 namaqualand_rocks_01 sand_rocks_small_01 wooden_bowl_01 sungka_board Lantern_01 ceramic_pot brass_pan_01 wooden_lantern_01 dead_quiver_branch_01".split()
def one(p):
    try:
        f=json.loads(g("https://api.polyhaven.com/files/"+p))["gltf"]["1k"]["gltf"]; d=W+p+"/"; os.makedirs(d,exist_ok=True); open(d+p+".gltf","wb").write(g(f["url"]))
        for n,x in f["include"].items():
            assert ".." not in n; os.makedirs(os.path.dirname(d+n),exist_ok=True); open(d+n,"wb").write(g(x["url"]))
        return p+" ok"
    except Exception as e: return p+" FAIL "+str(e)
def tex(p):
    try:
        f=json.loads(g("https://api.polyhaven.com/files/"+p)); r=[]
        for m in ("Diffuse","nor_gl","Displacement","Rough"):
            if m in f: x=f[m]["2k"]["jpg"]; open(W+f"{p}_{m}.jpg","wb").write(g(x["url"])); r.append(m)
        return p+" "+",".join(r)
    except Exception as e: return p+" FAIL "+str(e)
os.makedirs(W,exist_ok=True)
with cf.ThreadPoolExecutor(16) as ex:
    a=ex.map(one,P); b=ex.map(tex,[] if __import__("sys").argv[1:] else ["coast_sand_01"])
    for r in list(a)+list(b): print(r)
