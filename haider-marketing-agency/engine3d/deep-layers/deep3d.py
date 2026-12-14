"""Deep-layers ad (v2): real 3D planes (perspective, depth of field, shadows) for Haider's motion-ad offer.
Flat cream background, no shapes behind. Cards and their layers live in 3D; camera dollies, orbits, whips."""
import math, sys, os, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animatic as A
from animatic import BG, INK, PRI, SEC, ACC, WH, txt, twidth, cl, eo, bk

W, H, FPS, DUR = 1080, 1920, 30, 29.0
OUT = os.path.join(os.environ.get('WORK', os.getcwd()), 'out5'); os.makedirs(OUT, exist_ok=True)
K = 1.5          # texture supersample (texture px per world unit)
FOC = 1800.0     # focal length in px
GREY = (128, 134, 150)


def ss(t, a, b):
    if b <= a: return 1.0
    p = cl((t - a) / (b - a)); return p * p * (3 - 2 * p)


def eio(p):
    p = cl(p); return 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2


def spring(p, k=6.0):
    p = cl(p)
    return 1 - math.exp(-k * p) * math.cos(1.7 * math.pi * p) if p < 1 else 1.0


# ---------------- textures ----------------
class Tex:
    def __init__(self, im):
        a = np.array(im.convert('RGBA'), dtype=np.uint8)
        a = cv2.copyMakeBorder(a, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        al = a[..., 3:4].astype(np.uint16)
        a[..., :3] = (a[..., :3].astype(np.uint16) * al // 255).astype(np.uint8)   # premultiplied
        self.lv = [a]
        while self.lv[-1].shape[1] > 200 and len(self.lv) < 4:
            p = self.lv[-1]; self.lv.append(cv2.resize(p, (p.shape[1] // 2, p.shape[0] // 2), interpolation=cv2.INTER_AREA))
        self.w = a.shape[1] / K; self.h = a.shape[0] / K   # world size


def S(size): return int(round(size * K))


def rrk(w, h, r, fill, outline=None, ow=0):
    return A.S2(S(w), S(h), lambda d, k: d.rounded_rectangle((0, 0, S(w) * k - 1, S(h) * k - 1), S(r) * k, fill=fill + (255,),
                                                          outline=(outline + (255,) if outline else None), width=S(ow) * k))


def tk(s, size, col, b=True): return txt(s, S(size), col, b)
def pillk(w, h, fill, text, col, size):
    im = rrk(w, h, h // 2, fill); t = tk(text, size, col)
    im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2 - 2)); return im
def photok(name, w, h, r, fx=.5, fy=.5, zoom=1.0): return A.photo(name, S(w), S(h), S(r), fx, fy, zoom)
def stark(sz, col): return A.star(S(sz), col)
def circk(d, col): return A.circ(S(d), col)


def tag(): return pillk(130, 48, BG, 'نموذج', INK, 28)


# an ad = list of layers: dict(key, im, dx, dy, z (exploded depth), tin (reveal time inside card))
def ad_layers(kind):
    L = []
    if kind == 'mo':      # clothes (hero)
        L.append(dict(key='base', im=rrk(640, 860, 56, WH, INK, 4), dx=0, dy=0, z=0))
        L.append(dict(key='photo', im=photok('p8386643.jpg', 540, 430, 40, .38, .5), dx=0, dy=-165, z=-150))
        L.append(dict(key='title', im=tk('مودا', 110, INK), dx=0, dy=120, z=-300))
        L.append(dict(key='sub', im=tk('تشكيلة جديدة', 40, INK, False), dx=0, dy=212, z=-360))
        L.append(dict(key='btn', im=pillk(300, 84, SEC, 'تسوق الآن', INK, 40), dx=0, dy=330, z=-430))
        L.append(dict(key='star', im=stark(70, SEC), dx=210, dy=-330, z=-520))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    elif kind == 'perf':
        L.append(dict(key='base', im=rrk(640, 860, 56, INK), dx=0, dy=0, z=0))
        L.append(dict(key='photo', im=photok('p8450248.jpg', 540, 430, 40, .6, .5, 1.15), dx=0, dy=-140, z=-150))
        L.append(dict(key='title', im=tk('عطر الليل', 88, BG), dx=0, dy=205, z=-300))
        L.append(dict(key='sub', im=tk('مجموعة فاخرة', 38, SEC, False), dx=0, dy=300, z=-360))
        L.append(dict(key='star', im=stark(54, BG), dx=-215, dy=-330, z=-480))
        L.append(dict(key='star2', im=stark(40, SEC), dx=225, dy=-330, z=-420))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    elif kind == 'cafe':
        L.append(dict(key='base', im=rrk(640, 860, 56, SEC), dx=0, dy=0, z=0))
        L.append(dict(key='photo', im=photok('p2101150.jpg', 540, 430, 40, .3, .45), dx=0, dy=-140, z=-150))
        L.append(dict(key='title', im=tk('كافيه', 104, INK), dx=0, dy=190, z=-300))
        L.append(dict(key='sub', im=tk('قهوتك جاهزة', 40, INK, False), dx=0, dy=282, z=-360))
        L.append(dict(key='btn', im=pillk(240, 80, INK, 'اطلب', BG, 40), dx=0, dy=368, z=-430))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    elif kind == 'offer':
        L.append(dict(key='base', im=rrk(640, 860, 56, INK), dx=0, dy=0, z=0))
        L.append(dict(key='c1', im=circk(360, SEC), dx=90, dy=-150, z=-160))
        L.append(dict(key='c2', im=circk(250, PRI), dx=-120, dy=-20, z=-260))
        L.append(dict(key='title', im=tk('عرض اليوم', 84, BG), dx=0, dy=200, z=-330))
        L.append(dict(key='btn', im=pillk(300, 84, BG, 'اطلب الآن', INK, 40), dx=0, dy=340, z=-420))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    elif kind == 'latte':
        L.append(dict(key='base', im=rrk(640, 860, 56, WH, INK, 4), dx=0, dy=0, z=0))
        L.append(dict(key='photo', im=photok('p35285617.jpg', 540, 470, 40, .47, .66), dx=0, dy=-140, z=-150))
        L.append(dict(key='title', im=tk('لاتيه', 104, INK), dx=0, dy=200, z=-300))
        L.append(dict(key='btn', im=pillk(260, 80, ACC, 'جربه اليوم', WH, 38), dx=0, dy=330, z=-420))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    elif kind == 'rack':
        L.append(dict(key='base', im=rrk(640, 860, 56, PRI), dx=0, dy=0, z=0))
        L.append(dict(key='photo', im=photok('p3858268.jpg', 540, 470, 40, .45, .5), dx=0, dy=-140, z=-150))
        L.append(dict(key='title', im=tk('تخفيضات', 96, WH), dx=0, dy=200, z=-300))
        L.append(dict(key='btn', im=pillk(260, 80, WH, 'شوف المزيد', PRI, 38), dx=0, dy=330, z=-420))
        L.append(dict(key='tag', im=tag(), dx=-200, dy=-388, z=-470))
    for l in L: l['tex'] = Tex(l['im'])
    return L


def flatten(L):
    cv = Image.new('RGBA', (S(700), S(920)), (0, 0, 0, 0))
    for l in L:
        im = l['im']; cv.alpha_composite(im, (int(cv.width / 2 + S(l['dx']) - im.width / 2), int(cv.height / 2 + S(l['dy']) - im.height / 2)))
    return Tex(cv)


def plain_post(name, fx, fy, label, zoom=1.0):
    cv = Image.new('RGBA', (S(640), S(860)), (0, 0, 0, 0))
    cv.alpha_composite(rrk(640, 860, 56, WH), (0, 0))
    p = photok(name, 560, 600, 36, fx, fy, zoom); cv.alpha_composite(p, (S(40), S(40)))
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle((S(380), S(690), S(600), S(712)), S(11), fill=(214, 214, 222, 255))
    d.rounded_rectangle((S(250), S(740), S(600), S(762)), S(11), fill=(226, 226, 232, 255))
    t = tk(label, 34, GREY, False); cv.alpha_composite(t, (S(605) - t.width, S(780)))
    return Tex(cv)


print('building textures…', file=sys.stderr)
HERO = ad_layers('mo')
HERO_PLAIN_TXT = Tex(tk('متوفر الآن', 34, GREY, False))
PERF = ad_layers('perf')
CAFE = ad_layers('cafe')
FLAT = [flatten(ad_layers(k)) for k in ('offer', 'latte', 'rack')] + [flatten(HERO), flatten(PERF), flatten(CAFE)]
POSTS = [plain_post('p8450248.jpg', .6, .5, 'عطر جديد', 1.1), plain_post('p2101150.jpg', .3, .45, 'قهوة اليوم'),
         plain_post('p3858268.jpg', .45, .5, 'وصلنا جديد'), plain_post('p35285617.jpg', .47, .6, 'منيو اليوم'),
         plain_post('p8386643.jpg', .5, .5, 'تشكيلة'), plain_post('p8450248.jpg', .4, .5, 'خصومات', 1.4)]


def price_tex():
    cv = rrk(600, 440, 70, PRI)
    d = ImageDraw.Draw(cv); d.ellipse((S(60), S(60), S(110), S(110)), fill=BG + (255,))
    t = tk('15', 250, WH); cv.alpha_composite(t, ((cv.width - t.width) // 2 + S(20), S(185) - t.height // 2))
    t = tk('ألف دينار', 72, WH); cv.alpha_composite(t, ((cv.width - t.width) // 2, S(352) - t.height // 2))
    return Tex(cv)
PRICE = price_tex()
STARS = [Tex(stark(100, SEC)), Tex(stark(80, ACC)), Tex(stark(70, PRI))]


def comment_tex():
    cv = Image.new('RGBA', (S(800), S(240)), (0, 0, 0, 0))
    cv.alpha_composite(rrk(780, 220, 60, WH), (S(10), S(10)))
    cv.alpha_composite(circk(110, ACC), (S(640), S(65)))
    d = ImageDraw.Draw(cv); d.rounded_rectangle((S(420), S(70), S(610), S(92)), S(11), fill=(205, 205, 212, 255))
    t = tk('موشن', 76, INK); cv.alpha_composite(t, (S(612) - t.width, S(100)))
    def heart(dr, k):
        s = S(1) * k
        dr.polygon([(30 * s, 55 * s), (5 * s, 28 * s), (5 * s, 14 * s), (17 * s, 4 * s), (30 * s, 14 * s), (43 * s, 4 * s), (55 * s, 14 * s), (55 * s, 28 * s)], fill=SEC + (255,))
    cv.alpha_composite(A.S2(S(60), S(60), heart), (S(80), S(90)))
    return Tex(cv)
COMMENT = comment_tex()
DM1 = Tex(pillk(500, 120, WH, 'موشن', INK, 56))
DM2 = Tex(pillk(620, 140, PRI, 'هلا، هذي التفاصيل', WH, 52))


# ---------------- math ----------------
def rot(yaw=0, pitch=0, roll=0):
    y, p, r = math.radians(yaw), math.radians(pitch), math.radians(roll)
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


class Cam:
    def __init__(self, pos, tgt, roll=0.0):
        self.pos = np.array(pos, float); fwd = np.array(tgt, float) - self.pos; fwd /= np.linalg.norm(fwd)
        right = np.cross(np.array([0, 1.0, 0]), fwd); right /= np.linalg.norm(right)
        down = np.cross(fwd, right)
        c, s = math.cos(roll), math.sin(roll)
        self.r = right * c + down * s; self.d = -right * s + down * c; self.f = fwd

    def to_cam(self, P):
        d = np.asarray(P, float) - self.pos
        return np.stack([d @ self.r, d @ self.d, d @ self.f], -1)

    def proj(self, P):
        c = self.to_cam(P)
        return W / 2 + FOC * c[..., 0] / c[..., 2], H / 2 + FOC * c[..., 1] / c[..., 2], c[..., 2]


# ---------------- camera path (Hermite with Catmull-Rom tangents) ----------------
def hermite(keys, t):
    ts = [k[0] for k in keys]
    if t <= ts[0]: return np.array(keys[0][1], float)
    if t >= ts[-1]: return np.array(keys[-1][1], float)
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    P = [np.array(k[1], float) for k in keys]
    def tan(j):
        if j == 0 or j == len(keys) - 1: return np.zeros_like(P[0])
        a_ = np.linalg.norm(P[j] - P[j - 1]); b_ = np.linalg.norm(P[j + 1] - P[j])
        k_ = min(a_, b_) / max(a_, b_, 1e-6)
        return (P[j + 1] - P[j - 1]) / (ts[j + 1] - ts[j - 1]) * k_
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
    return h00 * P[i] + h10 * h * tan(i) + h01 * P[i + 1] + h11 * h * tan(i + 1)


def orbit(center, dist, yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    c = np.array(center, float)
    return c + dist * np.array([math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])


# world anchors
P_PERF = np.array([2300.0, -120, 900]); R_PERF = (-20, 4, 2)
P_CAFE = np.array([4300.0, 420, 300]); R_CAFE = (18, -6, -3)
CLOUD_C = np.array([2200.0, 150, 2300])

CAMK = [  # (t, pos, target, roll)
    (0.0, (-520, -330, -1900), (0, -60, 0), -.06),
    (1.4, (-380, -260, -1820), (0, -70, 0), -.04),
    (2.6, (-150, -150, -1720), (0, -80, -60), -.02),
    (3.6, (0, -90, -1620), (0, -80, 0), 0),
    (4.6, (40, -80, -1600), (0, -80, 0), 0),
    (5.6, tuple(orbit((0, -80, -220), 1780, 24, -10)), (0, -80, -220), .02),
    (6.6, tuple(orbit((0, -80, -220), 1760, 46, -15)), (0, -80, -220), .03),
    (7.6, tuple(orbit((0, -80, -220), 1780, 36, -9)), (0, -80, -220), .02),
    (8.5, tuple(orbit((0, -80, -60), 1700, 10, -4)), (0, -80, -60), 0),
    (9.6, (0, -80, -1560), (0, -80, 0), 0),
    (10.8, (30, -70, -1470), (0, -80, 0), 0),
    (11.7, tuple(P_PERF + rot(*R_PERF) @ np.array([0, -80, -1620])), tuple(P_PERF + np.array([0, -80, 0])), -.04),
    (12.9, tuple(P_PERF + rot(*R_PERF) @ np.array([20, -80, -1520])), tuple(P_PERF + np.array([0, -80, 0])), 0),
    (13.7, tuple(P_CAFE + rot(*R_CAFE) @ np.array([0, -80, -1620])), tuple(P_CAFE + np.array([0, -80, 0])), .04),
    (14.9, tuple(P_CAFE + rot(*R_CAFE) @ np.array([-20, -80, -1520])), tuple(P_CAFE + np.array([0, -80, 0])), 0),
    (16.2, (2600, -900, -3900), (2200, -260, 1500), -.03),
    (18.0, (2350, -760, -3600), (2200, -250, 1500), 0),
    (19.3, (2250, -700, -3500), (2200, -250, 1500), 0),
    (20.6, (2200, -720, -3550), (2200, -260, 1500), 0),
    (22.0, (1900, -1100, -4600), (2200, -330, 1700), .02),
    (23.4, (1750, -1200, -4900), (2200, -340, 1700), .03),
    (25.5, (1900, -1050, -4600), (2200, -340, 1700), 0),
    (29.0, (2050, -980, -4400), (2200, -340, 1700), 0),
]


def camera(t):
    pos = hermite([(k[0], k[1]) for k in CAMK], t)
    tgt = hermite([(k[0], k[2]) for k in CAMK], t)
    roll = float(hermite([(k[0], (k[3],)) for k in CAMK], t)[0])
    # bank with lateral speed
    p2 = hermite([(k[0], k[1]) for k in CAMK], min(DUR, t + .05)); v = (p2 - pos) / .05
    c0 = Cam(pos, tgt)
    lat = float(v @ c0.r)
    roll += max(-.07, min(.07, -lat * .000025))
    return Cam(pos, tgt, roll), pos, tgt


# ---------------- plane renderer ----------------
def draw_plane(fr, cam, tex, pos, R, alpha=1.0, focus=1800.0, dof=0.0055, shadow=.22, cs=False, scale=1.0, extra_blur=0.0, light=True, mblur=0):
    if alpha <= .01 or scale <= .005: return None
    hw, hh = tex.w / 2 * scale, tex.h / 2 * scale
    loc = np.array([[-hw, -hh, 0], [hw, -hh, 0], [hw, hh, 0], [-hw, hh, 0]])
    Pw = loc @ R.T + np.asarray(pos, float)
    C = Pw if cs else cam.to_cam(Pw)
    if (C[:, 2] < 60).any(): return None
    xs = W / 2 + FOC * C[:, 0] / C[:, 2]; ys = H / 2 + FOC * C[:, 1] / C[:, 2]
    zc = float(C[:, 2].mean())
    sig = min(26.0, abs(zc - focus) * dof) + extra_blur
    sw = math.hypot(xs[1] - xs[0], ys[1] - ys[0])
    m = int(3 * sig + 40 * FOC / zc * .9 + 6)
    x0, y0 = int(max(0, math.floor(xs.min()) - m)), int(max(0, math.floor(ys.min()) - m))
    x1, y1 = int(min(W, math.ceil(xs.max()) + m)), int(min(H, math.ceil(ys.max()) + m))
    if x1 - x0 < 2 or y1 - y0 < 2: return None
    if (x1 - x0) * (y1 - y0) > W * H * 3: return None
    lvl = 0
    while lvl + 1 < len(tex.lv) and tex.lv[lvl + 1].shape[1] >= sw * 1.05: lvl += 1
    T = tex.lv[lvl]; th, tw = T.shape[:2]
    src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
    dst = np.float32(np.stack([xs - x0, ys - y0], 1))
    M = cv2.getPerspectiveTransform(src, dst)
    bw, bh = x1 - x0, y1 - y0
    patch = cv2.warpPerspective(T, M, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if sig > .6:
        if sig > 7:
            f = 4
            small = cv2.resize(patch, (max(1, bw // f), max(1, bh // f)), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), sig / f)
            patch = cv2.resize(small, (bw, bh), interpolation=cv2.INTER_LINEAR)
        else:
            patch = cv2.GaussianBlur(patch, (0, 0), sig)
    if mblur >= 3:
        L = int(mblur) | 1; ker = np.zeros((L, L), np.float32); ker[:, L // 2] = 1.0 / L
        patch = cv2.filter2D(patch, -1, ker)
    reg = fr[y0:y1, x0:x1].astype(np.float32)
    a = patch[..., 3:4].astype(np.float32) * (alpha / 255.0)
    sc = FOC / zc
    if shadow > 0:
        sh = cv2.GaussianBlur(patch[..., 3], (0, 0), max(2, 14 * sc + sig))
        oy = int(24 * sc)
        sh = np.roll(sh, oy, axis=0); sh[:oy] = 0
        sa = sh.astype(np.float32)[..., None] * (shadow * alpha / 255.0)
        reg = reg * (1 - sa) + np.array(INK, np.float32) * sa
    rgb = patch[..., :3].astype(np.float32) * alpha
    if light and not cs:
        n = R @ np.array([0, 0, -1.0]); vd = cam.pos - np.asarray(pos, float); vd /= np.linalg.norm(vd)
        rgb *= .88 + .12 * max(0.0, float(n @ vd))
    reg = reg * (1 - a) + rgb
    fr[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
    return (xs.mean(), ys.mean(), zc)


# ---------------- scene content ----------------
def feed_scroll(t):
    S_ = 3 * 1000.0
    p = cl(t / 2.6)
    return S_ * (1 - (1 - p) ** 2.4)


FEED_R = (-24, 14, -5)


def feed_pose(i, t, col=0):
    s = feed_scroll(min(t, 2.6))
    if col == 0:
        G = np.array([0.0, 0, 0]); R = rot(*FEED_R); y = (i - 3) * 1000 + 3000 - s
        loc = np.array([0, y, 0])
    else:
        G = np.array([-1500.0, -200, 1700]) if col == 1 else np.array([1600.0, 300, 2700])
        R = rot(-20, 12, -4); y = (i - 3) * 1000 + (3000 - s) * (.7 if col == 1 else .5)
        loc = np.array([0, y, 0])
    return G + R @ loc, R


def lerp(a, b, p): return a + (b - a) * p


def hero_pose(t):
    """hero card base pose"""
    p0, R0 = feed_pose(3, 2.6)
    yaw0, pit0, rol0 = FEED_R
    if t < 2.6:
        return feed_pose(3, t)
    p = spring((t - 2.6) / .95, 5.5)
    pos = lerp(p0, np.array([0.0, 0, 0]), p)
    yaw, pit, rol = yaw0 * (1 - p), pit0 * (1 - p), rol0 * (1 - p)
    if t > 8.4:   # alive sway
        w = ss(t, 8.4, 9.4)
        yaw += w * 5 * math.sin((t - 8.4) * 1.3); pit += w * 2.5 * math.sin((t - 8.4) * 1.0 + 1)
    return pos, rot(yaw, pit, rol)


IN_T = {'title': 5.55, 'sub': 5.95, 'btn': 6.35, 'star': 6.75, 'tag': 7.15}
FROM = {'title': (-950, 260, -900), 'sub': (900, 420, -800), 'btn': (-800, 700, -700), 'star': (850, -700, -900), 'tag': (-900, -800, -800)}


def explode_amt(t):
    return 1.45 * ss(t, 4.85, 5.6) * (1 - ss(t, 8.15, 8.95))


def hero_layers(t):
    """yield (tex, world_pos, R, alpha, scale)"""
    bp, R = hero_pose(t)
    ex = explode_amt(t)
    out = []
    plain = 1 - ss(t, 5.0, 5.9)   # photo goes from plain-post spot to ad spot
    for l in HERO:
        k = l['key']
        z = l['z'] * ex + (l['z'] * .06 if t > 8.0 else 0) * ss(t, 8.4, 9.2)
        dx, dy = l['dx'], l['dy']; a = 1.0; sc = 1.0; extra_rot = (0, 0, 0)
        off = np.zeros(3)
        if k == 'photo':
            dy = lerp(-165, -70, plain); sc = lerp(1.0, 1.18, plain)
            if t > 8.4: off[1] = 6 * math.sin(t * 2.1)
        if k in IN_T:
            ti = IN_T[k]
            if t < ti - .55: continue
            p = cl((t - (ti - .55)) / .55)
            q = eio(p)
            off = np.array(FROM[k]) * (1 - q)
            extra_rot = (40 * (1 - q), -25 * (1 - q), (60 if k == 'star' else 18) * (1 - q))
            a = min(1, p * 3); sc = .7 + .3 * bk(p)
            if t > 8.4:
                if k == 'star': extra_rot = (0, 0, (t - 8.4) * 60)
                if k == 'btn': sc = 1 + .045 * max(0, math.sin((t - 8.4) * 4.2)) ** 3
                if k == 'title': off = off + np.array([0, -5 * math.sin(t * 2.4), 0])
        lp = np.array([dx, dy, z]) + off
        Rl = R @ rot(*extra_rot)
        out.append((l['tex'], bp + R @ lp, Rl, a, sc))
    # plain post caption (fades out while exploding)
    pa = 1 - ss(t, 4.9, 5.4)
    if pa > .01:
        lp = np.array([150, 300, -200 * ex]) + np.array([500, 0, -300]) * ss(t, 4.9, 5.4)
        out.append((HERO_PLAIN_TXT, bp + R @ lp, R, pa, 1.0))
    return out


def card_layers(L, base, Rb, t, t0, depth=.12):
    """an ad card whose layers pop in from t0, with slight 3D thickness"""
    out = []
    Rr = rot(*Rb)
    tl = t - t0
    for j, l in enumerate(L):
        d = .05 + j * .09
        p = cl((tl - d) / .45)
        if p <= 0: continue
        z = l['z'] * depth * (1 + .6 * (1 - eo(p)))
        lp = np.array([l['dx'], l['dy'] + 8 * math.sin(t * 2 + j), z])
        out.append((l['tex'], base + Rr @ lp, Rr, min(1, p * 3), .6 + .4 * bk(p) if j else .85 + .15 * bk(p)))
    return out


rng = np.random.default_rng(11)
CLOUD = []
for i in range(18):
    ang = i * 2.4; rad = 900 + 1300 * ((i * 37) % 11) / 10
    x = CLOUD_C[0] + math.cos(ang) * rad * 1.15
    y = CLOUD_C[1] + ((i * 53) % 13 - 6) * 230
    z = CLOUD_C[2] + math.sin(ang) * rad * .9 + 600
    CLOUD.append(dict(pos=np.array([x, y, z]), r=(rng.uniform(-35, 35), rng.uniform(-18, 18), rng.uniform(-12, 12)),
                      tex=FLAT[i % len(FLAT)], ph=rng.uniform(0, 6.28), d=.02 + .045 * (i % 9)))


# ---------------- captions (camera space, readable, with depth tilt) ----------------
CAPS = [  # (t_in, t_out, lines [(words)], highlight set {(line,word)}, size)
    (-.3, 2.45, [['صورك', 'تعبر…'], ['وما', 'أحد', 'يوقف؟']], {(1, 2)}, 104),
    (2.6, 4.7, [['عوف', 'التفكير،'], ['خلّيها', 'عليّ.']], {(1, 1)}, 104),
    (4.85, 8.3, [['أفكّكها', 'طبقات…'], ['وأبنيها', 'من', 'جديد.']], {(0, 1), (1, 0)}, 100),
    (8.45, 11.1, [['وتطلع', 'إعلان'], ['موشن', 'يتحرك.']], {(1, 0)}, 104),
    (11.3, 13.2, [['عطور؟']], {(0, 0)}, 128),
    (13.3, 15.2, [['كافيه؟']], {(0, 0)}, 128),
    (15.4, 18.2, [['كل', 'مشروع…'], ['إله', 'إعلانه.']], {(1, 1)}, 104),
    (18.3, 20.6, [['بـ15', 'ألف', 'دينار', 'بس']], {(0, 0)}, 96),
    (20.75, 23.3, [['وهذا', 'الفيديو', 'نفسه…'], ['نموذج', 'من', 'شغلي.']], {(1, 0)}, 96),
    (23.45, 26.0, [['علّق', '«موشن»']], {(0, 1)}, 120),
    (26.1, 29.5, [['وأدزلك', 'التفاصيل'], ['بالخاص.']], {(1, 0)}, 104),
]
CAP_Y = 410   # screen centre of caption block


def caption_words():
    """word start times for sfx"""
    out = []
    for ci, (ti, to, lines, hi, sz) in enumerate(CAPS):
        n = 0
        for li, line in enumerate(lines):
            for wi, w in enumerate(line):
                out.append(max(0, ti + .1 + n * .14)); n += 1
    return out


def draw_captions(fr, t, cam_lat):
    for ci, (ti, to, lines, hi, sz) in enumerate(CAPS):
        if t < ti or t > to + .35: continue
        aout = 1 - ss(t, to, to + .3)
        gap = sz * 1.32
        y0 = CAP_Y - (len(lines) - 1) * gap / 2 - 30 * ss(t, to, to + .3)
        n = 0
        for li, line in enumerate(lines):
            sp = sz * .3
            ws = [twidth(w, sz) for w in line]
            tot = sum(ws) + sp * (len(line) - 1)
            xr = W / 2 + tot / 2
            for wi, w in enumerate(line):
                p = cl((t - (ti + .1 + n * .14)) / .34) if ti > 0 else 1.0
                n += 1
                col = (PRI if ci % 2 == 0 else SEC) if (li, wi) in hi else INK
                if p > 0:
                    sp_im = txt(w, int(sz * 1.5), col)
                    x = xr - ws[wi] / 2; y = y0 + li * gap + 34 * (1 - eo(p))
                    sc = (.82 + .18 * bk(p)) / 1.5
                    # tilt each word a little with camera motion (3D feel), keep readable
                    _word(fr, sp_im, x, y, sc, min(1, p * 2.6) * aout, cam_lat)
                xr -= ws[wi] + sp


_wcache = {}
def _word(fr, im, x, y, sc, a, lat):
    key = id(im)
    if key not in _wcache:
        a_ = np.array(im)[..., 3]; pad = 40
        a_ = cv2.copyMakeBorder(a_, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
        a_ = cv2.GaussianBlur(cv2.dilate(a_, np.ones((19, 19), np.uint8)), (0, 0), 13)
        a_ = np.clip(a_.astype(np.float32) * 1.6, 0, 255).astype(np.uint8)
        hal = np.zeros(a_.shape + (4,), np.uint8); hal[..., :3] = BG; hal[..., 3] = a_
        _wcache[key] = (Tex(im), Tex(Image.fromarray(hal, 'RGBA')))
    tx, hx = _wcache[key]
    z = 1000.0
    pos = np.array([(x - W / 2) * z / FOC, (y - H / 2) * z / FOC, z])
    R = rot(max(-14, min(14, lat * 9)), 0, 0)
    draw_plane(fr, None, hx, pos + np.array([0, 0, .5]), R, alpha=a * .92, cs=True, scale=sc * K * z / FOC, shadow=0, dof=0, focus=z)
    draw_plane(fr, None, tx, pos, R, alpha=a, cs=True, scale=sc * K * z / FOC, shadow=0, dof=0, focus=z)


# ---------------- guide dot ----------------
def hit_targets():
    """(time, fn(t)->world point or ('s',x,y))"""
    H_ = []
    def hero_pt(dx, dy, key=None):
        def f(t):
            bp, R = hero_pose(t)
            z = 0
            if key:
                l = [l for l in HERO if l['key'] == key][0]; z = l['z'] * explode_amt(t)
            return bp + R @ np.array([dx, dy, z])
        return f
    H_.append((1.5, hero_pt(200, -300)))
    H_.append((2.75, hero_pt(-150, 200)))
    for k, (dx, dy) in (('title', (0, 120)), ('sub', (80, 212)), ('btn', (-60, 330)), ('star', (210, -330)), ('tag', (-200, -388))):
        H_.append((IN_T[k] + .02, hero_pt(dx, dy, k)))
    H_.append((9.0, hero_pt(-60, 330, 'btn')))
    H_.append((11.75, lambda t: P_PERF + rot(*R_PERF) @ np.array([0, -140, -40])))
    H_.append((13.75, lambda t: P_CAFE + rot(*R_CAFE) @ np.array([0, 190, -40])))
    H_.append((18.65, lambda t: price_pose(t)[0]))
    H_.append((23.75, lambda t: comment_pose(t)[0] + np.array([-120, 0, -10])))
    H_.append((26.6, lambda t: dm_pose(t)[1] + np.array([0, 0, -10])))
    return H_


def face(cam): return np.stack([cam.r, cam.d, cam.f], 1)


def anchor(tref, dist, sx, sy):
    c = camera(tref)[0]
    return c.pos + c.f * dist + c.r * (sx - W / 2) * dist / FOC + c.d * (sy - H / 2) * dist / FOC, face(c)


A_PRICE, F_PRICE = None, None
def _anchors():
    global A_PRICE, F_PRICE, A_COM, F_COM, A_DM1, A_DM2
    A_PRICE, F_PRICE = anchor(19.4, 1750, 540, 1060)
    A_COM, F_COM = anchor(25.0, 1750, 540, 960)
    A_DM1, _ = anchor(27.0, 1750, 600, 1020)
    A_DM2, _ = anchor(27.0, 1750, 470, 1230)


def price_pose(t):
    p = cl((t - 18.25) / .8)
    q = spring(p, 5)
    base = A_PRICE
    pos = lerp(base + F_PRICE @ np.array([500, -300, 3800]), base, q)
    out = ss(t, 20.5, 21.2)
    pos = pos + F_PRICE @ np.array([0, -900, 2500]) * eio(out)
    R = F_PRICE @ rot(-30 * (1 - q) + 8 * math.sin(t * 1.3), 10 * (1 - q), 18 * (1 - q) + 3 * math.sin(t * 1.1))
    return pos, R, min(1, p * 4) * (1 - out)


def comment_pose(t):
    p = cl((t - 23.45) / .7); q = spring(p, 5)
    pos = lerp(A_COM + F_COM @ np.array([0, 700, 2500]), A_COM, q)
    up = eio(cl((t - 26.0) / .7))
    pos = pos + F_COM @ np.array([0, -120, 90]) * up
    R = F_COM @ rot(-6 * math.sin(t * 1.2) + 30 * (1 - q), 6 * (1 - q), 2 * math.sin(t))
    return pos, R, min(1, p * 4)


def dm_pose(t):
    p1 = cl((t - 26.2) / .55); p2 = cl((t - 26.75) / .55)
    a = A_DM1 + F_COM @ np.array([500, 0, 900]) * (1 - spring(p1, 5))
    b = A_DM2 + F_COM @ np.array([-500, 0, 900]) * (1 - spring(p2, 5))
    return a, b, min(1, p1 * 4), min(1, p2 * 4)


HITS = None
def dot_pos(t, cam):
    global HITS
    if HITS is None: HITS = hit_targets()
    def scr(fn, tt):
        x, y, z = cam.proj(fn(tt)); return float(x), float(y)
    if t <= HITS[0][0] - .32:
        return 760 + 40 * math.sin(t * 3), 1300 + 40 * math.cos(t * 2.3)
    for i in range(len(HITS)):
        tk_, fn = HITS[i]
        if t <= tk_:
            if i == 0:
                tp = tk_ - .32; xa, ya = 760 + 40 * math.sin(tp * 3), 1300 + 40 * math.cos(tp * 2.3)
            else:
                tp, fp = HITS[i - 1]
                xa, ya = scr(fp, t)
            ms = max(tp + .12, tk_ - .3)
            if t < ms:
                return xa + 22 * math.sin(t * 3.1), ya + 22 * math.cos(t * 2.6)
            u = eo((t - ms) / (tk_ - ms))
            xb, yb = scr(fn, t)
            nx, ny = -(yb - ya), (xb - xa); nl = math.hypot(nx, ny) or 1
            arc = min(170, nl * .2) * math.sin(math.pi * u)
            return xa + (xb - xa) * u + nx / nl * arc, ya + (yb - ya) * u + ny / nl * arc
    tk_, fn = HITS[-1]; x, y = scr(fn, t)
    return x + 22 * math.sin(t * 3.1), y + 22 * math.cos(t * 2.6)


DOT = Tex(A.circ(S(56), WH)); DOTI = Tex(A.circ(S(38), PRI)); RING = Tex(A.ring(S(260), PRI, S(6)))


def screen_sprite(fr, tex, x, y, sc=1.0, a=1.0, shadow=0.0):
    z = 1000.0
    draw_plane(fr, None, tex, np.array([(x - W / 2) * z / FOC, (y - H / 2) * z / FOC, z]), np.eye(3), alpha=a, cs=True, scale=sc * z / FOC, shadow=shadow, dof=0, focus=z)


# ---------------- frame ----------------
BGA = np.zeros((H, W, 3), np.uint8); BGA[:] = BG


def frame(t):
    if A_PRICE is None: _anchors()
    fr = BGA.copy().astype(np.float32).astype(np.uint8)
    cam, cpos, ctgt = camera(t)
    # focus distance: what we're looking at
    focus = float(np.linalg.norm(ctgt - cpos))
    if 18.2 < t < 20.8: focus = float(cam.to_cam(price_pose(t)[0])[2])
    if t > 23.3:
        f2 = float(cam.to_cam(comment_pose(t)[0])[2]); focus = lerp(focus, f2, ss(t, 23.3, 23.9))
    planes = []   # (zcam, kwargs)
    def add(tex, pos, R, a=1.0, sc=1.0, shadow=.22, dofk=.0055, mb=0, grp=None, sub=0):
        z = float(cam.to_cam(pos)[2])
        gz = z if grp is None else float(cam.to_cam(grp)[2])
        planes.append(((-gz, sub), z, dict(tex=tex, pos=pos, R=R, alpha=a, scale=sc, shadow=shadow, dof=dofk, mblur=mb)))

    # feed columns (0..5s)
    if t < 5.2:
        fade = 1 - ss(t, 3.2, 5.0)
        back = np.array([0, 0, 1800]) * eio(cl((t - 2.6) / 2.2))
        for col in (0, 1, 2):
            for i in range(-1, 8):
                if col == 0 and i == 3: continue
                pos, R = feed_pose(i, t, col)
                pos = pos + back * (1 if col == 0 else .4)
                mb = 70 * (1 - cl(t / 2.6)) ** 1.6 * (1 if col == 0 else .6)
                add(POSTS[(i + col * 2) % len(POSTS)], pos, R, fade, 1.0, .18, mb=mb)
    # hero card
    if True:
        hb = hero_pose(t)[0]
        for j, (tex, wp, R, a, sc) in enumerate(hero_layers(t)):
            add(tex, wp, R, a, sc, .2 if t < 8.4 else .16, mb=(70 * (1 - cl(t / 2.6)) ** 1.6 if t < 2.6 else 0), grp=hb, sub=j)
    # category cards (perfume + cafe) with layered depth
    if 10.6 < t:
        for L, P, Rb, t0 in ((PERF, P_PERF, R_PERF, 11.05), (CAFE, P_CAFE, R_CAFE, 13.05)):
            for j, (tex, wp, R, a, sc) in enumerate(card_layers(L, P, Rb, t, t0)):
                add(tex, wp, R, a, sc, .2, grp=P, sub=j)
    # cloud
    if t > 14.6:
        g = ss(t, 14.8, 16.0)
        spin = (t - 14.6) * 5
        for j, c in enumerate(CLOUD):
            p = cl((t - 14.8 - c['d'] * 4) / .6)
            if p <= 0: continue
            rel = c['pos'] - CLOUD_C
            Rg = rot(spin * .4, 0, 0)
            pos = CLOUD_C + Rg @ rel + np.array([0, 25 * math.sin(t * .9 + c['ph']), 0]) + np.array([0, 500, 900]) * (1 - eo(p))
            yaw, pit, rl = c['r']
            R = rot(yaw + spin + 6 * math.sin(t * .7 + c['ph']), pit, rl)
            add(c['tex'], pos, R, min(1, p * 2.5) * g, .7 + .3 * bk(p), .18)
    # price
    if 18.2 < t < 21.3:
        pos, R, a = price_pose(t)
        add(PRICE, pos, R, a, 1.0, .25)
        for j, (dx, dy, dz) in enumerate(((380, -280, -120), (-420, 190, -60), (340, 260, -200))):
            sp = cl((t - 18.7 - j * .12) / .35)
            if sp > 0:
                add(STARS[j], pos + R @ np.array([dx, dy, dz]), R @ rot(0, 0, (t - 18) * 90 * (1 if j % 2 else -1)), a * min(1, sp * 3), bk(sp) * (.9 + .15 * math.sin(t * 4 + j)), .15)
    # comment + DM
    if t > 23.4:
        pos, R, a = comment_pose(t); add(COMMENT, pos, R, a, 1.0, .25)
    if t > 26.15:
        pa, pb, aa, ab = dm_pose(t)
        Rr = F_COM @ rot(-5 + 3 * math.sin(t), 0, 0)
        if aa > 0: add(DM1, pa, Rr, aa, 1.0, .22)
        if ab > 0: add(DM2, pb, Rr, ab, 1.0, .22)

    planes.sort(key=lambda p: p[0])
    # far-field dim: cards far behind the focus get slightly faded into cream (aerial depth)
    for _, z, kw in planes:
        if z > 60:
            fade = 1 - .35 * cl((z - focus - 2000) / 4000)
            kw['alpha'] *= fade
            draw_plane(fr, cam, focus=focus, **kw)

    # dot ripples + dot
    if HITS is None: dot_pos(0, cam)
    for tk_, fn in HITS:
        d = t - tk_
        if 0 <= d < .5:
            x, y, _ = cam.proj(fn(t)); u = d / .5
            screen_sprite(fr, RING, float(x), float(y), .2 + .8 * eo(u), (1 - u) * .85)
    dx, dy = dot_pos(t, cam)
    screen_sprite(fr, DOT, dx, dy, 1.0, 1.0, shadow=.25); screen_sprite(fr, DOTI, dx, dy)
    # captions
    c2, p2, t2 = camera(min(DUR, t + 1 / FPS))
    lat = float(((t2 - p2) - (ctgt - cpos)) @ cam.r) * FPS * .0004 if False else 0.0
    vlat = float((p2 - cpos) @ cam.r) * FPS
    draw_captions(fr, t, max(-1.5, min(1.5, -vlat / 2500)))
    return fr


def events():
    _anchors()
    ev = {'pop': [], 'tick': [], 'whoosh': [], 'stinger': [18.45], 'rise': [15.0], 'chime': [28.4],
          'land': [IN_T[k] for k in IN_T] + [11.15, 13.15, 23.6, 26.3, 26.85], 'snap': [2.65, 8.5]}
    ev['pop'] = caption_words()
    ev['tick'] = [h for h, _ in hit_targets()]
    for k in range(1, len(CAMK)):
        t0, p0 = CAMK[k - 1][0], np.array(CAMK[k - 1][1]); t1, p1 = CAMK[k][0], np.array(CAMK[k][1])
        if np.linalg.norm(p1 - p0) > 900: ev['whoosh'].append((t0, t1 - t0))
    json.dump(ev, open(OUT + '/events.json', 'w'))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for ts in sys.argv[2:]:
            cv2.imwrite(f'{OUT}/s_{ts}.jpg', cv2.cvtColor(frame(float(ts)), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif mode == 'events':
        events()
    else:
        a, b, tag_ = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', f'{OUT}/part_{tag_}.mp4'], stdin=subprocess.PIPE)
        for n in range(a, b):
            p.stdin.write(frame(n / FPS).tobytes())
        p.stdin.close(); p.wait()
