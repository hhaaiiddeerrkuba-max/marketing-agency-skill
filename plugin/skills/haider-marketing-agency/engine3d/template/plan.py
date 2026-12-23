"""PLAN for one 3D video - the only file to edit. This copy is a working 6-second DEMO (device -> dive -> hub map -> free 3D objects)
showing every engine piece; replace the content, keep the structure.

Order of work: words/timings -> SHOTS (3D) -> overlay() (2D: morph object, host sticker, dot, labels, captions) -> sound() -> make.py.
All times come from word timings (W[i]['s']) for voice videos, or from the caption timeline for silent ones. Never guess seconds.
Colours: PROFILE env var or the line below picks the palette; nothing else in here hard-codes a colour.
"""
import os, sys, glob, math
for _p in (os.environ.get('ENGINE3D'), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), *glob.glob('/root/.claude/skills/**/engine3d', recursive=True), *glob.glob('/mnt/skills/**/engine3d', recursive=True)):
    if _p and os.path.exists(os.path.join(_p, 'scene.html')): sys.path.insert(0, os.path.abspath(_p)); break
from PIL import Image, ImageDraw
import cam, r3d, palette, overlay as O
from cam import ss, eio, eo, spring, pop, pulse, clamp
from shot import Shot

# ------------------------------------------------------------------ basics
NAME = os.environ.get('NAME', 'demo_3d'); FPS = 30; BPM = 100; DUR = 6.0
SIZE3D = (720, 1280)                 # 3D render size (upscaled to 1080x1920). 900x1600 for hero pieces; 720x1280 for speed.
PAL = palette.make(os.environ.get('PROFILE', 'CLEAN'))          # 'CLEAN' | 'WARM' | 'NIGHT' | palette.make(custom={...}) from the identity card
FONTS = O.Fonts(os.environ.get('FONT_BOLD', 'fonts/Tajawal-Black.ttf'), os.environ.get('FONT_MED', 'fonts/Tajawal-Regular.ttf'))
INK, WHITE = PAL.rgb('ink'), (255, 255, 255); A = [PAL.acc(i) for i in range(6)]; BASE = PAL.rgb('base')

# ------------------------------------------------------------------ words (silent demo: on-screen caption timeline)
# For a voice video: W = words.from_srt('words.srt'); W, SEGS, DUR = words.tighten(W); PH = words.phrases(W)
W = [dict(t=x, s=s, e=e) for x, s, e in (('مثال', .25, .6), ('قصير', .6, 1.0), ('للمحرك', 1.0, 1.5),
     ('نغطس', 1.85, 2.2), ('جوة', 2.2, 2.45), ('الشاشة', 2.45, 2.95), ('وبعدين', 4.45, 4.8), ('أي', 4.8, 5.0), ('شكل', 5.0, 5.4))]
PH = [(0, 2), (3, 5), (6, 8)]

# ------------------------------------------------------------------ timeline anchors
DIVE0, CUT = .85, 1.75               # phone -> screen dive
WHIP0, CUT2 = 4.12, 4.3              # hub whips out, free scene whips in
FOV_PH, FOV_TEX = .75, 1.0
FOV_MATCH = cam.dive_match(FOV_PH, 2.6, 1.49, FOV_TEX)

# ------------------------------------------------------------------ textures
def ui(t, w=540, h=1170):
    """Phone screen content (any app-like UI drawn in code with the palette)."""
    im = Image.new('RGB', (w, h), BASE); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 150], fill=WHITE); O.paste(im, O.sprite('مشروعي', 40, INK, FONTS.bold)[0], w/2, 100, 1/O.SS)
    for k in range(3):
        y = 260+k*230; q = spring((t-.15-k*.12)/.4)
        if q <= 0: continue
        d.rounded_rectangle([40, y, w-40, y+190], 36, fill=WHITE); d.ellipse([w-150, y+45, w-60, y+135], fill=A[k % 3])
        d.rounded_rectangle([90, y+60, w-190, y+82], 11, fill=A[4]); d.rounded_rectangle([170, y+110, w-190, y+130], 10, fill=(225, 225, 232))
    if t > .45:
        for k in range(3): yy = 1000-8*max(0, math.sin(t*9-k*.9)); d.ellipse([90+k*44-11, yy-11, 90+k*44+11, yy+11], fill=A[0])
    return im


def card_tex(t, w=600, h=400):
    im = Image.new('RGB', (w, h), BASE); O.paste(im, O.sprite('أي شكل', 120, INK, FONTS.bold)[0], w/2, h/2-10, 1/O.SS)
    ImageDraw.Draw(im).rounded_rectangle([60, h-70, w-60, h-48], 11, fill=A[1]); return im


# ------------------------------------------------------------------ 3D shots
N_D = 6; RING = 3.6
ICONS = [10, 11, 12, 13, 15, 1]            # chat, pin, gift, heart, star, globe (see icon library in references/3d-method.md)
LBL = ['رسالة', 'موقع', 'هدية', 'قلب', 'نجمة', 'العالم']
def lbl_t(i): return CUT+.15+i*.08


def phone_view(t):
    v = cam.device_view(t, DIVE0, CUT, beat_fn=lambda x: cam.beat(x, BPM)); v['fov'] = FOV_PH; return v


hub_path = cam.Path([(DIVE0, (0, 11, 12.5), (0, .3, 0), 0.), (CUT, (2.6, 7.0, 8.6), (.6, .4, .6), -.08),            # dive lands here
                     (2.7, (6.6, 3.8, 4.6), (.8, .7, -.2), .10), (3.5, (-1.5, 8.2, 8.8), (0, .4, 0), -.05), (WHIP0, (-6.6, 5.2, -1.0), (0, .7, 0), .07)])


def hub_view(t):
    v = hub_path(t); v['fov'] = FOV_MATCH+(.9-FOV_MATCH)*eio((t-CUT)/.7)       # = FOV_MATCH up to the cut (also in the cross-fade), then widens
    if t > WHIP0: v = cam.whip(v, t, WHIP0, CUT2, angle=1.2, roll=.25, out=True)
    return v


def hub_uni(t):
    return dict(uN=N_D, uRing=RING, uIcon=ICONS+[0]*6, uIconCol=[0, 1, 2, 3, 4, 0]+[0]*6,
                uPop=[pop(t, DIVE0+.1+i*.07) for i in range(N_D)]+[0.]*6, uGlow=[pulse(t, lbl_t(i)+.1, .3) for i in range(N_D)]+[0.]*6,
                uPath=ss((t-(DIVE0+.1))/1.1), uHub=1+.25*math.sin(math.pi*clamp((t-2.7)/.8)), uSats=1., uSpin=.5)


free_path = cam.Path([(CUT2, (0, 2.3, 8.4), (0, 1.25, 0), .06, .85), (DUR, (1.0, 1.6, 5.6), (0, 1.15, 0), -.04, .8)])


def free_view(t):
    v = free_path(t)
    if t < CUT2+.16: v = cam.whip(v, t, CUT2, CUT2+.16, angle=-1.0, roll=-.2, out=False)
    return v


def free_uni(t):
    b = cam.beat(t, BPM); obs = [
        dict(type='icon', pos=(-1.55, 0, .2), size=.75*pop(t, CUT2+.05), x=13, col=1, rot=(0, t*1.3, 0)),
        dict(type='icon', pos=(0, .12*abs(math.sin(t*4)), -.35), size=.9*pop(t, CUT2+.12), x=15, col=3, rot=(0, -t*1.1, 0)),
        dict(type='icon', pos=(1.55, 0, .2), size=.75*pop(t, CUT2+.19), x=12, col=2, rot=(0, t*.9, 0)),
        dict(type='torus', pos=(0, 1.95+.05*math.sin(t*2), -1.45), size=(1.15, .05, 0), col=0, rot=(1.57, 0, t*.4), emit=.3),
        dict(type='card', pos=(0, 1.95+.05*math.sin(t*2), -1.5), size=(.9*pop(t, CUT2+.3), .6*pop(t, CUT2+.3), .04), col=-1)]
    return dict(uGround=1., **r3d.objects(obs))


SHOTS = [Shot('device', 0, CUT, phone_view, fov=FOV_PH, screen=ui, inner=1, inner_mix=lambda t: ss((t-(DIVE0+.05))/.55), fov_tex=FOV_TEX),
         Shot('hub', CUT, CUT2, hub_view, uniforms=hub_uni, xfade_in=.13),
         Shot('free', CUT2, DUR, free_view, uniforms=free_uni, card=card_tex)]

# ------------------------------------------------------------------ 2D overlay
tp = O.text_paint
MORPH = O.Morph([dict(t=0., w=900, h=260, fill=WHITE, x=540, y=410, paint=tp(FONTS, [('مجسم ثلاثي الأبعاد', 84, INK), ('من الكود', 84, A[0])], pre=.4)),
                 dict(t=CUT-.05, w=560, h=150, fill=A[1], x=540, y=400, paint=tp(FONTS, [('نغطس بالشاشة', 70, WHITE)])),
                 dict(t=2.7, w=640, h=150, fill=WHITE, x=560, y=400, paint=tp(FONTS, [('خريطة الأفكار', 76, INK)])),
                 dict(t=CUT2+.1, w=230, h=230, fill=A[2], x=820, y=400, paint=tp(FONTS, [('3D', 110, WHITE)]))], shadow=A[0])


def placeholder_host(size=300):
    """Generic host if no head sticker is given (a head sticker from a real photo is per-video unless he says permanent)."""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([10, 10, size-10, size-10], fill=WHITE+(255,)); d.ellipse([26, 26, size-26, size-26], fill=A[0]+(255,))
    d.ellipse([size*.36, size*.26, size*.64, size*.54], fill=WHITE+(255,)); d.pieslice([size*.22, size*.56, size*.78, size*1.05], 180, 360, fill=WHITE+(255,)); return im


STICKER = os.environ.get('STICKER')
HOST = O.Host(Image.open(STICKER).convert('RGBA') if STICKER and os.path.exists(STICKER) else placeholder_host(), width=230,
              stops=[(0., 175, 1120, .9), (CUT+.1, 905, 1150, .85), (CUT2+.05, 170, 1150, .85)],
              nods=[w['s'] for w in W[::2]], shakes=[3.6], beat_fn=lambda t: cam.beat(t, BPM))
DOT = O.Dot(A[2], spark_cols=[A[0], A[1], A[2]])
CAPS = O.Captions(W, PH, FONTS, ink=INK, hi=A[0])
ALL_TEXT = [w['t'] for w in W]+LBL+['مجسم ثلاثي الأبعاد', 'من الكود', 'نغطس بالشاشة', 'خريطة الأفكار', '3D', 'مشروعي', 'أي شكل']


def overlay(cv, t, meta, qc):
    hits = [(th, x, y) for th, x, y in MORPH.hit_times()]
    hb = HOST.box(t)
    if meta['scene'] == 0 and 'uPM' in meta:                      # tap the first card on the phone screen
        p = cam.device_point(meta, .2, .8)
        if p: hits.append((.2, p[0], p[1]))
    if meta['scene'] == 1 and t < WHIP0:                           # district labels projected from the 3D positions
        lab = []
        for i in range(N_D):
            if t < lbl_t(i): continue
            p = cam.proj(meta, cam.hub_pos(i, N_D, RING)+[0, 2.0+.5*(i % 2), 0])
            if not p or not (500 < p[1] < 1260): continue
            lab.append((p, i))
        for p, i in sorted(lab, key=lambda z: -z[0][2]):
            q = spring((t-lbl_t(i))/.3); out = clamp((WHIP0-t)/.12); sc = .55+.45*min(1.1, q)
            if O.inter(O.label_box(LBL[i], p[0], p[1], FONTS, INK, sc), hb, 24): continue       # never under the sticker
            qc.text(O.label(cv, LBL[i], p[0], p[1], FONTS, INK, A[[0, 1, 2, 3, 4, 0][i]], a=out, sc=sc))
            hits.append((lbl_t(i), p[0], p[1]))
    qc.text(MORPH.draw(cv, t))
    cb = []; CAPS.draw(cv, t, cb)
    for b in cb: qc.text(b)
    HOST.draw(cv, t); qc.face(hb)                                 # sticker on top; QC: 0 overlap with any text box
    cv = O.flash(cv, t, [CUT, CUT2])
    DOT.draw(cv, t, hits)
    return cv


# ------------------------------------------------------------------ sound
def sound(A_):
    A_.music(bpm=BPM, chords='Dm Bb F C', style='pad+pluck', level=-16)          # no voice here; with voice: A_.voice_file('voice.m4a', SEGS)
    A_.click(.05); A_.whoosh(DIVE0, .7, .6); A_.pop(CUT, 620, .8)
    for i in range(N_D): A_.pop(DIVE0+.1+i*.07, 900+i*70, .45)
    for i in range(N_D): A_.chime(lbl_t(i), [72, 74, 76, 79, 81, 84][i], .5)
    for s in MORPH.S[1:]: A_.pop(s['t']-.05, 700, .5)
    A_.whoosh(WHIP0-.08, .4, .8); A_.pop(CUT2, 560, .8)
    for k in range(3): A_.pop(CUT2+.05+k*.07, 1000+k*120, .5)
