"""EXAMPLE (tested 7/12/2026, 13.8 s, 3-7.6 s per 720x1280 frame, about 45 min of 3D): copy next to make.py as plan.py.
Drawing board: the pen dot draws the plan -> towers rise from the footprints -> streets fill -> trees -> cars are traced, coloured,
then rise as 3D models and drive. Camera 45 -> 90 -> low -> 0 (street level between the towers) -> 90 -> 50. Script + titles included.
"""
"""EXAMPLE (board scene 5): a paper site plan seen from above. The pen (guide dot) draws the plan, towers rise floor by floor
out of their footprints, the streets are built on the same board, the pen draws trees and then cars that drive off. 10 s, silent + sound."""
import os, sys, math
sys.path.insert(0, os.environ['ENGINE3D'])                      # export ENGINE3D=<skill>/engine3d
import numpy as np
from PIL import Image, ImageDraw
import cam, r3d, palette, overlay as O
from cam import eio, eo, ss, spring, clamp
from shot import Shot
import sketch as K

NAME = 'haider_board_city_3d'; FPS = 30; BPM = 90; DUR = 13.8; SIZE3D = (720, 1280); BLOOM = False
PAL = palette.make(os.environ.get('PROFILE', 'CLEAN')); FONTS = O.Fonts('fonts/Tajawal-Black.ttf')
INK = PAL.rgb('ink'); PAPER = tuple(int(a*.65+b*.35) for a, b in zip((251, 247, 240), PAL.rgb('base'))); A = [PAL.acc(i) for i in range(6)]
B = 5.; bd = K.Board(B=B, S=2048, paper=PAPER, ink=INK, upm=6.8, solid=True)          # solid: drawn cars rise into 3D models
def mixc(a, b, k): return tuple(int(a[i]*(1-k)+b[i]*k) for i in range(3))

# ---------------- 1. the pen draws the plan (0.1 - 3.3 s)
RO, RI, RC, CW = 4.55, 3.65, 4.1, .45            # ring outer/inner edge, ring centre line, half width of the cross streets
t = .1
def S(pts, dur, w=.03, gap=.02):
    global t
    s = bd.stroke(pts, t, dur, width=w); t += dur+gap; return s
S(K.rrect(-4.82, -4.82, 4.82, 4.82, .25), .4)
S(K.rrect(-RO, -RO, RO, RO, .45), .34)
S(K.rrect(-RI, -RI, RI, RI, .25), .3)
st_round = S(K.circle(0, 0, 1.0), .18)
S(K.circle(0, 0, .45), .11)
ze = math.sqrt(1-CW**2)
for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):            # the four cross streets between the ring and the roundabout
    pass
for x0, z0, x1, z1 in ((-CW, -RI, -CW, -ze), (CW, -ze, CW, -RI), (RI, -CW, ze, -CW), (ze, CW, RI, CW),
                       (CW, RI, CW, ze), (-CW, ze, -CW, RI), (-RI, CW, -ze, CW), (-ze, -CW, -RI, -CW)):
    S(K.line(x0, z0, x1, z1), .05, gap=.01)
# building footprints (quadrant layout, mirrored / swapped per quadrant)
BASE = [((2.4, 2.35), (.62, .58), 2.7, True), ((1.15, 2.95), (.42, .36), 1.1, False), ((2.95, 1.1), (.38, .42), .9, False), ((1.2, 1.2), (.42, .42), 1.5, False)]
QUADS = [(-1, -1, False, 1.0), (1, -1, True, .82), (1, 1, False, 1.12), (-1, 1, True, .9)]
BLD = []
for qi, (sx, sz, sw, hs) in enumerate(QUADS):
    for bi, ((x, z), (hx, hz), h, tower) in enumerate(BASE):
        if sw: x, z, hx, hz = z, x, hz, hx
        BLD.append(dict(pos=(sx*x, sz*z), half=(hx, hz), h=h*hs*(1+.06*math.sin(qi*3+bi)), floor=.2, col=[0, 1, 2, 3][(qi+bi) % 4] if tower else [4, 2, 1, 3, 0][(qi*2+bi) % 5], q=qi, tower=tower))
for b_ in BLD:
    (x, z), (hx, hz) = b_['pos'], b_['half']; S(K.rect(x-hx, z-hz, x+hx, z+hz), .055 if b_['tower'] else .036, w=.026, gap=.008)
DRAW_END = t                                                     # about 3.3 s

# ---------------- 2. towers rise floor by floor, quadrant by quadrant (the pen rides each tower's roof)
R0 = DRAW_END+.05; QDT = .45
for b_ in BLD:
    k = [o for o in BLD if o['q'] == b_['q']].index(b_)
    b_['ts'] = R0+b_['q']*QDT+(0 if b_['tower'] else .1+.09*k); b_['dur'] = .65 if b_['tower'] else .42
RISE_END = max(b_['ts']+b_['dur'] for b_ in BLD)
def g(b_, t): return ss((t-b_['ts'])/b_['dur'])
def vis_h(b_, t):
    n = max(1, round(b_['h']/b_['floor'])); x = g(b_, t)*n; k = math.floor(x); return (k+ss(x-k))*b_['h']/n

# ---------------- 3. the streets are built on the same board (marker fills sweep in)
ASPH = mixc(INK, PAPER, .55); GRASS = mixc(A[2], PAPER, .45); WHITE = (255, 255, 255)
def to_poly(pts, tp): return [tp(x, z) for x, z in pts]
def dashes(d, tp, k, pts, w=.035, dash=.2, gap=.17):
    P, s = K.resample(pts, .01); i = 0
    while i < len(P)-1:
        j = min(len(P)-1, i+int(dash/.01)); d.line([tp(*P[i]), tp(*P[j])], fill=WHITE+(235,), width=max(1, int(w*k))); i = j+int(gap/.01)
def cross_fill(d, tp, k):
    for x0, z0, x1, z1 in ((-CW, -RI-.05, CW, -.8), (-CW, .8, CW, RI+.05), (-RI-.05, -CW, -.8, CW), (.8, -CW, RI+.05, CW)):
        d.rectangle([tp(x0, z0), tp(x1, z1)], fill=ASPH+(255,))
    d.polygon(to_poly(K.circle(0, 0, 1.0), tp), fill=ASPH+(255,))
    for i in range(0, 60): d.line([tp(-CW+.05, -RI+i*.12), tp(CW-.05, -RI+i*.12+.03)], fill=ASPH[:2]+(ASPH[2]+8, 40), width=2)   # marker streaks
    d.polygon(to_poly(K.circle(0, 0, .45), tp), fill=GRASS+(255,))
    for a, b in (((0, -RI), (0, -1.02)), ((0, 1.02), (0, RI)), ((-RI, 0), (-1.02, 0)), ((1.02, 0), (RI, 0))): dashes(d, tp, k, [a, b])
    dashes(d, tp, k, K.circle(0, 0, .72, 120), dash=.12, gap=.12)
def ring_fill(d, tp, k):
    d.polygon(to_poly(K.rrect(-RO, -RO, RO, RO, .45), tp), fill=ASPH+(255,)); d.polygon(to_poly(K.rrect(-RI, -RI, RI, RI, .25), tp), fill=(0, 0, 0, 0))
    dashes(d, tp, k, K.rrect(-RC, -RC, RC, RC, .35))
F1, F2 = RISE_END-.3, RISE_END+.15
bd.fill(cross_fill, F1, .5, mask='radial', feather=.35)
bd.fill(ring_fill, F2, .65, mask='angle', a0=-math.pi/2, feather=.5)
ROAD_END = F2+.65

# ---------------- 4. the pen draws trees (circles) that pop up in 3D
TREES = []
t = ROAD_END+.02
for sx, sz, sw, _ in QUADS:
    for x, z in ((2.05, 1.05), (1.0, 2.05)):
        if sw: x, z = z, x
        TREES.append(dict(x=sx*x, z=sz*z, t=t)); S(K.circle(sx*x, sz*z, .24, 40), .05, w=.022, gap=.012)
for tr in TREES: tr['pop'] = tr['t']+.06

# ---------------- 5. the pen draws cars on the streets, each one drives off once it is coloured
def corner(cx, cz, r, a0, a1): return K.arc(cx, cz, r, a0, a1, 12)
LI = RC-.22                                        # clockwise ring traffic keeps to the inner lane
rnd = lambda a0, a1: K.arc(0, 0, .72, a0, a1, 30)
CARS = [('sedan', A[0], [(-3.3, .22), (-.95, .22)]+rnd(math.atan2(.22, -.69), math.atan2(.22, .69))+[(.95, .22), (3.4, .22)]),
        ('hatch', A[2], [(.22, 3.3), (.22, .95)]+rnd(math.atan2(.69, .22), math.atan2(-.69, .22))+[(.22, -.95), (.22, -3.4)]),
        ('sedan', mixc(INK, PAPER, .25), [(3.3, -.22), (.95, -.22)]+rnd(math.atan2(-.22, .69), math.atan2(-.22, -.69)-2*math.pi*0)+[(-.95, -.22), (-3.4, -.22)]),
        ('suv', A[1], [(-2.4, -LI), (LI-.35, -LI)]+corner(LI-.35, -LI+.35, .35, -math.pi/2, 0)+[(LI, -LI+.35), (LI, 3.0)]),
        ('pickup', A[3], [(LI, -1.4), (LI, LI-.35)]+corner(LI-.35, LI-.35, .35, 0, math.pi/2)+[(LI-.35, LI), (-3.0, LI)]),
        ('van', (250, 250, 252), [(-LI, 2.4), (-LI, -LI+.35)]+corner(-LI+.35, -LI+.35, .35, math.pi, 1.5*math.pi)+[(-LI+.35, -LI), (3.0, -LI)])]
# the top roundabout arc must go the short way (counter-clockwise on screen): fix the angle wrap
c3 = CARS[2]; a0, a1 = math.atan2(-.22, .69), math.atan2(-.22, -.69)+2*math.pi*0
CARS[2] = (c3[0], c3[1], [(3.3, -.22), (.95, -.22)]+K.arc(0, 0, .72, a0, a1-0, 30)+[(-.95, -.22), (-3.4, -.22)])
C0, CDT = ROAD_END+.6, .4
for i, (kind, col, path) in enumerate(CARS):
    bd.car(K.Car(kind, col, ink=INK), path, C0+i*CDT, trace=.3, colour_in=.12, speed=1.5)
CARS_END = C0+(len(CARS)-1)*CDT+.3+.12

# ---------------- 3D shot
STREET0, STREET1, UP = 9.3, 10.5, 11.7
cam_path = cam.OrbitPath([(0.0, (0, 0, 0), 15.5, 20, 45, 0., .9),               # hook at 45 degrees
                          (1.5, (0, 0, 0), 14.5, 30, 64, .01, .9),
                          (2.7, (0, 0, 0), 14.0, 42, 89, 0., .9),                # straight down while the plan is drawn
                          (DRAW_END+.25, (0, .2, 0), 13.0, 55, 78, 0., .9),
                          (R0+1.2, (0, .9, 0), 11.0, 78, 36, .03, .9),           # low enough for the towers to read as they rise
                          (F1+.3, (0, .4, 0), 12.0, 102, 52, -.02, .9),          # the streets fill
                          (C0, (0, .3, 0), 11.5, 122, 42, .02, .9),
                          (C0+1.25, (.6, .25, .1), 6.5, 102, 18, -.03, .9),       # swoop down toward the street
                          (STREET0, (-.9, .15, -.25), 4.1, 90, 1., 0., .92),     # 0 degrees: eye level in the outgoing lane, cars pass close by
                          (STREET1, (-1.3, .16, -.23), 3.9, 92, 2.5, .02, .92),
                          (UP, (0, 0, 0), 15.0, 140, 89, 0., .9),                # rocket up: straight down on the finished city
                          (DUR, (0, 0, 0), 14.5, 165, 50, 0., .9)], ymin=.1)
def uni(t):
    blds = [dict(b_, g=g(b_, t)) for b_ in BLD]; obs = []
    for tr in TREES:
        p = spring((t-tr['pop'])/.4)
        if p > .01: obs += [dict(type='sphere', pos=(tr['x'], .25*p, tr['z']), size=.24*p, col=2), dict(type='sphere', pos=(tr['x']+.11, .33*p, tr['z']-.08), size=.15*p, col=2)]
    return dict(uBoard=[B, B], uInkK=1., uHatch=1., **r3d.buildings(blds), **r3d.objects(obs), **bd.cars3d(t))
SHOTS = [Shot('board', 0, DUR, cam_path, uniforms=uni, screen=bd.texture)]

# ---------------- pen (guide dot) in 3D, then drawn by the overlay
TOWERS = [b_ for b_ in BLD if b_['tower']]
def ring_pt(a): c, s = math.cos(a), math.sin(a); m = max(abs(c), abs(s)); return (RC*c/m, 0., RC*s/m)
def pen3d(t):
    for i, b_ in enumerate(TOWERS):                               # ride the rising tower roofs, glide between them
        if b_['ts']-.18 <= t < b_['ts']+b_['dur']*.8:
            x, z = b_['pos']
            if t < b_['ts']:
                prev = TOWERS[i-1] if i else None; p0 = (prev['pos'][0], vis_h(prev, t)+.06, prev['pos'][1]) if prev else (x, 0., z)
                q = eio((t-(b_['ts']-.18))/.18); return tuple(p0[k]+((x, .06, z)[k]-p0[k])*q for k in range(3))
            return (x, vis_h(b_, t)+.06, z)
    if F1 <= t < F1+.5: a = -math.pi/2+eo((t-F1)/.5)*2*math.pi; return (.72*math.cos(a), 0., .72*math.sin(a))
    if F2 <= t < F2+.65: return ring_pt(-math.pi/2+eo((t-F2)/.65)*2*math.pi)
    if t >= CARS_END: q = eio((t-CARS_END)/.6); p0 = PEN_LAST; return (p0[0]*(1-q), p0[1]*(1-q)+.75*q+.06*math.sin(t*3)*q, p0[2]*(1-q))   # hover over the roundabout
    return bd.pen(t)
PEN_LAST = next(p for p in (bd.pen(CARS_END-k/30) for k in range(1, 90)) if p is not None)
def pen_or_rest(t):
    for k in range(0, 60):
        p = pen3d(t-k/30)
        if p is not None: return p, k == 0
    return (0., 0., 0.), False
DOT = O.soft_dot(19, A[2]); GLOW = O.soft_dot(52, A[2], 80); SPK = [O.soft_dot(6, c) for c in (A[0], A[1], A[2])]
RIPPLES = [st_round.t1, DRAW_END]+[b_['ts'] for b_ in TOWERS]+[F1+.5, F2+.65]+[c['t0']+c['trace'] for c in bd.cars]
WHITE_ = (255, 255, 255); tp = O.text_paint
MORPH = O.Morph([dict(t=0., w=900, h=250, fill=WHITE_, x=540, y=400, paint=tp(FONTS, [('هاي المدينة كلها', 80, INK), ('رسمتها نقطة وحدة', 80, A[0])], pre=.4)),
                 dict(t=1.75, w=360, h=124, fill=A[0], x=540, y=412, paint=tp(FONTS, [('الأساس', 70, WHITE_)])),
                 dict(t=R0, w=400, h=124, fill=A[1], x=540, y=412, paint=tp(FONTS, [('البنايات', 70, WHITE_)])),
                 dict(t=F1, w=360, h=124, fill=A[2], x=540, y=412, paint=tp(FONTS, [('الطريق', 70, INK)])),
                 dict(t=C0, w=360, h=124, fill=A[3], x=540, y=412, paint=tp(FONTS, [('الحركة', 70, INK)])),
                 dict(t=UP+.35, w=820, h=300, fill=WHITE_, x=540, y=428, paint=tp(FONTS, [('دزه لواحد', 80, INK), ('بادي من الصفر', 80, A[0]), ('انرسم بالكود ويا Claude', 40, mixc(INK, PAPER, .35), True)], gap=86))],
                shadow=A[0])
LINES = [('كل شي يبدي بنقطة', .25, 1.65), ('أول شي ترسم الأساس', 1.75, DRAW_END), ('وتبني بناية بناية', R0, F1-.05),
         ('بعدين تسوي الطريق', F1, C0-.05), ('وبعدها تجي الحركة', C0, STREET1+.4), ('حسابك هم هيج يكبر', STREET1+.5, DUR-.1)]
CW_, CPH = [], []
for txt, a_, b_ in LINES:                                         # silent video: words revealed across each caption's time
    ws_ = txt.split(); n = len(ws_); i0 = len(CW_); span = min(1.1, (b_-a_)*.6)
    for k, w in enumerate(ws_): CW_.append(dict(t=w, s=a_+span*k/n, e=a_+span*(k+1)/n if k < n-1 else b_-.3))
    CPH.append((i0, len(CW_)-1))
CAPS = O.Captions(CW_, CPH, FONTS, ink=INK, hi=A[0])
ALL_TEXT = [w['t'] for w in CW_]+['هاي المدينة كلها', 'رسمتها نقطة وحدة', 'الأساس', 'البنايات', 'الطريق', 'الحركة', 'دزه لواحد', 'بادي من الصفر', 'انرسم بالكود ويا Claude']
def overlay(cv, t, meta, qc):
    cv = overlay_pen(cv, t, meta, qc)
    qc.text(MORPH.draw(cv, t)); cb = []; CAPS.draw(cv, t, cb)
    for b_ in cb: qc.text(b_)
    return O.flash(cv, t, [UP-.55], k=.25)
def overlay_pen(cv, t, meta, qc):
    trail = []
    for k in range(10, 0, -1):
        p, _ = pen_or_rest(t-k/90); sp = cam.proj(meta, p)
        if sp: trail.append(sp)
    for k, sp in enumerate(trail): O.paste(cv, DOT, sp[0], sp[1], .35+.06*k, .12+.04*k)
    p, active = pen_or_rest(t); sp = cam.proj(meta, p)
    if sp:
        for tr in RIPPLES:
            q = (t-tr)/.45
            if 0 <= q < 1: O.ring(cv, sp[0], sp[1], q, A[2], SPK)
        O.paste(cv, GLOW, sp[0], sp[1], 1., .9 if active else .6); O.paste(cv, DOT, sp[0], sp[1], 1.+.08*math.sin(t*9) if active else .9)
    return cv

def sound(Ax):
    Ax.music(bpm=BPM, chords='C G Am F', style='pad+pluck', level=-17)
    for s in bd.strokes: Ax.scribble(s.t0, s.t1, .9)
    for c in bd.cars: Ax.scribble(c['t0'], c['t0']+c['trace'], 1.); Ax.pop(c['t0']+c['trace'], 820, .45); Ax.whoosh(c['go'], .6, .25)
    for b_ in BLD: Ax.pop(b_['ts'], 380+120*(b_['tower']), .35 if b_['tower'] else .2)
    Ax.riser(R0, RISE_END, .5); Ax.boom(RISE_END, .35)
    Ax.whoosh(F1, .55, .5); Ax.whoosh(F2, .7, .5)
    for tr in TREES: Ax.pop(tr['pop'], 1000, .3)
    Ax.chime(st_round.t1, 79, .35); Ax.chime(DRAW_END, 84, .35)
    Ax.whoosh(C0+.5, .8, .5); Ax.whoosh(UP-.7, .8, .6); Ax.boom(UP, .3); Ax.chime(UP+.35, 76, .45); Ax.chime(UP+.6, 83, .35)
    for s_ in MORPH.S[1:]: Ax.pop(s_['t']-.05, 700, .3)
