"""The new people of the front rows, in the order in which the library is needed (who stands nearest and largest first).
Every entry: `p` = body and looks for A (heads, hair, hands) and B (form, clothes, shoes, hats); `stance` = recording, for C; `old` = whose old body stands in until the new one works.
stance: ("18_08", 1) = recording and second at which the take starts (t = 0 is 4 s later); ("go", recording, second, walk, start, turn) = waits, turns by so many degrees and sets off; "35_01" = walks (ring).
Head directions: (nod down, turn right) in degrees, added to the recording."""
from people import body, props
from people.cast import frame, BP, CA, CB, CU, GL, HB, L_, PH, R_, SB, U, UC, bite, ear, hold, mug, photo, pocket, pretzel, side, straps, tel, umb

B = body.person
BC = lambda s, col: (lambda p, c: props.briefcase(s, col, seed=p["seed"]))


def down(*ss):
    """arm hangs beside the body, hand at the thigh"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .128, .018, -.222), elbow=(s * .55, -.9, -.6)) for s in ss}


def wide(s, x, y=.030):
    """arm hangs beside a thick coat: the hand further out than down() has it, so that it lies on the cloth and not in it"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * x, y, -.220), elbow=(s * .75, -.9, -.6))}


def hip(s):
    """hand on the hip"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .098, .012, -.128), elbow=(s * 1.0, -.35, .1))}


def bag(s):
    """a bag on a long strap or in the hand, arm nearly straight"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .138, .022, -.225), elbow=(s * .5, -.9, -.5))}


def look(s):
    """phone before the chest, long side towards the thumb, screen to the face"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .055, .163, -.045), rot=frame((-s * .95, .28, .10), (0, .52, -.85), s), elbow=(s * .55, -.35, -1))}


def call(s):
    """phone at the ear, fingers round its front edge"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .088, -.012, .128), rot=frame((0, .93, .35), (s, .1, 0), s), elbow=(s * .55, .35, -1))}


def snap(s):
    """takes a picture with one hand, upright, above eye height"""
    return {("Right" if s > 0 else "Left"): dict(at=(s * .088, .205, .175), rot=frame((-s, .05, 0), (0, 1, .22), s), elbow=(s * .6, .4, -.8))}


def go(s, a, w, t, turn=0):
    return ("go", s, a, w, t, turn)


P = {}
C2 = []
READY = {x for x in __import__("os").environ.get("READY", "all").split(",") if x}      # "all" = everybody                                                           # who is made of the new parts already, all others borrow an old body


def add(id, old, stance, p, hold=None, hands=("relax", "relax"), things=(), head=None, **k):
    P[id] = p
    C2.append(dict(id=id, old=old, stance=stance, p=p, hold=hold, hands=hands, things=list(things), headturn=head, **k))


H_ = dict(black=(.007, .006, .006), dark=(.016, .010, .007), brown=(.030, .017, .010), mid=(.060, .033, .017), chest=(.085, .036, .016), blond=(.34, .22, .105), red=(.20, .058, .018), grey=(.16, .155, .15), white=(.52, .51, .48))

# ---------------------------------------------------------------- the first two through the whole chain
add("n01", "g01", ("18_08", 1), B(H=1.81, sex=0.0, w=.15, age=45, seed=101, head="m01", face="up", gaze=(0, 1, .25), hair="short parting", hairc=H_["brown"], beard=.25, melanin=.22,
    top="overcoat open", under="sweater", bottom="suit", shoes="leather laceup", hat=None, scarf="hanging", hands=("pocket", "relaxed"), arms={"Left": (14, 8, 62), "Right": (7, 8, 15)}), hold(pocket(L_), down(R_)), ("pocket", "relax"), head=(-15, -6), rest=dict(tilt=6, step=(.05, .07)))
add("n02", "s04", ("137_37", 26), B(H=1.68, sex=1.0, w=-.10, age=28, seed=102, head="w01", face="calm", gaze=(0, 1, -.45), hair="long wavy", hairc=H_["mid"], beard=0, melanin=.12,
    top="down jacket", under="sweater", bottom="straight jeans", shoes="sneaker", hat="beanie", scarf=None, hands=("relaxed", "phone"), arms={"Left": (13, 8, 27), "Right": (9, 8, 97)}), hold(look(R_), down(L_)), ("relax", "phone"), [PH(R_)], head=(20, 4), rest=dict(tilt=4, step=(.09, .05), out=24))
# ---------------------------------------------------------------- who stands or waits
add("n03", "s02", ("40_11", 15.5), B(H=1.71, sex=1, w=.1, age=38, seed=103, head="w02", face="talk", gaze=(0, 1, 0), hair="bob", hairc=H_["dark"], melanin=.30, top="wrap coat", under="shirt", bottom="slim jeans", shoes="ankle boot", hat=None, scarf="twice", hands=("strap", "relaxed")),
    hold(hip(R_), bag(L_)), ("relax", "relax"), [HB(L_, (.012, .012, .014))], head=(2, -22))
add("n04", "s08", ("22_13", 1.5), B(H=1.84, sex=0, w=-.2, age=27, seed=104, head="m02", face="smile", gaze=(0, 1, 0), hair="afro", hairc=H_["black"], beard=.2, melanin=.85, top="down jacket", under="hoodie", bottom="slim jeans", shoes="sneaker", hat=None, scarf=None, hands=("pocket", "pocket")),
    hold(pocket(L_), pocket(R_)), ("pocket", "pocket"), head=(4, 20), rest=dict(tilt=5, step=(.07, .02), out=28))
add("n05", "s09", ("137_23", 23), B(H=1.62, sex=1, w=.6, age=57, seed=105, head="w03", face="calm", gaze=(0, 1, 0), hair="grey bob", hairc=H_["grey"], melanin=.45, top="long down coat", under=None, bottom="wide", shoes="walking boot", hat="bobble hat", scarf=None, hands=("strap", "relaxed")),
    hold(bag(L_), wide(R_, .176)), ("relax", "relax"), [SB(L_, (.40, .37, .30))], head=(0, 12), rest=dict(tilt=5, step=(.04, .06)))
add("n06", "s12", ("40_12", 16), B(H=1.74, sex=0, w=.7, age=68, seed=106, head="m03", face="calm", gaze=(0, 1, 0), hair="receding grey", hairc=H_["white"], beard=0, melanin=.15, top="overcoat closed", under="shirt", bottom="wide", shoes="leather laceup", hat="brimmed hat", scarf="hanging", hands=("pocket", "pole")),
    hold(pocket(L_), down(R_)), ("pocket", "grip"), [UC(R_, short=.89)], head=(2, 10), rest=dict(tilt=4, step=(.04, .05)))
add("n07", "s11", ("137_19", 33), B(H=1.70, sex=1, w=-.4, age=19, seed=107, head="w04", face="smile", gaze=(0, 1, 0), hair="braids", hairc=H_["black"], melanin=.70, top="field jacket open", under="hoodie", bottom="straight jeans", shoes="sneaker 2", hat=None, scarf=None, hands=("strap", "relaxed")),
    hold({"Left": straps()["Left"]}, down(R_)), ("grip", "relax"), [BP((.12, .03, .025), size=.9)], head=(2, -8))
add("n08", "s01", ("137_41", 14.5), B(H=1.79, sex=0, w=.4, age=36, seed=108, head="m04", face="up", gaze=(0, 1, .2), hair="buzz", hairc=H_["dark"], beard=.7, melanin=.35, top="parka", under="hoodie", bottom="straight jeans", shoes="walking boot", hat="cap", scarf=None, hands=("relaxed", "photo")),
    hold(snap(R_), down(L_)), ("relax", "phone"), [PH(R_), BP((.04, .045, .05))], head=(-12, 0))
add("n09", "g04", ("137_28", 9.5), B(H=1.73, sex=1, w=.0, age=33, seed=109, head="w05", face="smile", gaze=(0, 1, 0), hair="shoulder length", hairc=H_["blond"], melanin=.10, top="double-breasted coat", under="sweater", bottom="skirt tights", shoes="ankle boot", hat=None, scarf="blanket", hands=("strap", "pole")),
    hold(umb(R_, x=.050, y=.155, z=-.020), bag(L_)), ("relax", "grip"), [U(R_, R=.60, col=(.012, .016, .036)), HB(L_, (.11, .05, .02))], head=(-8, 6))
add("n10", "s10", ("18_08", .6), B(H=1.80, sex=0, w=.1, age=35, seed=110, head="m05", face="smile", gaze=(0, 1, 0), hair="side parting", hairc=H_["chest"], beard=.5, melanin=.15, top="leather jacket", under="sweater", bottom="straight jeans", shoes="ankle boot", hat="beanie 2", scarf=None, hands=("pocket", "pocket")),
    hold(pocket(L_), pocket(R_)), ("pocket", "pocket"), head=(-8, -10), rest=dict(tilt=5, step=(.06, .04)))
add("n11", "g07", ("137_41", 4.5), B(H=1.66, sex=1, w=.1, age=36, seed=111, head="w06", face="talk", gaze=(0, 1, -.2), hair="bun", hairc=H_["brown"], melanin=.25, top="down jacket", under="sweater", bottom="slim jeans", shoes="ankle boot", hat=None, scarf="twice", hands=("relaxed", "relaxed")),
    hold({"Right": dict(at=(.081, .245, -.104), rot=frame((-.15, .96, -.22), (0, .22, .97), 1), elbow=(.75, -.35, -.6))}, down(L_)), ("relax", "relax"), head=(26, 8), lean=9)      # one hand on the shoulder of the child
add("n12", "h03", ("41_10", 30), B(H=1.10, sex=0, w=0, age=6, seed=112, head="k01", face="calm", gaze=(0, 1, .3), hair="short", hairc=H_["mid"], melanin=.2, top="child coat", under=None, bottom="straight jeans", shoes="rubber boot", hat="bobble hat", scarf=None, glove=((.09, .014, .016), "knit"), hands=("relaxed", "relaxed")), hold(down(L_), down(R_)), ("relax", "relax"), head=(-14, 0))
add("n13", "s05", go("40_11", 16, "10_04", 1.2, 75), B(H=1.86, sex=0, w=.2, age=41, seed=113, head="m06", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["black"], beard=0, melanin=.55, top="suit jacket", under="shirt tie", bottom="suit", shoes="leather laceup", hat=None, scarf=None, hands=("pocket", "cup")),
    hold({"Right": dict(mug(R_, z=-.075, y=.15)["Right"], elbow=(.35, -.55, -1))}, pocket(L_)), ("pocket", "grip"), [CU(R_)], head=(2, 24), lean=-6)
add("n14", "g02", go("137_37", 22, "49_01", 1.7, -80), B(H=1.65, sex=1, w=-.3, age=24, seed=114, head="w07", face="calm", gaze=(0, 1, 0), hair="long", hairc=H_["black"], melanin=.30, top="parka", under="hoodie", bottom="leggings", shoes="walking boot", hat="hood up", scarf=None, hands=("strap", "strap")),
    straps(), ("grip", "grip"), [BP((.20, .13, .03), size=.9)], head=(4, 0))
add("n15", "g11", go("18_08", 1, "16_15", 1.0, 60), B(H=1.77, sex=0, w=-.1, age=22, seed=115, head="m07", face="talk", gaze=(0, 1, 0), hair="locs", hairc=H_["black"], beard=.1, melanin=.9, top="quilted vest", under="hoodie", bottom="straight jeans", shoes="sneaker", hat=None, scarf=None, hands=("relaxed", "relaxed")),
    None, ("relax", "relax"), [CB(R_, (.02, .022, .026))], head=(0, -14))
add("n16", "g13", go("40_10", 16, "43_01", 2.6, -70), B(H=1.72, sex=0, w=.8, age=52, seed=116, head="m08", face="calm", gaze=(0, 1, 0), hair="bald", hairc=H_["grey"], beard=.35, melanin=.40, top="down jacket", under="shirt tie", bottom="suit", shoes="leather laceup", hat=None, scarf="twice", hands=("relaxed", "relaxed")),
    hold(down(R_), down(L_)), ("relax", "relax"), [], head=(0, 14), straight=(3, 4))
add("n17", "g12", go("22_13", 1.5, "07_04", 2.4, 80), B(H=1.58, sex=1, w=.3, age=74, seed=117, head="w08", face="calm", gaze=(0, 1, 0), hair="grey bun", hairc=H_["white"], melanin=.12, top="wool coat closed", under=None, bottom="wide", shoes="walking boot", hat="beanie 3", scarf="twice", hands=("pole", "strap")),
    hold(umb(L_, x=.075, y=.14, z=-.01), bag(R_)), ("grip", "relax"), [U(L_, col=(.075, .008, .014), up=.58), HB(R_, (.10, .06, .035))], head=(0, 0), lean=9)
add("n18", "g03", ("111_28", 8), B(H=1.88, sex=0, w=1.1, age=48, seed=118, head="m09", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["brown"], beard=.8, melanin=.18, top="denim jacket open", under="hoodie", bottom="straight jeans", shoes="walking boot", hat="beanie", scarf=None, hands=("relaxed", "strap")),
    hold(down(L_), bag(R_)), ("relax", "relax"), [SB(R_, (.45, .42, .36))], head=(-4, 6))
add("n19", "s09", ("111_28", 14), B(H=1.69, sex=1, w=.2, age=30, seed=119, head="w02", face="calm", gaze=(0, 1, -.2), hair="shoulder length", hairc=H_["red"], melanin=.08, freckles=1, top="yellow raincoat", under=None, bottom="slim jeans", shoes="rubber boot", hat="hood up", scarf=None, hands=("relaxed", "bite")),
    hold(bite(R_), down(L_)), ("relax", "grip"), [lambda p, c: pretzel(p, R_, side(c, R_))], head=(4, 0), lean=4)
add("n20", "s06", ("40_10", 35.5), B(H=1.76, sex=0, w=.3, age=31, seed=120, head="m10", face="talk", gaze=(0, 1, 0), hair="short", hairc=H_["black"], beard=.4, melanin=.28, top="quilted vest", under="sweater", bottom="slim jeans", shoes="sneaker 2", hat="cap", scarf=None, hands=("relaxed", "phone")),
    hold({"Right": dict(at=(.118, .068, .148), rot=frame((0, .93, .35), (1, .1, 0), 1), elbow=(.55, .35, -1))}, down(L_)), ("relax", "phone"), [PH(R_)], head=(4, -10))
# ---------------------------------------------------------------- who walks
add("n31", "w04", "35_01", B(H=1.70, sex=1, w=0, age=42, seed=131, head="w03", face="calm", gaze=(0, 1, 0), hair="bob", hairc=H_["dark"], melanin=.2, top="overcoat open", under="sweater", bottom="straight jeans", shoes="ankle boot", hat=None, scarf="hanging", hands=("relaxed", "strap")), None, ("relax", "relax"), [HB(R_, (.02, .02, .022))])
add("n32", "w03", "16_15", B(H=1.82, sex=0, w=0, age=25, seed=132, head="m04", face="calm", gaze=(0, 1, 0), hair="buzz", hairc=H_["black"], beard=.3, melanin=.6, top="down jacket", under="hoodie", bottom="slim jeans", shoes="sneaker", hat="beanie 2", scarf=None, hands=("pocket", "pocket")), pocket(L_, R_), ("pocket", "pocket"))
add("n33", "w05", "10_04", B(H=1.79, sex=0, w=.3, age=55, seed=133, head="m08", face="calm", gaze=(0, 1, 0), hair="receding grey", hairc=H_["grey"], beard=0, melanin=.25, top="overcoat closed", under="shirt", bottom="suit", shoes="leather laceup", hat=None, scarf="twice", hands=("strap", "relaxed")), None, ("relax", "relax"), [BC(L_, (.022, .020, .020))])
add("n34", "w08", "39_01", B(H=1.67, sex=1, w=-.4, age=23, seed=134, head="w07", face="smile", gaze=(0, 1, 0), hair="long wavy", hairc=H_["black"], melanin=.35, top="wrap coat", under="sweater", bottom="leggings", shoes="sneaker 2", hat=None, scarf="blanket", hands=("relaxed", "relaxed")), None, ("relax", "relax"), [CB(L_, (.10, .05, .02))])
add("n35", "w02", "91_22", B(H=1.73, sex=1, w=.1, age=31, seed=135, head="w05", face="calm", gaze=(0, 1, 0), hair="bun", hairc=H_["mid"], melanin=.12, top="parka", under="sweater", bottom="straight jeans", shoes="walking boot", hat=None, scarf="twice", hands=("pocket", "pole")), hold(umb(R_, x=.075, y=.15, z=.0), pocket(L_)), ("pocket", "grip"), [U(R_, col=(.085, .088, .095), up=.64)])
add("n36", "w07", "08_04", B(H=1.75, sex=0, w=.9, age=60, seed=136, head="m03", face="calm", gaze=(0, 1, 0), hair="bald", hairc=H_["grey"], beard=.5, melanin=.3, top="field jacket open", under="sweater", bottom="straight jeans", shoes="walking boot", hat="cap", scarf=None, hands=("relaxed", "strap")), None, ("relax", "relax"), [SB(R_, (.40, .37, .30))])
add("n37", "w20", "111_34", B(H=1.78, sex=1, w=-.2, age=29, seed=137, head="w04", face="calm", gaze=(0, 1, 0), hair="afro", hairc=H_["black"], melanin=.8, top="leather jacket", under="sweater", bottom="wide", shoes="ankle boot", hat=None, scarf="blanket", hands=("relaxed", "relaxed")), None, ("relax", "relax"), [BP((.02, .02, .022), size=.85)])
add("n38", "w30", "70_10", B(H=1.81, sex=0, w=0, age=38, seed=138, head="m05", face="calm", gaze=(0, 1, 0), hair="side parting", hairc=H_["mid"], beard=.2, melanin=.12, top="down jacket", under="shirt tie", bottom="suit", shoes="leather laceup", hat=None, scarf="hanging", hands=("relaxed", "relaxed")), None, ("relax", "relax"), [CB(R_, (.02, .02, .024))])

# ---------------------------------------------------------------- more for the near kerb and the plaza, so that no old body stays in front
add("n21", "g01", go("113_21", 3, "104_35", 1.9), B(H=1.80, sex=0, w=.1, age=34, seed=121, head="m05", face="calm", gaze=(0, 1, .1), hair="side parting", hairc=H_["dark"], beard=.3, melanin=.20, top="overcoat open", under="sweater", bottom="straight jeans", shoes="ankle boot", hat=None, scarf=None, hands=("pocket", "relaxed")), hold(pocket(L_), down(R_)), ("pocket", "relax"), head=(-4, -12))
add("n22", "g02", go("77_02", 2, "35_01", 1.3), B(H=1.70, sex=1, w=-.1, age=29, seed=122, head="w05", face="calm", gaze=(0, 1, 0), hair="long fine", hairc=H_["blond"], melanin=.10, top="down jacket", under="sweater", bottom="slim jeans", shoes="ankle boot", hat=None, scarf=None, hands=("relaxed", "relaxed")), hold(down(L_), down(R_)), ("relax", "relax"), [CB(R_, (.05, .025, .012))], head=(0, 14))
add("n23", "g03", go("111_28", 4, "81_03", 2.2), B(H=1.83, sex=0, w=.9, age=50, seed=123, head="m09", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["grey"], beard=.6, melanin=.17, top="down jacket", under="sweater", bottom="straight jeans", shoes="walking boot", hat="beanie", scarf=None, hands=("pocket", "pocket")), pocket(L_, R_), ("pocket", "pocket"), head=(2, -8))
add("n24", "g14", go("113_21", 1, "16_31", 1.6), B(H=1.67, sex=1, w=.3, age=44, seed=124, head="w02", face="calm", gaze=(0, 1, 0), hair="bob", hairc=H_["chest"], melanin=.28, top="overcoat open", under="sweater", bottom="suit", shoes="ankle boot", hat=None, scarf="hanging", hands=("strap", "relaxed")), hold(bag(L_), down(R_)), ("relax", "relax"), [lambda p, c: props.briefcase(L_, (.05, .012, .012), size=(.29, .115, .20), seed=p["seed"])], head=(2, 8))
add("n25", "g05", go("18_08", 5, "27_01", 2.8), B(H=1.73, sex=0, w=.4, age=66, seed=125, head="m03", face="calm", gaze=(0, 1, 0), hair="receding grey", hairc=H_["white"], beard=.2, melanin=.16, top="overcoat open", under="sweater", bottom="wide", shoes="leather laceup", hat=None, scarf="hanging", hands=("pocket", "pocket")), pocket(L_, R_), ("pocket", "pocket"), head=(-7, 10), lean=3)
add("n26", "g11", go("77_02", 4, "49_01", 1.0), B(H=1.64, sex=1, w=-.3, age=26, seed=126, head="w07", face="calm", gaze=(0, 1, 0), hair="shoulder length", hairc=H_["black"], melanin=.33, top="down jacket", under="sweater", bottom="straight jeans", shoes="sneaker", hat=None, scarf=None, hands=("strap", "strap")), straps(), ("grip", "grip"), [BP((.012, .05, .055), size=.9)], head=(4, 0))
add("n27", "s05", ("22_13", 5), B(H=1.78, sex=0, w=-.3, age=21, seed=127, head="m07", face="smile", gaze=(0, 1, 0), hair="locs", hairc=H_["black"], melanin=.88, top="down jacket", under="sweater", bottom="slim jeans", shoes="sneaker 2", hat=None, scarf=None, hands=("pocket", "relaxed")), hold(pocket(L_), down(R_)), ("pocket", "relax"), head=(0, -18))
add("n28", "s04", ("41_11", 14), B(H=1.66, sex=1, w=.0, age=35, seed=128, head="w06", face="talk", gaze=(0, 1, 0), hair="bun", hairc=H_["black"], melanin=.26, top="overcoat open", under="sweater", bottom="slim jeans", shoes="ankle boot", hat=None, scarf=None, hands=("relaxed", "relaxed")), hold(bag(L_), down(R_)), ("relax", "relax"), [CB(L_, (.10, .05, .02))], head=(2, 16))
add("n29", "g13", ("137_41", 13.8), B(H=1.82, sex=0, w=.2, age=30, seed=129, head="m10", face="calm", gaze=(0, 1, .2), hair="short", hairc=H_["black"], beard=.2, melanin=.28, top="overcoat open", under="sweater", bottom="suit", shoes="leather laceup", hat=None, scarf=None, hands=("pocket", "pocket")), pocket(L_, R_), ("pocket", "pocket"), head=(-12, 6))
add("n30", "g07", ("22_13", 5), B(H=1.75, sex=0, w=1.0, age=55, seed=130, head="m08", face="calm", gaze=(0, 1, 0), hair="bald", hairc=H_["grey"], beard=.7, melanin=.38, top="down jacket", under="sweater", bottom="straight jeans", shoes="walking boot", hat="beanie", scarf=None, hands=("relaxed", "relaxed")), hold(down(L_), down(R_)), ("relax", "relax"), head=(-4, -10))

# ---------------------------------------------------------------- at the wheel (people/cars.py; the legs are not drawn): both hands on the rim, a quarter to three
WH = {n: dict(at=(q * .094, .297, .049), rot=frame((-q * .2, 1, .45), (q * .6, 0, .8), q), elbow=(q * .7, -.2, -1)) for n, q in (("Left", -1), ("Right", 1))}
add("n40", "s05", ("137_41", 7), B(H=1.76, sex=0, w=.4, age=52, seed=140, head="m06", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["grey"], beard=.6, melanin=.38, top="leather jacket", under="sweater", bottom="straight jeans", shoes="sneaker", hat="cap", scarf=None, hands=("pole", "pole")), WH, ("grip", "grip"), head=(6, 0), lean=5)

# ---------------------------------------------------------------- what they wear in the first complete version: only garments that are finished (22:30: open overcoat, down jacket); `want` = what they get later
STONE, CREAM_, INK_, NAVY_, COAL_ = (.20, .195, .185), (.42, .38, .30), (.010, .010, .012), (.010, .016, .036), (.022, .022, .024)
DEN, DARKD, BLKD_ = (.055, .085, .150), (.020, .030, .060), (.014, .014, .017)
O, D = "overcoat open", "down jacket"
WEAR = dict(                                                            # top, colour, sweater, trousers, their colour, scarf
    n01=(O, (.026, .028, .036), (.085, .030, .028), None, (.034, .034, .040), (.30, .27, .225)), n02=(D, (.165, .034, .026), CREAM_, None, DEN, None),
    n03=(O, (.30, .018, .015), CREAM_, "slim jeans", BLKD_, None), n04=(D, (.42, .215, .022), STONE, None, BLKD_, None), n05=(O, (.095, .096, .102), (.05, .02, .03), "wide", COAL_, (.25, .22, .18)),
    n06=(O, (.046, .026, .014), (.12, .12, .115), "suit", (.045, .042, .040), (.030, .045, .032)), n07=(D, (.050, .056, .028), STONE, None, DEN, None), n08=(D, (.012, .020, .046), STONE, None, DARKD, None),
    n09=(O, (.24, .130, .052), INK_, "slim jeans", BLKD_, (.42, .38, .31)), n10=(O, COAL_, (.020, .036, .075), None, DARKD, None), n11=(D, (.012, .052, .060), CREAM_, None, BLKD_, None),
    n12=("child coat", (.44, .25, .020), STONE, None, DARKD, None), n13=(O, (.012, .018, .040), (.14, .14, .145), None, (.026, .028, .036), None), n14=(D, INK_, STONE, "slim jeans", BLKD_, None), n15=(D, (.105, .030, .014), STONE, None, DEN, None),
    n16=(D, (.062, .064, .070), INK_, None, COAL_, None), n17=(O, (.050, .014, .032), STONE, "wide", COAL_, None), n18=(D, (.042, .026, .015), STONE, None, (.034, .034, .037), None), n19=(D, (.38, .35, .29), INK_, None, DARKD, None),
    n20=(D, (.055, .070, .095), STONE, None, BLKD_, None), n21=(O, (.034, .036, .030), INK_, None, DARKD, None), n22=(D, (.095, .088, .080), CREAM_, None, BLKD_, None), n23=(D, (.014, .015, .018), STONE, None, DEN, None),
    n24=(O, (.105, .078, .050), CREAM_, None, COAL_, (.02, .025, .05)), n25=(O, (.030, .031, .034), (.10, .05, .025), None, (.055, .052, .048), (.030, .042, .070)), n26=(D, (.060, .072, .066), STONE, None, DEN, None),
    n27=(D, (.016, .050, .120), STONE, None, BLKD_, None), n28=(O, (.018, .040, .036), CREAM_, None, BLKD_, None), n29=(O, (.055, .057, .064), COAL_, None, INK_, None), n30=(D, (.030, .034, .024), STONE, None, DARKD, None),
    n31=(O, (.014, .014, .016), (.30, .27, .22), None, DARKD, (.12, .125, .13)), n32=(D, (.018, .018, .021), STONE, None, BLKD_, None), n33=(O, (.050, .046, .042), COAL_, None, (.040, .038, .036), None),
    n34=(O, STONE, INK_, "slim jeans", BLKD_, None), n35=(D, (.110, .090, .055), STONE, "slim jeans", DARKD, None), n36=(D, (.022, .034, .058), STONE, None, DEN, None), n37=(D, (.080, .010, .017), STONE, "wide", COAL_, None), n38=(D, (.036, .040, .048), STONE, None, COAL_, None), n40=(D, (.046, .028, .017), STONE, None, DARKD, None))
# 22:45: the jackets of wallc are finished: who gets which, its colour (name in jackets.COLOURS or three numbers), hoodie or sweater under it, its colour
JACKET = dict(n05=("long down coat", (.060, .018, .040), None, None), n07=("field jacket open", (.066, .068, .036), "hoodie", (.30, .27, .22)), n08=("parka", (.016, .024, .050), None, None),
    n10=("leather jacket", (.014, .012, .011), None, None), n14=("parka", (.020, .034, .027), None, None), n15=("quilted vest", (.150, .040, .018), "hoodie", (.075, .078, .085)), n18=("denim jacket open", (.085, .058, .034), "sweater", (.13, .13, .135)),
    n19=("yellow raincoat", (.62, .39, .020), None, None), n20=("quilted vest", (.018, .024, .044), "sweater", (.20, .16, .11)), n35=("parka", (.115, .098, .060), None, None), n36=("field jacket open", (.150, .118, .078), "sweater", (.045, .05, .06)),
    n37=("leather jacket", (.050, .016, .014), None, None), n40=("leather jacket", (.046, .028, .017), None, None))
COAT = dict(n03="wrap coat", n06="overcoat closed", n09="double-breasted coat", n17="wool coat closed", n33="overcoat closed", n34="wrap coat")      # 23:05: the coats of signs are finished too
SHOEC = {"leather laceup": (.018, .012, .009), "sneaker": (.32, .31, .29), "sneaker 2": (.06, .062, .07), "ankle boot": (.016, .013, .012), "walking boot": (.085, .045, .020), "rubber boot": (.012, .035, .030)}
for i_, (top_, tc, uc, bot_, bc, sc_) in WEAR.items():
    q_ = P[i_]
    q_["want"] = dict(top=q_["top"], under=q_.get("under"), bottom=q_["bottom"], scarf=q_.get("scarf"))
    q_["top"], q_["under"] = top_, "sweater"
    if bot_:
        q_["bottom"] = bot_
    q_["scarf"] = "hanging" if sc_ else None
    if i_ in COAT:
        q_["top"] = COAT[i_]
        if sc_ and q_["want"]["scarf"] in ("twice", "blanket"):
            q_["scarf"] = q_["want"]["scarf"]
    q_["cols"] = dict(top=tc, under=uc, bottom=bc, scarf=sc_, shoes=SHOEC.get(q_["shoes"]))
    if i_ in JACKET:
        j_ = JACKET[i_]
        q_["top"], q_["under"] = j_[0], j_[2] or "sweater"
        q_["cols"]["top"], q_["cols"]["under"] = j_[1], j_[3] or uc
    if q_["top"] != O:
        q_["colour"], q_["colour2"] = tuple(q_["cols"]["top"]), tuple(q_["cols"]["under"] or STONE)
del i_, q_

# ---------------------------------------------------------------- 40 more, so that nobody taller than 80 points is met twice: other heads, hair, hats, bodies, steps; every line one person
KEY = dict(
    pp=(lambda: pocket(L_, R_), ("pocket", "pocket"), ("pocket", "pocket")), pl=(lambda: hold(pocket(L_), down(R_)), ("pocket", "relax"), ("pocket", "relaxed")), pr=(lambda: hold(pocket(R_), down(L_)), ("relax", "pocket"), ("relaxed", "pocket")), prd=(lambda: hold({"Right": dict(at=(.086, .012, -.200), elbow=(.55, -.9, -.8))}, wide(L_, .150)), ("relax", "pocket"), ("relaxed", "pocket")),
    dd=(lambda: hold(down(L_), down(R_)), ("relax", "relax"), ("relaxed", "relaxed")), lookr=(lambda: hold(look(R_), down(L_)), ("relax", "phone"), ("relaxed", "phone")), lookl=(lambda: hold(look(L_), pocket(R_)), ("phone", "pocket"), ("phone", "pocket")),
    bagl=(lambda: hold(bag(L_), pocket(R_)), ("relax", "pocket"), ("relaxed", "pocket")), bagr=(lambda: hold(bag(R_), down(L_)), ("relax", "relax"), ("relaxed", "relaxed")), casel=(lambda: hold(bag(L_), down(R_)), ("relax", "relax"), ("strap", "relaxed")), caser=(lambda: hold(bag(R_), down(L_)), ("relax", "relax"), ("relaxed", "strap")),
    umbr=(lambda: hold(umb(R_, x=.070, y=.15, z=.0), down(L_)), ("relax", "grip"), ("relaxed", "pole")), umbl=(lambda: hold(umb(L_, x=.070, y=.15, z=.0), pocket(R_)), ("grip", "pocket"), ("pole", "pocket")), mugr=(lambda: hold(mug(R_, z=-.075, y=.15), pocket(L_)), ("pocket", "grip"), ("pocket", "cup")), mugd=(lambda: hold(mug(R_, z=-.075, y=.15), down(L_)), ("relax", "grip"), ("relaxed", "cup")),
    mugl=(lambda: hold(mug(L_, z=-.080, y=.15), down(R_)), ("grip", "relax"), ("cup", "relaxed")), hipr=(lambda: hold(hip(R_), down(L_)), ("relax", "relax"), ("relaxed", "relaxed")), strap=(lambda: straps(), ("grip", "grip"), ("strap", "strap")),
    free=(lambda: None, ("relax", "relax"), ("relaxed", "relaxed")), freel=(lambda: None, ("relax", "relax"), ("strap", "relaxed")), freer=(lambda: None, ("relax", "relax"), ("relaxed", "strap")))
MORE = {}


def more(i, sex, H, w, age, head, hair, hc, mel, hat, top, tc, und, uc, bot, bc, scarf, shoes, stance, key, things=(), turn=None, beard=0, rest=None, **k):
    h, old, new = KEY[key]
    p = B(H=H, sex=float(sex), w=w, age=age, seed=100 + int(i[1:]), head=head, face="calm", gaze=(0, 1, 0), hair=hair, hairc=H_[hc] if hc else H_["dark"], beard=beard, melanin=mel, top=top, under=und or "sweater", bottom=bot, shoes=shoes, hat=hat, scarf=scarf[0] if scarf else None, hands=new, **k)
    p["cols"] = dict(top=tc, under=uc, bottom=bc, scarf=scarf[1] if scarf else None, shoes=None)
    p["want"] = {}
    if top not in ("overcoat open", "overcoat closed", "wool coat closed", "wrap coat", "double-breasted coat", "suit jacket"):
        p["colour"], p["colour2"] = tuple(tc), tuple(uc)
    MORE[i] = p
    add(i, "s05" if not sex else "s04", stance, p, h(), old, list(things), head=turn, rest=rest)


_c, _n, _k = "overcoat open", "overcoat closed", "wool coat closed"
_s, _st, _g = (.20, .195, .185), (.42, .38, .30), (.10, .102, .108)
_bk, _dk, _dn, _lt, _ch, _tn = (.014, .014, .017), (.020, .030, .060), (.055, .085, .150), (.12, .165, .235), (.030, .030, .034), (.13, .10, .07)
# standing
more("n41", 0, 1.78, .3, 62, "m01", "receding grey", "white", .18, "brimmed hat", _n, (.075, .062, .046), None, _g, "suit", _ch, None, "leather laceup", ("40_12", 43.5), "pp", turn=(-4, 14), beard=.5)
more("n42", 1, 1.72, -.3, 24, "w01", "afro", "black", .72, None, "down jacket", (.28, .275, .26), None, _s, "slim jeans", _bk, None, "ankle boot", ("41_10", 20), "lookr", [PH(R_)], turn=(16, 6))
more("n43", 0, 1.90, .1, 29, "m02", "locs", "black", .80, None, "overcoat open", (.13, .095, .055), None, _bk, "slim jeans", _bk, None, "walking boot", ("40_12", 20), "pl", turn=(0, -24), beard=.4)
more("n44", 1, 1.60, .5, 48, "w04", "bob", "dark", .34, "beanie 2", "wool coat closed", (.020, .042, .060), None, _s, "straight jeans", _dk, None, "ankle boot", ("137_41", 8), "bagl", [HB(L_, (.07, .035, .018))], turn=(0, 22))
more("n45", 0, 1.70, .7, 44, "m06", "buzz", "black", .48, "cap", "field jacket open", (.040, .044, .050), "hoodie", (.22, .05, .035), "straight jeans", _dn, None, "sneaker", ("41_10", 0), "hipr", turn=(2, -16), beard=.7, hatc=(.030, .034, .048))
more("n46", 1, 1.76, .1, 53, "w02", "grey bun", "grey", .14, None, "double-breasted coat", (.018, .020, .030), None, _st, "suit", _ch, None, "leather laceup", ("22_13", 0), "bagr", [HB(R_, (.012, .012, .014))], turn=(-6, -10))
more("n47", 0, 1.75, -.4, 20, "m07", "afro", "black", .62, None, "denim jacket open", (.030, .036, .052), "hoodie", (.30, .29, .27), "slim jeans", _lt, None, "sneaker 2", ("40_12", 22.5), "lookl", [PH(L_), BP((.05, .02, .018), size=.9)], turn=(18, -4))
more("n48", 1, 1.63, .9, 61, "w08", "grey bob", "white", .24, "bobble hat", "parka", (.045, .022, .040), None, _s, "wide", _ch, None, "walking boot", ("22_13", 3), "bagr", [SB(R_, (.36, .33, .27))], turn=(4, 12))
more("n49", 0, 1.84, .4, 38, "m10", "side parting", "brown", .16, None, "leather jacket", (.040, .022, .012), None, _g, "straight jeans", _dk, None, "ankle boot", ("40_12", 50), "mugl", [CU(L_)], turn=(2, 12), beard=.6)
more("n50", 1, 1.69, -.2, 31, "w06", "shoulder length", "mid", .20, "beanie", "overcoat closed", (.23, .20, .155), None, _bk, "slim jeans", _bk, ("twice", (.060, .064, .072)), "ankle boot", ("41_11", 1), "pp", turn=(0, -10))
more("n51", 0, 1.73, 1.2, 57, "m09", "bald", "grey", .30, None, "quilted vest", (.050, .054, .032), "sweater", (.07, .02, .02), "straight jeans", _dn, None, "walking boot", ("40_12", 58), "dd", turn=(0, 10), beard=.8)
more("n52", 1, 1.66, .0, 27, "w03", "bun", "black", .85, None, "long down coat", (.018, .028, .024), None, _s, "slim jeans", _bk, None, "sneaker", ("111_28", 11), "pl", turn=(2, -20))
more("n53", 0, 1.82, -.1, 34, "m08", "short", "chest", .12, "beanie 3", "overcoat open", (.040, .043, .034), None, _s, "straight jeans", _dk, None, "ankle boot", ("111_28", 3.5), "caser", [BC(R_, (.060, .032, .016))], turn=(0, 16), beard=.9, hatc=(.105, .040, .020))
more("n54", 1, 1.74, .2, 40, "w05", "bun", "black", .52, None, "wrap coat", (.105, .040, .026), None, _bk, "leggings", _bk, None, "leather laceup", ("40_12", 13), "umbl", [U(L_, col=(.050, .060, .055), up=.62)], turn=(-4, 10))
more("n55", 0, 1.68, .2, 25, "m05", "buzz", "black", .40, None, "down jacket", (.016, .070, .060), None, _s, "straight jeans", _ch, None, "sneaker", ("41_10", 14.5), "pr", turn=(-14, 0), beard=.2)
more("n56", 1, 1.58, .1, 34, "w07", "long", "black", .30, "beanie 2", "field jacket open", (.17, .15, .10), "sweater", _bk, "straight jeans", _bk, None, "walking boot", ("137_41", 28), "strap", [BP((.03, .03, .034), size=.85)], turn=(0, -8))
more("n57", 0, 1.77, .5, 47, "m03", "short", "grey", .22, "cap", "parka", (.030, .032, .036), None, _s, "straight jeans", _dk, None, "walking boot", ("40_12", 41.5), "mugd", [CU(R_)], turn=(4, 22), beard=.4)
more("n58", 1, 1.71, .4, 45, "w02", "long wavy", "chest", .18, None, "leather jacket", (.014, .013, .013), None, _st, "slim jeans", _dn, ("twice", (.15, .10, .05)), "ankle boot", ("18_08", 2.5), "bagl", [CB(L_, (.03, .03, .033))], turn=(-6, 20))
more("n59", 0, 1.86, .0, 71, "m01", "bald", "white", .10, None, "wool coat closed", (.034, .036, .046), None, _s, "suit", (.050, .048, .046), ("hanging", (.10, .10, .105)), "leather laceup", ("40_12", 25.5), "prd", turn=(3, 0))
more("n60", 1, 1.67, .3, 22, "w04", "bun", "red", .07, None, "yellow raincoat", (.030, .070, .110), None, _s, "straight jeans", _dn, None, "rubber boot", ("77_02", 0), "lookr", [PH(R_)], turn=(20, 0), freckles=1)
# walking
more("n71", 1, 1.69, .1, 36, "w01", "bun", "brown", .15, None, "overcoat closed", (.060, .015, .018), None, _s, "suit", _ch, None, "ankle boot", "05_01", "freel", [HB(L_, (.02, .018, .018))])
more("n72", 0, 1.84, .2, 33, "m02", "short", "black", .75, None, "overcoat open", (.095, .098, .105), None, _bk, "slim jeans", _bk, ("hanging", (.02, .03, .05)), "leather laceup", "16_31", "freer", [BC(R_, (.02, .014, .012))], beard=.6)
more("n73", 1, 1.62, .6, 55, "w06", "grey bun", "grey", .28, "beanie 3", "down jacket", (.080, .030, .050), None, _s, "wide", _ch, None, "walking boot", "81_03", "freel", [SB(L_, (.32, .30, .26))])
more("n74", 0, 1.76, -.2, 23, "m04", "locs", "black", .82, None, "down jacket", (.14, .135, .125), None, _s, "slim jeans", _lt, None, "sneaker", "07_04", "pp", [BP((.09, .03, .02), size=.9)])
more("n75", 1, 1.78, -.1, 41, "w03", "shoulder length", "blond", .10, None, "wrap coat", (.040, .046, .036), None, _st, "leggings", _bk, ("blanket", (.24, .22, .18)), "ankle boot", "12_01", "free", [CB(R_, (.02, .02, .022))])
more("n76", 0, 1.79, .8, 51, "m06", "receding grey", "grey", .26, None, "suit jacket", (.024, .028, .044), "shirt tie", _s, "suit", (.024, .028, .044), None, "leather laceup", "45_01", "freel", [BC(L_, (.016, .014, .014))])
more("n77", 1, 1.65, -.3, 21, "w08", "long", "dark", .33, "beanie", "leather jacket", (.030, .012, .012), None, _bk, "straight jeans", _lt, None, "sneaker 2", "49_01", "pp", hatc=(.055, .085, .135))
more("n78", 0, 1.88, .3, 40, "m10", "buzz", "dark", .20, "beanie 2", "field jacket open", (.026, .034, .050), "hoodie", (.085, .088, .095), "straight jeans", _dk, None, "walking boot", "136_21", "free", beard=.8)
more("n79", 1, 1.70, .3, 30, "w07", "braids", "black", .78, None, "parka", (.110, .035, .022), None, _s, "slim jeans", _bk, None, "sneaker", "104_35", "strap", [BP((.02, .03, .05), size=.95)])
more("n80", 0, 1.71, .0, 28, "m07", "short", "black", .36, None, "down jacket", (.14, .142, .15), None, _s, "straight jeans", _bk, None, "sneaker", "22_08", "mugr", [CU(R_)], beard=.1)
more("n81", 1, 1.73, .2, 67, "w02", "grey bun", "white", .13, None, "double-breasted coat", (.12, .085, .060), None, _s, "suit", _ch, ("twice", (.03, .05, .09)), "leather laceup", "56_01", "umbr", [U(R_, col=(.014, .032, .026), up=.60)])
more("n82", 0, 1.80, .5, 45, "m09", "side parting", "brown", .17, None, "wool coat closed", (.055, .036, .022), None, _s, "straight jeans", _dk, ("twice", (.12, .12, .115)), "ankle boot", "20_04", "pp", beard=.3)
more("n83", 1, 1.61, -.1, 26, "w05", "bob", "black", .24, "hood up", "yellow raincoat", (.33, .32, .30), None, _s, "slim jeans", _dk, None, "rubber boot", "82_11", "free")
more("n84", 0, 1.74, .1, 64, "m05", "bald", "grey", .32, "brimmed hat", "overcoat open", (.055, .048, .040), None, (.09, .03, .02), "suit", _tn, ("twice", (.05, .07, .06)), "leather laceup", "07_06", "free", beard=.5)
more("n85", 1, 1.75, .0, 33, "w06", "long wavy", "mid", .40, None, "long down coat", (.19, .175, .15), None, _s, "leggings", _bk, None, "sneaker 2", "35_28", "lookr", [PH(R_)], turn=(16, 4))
more("n86", 0, 1.83, -.3, 26, "m08", "buzz", "brown", .50, None, "denim jacket open", (.10, .135, .20), "hoodie", _bk, "wide", _tn, None, "sneaker", "02_01", "freer", [SB(R_, (.05, .05, .055))], beard=.2)

BY = {c["id"]: c for c in C2}
for i_, l_ in dict(n02=8, n04=3, n05=9, n08=9, n52=7, n56=3, n11=12, n15=2, n18=5, n21=3, n23=5, n24=3, n28=5, n29=12, n44=12, n53=8).items():      # trunks that leaned back in the recording (degrees ahead)
    BY[i_]["lean"] = l_
for i_, l_ in dict(n40=("41_10", 12, .6, .7), n41=("137_41", 22, .55, 1.0), n42=("111_28", 2, .6, .8), n43=("137_41", 26, .5, 1.0), n45=("82_08", 0, .7, .5), n47=("137_41", 29, .7, 1.0), n51=("137_41", 20, .5, 1.0),
                   n52=("41_10", 16, .9, 1.0), n54=("111_28", 3.5, .8, .6), n57=("137_41", 24, .6, .3), n19=("137_41", 23, .5, .9), n27=("137_41", 26, .7, .6), n49=("137_28", 6, .85, .4), n50=("137_41", 31, .9, .3), n59=("111_28", 5, .6, .8)).items():      # stand like dolls in their recording: head and chest also move as in (recording, second, share of head, of chest)
    BY[i_]["alive"] = l_
for i_, l_ in dict(n11=("137_41", 21.5, .6, 0), n12=("137_28", 7, .7, 0), n06=("137_28", 8.5, .7, .5), n30=("137_41", 19, .6, .8), n18=("41_10", 6, .7, .6), n08=("137_28", 16, .5, .5), n44=("111_28", .5, .6, .5), n01=("41_11", 8, .8, .6), 
                   n58=("137_41", 15, .4, .5), n28=("137_28", 3, .7, .4), n46=("111_28", 1, .8, .5), n48=("137_41", 25, .45, .5)).items():
    BY[i_]["alive"] = l_
for i_, l_ in dict(n45=("137_41", 21.5, 3.6), n04=("41_10", 14.5, -3.4), n27=("40_11", 36, -3.8), n06=("41_10", 17, 3.2), n30=("137_41", 22.5, -3.8), n47=("40_11", 35, 3.4), n10=("41_10", 18, -5.0), n18=("41_11", 13.5, 4.2), n08=("137_41", 18, 3.4), n44=("41_10", 16, 4.2), n01=("40_10", 36.5, -4.4),
                   n29=("137_41", 19.5, 4.4), n58=("41_10", 15, -3.8), n28=("41_10", 11, 3.4), n46=("41_10", 13, -3.8), n48=("111_28", 2.5, 4.2), n56=("40_10", 35, -4.4), n19=("41_10", 14, -4.2), n49=("41_11", 11, -3.6), n59=("41_11", 12, 3.6), n50=("40_11", 34.5, 3.6)).items():      # (recording, second, cm to either side): the weight goes from one leg to the other, the feet stay
    BY[i_]["sway"] = l_
BY["n34"]["close"] = (8, 12, .5)      # the free arm swung far out behind and to the side
BY["n11"]["sway"], BY["n12"]["sway"] = ("41_10", 15.5, 2.6), ("41_11", 12.5, 2.9)      # adult and child, the hand stays on the shoulder: a little only
for i_ in ("n01", "n10", "n20", "n59"):      # heads that tipped back over 30 degrees or turned over 80: (back, side, down)
    BY[i_]["calm"] = True
for i_, l_ in dict(n06=(17, 68), n58=(17, 68), n16=(17, 68), n07=(12, 66), n30=(12, 66), n13=(24, 68), n14=(22, 70), n25=(22, 70), n28=(24, 70, 38), n47=(24, 70, 38), n02=(24, 70, 38)).items():
    BY[i_]["calm"] = l_
# who stands at the kerb looks after the car that passes (1.2 to 2.7 s): head and chest from recordings in which somebody turns just like that, found with look/gaze.py; the last number: left and right changed over
for i_, l_ in dict(n10=("137_32", 4.2, 1, 1, True), n04=("137_23", 8.8, 1, 1), n21=("137_32", 17.8, 1, 1, True), n22=("137_28", 16.6, 1, 1, True), n23=("86_15", 28.8, 1, 1), n25=("137_32", 6.2, 1, 1), n29=("86_15", 38.8, 1, 1, True)).items():
    BY[i_]["alive"] = l_
    BY[i_]["calm"] = (22, 68, 38)
BY["n07"]["straight"] = (2, 2.5)      # turns round on the spot: `lean` works along the first look only
del i_, l_
CAST = P


def old_style(c):
    """entry for people/person.py with the old body of somebody else: stands in until the new parts work"""
    from people import cast
    o = dict(cast.BY[c["old"]])
    q = dict(c["p"])
    st = c["stance"]
    kid = q["H"] < 1.3
    o.update(id=c["id"], p=body.person(H=q["H"], sex=q["sex"], w=q["w"], age=q["age"]), clip=st, hold=c["hold"], hands=c["hands"], things=c["things"], head=c["headturn"], lean=c.get("lean", 0), rest=c.get("rest"), alive=c.get("alive"), calm=c.get("calm"), sway=c.get("sway"), straight=c.get("straight"), close=c.get("close"))
    if c["id"] in READY or "all" in READY:
        o.update(new=True, p=c["p"])
        return o
    if kid:
        o["things"] = []
    return o


def register():
    """puts the new ones behind the old cast (works whichever file is read first)"""
    from people import cast
    for c in C2:
        if c["id"] not in cast.BY:
            cast.BY[c["id"]] = old_style(c)
            cast.CAST.append(cast.BY[c["id"]])


register()
