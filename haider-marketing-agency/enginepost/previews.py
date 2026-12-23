"""previews — one realistic static example image per identity option (post mode).

    python3 previews.py OUT_DIR [--pal '{"primary":"#..."}'] [--only CODE,CODE] [--size 360]

Each option code (B1, M05, ANI-TRAIL, CAM-ORBIT, OB-GIFT ...) has a renderer that shows
what the option BECOMES in a still post (see references/post-design.md, the mapping
table). Re-run with the user's palette to get examples in their own colours.
"""
import math, os, sys, json, time
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from postkit import Post, hx
import objects3d as O
import cairocffi as cairo

TB, TM, TR, LZ = 'Tajawal-ExtraBold', 'Tajawal-Medium', 'Tajawal-Regular', 'Lalezar-Regular'
PW, PH = 360, 450          # preview size (4:5, like a post)
R = {}                      # code -> renderer(p)
PAL = None


def reg(*codes):
    def d(f):
        for c in codes:
            R[c] = f
        return f
    return d


# ------------------------------------------------------------------ helpers
def new(bg=None):
    return Post(PW, PH, PAL, ss=2, bg=bg)


def soft_bg(p, dark=False):
    if dark:
        p.gradient('#14173A', '#070818', 100)
        p.blobs([(60, 60, 90, 'primary'), (320, 420, 110, 'secondary')], blur=50, op=0.55)
    else:
        p.gradient('background', '#FFFFFF', 100)
        p.blobs([(40, 40, 90, 'primary'), (330, 420, 110, 'secondary'), (330, 60, 50, 'accent')], blur=55, op=0.35)


def head(p, t='عرض خاص', y=80, size=44, color='ink', font=TB, x=None):
    return p.text(t, font, size, color, cx=PW / 2 if x is None else x, cy=y)


def sub(p, t='اكتشف الجديد اليوم', y=128, size=20, color='muted'):
    return p.text(t, TM, size, color, cx=PW / 2, cy=y)


def obj(p, code, s, cx, cy, sh=True):
    p.put(O.OBJECTS[code][1](p, s), cx, cy, shadow=dict(dx=6, dy=12, s=10, op=0.2) if sh else None)


def card(p, x, y, w, h, r=22, col='surface', sh=0.16, rim=True):
    m = p.rr_mask(x, y, w, h, r)
    if sh:
        p.shadow(m, dy=10, s=16, op=sh)
    p.fill(col, m)
    if rim:
        p.rim(m, 0.4, 1.5)
    return m


def chip(p, t, cx, cy, col='primary', tc='surface', size=16):
    x, y, w, h = p.text(t, TB, size, tc, cx=cx, cy=cy, place=False)
    m = p.rr_mask(cx - w / 2 - 12, cy - h / 2 + 2, w + 24, h - 4, (h - 4) / 2)
    p.fill(col, m)
    p.text(t, TB, size, tc, cx=cx, cy=cy)


def poly(c, pts):
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)
    c.close_path()


def standard(p, dark=False, o='OB-GIFT', title='عرض خاص'):
    soft_bg(p, dark)
    head(p, title, 70, color='surface' if dark else 'ink')
    sub(p, 'خصم ٢٠٪ لهالأسبوع', 116, color='secondary' if dark else 'muted')
    obj(p, o, 170, PW / 2, 280)


def label(p, t):
    """small caption strip at the bottom: what the option becomes in a post."""
    m = p.rr_mask(16, PH - 46, PW - 32, 32, 16)
    p.fill('ink', m, op=0.72)
    p.text(t, TM, 15, 'surface', cx=PW / 2, cy=PH - 30)


# ================================================================== sizes Z*
@reg('Z1', 'Z2', 'Z3', 'Z4', 'Z5')
def r_sizes(p, code):
    soft_bg(p)
    w, h = {'Z1': (1080, 1920), 'Z2': (1080, 1350), 'Z3': (1080, 1080), 'Z4': (1920, 1080), 'Z5': (1280, 720)}[code]
    sc = min(260 / w, 330 / h)
    fw, fh = w * sc, h * sc
    x, y = PW / 2 - fw / 2, 200 - fh / 2
    m = card(p, x, y, fw, fh, 14, 'surface')
    g = new()
    inner = p.rr_mask(x + 6, y + 6, fw - 12, fh - 12, 10)
    p.fill('primary', inner, op=0.12)
    obj(p, 'OB-GIFT', min(fw, fh) * 0.45, PW / 2, y + fh * 0.6)
    p.text('عرض خاص', TB, max(12, min(fw, fh) * 0.13), 'ink', cx=PW / 2, cy=y + fh * 0.2)
    p.text(f'{w}×{h}', TB, 22, 'primary', cx=PW / 2, cy=390, rtl=False)


# ================================================================== backgrounds B*
def bg_scene(p, dark=False):
    head(p, 'عرض خاص', 190, 46, 'surface' if dark else 'ink')
    sub(p, 'خلفية البوست', 240, 20, 'secondary' if dark else 'muted')


@reg('B1')
def r_b1(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.blobs([(60, 80, 120, 'primary'), (320, 380, 140, 'secondary'), (300, 70, 70, 'accent'), (70, 400, 60, 'highlight')], blur=45, op=0.7)
    bg_scene(p)


@reg('B2', 'BG-MESH')
def r_mesh(p, c):
    p.gradient('primary', 'secondary', 60)
    p.blobs([(80, 360, 160, 'accent'), (300, 80, 150, '#FF7AB6'), (330, 360, 120, 'secondary')], blur=70, op=0.75)
    bg_scene(p, True)


@reg('B3')
def r_b3(p, c):
    p.gradient('background', 'background', 90)
    bg_scene(p)


@reg('B4', 'BG-GRAIN')
def r_grain(p, c):
    p.gradient('#2A2F5A', '#C98B6B', 120)
    p.grain(0.07, 3)
    bg_scene(p, True)


@reg('B5')
def r_b5(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.blobs([(80, 100, 110, 'primary'), (300, 330, 120, 'secondary'), (300, 90, 60, 'accent')], blur=30, op=0.9)
    for (x, y, w, h) in ((30, 60, 220, 300), (110, 120, 220, 290)):
        p.glass(p.rr_mask(x, y, w, h, 30), refr=10, bezel=14, frost=10, tint=0.18)
    bg_scene(p)


@reg('B6')
def r_b6(p, c):
    p.gradient('#F3EBDD', '#E8DCC6', 90)
    rng = np.random.default_rng(2)
    n = cv2.GaussianBlur(rng.random((p.H, p.W)).astype(np.float32), (0, 0), 1.2)
    weave = (np.sin(np.arange(p.W)[None, :] * 0.5) * np.sin(np.arange(p.H)[:, None] * 0.5)).astype(np.float32)
    p.C *= (0.95 + 0.06 * n + 0.02 * weave)[..., None]
    bg_scene(p)


@reg('B7')
def r_b7(p, c):
    p.gradient('#151838', '#05060F', 100)
    p.glow(p.circle_mask(180, 160, 60), 'primary', 60, 0.6)
    bg_scene(p, True)


@reg('BG-AURORA')
def r_aur(p, c):
    p.gradient('#0B1030', '#04050F', 100)
    for y, col, op in ((120, 'secondary', .7), (170, 'primary', .7), (220, '#FF9EBB', .5)):
        m = p.mask(lambda c, y=y: (c.move_to(-20, y), c.curve_to(100, y - 60, 240, y + 60, 380, y - 20), c.set_line_width(36), c.stroke()))
        p.glow(m, col, 18, op)
    head(p, 'عرض خاص', 330, 42, 'surface')


@reg('BG-BLUEPRINT')
def r_bp(p, c):
    p.gradient('#1C4E9E', '#163E80', 90)
    p.draw(lambda c: ([(c.move_to(x, 0), c.line_to(x, PH)) for x in range(0, PW, 12)], [(c.move_to(0, y), c.line_to(PW, y)) for y in range(0, PH, 12)],
                      c.set_source_rgba(1, 1, 1, .08), c.set_line_width(.6), c.stroke(),
                      [(c.move_to(x, 0), c.line_to(x, PH)) for x in range(0, PW, 60)], [(c.move_to(0, y), c.line_to(PW, y)) for y in range(0, PH, 60)],
                      c.set_source_rgba(1, 1, 1, .25), c.set_line_width(1), c.stroke(),
                      c.arc(180, 300, 70, 0, 2 * math.pi), c.rectangle(110, 230, 140, 140), c.set_source_rgba(1, 1, 1, .8), c.set_line_width(1.5), c.stroke()))
    head(p, 'مخطط المشروع', 120, 36, 'surface')


@reg('BG-DOTS', 'BG-HALFTONE', 'M23')
def r_dots(p, c):
    p.gradient('background', '#FFFFFF', 90)
    pop = c != 'BG-DOTS'
    def d(cx):
        for y in range(8, PH, 18):
            for x in range(8, PW, 18):
                dd = math.hypot(x - 180, y - 225) / 260
                r = (2 + 6 * (1 - dd)) if not pop else (1 + 8 * max(0, 1 - math.hypot(x - 300, y - 80) / 380))
                cx.arc(x, y, max(r, .6), 0, 2 * math.pi); cx.fill()
    p.fill('primary' if not pop else '#E0405E', p.mask(d), op=0.35 if not pop else 0.8)
    head(p, 'عرض خاص', 225, 46)


@reg('BG-ISO')
def r_iso(p, c):
    p.gradient('background', '#FFFFFF', 90)
    def d(cx):
        for k in range(-30, 40):
            cx.move_to(k * 24, 0); cx.line_to(k * 24 + PH * math.tan(math.radians(60)), PH)
            cx.move_to(k * 24, 0); cx.line_to(k * 24 - PH * math.tan(math.radians(60)), PH)
        cx.set_line_width(0.8); cx.stroke()
    p.fill('primary', p.mask(d), op=0.18)
    obj(p, 'OB-CUBE', 120, 180, 300)
    head(p, 'عرض خاص', 120, 42)


@reg('BG-WAVES')
def r_waves(p, c):
    p.gradient('background', '#FFFFFF', 90)
    for i, col in enumerate(['secondary', 'primary', 'accent']):
        y0 = 300 + i * 40
        m = p.mask(lambda cx, y0=y0, i=i: (cx.move_to(0, y0), cx.curve_to(90, y0 - 50, 200, y0 + 50, 360, y0 - 20 - i * 10), cx.line_to(360, 450), cx.line_to(0, 450), cx.close_path(), cx.fill()))
        p.fill(col, m, op=0.55)
    head(p, 'عرض خاص', 150, 46)


@reg('BG-BLOB', 'M21')
def r_blob(p, c):
    p.gradient('#1A1446', '#0B0A22', 100)
    m = np.zeros((p.H, p.W), np.float32)
    for cx_, cy_, r in ((120, 260, 70), (200, 300, 60), (250, 220, 45), (170, 360, 40)):
        m = np.maximum(m, p.circle_mask(cx_, cy_, r))
    m = p.blur(m, 14 * p.K); m = np.clip((m - 0.45) * 8, 0, 1)
    nx, ny, nz = O.inflate(m)
    p.over(O.shade(nx, ny, nz, p.col('primary'), 'gloss'), m)
    head(p, 'عرض خاص', 100, 42, 'surface')


@reg('BG-BOKEH')
def r_bokeh(p, c):
    p.gradient('#2B1838', '#0B0A1A', 100)
    rng = np.random.default_rng(5)
    for i in range(22):
        x, y, r = rng.uniform(0, PW), rng.uniform(0, PH), rng.uniform(10, 40)
        m = p.circle_mask(x, y, r)
        p.fill(['accent', '#FFD9A0', 'secondary', '#FF9EBB'][i % 4], p.blur(m, 2 * p.K), op=rng.uniform(.2, .55))
        p.rim(m, 0.15, 1)
    head(p, 'عرض خاص', 225, 46, 'surface')


@reg('BG-RAYS', 'LI-GOLD')
def r_rays(p, c):
    p.gradient('#1B1530', '#0C0A18', 100) if c == 'BG-RAYS' else p.gradient('#3A2418', '#120A06', 100)
    m = p.mask(lambda cx: ([(cx.move_to(150 + k * 10, -10), cx.line_to(40 + k * 70, PH), cx.line_to(80 + k * 70, PH), cx.close_path()) for k in range(4)], cx.fill()))
    p.fill('#FFE2A8', p.blur(m, 8 * p.K), op=0.35)
    if c == 'LI-GOLD':
        obj(p, 'OB-BOTTLE', 180, 180, 300)
    head(p, 'عرض خاص', 120, 44, 'surface')


@reg('BG-PARTICLES', 'M17')
def r_part(p, c):
    soft_bg(p, True)
    rng = np.random.default_rng(8)
    for i in range(90):
        x, y, r = rng.uniform(0, PW), rng.uniform(0, PH), rng.uniform(.8, 3.2)
        p.fill(['surface', 'secondary', 'accent'][i % 3], p.blur(p.circle_mask(x, y, r), r * .6 * p.K), op=rng.uniform(.4, 1))
    head(p, 'عرض خاص', 225, 46, 'surface')


@reg('BG-WARP')
def r_warp(p, c):
    p.gradient('#05060F', '#0E1030', 100)
    rng = np.random.default_rng(3)
    def d(cx):
        for i in range(160):
            a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(20, 120); L = rng.uniform(20, 120)
            cx.move_to(180 + r0 * math.cos(a), 225 + r0 * math.sin(a)); cx.line_to(180 + (r0 + L) * math.cos(a), 225 + (r0 + L) * math.sin(a))
        cx.set_line_width(1.1); cx.set_line_cap(cairo.LINE_CAP_ROUND); cx.stroke()
    p.fill('surface', p.mask(d), op=0.7)
    head(p, 'انطلاق', 225, 48, 'surface')


@reg('BG-CODE')
def r_code(p, c):
    p.gradient('#040A08', '#02110A', 100)
    rng = np.random.default_rng(4)
    for x in range(10, PW, 22):
        y0 = rng.uniform(-200, 200)
        for k in range(14):
            t = str(rng.integers(0, 10))
            p.text(t, TB, 14, 'highlight', cx=x, cy=y0 + k * 22, rtl=False, op=max(0.08, 1 - k * 0.07))
    head(p, 'كود', 225, 52, 'surface')


@reg('BG-SYNTH', 'M11')
def r_synth(p, c):
    p.gradient('#2A0B4A', '#FF5E8A', 90)
    sun = p.circle_mask(180, 200, 90)
    yy = np.arange(p.H)[:, None] / p.K
    stripes = ((np.sin(yy * 0.6) > 0) | (yy < 190)).astype(np.float32)
    p.fill('#FFC24B', sun * stripes, op=1)
    def d(cx):
        for k in range(-12, 13):
            cx.move_to(180 + k * 8, 270); cx.line_to(180 + k * 60, 450)
        for j in range(8):
            y = 270 + (j ** 1.7) * 6
            cx.move_to(0, y); cx.line_to(360, y)
        cx.set_line_width(1.2); cx.stroke()
    p.fill('#0B0320', p.mask(lambda cx: (cx.rectangle(0, 270, 360, 180), cx.fill())))
    p.fill('#FF4FD8', p.mask(d), op=0.9)
    head(p, 'RETRO', 90, 50, 'surface') if False else p.text('RETRO', TB, 48, 'surface', cx=180, cy=90, rtl=False)


@reg('BG-RINGS', 'M34')
def r_rings(p, c):
    soft_bg(p, True)
    def d(cx):
        for r in range(30, 260, 28):
            cx.arc(180, 225, r, 0, 2 * math.pi); cx.new_sub_path()
        cx.set_line_width(1.4); cx.stroke()
    p.fill('secondary', p.mask(d), op=0.45)
    if c == 'M34':
        p.fill('accent', p.mask(lambda cx: (cx.arc(180, 225, 100, -1.2, 1.4), cx.set_line_width(6), cx.stroke())))
        p.text('87%', TB, 40, 'surface', cx=180, cy=225, rtl=False)
    else:
        head(p, 'عرض خاص', 225, 44, 'surface')


@reg('BG-STRIPES')
def r_stripes(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.fill('primary', p.mask(lambda cx: ([(poly(cx, [(k, 0), (k + 18, 0), (k + 18 - 450, 450), (k - 450, 450)])) for k in range(0, 900, 48)], cx.fill())), op=0.14)
    head(p, 'عرض خاص', 225, 46)


@reg('BG-MEMPHIS', 'M12')
def r_memphis(p, c):
    p.gradient('#FFF6E8', '#FFFFFF', 90)
    for (k, s, x, y, col) in (('tri', 70, 70, 80, 'accent'), ('zig', 90, 290, 90, 'primary'), ('plus', 50, 300, 360, 'secondary'),
                              ('half', 70, 60, 370, '#FF7AB6'), ('sq', 40, 200, 40, 'highlight')):
        p.put(O.memphis(p, s, k, col), x, y, shadow=dict(dx=4, dy=8, s=6, op=.2))
    obj(p, 'OB-TORUS', 70, 280, 230)
    head(p, 'عرض خاص', 225, 46)


@reg('BG-MARBLE', 'M35')
def r_marble(p, c):
    yy, xx = np.mgrid[0:p.H, 0:p.W].astype(np.float32) / p.K
    t = np.sin(xx * 0.03 + 3 * np.sin(yy * 0.02) + 2 * np.sin((xx + yy) * 0.011))
    t = (t + 1) / 2
    c1, c2, c3 = p.col('primary'), p.col('secondary'), p.col('background')
    p.C = c3 * (1 - t[..., None]) + (c1 * (t[..., None] > .5) + c2 * (t[..., None] <= .5)) * t[..., None] * 0.8 + c3 * 0.2 * t[..., None]
    head(p, 'عرض خاص', 225, 46, 'ink')


@reg('BG-SPOT', 'LI-SPOT')
def r_spot(p, c):
    p.gradient('#0B0C1E', '#05060F', 100)
    cone = p.mask(lambda cx: (poly(cx, [(160, -10), (200, -10), (300, 450), (60, 450)]), cx.fill()))
    p.fill('#FFF3D6', p.blur(cone, 10 * p.K), op=0.28)
    p.fill('#FFF3D6', p.blur(p.mask(lambda cx: (cx.save(), cx.translate(180, 400), cx.scale(1, .25), cx.arc(0, 0, 120, 0, 2 * math.pi), cx.restore(), cx.fill())), 6 * p.K), op=0.35)
    obj(p, 'OB-BOTTLE' if c == 'LI-SPOT' else 'OB-GIFT', 170, 180, 320)
    head(p, 'عرض خاص', 80, 42, 'surface')


@reg('BG-GLASSBLOBS')
def r_gblobs(p, c):
    p.gradient('background', '#FFFFFF', 90)
    for cx_, cy_, r, col in ((90, 150, 70, 'primary'), (260, 280, 90, 'secondary'), (250, 110, 45, 'accent')):
        p.fill(col, p.circle_mask(cx_, cy_, r))
    p.glass(p.rr_mask(30, 70, 300, 300, 34), refr=8, bezel=14, frost=34, tint=0.22)
    head(p, 'عرض خاص', 220, 44)


@reg('BG-TOPO')
def r_topo(p, c):
    p.gradient('#F4F1EA', '#ECE6DA', 90)
    yy, xx = np.mgrid[0:p.H, 0:p.W].astype(np.float32) / p.K
    f = np.sin(xx * .02) * np.cos(yy * .025) + 0.5 * np.sin((xx + yy) * 0.013)
    lines = np.clip(1 - np.abs(((f * 6) % 1) - 0.5) * 40, 0, 1)
    p.fill('primary', lines.astype(np.float32), op=0.25)
    head(p, 'عرض خاص', 225, 46)


@reg('BG-HEX')
def r_hex(p, c):
    soft_bg(p, True)
    def d(cx):
        s = 22
        for j in range(0, 14):
            for i in range(0, 10):
                x = i * s * 1.73 + (j % 2) * s * .87; y = j * s * 1.5
                for k in range(7):
                    a = math.pi / 6 + k * math.pi / 3
                    (cx.move_to if k == 0 else cx.line_to)(x + s * .95 * math.cos(a), y + s * .95 * math.sin(a))
        cx.set_line_width(1.2); cx.stroke()
    m = p.mask(d)
    yy, xx = np.mgrid[0:p.H, 0:p.W].astype(np.float32) / p.K
    wave = np.clip(1 - np.abs(np.hypot(xx - 180, yy - 225) - 120) / 50, 0.15, 1)
    p.fill('secondary', m * wave, op=0.8)
    head(p, 'عرض خاص', 225, 44, 'surface')


@reg('BG-CONFETTI')
def r_conf(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.put(O.confetti(p, 360, count=60, seed=9), 180, 225)
    m = p.rr_mask(80, 190, 200, 70, 35); p.shadow(m, dy=8, s=10, op=.18); p.clay(m, 'surface', .6, .12, 8)
    head(p, 'مبروك!', 225, 44)


@reg('BG-CLOUDS')
def r_clouds(p, c):
    p.gradient('#BFD9FF', '#F2F7FF', 90)
    for (x, y, s, op) in ((80, 120, 1.0, .9), (270, 90, .8, .8), (200, 360, 1.3, .95)):
        m = np.zeros((p.H, p.W), np.float32)
        for dx, dy, r in ((-40, 0, 30), (0, -15, 40), (40, 0, 30), (0, 10, 34)):
            m = np.maximum(m, p.circle_mask(x + dx * s, y + dy * s, r * s))
        nx, ny, nz = O.inflate(p.blur(m, 2 * p.K))
        p.over(O.shade(nx, ny, nz, np.array([1, 1, 1], np.float32), 'clay'), p.blur(m, 2 * p.K) * op)
    head(p, 'عرض خاص', 230, 46)


# ================================================================== edges R*, depth D*
@reg('R0', 'R1', 'R2', 'R3')
def r_edges(p, c):
    soft_bg(p)
    r = {'R0': 0, 'R1': 8, 'R2': 16, 'R3': 999}[c]
    card(p, 40, 90, 280, 170, min(r * 1.5, 85), 'surface')
    head(p, 'عرض خاص', 150, 36)
    chip(p, 'اطلب الآن', 180, 215, 'primary') if c != 'R0' else None
    if c == 'R0':
        p.fill('primary', p.rr_mask(120, 200, 120, 32, 0)); p.text('اطلب الآن', TB, 16, 'surface', cx=180, cy=216)
    for i in range(3):
        card(p, 40 + i * 98, 290, 84, 84, min(r, 42), ['primary', 'secondary', 'accent'][i], 0.15, False)


@reg('D0', 'D1', 'D2', 'D3', 'D4')
def r_depth(p, c):
    if c in ('D2', 'D4'):
        p.gradient('background', '#FFFFFF', 90)
        p.blobs([(90, 140, 90, 'primary'), (270, 320, 110, 'secondary'), (280, 110, 50, 'accent')], blur=25, op=0.95)
    else:
        soft_bg(p)
    if c == 'D0':
        p.fill('surface', p.rr_mask(40, 100, 280, 220, 20))
    elif c == 'D1':
        card(p, 40, 100, 280, 220, 20, 'surface', 0.22)
    elif c == 'D2':
        p.glass(p.rr_mask(40, 100, 280, 220, 24), refr=8, bezel=12, frost=10, tint=0.25)
    elif c == 'D3':
        m = p.rr_mask(40, 100, 280, 220, 34)
        p.shadow(m, dy=14, s=18, op=0.2); p.clay(m, 'surface', 0.7, 0.18, 12)
    if c != 'D4':
        head(p, 'عرض خاص', 180, 40)
        sub(p, 'خصم ٢٠٪', 230, 22)
    else:
        p.fill('#1A1C30', p.rr_mask(30, 300, 300, 74, 37), op=0.85)
        for i, o in enumerate(['OB-HEART', 'OB-CHAT', 'OB-BELL', 'OB-PIN']):
            obj(p, o, 40, 75 + i * 70, 337, sh=False)
        p.glass(p.rr_mask(206, 304, 90, 66, 33), refr=14, bezel=16, frost=0, tint=0.06, disp=0.18)
        head(p, 'عدسة زجاج', 150, 40)


# ================================================================== mood V*
@reg('V1')
def r_v1(p, c):
    p.gradient('#F3F1EC', '#FAF9F6', 90)
    obj(p, 'OB-BALL', 90, 180, 260)
    p.text('هدوء', TM, 34, 'muted', cx=180, cy=110)


@reg('V2')
def r_v2(p, c):
    p.gradient('#FF3D5A', '#FFB020', 45)
    p.fill('ink', p.mask(lambda cx: (poly(cx, [(0, 300), (360, 200), (360, 260), (0, 360)]), cx.fill())))
    p.text('يلا!', TB, 80, 'surface', cx=180, cy=140, shadow=0.3)
    p.text('خصم ٥٠٪', TB, 30, 'accent', cx=180, cy=282)
    obj(p, 'OB-ARROW', 90, 280, 380)


@reg('V3')
def r_v3(p, c):
    r_spot(p, 'BG-SPOT')
    p.grain(0.03); p.vignette(0.4)


@reg('V4')
def r_v4(p, c):
    p.gradient('#FFF0F7', '#EAF6FF', 90)
    p.put(O.confetti(p, 360, count=40, seed=2), 180, 225)
    obj(p, 'OB-BALLOON', 110, 90, 260); obj(p, 'OB-STAR', 80, 290, 300)
    m = p.rr_mask(80, 64, 200, 72, 36); p.shadow(m, dy=8, s=10, op=.18); p.clay(m, 'surface', .6, .12, 8)
    p.text('ويييه!', TB, 46, 'primary', cx=180, cy=100)


@reg('V5')
def r_v5(p, c):
    p.gradient('#0B0B0D', '#17161A', 90)
    p.fill('#C9A04A', p.rr_mask(150, 300, 60, 1.5, 0))
    p.put(O.bottle(p, 150, '#111111', 'gloss', '#C9A04A', '#C9A04A'), 180, 210, shadow=dict(dy=10, s=12, op=.5))
    p.text('LUXE', TB, 26, '#C9A04A', cx=180, cy=345, rtl=False)


@reg('V6')
def r_v6(p, c):
    p.gradient('#0A0F1F', '#0E1A33', 90)
    p.fill('secondary', p.mask(lambda cx: ([(cx.move_to(x, 0), cx.line_to(x, PH)) for x in range(0, 360, 30)], [(cx.move_to(0, y), cx.line_to(360, y)) for y in range(0, 450, 30)], cx.set_line_width(.5), cx.stroke())), op=.25)
    for i, v in enumerate([40, 75, 55, 95]):
        m = p.rr_mask(60 + i * 64, 330 - v * 2, 40, v * 2, 6)
        p.fill('secondary', m); p.glow(m, 'secondary', 10, .3)
    p.text('+38%', TB, 50, 'surface', cx=180, cy=90, rtl=False)


@reg('V7')
def r_v7(p, c):
    p.gradient('#F6E3CC', '#E9C9A4', 100)
    obj(p, 'OB-CUP', 160, 180, 270)
    p.text('صباح الخير', TB, 40, '#5A3725', cx=180, cy=100)
    p.grade('LK-WARM')


# ================================================================== visual styles G*
@reg('G01')
def r_g01(p, c):
    p.gradient('#14173A', '#2A1F5C', 120)
    p.blobs([(80, 120, 90, 'primary'), (300, 330, 110, 'secondary'), (280, 90, 50, 'accent')], blur=20, op=0.9)
    p.glass(p.rr_mask(30, 140, 300, 180, 28), refr=10, bezel=14, frost=14, tint=0.12)
    head(p, 'عرض خاص', 210, 44, 'surface'); sub(p, 'زجاج سينمائي', 262, 20, 'surface')


@reg('G02', 'M27')
def r_g02(p, c):
    p.gradient('#FFF6D8', '#FFE9B8', 90)
    def d(cx):
        cx.arc(180, 270, 90, 0, 2 * math.pi); cx.close_path()
    p.fill('accent', p.mask(lambda cx: (d(cx), cx.fill())))
    p.fill('ink', p.mask(lambda cx: (d(cx), cx.set_line_width(6), cx.stroke())))
    for x in (150, 210):
        p.fill('ink', p.circle_mask(x, 255, 9)); p.fill('surface', p.circle_mask(x - 3, 251, 3))
    p.fill('ink', p.mask(lambda cx: (cx.arc(180, 285, 30, 0.2, math.pi - 0.2), cx.set_line_width(5), cx.stroke())))
    p.text('هلا!', TB, 54, 'ink', cx=180, cy=95)


@reg('G03')
def r_g03(p, c):
    p.gradient('#FFFFFF', '#FFFFFF', 90)
    p.text('أقل.', TB, 70, 'ink', right=320, cy=170)
    p.text('بس أوضح.', TM, 32, 'muted', right=320, cy=240)
    p.fill('primary', p.rr_mask(40, 380, 40, 4, 2))


@reg('G04')
def r_g04(p, c):
    p.gradient('#FAFAF7', '#F2F2EE', 90)
    m = card(p, 70, 60, 220, 270, 4, '#FFFFFF', 0.25, False)
    p.fill('#2A2A2A', p.rr_mask(90, 80, 180, 230, 0))
    obj(p, 'OB-BALL', 90, 180, 195, sh=False)
    p.text('المعرض', TB, 26, '#222222', cx=180, cy=370)
    p.fill('#E0405E', p.rr_mask(170, 392, 20, 3, 1))


@reg('G05', 'M07', 'TX-NEON', 'LK-NEON')
def r_g05(p, c):
    p.gradient('#07061A', '#120A2E', 100)
    for t, y, col in (('نيون', 180, '#FF4FD8'), ('ليلي', 270, 'secondary')):
        m = p.text_full_mask(t, TB, 80, 180, y)
        p.glow(m, col, 14, 0.9); p.fill('#FFFFFF', m, op=0.9); p.fill(col, m, op=0.35)
    if c == 'LK-NEON':
        p.grade('LK-NEON')


@reg('G06', 'M10')
def r_g06(p, c):
    p.gradient('#F1E9DA', '#E6DAC4', 90)
    rng = np.random.default_rng(3)
    for i, (x, y, w, h, a, col) in enumerate(((60, 90, 200, 120, -4, 'surface'), (120, 200, 200, 140, 5, 'accent'), (40, 300, 160, 100, -6, 'secondary'))):
        m = p.mask(lambda cx, x=x, y=y, w=w, h=h, a=a: (cx.translate(x + w / 2, y + h / 2), cx.rotate(math.radians(a)),
                                                       poly(cx, [(-w / 2 + rng.uniform(-3, 3), -h / 2 + rng.uniform(-3, 3)) if k == 0 else q for k, q in enumerate([(-w / 2, -h / 2), (w / 2, -h / 2 + 2), (w / 2 - 2, h / 2), (-w / 2 + 3, h / 2 - 2)])]), cx.fill()))
        p.shadow(m, dx=4, dy=6, s=4, op=0.3); p.fill(col, m)
    p.text('كولاج', TB, 50, 'ink', cx=170, cy=150)


@reg('G07')
def r_g07(p, c):
    p.gradient('#F2F0EA', '#F2F0EA', 90)
    p.fill('#E0402E', p.rr_mask(0, 0, 120, 450, 0))
    p.text('٢٠٪', TB, 120, 'ink', right=345, cy=150)
    p.text('خصم', TB, 46, 'ink', right=345, cy=255)
    for i in range(5):
        p.fill('ink', p.rr_mask(140, 310 + i * 22, 200, 2, 0), op=0.6)


@reg('G08', 'M19')
def r_g08(p, c):
    p.gradient('#F4EEFF', '#FFF3F7', 90)
    obj(p, 'OB-BLOB', 120, 110, 300); obj(p, 'OB-TORUS', 90, 270, 340); obj(p, 'OB-BALL', 70, 280, 110)
    m = p.rr_mask(60, 150, 240, 110, 40)
    p.shadow(m, dy=12, s=16, op=.18); p.clay(m, 'surface', .7, .15, 12)
    head(p, 'كلاي ناعم', 205, 36)


# ================================================================== motion styles M* (static form)
def ghosts(p, sprite_fn, pts, base_op=0.18):
    """motion frozen as a trail: faint copies along a path, sharp one at the end."""
    for i, (x, y, s) in enumerate(pts):
        last = i == len(pts) - 1
        p.put(sprite_fn(s), x, y, shadow=dict(dy=10, s=10, op=.18) if last else None, op=1 if last else base_op + i * 0.12)


@reg('M01', 'ANI-MORPH', 'T1', 'GL-MORPH')
def r_morph(p, c):
    soft_bg(p)
    xs = [60, 135, 215, 295]
    makers = [lambda: O.ball(p, 70, 'primary', 'clay'), lambda: O.cube(p, 70, 'secondary', 'clay'),
              lambda: O.star(p, 74, 'accent', 'clay'), lambda: O.heart(p, 74, '#E0405E', 'clay')]
    path = p.mask(lambda cx: (cx.move_to(40, 250), cx.curve_to(120, 190, 240, 310, 320, 250), cx.set_line_width(2), cx.set_dash([4, 6]), cx.stroke()))
    p.fill('muted', path, op=.5)
    for i, (x, mk) in enumerate(zip(xs, makers)):
        p.put(mk(), x, 250 + (12 if i % 2 else -12), shadow=dict(dy=8, s=8, op=.15), op=.35 + i * .2)
    if c == 'GL-MORPH':
        p.glass(p.circle_mask(295, 238, 46), refr=18, bezel=20, frost=0, tint=.05)
    head(p, 'شكل واحد يتحول', 100, 32)
    label(p, 'التحول يبين كتسلسل بنفس البوست')


@reg('M02', 'TX-SLAM', 'TX-STRETCH')
def r_kin(p, c):
    p.gradient('#0F1230', '#1C2050', 100)
    p.text('لا', TB, 120, 'accent', cx=110, cy=150)
    p.text('تأجّل', TB, 70, 'surface', cx=230, cy=255)
    p.text('حلمك', TB, 56, 'secondary', cx=150, cy=345)
    if c == 'TX-STRETCH':
        p.gradient('#0F1230', '#1C2050', 100)
        a = p.text_mask('تمدد', TB, 90)
        a = cv2.resize(a, (int(a.shape[1] * 1.6), int(a.shape[0] * .75)))
        p.fill('accent', a, int(180 * p.K - a.shape[1] / 2), int(225 * p.K - a.shape[0] / 2))


@reg('M03')
def r_flat(p, c):
    p.gradient('#FFF8EC', '#FFF8EC', 90)
    p.fill('accent', p.circle_mask(110, 260, 70)); p.fill('primary', p.rr_mask(170, 200, 120, 120, 0))
    p.fill('secondary', p.mask(lambda cx: (poly(cx, [(90, 380), (180, 300), (270, 380)]), cx.fill())))
    head(p, 'فلات', 100, 50)


@reg('M04')
def r_iso2(p, c):
    p.gradient('#EEF1FF', '#FFFFFF', 90)
    for (x, y, s, col) in ((120, 300, 110, 'primary'), (230, 260, 90, 'secondary'), (190, 350, 70, 'accent')):
        p.put(O.cube(p, s, col, 'matte'), x, y, shadow=dict(dy=8, s=8, op=.2))
    head(p, 'أيزومتري', 100, 44)


@reg('M05', 'D3-OBJ')
def r_real3d(p, c):
    p.gradient('#EFE9FF', '#FFFFFF', 90)
    p.fill('#DCD3F5', p.mask(lambda cx: (cx.save(), cx.translate(180, 380), cx.scale(1, .22), cx.arc(0, 0, 160, 0, 2 * math.pi), cx.restore(), cx.fill())))
    obj(p, 'OB-GIFT', 140, 120, 300); obj(p, 'OB-BAUBLE', 100, 250, 290); obj(p, 'OB-STAR', 80, 280, 170); obj(p, 'OB-PILL', 80, 90, 170)
    head(p, 'مجسمات حقيقية', 70, 34)


@reg('M06', 'GL-WINDOW')
def r_glasscards(p, c):
    p.gradient('#0F1230', '#272B6A', 110)
    p.blobs([(80, 120, 80, 'primary'), (290, 330, 100, 'secondary'), (260, 120, 50, 'accent')], blur=12, op=1)
    p.glass(p.rr_mask(40, 140, 280, 170, 28), refr=12, bezel=16, frost=12, tint=.14)
    head(p, 'بطاقة زجاج', 210, 38, 'surface'); sub(p, 'تكسر الضوء من الحافة', 255, 18, 'surface')


@reg('M08', 'ANI-DRAW')
def r_line(p, c):
    p.gradient('#FFFFFF', '#F6F7FB', 90)
    m = p.mask(lambda cx: (cx.move_to(40, 320), cx.curve_to(90, 160, 160, 160, 190, 260), cx.curve_to(220, 350, 290, 300, 320, 160),
                           cx.set_line_width(5), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke()))
    p.fill('primary', m)
    if c == 'ANI-DRAW':
        obj(p, 'OB-CURSOR', 46, 328, 160)
        p.fill('primary', p.mask(lambda cx: (cx.move_to(320, 160), cx.curve_to(330, 120, 340, 100, 345, 80), cx.set_line_width(5), cx.set_dash([2, 9]), cx.stroke())), op=.4)
    head(p, 'يرتسم بخط', 80, 38)


@reg('M09', 'SB-STAT', 'NR-PROOF')
def r_info(p, c):
    soft_bg(p)
    vals = [35, 55, 48, 80, 100]
    for i, v in enumerate(vals):
        m = p.rr_mask(50 + i * 56, 360 - v * 2, 38, v * 2, 10)
        p.put(O.puffy(p, 38, lambda cx, h=v * 2: (O._rr(cx, 0, 0, 1, 1, .2), cx.fill()), 'primary' if i < 4 else 'accent', 'clay', w=38, h=v * 2), 69 + i * 56, 360 - v, shadow=dict(dy=6, s=6, op=.2))
    p.text('زيادة ٢٠٠٪', TB, 42, 'ink', cx=180, cy=90)
    sub(p, 'رقم حقيقي ومصدره', 132, 18)


@reg('M13')
def r_aurora_grad(p, c):
    p.gradient('#7F5BFF', '#19D3FF', 30)
    p.blobs([(60, 380, 160, '#FF7AB6'), (320, 60, 150, 'accent')], blur=80, op=.7)
    head(p, 'تدرج ينساب', 225, 40, 'surface')


@reg('M14')
def r_hand(p, c):
    p.gradient('#FFFDF6', '#FFFDF6', 90)
    rng = np.random.default_rng(1)
    for k in range(3):
        j = rng.uniform(-3, 3, 6)
        p.fill('ink', p.mask(lambda cx, j=j: (cx.move_to(60 + j[0], 330), cx.line_to(180 + j[1], 120 + j[2]), cx.line_to(300 + j[3], 330 + j[4]), cx.close_path(), cx.set_line_width(2.2), cx.stroke())), op=.6)
    p.text('رسم يدوي', TB, 34, 'ink', cx=180, cy=390)


@reg('M15')
def r_chalk(p, c):
    p.gradient('#1F3A2E', '#173025', 90)
    rng = np.random.default_rng(2)
    m = p.text_full_mask('فكرة!', TB, 72, 180, 150)
    tex = (rng.random((p.H, p.W)) > 0.25).astype(np.float32)
    p.fill('#F2F2EA', m * tex, op=.9)
    p.fill('#F2F2EA', p.mask(lambda cx: (cx.move_to(60, 280), cx.curve_to(120, 230, 220, 330, 300, 260), cx.set_line_width(4), cx.stroke())) * tex, op=.8)


@reg('M16', 'ANI-STAGGER', 'TX-WAVE')
def r_uicards(p, c):
    soft_bg(p)
    for i in range(4):
        y = 110 + i * 70
        x = 40 + i * 14
        card(p, x, y, 270, 56, 16, 'surface', .14)
        p.put(O.check(p, 30, 'highlight'), x + 240, y + 28)
        p.fill('muted', p.rr_mask(x + 20, y + 22, 150 - i * 15, 12, 6), op=.35)
    head(p, 'عنصر بعد عنصر', 60, 30)


@reg('M18')
def r_grid(p, c):
    p.gradient('#0F1230', '#0F1230', 90)
    for j in range(6):
        for i in range(5):
            on = (i + j) % 4 == 0
            m = p.rr_mask(30 + i * 62, 40 + j * 62, 52, 52, 10)
            p.fill('secondary' if on else 'surface', m, op=.9 if on else .08)
            if on:
                p.glow(m, 'secondary', 8, .3)


@reg('M20', 'SB-JOURNEY', 'T8', 'CR-PANO')
def r_board(p, c):
    p.gradient('#F4F1FF', '#FFFFFF', 90)
    path = p.mask(lambda cx: (cx.move_to(40, 380), cx.curve_to(80, 250, 200, 360, 220, 230), cx.curve_to(240, 120, 320, 160, 320, 60), cx.set_line_width(3), cx.stroke()))
    p.fill('primary', path, op=.5)
    for (x, y, t) in ((60, 360, '١ الفكرة'), (215, 240, '٢ الخطة'), (305, 80, '٣ النتيجة')):
        chip(p, t, x + 20, y - 26, 'surface', 'ink', 14)
        p.fill('primary', p.circle_mask(x, y, 7))
    if c == 'CR-PANO' or c == 'T8':
        for x in (120, 240):
            p.fill('ink', p.rr_mask(x, 0, 1, 450, 0), op=.25)
        label(p, 'صورة وحدة ممتدة عبر السلايدات')


@reg('M22', 'FX-RGB', 'TP-GLITCH')
def r_glitch(p, c):
    p.gradient('#0B0B12', '#141428', 90)
    m = p.text_full_mask('GLITCH', TB, 64, 180, 220, rtl=False)
    for dx, col in ((-5, '#FF2E63'), (5, '#19D3FF')):
        p.fill(col, p.shift(m, dx * p.K, 0), op=.85)
    p.fill('surface', m)
    for y in (190, 232):
        band = slice(int(y * p.K), int((y + 8) * p.K))
        p.C[band] = np.roll(p.C[band], 14 * p.K, axis=1)


@reg('M24')
def r_paperlayers(p, c):
    p.gradient('#EDE7FF', '#EDE7FF', 90)
    for i, col in enumerate(['#D9CCFF', '#B9A2FF', 'primary', '#4B26C9']):
        y0 = 200 + i * 55
        m = p.mask(lambda cx, y0=y0: (cx.move_to(0, y0), cx.curve_to(120, y0 - 60, 240, y0 + 40, 360, y0 - 30), cx.line_to(360, 450), cx.line_to(0, 450), cx.close_path(), cx.fill()))
        p.shadow(m, dy=-6, s=10, op=.3); p.fill(col, m)
    head(p, 'طبقات ورق', 100, 40)


@reg('M25')
def r_lowpoly(p, c):
    rng = np.random.default_rng(4)
    pts = [(x, y) for y in range(-40, 520, 80) for x in range(-40, 440, 80)]
    pts = [(x + rng.uniform(-25, 25), y + rng.uniform(-25, 25)) for x, y in pts]
    cols_ = 6
    tris = []
    for j in range(len(pts) // cols_ - 1):
        for i in range(cols_ - 1):
            a, b, c2, d2 = j * cols_ + i, j * cols_ + i + 1, (j + 1) * cols_ + i, (j + 1) * cols_ + i + 1
            tris += [(a, b, c2), (b, d2, c2)]
    for s in tris:
        q = [pts[i] for i in s]
        cy = sum(t[1] for t in q) / 3
        col = p.col('primary') * (1 - cy / 450) + p.col('secondary') * (cy / 450)
        col = col * rng.uniform(.85, 1.1)
        p.fill(np.clip(col, 0, 1), p.mask(lambda cx, q=q: (poly(cx, q), cx.fill())))
    head(p, 'لو-بولي', 225, 48, 'surface')


@reg('M26')
def r_wire(p, c):
    p.gradient('#03101C', '#062236', 100)
    def d(cx):
        cx.save(); cx.translate(180, 230)
        for k in range(12):
            a = k * math.pi / 12
            cx.save(); cx.scale(math.cos(a) + 0.001, 1); cx.arc(0, 0, 110, 0, 2 * math.pi); cx.restore(); cx.new_sub_path()
        for y in range(-100, 110, 25):
            r = math.sqrt(max(110 ** 2 - y ** 2, 0)); cx.save(); cx.translate(0, y); cx.scale(1, .25); cx.arc(0, 0, r, 0, 2 * math.pi); cx.restore(); cx.new_sub_path()
        cx.restore(); cx.set_line_width(1); cx.stroke()
    m = p.mask(d); p.glow(m, 'secondary', 6, .8); p.fill('secondary', m)
    p.text('هولوغرام', TB, 30, 'secondary', cx=180, cy=400)


@reg('M28')
def r_stop(p, c):
    p.gradient('#F6EFE4', '#EADFCC', 90)
    for i, x in enumerate((90, 180, 270)):
        p.put(O.ball(p, 60 + i * 10, ['#E0405E', 'accent', 'highlight'][i], 'clay', squash=1 - i * .08), x, 300 - i * 50, shadow=dict(dy=8, s=8, op=.2), op=.4 + i * .3)
    head(p, 'ستوب موشن', 100, 40)


@reg('M29')
def r_duo(p, c):
    soft_bg(p)
    p.put(O.bottle(p, 200, 'primary', 'gloss'), 180, 260)
    L = (p.C * [.3, .59, .11]).sum(-1, keepdims=True)
    p.C = p.col('ink') * (1 - L) + p.col('accent') * L
    head(p, 'دوتون', 70, 40, 'surface')


@reg('M30')
def r_rubber(p, c):
    p.gradient('#FFF4D6', '#FFF4D6', 90)
    p.fill('ink', p.mask(lambda cx: (cx.move_to(140, 420), cx.curve_to(120, 340, 170, 320, 150, 250), cx.move_to(220, 420), cx.curve_to(240, 340, 190, 320, 210, 250),
                                     cx.set_line_width(14), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())))
    p.put(O.ball(p, 140, 'accent', 'clay'), 180, 190, shadow=dict(dy=6, s=6, op=.2))


@reg('M31')
def r_typecol(p, c):
    p.gradient('#F2EFE6', '#F2EFE6', 90)
    for (t, x, y, col, bg, a) in (('خصم', 120, 130, 'surface', 'primary', -6), ('٥٠٪', 240, 210, 'ink', 'accent', 5), ('اليوم', 150, 300, 'surface', '#E0405E', -3)):
        bx, by, bw, bh = p.text(t, TB, 56, col, cx=x, cy=y, place=False)
        m = p.mask(lambda cx: (cx.translate(x, y), cx.rotate(math.radians(a)), O._rr(cx, -bw / 2 - 10, -bh / 2, bw + 20, bh, 8), cx.fill()))
        p.shadow(m, dy=6, s=4, op=.25); p.fill(bg, m); p.text(t, TB, 56, col, cx=x, cy=y)


@reg('M32', 'TP-GRID')
def r_tiles(p, c):
    soft_bg(p)
    for j in range(3):
        for i in range(3):
            x, y = 50 + i * 90, 110 + j * 90
            flip = (i + j) % 3 == 1
            m = p.mask(lambda cx, x=x, y=y, flip=flip: (cx.translate(x + 40, y + 40), cx.scale(.45 if flip else 1, 1), O._rr(cx, -40, -40, 80, 80, 14), cx.fill()))
            p.shadow(m, dy=6, s=8, op=.18); p.fill('primary' if flip else 'surface', m)
    head(p, 'بطاقات تتقلب', 60, 30)


@reg('M33', 'CAM-PARALLAX', 'FX-PARALLAX')
def r_parallax(p, c):
    p.gradient('#DDEBFF', '#F7FAFF', 90)
    back = new(); back.C[:] = 0
    m1 = p.mask(lambda cx: (cx.move_to(0, 300), cx.curve_to(100, 200, 220, 240, 360, 180), cx.line_to(360, 450), cx.line_to(0, 450), cx.close_path(), cx.fill()))
    p.fill('#B8CBEA', p.blur(m1, 3 * p.K))
    m2 = p.mask(lambda cx: (cx.move_to(0, 360), cx.curve_to(120, 300, 220, 360, 360, 290), cx.line_to(360, 450), cx.line_to(0, 450), cx.close_path(), cx.fill()))
    p.fill('#7E9BD1', p.blur(m2, 1.2 * p.K))
    obj(p, 'OB-BALLOON', 120, 250, 200)
    p.put(O.ball(p, 150, 'accent', 'gloss'), 50, 420)
    p.C[int(330 * p.K):] = cv2.GaussianBlur(p.C, (0, 0), 4 * p.K)[int(330 * p.K):]
    head(p, 'عمق بطبقات', 80, 36)


@reg('M36')
def r_kal(p, c):
    p.gradient('#0F1230', '#0F1230', 90)
    def d(cx):
        cx.translate(180, 225)
        for k in range(12):
            cx.save(); cx.rotate(k * math.pi / 6); poly(cx, [(0, 0), (40, -150), (-40, -150)]); cx.restore()
        cx.fill()
    p.fill('primary', p.mask(d), op=.8)
    p.fill('accent', p.mask(lambda cx: (cx.translate(180, 225), [(cx.save(), cx.rotate(k * math.pi / 6 + .26), cx.arc(0, -90, 18, 0, 6.3), cx.restore()) for k in range(12)], cx.fill())))
    p.fill('secondary', p.circle_mask(180, 225, 30))


@reg('M37')
def r_origami(p, c):
    p.gradient('#FFF8F0', '#FFF8F0', 90)
    for pts, k in (([(180, 100), (300, 220), (180, 240)], 1.0), ([(180, 100), (180, 240), (60, 220)], .78), ([(60, 220), (180, 240), (180, 360)], .62), ([(180, 240), (300, 220), (180, 360)], .9)):
        m = p.mask(lambda cx, pts=pts: (poly(cx, pts), cx.fill()))
        p.fill(p.col('accent') * k, m)
    head(p, 'أوريغامي', 400, 34)


@reg('M38')
def r_pixel(p, c):
    p.gradient('#0F1230', '#0F1230', 90)
    art = ["..XX..XX..", ".XXXXXXXX.", "XXXXXXXXXX", "XXXXXXXXXX", ".XXXXXXXX.", "..XXXXXX..", "...XXXX...", "....XX...."]
    for j, row in enumerate(art):
        for i, ch in enumerate(row):
            if ch == 'X':
                p.fill('#FF3D6E', p.rr_mask(80 + i * 20, 120 + j * 20, 19, 19, 0))
    p.text('8-BIT', TB, 34, 'surface', cx=180, cy=330, rtl=False)


@reg('M39', 'CAM-MATCHZOOM', 'T2', 'TP-ZOOM', 'SB-ZOOM')
def r_nested(p, c):
    soft_bg(p)
    for i in range(6):
        s = 300 * (0.72 ** i)
        card(p, 180 - s / 2, 225 - s * .6, s, s * 1.2, 22 * (0.8 ** i), ['surface', 'primary', 'surface', 'secondary', 'surface', 'accent'][i], .12, True)
    label(p, 'إطار داخل إطار: يوحي بالغطس')


@reg('M40', 'TP-LEAK', 'FX-FILMBURN')
def r_leak(p, c):
    p.gradient('#2A2030', '#120E18', 100)
    obj(p, 'OB-BOTTLE', 190, 190, 250)
    yy, xx = np.mgrid[0:p.H, 0:p.W].astype(np.float32) / p.K
    leak = np.exp(-((xx - 330) ** 2 / 9000 + (yy - 80) ** 2 / 20000))[..., None]
    p.C = p.C + leak * np.array([1.0, .45, .15]) * (1.1 if c != 'FX-FILMBURN' else 1.6)
    head(p, 'ضوء سينمائي', 400, 34, 'surface')


# ================================================================== animation feel ANI* (static cues)
def speedlines(p, x0, y0, x1, y1, n=6, col='muted', op=.45, spread=40):
    def d(cx):
        for k in range(n):
            o = (k - n / 2) * spread / n
            cx.move_to(x0, y0 + o); cx.line_to(x1, y1 + o * .4)
        cx.set_line_width(2); cx.set_line_cap(cairo.LINE_CAP_ROUND); cx.stroke()
    p.fill(col, p.mask(d), op=op)


@reg('ANI-SPRING', 'MP-OVERSHOOT', 'ANI-POP')
def r_spring(p, c):
    soft_bg(p)
    p.put(O.ball(p, 120, 'accent', 'gloss', squash=.86), 180, 250, shadow=dict(dy=8, s=10, op=.22))
    for r in (80, 96):
        p.fill('accent', p.mask(lambda cx, r=r: (cx.arc(180, 250, r, -2.6, -0.5), cx.set_line_width(2.5), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())), op=.5)
    for k in range(8):
        a = k * math.pi / 4
        p.fill('accent', p.mask(lambda cx, a=a: (cx.move_to(180 + 112 * math.cos(a), 250 + 112 * math.sin(a)), cx.line_to(180 + 130 * math.cos(a), 250 + 130 * math.sin(a)), cx.set_line_width(4), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())))
    head(p, 'جديد!', 90, 44)
    label(p, 'الارتداد يبين بشكل منضغط وخطوط نطّة')


@reg('TX-POP', 'TX-ELASTIC')
def r_txpop(p, c):
    soft_bg(p)
    words = [('كل', 34, .45, 0), ('كلمة', 46, .7, -4), ('تنط!', 78, 1, 6)]
    for i, (t, sz, op, a) in enumerate(words):
        m = p.text_full_mask(t, TB, sz, 180, 130 + i * 85)
        M = cv2.getRotationMatrix2D((180 * p.K, (130 + i * 85) * p.K), a, 1)
        m = cv2.warpAffine(m, M, (p.W, p.H))
        p.fill('ink' if i < 2 else 'primary', m, op=op)
    for k in range(6):
        a = -math.pi * (0.15 + k * 0.14)
        p.fill('accent', p.mask(lambda cx, a=a: (cx.move_to(180 + 95 * math.cos(a), 300 + 60 * math.sin(a)), cx.line_to(180 + 120 * math.cos(a), 300 + 78 * math.sin(a)), cx.set_line_width(4), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())))
    if c == 'TX-ELASTIC':
        p.fill('primary', p.mask(lambda cx: (cx.save(), cx.translate(180, 372), cx.scale(1, .18), cx.arc(0, 0, 70, 0, 6.3), cx.restore(), cx.fill())), op=.2)


@reg('ANI-FLOW', 'MP-ARC')
def r_flow(p, c):
    soft_bg(p)
    p.fill('primary', p.mask(lambda cx: (cx.move_to(30, 380), cx.curve_to(120, 120, 240, 420, 330, 120), cx.set_line_width(26), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())), op=.18)
    ghosts(p, lambda s: O.ball(p, s, 'primary', 'gloss'), [(60, 330, 40), (130, 250, 46), (210, 300, 52), (300, 150, 70)])
    head(p, 'انسياب', 80, 40)


@reg('ANI-PHYSICS', 'MP-WEIGHT')
def r_phys(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.fill('#DDE1F2', p.rr_mask(0, 380, 360, 70, 0))
    obj(p, 'OB-CUBE', 140, 120, 320); obj(p, 'OB-BALL', 90, 250, 340); p.put(O.cube(p, 80, 'secondary', 'clay'), 120, 220, shadow=dict(dy=6, s=6, op=.25))
    head(p, 'وزن حقيقي', 80, 40)


@reg('ANI-BLURIN', 'TX-BLUR')
def r_blurin(p, c):
    soft_bg(p)
    for i, (t, b) in enumerate((('كل', 0), ('شي', 1.2), ('يوضح', 2.6), ('بالتدريج', 4.5))):
        m = p.text_full_mask(t, TB, 46, 180, 120 + i * 70)
        p.fill('ink', p.blur(m, b * p.K + .1) * (1 - i * .12))


@reg('ANI-BREATHE', 'LI-GLOW')
def r_breathe(p, c):
    soft_bg(p)
    for r, op in ((130, .08), (110, .12), (92, .18)):
        p.fill('primary', p.circle_mask(180, 250, r), op=op)
    p.glow(p.circle_mask(180, 250, 70), 'primary', 20, .5)
    obj(p, 'OB-HEART', 120, 180, 250)
    head(p, 'هالة ناعمة', 80, 36)


@reg('ANI-TRAIL', 'C04', 'C10', 'MP-FOLLOW', 'FX-ZOOMBLUR')
def r_trail(p, c):
    soft_bg(p)
    if c == 'FX-ZOOMBLUR':
        m = p.text_full_mask('واو', TB, 90, 180, 230)
        for k in range(8, 0, -1):
            sc = 1 + k * .05
            mm = cv2.warpAffine(m, cv2.getRotationMatrix2D((180 * p.K, 230 * p.K), 0, sc), (p.W, p.H))
            p.fill('primary', mm, op=.08)
        p.fill('ink', m)
        return
    fn = (lambda s: O.cursor(p, s)) if c in ('C04', 'C10') else (lambda s: O.ball(p, s, 'accent', 'gloss'))
    ghosts(p, fn, [(70 + i * 45, 330 - i * 30, 50 + i * 4) for i in range(6)], .08)
    head(p, 'أثر الحركة', 80, 38)


@reg('ANI-WIPE', 'TP-SHAPE', 'SB-REVEAL')
def r_wipe(p, c):
    p.gradient('#0F1230', '#0F1230', 90)
    m = p.mask(lambda cx: (poly(cx, [(150, 0), (360, 0), (360, 450), (40, 450)]), cx.fill())) if c != 'TP-SHAPE' else p.circle_mask(230, 250, 150)
    sub_ = new(); sub_.gradient('background', '#FFFFFF', 90)
    p.over(sub_.C, m)
    p.put(O.gift(p, 150), 240, 280, shadow=dict(dy=8, s=10, op=.2))
    p.fill('accent', m - cv2.erode(m, np.ones((5, 5), np.uint8)), op=1)
    p.text('مفاجأة', TB, 34, 'surface', cx=80, cy=70)


@reg('ANI-SLIDE', 'TP-PUSH', 'T7')
def r_slide(p, c):
    soft_bg(p)
    speedlines(p, 10, 230, 120, 230, 7, 'muted', .45, 80)
    card(p, 130, 150, 200, 160, 24, 'surface', .2)
    obj(p, 'OB-BAG', 90, 230, 230, sh=False)
    head(p, 'دخلت من الجنب', 80, 30)


@reg('ANI-LENS', 'C-LENS', 'T-LENS')
def r_lens(p, c):
    soft_bg(p)
    p.text('اختار اللي يعجبك', TB, 34, 'ink', cx=180, cy=200)
    for i, o in enumerate(['OB-HEART', 'OB-STAR', 'OB-GIFT', 'OB-BELL']):
        obj(p, o, 50, 60 + i * 80, 300, sh=False)
    p.glass(p.rr_mask(198, 262, 84, 74, 37), refr=16, bezel=18, frost=0, tint=.05, disp=.2)
    label(p, 'عدسة زجاج ثابتة فوق العنصر المهم')


# ================================================================== camera CAM* (angle & depth)
@reg('CAM-PUSH', 'ED-ALT')
def r_push(p, c):
    p.gradient('#EDE6FF', '#FFFFFF', 90)
    p.put(O.bottle(p, 420, 'primary', 'gloss'), 200, 300)
    p.C = cv2.GaussianBlur(p.C, (0, 0), .1) 
    head(p, 'قريب', 60, 40)
    label(p, 'لقطة قريبة: المنتج يملي الإطار')


@reg('CAM-GLIDE', 'CAM-WHIP', 'TP-WHIP', 'T3', 'FX-SPEED')
def r_glide(p, c):
    soft_bg(p)
    obj(p, 'OB-GIFT', 150, 220, 260)
    k = 25 if c in ('CAM-WHIP', 'TP-WHIP', 'T3') else 9
    if k == 25:
        p.C = cv2.blur(p.C, (int(46 * p.K), 1))
        speedlines(p, 10, 200, 350, 200, 9, 'surface', .6, 220)
        head(p, 'سويب سريع', 80, 40)
        return
    bgc = p.C.copy()
    blurred = cv2.blur(bgc, (int(k * p.K), 1))
    m = np.zeros((p.H, p.W), np.float32); m[:, : int(130 * p.K)] = 1
    p.C = p.C * (1 - m[..., None]) + blurred * m[..., None]
    speedlines(p, 20, 260, 120, 260, 6, 'muted', .5, 120)
    head(p, 'حركة', 80, 40)


@reg('CAM-PUNCH', 'FX-PUNCH', 'FX-SHAKE', 'ED-SMASH', 'ED-HOLD')
def r_punch(p, c):
    p.gradient('#FF3D5A', '#B8102C', 100)
    for k in range(16):
        a = k * math.pi / 8
        p.fill('surface', p.mask(lambda cx, a=a: (poly(cx, [(180, 225), (180 + 400 * math.cos(a - .05), 225 + 400 * math.sin(a - .05)), (180 + 400 * math.cos(a + .05), 225 + 400 * math.sin(a + .05))]), cx.fill())), op=.12)
    m = p.text_full_mask('بوم!', TB, 96, 180, 225)
    M = cv2.getRotationMatrix2D((180 * p.K, 225 * p.K), -8, 1.0)
    m = cv2.warpAffine(m, M, (p.W, p.H))
    p.fill('ink', p.shift(m, 5 * p.K, 6 * p.K), op=.4); p.fill('surface', m)


@reg('CAM-HOLD', 'LI-FLAT')
def r_hold(p, c):
    p.gradient('background', 'background', 90)
    obj(p, 'OB-JAR', 170, 180, 260)
    head(p, 'ثابت وواضح', 90, 36)


@reg('CAM-ORBIT', 'D3-MOCK')
def r_orbit(p, c):
    p.gradient('#EAE6FF', '#FFFFFF', 90)
    p.fill('primary', p.mask(lambda cx: (cx.save(), cx.translate(180, 270), cx.scale(1, .3), cx.arc(0, 0, 140, 0, 2 * math.pi), cx.restore(), cx.set_line_width(2), cx.set_dash([5, 6]), cx.stroke())), op=.5)
    p.fill('#D7D0F5', p.mask(lambda cx: (cx.save(), cx.translate(180, 330), cx.scale(1, .22), cx.arc(0, 0, 110, 0, 2 * math.pi), cx.restore(), cx.fill())))
    obj(p, 'OB-BOTTLE', 200, 180, 250)
    p.put(O.ball(p, 22, 'accent', 'gloss'), 315, 262)
    head(p, 'زاوية ٣/٤', 60, 36)


@reg('CAM-DIVE', 'D3-PHONE')
def r_dive(p, c):
    p.gradient('#14173A', '#2A2F6A', 100)
    spr = O.phone(p, 330)
    rgb, a = spr
    h, w = a.shape
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[w * .18, h * .05], [w * .92, 0], [w * .98, h], [w * .02, h * .93]])
    M = cv2.getPerspectiveTransform(src, dst)
    rgb = cv2.warpPerspective(rgb, M, (w, h)); a = cv2.warpPerspective(a, M, (w, h))
    p.put((rgb, a), 180, 240, shadow=dict(dx=10, dy=20, s=20, op=.4))
    head(p, 'ندخل بالشاشة', 40, 28, 'surface')


@reg('CAM-AUTO')
def r_auto(p, c):
    soft_bg(p)
    for i, (x, y) in enumerate(((95, 150), (265, 150), (95, 320), (265, 320))):
        card(p, x - 75, y - 70, 150, 140, 18, 'surface', .12)
        obj(p, ['OB-GIFT', 'OB-BOTTLE', 'OB-PHONE', 'OB-STAR'][i], [100, 130, 120, 70][i], x, y + 5, sh=False)
    label(p, 'كل سلايد بزاوية تناسب معناه')


# ================================================================== transitions T* -> carousel joins
def slides3(p, colors=('surface', 'primary', 'secondary')):
    p.gradient('#E9E9F2', '#E9E9F2', 90)
    for i in range(3):
        card(p, 14 + i * 114, 120, 104, 150, 10, colors[i], .15)


@reg('T4', 'TP-BLINDS')
def r_t4(p, c):
    slides3(p)
    p.blobs([(120, 200, 40, 'accent'), (240, 190, 40, 'secondary')], blur=4)
    p.glass(p.rr_mask(100, 110, 40, 170, 20), refr=10, bezel=10, frost=0, tint=.06)
    p.glass(p.rr_mask(214, 110, 40, 170, 20), refr=10, bezel=10, frost=0, tint=.06)
    label(p, 'زجاج يربط السلايدات عند الحافة')


@reg('T5', 'TP-LIQUID')
def r_t5(p, c):
    slides3(p)
    m = p.mask(lambda cx: (cx.move_to(80, 120), cx.curve_to(150, 170, 90, 230, 160, 270), cx.line_to(260, 270), cx.curve_to(210, 220, 260, 170, 230, 120), cx.close_path(), cx.fill()))
    nx, ny, nz = O.inflate(m)
    p.over(O.shade(nx, ny, nz, p.col('primary'), 'gloss'), m)
    label(p, 'سائل يكمل من سلايد لسلايد')


@reg('T6', 'TP-FLASH', 'FX-FLASHF')
def r_t6(p, c):
    slides3(p)
    p.glow(p.rr_mask(110, 110, 20, 170, 10), '#FFFFFF', 18, 1)
    p.fill('#FFFFFF', p.rr_mask(116, 110, 8, 170, 4))
    label(p, 'وهج أبيض على حافة السلايد')


@reg('TP-MATCH')
def r_tpmatch(p, c):
    slides3(p)
    for i, o in enumerate(['OB-BALL', 'OB-BAUBLE', 'OB-BALLOON']):
        obj(p, o, 70, 66 + i * 114, 195)
    label(p, 'نفس الشكل بنفس المكان بكل سلايد')


@reg('TP-CROSSZOOM', 'TP-SPIN')
def r_tpzoom(p, c):
    slides3(p)
    m = p.circle_mask(180, 195, 60)
    for k in range(6):
        M = cv2.getRotationMatrix2D((180 * p.K, 195 * p.K), k * (12 if c == 'TP-SPIN' else 0), 1 + k * .12)
        p.fill('primary', cv2.warpAffine(m, M, (p.W, p.H)), op=.1)
    p.fill('primary', m)
    label(p, 'دوران أو تكبير يربط السلايدين')


@reg('TP-PAGE')
def r_page(p, c):
    slides3(p)
    m = p.mask(lambda cx: (poly(cx, [(218, 120), (240, 120), (300, 270), (218, 270)]), cx.fill()))
    p.shadow(m, dx=-4, s=6, op=.3); p.fill('#FFFFFF', m)
    label(p, 'زاوية صفحة مقلوبة = اسحب')


# ================================================================== 3D scenes D3*
@reg('D3-MAP')
def r_map(p, c):
    p.gradient('#EEF3FF', '#FFFFFF', 90)
    pts = [(180, 230)] + [(180 + 120 * math.cos(a), 230 + 75 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
    p.fill('primary', p.mask(lambda cx: ([(cx.move_to(*pts[0]), cx.line_to(*q)) for q in pts[1:]], cx.set_line_width(2.5), cx.stroke())), op=.5)
    obj(p, 'OB-CUBE', 90, 180, 220)
    for i, q in enumerate(pts[1:]):
        p.put(O.cube(p, 44, ['secondary', 'accent', 'highlight'][i % 3], 'clay'), q[0], q[1], shadow=dict(dy=5, s=5, op=.2))
    head(p, 'خريطة الخدمات', 60, 32)


@reg('D3-STAGE')
def r_stage(p, c):
    p.gradient('#07060F', '#120E26', 100)
    p.fill('#1B2258', p.rr_mask(60, 70, 240, 120, 6)); p.glow(p.rr_mask(60, 70, 240, 120, 6), 'primary', 20, .6)
    p.text('LIVE', TB, 44, 'secondary', cx=180, cy=130, rtl=False)
    for x in (40, 320):
        cone = p.mask(lambda cx, x=x: (poly(cx, [(x, 0), (x + 12, 0), (180 + (x - 180) * .2 + 60, 450), (180 + (x - 180) * .2 - 60, 450)]), cx.fill()))
        p.fill('#BFD4FF', p.blur(cone, 6 * p.K), op=.25)
    p.fill('#000000', p.mask(lambda cx: (cx.arc(180, 300, 22, 0, 6.3), cx.fill(), O._rr(cx, 150, 322, 60, 90, 24), cx.fill())), op=.95)
    rng = np.random.default_rng(2)
    p.fill('#000000', p.mask(lambda cx: ([(cx.arc(x, 440 + rng.uniform(-6, 6), 16, 0, 6.3), cx.fill()) for x in range(0, 380, 26)])))


@reg('D3-CITY')
def r_city(p, c):
    p.gradient('#FF9A62', '#2B2A6B', 270)
    rng = np.random.default_rng(4)
    for i in range(9):
        x, w, h = i * 42 - 10, rng.uniform(34, 46), rng.uniform(120, 300)
        m = p.rr_mask(x, 450 - h, w, h, 2)
        p.fill('#1A1838', m)
        for wy in range(int(460 - h), 440, 16):
            for wx in range(int(x + 6), int(x + w - 6), 10):
                if rng.random() > .5:
                    p.fill('#FFD58A', p.rr_mask(wx, wy, 5, 7, 1), op=.9)
    p.glow(p.circle_mask(280, 120, 30), '#FFD58A', 30, .5)


@reg('D3-BOARD')
def r_board3d(p, c):
    p.gradient('#F6F3EA', '#EDE7DA', 90)
    p.fill('ink', p.mask(lambda cx: (cx.move_to(40, 380), cx.line_to(320, 380), cx.move_to(180, 60), cx.line_to(180, 420), cx.set_line_width(10), cx.stroke())), op=.12)
    for (x, y, s, col) in ((100, 260, 80, 'primary'), (260, 250, 100, 'secondary'), (110, 120, 60, 'accent')):
        p.put(O.cube(p, s, col, 'matte'), x, y, shadow=dict(dx=10, dy=6, s=6, op=.25))
    obj(p, 'OB-CURSOR', 40, 300, 120)


@reg('D3-FLOAT')
def r_float(p, c):
    p.gradient('#14173A', '#2A2F6A', 100)
    m = p.mask(lambda cx: (cx.translate(180, 220), cx.rotate(-.12), O._rr(cx, -130, -90, 260, 180, 24), cx.fill()))
    p.shadow(m, dx=10, dy=40, s=30, op=.5)
    p.fill('surface', m); p.rim(m, .6, 2)
    p.text('بطاقة طايرة', TB, 30, 'ink', cx=180, cy=210)
    obj(p, 'OB-STAR', 60, 260, 150)


@reg('D3-LAYERS', 'SB-BA')
def r_layers(p, c):
    p.gradient('#EAE6FF', '#FFFFFF', 90)
    for i in range(3):
        m = p.mask(lambda cx, i=i: (cx.translate(180 + i * 30, 160 + i * 70), cx.scale(1, .55), cx.rotate(-.6), O._rr(cx, -110, -110, 220, 220, 24), cx.fill()))
        p.shadow(m, dy=24, s=16, op=.2)
        p.fill(['surface', 'primary', 'secondary'][i], m, op=.95)
    if c == 'SB-BA':
        label(p, 'قبل فوق، بعد جوه: بنفس الصورة')


@reg('D3-NONE')
def r_none(p, c):
    p.gradient('background', 'background', 90)
    p.fill('primary', p.rr_mask(80, 140, 200, 140, 18))
    head(p, '2D فقط', 340, 34)


# ================================================================== pointer motion C* (static)
def ptr_scene(p):
    soft_bg(p)
    card(p, 60, 180, 240, 90, 45, 'primary', .2)
    p.text('اطلب الآن', TB, 30, 'surface', cx=180, cy=228)


@reg('C01', 'FX-RIPPLE')
def r_c01(p, c):
    ptr_scene(p)
    for r, op in ((26, .5), (44, .3), (62, .15)):
        p.fill('surface', p.mask(lambda cx, r=r: (cx.arc(240, 250, r, 0, 6.3), cx.set_line_width(3), cx.stroke())), op=op)
    obj(p, 'OB-CURSOR', 56, 258, 272)


@reg('C02', 'C09')
def r_c02(p, c):
    ptr_scene(p)
    if c == 'C09':
        for i, (x, sc, op) in enumerate(((90, 1, .5), (180, 1.05, .75), (270, .85, 1))):
            obj(p, 'OB-CURSOR', 46 * sc, x, 360, sh=i == 2)
        label(p, 'عادي · فوق · ضغط')
    else:
        p.fill('surface', p.circle_mask(240, 250, 22), op=.35)
        obj(p, 'OB-CURSOR', 44, 252, 266)


@reg('C03')
def r_c03(p, c):
    ptr_scene(p)
    for r in (20, 34, 48):
        p.fill('accent', p.mask(lambda cx, r=r: (cx.arc(240, 250, r, 0, 6.3), cx.set_line_width(2.5), cx.stroke())))
    p.fill('accent', p.mask(lambda cx: (cx.move_to(240, 190), cx.line_to(240, 310), cx.move_to(180, 250), cx.line_to(300, 250), cx.set_line_width(1.5), cx.stroke())), op=.6)


@reg('C05', 'C12')
def r_c05(p, c):
    ptr_scene(p)
    p.put(O.ball(p, 26, 'accent', 'gloss'), 210, 330, op=.35 if c == 'C05' else 1)
    obj(p, 'OB-CURSOR', 46, 250, 270)
    if c == 'C12':
        p.put(O.cursor(p, 46), 130, 360, op=.35)


@reg('C06')
def r_c06(p, c):
    ptr_scene(p)
    p.glow(p.rr_mask(60, 180, 240, 90, 45), 'primary', 16, .6)
    obj(p, 'OB-CURSOR', 48, 200, 240)


@reg('C07', 'C08')
def r_c07(p, c):
    ptr_scene(p)
    p.fill('ink', p.mask(lambda cx: (cx.move_to(40, 420), cx.curve_to(40, 320, 200, 380, 236, 256), cx.set_line_width(2.5), cx.set_dash([5, 6] if c == 'C07' else []), cx.stroke())), op=.6)
    obj(p, 'OB-CURSOR', 46, 252, 270)


@reg('C11')
def r_c11(p, c):
    ptr_scene(p)
    rgb, a = O.cursor(p, 52)
    M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), -18, 1)
    p.put((cv2.warpAffine(rgb, M, (a.shape[1], a.shape[0])), cv2.warpAffine(a, M, (a.shape[1], a.shape[0]))), 252, 270, shadow=dict(dy=8, s=6, op=.2))


# ================================================================== glass surface GL*
@reg('GL-TEXT')
def r_gltext(p, c):
    p.gradient('#14173A', '#2B1F5E', 110)
    p.blobs([(90, 180, 70, 'primary'), (270, 260, 80, 'secondary'), (180, 220, 40, 'accent')], blur=6, op=1)
    rng = np.random.default_rng(3)
    for i in range(50):
        p.fill('surface', p.circle_mask(rng.uniform(20, 340), rng.uniform(150, 300), rng.uniform(1, 3)), op=.8)
    p.glass(p.text_full_mask('زجاج', TB, 110, 180, 225), refr=8, bezel=7, frost=1.5, tint=.18, disp=.16)


@reg('GL-3D', 'OB-GSPHERE')
def r_gl3d(p, c):
    p.gradient('#F2EEFF', '#FFFFFF', 90)
    p.fill('primary', p.mask(lambda cx: ([(poly(cx, [(k, 0), (k + 22, 0), (k + 22 - 450, 450), (k - 450, 450)])) for k in range(0, 900, 56)], cx.fill())), op=.85)
    p.fill('accent', p.mask(lambda cx: ([(poly(cx, [(k + 28, 0), (k + 40, 0), (k + 40 - 450, 450), (k + 28 - 450, 450)])) for k in range(0, 900, 56)], cx.fill())))
    p.shadow(p.circle_mask(180, 210, 100), dy=20, s=16, op=.3)
    p.glass(p.circle_mask(180, 210, 100), refr=46, bezel=80, frost=0, tint=.05, disp=.12)
    p.fill('#FFFFFF', p.blur(p.circle_mask(140, 165, 14), 4 * p.K), op=.85)
    m = p.rr_mask(90, 345, 180, 56, 28); p.fill('surface', m)
    p.text('كرة زجاج', TB, 26, 'ink', cx=180, cy=373)


# ================================================================== looks LK*
@reg('LK-WARM', 'LK-TEAL', 'LK-FADE', 'LK-BW', 'LK-VHS', 'LK-PASTEL', 'LK-NOIR')
def r_look(p, c):
    p.gradient('#7FA8D8', '#F3C38E', 90)
    p.fill('#5C6E5A', p.mask(lambda cx: (cx.move_to(0, 330), cx.curve_to(120, 280, 240, 340, 360, 300), cx.line_to(360, 450), cx.line_to(0, 450), cx.close_path(), cx.fill())))
    obj(p, 'OB-CUP', 140, 180, 320)
    p.glow(p.circle_mask(280, 110, 30), '#FFE2A8', 25, .7)
    head(p, 'لون اللقطة', 70, 36, 'surface')
    p.grade(c)


# ================================================================== text treatments TX*
@reg('TX-TYPE')
def r_type(p, c):
    soft_bg(p)
    x, y, w, h = p.text('اكتب فكرتك', TB, 46, 'ink', right=320, cy=200)
    p.fill('primary', p.rr_mask(x - 10, 178, 4, 44, 2))


@reg('TX-MASK', 'TX-SPLIT')
def r_mask(p, c):
    soft_bg(p)
    m = p.text_full_mask('عرض اليوم', TB, 56, 180, 215)
    cut = np.zeros_like(m); cut[: int(215 * p.K)] = 1
    p.fill('ink', m * cut); p.fill('primary', p.shift(m * (1 - cut), 0, 10 * p.K))
    p.fill('ink', p.rr_mask(40, 247, 280, 2, 1), op=.4)


@reg('TX-DECODE')
def r_decode(p, c):
    p.gradient('#0B0F1C', '#0B0F1C', 90)
    p.text('#7@ك%ر3', TB, 44, 'highlight', cx=180, cy=170, rtl=False, op=.5)
    p.text('كود الخصم', TB, 46, 'surface', cx=180, cy=250)


@reg('TX-HILITE')
def r_hilite(p, c):
    soft_bg(p)
    x, y, w, h = p.text('أهم شي', TB, 48, 'ink', cx=180, cy=210, place=False)
    p.fill('accent', p.mask(lambda cx: (cx.move_to(x - 6, 222), cx.line_to(x + w + 6, 214), cx.set_line_width(22), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.stroke())), op=.8)
    p.text('أهم شي', TB, 48, 'ink', cx=180, cy=210)


@reg('TX-FLIP')
def r_flip(p, c):
    soft_bg(p)
    for i, t in enumerate(('قلب', 'الكلمة')):
        a = p.text_mask(t, TB, 54)
        h, w = a.shape
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        k = .25 if i == 0 else 0
        dst = np.float32([[0, h * k], [w, 0], [w, h], [0, h * (1 - k)]])
        a2 = cv2.warpPerspective(a, cv2.getPerspectiveTransform(src, dst), (w, h))
        p.fill('ink', a2, int(180 * p.K - w / 2), int((170 + i * 80) * p.K - h / 2))


@reg('TX-GRADIENT', 'TX-KARAOKE')
def r_tgrad(p, c):
    p.gradient('#0F1230', '#0F1230', 90)
    if c == 'TX-KARAOKE':
        words = [('الكلمة', 'surface', .5, 26), ('المهمة', 'accent', 1, 34), ('تتلون', 'surface', .5, 26)]
        ws = [p.text(t, TB, sz, col, cx=0, cy=0, place=False)[2] for t, col, op, sz in words]
        gap = 10
        right = 180 + (sum(ws) + gap * 2) / 2
        for (t, col, op, sz), w in zip(words, ws):
            p.text(t, TB, sz, col, right=right, cy=225, op=op)
            right -= w + gap
        return
    m = p.text_full_mask('ألوان', TB, 96, 180, 225)
    tmp = new(); tmp.gradient('accent', '#FF4F9A', 0); tmp.blobs([(60, 225, 60, 'secondary')], blur=30)
    p.over(tmp.C, m)


@reg('TX-OUTLINE')
def r_outline(p, c):
    soft_bg(p)
    m = p.text_full_mask('حدود', TB, 96, 180, 180)
    edge = np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8)), 0, 1)
    p.fill('ink', edge)
    p.fill('primary', p.text_full_mask('تعبئة', TB, 96, 180, 300))


# ================================================================== effects FX*
@reg('FX-VIGNETTE', 'LI-DIM')
def r_vig(p, c):
    p.gradient('#3A3F6E', '#1C1F3C', 100)
    obj(p, 'OB-GIFT', 170, 180, 250)
    p.vignette(.9, .05)
    head(p, 'التركيز هنا', 80, 34, 'surface')


@reg('FX-FLARE')
def r_flare(p, c):
    p.gradient('#0E1024', '#1C1F44', 100)
    p.glow(p.circle_mask(250, 150, 16), '#FFF0C8', 30, 1)
    p.fill('#FFF0C8', p.blur(p.rr_mask(0, 148, 360, 4, 2), 2 * p.K), op=.8)
    for k, r in ((.6, 18), (.35, 10), (.1, 26)):
        p.fill('secondary', p.circle_mask(250 - 300 * k, 150 + 200 * k, r), op=.18)
    head(p, 'لمعة عدسة', 330, 36, 'surface')


@reg('FX-SHINE')
def r_shine(p, c):
    p.gradient('#14173A', '#14173A', 90)
    p.put(O.card3d(p, 260, 'primary', 'accent'), 180, 230, shadow=dict(dy=16, s=16, op=.5))
    m = p.mask(lambda cx: (poly(cx, [(150, 120), (190, 120), (140, 340), (100, 340)]), cx.fill()))
    p.fill('#FFFFFF', p.blur(m, 3 * p.K), op=.35)


@reg('FX-BURST')
def r_burst(p, c):
    soft_bg(p)
    rng = np.random.default_rng(6)
    for k in range(40):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(60, 160)
        p.put(O.ball(p, rng.uniform(6, 16), ['primary', 'accent', 'secondary'][k % 3], 'gloss'), 180 + r * math.cos(a), 230 + r * math.sin(a))
    obj(p, 'OB-GIFT', 110, 180, 230)


@reg('FX-FREEZE')
def r_freeze(p, c):
    soft_bg(p)
    obj(p, 'OB-BOTTLE', 190, 180, 240)
    m = p.mask(lambda cx: (cx.translate(250, 330), cx.rotate(-.25), O._rr(cx, -80, -26, 160, 52, 8), cx.set_line_width(4), cx.stroke()))
    p.fill('#E0402E', m)
    a = p.text_mask('الأكثر طلباً', TB, 22)
    M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), 14, 1)
    a = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]))
    p.fill('#E0402E', a, int(250 * p.K - a.shape[1] / 2), int(330 * p.K - a.shape[0] / 2))


@reg('FX-RAMP', 'ED-RAMP')
def r_ramp(p, c):
    soft_bg(p)
    ghosts(p, lambda s: O.ball(p, s, 'accent', 'gloss'), [(40 + 280 * (math.sin(t * math.pi / 2) ** .5), 300 - t * 60, 46) for t in np.linspace(0, 1, 7)], .06)
    head(p, 'سريع ثم بطيء', 90, 34)


@reg('FX-SCAN')
def r_scan(p, c):
    p.gradient('#0B1A16', '#06100D', 90)
    p.text('ON AIR', TB, 56, 'highlight', cx=180, cy=225, rtl=False)
    for y in range(0, PH, 4):
        p.fill('#000000', p.rr_mask(0, y, 360, 1.4, 0), op=.35)


# ================================================================== storyboard templates -> post / carousel structure SB* NR*
def slide_strip(p, items, title=None):
    p.gradient('#ECEBF4', '#ECEBF4', 90)
    n = len(items)
    w = (PW - 20 - (n - 1) * 8) / n
    for i, (t, o) in enumerate(items):
        x = 10 + i * (w + 8)
        card(p, x, 110, w, w * 1.25, 10, 'surface', .14)
        if o:
            obj(p, o, w * .6, x + w / 2, 110 + w * .7, sh=False)
        p.text(t, TB, max(12, min(16, w * .16)), 'ink', cx=x + w / 2, cy=110 + w * 1.12)
        p.text(str(i + 1), TB, 12, 'muted', cx=x + w / 2, cy=128, rtl=False)
    if title:
        head(p, title, 60, 26)


@reg('SB-PSC', 'NR-PROBLEM')
def r_psc(p, c):
    slide_strip(p, [('المشكلة', 'OB-CHAT'), ('الحل', 'OB-CHECK'), ('النتيجة', 'OB-STAR'), ('اطلب', 'OB-ARROW')], 'مشكلة · حل · دعوة')


@reg('SB-LIST', 'NR-RULES', 'CR-NUM')
def r_list(p, c):
    soft_bg(p)
    for i, t in enumerate(('اختار الهدية', 'اكتب الاسم', 'استلم بيومين')):
        y = 140 + i * 80
        card(p, 40, y - 30, 280, 60, 18, 'surface', .12)
        p.put(O.puffy(p, 44, lambda cx: (cx.arc(.5, .5, .48, 0, 6.3), cx.fill()), 'primary', 'clay'), 290, y)
        p.text(str(i + 1), TB, 22, 'surface', cx=290, cy=y + 2, rtl=False)
        p.text(t, TB, 22, 'ink', right=258, cy=y)
    head(p, '٣ خطوات', 70, 34)


@reg('SB-QA', 'NR-LOOP')
def r_qa(p, c):
    soft_bg(p)
    p.put(O.puffy(p, 120, lambda cx: (cx.set_line_width(.16), cx.set_line_cap(cairo.LINE_CAP_ROUND), cx.arc(.5, .32, .2, math.pi, .35 * math.pi), cx.line_to(.5, .62), cx.stroke(), cx.arc(.5, .84, .08, 0, 6.3), cx.fill()), 'accent', 'clay'), 180, 190, shadow=dict(dy=8, s=8, op=.2))
    head(p, 'ليش يصير هيج؟', 320, 30)
    sub(p, 'الجواب بالسلايد الجاي', 362, 18)


@reg('NR-MECH')
def r_mech(p, c):
    soft_bg(p)
    for i, (o, t) in enumerate((('OB-PHONE', 'السبب'), ('OB-ARROW', ''), ('OB-HEART', 'النتيجة'))):
        obj(p, o, 90 if o != 'OB-ARROW' else 60, 70 + i * 110, 230)
        if t:
            p.text(t, TB, 18, 'ink', cx=70 + i * 110, cy=310)
    head(p, 'ليش يصير؟', 90, 34)


@reg('NR-ONE')
def r_one(p, c):
    p.gradient('primary', 'primary', 90)
    p.text('فكرة وحدة', TB, 56, 'surface', cx=180, cy=200)
    p.text('تكفي', TB, 56, 'accent', cx=180, cy=270)


# ================================================================== motion principles MP* (static cues)
@reg('MP-EASE')
def r_ease(p, c):
    soft_bg(p)
    ghosts(p, lambda s: O.ball(p, s, 'primary', 'gloss'), [(40 + 280 * (1 - (1 - t) ** 3), 250, 50) for t in np.linspace(0, 1, 7)], .05)
    head(p, 'يبدأ سريع ويوقف بنعومة', 110, 24)


@reg('MP-WINDUP')
def r_windup(p, c):
    soft_bg(p)
    p.put(O.ball(p, 70, 'accent', 'clay', squash=.8), 90, 260, op=.35)
    speedlines(p, 140, 250, 250, 250, 5, 'muted', .5, 40)
    p.put(O.ball(p, 80, 'accent', 'gloss'), 290, 250, shadow=dict(dy=8, s=8, op=.2))
    head(p, 'يرجع ورا قبل ما ينطلق', 100, 24)


@reg('MP-SQUASH')
def r_squash(p, c):
    p.gradient('background', '#FFFFFF', 90)
    p.fill('#DDE1F2', p.rr_mask(0, 380, 360, 70, 0))
    p.put(O.ball(p, 100, 'accent', 'gloss', squash=.6), 180, 360, shadow=dict(dy=4, s=6, op=.3))
    p.put(O.ball(p, 70, 'accent', 'gloss', squash=1.3), 180, 140, op=.35)
    head(p, 'ينضغط', 60, 30)


@reg('MP-SECOND')
def r_second(p, c):
    soft_bg(p)
    obj(p, 'OB-GIFT', 170, 180, 260)
    p.put(O.star(p, 40, 'accent', 'metal'), 280, 160); p.put(O.star(p, 26, 'accent', 'metal'), 300, 200)
    head(p, 'وياها لمسات صغيرة', 80, 28)


@reg('LI-RIM')
def r_rim(p, c):
    p.gradient('#0B0C1E', '#05060F', 100)
    spr = O.bottle(p, 220, '#1A1C34', 'gloss')
    rgb, a = spr
    edge = np.clip(a - cv2.erode((a > .5).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32), 0, 1)
    rgb = rgb * (1 - edge[..., None]) + p.col('secondary') * edge[..., None]
    p.put((rgb, a), 180, 240)
    head(p, 'ضوء حافة', 400, 30, 'surface')


# ================================================================== CTA & HUD (static)
@reg('CT-KEYWORD', 'CT-DM')
def r_ctkey(p, c):
    soft_bg(p)
    head(p, 'اكتبلي بالرسائل', 120, 32)
    card(p, 30, 200, 300, 64, 32, 'surface', .16)
    p.text('هدية' if c == 'CT-KEYWORD' else 'هلا', TB, 26, 'ink', right=270, cy=232)
    p.put(O.puffy(p, 50, lambda cx: (cx.arc(.5, .5, .48, 0, 6.3), cx.fill()), 'primary', 'clay'), 62, 232)
    p.fill('surface', p.mask(lambda cx: (poly(cx, [(52, 220), (76, 232), (52, 244), (56, 232)]), cx.fill())))


@reg('CT-SAVE')
def r_ctsave(p, c):
    soft_bg(p)
    p.put(O.puffy(p, 120, lambda cx: (poly(cx, [(.22, .08), (.78, .08), (.78, .92), (.5, .7), (.22, .92)]), cx.fill()), 'primary', 'clay'), 180, 200, shadow=dict(dy=10, s=10, op=.2))
    head(p, 'احفظ البوست', 330, 32)


@reg('CT-SEND')
def r_ctsend(p, c):
    soft_bg(p)
    p.put(O.puffy(p, 120, lambda cx: (poly(cx, [(.08, .45), (.92, .1), (.6, .92), (.46, .58)]), cx.fill()), 'secondary', 'clay'), 180, 200, shadow=dict(dy=10, s=10, op=.2))
    head(p, 'دزّه لصاحبك', 330, 32)


@reg('CT-END')
def r_ctend(p, c):
    p.gradient('primary', '#3E1FC2', 120)
    p.fill('surface', p.circle_mask(180, 180, 54)); obj(p, 'OB-HEART', 60, 180, 180, sh=False)
    p.text('@yourpage', TB, 30, 'surface', cx=180, cy=290, rtl=False)
    chip(p, 'تابعنا', 180, 350, 'accent', 'ink', 20)


@reg('HD-CHECK')
def r_hdcheck(p, c):
    soft_bg(p)
    for i, t in enumerate(('توصيل مجاني', 'ضمان سنة', 'دفع عند الاستلام')):
        y = 150 + i * 70
        p.put(O.check(p, 44, 'highlight'), 290, y)
        p.text(t, TB, 24, 'ink', right=260, cy=y)


@reg('HD-TRACKS')
def r_hdtracks(p, c):
    soft_bg(p, True)
    for i, (t, v) in enumerate((('حركة', .9), ('ضوء', .6), ('كاميرا', .4), ('صوت', .75))):
        y = 140 + i * 56
        p.text(t, TB, 18, 'surface', right=330, cy=y)
        p.fill('surface', p.rr_mask(40, y - 6, 220, 12, 6), op=.15)
        p.fill('secondary', p.rr_mask(40, y - 6, 220 * v, 12, 6))


@reg('HD-WAVE')
def r_hdwave(p, c):
    soft_bg(p)
    rng = np.random.default_rng(3)
    for i in range(40):
        h = 6 + abs(math.sin(i * .5)) * 50 * rng.uniform(.5, 1)
        p.fill('primary', p.rr_mask(40 + i * 7, 300 - h / 2, 4, h, 2))
    head(p, 'بودكاست', 150, 40)


# ================================================================== post-only sections
@reg('LY-CENTER')
def r_ly_center(p, c):
    soft_bg(p); head(p, 'العنوان', 80, 40); obj(p, 'OB-GIFT', 130, 180, 200)
    card(p, 60, 300, 240, 60, 20, 'surface', .12); p.text('السعر', TB, 24, 'ink', cx=180, cy=330)
    chip(p, 'اطلب', 180, 395, 'primary', 'surface', 18)


@reg('LY-HERO')
def r_ly_hero(p, c):
    soft_bg(p)
    p.text('٥٠٪', TB, 150, 'primary', cx=180, cy=180)
    p.text('على كل شي', TB, 36, 'ink', cx=180, cy=300)


@reg('LY-SPLIT')
def r_ly_split(p, c):
    soft_bg(p)
    p.fill('primary', p.rr_mask(0, 0, 160, 450, 0), op=.12)
    obj(p, 'OB-BOTTLE', 220, 80, 250)
    p.text('عطر', TB, 50, 'ink', right=340, cy=170)
    p.text('جديد', TB, 50, 'primary', right=340, cy=230)
    p.text('٤٥ ألف', TM, 24, 'muted', right=340, cy=290)


@reg('LY-GRID')
def r_ly_grid(p, c):
    soft_bg(p)
    for i in range(4):
        x, y = 30 + (i % 2) * 155, 90 + (i // 2) * 170
        card(p, x, y, 145, 155, 18, 'surface', .12)
        obj(p, ['OB-JAR', 'OB-TUBE', 'OB-BOTTLE', 'OB-CUP'][i], 90, x + 72, y + 70, sh=False)
        p.text(['كريم', 'سيروم', 'عطر', 'كوب'][i], TB, 18, 'ink', cx=x + 72, cy=y + 135)
    head(p, 'المنتجات', 50, 30)


@reg('LY-DIAG')
def r_ly_diag(p, c):
    soft_bg(p)
    p.fill('primary', p.mask(lambda cx: (poly(cx, [(0, 260), (360, 140), (360, 450), (0, 450)]), cx.fill())))
    p.text('وصل', TB, 70, 'ink', cx=120, cy=120)
    obj(p, 'OB-PHONE', 200, 250, 320)


@reg('LY-FRAME')
def r_ly_frame(p, c):
    p.gradient('#F6F1EA', '#F6F1EA', 90)
    m = p.rr_mask(40, 40, 280, 300, 140)
    p.fill('#E9DDCB', m); obj(p, 'OB-JAR', 170, 180, 200)
    p.text('عناية يومية', TB, 34, 'ink', cx=180, cy=385)


@reg('LY-LIST')
def r_ly_list(p, c):
    r_hdcheck(p, c); head(p, 'يشمل:', 70, 34)


@reg('LY-QUOTE')
def r_ly_quote(p, c):
    p.gradient('surface', 'background', 90)
    p.text('«', TB, 120, 'primary', cx=300, cy=110)
    p.text('أحسن هدية', TB, 44, 'ink', cx=180, cy=210)
    p.text('وصلتني بحياتي', TB, 44, 'ink', cx=180, cy=265)
    p.text('مثال توضيحي', TM, 16, 'muted', cx=180, cy=330)


def ob_showcase(code):
    def f(p, c):
        p.gradient('#EEEAF8', '#FFFFFF', 90)
        p.fill('#DCD6F0', p.mask(lambda cx: (cx.save(), cx.translate(180, 330), cx.scale(1, .2), cx.arc(0, 0, 120, 0, 6.3), cx.restore(), cx.fill())))
        size = 230
        obj(p, code, size, 180, 215)
        p.text(O.OBJECTS[code][0], TB, 26, 'ink', cx=180, cy=395)
    return f


for _code in O.OBJECTS:
    if _code not in R and O.OBJECTS[_code][1]:
        R[_code] = ob_showcase(_code)


@reg('CR-THREAD')
def r_cr_thread(p, c):
    slides3(p)
    p.fill('primary', p.mask(lambda cx: (cx.move_to(14, 240), cx.curve_to(100, 140, 180, 280, 240, 170), cx.curve_to(290, 110, 320, 220, 346, 180), cx.set_line_width(3), cx.stroke())))
    label(p, 'خط واحد يكمل عبر كل السلايدات')


@reg('CR-OBJ')
def r_cr_obj(p, c):
    slides3(p, ('surface', 'surface', 'surface'))
    for i, x in enumerate((66, 180, 294)):
        obj(p, 'OB-GIFT', 60 + i * 10, x, 200 + (i - 1) * 10)
    label(p, 'نفس المجسم يمشي من سلايد لسلايد')


@reg('PH-CUTOUT', 'PH-FRAME', 'PH-DUOTONE', 'PH-ROUND', 'PH-POLAROID', 'PH-GLASS')
def r_photo(p, c):
    soft_bg(p)
    ph = new(); ph.gradient('#C9B8A6', '#8C7A6A', 100)
    ph.put(O.bottle(ph, 230, 'primary', 'gloss'), 180, 230)
    if c == 'PH-DUOTONE':
        L = (ph.C * [.3, .59, .11]).sum(-1, keepdims=True)
        ph.C = ph.col('ink') * (1 - L) + ph.col('secondary') * L
    if c == 'PH-CUTOUT':
        p.put(O.bottle(p, 260, 'primary', 'gloss'), 180, 230, shadow=dict(dx=10, dy=18, s=16, op=.3))
        p.fill('accent', p.circle_mask(180, 230, 110), op=.25)
        p.put(O.bottle(p, 260, 'primary', 'gloss'), 180, 230)
    else:
        m = {'PH-FRAME': p.rr_mask(50, 60, 260, 320, 0), 'PH-DUOTONE': p.rr_mask(40, 50, 280, 340, 20), 'PH-ROUND': p.circle_mask(180, 220, 140),
             'PH-POLAROID': p.rr_mask(60, 60, 240, 260, 2), 'PH-GLASS': p.rr_mask(40, 50, 280, 340, 30)}[c]
        if c == 'PH-POLAROID':
            fr = p.mask(lambda cx: (cx.translate(180, 230), cx.rotate(-.06), O._rr(cx, -135, -150, 270, 320, 4), cx.fill()))
            p.shadow(fr, dy=10, s=10, op=.25); p.fill('#FFFFFF', fr)
            m = p.mask(lambda cx: (cx.translate(180, 205), cx.rotate(-.06), cx.rectangle(-118, -118, 236, 236), cx.fill()))
        else:
            p.shadow(m, dy=12, s=14, op=.22)
        p.over(ph.C, m)
        if c == 'PH-FRAME':
            p.fill('surface', np.clip(m - cv2.erode(m, np.ones((15, 15), np.uint8)), 0, 1))
        if c == 'PH-GLASS':
            p.glass(p.rr_mask(70, 300, 220, 70, 24), refr=10, bezel=12, frost=10, tint=.2)
            p.text('عطر جديد', TB, 26, 'surface', cx=180, cy=335)


# ================================================================== main
VIDEO_ONLY = {'SO-VOICE', 'SO-PULSE', 'SO-SFX', 'SO-LOWWOOSH', 'SO-RISER', 'SO-TYPE', 'SO-SILENT',
              'ED-JUMP', 'ED-JL', 'ED-BEAT', 'ED-BROLL'}


def render(code):
    p = new()
    f = R[code]
    f(p, code)
    return p


def main():
    global PAL
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--pal', default=None)
    ap.add_argument('--only', default=None)
    ap.add_argument('--ext', default='webp')
    ap.add_argument('--scale', type=float, default=1.0)
    a = ap.parse_args()
    PAL = json.loads(a.pal) if a.pal else None
    os.makedirs(a.out, exist_ok=True)
    codes = a.only.split(',') if a.only else sorted(R)
    t0 = time.time()
    bad = []
    for c in codes:
        try:
            render(c).save(os.path.join(a.out, f'{c}.{a.ext}'), scale=a.scale, quality=82)
        except Exception as e:  # keep going, report at the end
            bad.append((c, repr(e)))
    print(f'{len(codes) - len(bad)} previews in {time.time() - t0:.1f}s')
    for c, e in bad:
        print('FAILED', c, e)



@reg('CS-3', 'CS-5', 'CS-7', 'CS-10')
def r_cs(p, c):
    n = int(c.split('-')[1])
    p.gradient('#ECEBF4', '#ECEBF4', 90)
    cols, w = min(n, 5), 58
    rows = (n + cols - 1) // cols
    x0 = PW / 2 - (cols * (w + 8) - 8) / 2
    for i in range(n):
        x, y = x0 + (i % cols) * (w + 8), 150 + (i // cols) * (w * 1.25 + 14)
        card(p, x, y, w, w * 1.25, 8, 'surface' if i else 'primary', .12)
        p.text(str(i + 1), TB, 18, 'ink' if i else 'surface', cx=x + w / 2, cy=y + w * .62, rtl=False)
    head(p, f'{n} سلايدات', 80, 36)


if __name__ == '__main__':
    main()
