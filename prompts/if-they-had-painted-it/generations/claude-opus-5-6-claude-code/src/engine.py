"""If they had painted it: one painting melts into the next, mark by mark.

A mark is a brush stroke, a dot, a sheet of gold leaf, a thrown thread of enamel or
a cut piece of paper. It starts as an exact patch of the OLD picture (so nobody sees
it appear), lifts, travels along the paint's own direction and lands as an exact
patch of the NEW picture. When all have landed, the new picture is complete.

  python engine.py <film> still <seconds> <out.png>
  python engine.py <film> sheet <out.jpg> [t0 t1 n]
  python engine.py <film> video <out.mp4> [--width 1080] [--fps 30] [--from s --to s]
"""
import argparse
import math
import os
import subprocess
import sys

import cv2
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from films import FILMS  # noqa: E402

FONTS = os.environ.get('FONTS', 'C:/Windows/Fonts')     # folder with Garamond: GARA.TTF and GARAIT.TTF

GLSL_COMMON = '''
#version 330
float hash(float n){ return fract(sin(n*127.1)*43758.5453); }
float hash2(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x), mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x), f.y); }
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,s,-s,c); }
'''

QUAD_VS = '''#version 330
in vec2 corner; out vec2 uv;
void main(){ uv = corner*.5+.5; gl_Position = vec4(corner,0,1); }'''

BASE_FS = GLSL_COMMON + '''
uniform sampler2D A, B, order; uniform float t, span, settle, fade; uniform int moving;
in vec2 uv; out vec4 o;
void main(){
  vec3 a = texture(A, uv).rgb;
  if(moving==0){ o = vec4(a,1); return; }
  float tb = texture(order, uv).r*span + settle + .10*noise(uv*90.);
  o = vec4(mix(a, texture(B, uv).rgb, smoothstep(tb, tb+fade, t)), 1);
}'''

MARK_VS = GLSL_COMMON + '''
in vec2 corner; in vec4 p01, p23; in vec4 geo; in vec4 tim;   // geo: angle start/home, length, width; tim: t0, dur, end, seed
uniform float t, asp, s0, liftScale; uniform int flip;
out vec2 q, uvA, uvB; out float mixAB, lift, seed, glint; out vec2 shadowDir;
void main(){
  float p = clamp((t-tim.x)/tim.y, 0., 1.);
  seed = tim.w;
  if(t < tim.x || t > tim.z){ gl_Position = vec4(9,9,9,1); q=uvA=uvB=shadowDir=vec2(0); mixAB=lift=glint=0.; return; }
  float e = p*p*(3.-2.*p); e = mix(e, 1.-pow(1.-p,3.), .5);
  vec2 P0=p01.xy, P1=p01.zw, P2=p23.xy, P3=p23.zw;
  float k=1.-e;
  vec2 pos = k*k*k*P0 + 3.*k*k*e*P1 + 3.*k*e*e*P2 + e*e*e*P3;
  float th = mix(geo.x, geo.y, smoothstep(0.,.9,p));
  lift = sin(3.14159*pow(p,.8)); lift *= lift;
  float sc = mix(s0, 1., smoothstep(0.,.75,p));
  q = corner*1.4;
  vec2 loc = q*geo.zw;
  vec2 shown = loc*sc*(1.+.10*lift*liftScale);
  glint = 0.;
  if(flip==1){ float turns = floor(1.+hash(seed)*2.9); float phi = 3.14159*turns*2.*e; float c = cos(phi);
    c = mix(1., c, smoothstep(0.,.12,p)*(1.-smoothstep(.86,1.,p)));
    shown.x *= max(abs(c), .05)*sign(c+1e-4); glint = pow(max(0., cos(phi*1.0-.9)), 18.)*smoothstep(0.,.25,p)*(1.-smoothstep(.9,1.,p)); }
  vec2 w = pos + rot(th)*shown;
  uvA = P0 + rot(geo.x)*(loc*s0);
  uvB = P3 + rot(geo.y)*loc;
  uvA.y/=asp; uvB.y/=asp;
  mixAB = smoothstep(.12,.72,p);
  shadowDir = transpose(rot(th))*vec2(.004,.006)*lift*liftScale/geo.zw/max(sc,.2);
  gl_Position = vec4(w.x*2.-1., w.y/asp*2.-1., 0, 1);
}'''

MARK_FS = GLSL_COMMON + '''
uniform sampler2D A, B; uniform int kind; uniform float shadow, opacity;
in vec2 q, uvA, uvB; in float mixAB, lift, seed, glint; in vec2 shadowDir; out vec4 o;
float d2(vec2 p){        // signed distance-like value in quad units, negative = inside
  float s = seed*97.;
  if(kind==0){           // bristle stroke
    float streak = noise(vec2(p.y*7.+s, s));
    float ends = abs(p.x) - (.80+.20*streak);
    float side = abs(p.y) - (.95*sqrt(max(0.,1.-pow(abs(p.x)/.98,3.5))) - .12*noise(vec2(p.x*3.,s)));
    return max(ends, side*.35);
  }
  if(kind==1) return length(p)-.92-.05*noise(p*2.+s);                                             // dot
  if(kind==2){ vec2 a=abs(p)-(.90+.07*noise(p.yx*4.+s)); return max(a.x,a.y); }                       // leaf of gold
  if(kind==3){           // running drop: a thread that thins out upward, a heavy round drop below
    float asp2 = 4.6;    // length to width of the quad
    float head = length(vec2((p.x-.72)*asp2, p.y)) - .92;
    float t = clamp((p.x+1.)/1.72,0.,1.); float wob = .10*sin(p.x*5.+s);
    float tail = max(abs(p.y-wob*(1.-t)) - (.10+.62*pow(t,2.2)), max(-p.x-1., p.x-.72));
    return min(head, tail);
  }
  if(kind==4){           // veined leaf
    float u=(p.x+1.)*.5; float wd = .95*pow(max(0.,sin(3.14159*pow(clamp(u,0.,1.),.75))),.8);
    return max(abs(p.y)-wd, abs(p.x)-1.);
  }
  if(kind==5){           // thrown thread with drops
    float c = .45*sin(p.x*3.3+s)+.18*sin(p.x*7.+s*1.7);
    float th = .07+.10*noise(vec2(p.x*2.6+s,1.)) + .16*smoothstep(.75,1.,noise(vec2(p.x*1.7-s,4.)));
    float d = max(abs(p.y-c)-th*(1.-pow(abs(p.x),6.)), abs(p.x)-1.);
    for(int i=0;i<4;i++){ float f=float(i); vec2 cc=vec2(hash(seed+f*3.1)*1.7-.85, hash(seed+f*5.3)*1.7-.85);
      d = min(d, length((p-cc)*vec2(3.2,1.))-.05-.12*hash(seed+f*7.7)); }
    return d;
  }
  if(kind==7){           // long tapered cut of a wood block
    float wd=.95*pow(max(0.,1.-abs(p.x)),.55); return max(abs(p.y)-wd, abs(p.x)-1.);
  }
  return length(p)-1.;
}
float cover(vec2 p){
  if(kind==6) return 1.-smoothstep(.15,1.,length(p));       // soft touch of light or spray
  float d=d2(p); float w=max(fwidth(d),1e-4); return 1.-smoothstep(-w*.9,w*.6,d);
}
void main(){
  float m = cover(q);
  float s = (shadow>0. && lift>.01) ? cover(q-shadowDir)*shadow*min(1.,lift*1.5) : 0.;
  vec3 a = texture(A, clamp(uvA,.001,.999)).rgb, b = texture(B, clamp(uvB,.001,.999)).rgb;
  vec3 c = mix(a,b,mixAB);
  c += glint*vec3(1.,.86,.52)*.85;
  m *= opacity;
  float al = m + (1.-m)*s;
  o = vec4(c*m, al);
}'''

# paint that keeps streaming inside a finished picture
LIVE_VS = GLSL_COMMON + '''
in vec2 corner; in vec4 inst;     // home x, y, seed, size
uniform sampler2D flow, order; uniform float t, tt, asp, travel, span, settle; uniform vec2 size; uniform int moving, side;
out vec2 q, uvS; out float alpha, seed;
vec2 vel(vec2 p){ vec3 f=texture(flow, vec2(p.x,p.y/asp)).xyz; return f.xy*f.z; }
void main(){
  seed = inst.z; vec2 H = inst.xy; vec2 v0 = vel(H); float sp = length(v0);
  float T = 3.4+2.2*hash(seed*3.3); float ph = fract(t/T+hash(seed*9.1));
  float gate = 1.;
  if(moving==1){ float ta = texture(order, vec2(H.x,H.y/asp)).r*span;
    gate = side==0 ? 1.-smoothstep(ta-.05,ta+.25,tt) : smoothstep(ta+settle+.35,ta+settle+.8,tt); }
  if(sp<.06 || gate<=0.){ gl_Position=vec4(9,9,9,1); q=uvS=vec2(0); alpha=0.; return; }
  vec2 p = H; float s = (ph-.5)*travel; float h = s/6.;
  for(int i=0;i<6;i++) p += vel(p)*h;
  vec2 v1 = vel(p); float th0=atan(v0.y,v0.x), th1 = length(v1)>.01 ? atan(v1.y,v1.x) : th0;
  q = corner; vec2 loc = corner*size*inst.w;
  vec2 w = p + rot(th1)*loc; uvS = H + rot(th0)*loc; uvS.y/=asp;
  alpha = gate*smoothstep(0.,.3,ph)*(1.-smoothstep(.7,1.,ph))*smoothstep(.06,.3,sp);
  gl_Position = vec4(w.x*2.-1., w.y/asp*2.-1., 0, 1);
}'''
LIVE_FS = GLSL_COMMON + '''
uniform sampler2D A; uniform int kind; in vec2 q, uvS; in float alpha, seed; out vec4 o;
void main(){
  float m;
  if(kind==1) m = 1.-smoothstep(.75,.95,length(q));
  else { float st=noise(vec2(q.y*5.+seed*50.,seed*31.)); m=(1.-smoothstep(.55,.75+.25*st,abs(q.x)))*(1.-smoothstep(.45,1.,abs(q.y))); }
  m *= alpha; o = vec4(texture(A,clamp(uvS,.001,.999)).rgb*m, m);
}'''

# whole pieces cut out of the picture along the new picture's own shapes
PIECE_VS = GLSL_COMMON + '''
in vec2 corner; in vec4 box; in vec4 mv; in vec4 tim;   // box: centre, half size; mv: offset, turn, axis; tim: t0,dur,end,id
uniform float t, asp; uniform int flip;
out vec2 uvP, uvS; out float mixAB, lift, shade, born; flat out float id;
void main(){
  float p = clamp((t-tim.x)/tim.y,0.,1.); id = tim.w;
  if(t<tim.x || t>tim.z){ gl_Position=vec4(9,9,9,1); uvP=uvS=vec2(0); mixAB=lift=shade=born=0.; return; }
  float e = p*p*p*(p*(p*6.-15.)+10.);
  lift = sin(3.14159*p); born = smoothstep(0.,.14,p);
  vec2 pad = box.zw+.012; vec2 loc = corner*pad; vec2 shown = loc*(1.+.16*lift*lift);
  shade = 0.; mixAB = smoothstep(.35,.65,p);
  if(flip==1){ float phi=3.14159*e; vec2 ax=vec2(cos(mv.w),sin(mv.w)); vec2 n=vec2(-ax.y,ax.x);
    float c=cos(phi); float keep = abs(c); shown = ax*dot(shown,ax)+n*dot(shown,n)*max(keep,.02);
    mixAB = step(0.,-c); shade = (1.-keep)*(phi<1.5708 ? -.28 : .22); }
  else { mixAB = p; }
  vec2 w = box.xy + mv.xy*lift + rot(mv.z*lift)*shown;
  vec2 src = box.xy+loc; uvP = vec2(src.x, src.y/asp);
  uvS = uvP - vec2(.007,.011)*lift;
  gl_Position = vec4(w.x*2.-1., w.y/asp*2.-1., 0, 1);
}'''
PIECE_FS = GLSL_COMMON + '''
uniform sampler2D A, B, ids; uniform float shadow; uniform int flip;
in vec2 uvP, uvS; in float mixAB, lift, shade, born; flat in float id; out vec4 o;
float cov(vec2 uv){ if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1)))) return 0.;
  vec2 sz=vec2(textureSize(ids,0)); vec2 p=uv*sz-.5; ivec2 i=ivec2(floor(p)); vec2 f=fract(p); vec4 h; ivec2 mx=ivec2(sz)-1;
  for(int k=0;k<4;k++){ ivec2 c=clamp(i+ivec2(k&1,k>>1),ivec2(0),mx); h[k]=abs(texelFetch(ids,c,0).r-id)<.5?1.:0.; }
  float a=mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y); float w=max(fwidth(a),.02); return smoothstep(.5-.7*w,.5+.7*w,a); }
void main(){
  float m=cov(uvP)*born, s=lift>.01 ? cov(uvS)*shadow*born*min(1.,lift*1.6) : 0.;
  vec3 a=texture(A,uvP).rgb, b=texture(B,uvP).rgb;
  float k = mixAB;
  if(flip==0){ float edge = dot(uvP, normalize(vec2(cos(id*2.4),sin(id*2.4))))*3.; k = smoothstep(.0,.42, mixAB*1.5-.30 + .10*sin(edge*3.)); }
  vec3 c=mix(a,b,k); c = shade<0. ? c*(1.+shade) : mix(c,vec3(1.),shade*.6);
  c += .10*lift*lift*(1.-float(flip));
  o=vec4(c*m, m+(1.-m)*s);
}'''

# last pass: the whole picture breathes a little along its own lines; gold catches light
FINAL_FS = GLSL_COMMON + '''
uniform sampler2D P, flow; uniform float t, asp, sway, gold, sweep, push; uniform vec2 pushAt; uniform float gain;
in vec2 uv; out vec4 o;
void main(){
  vec2 c = pushAt + (uv-pushAt)/(1.+push);
  vec3 f = texture(flow, c).xyz; vec2 v=f.xy*f.z;
  float ph = dot(c, vec2(5.,7.)) + 2.*noise(c*3.);
  vec2 d = v*sway*(sin(t*1.15-ph*2.)+.4*sin(t*2.1-ph*3.3));
  vec2 edge = smoothstep(vec2(0),vec2(.03),c)*smoothstep(vec2(0),vec2(.03),1.-c); d*=edge.x*edge.y;
  vec2 u = c + vec2(d.x, d.y/asp);
  vec3 col = texture(P,u).rgb;
  if(gold>0.){ float y=clamp((min(col.r,col.g*1.18)-col.b*1.15)*2.2,0.,1.)*smoothstep(.25,.7,col.r);
    float n=noise(u*vec2(26.,26./asp*asp)+vec2(0,t*.12)); float band=exp(-pow((u.x*.8+u.y*.5-sweep+.10*n)/.10,2.));
    vec2 cell=floor(u*150.); float tw=pow(.5+.5*sin(t*(1.6+1.8*hash2(cell))+6.283*hash2(cell+7.)),14.)*step(.72,hash2(cell+3.));
    col += gold*y*(band*.42*(.4+n)+.10*tw)*vec3(1.,.88,.58); }
  if(gold<0.){ // soft daylight from the left, slowly breathing
    float l=exp(-pow((u.x-.05)/.55,2.))*(.5+.5*sin(t*.9)); col*=1.+.05*l*(-gold); }
  o=vec4(col,1)*gain;
}'''
COPY_FS = '''#version 330
uniform sampler2D P; in vec2 uv; out vec4 o; void main(){ o=vec4(texture(P,uv).rgb,1); }'''


def load_look(path, asp):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if abs(h / w - asp) / asp > .004:           # bring small ratio differences to the original's shape, by trimming only
        if h / w > asp:
            nh = round(w * asp); y = (h - nh) // 2; im = im.crop((0, y, w, y + nh))
        else:
            nw = round(h / asp); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    return im


class Film:
    def __init__(self, name, width, ss=2):
        self.name, self.cfg = name, FILMS[name]
        o = Image.open(f'{HERE}/looks/{name}-0-original-2048.png')
        self.asp = o.height / o.width
        self.w = width // 2 * 2
        self.h = round(width * self.asp / 2) * 2
        self.ctx = c = moderngl.create_standalone_context()
        self.rw, self.rh = self.w * ss, self.h * ss
        self.looks = []
        for L in self.cfg['looks']:
            p = f'{HERE}/looks/{L["file"]}'
            if not os.path.exists(p):
                print('missing, original used instead:', L['file'])
                p = f'{HERE}/looks/{name}-0-original-2048.png'
            im = load_look(p, self.asp)
            if L.get('fit'):
                im = self.refit(im, L['fit'])
            L['_im'] = im                            # shapes and directions always come from the picture as it was drawn
            if width > 1440 and im.width < 2048 or width > 1080 and self.asp > 1.2 and im.width < 2048:      # finals: enlarge with a sharp filter, not the card's soft one
                im = im.resize((2048, round(2048 * im.height / im.width)), Image.LANCZOS)
            t = c.texture(im.size, 3, im.tobytes(), alignment=1)
            t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8
            t.repeat_x = t.repeat_y = False
            self.looks.append(t)
        z = np.load(f'{HERE}/flow/{name}.npz')
        self.v, self.m = z['v'], z['m']
        f = np.dstack([self.v, self.m]).astype('f4')
        self.flow = c.texture((f.shape[1], f.shape[0]), 3, f.tobytes(), dtype='f4')
        self.flow.repeat_x = self.flow.repeat_y = False
        self.own = {}
        for j, L in enumerate(self.cfg['looks']):
            if L.get('own') and '_im' in L:
                self.own[j] = self.own_flow(L['_im'], L['own'])
        quad = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
        self.quad = quad
        self.p_base = c.program(vertex_shader=QUAD_VS, fragment_shader=BASE_FS)
        self.p_mark = c.program(vertex_shader=MARK_VS, fragment_shader=MARK_FS)
        self.p_live = c.program(vertex_shader=LIVE_VS, fragment_shader=LIVE_FS)
        self.p_piece = c.program(vertex_shader=PIECE_VS, fragment_shader=PIECE_FS)
        self.p_final = c.program(vertex_shader=QUAD_VS, fragment_shader=FINAL_FS)
        self.v_base = c.vertex_array(self.p_base, [(quad, '2f', 'corner')])
        self.v_final = c.vertex_array(self.p_final, [(quad, '2f', 'corner')])
        self.p_copy = c.program(vertex_shader=QUAD_VS, fragment_shader=COPY_FS)
        self.v_copy = c.vertex_array(self.p_copy, [(quad, '2f', 'corner')])
        self.tex = c.texture((self.rw, self.rh), 4, dtype='f2'); self.tex.repeat_x = self.tex.repeat_y = False
        self.fbo = c.framebuffer([self.tex])
        self.out = c.simple_framebuffer((self.w, self.h), 3)
        self.acc_tex = c.texture((self.w, self.h), 4, dtype='f4'); self.acc = c.framebuffer([self.acc_tex])
        # timeline
        hold, trans = self.cfg['hold'], self.cfg['trans']
        n = len(self.looks)
        self.trans = [(i, sum(hold[:i + 1]) + sum(trans[:i]), trans[i]) for i in range(n - 1)]
        self.length = sum(hold) + sum(trans)
        rng = np.random.default_rng(7)
        g = 118
        gx, gy = np.meshgrid(np.arange(g), np.arange(round(g * self.asp)))
        hx = (gx.ravel() + rng.random(gx.size)) / g
        hy = np.minimum((gy.ravel() + rng.random(gx.size)) / g, self.asp - .001)
        live = np.stack([hx, hy, rng.random(gx.size), .7 + .7 * rng.random(gx.size)], 1).astype('f4')
        live = live[rng.permutation(len(live))]
        self.n_live = len(live)
        self.v_live = c.vertex_array(self.p_live, [(quad, '2f', 'corner'), (c.buffer(live.tobytes()), '4f/i', 'inst')])
        self.steps = [self.prepare(i, d) for i, _, d in self.trans]
        self.labels()

    # ---- helpers on the flow field -------------------------------------------------
    def at(self, field, x, y):
        h, w = self.v.shape[:2]
        mx = np.clip(x * w - .5, 0, w - 1).astype('f4').reshape(-1, 1)
        my = np.clip(y * w - .5, 0, h - 1).astype('f4').reshape(-1, 1)
        r = cv2.remap(field, mx, my, cv2.INTER_LINEAR)
        return r.reshape(len(x), -1)

    def refit(self, im, fit):
        """Small smooth warp that puts landmarks of a repaint onto the original's. fit: [(x,y in repaint, x,y in original)...] 0..1"""
        from scipy.interpolate import RBFInterpolator
        a = np.array(fit, float)
        edge = [(x, y, x, y) for x in (0, .5, 1) for y in (0, .5, 1) if (x, y) != (.5, .5)]
        a = np.vstack([a, edge])
        f = RBFInterpolator(a[:, 2:], a[:, :2] - a[:, 2:], kernel='thin_plate_spline', smoothing=1e-4)
        g = 64
        yy, xx = np.mgrid[0:g + 1, 0:g + 1] / g
        d = f(np.stack([xx.ravel(), yy.ravel()], 1)).reshape(g + 1, g + 1, 2).astype('f4')
        w, h = im.size
        dx, dy = (cv2.resize(d[..., k], (w, h), interpolation=cv2.INTER_CUBIC) for k in (0, 1))
        Y, X = np.mgrid[0:h, 0:w].astype('f4')
        r = cv2.remap(np.asarray(im), X + dx * w, Y + dy * h, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        return Image.fromarray(r)

    def own_flow(self, im, hint):
        h, w = self.v.shape[:2]
        d2 = cv2.resize(self.directions(im), (w, h)); th = .5 * np.arctan2(d2[..., 1], d2[..., 0])
        d = np.dstack([np.cos(th), np.sin(th)])
        Y, X = np.mgrid[0:h, 0:w].astype('f4') / w
        H = np.dstack([np.ones_like(X), np.zeros_like(X)]) * .6
        for cx, cy, r, pw in hint:
            dx, dy = X - cx, Y - cy * self.asp; q = np.hypot(dx, dy) + 1e-5
            H += np.dstack([-dy / q, dx / q]) * (pw * np.exp(-(q / r) ** 2))[..., None]
        v = d * np.clip(np.sum(d * H, 2, keepdims=True) * 1.6, -1, 1)
        v = cv2.GaussianBlur(v.astype('f4'), (0, 0), 2.)
        f = np.dstack([v, self.m]).astype('f4')
        t = self.ctx.texture((w, h), 3, f.tobytes(), dtype='f4'); t.repeat_x = t.repeat_y = False
        return t

    def order_map(self, spec):
        """0..1: when each place is repainted."""
        g = 256
        h = round(g * self.asp)
        Y, X = np.mgrid[0:h, 0:g].astype('f4')
        X, Y = X / g, Y / g
        kind = spec[0]
        if kind == 'from':                      # rings out of a point
            T = np.hypot(X - spec[1], Y - spec[2] * self.asp)
        elif kind == 'spiral':                  # rings that turn
            dx, dy = X - spec[1], Y - spec[2] * self.asp
            r = np.hypot(dx, dy); T = r + .10 * ((np.arctan2(dy, dx) - 9 * r) % (2 * np.pi)) / (2 * np.pi)
        elif kind == 'to':                      # from outside in, this point last
            T = -np.hypot((X - spec[1]) * 1.15, Y - spec[2] * self.asp)
        elif kind == 'dir':                     # across the picture
            T = X * spec[1] + Y / self.asp * spec[2]
        T = T - T.min(); T /= T.max()
        rng = np.random.default_rng(3)
        n = cv2.resize(rng.random((7, 9)).astype('f4'), (g, h), interpolation=cv2.INTER_CUBIC)
        n += .5 * cv2.resize(rng.random((17, 21)).astype('f4'), (g, h), interpolation=cv2.INTER_CUBIC)
        T = T + .16 * n
        T = (T - np.percentile(T, .3)) / (np.percentile(T, 99.7) - np.percentile(T, .3))
        # spread evenly over time so nothing rushes and nothing waits
        s = np.sort(T.ravel()); even = np.interp(T, s, np.linspace(0, 1, s.size))
        return np.clip(.45 * T + .55 * even, 0, 1).astype('f4')

    def directions(self, im):
        """stroke direction inside a finished picture"""
        g = 512
        a = np.asarray(im.resize((g, round(g * self.asp)), Image.LANCZOS)).astype('f4')
        s = cv2.GaussianBlur(cv2.cvtColor(a.astype('u1'), cv2.COLOR_RGB2GRAY).astype('f4'), (0, 0), 1.2)
        gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1)
        A, B, C = (cv2.GaussianBlur(q, (0, 0), 4) for q in (gx * gx, gy * gy, gx * gy))
        th = .5 * np.arctan2(2 * C, A - B) + np.pi / 2
        return np.dstack([np.cos(2 * th), np.sin(2 * th)]).astype('f4')

    def prepare(self, i, D):
        spec = self.cfg['steps'][i]
        order = self.order_map(spec['order'])
        ot = self.ctx.texture((order.shape[1], order.shape[0]), 1, order.tobytes(), dtype='f4')
        ot.repeat_x = ot.repeat_y = False
        rng = np.random.default_rng(100 + i)
        out = {'order': ot, 'spec': spec, 'layers': []}
        look = lambda f, x, y: cv2.remap(f, np.clip(x * f.shape[1] - .5, 0, f.shape[1] - 1).astype('f4').reshape(-1, 1),
                                         np.clip(y / self.asp * f.shape[0] - .5, 0, f.shape[0] - 1).astype('f4').reshape(-1, 1), cv2.INTER_LINEAR).reshape(len(x), -1)
        dur = spec.get('dur', .9)
        out['dur'] = dur
        jit = spec.get('jitter', .18)
        out['settle'] = settle = dur + jit
        out['fade'] = fade = .22
        out['span'] = span = D - settle - fade - .12
        assert span > .2, (span, D)
        if spec.get('pieces'):
            out['pieces'] = self.pieces(i + 1, spec['pieces'], order, span, dur, jit, fade, rng, look)
        dirs = self.directions(self.cfg['looks'][i + 1]['_im'])
        for L in spec.get('marks', []):
            n = L['n']; asp = self.asp
            g = int(math.sqrt(n / asp)); gx, gy = np.meshgrid(np.arange(g), np.arange(int(np.ceil(g * asp))))
            over = .035                              # some marks land across the edge, so the rim is repainted in time
            hx = (gx.ravel() + rng.random(gx.size)) / g * (1 + 2 * over) - over; hy = (gy.ravel() + rng.random(gx.size)) / np.ceil(g * asp) * (asp + 2 * over) - over; n = len(hx)
            if L.get('where'):
                k0 = self.at(self.m, hx, hy)[:, 0]
                keep = k0 > .85 if L['where'] == 'around' else k0 < .97
                hx, hy = hx[keep], hy[keep]; n = len(hx)
            T = look(order, hx, hy)[:, 0] * span + rng.random(n) * jit
            # direction at home
            v = self.at(self.v, hx, hy); mm = self.at(self.m, hx, hy)[:, 0]
            fa = np.arctan2(v[:, 1], v[:, 0])
            if L.get('angle', 'flow') == 'picture':
                dd = look(dirs, hx, hy); th = .5 * np.arctan2(dd[:, 1], dd[:, 0])
                th = np.where(np.cos(th - fa) < 0, th + np.pi, th)
            elif L['angle'] == 'random' if 'angle' in L else False:
                th = rng.random(n) * 2 * np.pi
            elif L.get('angle') == 'level':
                th = (rng.random(n) - .5) * .12
            elif L.get('angle') == 'down':
                th = np.full(n, np.pi / 2) + (rng.random(n) - .5) * .06
            elif L.get('angle') == 'grow':       # leaves point away from the lower middle
                th = np.arctan2(hy - asp * .62, hx - .5) + (rng.random(n) - .5) * 1.3
            else:
                th = fa + (rng.random(n) - .5) * .25
            travel = L.get('travel', .10) * (.55 + .9 * rng.random(n))
            if spec.get('calm'):                 # places that keep still (her face) are repainted where they are
                travel = travel * (1 - spec['calm'] * (1 - np.clip(mm, 0, 1)))
            P3 = np.stack([hx, hy], 1)
            path = L.get('path', 'flow')
            if path == 'flow':
                pts, p = [P3], P3.copy()
                for s in range(12):
                    vv = self.at(self.v, p[:, 0], p[:, 1])
                    vv /= np.maximum(np.linalg.norm(vv, axis=1, keepdims=True), .25)
                    p = p - vv * (travel / 12)[:, None]; pts.append(p.copy())
                P2, P1, P0 = pts[4], pts[8], pts[12]
            elif path == 'spiral':
                c = np.array([L['c'][0], L['c'][1] * asp]); r = P3 - c; R = np.linalg.norm(r, axis=1); a = np.arctan2(r[:, 1], r[:, 0])
                ca = 1 - spec.get('calm', 0) * (1 - np.clip(mm, 0, 1)); tu = L.get('turn', 1.2) * ca
                f = lambda k: c + np.stack([np.cos(a - k * tu), np.sin(a - k * tu)], 1) * (R * (1 - L.get('draw', .55) * k * ca))[:, None]
                P0, P1, P2 = f(1.), f(.62), f(.28)
            elif path == 'fall':
                P0 = P3 - np.stack([(rng.random(n) - .5) * .02, travel], 1); P1 = P0 + [0, .15] * travel[:, None]; P2 = P3 - [0, .25] * travel[:, None]
            elif path == 'fling':                # thrown from the breaking crest
                c = np.array([L['c'][0], L['c'][1] * asp])
                k = np.clip(travel / .10, .4, 1.4)[:, None] * .55
                P0 = P3 + (c - P3) * k; up = np.linalg.norm(P3 - P0, axis=1)[:, None] * [[0., -.45]]
                P1 = P0 + (P3 - P0) * .3 + up; P2 = P0 + (P3 - P0) * .72 + up * .8
            elif path == 'still':
                P0 = P1 = P2 = P3
            elif path == 'side':
                P0 = P3 - np.stack([travel, (rng.random(n) - .5) * .02], 1); P1 = P3 * .33 + P0 * .67; P2 = P3 * .67 + P0 * .33
            th0 = th + (rng.random(n) - .5) * L.get('twist', .6)
            sz = .65 + .8 * rng.random(n)
            geo = np.stack([th0, th, L['size'][0] * sz, L['size'][1] * (.8 + .4 * rng.random(n)) * sz ** .5], 1)
            end = look(order, hx, hy)[:, 0] * span + settle + fade + .22
            tim = np.stack([T, np.full(n, dur) * (.85 + .15 * rng.random(n)), end, rng.random(n)], 1)
            o = np.argsort(T, kind='stable')
            data = np.hstack([P0, P1, P2, P3, geo, tim]).astype('f4')[o]
            va = self.ctx.vertex_array(self.p_mark, [(self.quad, '2f', 'corner'), (self.ctx.buffer(data.tobytes()), '4f 4f 4f 4f/i', 'p01', 'p23', 'geo', 'tim')])
            out['layers'].append((va, n, L))
        return out

    def pieces(self, k, spec, order, span, dur, jit, fade, rng, look):
        g = 1024
        im = np.asarray(self.cfg['looks'][k]['_im'].resize((g, round(g * self.asp)), Image.LANCZOS))
        s = cv2.pyrMeanShiftFiltering(im[..., ::-1].copy(), spec.get('space', 9), spec.get('colour', 26))
        lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB)
        cv2.setRNGSeed(5)
        _, km, _ = cv2.kmeans(lab.reshape(-1, 3).astype('f4'), spec.get('k', 9), None, (3, 24, .6), 2, cv2.KMEANS_PP_CENTERS)
        km = cv2.medianBlur(km.reshape(lab.shape[:2]).astype('u1'), 7)
        ids = np.full(km.shape, -1, np.int32); nxt = 0
        small = spec.get('min', .0009) * km.size
        for c in range(spec.get('k', 9)):
            n, l, st, _ = cv2.connectedComponentsWithStats((km == c).astype('u1'), connectivity=4)
            for j in range(1, n):
                if st[j, 4] >= small:
                    ids[l == j] = nxt; nxt += 1
        # tiny rest goes to the nearest real piece; big ones are broken up
        from scipy import ndimage as nd
        idx = nd.distance_transform_edt(ids < 0, return_distances=False, return_indices=True)
        ids = ids[idx[0], idx[1]]
        big = spec.get('max', .05) * km.size
        Y, X = np.mgrid[0:km.shape[0], 0:g]
        for j in range(nxt):
            q = ids == j; a = q.sum()
            if a > big:
                nn = int(np.ceil(a / big)); yy, xx = np.nonzero(q)
                sd = rng.choice(len(yy), nn, replace=False); pts = np.stack([xx[sd], yy[sd]], 1).astype('f4')
                for _ in range(6):
                    dist = (xx[:, None] - pts[:, 0]) ** 2 + (yy[:, None] - pts[:, 1]) ** 2; w = dist.argmin(1)
                    pts = np.array([[xx[w == b].mean(), yy[w == b].mean()] if (w == b).any() else pts[b] for b in range(nn)], 'f4')
                for b in range(1, nn):
                    ids[yy[w == b], xx[w == b]] = nxt; nxt += 1
        obj = nd.find_objects(ids + 1); rows = []
        areas = np.bincount(ids.ravel(), minlength=nxt)
        for j, o in enumerate(obj):
            if o is None:
                continue
            y0, y1, x0, x1 = o[0].start / g, o[0].stop / g, o[1].start / g, o[1].stop / g
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            tt = float(look(order, np.array([cx]), np.array([min(cy, self.asp - .001)]))[0, 0])
            out = np.array([cx - spec['c'][0], cy - spec['c'][1] * self.asp]); out /= np.linalg.norm(out) + 1e-3
            mv = out * spec.get('push', .05) * (.5 + rng.random())
            rows.append([cx, cy, (x1 - x0) / 2, (y1 - y0) / 2, mv[0], mv[1], (rng.random() - .5) * spec.get('turn', .5), rng.random() * np.pi,
                         tt * span + rng.random() * jit, dur, span + dur + jit + fade + .3, j, rng.random(), areas[j], 0, 0])
        rows = np.array(rows, 'f4'); rows = rows[np.argsort(rows[:, 8], kind='stable')]
        t = self.ctx.texture((g, km.shape[0]), 1, ids.astype('f4').tobytes(), dtype='f4'); t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        va = self.ctx.vertex_array(self.p_piece, [(self.quad, '2f', 'corner'), (self.ctx.buffer(rows.tobytes()), '4f 4f 4f 16x/i', 'box', 'mv', 'tim')])
        print(self.name, 'pieces', len(rows))
        return va, len(rows), t, spec

    def labels(self):
        W = self.w; self.lh = lh = round(W * .142 / 2) * 2
        F = lambda n, s: ImageFont.truetype(f'{FONTS}/{n}', s)
        self.lab = []
        for L in self.cfg['looks']:
            im = Image.new('L', (W, lh), 0); d = ImageDraw.Draw(im)
            d.text((W / 2, lh * .37), L['name'], font=F('GARA.TTF', round(W * .054)), fill=255, anchor='mm')
            d.text((W / 2, lh * .745), L['line'], font=F('GARAIT.TTF', round(W * .036)), fill=205, anchor='mm')
            self.lab.append(np.asarray(im).astype('f4') / 255)

    # ---- drawing ---------------------------------------------------------------------
    def moment(self, t):
        k, moving, tt = 0, 0, 0.
        for i, a, d in self.trans:
            if t >= a + d: k = i + 1
            elif t >= a: k, moving, tt = i, 1, t - a
        return k, moving, tt

    def frame(self, t, blur=12, shutter=.9 / 60):
        """one picture; while marks fly it is the mean of several moments, like a camera's open shutter"""
        near = any(a - shutter < t < a + d + shutter for _, a, d in self.trans)
        n = blur if near else 1
        self.acc.use(); self.acc.clear()
        for j in range(n):
            self.draw(max(0., t + ((j + .5) / n - .5) * shutter if n > 1 else t), 1. / n)
        self.ctx.disable(moderngl.BLEND); self.out.use(); self.acc_tex.use(0); self.p_copy['P'].value = 0
        self.v_copy.render(moderngl.TRIANGLE_STRIP)
        k, moving, tt = self.moment(t)
        a = np.frombuffer(self.out.read(components=3, alignment=1), 'u1').reshape(self.h, self.w, 3)
        # label
        e = lambda z: min(max(z, 0), 1) ** 2 * (3 - 2 * min(max(z, 0), 1))
        l = np.zeros((self.lh, self.w), 'f4'); D = self.cfg['trans'][k] if moving else 1
        if moving:
            l = self.lab[k] * (1 - e((tt / D - .12) / .25)) + self.lab[k + 1] * e((tt / D - .42) / .3)
        else:
            l = self.lab[k]
        bg, fg = np.array([17, 16, 15.]), np.array([238, 231, 218.])
        strip = (bg + (fg - bg) * l[..., None]).astype('u1')
        return np.vstack([a, strip])

    def draw(self, t, gain):
        c = self.ctx; k, moving, tt = self.moment(t)
        st = self.steps[k] if moving else None
        self.fbo.use(); c.disable(moderngl.BLEND)
        A = self.looks[k]; B = self.looks[k + 1] if moving else A
        A.use(0); B.use(1); self.flow.use(3)
        if st: st['order'].use(2)
        def put(p, **kw):
            for n, v in kw.items():
                if n in p: p[n].value = v
        put(self.p_base, A=0, B=1, order=2, t=tt, moving=moving, span=st['span'] if st else 1., settle=st['settle'] if st else 0., fade=st['fade'] if st else 1.)
        self.v_base.render(moderngl.TRIANGLE_STRIP)
        c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        LK = self.cfg['looks']
        def live(j, tex, side):
            lv = LK[j].get('live')
            if lv:
                self.own.get(j, self.flow).use(3)
                put(self.p_live, A=tex, flow=3, order=2, t=t, tt=tt, asp=self.asp, travel=lv['travel'], size=tuple(lv['size']), moving=moving, side=side,
                    kind=lv.get('kind', 0), span=st['span'] if st else 1., settle=st['settle'] if st else 0.)
                self.v_live.render(moderngl.TRIANGLE_STRIP, instances=self.n_live); self.flow.use(3)
        since = t - self.trans[k - 1][1] if k and not moving else 99.
        if since < self.trans[k - 1][2] + .8:       # just landed: the streaming strokes finish fading in
            keep = st, moving, tt; st, moving, tt = self.steps[k - 1], 1, since
            st['order'].use(2); live(k, 0, 1); st, moving, tt = keep
        else:
            live(k, 0, 0)
        if moving:
            live(k + 1, 1, 1)
            if 'pieces' in st:
                va, n, ids, sp = st['pieces']; ids.use(4)
                put(self.p_piece, A=0, B=1, ids=4, t=tt, asp=self.asp, flip=1 if sp.get('flip') else 0, shadow=sp.get('shadow', .5))
                va.render(moderngl.TRIANGLE_STRIP, instances=n)
            for va, n, L in st['layers']:
                put(self.p_mark, A=0, B=1, t=tt, asp=self.asp, s0=L.get('s0', .45), liftScale=L.get('lift', 1.), flip=1 if L.get('flip') else 0,
                    kind=L['kind'], shadow=L.get('shadow', .10), opacity=L.get('opacity', 1.))
                va.render(moderngl.TRIANGLE_STRIP, instances=n)
        c.blend_func = moderngl.ONE, moderngl.ONE
        self.acc.use(); self.tex.use(0)
        # smooth change of the per-picture extras
        x = min(max(tt / (st['span'] + st['settle']), 0), 1) if moving else 0.; x = x * x * (3 - 2 * x)
        val = lambda n, dflt: LK[k].get(n, dflt) * (1 - x) + (LK[k + 1].get(n, dflt) * x if moving else 0) if moving else LK[k].get(n, dflt)
        put(self.p_final, P=0, flow=3, t=t, asp=self.asp, sway=val('sway', .003), gold=val('gold', 0.), sweep=((t * .42) % 2.2) - .4,
            gain=gain, push=self.cfg.get('push', 0.) * (t / self.length), pushAt=tuple(self.cfg.get('pushAt', (.5, .5))))
        self.v_final.render(moderngl.TRIANGLE_STRIP)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('film'); ap.add_argument('what'); ap.add_argument('rest', nargs='*')
    ap.add_argument('--width', type=int, default=1080); ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--from', dest='a', type=float, default=0); ap.add_argument('--to', dest='b', type=float)
    ap.add_argument('--ss', type=int, default=2); ap.add_argument('--crf', type=int, default=16)
    o = ap.parse_args()
    f = Film(o.film, o.width, o.ss)
    if o.what == 'still':
        Image.fromarray(f.frame(float(o.rest[0]))).save(o.rest[1])
    elif o.what == 'sheet':
        r = o.rest; t0, t1, n = (float(r[1]), float(r[2]), int(r[3])) if len(r) > 3 else (0, f.length - .01, 20)
        fr = [Image.fromarray(f.frame(t0 + (t1 - t0) * j / (n - 1))) for j in range(n)]
        cols = 5 if fr[0].width < fr[0].height else 4; w = 440; h = round(w * fr[0].height / fr[0].width); s = Image.new('RGB', (cols * w, math.ceil(n / cols) * h))
        for j, im in enumerate(fr):
            s.paste(im.resize((w, h), Image.LANCZOS), (j % cols * w, j // cols * h))
        s.save(r[0], quality=90)
    elif o.what == 'video':
        b = o.b or f.length; n = round((b - o.a) * o.fps)
        H = f.h + f.lh
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{f.w}x{H}', '-r', str(o.fps), '-i', '-',
                               '-c:v', 'libx264', '-preset', 'medium', '-g', '900', '-sc_threshold', '0', '-force_key_frames', ','.join(f'{a + d / 2:.3f}' for _, a, d in f.trans), '-crf', str(o.crf), '-pix_fmt', 'yuv420p', '-threads', '6',
                               '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', o.rest[0]], stdin=subprocess.PIPE)
        for j in range(n):
            ff.stdin.write(f.frame(o.a + j / o.fps).tobytes())
        ff.stdin.close(); ff.wait()
        print(o.film, n, 'pictures', f'{n / o.fps:.1f} s', f'{f.w}x{H}')
    print('length', round(f.length, 2))


if __name__ == '__main__':
    main()
