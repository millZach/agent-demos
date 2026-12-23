import json,sys
T='''marmalade .083 .083 .105 loose HERO jar, empty; label faces -Y
tea_a .058 .055 .054 float origin at centre; real refraction
tea_b .036 .034 .037 float origin at centre
tea_c .021 .02 .021 float origin at centre
teacup .105 .085 .062 loose blue transfer, handle to +X
saucer .142 .142 .022 loose goes under teacup
crock_large .22 .22 .26 stand two-tone salt glaze
crock_small .14 .14 .15 stand
jar_tall .11 .11 .19 stand cream stoneware, tied cloth
jar_squat .13 .13 .11 stand brown glaze
jar_ribbed .1 .1 .14 stand paper label
preserve_a .09 .09 .15 stand glass, red jam, cloth top
preserve_b .1 .1 .18 stand glass, plums, cloth top
preserve_c .085 .085 .13 stand glass, half used, amber
bottle_green .082 .082 .29 stand wine, corked
bottle_brown .075 .075 .24 stand ale, corked
bottle_clear .07 .07 .21 stand oil, corked
bottle_squat .11 .11 .17 stand aqua, hand blown
bottle_small .05 .05 .1 stand brown
plate_a .25 .25 .026 loose blue landscape, lies flat, face up
plate_b .23 .23 .024 loose feather edge
plate_stand .25 .09 .25 stand plate leaning upright, face to -Y
bowl_blue .16 .16 .075 stand
jug_blue .16 .12 .17 stand
jug_cream .17 .13 .2 stand
jug_brown .17 .14 .21 stand
teapot .24 .15 .16 stand dark glaze, loose lid
pan_copper .34 .17 .11 stand saucepan
mould_copper .15 .15 .1 stand jelly mould
kettle_copper .26 .19 .25 stand
mortar .15 .14 .19 stand pestle inside
tin_tea .11 .11 .17 stand japanned black, worn gilt
tin_green .12 .09 .15 stand painted, worn
tin_round .13 .13 .12 stand bare tinplate
candle_box .3 .1 .13 stand pine, candles
spoons .15 .14 .33 stand spoons in a crock
basket .3 .22 .2 stand willow, handle
eggs .19 .19 .11 stand eggs in a bowl
balance .3 .13 .32 stand small brass balance
mousetrap .12 .055 .045 stand
twine .08 .08 .075 stand ball of string
globe .45 .45 .62 stand terrestrial, table stand
globe_celestial .2 .2 .27 stand
hourglass .09 .09 .19 stand
telescope .5 .05 .05 loose lies along X, three draws
magnifier .1 .24 .015 loose lies flat, handle to -Y
keys .11 .02 .2 hang ring at origin, hangs down
key_gold .013 .004 .042 loose tiny; lies in XZ plane, centre origin
birdcage .3 .3 .46 stand ring on top
snuffbox .08 .055 .025 loose
cards .13 .15 .02 loose pack, spread, face up
card_queen .063 .001 .089 float queen of hearts, upright facing -Y, centre origin
card_king .063 .001 .089 float king of spades
card_knave .063 .001 .089 float knave of hearts
card_seven .063 .001 .089 float seven of diamonds
chess_king .034 .034 .09 loose bone
chess_knight .03 .03 .06 loose bone, stained red
thimble .018 .018 .023 loose silver
compass .062 .062 .018 loose brass, lies flat
medicine_bottle .05 .035 .12 loose stoppered, blank paper tag
spectacles .12 .11 .035 loose steel
quill_inkwell .1 .1 .27 stand
mirror .5 .035 .7 wall origin at hanging point, extends down
letter_a .176 .057 .196 float letter, written side to -Y, curled
letter_b .15 .061 .173 float receipt for marmalade, curled the other way
letter_c .16 .082 .182 float page of accounts, rolled
tart_a .073 .073 .02 float open jam tart, jam side up
tart_b .072 .072 .02 float jam tart with a pastry lattice, jam side up'''
R='''01 .8 .2 .24 crockery: jug, bowls, stacked plates, cup
02 .9 .13 .26 plates standing on edge
03 .75 .2 .22 stoneware jars, one lying down
04 .6 .18 .3 bottles, one lying down
05 .55 .16 .19 tins
06 .85 .22 .26 copper
07 .7 .24 .22 baskets, cloth, eggs
08 .6 .18 .2 mixed: snuffbox, compass, mortar, small bottles
09 .5 .15 .16 preserves in glass
10 1.0 .2 .26 plates, jugs and teapot
11 .4 .16 .2 cups hung and stacked
12 .95 .2 .28 stoneware and bottles, tall
13 .3 .15 .17 three jars and twine
14 .65 .2 .22 bowls nested, spoons, mortar
15 .8 .18 .15 low: tins, candles, mousetrap, boxes
16 .55 .18 .26 curiosities: hourglass, books of keys, medicine, thimble'''
L=[]
for l in T.splitlines():
    n,w,d,h,k,note=(l+' ').split(' ',5); L.append(dict(name='PRP_'+n,w=float(w),d=float(d),h=float(h),tris=0,kind=k,moving=[],note='PLANNED '+note))
for l in R.splitlines():
    n,w,d,h,note=l.split(' ',4); L.append(dict(name='PRP_row_'+n,w=float(w),d=float(d),h=float(h),tris=0,kind='row',moving=[],note='PLANNED '+note))
json.dump(L,open(sys.argv[1],'w'),indent=1); print(len(L))
