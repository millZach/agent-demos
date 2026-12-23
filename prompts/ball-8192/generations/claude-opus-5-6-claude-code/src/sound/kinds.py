"""Which recording is used for what. H = every separate hit in it, C = one stretch cut out by hand."""
H = lambda f, **k: (f, "hits", k)
C = lambda f, a, d, **k: (f, "cut", dict(a=a, d=d, **k))
KINDS = {
 # --- balls
 "clack": [H("245397", dmax=.16, n=40), H("539854", dmax=.2), H("628997", dmax=.12, n=40, rise=18)],                # hard, solid ball on ball
 "tick": [H("628997", dmax=.09, n=60, lo=300), H("628995", dmax=.08, n=30, lo=700), H("707547", dmax=.07, n=30, lo=700), H("448346", dmax=.09, lo=700), H("661650", dmax=.08, n=8, lo=700)],
 "split": [H("539973", dmax=.2), H("121193", dmax=.12), H("884068", dmax=.14), H("831393", dmax=.12, n=10), H("262635", dmax=.16), H("855118", dmax=.1, n=10), H("855117", dmax=.09, n=25), H("855116", dmax=.09, n=40), H("342546", dmax=.12, n=16), H("608677", dmax=.2), H("665084", dmax=.12, n=8), H("378288", dmax=.1, n=10)],   # nut shells, thin ice, flint: the enamel going
 "bigcrack": [H("177222", dmax=.5), H("418194", dmax=.5), H("417296", dmax=.5), H("488509", dmax=.5), H("866169", dmax=.4), H("262635", dmax=.6), H("ICECrsh_Dropping_large_piece_of_ice_onto_cement", dmax=.8), H("518731", dmax=.5, n=4)],
 "bounce": [H("628995", dmax=.14, n=30), H("628994", dmax=.14, n=20), H("707546", dmax=.12, n=20), H("691590", dmax=.12, n=30), H("273916", dmax=.12), H("273906", dmax=.12), H("273908", dmax=.12), H("426850", dmax=.09, n=20, lo=900)],
 "bed_floor": [C("707546", 0, 16.5), C("691590", 0, 22), C("759543", 0, 4.2)],
 "roll_one": [C("707545", 0.3, 9), C("564052", .2, 14.5), C("661650", .1, 4.7), C("566080", 0, 1.6)],
 "roll_glass": [C("448184", .3, 20), C("759550", .5, 26)],
 "roll_many": [C("629002", 1, 60), C("490913", 1, 58), C("490901", 1, 60), C("691590", 0, 22)],
 "roll_metal": [C("537939", .3, 11), C("342978", .3, 24)],
 # --- machine
 "gate": [H("752070", dmax=.6, n=2), H("801039", dmax=.35, n=8), H("518731", dmax=.35, n=3)],
 "latch": [H("397602", dmax=.18, n=40), H("844544", dmax=.2, n=30), H("879759", dmax=.15, n=24)],
 "comb": [H("215337", dmax=.05, n=90, lo=250), H("435834", dmax=.05, n=60, lo=400)],
 "wheel": [H("85722", dmax=.08, n=22), H("340577", dmax=.2), H("MECHClik_Metal_clicks_several_takes", dmax=.12, n=30)],
 "scrape": [C("METLFric_Sliding_metal_scrapes", 0, 24), C("729589", 0, 22), C("392058", 0, 29)],
 "grind": [C("336001", 0, 14), C("745756", 0, 48)],
 "groan": [C("453333", .1, 3), C("496836", 0, 9.2), C("556714", 0, 5.8), C("481787", 0, 1.6), C("481788", 0, .9)],
 "glasscreak": [C("174754", 0, 18), C("418447", 0, 6.4, lo=60)],
 "hair": [C("610933", 0, 60), C("855116", 0, 18)],
 # --- burst
 "bolt": [H("METLImpt_Metal_hits_against_metal_foley", dmax=.7, n=12), H("METLImpt_Misc_metal_hitting_metal_good_tone_bad", dmax=.8, n=14), H("518731", dmax=.6, n=5), H("431533", dmax=.4, n=6)],
 "glassbig": [H("R28_09_Big_Glass_Breaks", dmax=3, n=5, gap=1.2, floor=-46), H("GLASCrsh_Large_pane_of_glass_breaks_dull_sweetener", dmax=4, n=2, gap=2, floor=-46), H("R28_12_Glass_Windows_Break", dmax=3, n=4, gap=1.2, floor=-46), H("R28_11_Glass_Windows_Break", dmax=3, n=3, gap=1, floor=-46), H("336425", dmax=3.5, n=1, floor=-50), H("233606", dmax=2, n=1, floor=-50), H("566453", dmax=3, n=1, floor=-50), H("861044", dmax=.8, n=1)],
 "shard": [H("883995", dmax=.35, n=50), H("272065", dmax=.4, n=10), H("379015", dmax=.35, n=20), H("566453", dmax=.3, n=18), H("444134", dmax=.4, n=6), H("669726", dmax=.4, n=5), H("GLASCrsh_Small_glass_breaks", dmax=.5, n=20)],
 "glassbed": [C("883995", 0, 11), C("394794", 0, 12), C("757830", 0, 18)],
 "crash": [C("METLCrsh_Heavy_metal_objets_crashing_on_stone_floor", 0, 5.3), C("METLImpt_Metal_objects_hitting_and_fall", 0, 7.2), C("METLCrsh_Small_metal_and_glass_objects_fall_onto_hard", 0, 4)],
 "thump": [H("686712", dmax=1.2, n=3, gap=.5), H("WOODImpt_Gallows_trap_being_sprung_1", dmax=1.5, n=2, gap=.8), H("WOODImpt_Battering_ram_hits_castle_door_big_wooden", dmax=1.2, n=6, gap=.8), H("ROCKCrsh_Heavy_stone_falling_onto_stone", dmax=1.5, n=4, gap=.8)],
 "ping": [H("549895", dmax=1.4), H("549896", dmax=1.4), H("549899", dmax=1.4), H("549900", dmax=1.4), H("209581", dmax=2.4, n=8, gap=.8, floor=-50), H("478038", dmax=2, n=5, gap=.8, floor=-46), H("475428", dmax=.6, n=12), H("193823", dmax=1, n=14, gap=.4), H("855308", dmax=.8, n=5), H("844259", dmax=.6), H("805464", dmax=.8, n=8)],
 # --- landing and room
 "bucket": [H("528494", dmax=3, n=4, gap=.4, floor=-50), H("828112", dmax=4, n=1, floor=-50), H("513797", dmax=1.8, n=3, gap=.2, floor=-50), H("513800", dmax=1.3, n=2, gap=.2, floor=-50)],
 "stool": [C("686712", 0, 6.5)],
 "stoolhit": [H("WOODImpt_Wooden_object_falls_but_does_not_break", dmax=1), H("686712", dmax=.8, n=6, gap=.12)],
 "pipe": [H("426850", dmax=1.2, n=10, gap=.3, floor=-46), H("883787", dmax=1.2, n=12, floor=-46)],
 "pour": [C("271130", 0, 23), C("535286", 0, 23.5), C("588467", 0, 1.5), C("34175", 0, 6), C("503668", 0, 1.6), C("759542", 0, 2.6)],
 "hail": [C("H1", 0, 40), C("H2", 0, 60)],
 "room": [C("540222", 0, 150)],
}
