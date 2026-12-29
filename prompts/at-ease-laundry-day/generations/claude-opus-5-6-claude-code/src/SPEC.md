# Laundry Day: measurements everyone builds to

**Version 2, 2026-12-25 23:00. Zach: "How do the people even get out there lol? I kind of feel like it would make a lot more sense if they were like knelt down maybe?" So both giants KNEEL, in the firing position they braced in forty years ago, and the gun line is 9 m high, not 18.**

Blender units are metres, Z is up. The village square is the origin, z = 0. The gun line runs along X at y = 0, z = 9.
The story and look are in `prompt.md`. This file only fixes places and sizes, so parts built separately fit together.

## Look: how good, not a copy

Zach, 2026-12-25 23:10: "Use the drawings as reference of how good everything should look but you will need to make sure its not a 1 to 1 match because image models will change stuff through out the images. Just do your best to keep the story the focus and everything consistent."

- The six pictures in `concept/` are the bar for realism, wear, planting, light and mood. They are not blueprints. They contradict each other (paint tone, aerials, head shapes, plates, pulley, stair, size of sheet, sock and clothespin).
- This file decides. One Heron, one Ox, one house, one stair, one rope, one sock, the same in every second of the film. Nobody changes a design for a single picture.
- Fixed now: Heron pale grey-blue chalky paint with rust, two thin aerials on the back of the head, black rubber pads on the fingertips. Ox dull green with cast, riveted plates, wide flat head with one dark slit. One steep wooden outside stair from the square to the balcony, on the house's -X side. Two iron pulleys per muzzle, lying flat, 0.35 m. Sock dark red wool with a ribbed cuff and one lighter darned heel. True sizes: the sock is small beside the fingertip.
- Story first: if a detail pulls the eye away from the sock, the finger, the looks between the machines, the clothespin or the red light, make it quieter or leave it out.
- Good ideas from the pictures that stay: outside stair, round stone well, hens, blossoming fruit trees, vegetable beds, small second laundry lines between houses, moss and ivy hanging from the giants' shoulders.

## The two machines, each down on one knee

**Both are clearly humanoid (Zach, 2026-12-25 22:52: "maybe both humanoid as well?"): a head on a neck, shoulders, chest, waist, hips, two arms, two legs, human proportions pushed a little. Machines all the same: no face, no mouth, no nose, no skin-like shapes.**

| | Heron | Ox |
|---|---|---|
| Body centre on the ground | (-30, -6, 0) | (26, 7, 0) |
| Faces | +X | -X |
| Height kneeling (standing) | about 29 m (40 m) | about 25 m (34 m) |
| Build | tall, narrow, upright back, long fingers | a broad, heavy humanoid: very wide shoulders (about 17 m), deep chest, thick arms, short strong legs, head set low between the shoulders, back a little bent over its gun, thick cast armor |
| Raised knee | its left: foot (-20, 3, 0), knee about (-20.5, 3, 10.5) | its right: foot (17, 14, 0), knee about (18, 14, 9) |
| Knee on the ground | its right: knee about (-30, -9, 1.5), shin lies back to x = -40 | its left: knee about (27, 2, 2), shin lies back to x = 37 |
| Ground it covers | x -43 to -16, y -12.5 to 6 | x 13 to 40, y -2 to 19 |
| Paint | pale grey-blue, chalky, rust from the seams | dull green, dark, pitted cast surface |
| Eye | one round lens, 1.6 m across, iris of 9 blades, centre about (-26, -6, 26) | in the head (about 6 m wide), a horizontal slit 4.5 m wide, 1 m high, one 0.9 m lens on a rail inside, centre about (19.5, 7, 21.5), looking slightly down |
| Gun arm | its left: shoulder about (-28, 0, 22), elbow about (-27, 0, 9), braced against the inside of the raised knee | its left: shoulder about (24, 0, 18), elbow about (28, 0, 9), braced with a fold-down strut to the ground |
| Muzzle face | (-12, 0, 9), pointing +X | (12, 0, 9), pointing -X |
| Muzzle size | 2.4 m outside, 1.3 m bore | 2.6 m outside, 1.4 m bore, heavier brake |
| Free arm | its right, -Y side: shoulder about (-28, -12, 22), arm 26.5, hand with index finger 7 | its right, +Y side: shoulder about (24, 14, 18), arm 27, hand 6 |
| Free hand at rest | on the broken top of an old round stone tower at (-22, -22, 8.6), palm down, moss and ivy grown over the fingers | hanging, knuckles on the ground beside a house at about (12, 22, 3) |
| Special | index finger 4.8 m long in 3 joints, tapering to a worn black rubber pad 0.34 m wide, 0.29 m high, blunt round nose | palm hatch with the fuse-setter: folded inside, 2.6 m long when out, three slim jaws 25 cm long at the end |

The legs are built with real hip, knee and ankle joints and full leg lengths: in the last film of the series they stand up. Ground has grown up around knees, shins and feet: turf, walls, steps.

Both machines are jointed. Every joint is an empty with a clear name (`HER_shoulder_R`, `OX_wrist_R`, ...), parts are parented to it, and a joint turns about its real axle. Pistons have two ends that aim at each other. Nothing passes through anything, at rest or in the poses below.

## Poses

- `rest`: as in the table. Guns point at each other.
- `catch` (0:23, see `concept/3-the-catch.png`): Heron's index finger stretched out almost level, pointing to azimuth -13 degrees, 8 degrees up, top front of the rubber pad at (-18, -26, 12.8), knuckle about (-22.7, -24.9, 12.3). The sock lies over the nose of the pad, cuff on top, heel and toe hanging. Camera about 1.3 m away at (-17.4, -27.2, 12.7), 24 mm, looking up along the finger to the head.
- `place` (0:46.4): both hang the sock up. Cuff over the front rope at (-2.4, -0.755, 8.95). Heron: front of the pad at (-2.52, -0.80, 9.02), finger from -X, sloping down 25 degrees. Ox: grip point at (-2.38, -0.74, 9.06), tool from above right and behind, pin upright over the rope.
- `pin` (0:41): Heron's fingertip at about (-3, -0.9, 9.6), just above the line. Ox's jaws at about (-1.8, 0.3, 9.5) holding one wooden clothespin.

## Lines, balcony, laundry

- Two pulley lines, each a loop, at y = -0.6 and y = +0.6, z = 9.0 at the ends, 0.35 m of sag in the middle. Iron pulleys, 0.35 m, on brackets bolted to the muzzle rims. Nobody ever walks out: people stand on the balcony, clip the laundry on and pull the loop, and it travels out over the square.
- **The old woman's house** stands against the Ox: a tall narrow stone house, x = 14 to 21, y = -11 to -3.6, ridge about 11.8 m along Y, attic floor z = 7.7. Its attic door opens straight onto the balcony beside the gun. That is how people get there: up their own stairs and out of the door.
- Balcony: old wood, deck z = 7.7, x = 12.6 to 17, y = -3.6 to -1.4 along the -Y side of the gun, rail 1 m, held by beams from the house wall and lashed to the gun. Basket of clothespins on its rail at about (13.2, -2.3, 8.6).
- Red sock: a child's long sock, 21 cm foot, 25 cm leg, hand-knitted wool, darned heel in lighter red. It starts at x = 2 on the y = -0.6 line.
- Clothespin: wood with a steel spring, 8.5 cm, silver-grey from weather.
- Mint in a clay pot, in the Heron's muzzle.

## Village and land

- About 25 stone houses, slate and moss roofs, 5 to 9 m to the ridge, chimneys, shutters, lanes. Doors 2.0 m high. They grew around the kneeling giants: walls built against a shin, a lean-to under a thigh, a garden on a boot, a ladder, a swing from the gun's brace, a chimney pipe up the armor.
- Keep x = -14 to 12, y = -8 to 8 open as the square, except a well and a tree at the edge.
- Terraced green fields climb on +Y and on both X ends. A gorge with a river runs along y = -60. The valley opens towards +Y and -X, where the storm comes from. Snow-free grey mountains behind.

## Colour

Muted. The only strong colour is one red, sRGB about (176, 30, 28): the child's two socks and the light in the Ox's eye. No other red anywhere: no red flowers, roof tiles, paint or signs. Rust stays brown.
