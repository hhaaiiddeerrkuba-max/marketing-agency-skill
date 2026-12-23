import math, sys, subprocess, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 28
BG = (243, 239, 230); INK = (20, 33, 61); PRI = (47, 91, 255); SEC = (255, 122, 61); ACC = (18, 184, 134); WH = (255, 255, 255)
FD = os.environ.get('FONTS_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'fonts')) + '/'
OUT = os.path.join(os.environ.get('WORK', os.getcwd()), 'out3')
FINAL = os.environ.get('FINAL') == '1'
os.makedirs(OUT, exist_ok=True)


def tint(c, a):
    return tuple(int(BG[i] * (1 - a) + c[i] * a) for i in range(3))


def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(p): p = cl(p); return 1 - (1 - p) ** 3
def ei(p): p = cl(p); return p ** 3
def bk(p):
    p = cl(p); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


_fc = {}
def F(size, b=True):
    k = (size, b)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + ('IBMPlexSansArabic-Bold.ttf' if b else 'IBMPlexSansArabic-Regular.ttf'), size, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]


_tc = {}
def txt(s, size, col, b=True):
    k = (s, size, col, b)
    if k in _tc: return _tc[k]
    f = F(size, b)
    w = int(f.getlength(s, direction='rtl', language='ar')) + 24
    h = int(size * 1.75)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w - 12, int(size * 0.28)), s, font=f, fill=col + (255,), anchor='ra', direction='rtl', language='ar')
    _tc[k] = im
    return im


def twidth(s, size, b=True):
    return F(size, b).getlength(s, direction='rtl', language='ar')


def S2(w, h, fn):
    im = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), 2)
    return im.resize((w, h), Image.LANCZOS)


def rr(w, h, r, fill, outline=None, ow=0, shadow=False):
    pad = 70 if shadow else 4
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 22, pad + w, pad + h + 22), r, fill=INK + (58,))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24)))
    body = S2(w, h, lambda d, k: d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), r * k, fill=fill + (255,), outline=(outline + (255,) if outline else None), width=ow * k))
    im.alpha_composite(body, (pad, pad))
    return im


def circ(d, col):
    return S2(d, d, lambda dr, k: dr.ellipse((0, 0, d * k - 1, d * k - 1), fill=col + (255,)))


def ring(d, col, w):
    return S2(d, d, lambda dr, k: dr.ellipse((w * k // 2, w * k // 2, d * k - w * k // 2, d * k - w * k // 2), outline=col + (255,), width=w * k))


def star(sz, col):
    pts = [(0, -1), (.22, -.22), (1, 0), (.22, .22), (0, 1), (-.22, .22), (-1, 0), (-.22, -.22)]
    return S2(sz, sz, lambda d, k: d.polygon([(sz * k / 2 + x * sz * k / 2 * .95, sz * k / 2 + y * sz * k / 2 * .95) for x, y in pts], fill=col + (255,)))


def pill(w, h, fill, text, col, size, b=True):
    im = rr(w, h, h // 2, fill)
    t = txt(text, size, col, b)
    im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2 - 2))
    return im


def paste(fr, sp, cx, cy, sc=1.0, a=1.0, rot=0):
    if a <= 0.01 or sc <= 0.01: return
    if abs(sc - 1) > 1e-3:
        sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.BILINEAR)
    if rot:
        sp = sp.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 0.99:
        sp = sp.copy(); sp.putalpha(sp.getchannel('A').point(lambda v: int(v * a)))
    fr.paste(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)), sp)



PH = os.environ.get('PHOTOS_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photos')) + '/'
def photo(name, w, h, r, fx=.5, fy=.5, zoom=1.0):
    try:
        im = Image.open(PH + name).convert('RGB')
    except OSError:  # no photo given: soft placeholder in the palette (put your own photos in PHOTOS_DIR)
        im = Image.new('RGB', (max(w, 8), max(h, 8)), BG)
        ImageDraw.Draw(im).ellipse((w * .2, h * .2, w * .8, h * .8), fill=PRI)
    sc = max(w / im.width, h / im.height) * zoom
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    x = int(min(max(fx * im.width - w / 2, 0), im.width - w)); y = int(min(max(fy * im.height - h / 2, 0), im.height - h))
    im = im.crop((x, y, x + w, y + h)).convert('RGBA')
    m = S2(w, h, lambda d, k: d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), r * k, fill=(255, 255, 255, 255))).getchannel('A')
    im.putalpha(m)
    return im

# ---------- sample ads ----------
def mk_ad(kind):
    cw, ch = 640, 860
    tag = (pill(130, 48, BG, 'نموذج', INK, 28), -200, -388, .15)
    if kind == 1:
        base = rr(cw, ch, 56, INK, shadow=True)
        parts = [(circ(360, SEC), 90, -150, .3), (circ(250, PRI), -120, -20, .5), (ring(150, BG, 10), 150, 70, .75),
                 (txt('عرض اليوم', 84, BG), 0, 200, .95), (txt('إعلان نموذجي', 38, BG, False), 0, 275, 1.15), (pill(300, 84, BG, 'اطلب الآن', INK, 40), 0, 350, 1.4)]
    elif kind == 3:
        base = rr(cw, ch, 56, WH, INK, 4, shadow=True)
        parts = [(photo('p8386643.jpg', 540, 430, 40, .38, .5), 0, -165, .3), (star(60, SEC), 200, -330, .9),
                 (txt('مودا', 110, INK), 0, 125, .9), (txt('تشكيلة جديدة', 40, INK, False), 0, 215, 1.1), (pill(300, 84, SEC, 'تسوق الآن', INK, 40), 0, 330, 1.3)]
    elif kind == 4:
        base = rr(cw, ch, 56, INK, shadow=True)
        parts = [(photo('p8450248.jpg', 540, 430, 40, .6, .5, 1.15), 0, -140, .3), (star(54, BG), -215, -330, .7), (star(40, SEC), 225, -330, .9),
                 (txt('عطر الليل', 88, BG), 0, 208, .95), (txt('مجموعة فاخرة', 38, SEC, False), 0, 305, 1.15)]
    else:
        base = rr(cw, ch, 56, SEC, shadow=True)
        parts = [(photo('p2101150.jpg', 540, 430, 40, .3, .45), 0, -140, .3),
                 (txt('كافيه', 104, INK), 0, 195, .95), (txt('قهوتك جاهزة', 40, INK, False), 0, 288, 1.15), (pill(240, 80, INK, 'اطلب', BG, 40), 0, 372, 1.35)]
    parts.append(tag)
    return base, parts


def draw_ad(fr, ad, cx, cy, t, sc=1.0, a=1.0):
    base, parts = ad
    pb = bk(t / .45)
    paste(fr, base, cx, cy, sc * pb, a)
    for p in parts:
        sp, dx, dy, dl = p[:4]
        pp = cl((t - dl) / .4)
        if pp <= 0: continue
        fl = 5 * math.sin(t * 2 + dl * 5)
        if len(p) > 4: fl = 10 * math.sin(t * 3 + dx * .1)
        paste(fr, sp, cx + dx * sc, cy + (dy + fl) * sc, sc * bk(pp), a * min(1, pp * 3))


ADS = {k: mk_ad(k) for k in (1, 3, 4, 5)}

# ---------- headline ----------
def head(fr, lines, tl, ox, oy, cy, size, hi=(), gap=130, start=.3):
    i = 0
    n = len(lines)
    for li, words in enumerate(lines):
        sz = size
        sp = sz * .27
        while sum(twidth(w, sz) for w in words) + sp * (len(words) - 1) > 900: sz -= 4
        sp = sz * .27
        tot = sum(twidth(w, sz) for w in words) + sp * (len(words) - 1)
        xr = W / 2 + tot / 2
        y = cy + (li - (n - 1) / 2) * gap
        for wi, w in enumerate(words):
            wd = twidth(w, sz)
            p = cl((tl - start - i * .11) / .38)
            col = PRI if (li, wi) in hi else INK
            sprt = txt(w, sz, col)
            cx = xr - wd / 2
            if p > 0:
                paste(fr, sprt, cx + ox, y + oy + 36 * (1 - eo(p)), .85 + .15 * bk(p), min(1, p * 2.5))
            xr -= wd + sp
            i += 1


# ---------- scenes ----------
PH_OUT = rr(460, 900, 80, INK, shadow=True)
def mk_phone():
    im = Image.new('RGBA', (460 + 8 + 0, 900 + 8), (0, 0, 0, 0))
    im.alpha_composite(rr(460, 900, 80, INK), (0, 0)); im.alpha_composite(rr(424, 864, 62, BG), (18 - 4 + 4, 18))
    return im
PHONE = S2(460, 900, lambda d, k: (d.rounded_rectangle((0, 0, 460 * k - 1, 900 * k - 1), 80 * k, fill=INK + (255,)), d.rounded_rectangle((18 * k, 18 * k, 442 * k, 882 * k), 62 * k, fill=BG + (255,)), d.rounded_rectangle((170 * k, 30 * k, 290 * k, 54 * k), 12 * k, fill=INK + (255,))))
PHONE_SH = rr(460, 900, 80, INK, shadow=True)

VID = (rr(640, 860, 56, INK, shadow=True), [(photo('p35285617.jpg', 540, 430, 40, .47, .66), 0, -140, .1), (circ(130, ACC), 0, -140, .2), (txt('إعلانك', 84, BG), 0, 200, .6)])
TILES = [photo('p3858268.jpg', 260, 260, 36, .45, .5), photo('p35285617.jpg', 260, 260, 36, .47, .66), photo('p8450248.jpg', 260, 260, 36, .6, .5, 1.3)]


def tri(sz, col):
    return S2(sz, sz, lambda d, k: d.polygon([(sz * k * .28, sz * k * .15), (sz * k * .28, sz * k * .85), (sz * k * .86, sz * k * .5)], fill=col + (255,)))
TRI = tri(90, INK)
TAG = S2(600, 440, lambda d, k: (d.rounded_rectangle((0, 0, 600 * k - 1, 440 * k - 1), 70 * k, fill=PRI + (255,)), d.ellipse((60 * k, 60 * k, 110 * k, 110 * k), fill=BG + (255,))))
TAG_SH = rr(10, 10, 4, INK)

CY = 1030


def sc1(fr, tl, ox, oy):
    head(fr, [['إعلان', 'مثل', 'هذا؟']], tl, ox, oy, 450, 128, hi={(0, 2)})
    draw_ad(fr, ADS[1], 540 + ox, CY + oy, tl)


def sc2(fr, tl, ox, oy):
    head(fr, [['بـ15', 'ألف', 'دينار', 'فقط']], tl, ox, oy, 450, 120, hi={(0, 0), (0, 1)})
    p = bk(tl / .6)
    rot = 16 * (1 - cl(tl / .8)) * math.sin(tl * 9) + 5 * math.sin(tl * 1.6)
    paste(fr, TAG, 600 + ox, 920 + oy - 700 * (1 - cl(p)) , 1.0, 1.0, rot)
    t1 = txt('15', 260, WH); t2 = txt('ألف دينار', 70, WH)
    pp = cl((tl - .5) / .4)
    paste(fr, t1, 600 + ox + 8, 905 + oy, .8 + .2 * bk(pp), pp)
    paste(fr, t2, 600 + ox, 1070 + oy, .8 + .2 * bk(cl((tl - .75) / .4)), cl((tl - .75) / .3))
    draw_ad(fr, ADS[1], 215 + ox, 1330 + oy, tl + 2.0, .36)
    for i, (dx, dy) in enumerate(((300, -150), (-360, 170), (330, 230))):
        paste(fr, star(70 if i else 90, SEC if i != 1 else ACC), 600 + dx + ox, 920 + dy + oy, (.7 + .3 * math.sin(tl * 5 + i)) * bk(cl((tl - .9 - i * .15) / .3)))


def station(k, words, hi, ad):
    def f(fr, tl, ox, oy):
        head(fr, [words], tl, ox, oy, 450, 120, hi=hi)
        draw_ad(fr, ADS[ad], 540 + ox, CY + oy, tl)
    return f
sc3 = station(3, ['بدون', 'جلسة', 'تصوير'], {(0, 0)}, 3)
sc4 = station(4, ['بدون', 'مصور'], {(0, 0)}, 4)
sc5 = station(5, ['وبدون', 'إنتاج', 'معقد'], {(0, 0)}, 5)


def sc6(fr, tl, ox, oy):
    head(fr, [['صور', 'مشروعك'], ['تتحول', 'إلى', 'إعلان']], tl, ox, oy, 430, 112, hi={(1, 2)}, gap=135)
    cx, cy = 540 + ox, CY + 30 + oy
    pre = cl((tl - .2) / 1.3)
    start = [(-380, -250, -14), (390, -150, 12), (-340, 330, 9)]
    for i, tl_ in enumerate(TILES):
        sx, sy, r = start[i]
        e = eo(cl((tl - .2 - i * .15) / 1.2))
        x = cx + sx * (1 - e) + (i - 1) * 18 * e; y = cy + sy * (1 - e) + (i - 1) * 14 * e
        a = 1 - eo(cl((tl - 1.9) / .45))
        paste(fr, tl_, x, y, 1.0 + .15 * e, a * cl(tl * 4), r * (1 - e) + (i - 1) * 6 * e)
    v = cl((tl - 1.7) / .6)
    if v > 0:
        base, parts = VID
        paste(fr, base, cx, cy, .35 + .65 * bk(v), 1)
        if v > .5:
            for p in parts:
                paste(fr, p[0], cx + p[1], cy + p[2], .35 + .65 * bk(v), cl(v * 2 - 1))
            paste(fr, tri(70, INK), cx + 4, cy - 140, .35 + .65 * bk(v), cl(v * 2 - 1))
            bw = 440; px = cx - bw / 2; py = cy + 300
            d = ImageDraw.Draw(fr)
            d.rounded_rectangle((px, py, px + bw, py + 16), 8, fill=tint(BG, .35) if False else (70, 80, 110))
            fillw = bw * cl((tl - 2.3) / 1.6)
            if fillw > 8: d.rounded_rectangle((px, py, px + fillw, py + 16), 8, fill=SEC)


def sc7(fr, tl, ox, oy):
    head(fr, [['وهذا', 'الفيديو', 'نفسه'], ['نموذج', 'لشغلي']], tl, ox, oy, 400, 108, hi={(1, 0)}, gap=130)
    z = 1 + .06 * cl(tl / 3.5)
    cx, cy = 540 + ox, 1055 + oy
    paste(fr, PHONE_SH, cx, cy, .8 * z * bk(tl / .5))
    paste(fr, PHONE, cx, cy, .8 * z * bk(tl / .5))
    draw_ad(fr, ADS[1], cx, cy + 10, tl + .6, .52 * z)
    for i, (dx, dy) in enumerate(((-330, -260), (340, -150), (-310, 300), (320, 330))):
        paste(fr, star(60 if i % 2 else 80, SEC if i % 2 else PRI), cx + dx, cy + dy, (.75 + .3 * math.sin(tl * 4 + i)) * bk(cl((tl - .8 - i * .2) / .3)))


def sc8(fr, tl, ox, oy):
    head(fr, [['موشن', 'إعلاني'], ['بـ15,000', 'د.ع']], tl, ox, oy, 420, 118, hi={(1, 0), (1, 1)}, gap=140)
    cx, cy = 540 + ox, 1090 + oy
    pulse = 1 + .04 * math.sin(tl * 6)
    for i in range(3):
        u = ((tl * .9 + i / 3) % 1)
        paste(fr, ring(700, SEC, 8), cx, cy, .6 + .8 * u, (1 - u) * .8 * cl(tl / .4))
    paste(fr, circ(620, SEC), cx, cy, bk(tl / .5) * pulse)
    pp = cl((tl - .4) / .4)
    paste(fr, txt('15,000', 168, WH), cx, cy - 40, (.7 + .3 * bk(pp)) * pulse, pp)
    paste(fr, txt('دينار عراقي', 64, WH, False), cx, cy + 130, .8 + .2 * bk(cl((tl - .6) / .4)), cl((tl - .6) / .3))
    cols = [PRI, ACC, INK, SEC]
    for i in range(10):
        ang = i * 36 + 10; u = cl((tl - .35) / 1.2)
        r = 330 + 160 * eo(u) + 20 * i % 50
        paste(fr, circ(22 if i % 2 else 32, cols[i % 4]), cx + math.cos(math.radians(ang)) * r, cy + math.sin(math.radians(ang)) * r, 1 - ei(u) * .3, 1 - ei(cl((u - .6) / .4)))


def sc9(fr, tl, ox, oy):
    head(fr, [['تريد', 'إعلان', 'لمشروعك؟']], tl, ox, oy, 450, 116, hi={(0, 1)})
    cx = 540 + ox
    bp = bk(cl((tl - .5) / .5))
    paste(fr, rr(700, 190, 95, PRI, shadow=True), cx, 800 + oy, bp)
    paste(fr, txt('راسلوني', 104, WH), cx, 795 + oy, bp, cl((tl - .5) / .3))
    ks = [1, 3, 4, 5]
    for i, k in enumerate(ks):
        pp = cl((tl - 1.0 - i * .18) / .5)
        base, parts = ADS[k]
        x = 540 - 3 * 105 + i * 210 * 1.0
        x = 165 + i * 250 + ox
        paste(fr, base, x, 1280 + oy + 14 * math.sin(tl * 2 + i), .36 * bk(pp), min(1, pp * 3))
        for p in parts[:4]:
            paste(fr, p[0], x + p[1] * .36 * 1.0, 1280 + oy + p[2] * .36 + 14 * math.sin(tl * 2 + i), .36 * bk(pp), min(1, pp * 3))
    chime = cl((tl - 2.2) / 1.0)
    if 0 < chime < 1:
        paste(fr, ring(500, ACC, 6), cx, 800 + oy, .6 + 1.2 * eo(chime), 1 - chime)


SCENES = [sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8, sc9]
STARTS = [0, 3, 5, 8, 11, 14, 18, 22, 25, 28]
DIRS = [(0, 0), (1300, 0), (-1300, 0), (1300, 0), (-1300, 0), (0, 1500), (1300, 0), (0, -1500), (1300, 0)]
NOTE = ['إعلان موشن جذاب مباشرة', 'انتقال يكشف السعر', 'نموذج محل ملابس', 'نموذج عطر فاخر', 'نموذج كافيه', 'الصور تتحول لإعلان متكامل', 'أجمل لقطة: الفيديو نفسه نموذج', 'السعر بشكل بصري قوي', 'شاشة ختامية']

# pointer keys (t, x, y)
PK = [(0.5, 640, 880), (1.2, 470, 1000), (2.0, 660, 1385), (3.7, 790, 790), (4.4, 850, 1010), (6.0, 700, 800), (6.8, 670, 1360), (9.0, 600, 880), (9.9, 770, 1310),
      (12.0, 640, 900), (12.9, 672, 1402), (15.0, 520, 1030), (16.6, 540, 1000), (19.0, 540, 1100), (20.6, 640, 950), (22.5, 540, 1100), (23.4, 540, 1190), (26.1, 790, 830), (26.9, 770, 830)]


def pointer(fr, t):
    # position
    pos = (PK[0][1], PK[0][2] + 120)
    if t < PK[0][0]:
        u = eo(t / PK[0][0]); pos = (PK[0][1] + 300 * (1 - u), PK[0][2] + 300 * (1 - u))
    else:
        pos = None
        for i, (tk, x, y) in enumerate(PK):
            if t <= tk:
                tp, xp, yp = PK[i - 1][0], PK[i - 1][1], PK[i - 1][2]
                ms = max(tp + .15, tk - .32)
                if t < ms:
                    pos = (xp + 14 * math.sin(t * 3), yp + 14 * math.cos(t * 3))
                else:
                    u = eo((t - ms) / (tk - ms))
                    nx = -(y - yp); ny = (x - xp); nl = math.hypot(nx, ny) or 1
                    arc = 50 * math.sin(math.pi * u)
                    pos = (xp + (x - xp) * u + nx / nl * arc, yp + (y - yp) * u + ny / nl * arc)
                break
        if pos is None:
            pos = (PK[-1][1] + 10 * math.sin(t * 3), PK[-1][2] + 10 * math.cos(t * 3))
    # ripples
    for tk, x, y in PK:
        d = t - tk
        if 0 <= d < .5:
            u = d / .5
            paste(fr, ring(260, PRI, 6), x, y, .2 + .8 * eo(u), (1 - u) * .85)
    paste(fr, circ(60, INK), pos[0] + 3, pos[1] + 7, 1, .18)
    paste(fr, circ(56, WH), pos[0], pos[1])
    paste(fr, circ(38, PRI), pos[0], pos[1])


def bgdraw(fr, t):
    d = ImageDraw.Draw(fr)
    d.rectangle((0, 0, W, H), fill=BG)
    for (x, y, r, c, ph) in ((900, 250, 330, tint(SEC, .12), 0), (120, 1650, 380, tint(PRI, .10), 1.5), (950, 1500, 220, tint(ACC, .09), 3)):
        d.ellipse((x + 40 * math.sin(t * .5 + ph) - r, y + 30 * math.cos(t * .4 + ph) - r, x + 40 * math.sin(t * .5 + ph) + r, y + 30 * math.cos(t * .4 + ph) + r), fill=c)
    # flat glass panels
    for (x, y, w, h, rot, ph) in ((300, 760, 700, 960, -8, 0), (760, 1150, 520, 700, 10, 2)):
        pn = rr(w, h, 80, (255, 253, 247), (255, 255, 255), 3)
        pn.putalpha(pn.getchannel('A').point(lambda v: int(v * .38)))
        paste(fr, pn, x + 25 * math.sin(t * .35 + ph), y + 20 * math.cos(t * .3 + ph), 1, 1, rot)


def frame(t):
    fr = Image.new('RGB', (W, H), BG)
    bgdraw(fr, t)
    for i, s in enumerate(SCENES):
        a, b = STARTS[i], STARTS[i + 1]
        if not (a <= t < b + .5): continue
        tl = t - a
        ox = oy = 0
        if i > 0:
            e = 1 - eo(tl / .55)
            ox += DIRS[i][0] * e; oy += DIRS[i][1] * e
        if i < 8 and t >= b:
            x = ei((t - b) / .5)
            ox -= DIRS[i + 1][0] * x; oy -= DIRS[i + 1][1] * x
        s(fr, tl, ox, oy)
    pointer(fr, t)
    if FINAL: return fr
    k = min(8, max(i for i in range(9) if STARTS[i] <= t))
    paste(fr, txt('ستوري بورد متحرك | معاينة غير نهائية', 34, INK, False), 540, 105)
    paste(fr, txt(f'مشهد {k + 1}', 34, INK), 600, 160)
    paste(fr, txt(f'{int(t) // 60:02d}:{int(t) % 60:02d}', 30, (90, 98, 120), False), 470, 161)
    return fr


def cam(img, t):
    s = 1.0 + .018 * math.sin(t * .6)
    M = cv2.getRotationMatrix2D((img.shape[1] / 2 + 6 * math.sin(t * .5), img.shape[0] / 2), 0, s)
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(f'{OUT}/still_{ts}.png')
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', ('1080x1920' if FINAL else '720x1280'), '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', ('17' if FINAL else '20'), '-pix_fmt', 'yuv420p', f'{OUT}/' + ('fpart_' if FINAL else 'part_') + sys.argv[4] + '.mp4'], stdin=subprocess.PIPE)
        for n in range(a, b):
            t = n / FPS
            im = cv2.cvtColor(np.array(frame(t)), cv2.COLOR_RGB2BGR)
            if not FINAL: im = cv2.resize(im, (720, 1280), interpolation=cv2.INTER_AREA)
            p.stdin.write(cam(im, t).tobytes())
        p.stdin.close(); p.wait()
