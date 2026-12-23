"""Every recording used or tried, with where it came from and what its own page says about rights. Fetches them as plain data.
  python -I sound/fetch.py            (all)      ... sound/fetch.py key key   (some)
Columns: key | page | file on that page | author | title | rights as stated on the page | most MB to take (the start of a long file is enough)."""
import json, pathlib, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent; RAW = HERE / "raw"; UA = {"User-Agent": "generic-audio-catalogue/1.0"}
IA, NPS = "https://archive.org/details/", "https://www.nps.gov/nps-audiovideo/legacy/mp3/"
PDM, CC0 = "Public Domain Mark 1.0", "CC0 1.0"; YELL = "public domain, \"may be downloaded and used without limitation\""; GOV = "US National Park Service work, public domain"
YP = "https://www.nps.gov/yell/learn/photosmultimedia/"; SP = "https://www.nps.gov/subjects/sound/"; USC = "USC School of Cinematic Arts sound archive (Craig Smith)"
S = []
def ia(key, item, name, who, title, mb=12, lic=PDM): S.append(dict(key=key, page=IA + item, url=f"https://archive.org/download/{item}/" + urllib.parse.quote(name), who=who, title=title, lic=lic, mb=mb))
def usc(key, item, name, mb=20): ia(key, item, name, USC, f"{item.replace('_', ' ')}: {name.rsplit('/', 1)[-1].rsplit('.', 1)[0]}", mb, CC0)
def nps(key, page, name, who, title, lic=YELL): S.append(dict(key=key, page=page, url=NPS + name, who=who, title=title, lic=lic, mb=20))
# wind and the horns
ia("tube_mountain", "aporee_41780_47631", "VentTubeEolienChacaltaya96kHzSAM140214016.mp3", "Felix Blume", "Wind singing in an old tube on the top of the mountain (Chacaltaya, Bolivia)", 14)
ia("urns_gale", "aporee_42949_48962", "Hangarisinagale.flac", "abyssence", "Clay urns exposed to a gale (Gapa-do, Korea)", 16)
ia("urn_big", "aporee_53832_61544", "Largeupturnedhangari.mp3", "abyssence", "Large upturned clay urn", 8)
ia("resonant_space", "aporee_26500_30591", "windinresonantspace.mp3", "Carlos Santos", "Wind blowing in a resonant space (Olivais, Portugal)", 9)
ia("flagpole_in", "aporee_57711_66064", "insidetheflagpole.flac", "alas23/sala", "Inside the flag pole (Utena, Lithuania)", 12)
ia("tube_omnis", "aporee_39895_45583", "tubeomnis.flac", "alas23/sala", "In a tube (Grybeliai, Lithuania)", 9)
ia("prairie_wind", "aporee_38613_44126", "", "Felix Blume", "Wind blowing in the countryside during spring, Tall Grass Prairie, Oklahoma", 12)
usc("wind_cold", "SSE_Library_WIND", "GENERAL/WIND_Cold Arctic wind_CS_USC.wav")
nps("wind_trees", YP + "sounds-soundscapes.htm", "imr/avElement/yell-040201LowerGeyserBasinWindInTreesBinaural01011.mp3", "NPS / Peter Comley", "Soundscape: strong wind through trees, Lower Geyser Basin (binaural)")
nps("vent_dark", YP + "sounds-hurricanevent.htm", "imr/avElement/yell-050101NorrisGeyserBasinPorcelainBasinOverlookingHurricaneVentBinaural0101.mp3", "NPS / Peter Comley", "Hurricane Vent, Norris Geyser Basin (binaural)")
# breath
ia("bison_breath", "aporee_47808_54326", "europeanbisonbreathing.flac", "alas23/sala", "Breathing of european bison (Pasiliai, Lithuania)", 12)
ia("cave_breath", "aporee_62602_72034", "Poseidoncave.flac", "Lucas Verheij", "Breath in the Poseidon cave (Elation, Greece)", 14)
ia("rock_breath", "aporee_28417_32754", "capsRoyanWeirdrockbreathinglikeadragon.mp3", "Yponomeutaneko", "Rock breathing like an asleep dragon (Royan, France)", 4)
ia("horse_close", "aporee_49937_56951", "57BISantoriniEncounterwithhorsebinaural.mp3", "Piotrek Zyla", "Horse, close encounter (Santorini, binaural)", 5)
ia("cattle_close", "aporee_52845_60377", "ClosetoCattle.mp3", "david.j.pitt", "Very close to Hereford cattle (Bredenbury, UK)", 6)
ia("cows_fence", "aporee_25840_29907", "CowseatinggrassinBourgueil.mp3", "Rory Smith", "Cows eating grass in Bourgueil, breathing on the recorder", 6)
ia("snore_tent", "aporee_41749_47600", "snoring.mp3", "zvukac", "Snoring gently in a tent (Rozana, Poland)", 8)
usc("horse_breath1", "Red_Library_Animals_Horses_1", "R13-05-Horse Breathing.wav"); usc("horse_breath2", "Red_Library_Animals_Horses_1", "R13-33-Horse Breath and Snort.wav")
usc("horse_breath3", "Red_Library_Animals_Horses_4", "R23-49-Horse Breathing.wav"); usc("elephant_snort", "Red_Library_Animals_Misc", "R01-33-Elephant Snort.wav")
# wings
usc("bird_wings", "Red_Library_Animals_Birds", "R21-40b-Bird Wings Flapping.wav"); usc("goose_wings", "SSE_Library_BIRDS", "MISC/BIRDMisc-WINGS_Goose wing flaps indoors; or indoor fight_CS_USC.wav"); usc("bird_light", "SSE_Library_BIRDS", "MISC/BIRDMisc-WINGS_Birds lightly flying and chirping_CS_USC.wav")
# the herd
ia("buffalo_close", "aporee_38584_44097", "", "Felix Blume", "Buffalos in the tall-grass prairie in Oklahoma, growling, grunting, sniffing and eating", 16)
nps("bison_rut", YP + "sounds-bison.htm", "imr/avElement/YELL-BisonRut-JenniferJerrett.mp3", "NPS / Jennifer Jerrett", "Bison (bellow), 2014")
nps("bison_rut2", YP + "sounds-bison.htm", "imr/avElement/yell-YELLMM8K2005914Bison.mp3", "NPS / Shan Burson", "Bison (bellow), 14 Sep 2005")
nps("bison_rut3", YP + "sounds-bison.htm", "imr/avElement/yell-YELLMM8K2005918Bison.mp3", "NPS / Shan Burson", "Bison bellowing and chewing grass, 18 Sep 2005")
nps("bison_eat", YP + "sounds-bisoneating.htm", "imr/avElement/yell-YELLBisonEating150313.mp3", "NPS / Jennifer Jerrett", "Bison eating, 2015")
nps("alligator", SP + "sounds-alligator.htm", "nri/avElement/nri-AlligatorEVER1.mp3", "NPS", "Alligator, Everglades", GOV)
ia("cow_graze", "aporee_28303_32604", "15060216ko.flac", "maja.lidegaard", "Cow eating grass (Mollerup skov, Denmark)", 14)
ia("cattle_hay", "aporee_52786_60305", "HerefordCattleFeeding.mp3", "david.j.pitt", "Hereford cattle eating (Bredenbury, UK)", 7)
ia("tree_bass", "aporee_54310_62128", "1394b1427treecreak2contactmicsedit.mp3", "Peter Cusack", "Creaking tree internal bass vibrations and groans heard with contact mic (Vogelsang, Germany)", 16)
ia("tree_creak", "aporee_54309_62127", "1392ab1246treecreak1DPAatmoscontactmicsmixwdpkrcallsedit.mp3", "Peter Cusack", "Creaking tree 1 internal and external sounds mixed (Vogelsang, Germany)", 8)
ia("tree_winter", "aporee_42775_48770", "wintertree.flac", "alas23/sala", "Creaking winter tree, contact microphone (Utena, Lithuania)", 6)
usc("leather", "Red_Library_Foley_Props_1", "R12-62-Bridle and Leather Foley.wav"); usc("saddle", "Red_Library_Foley_Props_1", "R12-59-Saddle and Tack Foley.wav")
nps("thunder_dry", SP + "sounds-thunder.htm", "nri/avElement/nri-Thunder.mp3", "NPS", "Thunder", GOV); nps("avalanche", SP + "avalanche.htm", "nri/avElement/nri-AvalancheDENA.mp3", "NPS", "Avalanche, Denali", GOV)
# feet, clay, stones, earth
ia("mud_walk", "aporee_55562_63514", "Chzevble.flac", "kaciipetraskova", "Walking in the mud (Usti nad Labem, Czechia)", 29)
ia("mud_walk2", "aporee_15218_17751", "121030009.mp3", "Giovanni Raciti", "Walking into mud (Po river, Italy)", 8)
ia("mud_hydro", "aporee_52921_60473", "hydrophoneinthemud.flac", "alas23/sala", "Hydrophone in the mud (Vyzuonos, Lithuania)", 8)
ia("gravel_damp", "aporee_59302_68062", "0181919StMagnikirchefootstepsdampsandedit.mp3", "Peter Cusack", "Footsteps in the damp sandy gravel (Braunschweig, Germany)", 7)
ia("stones_tide", "aporee_30750_35363", "beachwaverippleedit.mp3", "Peter Cusack", "High tide rippling stones at the base of the red cliff (Nova Scotia)", 7)
nps("mudpots", YP + "sounds-fountainpaintpots.htm", "imr/avElement/yell-FountainPaintPot.mp3", "NPS / Jennifer Jerrett", "Fountain Paint Pot (mud)"); nps("rockfall", SP + "rockfall.htm", "nri/avElement/nri-RockslideYOSE.mp3", "NPS", "Rockslide, Yosemite", GOV)
usc("dirt_fall", "SSE_Library_DIRT_SAND", "MOVEMENT/DIRTMvmt_Falling rock & dirt debris_CS_USC.wav"); usc("dirt_dig", "SSE_Library_DIRT_SAND", "MISC/DIRTMisc_Digging with shovel; poking ground_CS_USC.wav")
usc("climb_dirt", "SSE_Library_FOOTSTEPS", "MISC/FEETMisc_Mountain climbing; much dirt debris & clothing_CS_USC.wav"); usc("trail_dirt", "SSE_Library_FOOTSTEPS", "HUMAN/FEETHmn_Movement and footsteps on dirt trail; debris_CS_USC.wav")
usc("rocks_fall", "SSE_Library_NATURAL_DISASTER", "AVALANCHE/NATDAval_Rocks falling_CS_USC.wav"); usc("landslide", "SSE_Library_NATURAL_DISASTER", "AVALANCHE/NATDAval_Landslide starts and stops_CS_USC.wav")
usc("stone_stone", "SSE_Library_ROCKS", "CRASH & DEBRIS/ROCKCrsh_Heavy stone falling onto stone_CS_USC.wav"); usc("pottery", "SSE_Library_CERAMICS", "CRASH & DEBRIS/CERMCrsh_Pottery fall and breaks; several takes_CS_USC.wav")
usc("dirt_move", "Red_Library_Foley_Props_2", "R19-20-Much Movement in Dirt.wav"); usc("dirt_struggle", "Red_Library_Foley_Props_1", "R09-55-Struggle in Dirt.wav"); usc("drag_ground", "Red_Library_Foley_Props_1", "R10-52-Large Object Dragged on Ground.wav")
usc("sandbags", "Red_Library_Impacts", "R28-56-Sand Bags Dropped onto Wood Floor.wav"); usc("hollow_thump", "Red_Library_Impacts", "R28-55-Thumps on Large Hollow Wooden Surface.wav")
# the runner
usc("elephant_run", "SSE_Library_ANIMALS", "WILD/ANMLWild_Elephant running by in dirt_CS_USC.wav"); usc("gallop_heavy", "Red_Library_Animals_Horses_2", "R13-50-Horse Heavy Gallop.wav")
usc("gallop_muffled", "Red_Library_Animals_Horses_1", "R13-26-Horse Muffled Hooves on Dirt.wav"); usc("gallop_soft", "Red_Library_Animals_Horses_1", "R13-22-Horse Runs on Soft Ground.wav")
usc("gallop_fast", "Red_Library_Animals_Horses_3", "R14-25-Horse Gallops By at Full Speed.wav"); usc("gallop_past", "Red_Library_Animals_Horses_2", "R13-51-Horse Galloping Quickly Past.wav")
usc("gallop_pass2", "Red_Library_Animals_Horses_3", "R14-27-Horse Passes By at Full Speed.wav"); usc("gallop_herd", "Red_Library_Animals_Horses_2", "R13-65-Small Herd of Horses Running.wav")
# plants snapping shut, leaves being stripped, threads, our own ears
usc("nutshells", "Red_Library_Foley_Props_4", "R21-39-Nut Shells Breaking.wav"); usc("twigs", "Red_Library_Foley_Props_5", "R27-14-Break Sticks and Twigs.wav"); usc("leaves_twigs", "Red_Library_Foley_Props_3", "R22-38-Crush Leaves and Twigs.wav")
usc("sticks_bones", "Red_Library_Foley_Props_4", "R27-09-Sticks or Bones Break.wav"); usc("straw", "Red_Library_Foley_Props_2", "R18-06-Straw or Brush Rattles and Crackles.wav"); usc("crunch", "Red_Library_Foley_Props_4", "R04-38-Crackling and Crunching.wav")
ia("corn_stalks", "aporee_14924_17395", "sturmovcikoruza3091211.flac", "Petra Kaps", "Leftovers: playing with a few dried corn stalks (Sturmovci, Slovenia)", 19)
ia("twigs_wet", "aporee_19891_23143", "squelchytwigs2.flac", "chazloving", "Squelchy twigs (Dorset, UK)", 5); ia("leaves_contact", "aporee_12911_15132", "lapaikontaktas.mp3", "alas23/sala", "Dried leaves in wind, contact microphone (Utena, Lithuania)", 7)
ia("leaves_oak", "aporee_26999_31125", "Strongwindindryoakleaves.mp3", "Rory Smith", "Strong wind in dry oak leaves (Ackworth, UK)", 7); ia("flag_castle", "aporee_44864_50982", "CASTLEFLAG.flac", "Carlos Santos", "Castle flag (Marvao, Portugal)", 12)
usc("cloth_shake", "Red_Library_Foley_Props_3", "R26-10-Shaking Heavy Cloth.wav"); usc("cloth_flutter", "Red_Library_Foley_Props_5", "R27-32-Heavy Cloth Fluttering or Torch.wav")
# water
ia("falls_close", "aporee_64815_74846", "Swindalewaterfallcloseup.flac", "Justin Bennett", "Waterfall, two close mics (Swindale, UK)", 14); ia("falls_small", "aporee_58153_66678", "mizaraiwaterfall.flac", "alas23/sala", "Waterfall (Mizarai, Lithuania)", 12)
ia("drips_lava", "aporee_51657_58956", "dripsinsidelavacavetakapunacoast.flac", "eleanor.l.cooper", "Water drips in lava cave (Takapuna, New Zealand)", 24); ia("drips_cave", "aporee_72102_84204", "WindcaveFujikawaguchikodrips.flac", "Mike Blow", "Wind cave drips (Fujikawaguchiko, Japan)", 10)
ia("drips_melt", "aporee_52332_59735", "meltingsnowfromtheroof.flac", "alas23/sala", "Water dripping, melting snow (Kuktiskes, Lithuania)", 9); ia("leopard_drink", "aporee_37078_42482", "LeoparddrinkingatRosiesB.mp3", "Neville Smithers", "Leopard drinking (Balule, South Africa)", 9)
nps("stream", SP + "sounds-stream.htm", "nri/avElement/nri-StreamMUWO.mp3", "NPS", "Stream, Muir Woods", GOV); nps("lake_lap", YP + "sounds-soundscapes.htm", "imr/avElement/yell-YELLLakeSoundscape20160913T01ms.mp3", "NPS & MSU Acoustic Atlas / Jennifer Jerrett", "Soundscape, Yellowstone Lake: water lapping on shore")
# insects
ia("flies", "aporee_14253_16593", "12070802a.flac", "ana.pecar", "Flies in the woods (Ruse, Slovenia)", 9); ia("ants", "aporee_50482_57576", "SkruzdesAntPagaliukoSlavantai2020722.flac", "Marius Paulikas", "Ants marching along a twig, contact microphones (Slavantai, Lithuania)", 6)
nps("grasshopper", SP + "sounds-grasshopper.htm", "nri/avElement/nri-GrasshopperYOSE.mp3", "NPS", "Grasshopper wings, Yosemite", GOV); nps("bee", SP + "sounds-bee.htm", "nri/avElement/nri-BeeYOSE.mp3", "NPS", "Bee, Yosemite", GOV)
nps("crickets", SP + "sounds-crickets.htm", "nri/avElement/nri-Cricket.mp3", "NPS", "Crickets", GOV)
# second helping: more breaths, a close lap of water, insects
usc("horse_tired", "Red_Library_Animals_Horses_2", "R13-45-Exhausted Horse.wav"); usc("horses_heavy", "Red_Library_Animals_Horses_2", "R14-04-Horses Heavy Breathing.wav"); usc("horse_snorts", "Red_Library_Animals_Horses_1", "R12-54-Horse Snorts and Moves Nervously.wav"); usc("horse_run_breath", "Red_Library_Animals_Horses_2", "R13-49-Horse Breathing Hard and Galloping.wav")
ARS = "https://www.ars.usda.gov/southeast-area/gainesville-fl/cmave/insect-behavior-and-biocontrol-research/people/richard-mankin/sound-library/"
usc("animal_drinks", "Red_Library_Water_1", "R01-18-Animal Drinks Dripping Water Close Up.wav"); usc("dog_lap", "Red_Library_Animals_Dogs", "R01-21-Dog Lapping.wav"); usc("water_drip", "GOLD_TAPE_53_54_Water", "G53-16-Water Drip.wav"); usc("swim_drips", "GOLD_TAPE_53_54_Water", "G54-33-Swimming and Drips.wav")
def ars(key, name, title): S.append(dict(key=key, page=ARS, url="https://www.ars.usda.gov/ARSUserFiles/3559/" + name, who="USDA Agricultural Research Service, Richard Mankin's laboratory", title=title, lic="US Department of Agriculture work, public domain", mb=4))
ars("ins_molecricket", "molecricket4-sept02.wav", "Mole cricket in soil, accelerometer"); ars("ins_psyllid", "Groupsyllidcalling2-168-10-01-15.wav", "Diaphorina citri, duetting calls"); ars("ins_fruitfly", "qf241103-seg130s.wav", "Queensland fruit fly calling song"); ars("ins_wasp", "cmargforrmankinjan202004mono.wav", "Cotesia marginiventris calling song"); ars("ins_roach", "roachmoves_m54524.wav", "Cockroach scurrying in a small arena")
def get(s):
    RAW.mkdir(exist_ok=True)
    try:
        if s["url"].endswith("/"):                                                                   # no name given: take the item's own original sound file
            d = json.load(urllib.request.urlopen(urllib.request.Request("https://archive.org/metadata/" + s["page"].rsplit("/", 1)[1], headers=UA), timeout=40)); n = [f["name"] for f in d["files"] if f.get("source") == "original" and f["name"].lower().endswith((".mp3", ".wav", ".flac"))][0]; s["url"] += urllib.parse.quote(n)
        out = RAW / (s["key"] + "." + s["url"].rsplit(".", 1)[1].lower())
        if out.exists() and out.stat().st_size > 5000: return f"have {out.name}"
        cap = int(s["mb"] * 1e6); h = dict(UA, Range=f"bytes=0-{cap - 1}"); t0 = time.time()
        for k in range(3):
            try: b = urllib.request.urlopen(urllib.request.Request(s["url"], headers=h), timeout=60).read(cap); break
            except Exception as e:
                if k == 2: raise
                time.sleep(2 + 3 * k)
        if b[:15].lower().lstrip().startswith((b"<!doctype", b"<html")): return f"PAGE NOT SOUND {s['key']}"
        out.write_bytes(b); return f"got  {out.name} {len(b) / 1e6:.1f} MB {time.time() - t0:.0f}s"
    except Exception as e: return f"FAIL {s['key']} {type(e).__name__} {e}"
if __name__ == "__main__":
    want = set(sys.argv[1:]); L = [s for s in S if not want or s["key"] in want]
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(get, L): print(r) if not r.startswith("have") else None
    t = sum(f.stat().st_size for f in RAW.glob("*")) / 1e6; print(len(L), "asked;", len(list(RAW.glob('*'))), "files,", f"{t:.0f} MB in raw/")
