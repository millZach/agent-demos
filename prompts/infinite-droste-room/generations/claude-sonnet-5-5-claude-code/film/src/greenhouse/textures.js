// Every greenhouse surface, generated: baked on the GPU or painted to canvas. Nothing is loaded.
import * as THREE from 'three';
import { canvasTexture, rng } from '../common.js';
import { DESK } from '../layout.js';
import { bake } from './bake.js';

const DW = DESK.x1 - DESK.x0, DD = DESK.z1 - DESK.z0;

// ---- the desk: an old slate bench top, cracked, damp, grown with moss and lichen ---------
const DESKTOP = `
  vec2 p = uv*vec2(${DW.toFixed(1)}, ${DD.toFixed(1)});
  vec4 m = texture(uMask, uv);
  float core = m.r, wide = m.g;
  float warp = f2(p*0.9) - 0.5;
  float strata = f2(vec2(p.x*0.3 + warp*0.7, p.y*2.6 + warp*2.2));
  vec3 c = mix(vec3(0.030,0.036,0.038), vec3(0.100,0.104,0.094), smoothstep(0.32, 0.72, strata));
  vec3 agg = worley(p*13.0 + warp*3.0);
  c *= 0.78 + 0.4*smoothstep(0.42, 0.08, agg.x)*agg.z + 0.42*f2(p*7.0);
  c = mix(c, vec3(0.075,0.058,0.040), smoothstep(0.55, 0.8, f2(p*0.6 + 3.0))*0.6);   // iron staining
  float vein = pow(max(0.0, 1.0 - abs(f2(p*0.9 + warp*5.0)*2.0 - 1.0)), 26.0);
  c += vec3(0.10,0.11,0.10)*vein*0.55;
  float grit = h21(floor(p*95.0));
  c *= 1.0 + (grit - 0.5)*0.35;
  // lichen: pale rosettes with frilled margins and a few orange fruiting dots
  vec3 lw = worley(p*1.7 + vec2(f2(p*4.0), f2(p*4.0+7.0))*1.3);
  float frill = lw.x + 0.34*(f2(p*17.0) - 0.5);
  float lich = step(0.74, lw.z)*smoothstep(0.40, 0.33, frill);
  vec3 lc = mix(vec3(0.070,0.105,0.062), vec3(0.150,0.168,0.100), smoothstep(0.05, 0.36, frill));
  vec3 grain = worley(p*55.0);
  c = mix(c, lc*(0.45 + 0.7*f2(p*30.0) + 0.7*smoothstep(0.45, 0.1, grain.x)), lich*0.72);
  vec3 dot1 = worley(p*26.0);
  float fruit = lich*step(0.8, dot1.z)*smoothstep(0.3, 0.16, dot1.x);
  c = mix(c, vec3(0.45,0.17,0.02), fruit);
  // cracks: damp soil in them, a worn pale lip beside them
  c += vec3(0.04)*smoothstep(0.15, 0.4, wide)*smoothstep(0.75, 0.4, wide)*(1.0 - core);
  c *= 1.0 - 0.45*smoothstep(0.35, 0.9, wide);
  vec3 soil = vec3(0.010,0.008,0.004)*(0.4 + 1.4*f2(p*34.0));
  c = mix(c, soil, smoothstep(0.25, 0.75, core));
  float moss = smoothstep(0.30, 0.62, m.b + (f2(p*8.0) - 0.5)*0.75);
  vec3 tw = worley(p*34.0);
  float tuft = (1.0 - tw.x)*0.6 + f2(p*40.0)*0.5;
  vec3 green = mix(vec3(0.006,0.022,0.004), vec3(0.060,0.135,0.012), smoothstep(0.30, 0.85, tuft));
  green = mix(green, vec3(0.15,0.17,0.018), smoothstep(0.55, 0.8, f2(p*3.5 + 3.0))*0.65*tuft);
  c = mix(c, green, moss);
  float wet = smoothstep(0.50, 0.60, f2(p*0.62 + 11.0))*(1.0 - moss)*(1.0 - lich);
  c *= 1.0 - 0.45*wet;
  albedo = c;
  height = 0.5 + 0.16*(strata - 0.5) + 0.07*(0.5 - agg.x) + 0.05*grit - 0.30*smoothstep(0.1, 0.8, core) - 0.10*wide
    + moss*(0.10 + 0.22*tuft) + lich*(0.05 + 0.03*f2(p*30.0)) + vein*0.02;
  height = mix(height, 0.48 - 0.30*core, wet*0.85);
  rough = mix(mix(0.40 + 0.28*f2(p*5.0), 0.045, wet), 0.93, moss);
  rough = mix(rough, 0.22, smoothstep(0.5, 0.95, core));
  metal = 0.0;
  // foxfire deep in some of the cracks, and a few glowing specks in the moss
  float lit = smoothstep(0.46, 0.68, f2(p*0.85 + 31.0));
  emit = vec3(0.02, 0.62, 0.40)*smoothstep(0.72, 1.0, core)*lit*(0.25 + 0.75*smoothstep(0.35, 0.75, f2(p*9.0)))
       + vec3(0.25, 1.0, 0.65)*step(0.988, h21(floor(p*48.0)))*moss*lit;`;

// fine pitting laid over the desk and stones so close views stay crisp
const GRAIN = `
  vec3 a = pworley(uv*48.0, vec2(48.0)), b = pworley(uv*17.0 + 0.3, vec2(17.0));
  float pit = smoothstep(0.32, 0.05, a.x)*step(0.45, a.z);
  height = pf(uv*24.0, vec2(24.0))*0.55 - pit*0.4 + smoothstep(0.5, 0.1, b.x)*0.2;
  albedo = vec3(1.0); rough = 0.5;`;

// ---- wet brick paving, herringbone, moss in the joints (tiles every 8 units) ---------------
const FLOOR = `
  vec2 p = uv*16.0;
  vec2 i = floor(p), f = fract(p);
  float k = mod(i.x - i.y, 4.0);
  vec2 id, local, size;
  if (k < 0.5) { id = i; local = f; size = vec2(2.0,1.0); }
  else if (k < 1.5) { id = i - vec2(1.0,0.0); local = f + vec2(1.0,0.0); size = vec2(2.0,1.0); }
  else if (k > 2.5) { id = i; local = f; size = vec2(1.0,2.0); }
  else { id = i - vec2(0.0,1.0); local = f + vec2(0.0,1.0); size = vec2(1.0,2.0); }
  id = mod(id, 16.0);
  float j = h21(id), j2 = h21(id + 7.3);
  float edge = min(min(local.x, size.x - local.x), min(local.y, size.y - local.y));
  float ragged = edge + (pf(uv*80.0, vec2(80.0)) - 0.5)*0.09;
  float joint = smoothstep(0.075, 0.03, ragged);
  vec3 brick = mix(vec3(0.060,0.020,0.011), vec3(0.135,0.055,0.026), j);
  if (j2 > 0.78) brick = vec3(0.045,0.040,0.042)*(0.8 + j);
  vec3 s = pworley(uv*170.0, vec2(170.0));
  brick *= 0.7 + 0.6*pf(uv*40.0, vec2(40.0));
  brick *= 1.0 - 0.45*smoothstep(0.3, 0.1, s.x)*step(0.8, s.z);
  brick += vec3(0.10,0.07,0.05)*smoothstep(0.25, 0.05, s.x)*step(0.93, s.z);
  vec3 soil = vec3(0.010,0.009,0.005);
  float moss = smoothstep(0.44, 0.66, pf(uv*9.0, vec2(9.0)) + joint*0.17 - 0.06);
  float tuft = pf(uv*130.0, vec2(130.0));
  vec3 green = mix(vec3(0.005,0.018,0.004), vec3(0.055,0.12,0.012), smoothstep(0.35, 0.8, tuft));
  vec3 c = mix(brick, soil, joint);
  float m = moss*(0.35 + 0.65*max(joint, smoothstep(0.3, 0.05, edge)));
  c = mix(c, green, m);
  albedo = c;
  height = 0.55 + 0.20*smoothstep(0.0, 0.2, ragged) - 0.35*joint + 0.10*pf(uv*28.0, vec2(28.0)) - 0.06*smoothstep(0.3, 0.1, s.x) + m*0.2*tuft + j*0.05;
  rough = mix(mix(0.30 + 0.30*pf(uv*20.0, vec2(20.0)), 0.55, joint), 0.95, m);
  metal = 0.0;`;

// ---- bark: ridged, furrowed, mossy in the furrows ------------------------------------------
const BARK = `
  vec2 w = vec2(pf(uv*vec2(6.0,4.0), vec2(6.0,4.0)), pf(uv*vec2(6.0,4.0) + 3.0, vec2(6.0,4.0))) - 0.5;
  vec3 a = pworley(vec2(uv.x*11.0, uv.y*3.0) + w*vec2(1.6, 0.7), vec2(11.0, 3.0));
  vec3 b = pworley(vec2(uv.x*34.0, uv.y*13.0) + w*4.0, vec2(34.0, 13.0));
  float ridge = smoothstep(0.02, 0.45, a.y - a.x);
  float crack = smoothstep(0.02, 0.2, b.y - b.x);
  float fine = pf(vec2(uv.x*90.0, uv.y*22.0), vec2(90.0, 22.0));
  vec3 c = mix(vec3(0.010,0.007,0.005), vec3(0.095,0.068,0.046), ridge*(0.45 + 0.55*crack));
  c = mix(c, vec3(0.11,0.10,0.085), smoothstep(0.55, 0.8, pf(uv*vec2(8.0,8.0)+5.0, vec2(8.0)))*ridge*0.7);
  c *= 0.65 + 0.7*fine;
  float moss = smoothstep(0.52, 0.7, pf(uv*vec2(5.0,5.0) + 9.0, vec2(5.0)) + (1.0-ridge)*0.12);
  c = mix(c, mix(vec3(0.007,0.026,0.004), vec3(0.06,0.12,0.012), pf(uv*60.0, vec2(60.0))), moss);
  albedo = c; height = ridge*0.7 + crack*0.18 + fine*0.15 + moss*0.12; rough = mix(0.62 + 0.2*fine, 0.95, moss); metal = 0.0;`;

// ---- painted iron gone to verdigris and rust -------------------------------------------------
const IRON = `
  float a = pf(uv*7.0, vec2(7.0)), b = pf(uv*23.0 + 3.0, vec2(23.0)), f = pf(uv*110.0, vec2(110.0));
  float verd = smoothstep(0.52, 0.68, a + (b - 0.5)*0.5);
  float rust = smoothstep(0.62, 0.74, pf(uv*11.0 + 17.0, vec2(11.0)) + (f - 0.5)*0.35);
  vec3 c = vec3(0.030,0.044,0.042)*(0.75 + 0.5*b);
  c = mix(c, vec3(0.055,0.155,0.115)*(0.6 + 0.8*f), verd*0.85);
  c = mix(c, vec3(0.17,0.060,0.016)*(0.4 + 1.2*f), rust);
  float run = pn(vec2(uv.x*60.0, uv.y*3.0), vec2(60.0, 3.0));
  c *= 0.82 + 0.36*run;
  albedo = c; height = f*0.18 + verd*0.2 + rust*0.25;
  rough = mix(mix(0.30 + 0.18*b, 0.72, verd), 0.9, rust);
  metal = mix(mix(0.85, 0.25, verd), 0.15, rust);`;

// ---- hand-thrown terracotta with salt bloom and algae ----------------------------------------
const TERRACOTTA = `
  vec3 a = pworley(uv*vec2(110.0, 44.0), vec2(110.0, 44.0));
  float f = pf(uv*vec2(9.0, 5.0), vec2(9.0, 5.0));
  vec3 c = vec3(0.30,0.105,0.047)*(0.65 + 0.7*f);
  c *= 0.93 + 0.14*pn(vec2(uv.x*3.0, uv.y*90.0), vec2(3.0, 90.0));           // throwing rings
  float salt = smoothstep(0.52, 0.76, pf(uv*vec2(13.0, 9.0) + 2.0, vec2(13.0, 9.0)) + uv.y*0.14 - 0.07);
  c = mix(c, vec3(0.55,0.45,0.36), salt*0.55);
  float algae = smoothstep(0.50, 0.70, pf(uv*vec2(7.0, 6.0) + 11.0, vec2(7.0, 6.0)) + (0.45 - uv.y)*0.45);
  c = mix(c, vec3(0.030,0.070,0.018)*(0.5 + pf(uv*vec2(70.0,30.0), vec2(70.0,30.0))), algae);
  c *= 1.0 - 0.3*step(0.82, a.z)*smoothstep(0.4, 0.15, a.x);
  albedo = c;
  height = pn(uv*vec2(200.0, 80.0), vec2(200.0, 80.0))*0.25 + f*0.3 + pn(vec2(uv.x*3.0, uv.y*90.0), vec2(3.0, 90.0))*0.12 + algae*0.1;
  rough = mix(0.82, 0.62, algae); metal = 0.0;`;

// ---- dark river stone -----------------------------------------------------------------------
const STONE = `
  vec2 w = vec2(pf(uv*5.0, vec2(5.0)), pf(uv*5.0 + 4.0, vec2(5.0))) - 0.5;
  float base = pf(uv*6.0 + w*2.0, vec2(6.0));
  vec3 c = mix(vec3(0.028,0.038,0.040), vec3(0.14,0.155,0.145), smoothstep(0.3, 0.75, base));
  float q = pow(max(0.0, 1.0 - abs(pf(uv*3.0 + w*3.0, vec2(3.0))*2.0 - 1.0)), 30.0);
  c = mix(c, vec3(0.36,0.40,0.37), q*0.8);
  vec3 s = pworley(uv*95.0, vec2(95.0));
  c = mix(c, vec3(0.22,0.24,0.2), smoothstep(0.3, 0.1, s.x)*step(0.86, s.z));
  c *= 0.75 + 0.5*pf(uv*55.0, vec2(55.0));
  albedo = c; height = base*0.4 + pf(uv*70.0, vec2(70.0))*0.2 - smoothstep(0.3, 0.1, s.x)*step(0.9, s.z)*0.15;
  rough = 0.16 + 0.34*smoothstep(0.35, 0.7, pf(uv*9.0 + 2.0, vec2(9.0))); metal = 0.0;`;

// ---- leaves: four kinds side by side (heart, strap, broad, fern pinna) ------------------------
const LEAVES = `
  float kind = floor(uv.x*4.0);
  float x = fract(uv.x*4.0)*2.0 - 1.0, y = uv.y;
  float ax = abs(x);
  float mott = f2(vec2(x*3.0 + kind*7.0, y*6.0));
  float fine = f2(vec2(x*24.0, y*48.0) + kind*3.0);
  float midW = 0.030*(1.0 - y) + 0.008;
  float mid = smoothstep(midW, midW*0.35, ax);
  float lat = 0.0, net = 0.0;
  vec3 deep, lite, veinCol; float gloss = 0.34;
  vec3 w = worley(vec2(x*15.0, y*30.0) + kind*11.0 + (f2(vec2(x*7.0, y*14.0)) - 0.5)*1.4);
  net = smoothstep(0.10, 0.02, w.y - w.x);
  if (kind < 0.5) {          // heart-shaped climber, silver marbled
    float s = y - ax*0.50 - x*x*0.20 + (f2(vec2(x*3.0, y*3.0)) - 0.5)*0.05;
    float d = abs(fract(s/0.145 + 0.2) - 0.5)*0.145;
    lat = smoothstep(0.013, 0.003, d)*smoothstep(1.0, 0.25, ax);
    deep = vec3(0.010,0.060,0.020); lite = vec3(0.065,0.200,0.035); veinCol = vec3(0.20,0.36,0.10);
  } else if (kind < 1.5) {   // strap leaf with parallel nerves
    float d = abs(fract(x*5.0 + 0.5) - 0.5)/5.0;
    lat = smoothstep(0.018, 0.004, d)*0.7;
    net *= 0.3;
    deep = vec3(0.012,0.068,0.020); lite = vec3(0.085,0.210,0.042); veinCol = vec3(0.17,0.30,0.08); gloss = 0.28;
  } else if (kind < 2.5) {   // broad tropical blade, bold ribs
    float s = y - ax*0.34 - x*x*0.10;
    float d = abs(fract(s/0.105) - 0.5)*0.105;
    lat = smoothstep(0.012, 0.002, d)*smoothstep(1.02, 0.5, ax);
    deep = vec3(0.007,0.040,0.019); lite = vec3(0.030,0.130,0.045); veinCol = vec3(0.12,0.27,0.11); gloss = 0.30;
    midW *= 1.6; mid = smoothstep(midW, midW*0.35, ax);
  } else {                   // fern pinna, side veinlets and rows of spore dots
    float s = y - ax*0.12;
    float d = abs(fract(s/0.062) - 0.5)*0.062;
    lat = smoothstep(0.010, 0.002, d)*smoothstep(1.0, 0.55, ax);
    deep = vec3(0.014,0.082,0.022); lite = vec3(0.080,0.235,0.045); veinCol = vec3(0.19,0.37,0.10);
    midW = 0.07*(1.0 - y) + 0.02; mid = smoothstep(midW, midW*0.3, ax);
  }
  vec3 c = mix(deep, lite, smoothstep(0.30, 0.72, mott));
  c *= 0.80 + 0.40*fine;
  if (kind < 0.5) {
    float silver = smoothstep(0.56, 0.68, f2(vec2(x*4.2 + 3.0, y*7.5)));
    c = mix(c, vec3(0.19,0.30,0.18), silver*0.65*(1.0 - mid));
  }
  c = mix(c, veinCol, clamp(mid + lat*0.75 + net*0.16, 0.0, 1.0));
  float rim = smoothstep(0.82, 1.0, ax);
  c = mix(c, c*vec3(1.5,1.25,0.55), rim*0.45);
  float bite = smoothstep(0.74, 0.80, f2(vec2(x*5.0 + kind*13.0, y*9.0)));    // brown age spots
  c = mix(c, vec3(0.090,0.050,0.012), bite*0.55);
  albedo = c;
  float spore = 0.0;
  if (kind > 2.5) { vec2 g = vec2((ax - 0.46)*0.5, fract(y/0.062) - 0.5)*vec2(1.0, 0.062); spore = smoothstep(0.016, 0.007, length(g)); albedo = mix(albedo, vec3(0.20,0.11,0.02), spore*0.8); }
  height = 0.5 + mid*0.22 + lat*0.10 - net*0.035 + fine*0.05 - x*x*0.05;
  rough = gloss + 0.18*fine + 0.2*bite - 0.06*mott;
  metal = 0.0;
  emit = veinCol*(mid*0.5 + lat*0.55 + net*0.12) + vec3(0.05,0.30,0.20)*rim*0.35 + vec3(0.20,0.60,0.40)*spore;`;

// ---- petals: a 4x4 sheet. rows: moth orchid, cattleya, ghost orchid, water lily and others ------
const PETALS = `
  vec2 cell = floor(uv*4.0);
  vec2 q = fract(uv*4.0);
  float x = q.x*2.0 - 1.0, y = q.y, ax = abs(x);
  float part = cell.x, sp = cell.y;
  // veins fan out from the claw: follow the angle seen from just below the base
  float ang = atan(x*0.55, y + 0.12);
  float wob = (f2(vec2(x*3.0, y*5.0) + cell*3.0) - 0.5);
  float v1 = pow(max(0.0, cos((ang + wob*0.10)*31.0)), 9.0);
  float v2 = pow(max(0.0, cos((ang + wob*0.20)*83.0 + 1.3)), 14.0)*smoothstep(0.2, 0.6, y);
  float veins = clamp(v1*(1.0 - y*0.55) + v2*0.45, 0.0, 1.0);
  vec3 w = worley(vec2(x*22.0, y*40.0) + cell*9.0);
  float cells = 1.0 - smoothstep(0.0, 0.5, w.x);
  float spots = 0.0;
  { vec3 s = worley(vec2(x*9.0, y*15.0) + cell*5.0); spots = smoothstep(0.30, 0.14, s.x)*step(0.55, s.z); }
  vec3 c = vec3(0.8), veinC = vec3(0.4), glowC = vec3(0.0);
  if (sp < 0.5) {                                   // moth orchid: blush white, magenta lip
    if (part < 1.5) {
      c = mix(vec3(0.86,0.80,0.78), vec3(0.80,0.42,0.58), smoothstep(0.35, 1.0, ax)*0.65 + smoothstep(0.55, 0.0, y)*0.45);
      veinC = vec3(0.62,0.10,0.30);
      c = mix(c, veinC, veins*0.52);
      c = mix(c, vec3(0.45,0.015,0.14), spots*smoothstep(0.48, 0.08, y)*(part < 0.5 ? 0.9 : 0.55));
      glowC = vec3(0.20,0.08,0.14)*(veins*0.5 + smoothstep(0.35, 0.0, y));
    } else if (part < 2.5) {
      c = mix(vec3(0.46,0.004,0.12), vec3(0.72,0.03,0.30), smoothstep(0.35, 0.9, y));
      c = mix(c, vec3(0.9,0.55,0.03), smoothstep(0.38, 0.12, y));
      c = mix(c, vec3(0.30,0.0,0.03), pow(max(0.0, cos(x*28.0)), 6.0)*smoothstep(0.55, 0.15, y)*0.85);
      c = mix(c, vec3(0.9,0.75,0.78), smoothstep(0.72, 1.0, ax)*smoothstep(0.4, 0.7, y)*0.6);
      c = mix(c, vec3(0.2,0.0,0.05), spots*0.6*smoothstep(0.6, 0.2, y));
      glowC = c*0.35;
    } else {
      c = mix(vec3(0.85,0.82,0.74), vec3(0.75,0.35,0.5), smoothstep(0.4, 0.0, y)*0.7);
      c = mix(c, vec3(0.85,0.6,0.05), smoothstep(0.82, 0.92, y));
    }
  } else if (sp < 1.5) {                            // cattleya: lavender, frilled purple lip with a gold throat
    c = mix(vec3(0.56,0.38,0.80), vec3(0.28,0.10,0.55), smoothstep(0.25, 1.0, ax)*0.75 + smoothstep(0.55, 1.0, y)*0.35);
    c = mix(c, vec3(0.80,0.68,0.92), smoothstep(0.35, 0.0, ax)*smoothstep(0.7, 0.0, y)*0.6);
    veinC = vec3(0.20,0.04,0.38);
    c = mix(c, veinC, veins*0.5);
    glowC = vec3(0.10,0.05,0.20)*(0.3 + veins);
    if (part > 1.5 && part < 2.5) {
      c = mix(vec3(0.32,0.015,0.42), vec3(0.62,0.20,0.72), smoothstep(0.9, 1.0, y) + smoothstep(0.7, 1.0, ax)*0.6);
      float throat = smoothstep(0.55, 0.18, y + ax*0.35);
      c = mix(c, vec3(0.92,0.62,0.04), throat);
      c = mix(c, vec3(0.95,0.9,0.8), smoothstep(0.10, 0.0, abs(y + ax*0.35 - 0.52))*0.8);
      c = mix(c, vec3(0.24,0.0,0.18), veins*0.7*(0.35 + throat*0.65));
      glowC = c*0.25 + vec3(0.5,0.3,0.0)*throat*0.5;
    }
    if (part > 2.5) { c = vec3(0.82,0.76,0.86); glowC = vec3(0.0); }
  } else if (sp < 2.5) {                            // ghost orchid: pale, its veins alight
    c = mix(vec3(0.62,0.82,0.72), vec3(0.28,0.60,0.54), smoothstep(0.2, 1.0, ax)*0.8);
    c = mix(c, vec3(0.85,0.95,0.82), smoothstep(0.6, 0.0, y)*0.6);
    veinC = vec3(0.10,0.55,0.45);
    c = mix(c, veinC, veins*0.35);
    glowC = vec3(0.10,0.85,0.62)*(veins*0.9 + smoothstep(0.45, 0.0, y)*0.5) + vec3(0.03,0.12,0.10);
    if (part > 1.5 && part < 2.5) { c = mix(vec3(0.82,0.95,0.75), vec3(0.45,0.82,0.62), y); c = mix(c, veinC, veins*0.4); glowC = vec3(0.2,0.9,0.55)*(0.25 + veins*0.7); }
    if (part > 2.5) { c = vec3(0.75,0.9,0.7); glowC = vec3(0.2,0.8,0.5)*smoothstep(0.7, 1.0, y); }
  } else {
    if (part < 0.5) {                               // water lily
      c = mix(vec3(0.90,0.90,0.78), vec3(0.78,0.26,0.50), smoothstep(0.45, 1.0, y));
      c = mix(c, vec3(0.65,0.20,0.42), veins*0.3);
      glowC = vec3(0.45,0.30,0.30)*smoothstep(0.75, 0.0, y) + vec3(0.12,0.04,0.10);
    } else if (part < 1.5) {                        // pitcher: mottled green and wine
      float mot = smoothstep(0.45, 0.62, f2(vec2(x*7.0, y*14.0)));
      c = mix(vec3(0.22,0.34,0.05), vec3(0.22,0.016,0.035), clamp(mot*0.8 + smoothstep(0.55, 0.95, y)*0.7 + pow(max(0.0, cos(x*38.0)), 6.0)*0.5, 0.0, 1.0));
      veins = pow(max(0.0, cos(x*38.0)), 8.0);
      glowC = vec3(0.0);
    } else if (part < 2.5) {                        // flytrap: green outside, red mouth
      c = mix(vec3(0.16,0.30,0.04), vec3(0.42,0.012,0.02), smoothstep(0.78, 0.35, ax)*smoothstep(0.05, 0.2, y));
      c = mix(c, vec3(0.55,0.05,0.05), spots*0.4);
      glowC = c*0.04;
    } else {                                        // young bud and sheath
      c = mix(vec3(0.08,0.20,0.04), vec3(0.32,0.40,0.12), y);
      c = mix(c, vec3(0.30,0.08,0.10), smoothstep(0.65, 1.0, y)*0.6 + veins*0.3);
    }
  }
  c *= 0.93 + 0.12*cells;
  c *= 0.95 + 0.10*f2(vec2(x*8.0, y*12.0) + cell);
  albedo = c;
  height = 0.5 + veins*0.12 + cells*0.04 + wob*0.15 - ax*ax*0.05;
  rough = 0.42 - 0.12*cells + 0.1*wob;
  metal = 0.0;
  emit = glowC;`;

// ---- raindrops and runs for the glazing: height -> normal, mask in roughness -------------------
const DROPS = `
  float h = 0.0, mask = 0.0;
  for (int k = 0; k < 3; k++) {
    float n = k == 0 ? 11.0 : k == 1 ? 27.0 : 71.0;
    vec3 w = pworley(uv*n + float(k)*0.37, vec2(n));
    float r = (0.14 + 0.26*w.z)*step(k == 2 ? 0.35 : 0.52, w.z);
    float d = w.x*(1.0 + (pn(uv*n*3.0, vec2(n*3.0)) - 0.5)*0.35);
    float drop = r > 0.0 ? sqrt(max(0.0, 1.0 - d*d/(r*r))) : 0.0;
    h = max(h, drop*r*(k == 0 ? 1.0 : 0.7));
    mask = max(mask, smoothstep(0.0, 0.25, drop));
  }
  // fine mist beading
  float fog = smoothstep(0.35, 0.7, pf(uv*5.0, vec2(5.0)));
  albedo = vec3(mask); height = h; rough = clamp(mask*0.75 + 0.02 + fog*0.2, 0.0, 1.0); metal = 0.0;`;

// ---- leaded glass for the lamp shade: u runs round, v from crown (0) to rim (1) ----------------
const LEADED = `
  vec2 p = vec2(uv.x*8.0, uv.y);
  float seg = floor(p.x);
  vec2 q = vec2(fract(p.x) - 0.5, uv.y);
  // background: opalescent amber panes
  vec3 w = pworley(vec2(uv.x*48.0, uv.y*13.0), vec2(48.0, 13.0));
  float lead = smoothstep(0.09, 0.04, w.y - w.x);
  vec3 glassC = mix(vec3(0.75,0.36,0.04), vec3(0.95,0.68,0.22), w.z);
  if (w.z > 0.78) glassC = vec3(0.80,0.18,0.03);
  // a flower in each segment, leaves between them
  vec2 fc = vec2(q.x*2.1, (q.y - 0.66)*3.4);
  float a = atan(fc.y, fc.x) + seg*0.7, r = length(fc);
  float petals = 0.50 + 0.20*cos(a*5.0);
  if (r < petals) {
    float pid = floor((a/6.2831853 + 0.5)*5.0 + 0.5);
    glassC = mix(vec3(0.72,0.04,0.14), vec3(0.95,0.30,0.26), h21(vec2(pid, seg)));
    if (mod(seg, 2.0) > 0.5) glassC = mix(vec3(0.32,0.07,0.55), vec3(0.62,0.28,0.80), h21(vec2(pid, seg)));
    lead = max(smoothstep(0.045, 0.015, abs(fract((a/6.2831853)*5.0 + 0.5) - 0.5)*r), smoothstep(0.05, 0.02, abs(r - petals)));
  }
  if (r < 0.17) { glassC = vec3(1.0,0.78,0.15); lead = smoothstep(0.035, 0.012, abs(r - 0.17)); }
  float lx = abs(q.x) - 0.40, ly = q.y - 0.52;
  vec2 lf = mat2(0.8,-0.6,0.6,0.8)*vec2(lx*2.4, ly*2.2);
  float leaf = length(vec2(lf.x*2.2, lf.y));
  if (leaf < 0.42 && r >= petals) {
    glassC = mix(vec3(0.02,0.30,0.10), vec3(0.26,0.55,0.12), h21(vec2(seg, floor(lf.y*5.0))));
    lead = max(smoothstep(0.05, 0.02, abs(leaf - 0.42)), smoothstep(0.03, 0.01, abs(lf.x)));
  }
  // border of square-cut jewels at the rim, copper cap at the crown
  if (uv.y > 0.88) {
    vec2 g = vec2(fract(uv.x*40.0), (uv.y - 0.88)/0.12);
    float e = min(min(g.x, 1.0 - g.x)*0.45, min(g.y, 1.0 - g.y));
    glassC = mod(floor(uv.x*40.0), 2.0) < 0.5 ? vec3(0.03,0.30,0.22) : vec3(0.85,0.45,0.05);
    lead = smoothstep(0.09, 0.04, e);
  }
  if (uv.y < 0.10) { glassC = vec3(0.10,0.30,0.12); lead = smoothstep(0.06, 0.02, abs(fract(uv.x*24.0) - 0.5)*0.4) + smoothstep(0.012, 0.004, abs(uv.y - 0.095)); }
  float streak = pf(vec2(uv.x*40.0, uv.y*14.0), vec2(40.0, 14.0));
  glassC *= 0.65 + 0.7*streak;
  lead = clamp(lead, 0.0, 1.0);
  albedo = mix(glassC*0.45, vec3(0.045,0.040,0.032), lead);
  height = mix(0.45 + 0.1*streak, 0.8, lead);
  rough = mix(0.12 + 0.15*streak, 0.5, lead);
  metal = lead*0.85;
  float hot = 1.0 - smoothstep(0.1, 0.95, abs(uv.y - 0.62));
  emit = glassC*(1.0 - lead)*(0.35 + 0.65*hot);`;

// ---- night sky over the garden, equirectangular --------------------------------------------
const SKY = `
  float lon = (uv.x - 0.5)*6.2831853, lat = (uv.y - 0.5)*3.14159265;
  vec3 d = vec3(cos(lat)*sin(lon), sin(lat), -cos(lat)*cos(lon));
  float h = d.y;
  vec3 c = mix(vec3(0.030,0.105,0.135), vec3(0.008,0.022,0.072), smoothstep(0.0, 0.45, h));
  vec3 moon = normalize(vec3(0.32,0.30,-0.9));
  float m = max(dot(d, moon), 0.0);
  float cl = fbm(d*vec3(2.2,5.0,2.2) + fbm(d*3.1)*1.4);
  float body = smoothstep(0.46, 0.78, cl)*smoothstep(-0.02, 0.18, h);
  c = mix(c, vec3(0.030,0.058,0.098) + vec3(0.16,0.27,0.40)*pow(m, 14.0), body*0.85);
  c += vec3(0.12,0.22,0.32)*pow(m, 40.0) + vec3(0.024,0.058,0.095)*pow(m, 5.0);
  c += vec3(0.30,0.45,0.60)*body*smoothstep(0.62, 0.5, cl)*pow(m, 18.0);
  float star = pow(vnoise(d*190.0), 34.0)*2.2 + pow(vnoise(d*90.0 + 5.0), 44.0)*3.5;
  c += vec3(0.7,0.82,1.0)*star*(1.0 - body)*smoothstep(0.02, 0.25, h);
  // far tree line and nearer crowns, with mist between
  float az = atan(d.x, -d.z);
  float far = 0.055 + (fbm(vec3(az*9.0, 1.0, 0.0)) - 0.5)*0.16 + (fbm(vec3(az*60.0, 7.0, 0.0)) - 0.5)*0.045;
  c = mix(c, vec3(0.012,0.046,0.058)*(0.7 + 0.6*fbm(d*60.0)), smoothstep(far + 0.004, far - 0.004, h));
  c += vec3(0.030,0.095,0.110)*exp(-pow((h + 0.005)*22.0, 2.0));
  // a house across the garden, two windows still lit
  vec2 hp = vec2(az + 0.62, h - 0.005);
  float house = step(abs(hp.x), 0.07)*step(hp.y, 0.045 - abs(hp.x)*0.35)*step(-0.05, hp.y);
  c = mix(c, vec3(0.002,0.006,0.009), house);
  for (int k = 0; k < 3; k++) {
    vec2 wp = hp - vec2(-0.035 + float(k)*0.032, k == 1 ? -0.008 : 0.002);
    float win = step(abs(wp.x), 0.0065)*step(abs(wp.y), 0.0085)*step(0.0009, abs(wp.x))*step(0.0009, abs(wp.y));
    c += vec3(0.85,0.44,0.12)*win*(k == 2 ? 0.35 : 1.0);
  }
  c = mix(c, vec3(0.002,0.008,0.008), smoothstep(-0.05, -0.22, h));
  albedo = c;`;

/** Cracks in the desk slab and the moss that has taken them: shared by texture, relief and planting. */
export function deskField() {
  const W = 1024, H = Math.round((1024 * DD) / DW);
  const core = new Float32Array(W * H), wide = new Float32Array(W * H), moss = new Float32Array(W * H);
  const R = rng(911);
  const rr = (a, b) => a + R() * (b - a);
  const px = W / DW;
  const stamp = (x0, z0, x1, z1, w0, w1) => {
    const reach = Math.max(w0, w1) * 5 + 0.04;
    const ax = Math.max(0, Math.floor((Math.min(x0, x1) - reach - DESK.x0) * px)), bx = Math.min(W - 1, Math.ceil((Math.max(x0, x1) + reach - DESK.x0) * px));
    const az = Math.max(0, Math.floor((Math.min(z0, z1) - reach - DESK.z0) * px)), bz = Math.min(H - 1, Math.ceil((Math.max(z0, z1) + reach - DESK.z0) * px));
    const dx = x1 - x0, dz = z1 - z0, L = dx * dx + dz * dz || 1;
    for (let j = az; j <= bz; j++) {
      for (let i = ax; i <= bx; i++) {
        const x = DESK.x0 + (i + 0.5) / px, z = DESK.z0 + (j + 0.5) / px;
        const t = Math.max(0, Math.min(1, ((x - x0) * dx + (z - z0) * dz) / L));
        const d = Math.hypot(x - x0 - dx * t, z - z0 - dz * t), w = w0 + (w1 - w0) * t;
        const k = j * W + i;
        const c = 1 - Math.max(0, Math.min(1, (d - w * 0.45) / (w * 0.9 + 0.004)));
        if (c > core[k]) core[k] = c;
        const g = Math.max(0, 1 - d / (w * 5 + 0.03));
        if (g > wide[k]) wide[k] = g;
      }
    }
  };
  const paths = [];
  const walk = (x, z, a, w, n, depth) => {
    const pts = [[x, z]];
    for (let i = 0; i < n; i++) {
      a += rr(-0.55, 0.55);
      const step = rr(0.12, 0.34);
      const nx = x + Math.cos(a) * step, nz = z + Math.sin(a) * step;
      const k = 1 - i / n;
      stamp(x, z, nx, nz, w * (0.35 + 0.65 * k) * rr(0.7, 1.35), w * (0.35 + 0.65 * (1 - (i + 1) / n)));
      x = nx; z = nz; pts.push([x, z]);
      if (depth > 0 && R() < 0.2) walk(x, z, a + (R() < 0.5 ? -1 : 1) * rr(0.6, 1.3), w * 0.55, Math.floor(n * 0.45), depth - 1);
      if (x < DESK.x0 || x > DESK.x1 || z < DESK.z0 || z > DESK.z1) break;
    }
    paths.push({ pts, w });
  };
  // great splits running in from the edges, as the prompt asks: the stone has cracked open
  for (const [x, z, a, w, n] of [
    [-9, 1.4, 0.15, 0.085, 17], [-9, 4.4, -0.25, 0.06, 14], [9, 0.4, 3.0, 0.09, 18], [9, 4.1, 3.4, 0.065, 15],
    [-5.6, 5.4, -1.35, 0.075, 13], [2.4, 5.4, -1.75, 0.062, 12], [6.1, -2.6, 1.9, 0.07, 13], [-2.7, -2.6, 1.25, 0.065, 12],
    [-7.8, -2.6, 1.0, 0.05, 11], [4.4, 5.4, -1.2, 0.05, 10],
  ]) walk(x, z, a, w, n, 2);
  for (let i = 0; i < 26; i++) walk(rr(DESK.x0, DESK.x1), rr(DESK.z0, DESK.z1), rr(0, 6.28), rr(0.012, 0.028), 6, 1);
  // moss: pads in the corners and along the splits
  const blob = (x, z, r, k) => {
    const ax = Math.max(0, Math.floor((x - r - DESK.x0) * px)), bx = Math.min(W - 1, Math.ceil((x + r - DESK.x0) * px));
    const az = Math.max(0, Math.floor((z - r - DESK.z0) * px)), bz = Math.min(H - 1, Math.ceil((z + r - DESK.z0) * px));
    for (let j = az; j <= bz; j++) {
      for (let i = ax; i <= bx; i++) {
        const d = Math.hypot(DESK.x0 + (i + 0.5) / px - x, DESK.z0 + (j + 0.5) / px - z) / r;
        if (d < 1) { const m = j * W + i; moss[m] = Math.min(1, moss[m] + k * (1 - d * d)); }
      }
    }
  };
  for (const { pts, w } of paths) for (const [x, z] of pts) if (R() < 0.55) blob(x + rr(-0.12, 0.12), z + rr(-0.12, 0.12), rr(0.12, 0.34) * (w > 0.04 ? 1.5 : 0.9), rr(0.45, 0.95));
  for (const [x, z, r] of [[-8.4, 5.0, 1.5], [-8.7, -1.9, 1.7], [8.5, 4.9, 1.4], [8.4, -1.8, 1.8], [-6.4, 0.2, 1.2], [5.9, 1.2, 0.9], [-1.4, -1.8, 1.4], [2.1, -2.0, 1.1], [-3.9, 1.5, 0.8], [3.0, 4.7, 0.8], [-0.4, 4.3, 0.55]]) {
    for (let i = 0; i < 16; i++) blob(x + rr(-r, r) * 0.7, z + rr(-r, r) * 0.45, rr(0.2, 0.55), rr(0.4, 0.9));
  }
  const bytes = new Uint8Array(W * H * 4);
  for (let k = 0; k < W * H; k++) {
    bytes[k * 4] = core[k] * 255; bytes[k * 4 + 1] = wide[k] * 255; bytes[k * 4 + 2] = moss[k] * 255; bytes[k * 4 + 3] = 255;
  }
  const mask = new THREE.DataTexture(bytes, W, H);
  mask.magFilter = THREE.LinearFilter; mask.minFilter = THREE.LinearFilter;
  mask.needsUpdate = true;
  const sample = (arr, x, z) => {
    const i = Math.max(0, Math.min(W - 1, Math.floor((x - DESK.x0) * px))), j = Math.max(0, Math.min(H - 1, Math.floor((z - DESK.z0) * px)));
    return arr[j * W + i];
  };
  return {
    mask, paths,
    core: (x, z) => sample(core, x, z),
    wide: (x, z) => sample(wide, x, z),
    moss: (x, z) => sample(moss, x, z),
  };
}

// ---- canvas: botanical journal pages, book spines, plant tags ----------------------------------
function scrawl(g, r, x, y, width, size) {
  const end = x + width;
  while (x < end - size) {
    const letters = 2 + Math.floor(r() * 7);
    g.beginPath();
    g.moveTo(x, y);
    for (let i = 0; i < letters && x < end; i++) {
      const w = size * (0.35 + r() * 0.35), roll = r();
      const h = roll < 0.16 ? size * 1.35 : roll < 0.24 ? -size * 0.75 : size * (0.35 + r() * 0.3);
      g.bezierCurveTo(x + w * 0.1, y - h * 0.9, x + w * 0.95, y - h * 1.15, x + w * 0.6, y - h * 0.25);
      g.quadraticCurveTo(x + w * 0.55, y + size * 0.08, x + w, y + (r() - 0.5) * size * 0.1);
      x += w;
    }
    g.stroke();
    x += size * (0.45 + r() * 0.35);
  }
}
const ink = (g, color, width) => { g.strokeStyle = color; g.lineWidth = width * 1.7; g.lineCap = 'round'; g.lineJoin = 'round'; };

function petalDrawing(g, cx, cy, angle, len, wid, wash) {
  g.save(); g.translate(cx, cy); g.rotate(angle);
  g.beginPath(); g.moveTo(0, 0);
  g.bezierCurveTo(len * 0.2, -wid, len * 0.85, -wid * 0.9, len, 0);
  g.bezierCurveTo(len * 0.85, wid * 0.9, len * 0.2, wid, 0, 0);
  g.fillStyle = wash; g.fill(); g.stroke();
  g.lineWidth = 1.2;
  for (let k = -2; k <= 2; k++) { g.beginPath(); g.moveTo(4, 0); g.quadraticCurveTo(len * 0.45, k * wid * 0.28, len * 0.82, k * wid * 0.3); g.stroke(); }
  g.restore();
}

const journalPage = (side) => canvasTexture(768, 1024, (g, w, h) => {
  const r = rng(side ? 61 : 17);
  g.fillStyle = '#c9b78c'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 4200; i++) { g.fillStyle = r() < 0.5 ? 'rgba(110,80,40,.07)' : 'rgba(255,250,230,.10)'; g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 2); }
  for (let i = 0; i < 9; i++) {
    const x = r() * w, y = r() * h, rad = 6 + r() * 34;
    const s = g.createRadialGradient(x, y, 0, x, y, rad);
    s.addColorStop(0, 'rgba(120,80,30,.16)'); s.addColorStop(1, 'rgba(120,80,30,0)');
    g.fillStyle = s; g.beginPath(); g.arc(x, y, rad, 0, 7); g.fill();
  }
  const shade = g.createLinearGradient(side ? 0 : w, 0, side ? 130 : w - 130, 0);
  shade.addColorStop(0, 'rgba(70,45,20,.42)'); shade.addColorStop(1, 'rgba(70,45,20,0)');
  g.fillStyle = shade; g.fillRect(0, 0, w, h);
  ink(g, '#33251a', 4.5); scrawl(g, r, 60, 86, 420, 44);
  ink(g, '#4a3826', 2.4);
  if (side) {
    // an orchid, drawn and washed
    const cx = 390, cy = 400;
    ink(g, '#3d2b1d', 3);
    for (const [a, len, wid] of [[-Math.PI / 2, 190, 56], [Math.PI * 0.77, 180, 52], [Math.PI * 0.23, 180, 52]]) petalDrawing(g, cx, cy, a, len, wid, 'rgba(150,60,120,.42)');
    for (const a of [Math.PI * 1.04, -Math.PI * 0.04]) petalDrawing(g, cx, cy, a, 185, 96, 'rgba(175,70,135,.46)');
    petalDrawing(g, cx, cy, Math.PI / 2, 130, 62, 'rgba(135,10,65,.8)');
    g.beginPath(); g.arc(cx, cy, 17, 0, 7); g.fillStyle = 'rgba(210,170,40,.8)'; g.fill(); g.stroke();
    ink(g, '#43582c', 5); g.beginPath(); g.moveTo(cx, cy + 30); g.bezierCurveTo(cx - 40, 640, cx - 200, 620, 90, 780); g.stroke();
    ink(g, '#3d2b1d', 1.6);
    for (const [x0, y0, x1, y1] of [[560, 300, 650, 230], [300, 520, 180, 560], [520, 500, 640, 590]]) { g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); ink(g, '#4a3826', 2.2); scrawl(g, r, x1 - 30, y1 + 22, 110, 17); ink(g, '#3d2b1d', 1.6); }
  } else {
    // a fern frond and two toadstools
    ink(g, '#3a4a22', 4);
    g.beginPath(); g.moveTo(120, 640); g.quadraticCurveTo(250, 360, 600, 170); g.stroke();
    for (let i = 1; i < 17; i++) {
      const t = i / 17, x = (1 - t) ** 2 * 120 + 2 * (1 - t) * t * 250 + t * t * 600, y = (1 - t) ** 2 * 640 + 2 * (1 - t) * t * 360 + t * t * 170;
      for (const s of [-1, 1]) { ink(g, '#3a4a22', 1.8); petalDrawing(g, x, y, -0.75 + s * 1.25, 120 * (1 - t * 0.7), 20 * (1 - t * 0.55), 'rgba(80,120,50,.28)'); }
    }
    ink(g, '#4a3826', 3);
    for (const [x, y, s] of [[520, 640, 1], [610, 690, 0.7]]) {
      g.beginPath(); g.ellipse(x, y - 70 * s, 62 * s, 44 * s, 0, Math.PI, 0); g.closePath(); g.fillStyle = 'rgba(90,150,110,.30)'; g.fill(); g.stroke();
      for (let k = -3; k <= 3; k++) { g.beginPath(); g.moveTo(x, y - 72 * s); g.lineTo(x + k * 17 * s, y - 69 * s); g.stroke(); }
      g.beginPath(); g.moveTo(x - 6 * s, y - 68 * s); g.quadraticCurveTo(x + 4 * s, y - 30 * s, x - 4 * s, y + 20 * s); g.moveTo(x + 7 * s, y - 68 * s); g.quadraticCurveTo(x + 16 * s, y - 30 * s, x + 8 * s, y + 20 * s); g.stroke();
    }
  }
  ink(g, '#34281c', 2.6);
  for (let y = 810; y < h - 40; y += 44) scrawl(g, r, 60, y, 420 + r() * 220, 21);
});

const spine = (seed, cloth, title) => canvasTexture(512, 128, (g, w, h) => {
  const r = rng(seed);
  g.fillStyle = cloth; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2600; i++) { g.fillStyle = r() < 0.5 ? 'rgba(255,240,200,.08)' : 'rgba(0,0,0,.18)'; g.fillRect(r() * w, r() * h, 1 + r() * 4, 2); }
  g.fillStyle = '#caa65e';
  for (const x of [26, 40, w - 52, w - 34]) g.fillRect(x, 6, 5, h - 12);
  // gilt title with a small flourish either side
  g.font = '600 40px Georgia, "DejaVu Serif", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#e2c27a'; g.fillText(title, w / 2, h * 0.52);
  for (const s of [-1, 1]) {
    const x = w / 2 + s * 188;
    g.beginPath(); g.moveTo(x, h * 0.36); g.lineTo(x + 9, h * 0.5); g.lineTo(x, h * 0.64); g.lineTo(x - 9, h * 0.5); g.closePath(); g.fill();
  }
  const sh = g.createLinearGradient(0, 0, 0, h);
  sh.addColorStop(0, 'rgba(0,0,0,.55)'); sh.addColorStop(0.35, 'rgba(255,220,170,.12)'); sh.addColorStop(1, 'rgba(0,0,0,.6)');
  g.fillStyle = sh; g.fillRect(0, 0, w, h);
});

const tag = (seed) => canvasTexture(128, 96, (g, w, h) => {
  const r = rng(seed);
  g.fillStyle = '#cfc3a0'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 300; i++) { g.fillStyle = 'rgba(70,60,30,.18)'; g.fillRect(r() * w, r() * h, 2, 2); }
  ink(g, '#2c2618', 3.4);
  scrawl(g, r, 10, 36, 100, 17); scrawl(g, r, 14, 70, 70 + r() * 30, 14);
});

/** Every texture, at once; the baked ones are filled when `ready` resolves. */
export function makeTextures(renderer, large) {
  const k = large ? 1 : 0.5;
  const field = deskField();
  const job = (width, height, body, relief, extra = {}) => bake(renderer, { width: Math.round(width * k), height: Math.round(height * k), body, relief, ...extra });
  const T = {
    desk: job(2048, 912, DESKTOP, 2.6, { glow: true, pars: 'uniform sampler2D uMask;', uniforms: { uMask: { value: field.mask } } }),
    grain: job(512, 512, GRAIN, 1.4, { wrap: true }),
    floor: job(2048, 2048, FLOOR, 3.2, { wrap: true }),
    bark: job(1024, 1024, BARK, 4.0, { wrap: true }),
    iron: job(1024, 1024, IRON, 1.6, { wrap: true }),
    terracotta: job(1024, 512, TERRACOTTA, 2.0, { wrap: true }),
    stone: job(1024, 1024, STONE, 2.2, { wrap: true }),
    leaves: job(2048, 1024, LEAVES, 2.2, { glow: true }),
    petals: job(2048, 2048, PETALS, 1.8, { glow: true }),
    drops: job(1024, 1024, DROPS, 22.0, { wrap: true }),
    leaded: job(1024, 512, LEADED, 3.0, { glow: true, wrap: true }),
    sky: job(2048, 1024, SKY, 1.0),
  };
  T.ready = Promise.all(Object.values(T).map((set) => set.ready)).then(() => field.mask.dispose());
  T.field = field;
  T.journal = [journalPage(0), journalPage(1)];
  T.spines = [spine(3, '#3c1612', 'ORCHIDACEÆ'), spine(8, '#102a22', 'FILICES · II'), spine(5, '#2a1c38', 'FLORA NOCTIS')];
  T.tags = [tag(4), tag(9), tag(14)];
  return T;
}
