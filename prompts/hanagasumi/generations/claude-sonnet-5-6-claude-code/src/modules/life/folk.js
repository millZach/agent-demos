// Who people are: build, age, clothes, colours.
const SKIN = [0xf4cba8, 0xeab690, 0xdda07c, 0xf8dcc4, 0xcb906c];
const HAIR = [0x1a1210, 0x24140e, 0x131014, 0x2e1c12];
const BLUSH = [0xf29c8e, 0xe88c7c, 0xd87a68, 0xf5a89c, 0xb86a54];

// kimono, pattern colour, obi, accent, pattern id
const WOMEN = [
  [0xb4252f, 0xf8dfd2, 0xd9a43c, 0x3f6a46, 1], [0x243873, 0xf4c0cf, 0xc8452f, 0xf0d070, 1], [0xeaa8ba, 0x8c2f55, 0x54356c, 0xf4d060, 7],
  [0x5b3274, 0xf3b4c2, 0xdfb862, 0xf2e2b0, 7], [0x146a66, 0xf3e6c4, 0xd25a32, 0xf6c04a, 4], [0xede0c2, 0xc23430, 0x2f4e3a, 0xe0a030, 1],
  [0xd95a24, 0xffefd8, 0x31305c, 0xffd070, 5], [0x161a38, 0xdcaa48, 0xa82c2a, 0xf0e0c0, 7], [0x5e92c0, 0xf8f4ec, 0x8c2c46, 0xf4c84a, 1],
  [0x8e1c2a, 0x221c22, 0xd2a648, 0xf0c060, 3], [0x3d7a48, 0xf6dcc8, 0x7a2a4a, 0xf4d880, 1], [0xf2b640, 0x9a2c22, 0x283a6a, 0xfff0c0, 7],
];
const MEN = [
  [0x2b3458, 0x8e9abc, 0x6e4a2c, 2], [0x47543a, 0x8c9668, 0x2a2420, 2], [0x503628, 0x9a7c5c, 0x1f2c48, 0], [0x546a80, 0x243244, 0x6a2a24, 3],
  [0x80382a, 0xe2c290, 0x29323e, 5], [0x262a34, 0x565c6c, 0x8a6a3a, 2], [0x2f4e6e, 0xc8d4e0, 0x3a2a1c, 4], [0x8c7a56, 0x56462e, 0x34241c, 2],
  [0x3a2c4a, 0x8a7a9a, 0xb08a48, 0], [0x1d4a48, 0x86b0a4, 0x2c2420, 2],
];
const CHILD = [[0xe23a26, 0xfff0d8, 0x2f6a4a, 1], [0xf4ac20, 0x902a1c, 0x2a3a6a, 5], [0x2456ac, 0xf4f0e8, 0xc8362a, 4], [0x36905a, 0xf6eabc, 0xd84a30, 1], [0xf4749a, 0xffffff, 0x7a3a8a, 1], [0x8a4ab0, 0xf8e0f0, 0xf0b030, 7]];
const HAPPI = [0x1e3466, 0x8a241c, 0x184e4e, 0x2e2a40, 0x283a5a];
const FARM = [0x4a6484, 0x82704a, 0x586c4e, 0x925a46, 0x6a5a7a, 0x3a5a6a];
const LOWER = [0x3a302c, 0x2c2e3c, 0x584834, 0x44382c, 0x262a36];
export const CANOPY = [0xc4221c, 0xd2481e, 0x6a2a7a, 0x25508a, 0xe6b83c, 0xd05a80, 0x2a7a58, 0xb81c30, 0xece0c0];

/**
 * role: woman | man | child | elder | crone | monk | worker | farmer | farmwife | drummer | gentleman
 */
export function person(r, role) {
  const skin = r.int(0, SKIN.length - 1);
  const colors = [SKIN[skin], 0x333a55, 0xf0e6d4, 0xf2ece0, r.pick(HAIR), 0x2c2a34, 0xc8a45c, 0x1c1210, 0xd8a840, 0xc9a35e, 0xb4453e, 0xf4efe4, BLUSH[skin], 0x8a3a2a, 0xffffff];
  const P = { role, colors, meta: [0, 0, r(), 0], hat: null, headScale: 1.06, stride: 0.52, stoop: 0, bounce: 1, female: false, child: false };
  const set = (i, v) => (colors[i] = v);
  if (role === 'woman' || role === 'crone') {
    const k = role === 'crone' ? [r.pick([0x6a5a6a, 0x4a5868, 0x6c5a48, 0x505a48]), 0xc8bca8, r.pick([0x33283a, 0x5a3a2a]), 0x8a9a7a, r.pick([2, 1, 5])] : r.pick(WOMEN);
    set(1, k[0]); set(2, k[1]); set(13, k[2]); set(8, k[3]); P.meta[0] = k[4];
    set(5, k[0]); set(9, 0xf4d878);
    Object.assign(P, { body: 'F', head: r.chance(0.68) ? 'bun' : 'long', scale: r.float(0.92, 0.99), stride: 0.4, female: true });
    if (role === 'crone') { Object.assign(P, { head: 'bun', scale: r.float(0.86, 0.91), stoop: 0.24, stride: 0.34, female: true }); set(4, 0x97928c); set(8, 0x6a7a6a); }
  } else if (role === 'man' || role === 'elder') {
    const k = r.pick(MEN);
    set(1, k[0]); set(2, k[1]); set(13, k[2]); P.meta[0] = k[3];
    set(3, r.pick([0xe8e2d4, 0x2a2430, 0xc8bca4]));
    Object.assign(P, { body: 'M', head: r.pick(['man', 'man', 'man', 'crop']), scale: r.float(0.99, 1.06), stride: 0.55 });
    if (role === 'elder') { Object.assign(P, { head: 'elder', scale: r.float(0.91, 0.96), stoop: 0.2, stride: 0.38 }); set(4, 0x8e8a86); }
    else if (r.chance(0.2)) P.hat = 'kasa';
  } else if (role === 'gentleman' || role === 'drummer') {
    if (role === 'drummer') { set(1, r.pick([0xb8241c, 0x1e3a78, 0xb8241c])); set(5, 0x1c1a20); set(3, 0xf2ece0); set(2, 0xf2ece0); set(11, 0xf4efe4); Object.assign(P, { head: r.pick(['man', 'crop']), hat: 'band' }); P.meta[0] = 0; }
    else { set(1, r.pick([0x1d2244, 0x602a24, 0x2c4434, 0x24242c])); set(5, r.pick([0x444a5a, 0x2a2420, 0x4a3e2c, 0x1e2236])); set(3, 0xd8d0bc); set(2, 0x8a8a9a); P.meta[0] = r.chance(0.5) ? 2 : 0; P.head = r.pick(['man', 'crop']); }
    Object.assign(P, { body: 'H', scale: r.float(0.99, 1.06), stride: 0.56 });
    set(7, 0x18141a);
  } else if (role === 'monk') {
    const saffron = r.chance(0.55);
    set(1, saffron ? 0xb85a18 : 0x2a2224); set(5, saffron ? 0xa04a14 : 0x262022); set(3, saffron ? 0x7a2a14 : 0xd8862c); set(7, saffron ? 0x5a2410 : 0x151012);
    set(4, 0xc08c74);
    set(13, saffron ? 0x6a2410 : 0xc8782a);
    Object.assign(P, { body: 'M', head: 'monk', scale: r.float(0.97, 1.03), stride: 0.46 });
  } else if (role === 'worker' || role === 'farmer' || role === 'farmwife') {
    const farm = role !== 'worker';
    set(1, r.pick(farm ? FARM : HAPPI)); set(5, r.pick(LOWER)); set(2, r.pick([0x26304a, 0x8a7a5c, 0x3a2a24])); set(3, farm ? 0xe4dac4 : 0x141a30); set(11, 0xf2ece0); set(13, r.pick([0x8a2a20, 0x2a2420, 0xc89a3c])); set(7, 0x241a18);
    P.meta[0] = farm && r.chance(0.6) ? r.pick([2, 3, 5]) : 0;
    set(8, 0xc89a3c);
    Object.assign(P, { body: 'W', head: r.pick(['man', 'crop', 'crop']), scale: r.float(0.96, 1.04), stride: 0.6 });
    if (role === 'worker') P.hat = r.pick(['band', 'band', null, 'kasa']);
    else P.hat = r.pick(['suge', 'suge', 'cloth', 'kasa']);
    if (role === 'farmwife') { Object.assign(P, { head: 'long', female: true, scale: r.float(0.9, 0.97) }); P.hat = r.pick(['suge', 'suge', 'cloth']); set(3, P.hat === 'cloth' ? r.pick([0x8a3a3a, 0x3a5a8a, 0x2c6a5a, 0xc08a3a]) : 0xe4dac4); }
  } else { // child
    const k = r.pick(CHILD);
    set(1, k[0]); set(2, k[1]); set(13, k[2]); P.meta[0] = k[3]; set(8, r.pick([0xe83a30, 0xf4c030, 0x3a7ac0]));
    set(10, 0xc0524a);
    Object.assign(P, { body: 'C', head: r.chance(0.75) ? 'child' : 'long', scale: r.float(0.6, 0.74), headScale: 1.34, stride: 0.46, child: true, bounce: 1.35 });
    if (P.head === 'long') P.headScale = 1.28;
  }
  return P;
}

export function crowdRole(r) {
  const k = r();
  return k < 0.4 ? 'woman' : k < 0.66 ? 'man' : k < 0.76 ? 'child' : k < 0.82 ? 'elder' : k < 0.86 ? 'crone' : k < 0.93 ? 'worker' : k < 0.97 ? 'gentleman' : 'monk';
}
