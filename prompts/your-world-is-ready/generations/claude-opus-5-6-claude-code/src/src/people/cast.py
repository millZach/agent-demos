"""Who is on the square. Every entry is a different person: body, clothes, things, walk. Colours are linear."""
import numpy as np

from people import props as pr
from people.body import person
from people.mocap import J
from people.props import frame

# skin
PALE, FAIR, LIGHT, OLIVE, TAN, BROWN, DARK, DEEP = (.60, .41, .33), (.54, .345, .26), (.46, .29, .205), (.38, .235, .15), (.30, .17, .10), (.17, .088, .05), (.095, .048, .028), (.052, .027, .017)
# hair
BLACK, ESPR, DKBR, BRWN, CHES, DKBL, BLON, RED_, GREY, SILV, WHIT = (.007, .006, .006), (.016, .010, .007), (.030, .017, .010), (.060, .033, .017), (.085, .036, .016), (.15, .09, .042), (.34, .22, .105), (.20, .058, .018), (.16, .155, .15), (.30, .295, .29), (.52, .51, .48)
# cloth
INK, COAL, NAVY, NIGHT, SLATE, ASH, STONE, CAMEL, SAND, OLIV, MOSS, WINE, RED, RUST, MUST, YELL, CREAM, WHITE, TEAL, SKY, ROSE, PLUM, CHOC, TOBA = \
    (.008, .008, .009), (.022, .022, .024), (.010, .016, .036), (.006, .008, .016), (.05, .058, .07), (.14, .142, .148), (.24, .235, .22), (.31, .175, .075), (.42, .33, .21), (.055, .058, .026), (.022, .036, .022), \
    (.075, .008, .014), (.36, .016, .014), (.20, .050, .018), (.42, .22, .025), (.62, .38, .02), (.55, .49, .38), (.66, .66, .64), (.012, .055, .062), (.13, .24, .38), (.40, .17, .17), (.045, .012, .04), (.040, .020, .011), (.11, .055, .022)
RAWD, BLUED, PALED, BLKD = (.014, .021, .045), (.036, .060, .120), (.12, .17, .24), (.010, .010, .012)     # jeans

R_, L_ = 1, -1


def umb(s, x=.085, y=.150, z=.035, w=1):
    return {("Right" if s > 0 else "Left"): dict(at=(s * x, y, z), rot=frame((-s * .15, 1, .05), (s, 0, 0), s), w=w)}


def tel(s, x=.030, y=.165, z=-.030):
    return {("Right" if s > 0 else "Left"): dict(at=(s * x, y, z), rot=frame((-s * .45, .62, .55), (s * .25, .45, -.85), s))}


def ear(s):
    return {("Right" if s > 0 else "Left"): dict(at=(s * .080, .035, .155), rot=frame((-s * .12, -.25, 1), (s, .1, 0), s), elbow=(s * .5, .55, -.9))}


def mug(s, z=-.055, y=.165):
    return {("Right" if s > 0 else "Left"): dict(at=(s * .085, y, z), rot=frame((-s * .25, 1, .12), (s, .2, 0), s))}


def pocket(*ss):
    return {("Right" if s > 0 else "Left"): dict(at=(s * .100, .030, -.182), elbow=(s * .55, -.9, -.8)) for s in ss}


def photo(two=True, s=R_):
    if two:
        return {("Right" if q > 0 else "Left"): dict(at=(q * .066, .205, .165), rot=frame((-q * .62, .05, .78), (q * .1, 1, 0), q), elbow=(q * .7, .3, -.9)) for q in (-1, 1)}
    return {("Right" if s > 0 else "Left"): dict(at=(s * .050, .175, .225), rot=frame((-s * .15, .05, 1), (0, 1, 0), s), elbow=(s * .6, .5, -.7))}


def bite(s):
    return {("Right" if s > 0 else "Left"): dict(at=(s * .040, .120, .105), rot=frame((-s * .8, .1, .6), (s * .5, .6, .3), s), elbow=(s * .6, .4, -1))}


def straps(z=-.005):
    return {("Right" if q > 0 else "Left"): dict(at=(q * .072, .085, z), rot=frame((-q * .75, .1, .65), (q * .2, 1, .1), q), elbow=(q * .75, -.1, -1)) for q in (-1, 1)}


def clasp():
    return {("Right" if q > 0 else "Left"): dict(at=(q * .046, .150 + .012 * q, -.155), rot=frame((-q * .9, .35, -.25), (q * .2, .9, .4), q), elbow=(q * .8, -.3, -1)) for q in (-1, 1)}


def hold(*ds):
    r = {}
    for d in ds:
        r.update(d)
    return r


side = lambda c, s: c["hold"]["Right" if s > 0 else "Left"]["rot"]
U = lambda s=R_, **k: (lambda p, c: pr.umbrella(p, s, side(c, s), seed=p["seed"], **k))
UC = lambda s=R_, **k: (lambda p, c: pr.umbrella_closed(p, s, seed=p["seed"], **k))
PH = lambda s=R_, **k: (lambda p, c: pr.phone(p, s, side(c, s), **k))
BP = lambda col, **k: (lambda p, c: pr.backpack(p, col, seed=p["seed"], **k))
SB = lambda s, col, **k: (lambda p, c: pr.shopping(s, col, seed=p["seed"], **k))
HB = lambda s, col, **k: (lambda p, c: pr.handbag(p, s, col, seed=p["seed"], **k))
CB = lambda s, col: (lambda p, c: pr.crossbag(p, s, col, seed=p["seed"]))
CU = lambda s, **k: (lambda p, c: pr.cup(p, s, side(c, s), **k))
CA = lambda s: (lambda p, c: pr.cane(p, s))
GL = lambda p, c: pr.glasses(p)

CAST = []


def add(id, sex, H, w, age, skin, hair, hairc, top, bottom, shoes, clip, **k):
    c = dict(id=id, p=person(H, sex, w, age), skin=skin, hair=hair, hairc=hairc, top=top, bottom=bottom, shoes=shoes, clip=clip, **k)
    CAST.append(c)


def lapel(inner):
    """an open collar shows what is worn under the coat (drawn by the shader, stuff.mat)"""
    f = lambda d, p, cc: cc
    f.inner = inner
    return f


def stripes(d, p, cc):
    """high-visibility vest: silver bands on yellow-green"""
    V, H = d["V"], p["H"]
    t = V[:, 2] / H
    b = (np.abs(t - .565) < .014) | (np.abs(t - .64) < .014) | ((np.abs(np.abs(V[:, 0]) - .055 * H) < .013 * H) & (t > .64))
    cc[b] = (.62, .64, .66)
    return cc


def bands(col, at, w=.02):
    def f(d, p, cc):
        t = d["uv"][:, 1] / p["H"]
        m = (np.abs(t - at) < w) & (d["g"] == 0)
        cc[m] = col
        return cc
    return f


# ---------------------------------------------------------------- people who walk (closed rings)
add("w01", 0, 1.83, .1, 44, FAIR, "side", BRWN, ("longcoat", INK, dict(paint=lapel(WHITE))), ("suit", COAL), ("dress", INK), "35_01", hold=umb(R_), hands=("relax", "grip"), things=[U(R_, up=.56), lambda p, c: pr.shopping(-1, CHOC, (.40, .10, .30), p["seed"], paper=False)], on=[("scarf", ASH)])
add("w02", 1, 1.66, -.4, 28, PALE, "wet", ESPR, ("shortcoat", CAMEL, dict(paint=lapel(INK))), ("slim", BLKD), ("boot", CHOC), "05_01", hold=tel(R_), hands=("relax", "phone"), things=[PH(R_), HB(L_, INK)], head=(20, 0))
add("w03", 0, 1.76, .5, 33, DARK, "crop", BLACK, ("puffer", INK), ("jogger", COAL), ("sneaker", WHITE, WHITE), "16_15", on=[("phones", (.02, .02, .02)), ("beanie", MUST)], hold=pocket(L_, R_), hands=("pocket", "pocket"))
add("w04", 1, 1.71, .0, 39, LIGHT, None, BLACK, ("coat", NAVY, dict(paint=lapel(CREAM))), ("tights", INK), ("high", INK), "37_01", on=[("hijab", (.20, .165, .13))], things=[HB(R_, WINE), SB(L_, (.58, .53, .44))], hands=("grip", "relax"))
add("w05", 0, 1.79, .3, 52, TAN, None, GREY, ("jacket", OLIV), ("jeans", RAWD), ("boot", TOBA), "10_04", on=[("turban", (.012, .03, .10))], beard=.85, things=[CB(L_, INK)])
add("w06", 1, 1.62, .4, 67, FAIR, "bun", SILV, ("coat", WINE), ("wide", COAL), ("ankle", INK), "07_04", hold=umb(L_), hands=("grip", "relax"), things=[U(L_, col=(.30, .012, .012), up=.49), HB(R_, CHOC)], on=[("scarf", CREAM)], lean=7)
add("w07", 0, 1.74, .9, 58, OLIVE, "balding", GREY, ("shortcoat", COAL, dict(paint=lapel(SLATE))), ("suit", INK), ("dress", CHOC), "08_04", things=[UC(R_)], hands=("relax", "grip"), beard=.35)
add("w08", 1, 1.75, -.7, 24, DEEP, "afro", BLACK, ("lightdown", RED), ("slim", RAWD), ("sneaker", CREAM, WHITE), "39_01", things=[BP(INK)])
add("w09", 0, 1.88, -.2, 27, PALE, "short", RED_, ("parka", (.05, .055, .04)), ("slim", BLKD), ("sneaker", INK, WHITE), "02_01", on=[("hoodback", (.05, .055, .04))], things=[BP((.055, .06, .07), two=(.10, .035, .015))], beard=.5)
add("w10", 1, 1.58, .2, 34, OLIVE, "pony", BLACK, ("longpuffer", COAL), ("slim", BLKD), ("ankle", INK), "49_01", things=[SB(L_, (.62, .60, .56)), SB(R_, (.03, .05, .10), size=(.34, .12, .40))], hands=("grip", "grip"))
add("w11", 0, 1.70, .2, 71, LIGHT, "short", WHIT, ("coat", (.10, .092, .08)), ("suit", (.05, .047, .042)), ("dress", CHOC), "142_07", on=[("cap", (.06, .055, .048))], things=[CA(R_), GL], hands=("relax", "grip"), lean=3)
add("w12", 1, 1.69, .0, 45, FAIR, "bob", BLON, ("raincoat", (.52, .32, .015)), ("jeans", BLUED), ("rubber", (.01, .025, .02)), "81_03", on=[("hood", (.52, .32, .015))], hold=pocket(L_, R_), hands=("pocket", "pocket"))
add("w13", 0, 1.81, 1.2, 41, FAIR, "crop", DKBR, ("puffer", NAVY), ("jeans", BLUED), ("sneaker", ASH, WHITE), "111_34", on=[("beanie", INK)], beard=.75, hold=mug(R_), hands=("relax", "grip"), things=[CU(R_)])
add("w14", 1, 1.64, -.3, 31, TAN, "long", BLACK, ("longcoat", (.17, .165, .16), dict(paint=lapel(INK))), ("wide", INK), ("ankle", INK), "12_01", hold=umb(R_), hands=("relax", "grip"), things=[U(R_, clear=True, col=(.9, .92, .95), R=.50, up=.53), HB(L_, CREAM)])
add("w15", 0, 1.77, .0, 36, BROWN, "crop", BLACK, ("jacket", COAL, dict(paint=bands((.35, .34, .33), .62, .03))), ("jeans", BLKD), ("sneaker", SLATE, WHITE), "16_31", on=[("hood", COAL)], hold=pocket(L_, R_), hands=("pocket", "pocket"))
add("w16", 1, 1.73, .3, 50, PALE, "grey", GREY, ("parka", (.30, .27, .22)), ("jeans", RAWD), ("boot", CHOC), "81_17", on=[("bigscarf", (.05, .09, .10))], things=[GL, BP((.10, .03, .02), size=.85)], hold=pocket(R_), hands=("relax", "pocket"))
add("w17", 0, 1.85, .2, 48, LIGHT, "side", GREY, ("coat", (.045, .05, .062), dict(paint=lapel(WHITE))), ("suit", (.03, .033, .04)), ("dress", INK), "07_12", hold=ear(R_), hands=("relax", "phone"), things=[PH(R_, screen=False), CB(L_, CHOC)])
add("w18", 1, 1.60, .9, 55, BROWN, "curly", BLACK, ("longpuffer", PLUM), ("tights", INK), ("boot", INK), "82_11", things=[SB(L_, (.45, .04, .035)), HB(R_, INK)], hands=("grip", "relax"), on=[("slouch", (.20, .19, .18))])
add("w19", 0, 1.72, -.6, 21, OLIVE, "side", BLACK, ("hoodie", ASH), ("slim", BLUED), ("sneaker", RED, WHITE), "142_13", on=[("hoodback", ASH), ("phones", (.5, .5, .5))], things=[BP(NAVY)], under=None)
add("w20", 1, 1.78, -.2, 29, FAIR, "topbun", DKBL, ("leather", INK, dict(paint=lapel((.30, .28, .25)))), ("slim", BLKD), ("boot", INK), "91_22", on=[("bigscarf", (.13, .035, .03))], things=[CB(R_, INK)])
add("w21", 0, 1.80, .4, 38, DARK, "crop", BLACK, ("shortcoat", CAMEL, dict(paint=lapel(INK))), ("suit", INK), ("boot", INK), "43_01", hold=umb(R_, x=.09), hands=("relax", "grip"), things=[U(R_, R=.56, up=.55), GL], beard=.6)
add("w22", 1, 1.67, .1, 26, LIGHT, "braid", CHES, ("jacket", (.16, .075, .035)), ("jeans", PALED), ("boot", TOBA), "56_01", on=[("bobble", (.50, .47, .42))], things=[BP((.045, .06, .045))])
add("w23", 0, 1.68, .3, 46, OLIVE, "short", BLACK, ("vest", (.42, .60, .03), dict(paint=stripes)), ("work", (.018, .02, .028)), ("boot", CHOC), "26_01", under=("jacket", (.035, .037, .045)), on=[("capback", (.03, .035, .05))], hands=("grip", "relax"), things=[lambda p, c: broom(p)])
add("w24", 1, 1.70, .5, 36, DEEP, "bun", BLACK, ("coat", (.008, .035, .03), dict(paint=lapel(CREAM))), ("tights", INK), ("high", INK), "113_25", hold=umb(L_), hands=("grip", "relax"), things=[U(L_, two=(.06, .06, .065), up=.53), HB(R_, CAMEL)])
add("w25", 0, 1.76, .1, 30, FAIR, "side", BLON, ("lightdown", (.028, .055, .10)), ("jeans", RAWD), ("sneaker", COAL, WHITE), "35_12", hold=tel(L_), hands=("phone", "relax"), things=[PH(L_), BP(COAL, size=.9)], head=(26, 3))
add("w26", 1, 1.55, -.1, 74, PALE, "bun", WHIT, ("shortcoat", (.10, .06, .085)), ("wide", COAL), ("ankle", INK), "142_12", on=[("headscarf", (.16, .10, .06))], things=[CA(R_), HB(L_, INK)], hands=("relax", "grip"), lean=12)
add("w27", 0, 1.83, .1, 25, TAN, "curly", ESPR, ("shortcoat", INK, dict(paint=lapel((.36, .33, .27)))), ("slim", BLKD), ("boot", INK), "82_12", things=[CB(L_, OLIV)])
add("w28", 1, 1.65, -.5, 22, FAIR, "long", DKBR, ("puffer", (.55, .53, .49), dict(hem=.54)), ("slim", PALED), ("sneaker", WHITE, WHITE), "35_28", hold=mug(L_), hands=("grip", "relax"), things=[CU(L_), HB(R_, ROSE, size=(.20, .08, .14))])
add("w29", 0, 1.73, 1.6, 53, LIGHT, "balding", DKBR, ("jacket", (.06, .03, .02)), ("jeans", BLUED), ("sneaker", WHITE, WHITE), "142_15", beard=.2, things=[SB(R_, (.52, .50, .46))], hands=("relax", "grip"), lean=-4)
add("w30", 0, 1.78, -.1, 32, OLIVE, "side", BLACK, ("longcoat", (.07, .072, .078), dict(paint=lapel(NAVY))), ("suit", INK), ("dress", INK), "70_10", things=[lambda p, c: pr.pulled(p, (.13, -.135, -.21))], hold={"Right": dict(at=(.13, -.135, -.21), elbow=(.5, -.9, -.6))}, hands=("relax", "grip"), on=[("scarf", NAVY)], case=(.05, .06, .09))

# ---------------------------------------------------------------- people who stay where they are (recordings of waiting, talking, looking)
add("s01", 0, 1.84, .2, 42, FAIR, "side", DKBR, ("parka", NAVY), ("jeans", BLUED), ("boot", TOBA), ("40_12", 4), hold=photo(True), hands=("flat", "phone"), things=[PH(R_, wide=False, at=(.090, .035, -.024)), BP(SLATE)], on=[("cap", INK)], head=(-12, 0))
add("s02", 1, 1.68, .1, 38, OLIVE, "long", ESPR, ("coat", RED, dict(paint=lapel(INK))), ("slim", BLKD), ("boot", INK), ("40_12", 15), hold=photo(False), hands=("relax", "phone"), things=[PH(R_), HB(L_, INK)], head=(-16, 0))
add("s03", 0, 1.75, .6, 47, BROWN, "crop", BLACK, ("puffer", (.10, .012, .012)), ("work", INK), ("boot", COAL), ("111_28", 1), hold=pocket(L_, R_), hands=("pocket", "pocket"), on=[("beanie", COAL)], beard=.5, head=(-6, 10))
add("s04", 1, 1.72, -.2, 30, PALE, "bob", RED_, ("shortcoat", (.035, .05, .035)), ("jeans", RAWD), ("ankle", CHOC), ("18_08", 1), hold=pocket(L_), hands=("pocket", "relax"), on=[("scarf", MUST)], things=[CB(R_, CHOC)])
add("s05", 0, 1.79, .1, 34, LIGHT, "short", BRWN, ("jacket", (.045, .035, .025), dict(paint=lapel((.05, .055, .07)))), ("jeans", BLUED), ("sneaker", COAL, WHITE), ("77_02", 4), beard=.8, things=[GL])
add("s06", 0, 1.71, .8, 49, OLIVE, "short", BLACK, ("chef", (.60, .60, .58)), ("work", (.02, .02, .024)), ("sneaker", INK, INK), ("41_11", 3), hold=hold(tel(L_), pocket(R_)), hands=("phone", "pocket"), things=[PH(L_)], on=[("beanie", INK)], head=(24, -4))
add("s07", 1, 1.63, .3, 61, FAIR, "grey", SILV, ("lightdown", (.09, .10, .19)), ("jeans", BLUED), ("sneaker", ASH, WHITE), ("113_21", 1), hold=umb(R_), hands=("relax", "grip"), things=[U(R_, col=(.02, .03, .055)), GL, CB(L_, SAND)], head=(-14, -6))
add("s08", 0, 1.86, -.3, 23, DARK, "afro", BLACK, ("puffer", (.40, .235, .015)), ("jogger", INK), ("sneaker", WHITE, WHITE), ("40_12", 30), hold=hold(tel(R_), pocket(L_)), hands=("pocket", "phone"), things=[PH(R_)], on=[("phones", (.02, .02, .02))], head=(24, 0))
add("s09", 1, 1.70, .0, 33, TAN, "long", BLACK, ("longpuffer", INK), ("slim", BLKD), ("boot", INK), ("77_02", 0), hold=bite(R_), hands=("relax", "grip"), things=[lambda p, c: pretzel(p, R_, side(c, R_))], on=[("bobble", RED)])
add("s10", 0, 1.77, .3, 57, FAIR, "side", GREY, ("coat", (.02, .022, .028), dict(paint=lapel(SKY))), ("suit", COAL), ("dress", INK), ("40_12", 42), hold=umb(L_), hands=("grip", "relax"), things=[U(L_, R=.58)], head=(-4, 14))
add("s11", 1, 1.61, -.3, 19, LIGHT, "pony", DKBL, ("hoodie", (.30, .05, .055)), ("jeans", PALED), ("sneaker", WHITE, WHITE), ("40_12", 54), hold=photo(True), hands=("flat", "phone"), things=[PH(R_, at=(.090, .035, -.024)), BP((.30, .28, .24), size=.85)], on=[("hoodback", (.30, .05, .055))], head=(-14, 0))
add("s12", 0, 1.74, .4, 64, TAN, "short", SILV, ("jacket", CHOC), ("suit", (.045, .04, .035)), ("dress", INK), ("41_11", 13), on=[("cap", (.09, .075, .055)), ("scarf", (.10, .02, .02))], things=[UC(L_)], hands=("grip", "relax"), beard=.7)

# ---------------------------------------------------------------- people at the kerb: they wait and go when the light changes. ("go", recording of waiting, second, walk, film second of the first step)
go = lambda s, a, w, t: ("go", s, a, w, t)
add("g01", 0, 1.82, .1, 37, FAIR, "side", DKBR, ("coat", INK, dict(paint=lapel(WHITE))), ("suit", COAL), ("dress", INK), go("40_12", 2, "35_01", 1.10), hold=hold(umb(R_), pocket(L_)), hands=("pocket", "grip"), things=[U(R_, R=.57)])
add("g02", 1, 1.67, -.2, 29, LIGHT, "wet", ESPR, ("parka", (.05, .055, .04)), ("slim", BLKD), ("boot", INK), go("77_02", 1, "49_01", 2.05), hold=straps(), hands=("grip", "grip"), on=[("hoodback", (.05, .055, .04))], things=[BP((.30, .19, .03), size=.9)])
add("g03", 0, 1.78, .6, 45, DEEP, "crop", BLACK, ("puffer", COAL), ("jeans", RAWD), ("boot", TOBA), go("111_28", 5, "55_04", 1.05), on=[("beanie", (.16, .02, .02))], hold=pocket(L_, R_), hands=("pocket", "pocket"))
add("g04", 1, 1.74, .0, 41, PALE, "pony", BLON, ("longcoat", CAMEL, dict(paint=lapel(CREAM))), ("wide", CREAM), ("ankle", CHOC), go("40_12", 20, "81_17", 1.45), hold=umb(L_), hands=("grip", "relax"), things=[U(L_, col=(.15, .16, .18)), HB(R_, CHOC)], on=[("scarf", CREAM)])
add("g05", 0, 1.69, .2, 26, OLIVE, "side", BLACK, ("lightdown", (.012, .05, .055)), ("slim", BLKD), ("sneaker", WHITE, WHITE), go("40_12", 33, "16_15", 1.20), hold=hold(tel(R_), pocket(L_)), hands=("pocket", "phone"), things=[PH(R_), BP(INK)], head=(28, 0))
add("g06", 1, 1.62, .6, 52, BROWN, None, BLACK, ("coat", PLUM), ("wide", INK), ("ankle", INK), go("40_12", 14, "113_25", 2.60), on=[("hijab", (.09, .085, .10))], things=[SB(L_, (.56, .52, .44)), HB(R_, INK)], hands=("grip", "relax"))
add("g07", 0, 1.75, 1.0, 62, FAIR, "balding", GREY, ("raincoat", (.13, .115, .085), dict(mat="canvas")), ("suit", (.05, .05, .055)), ("dress", CHOC), go("113_21", 3, "104_35", 2.50), things=[UC(R_), GL], hands=("relax", "grip"), on=[("scarf", WINE)])
add("g08", 1, 1.70, -.5, 24, TAN, "topbun", BLACK, ("puffer", (.50, .20, .20), dict(hem=.55)), ("slim", BLKD), ("sneaker", WHITE, WHITE), go("40_12", 46, "05_01", 1.60), hold=umb(R_), hands=("relax", "grip"), things=[U(R_, clear=True, col=(.9, .92, .95), R=.48)])
add("g09", 0, 1.87, .1, 31, LIGHT, "short", CHES, ("jacket", (.026, .03, .024)), ("jeans", BLUED), ("boot", CHOC), go("18_08", 7, "10_04", 1.25), hold=pocket(L_, R_), hands=("pocket", "pocket"), on=[("cap", (.04, .05, .07))], things=[BP((.03, .032, .035), size=1.1)], beard=.8)
add("g10", 1, 1.65, .2, 48, OLIVE, "bob", ESPR, ("shortcoat", (.085, .088, .095)), ("tights", INK), ("high", INK), go("111_28", 9, "37_01", 2.25), hold=hold(umb(R_), pocket(L_)), hands=("pocket", "grip"), things=[U(R_, col=(.05, .012, .016)), HB(L_, INK)], skirt=((.02, .02, .023), dict(hem=.30, flare=.075)))
add("g11", 0, 1.73, -.2, 28, DARK, "crop", BLACK, ("hoodie", INK), ("jogger", COAL), ("sneaker", RED, WHITE), go("40_12", 60, "02_01", 1.0), on=[("hood", INK)], hold=pocket(L_, R_), hands=("pocket", "pocket"), things=[BP((.05, .05, .055))])
add("g12", 1, 1.59, .1, 70, FAIR, "curly", WHIT, ("lightdown", WINE), ("jeans", RAWD), ("sneaker", ASH, WHITE), go("113_21", 6, "07_04", 2.85), hold=umb(L_), hands=("grip", "relax"), things=[U(L_, broken=True, col=(.016, .036, .030)), HB(R_, SAND)], lean=5)
add("g13", 0, 1.80, .4, 40, TAN, None, ESPR, ("shortcoat", (.03, .035, .05), dict(paint=lapel(ASH))), ("suit", INK), ("dress", INK), go("41_11", 18, "43_01", 1.90), on=[("turban", (.22, .03, .02))], beard=.9, hold=mug(L_), hands=("grip", "relax"), things=[CU(L_), CB(R_, INK)])
add("g14", 1, 1.76, .1, 35, DEEP, "braid", BLACK, ("longcoat", (.20, .19, .175), dict(paint=lapel(INK))), ("wide", INK), ("boot", INK), go("40_12", 10, "56_01", 1.15), hold=clasp(), things=[HB(L_, RUST)], on=[("bigscarf", COAL)])

# children
add("k01", .5, 1.22, .0, 7, FAIR, "short", DKBL, ("puffer", (.02, .09, .20)), ("jogger", NAVY), ("sneaker", RED, WHITE), "142_01", on=[("bobble", (.42, .05, .03))], things=[lambda p, c: pr.backpack(p, (.35, .06, .03), size=.62)])
add("k02", 1, 1.12, .1, 6, BROWN, "pony", BLACK, ("puffer", (.42, .14, .20)), ("tights", PLUM), ("rubber", (.40, .24, .02)), "142_08", on=[("hoodback", (.42, .14, .20))])

# ---------------------------------------------------------------- special ones
def bike_sit(p, F):
    a = np.arange(F) / F * 2 * np.pi
    z, r, y = .29, .165, -.02
    f = [np.stack([np.full(F, x), y + r * np.cos(a + o), z + .10 - r * np.sin(a + o)], 1) for x, o in ((-.115, 0), (.115, np.pi))]
    return dict(root=(0, -.27, .985), feet=f, lean=24, toe=(-8 + 10 * np.sin(a), -8 + 10 * np.sin(a + np.pi)), open=.05)


def grips(z=-.055, x=.150, y=.265):
    return {n: dict(at=(q * x, y, z), rot=frame((q * -.25, 1, -.25), (q * .15, .3, 1), q), elbow=(q * .8, -.2, -1)) for n, q in (("Left", -1), ("Right", 1))}


add("b01", 0, 1.74, .0, 29, TAN, "short", BLACK, ("raincoat", (.02, .022, .026), dict(hem=.46, room=.8)), ("jogger", INK), ("sneaker", COAL, WHITE), ("ring", "77_02", 0, 72), sit=bike_sit, hold=grips(), hands=("grip", "grip"), on=[("hood", (.02, .022, .026))],
    gloves=(.012, .012, .013), wind=6.5, head=(-16, -8))


def shoulders(p, F):
    """the child sits on the neck of s03"""
    from people import anim, body as bd
    from people.person import motion
    c = BY["s03"]
    clip, looped = motion(c)
    M, _ = anim.solve(c["p"], clip, looped, c.get("hold"), c.get("lean", 0), None, c.get("head"))
    S = bd.skeleton(c["p"])
    j = J["Spine1"]
    H = c["p"]["H"]
    top = M[:, j, :, :3] @ np.array([0, -.075, .868 * H]) + M[:, j, :, 3]
    Q = anim.soft_rot(M[:, j, :, :3])
    k = p["H"]
    return dict(root=(0, 0, .058), feet=((-.105, .245, -.265), (.105, .245, -.265)), lean=5, toe=(-25, -20), open=.35, on=(Q, top))


def child_hands(F):
    from people.person import PRE, T0
    t = np.arange(F) / 60 - PRE / 60 + T0 - 3.0
    u = np.clip((t - 1.18) / .42, 0, 1); u = u * u * (3 - 2 * u)
    a, b = np.array([.075, .19, -.12]), np.array([.245, .125, .265])
    at = a * (1 - u[:, None]) + b * u[:, None]
    return {"Left": dict(at=(-.050, .175, -.055), rot=frame((.2, .8, -.55), (-.3, .5, .8), -1)), "Right": dict(at=at, rot=frame((.60, .42, .68), (.45, -.65, .6), 1), elbow=(1.0, -.2, -.5))}


add("k10", 1, 1.08, .0, 5, FAIR, None, DKBL, ("puffer", (.56, .30, .02)), ("jogger", (.03, .05, .11)), ("rubber", (.30, .02, .02)), ("77_02", 1), sit=shoulders, hold=child_hands, hands=("flat", "point"), on=[("bobble", (.44, .43, .40))], head=(-20, 10))


def chair_sit(p, F):
    return dict(root=(0, -.16, .565), feet=((-.10, .43, .165), (.10, .43, .165)), lean=4, toe=(6, 6), open=.10)


add("r01", 1, 1.66, .5, 66, OLIVE, "grey", GREY, ("coat", (.045, .016, .022), dict(hem=.42)), ("wide", COAL), ("ankle", INK), ("77_02", 1), sit=chair_sit, hold={n: dict(at=(q * .06, .17, -.205), rot=frame((-q * .5, 1, -.2), (0, .1, 1), q)) for n, q in (("Left", -1), ("Right", 1))}, on=[("bigscarf", (.10, .11, .13)), ("beanie", (.05, .02, .025))],
    things=[lambda p, c: pr.wheelchair()])
add("v01", 0, 1.72, .7, 51, BROWN, "short", GREY, ("lightdown", (.022, .024, .03)), ("jeans", RAWD), ("sneaker", INK, WHITE), ("80_61", 1), beard=.7, on=[("beanie", (.10, .012, .012))], things=[lambda p, c: pr.apron(p)])
add("v02", 1, 1.64, .4, 58, FAIR, None, GREY, ("longpuffer", (.05, .055, .035)), ("wide", INK), ("boot", CHOC), ("41_11", 9), hold=clasp(), on=[("headscarf", (.28, .035, .03))], gloves=(.10, .09, .08))
add("w31", 1, 1.70, .0, 34, LIGHT, "pony", DKBR, ("shortcoat", (.055, .062, .05), dict(paint=lapel(INK))), ("slim", BLKD), ("sneaker", WHITE, WHITE), "104_19", hold={n: dict(at=(q * .105, .225, -.105), rot=frame((q * -.1, 1, -.05), (q * .1, .1, 1), q), elbow=(q * .5, -.5, -1)) for n, q in (("Left", -1), ("Right", 1))},
    hands=("grip", "grip"), on=[("scarf", (.30, .27, .22))], things=[lambda p, c: pr.stroller(p)], head=(12, 0))
# people for shops and rooms, without rain things; not for the crowd outside (scene.shoppers)
add("i01", 1, 1.69, .0, 32, LIGHT, "long", BRWN, ("sweater", (.30, .27, .21)), ("jeans", BLUED), ("ankle", CHOC), ("77_02", 3), hold={"Right": dict(at=(.085, .270, .110), rot=frame((-.1, 1, .35), (.9, 0, -.3), 1), elbow=(.6, .2, -1))}, hands=("relax", "grip"), things=[HB(L_, RUST)], head=(-6, -10))
add("i02", 0, 1.80, .5, 48, OLIVE, "side", GREY, ("shortcoat", NAVY, dict(paint=lapel((.30, .32, .36)))), ("suit", COAL), ("dress", CHOC), ("113_21", 5), hold={n: dict(at=(q * .115, .205, -.150), rot=frame((-q * .5, .85, 0), (0, .1, 1), q), elbow=(q * .9, -.2, -.6)) for n, q in (("Left", -1), ("Right", 1))}, hands=("flat", "flat"), head=(10, 0))
add("i03", 1, 1.72, -.2, 27, BROWN, "topbun", BLACK, ("shirt", (.045, .048, .055)), ("suit", INK), ("dress", INK), ("111_28", 3), hold=clasp(), things=[lambda p, c: pr.apron(p)])
add("i04", 0, 1.76, -.1, 29, DARK, "crop", BLACK, ("hoodie", (.13, .15, .13)), ("jeans", RAWD), ("sneaker", WHITE, WHITE), ("77_02", 1), hold={n: dict(at=(q * .055, .175, -.055), rot=frame((-q * .7, .7, .25), (q * .5, .1, .8), q), elbow=(q * .7, -.3, -1)) for n, q in (("Left", -1), ("Right", 1))}, hands=("phone", "phone"), head=(26, 0))
LATER = ("d01", "b01", "k10", "r01", "v01", "v02")                       # not for the crowd

# two who hug (they stand .37 m apart, face to face) and a mother with a child at her hand (child .43 m to her right)
def arms(y, z, x=.030):
    return {n: dict(at=(q * x, y, z), rot=frame((-q * .95, .12, .10), (0, 1, 0), q), elbow=(q * 1.0, .1, -.35)) for n, q in (("Left", -1), ("Right", 1))}


add("h01", 0, 1.83, .2, 33, LIGHT, "short", DKBR, ("coat", (.045, .048, .055)), ("jeans", RAWD), ("boot", CHOC), ("77_02", 2), hold=arms(.262, .020), on=[("scarf", (.12, .13, .15))], head=(22, 12), lean=4, beard=.5)
add("h02", 1, 1.67, -.1, 31, FAIR, "bob", CHES, ("puffer", (.30, .27, .22)), ("jeans", BLUED), ("ankle", CHOC), ("77_02", 5), hold=arms(.262, -.030), head=(-4, -50), lean=5, things=[CB(R_, INK)])
add("h03", 1, 1.14, .1, 6, LIGHT, "braid", BRWN, ("raincoat", (.62, .38, .02), dict(hem=.36)), ("tights", NAVY), ("rubber", (.03, .10, .22)), ("111_28", 12), hold={"Left": dict(at=(-.235, .02, -.045), elbow=(-.6, -.3, -.8))}, on=[("beanie", (.36, .05, .04))], head=(-16, -14))
add("h04", 1, 1.69, .1, 37, LIGHT, "side", BRWN, ("longcoat", (.055, .075, .085), dict(paint=lapel(CREAM))), ("jeans", RAWD), ("boot", INK), ("77_02", 4), hold={"Right": dict(at=(.150, .035, -.295), elbow=(.6, -.6, -.6))}, on=[("bigscarf", (.24, .22, .19))], things=[HB(L_, (.03, .03, .032))])

# the man at the wheel of the cab (only down to the belt)
add("d01", 0, 1.76, .5, 50, TAN, "short", BLACK, ("sweater", (.17, .20, .27)), ("suit", INK), ("dress", INK), ("77_02", 1), beard=.8,
    hold={"Left": dict(at=(-.075, .235, -.02), rot=frame((.2, 1, .45), (-.6, 0, .8), -1)), "Right": dict(at=(.075, .235, -.02), rot=frame((-.2, 1, .45), (.6, 0, .8), 1))}, hands=("grip", "grip"))

BY = {c["id"]: c for c in CAST}


def broom(p):
    from people.props import HANGL, part, tube, box
    v, q = tube([(0, .02, .62), (0, .10, -.62)], .012, 8)
    a = [part(v, q, HANGL, "wood", (.25, .13, .05))]
    V, Q = box((-.17, .06, -.78), (.17, .15, -.62), .02, .014, soft=.004)
    a.append(part(V, Q, HANGL, "cotton", (.10, .05, .015)))
    return a


def pretzel(p, s, rot):
    from people.props import hand_bone, in_hand, part, tube
    a = np.linspace(0, 2 * np.pi, 60)[:-1]
    P = np.stack([.040 * np.sin(a) * (1 + .5 * np.cos(2 * a)), .045 * np.cos(a) + .012 * np.cos(3 * a), .006 * np.sin(3 * a)], 1)
    v, q = tube(P, .0095, 8, closed=True)
    k = .108 * p["H"] / .19
    from people.props import middle
    c = middle("bite", np.array([.110, .02, -.034]) * k, rot)
    R = np.stack([rot[0], rot[1], rot[2]], 1)
    return [part(in_hand(p, s, v @ R.T + c, rot), q, hand_bone(s), "bread", (.23, .085, .022))]


import crowd2.cast2 as _new  # noqa: E402   the new people of the front rows add themselves to CAST and BY
if hasattr(_new, "register"):                                         # the city throws this folder out of memory and reads it again: then they have to come again too
    _new.register()
