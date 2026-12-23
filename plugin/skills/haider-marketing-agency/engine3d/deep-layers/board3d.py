"""One big floating card in 3D space that holds every post, word and detail.
Camera dives into one block, pulls back (card visible, details soft), dives into the next."""
import sys, os, json, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deep3d as D
from deep3d import Tex, Cam, rot, hermite, cl, eo, bk, ss, eio, spring, txt, twidth, BG, INK, PRI, SEC, ACC, WH, FOC, W, H

OUT = os.environ.get('OUTD', os.path.join(os.environ.get('WORK', os.getcwd()), 'out8')); os.makedirs(OUT, exist_ok=True)
FPS = 30
KB = 1.2                      # board texture px per world unit
BW_, BH_ = 3900, 5700         # board size (world)
PX, PY = 1250, 1850           # block pitch
BOARD_COL = (255, 253, 248)
EDGE_COL = (214, 205, 190)
MUTE = (150, 155, 170)


def bxy(c, r): return ((c - 1) * PX, (r - 1) * PY)


# block order (snake through a 3x3 grid)
BLK = {'A': (0, 0), 'B': (1, 0), 'C': (2, 0), 'D': (2, 1), 'E': (1, 1), 'F': (0, 1), 'G': (0, 2), 'H': (1, 2), 'I': (2, 2)}
TXT = {  # lines, highlight, line ys (block-local), size
    'A': ([['صورك', 'تعبر…'], ['وما', 'أحد', 'يوقف؟']], {(1, 2)}, (-650, -505), 108),
    'B': ([['عوف', 'التفكير،'], ['خلّيها', 'عليّ.']], {(1, 1)}, (-650, -505), 108),
    'C': ([['أسوّيلك', 'إعلان', 'موشن'], ['يوقّف', 'الإصبع.']], {(0, 2)}, (-650, -505), 100),
    'D': ([['عطور؟']], {(0, 0)}, (-600,), 140),
    'E': ([['كافيه؟']], {(0, 0)}, (-600,), 140),
    'F': ([['كل', 'مشروع…'], ['إله', 'إعلانه.']], {(1, 1)}, (-650, -505), 108),
    'G': ([['بـ15', 'ألف'], ['دينار', 'بس']], {(0, 0), (0, 1)}, (-650, -505), 112),
    'H': ([['وهذا', 'الفيديو', 'نفسه…'], ['نموذج', 'من', 'شغلي.']], {(1, 0)}, (-650, -505), 100),
    'I': ([['علّق', '«موشن»']], {(0, 1)}, (-690,), 120),
}
TXT_I2 = ([['وأدزلك', 'التفاصيل'], ['بالخاص.']], {(1, 0)}, (560, 700), 104)
LABEL = {'A': '01', 'B': '02', 'C': '03', 'D': '04', 'E': '05', 'F': '06', 'G': '07', 'H': '08', 'I': '09'}


# ---------------- board texture ----------------
def board_texture():
    Wp, Hp = int(BW_ * KB), int(BH_ * KB)
    im = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, Wp - 1, Hp - 1), int(90 * KB), fill=BOARD_COL + (255,))
    # faint dot grid
    step = int(90 * KB)
    for yy in range(step, Hp - step // 2, step):
        for xx in range(step, Wp - step // 2, step):
            d.ellipse((xx - 3, yy - 3, xx + 3, yy + 3), fill=(232, 228, 218, 255))
    def put(sp, x, y):   # board-local world coords (centre origin)
        im.alpha_composite(sp, (int(Wp / 2 + x * KB - sp.width / 2), int(Hp / 2 + y * KB - sp.height / 2)))
    def lines(spec, bx, by, ci):
        L, hi, ys, sz = spec
        for li, line in enumerate(L):
            szp = int(sz * KB); sp = sz * .3
            ws = [twidth(w, szp) / KB for w in line]
            tot = sum(ws) + sp * (len(line) - 1); xr = bx + tot / 2
            for wi, w in enumerate(line):
                col = (PRI if ci % 2 == 0 else SEC) if (li, wi) in hi else INK
                put(txt(w, szp, col), xr - ws[wi] / 2, by + ys[li]); xr -= ws[wi] + sp
    for ci, (k, (c, r)) in enumerate(BLK.items()):
        bx, by = bxy(c, r)
        lines(TXT[k], bx, by, ci)
        put(txt(LABEL[k], int(40 * KB), MUTE, False), bx + 480, by - 800)
        d.rounded_rectangle((int(Wp / 2 + (bx - 520) * KB), int(Hp / 2 + (by - 812) * KB), int(Wp / 2 + (bx - 430) * KB), int(Hp / 2 + (by - 806) * KB)), 3, fill=MUTE + (255,))
    lines(TXT_I2, *bxy(*BLK['I']), 8)
    # dashed path between blocks (the route the camera takes)
    order = list(BLK.keys())
    for a, b in zip(order, order[1:]):
        (x0, y0), (x1, y1) = bxy(*BLK[a]), bxy(*BLK[b])
        n = 14
        for i in range(n):
            if i % 2: continue
            u0, u1 = .3 + .4 * i / n, .3 + .4 * (i + 1) / n
            d.line((Wp / 2 + (x0 + (x1 - x0) * u0) * KB, Hp / 2 + (y0 + (y1 - y0) * u0 + 820) * KB if False else Hp / 2 + (y0 + (y1 - y0) * u0) * KB,
                    Wp / 2 + (x0 + (x1 - x0) * u1) * KB, Hp / 2 + (y0 + (y1 - y0) * u1) * KB), fill=(222, 216, 204, 255), width=int(8 * KB))
    t = Tex(im)
    t.w, t.h = t.lv[0].shape[1] / KB, t.lv[0].shape[0] / KB
    return t, im


print('board texture…', file=sys.stderr)
BOARD, BOARD_IM = board_texture()
eim = Image.new('RGBA', (BW_ // 4, BH_ // 4), (0, 0, 0, 0))
ImageDraw.Draw(eim).rounded_rectangle((0, 0, BW_ // 4 - 1, BH_ // 4 - 1), 90 // 4, fill=EDGE_COL + (255,))
EDGE = Tex(eim); EDGE.w, EDGE.h = BOARD.w, BOARD.h


def phone_tex():
    w, h = 520, 980
    cv = D.rrk(w, h, 80, INK)
    thumb = BOARD_IM.resize((D.S(w - 44), int(D.S(w - 44) * BH_ / BW_)), Image.LANCZOS)
    scr = Image.new('RGBA', (D.S(w - 44), D.S(h - 44)), BG + (255,))
    scr.alpha_composite(thumb, (0, (scr.height - thumb.height) // 2))
    m = D.A.S2(scr.width, scr.height, lambda dd, k: dd.rounded_rectangle((0, 0, scr.width * k - 1, scr.height * k - 1), D.S(60) * k, fill=(255, 255, 255, 255))).getchannel('A')
    scr.putalpha(m)
    cv.alpha_composite(scr, (D.S(22), D.S(22)))
    ImageDraw.Draw(cv).rounded_rectangle((D.S(w / 2 - 60), D.S(36), D.S(w / 2 + 60), D.S(62)), D.S(13), fill=INK + (255,))
    return Tex(cv)
PHONE = phone_tex()


def mini_arrow():
    def fn(dd, k):
        dd.line((20 * k, 60 * k, 180 * k, 60 * k), fill=SEC + (255,), width=16 * k)
        dd.polygon([(170 * k, 20 * k), (230 * k, 60 * k), (170 * k, 100 * k)], fill=SEC + (255,))
    return Tex(D.A.S2(D.S(250), D.S(120), fn))
ARROW = mini_arrow()

# ---------------- board pose ----------------
RB0 = (-16, 22, 4)


def board_pose(t):
    pos = np.array([0.0, 18 * math.sin(t * 1.1), 14 * math.sin(t * .8)])
    R = rot(RB0[0] + 1.2 * math.sin(t * .7), RB0[1] + .9 * math.sin(t * .9 + 1), RB0[2] + .5 * math.sin(t * .6))
    return pos, R


RS = rot(*RB0)
NRM = RS @ np.array([0, 0, -1.0]); AX = RS @ np.array([1.0, 0, 0]); AY = RS @ np.array([0, 1.0, 0])


def bw(x, y, z=0.0, t=None):
    if t is None: return RS @ np.array([x, y, z])
    p, R = board_pose(t); return p + R @ np.array([x, y, z])


def close(k, a=0.0, b=0.0, dist=2050, dy=90, dx=0):
    x, y = bxy(*BLK[k])
    tgt = bw(x + dx, y + dy)
    dv = NRM + a * AX + b * AY; dv /= np.linalg.norm(dv)
    return tuple(tgt + dv * dist), tuple(tgt)


def between(k1, k2, a, b, mult):
    p1, t1 = close(k1); p2, t2 = close(k2)
    tgt = (np.array(t1) + np.array(t2)) / 2
    dv = NRM + a * AX + b * AY; dv /= np.linalg.norm(dv)
    return tuple(tgt + dv * 2050 * mult), tuple(tgt)


# ---------------- timeline ----------------
# (block, arrive, leave, angle a, b)
STOPS = [('A', 0.0, 2.0, -.10, -.06), ('B', 2.7, 4.4, .10, -.05), ('C', 5.1, 7.0, -.08, .06), ('D', 7.7, 9.3, .12, .04),
         ('E', 10.0, 11.6, -.10, .05), ('F', 12.3, 13.6, .08, -.05), ('G', 16.1, 17.9, -.10, .06), ('H', 18.6, 20.4, .10, -.04),
         ('I', 21.1, 24.6, -.06, .03)]
DUR = 24.6

# ---------------- camera director: a different move per beat, picked by meaning ----------------
# what each block says / shows (drives the choice of camera move)
TAGS = {'A': ['question', 'images'], 'B': ['contrast'], 'C': ['image'], 'D': ['question', 'image'], 'E': ['question', 'image'],
        'F': ['many'], 'G': ['number'], 'H': ['self'], 'I': ['cta']}
MOVE_W = {  # tag -> weighted moves
    'question': {'whip': 3, 'spiral': 2, 'push': 2},
    'image': {'orbit': 3, 'crane': 2, 'dolly': 2, 'tilt': 1},
    'images': {'orbit': 2, 'slide': 2},
    'contrast': {'slide': 3, 'whip': 2},
    'many': {'crane': 3, 'orbit': 1},
    'number': {'push': 5},
    'self': {'dolly': 3, 'spiral': 2},
    'cta': {'tilt': 3, 'dive': 2, 'orbit': 1},
}
HOLD_W = ['push', 'slide', 'orbitd', 'breathe']
import random
SEED = int(os.environ.get('SEED', '7'))
_rng = random.Random(SEED)


def pick_move(k, recent):
    w = {}
    for tg in TAGS.get(k, []):
        for m, v in MOVE_W.get(tg, {}).items(): w[m] = w.get(m, 0) + v
    if not w: w = {'dive': 2, 'orbit': 1, 'whip': 1}
    cand = {m: v for m, v in w.items() if m not in recent[-2:]} or w
    ms, vs = zip(*cand.items())
    return _rng.choices(ms, vs)[0]


def key(t, pg, roll=0.0, foc=1800.0): return (t, pg[0], pg[1], roll, foc)


def mid_target(k1, k2): return (np.array(close(k1)[1]) + np.array(close(k2)[1])) / 2


def from_dir(tgt, a, b, dist, extra=None):
    dv = NRM + a * AX + b * AY + (extra if extra is not None else 0); dv = dv / np.linalg.norm(dv)
    return (tuple(np.asarray(tgt) + dv * dist), tuple(tgt))


CAMK = []; MOVES = []; recent = []; holds = []
for i, (k, ta, tl, a0, b0) in enumerate(STOPS):
    d0 = 2050 if k != 'I' else 2300
    sgn = 1 if i % 2 == 0 else -1
    m = 'dive' if i == 0 else pick_move(k, recent)
    if i: recent.append(m)
    hd = _rng.choice([h for h in HOLD_W if h not in holds[-1:]]); holds.append(hd)
    MOVES.append((k, m, hd))
    p = STOPS[i - 1] if i else None
    full_before = p is not None and p[0] == 'F'
    # --- transition (mid keys between previous hold end and this arrival)
    if p is not None and not full_before:
        tm = (p[2] + ta) / 2; pk = p[0]
        if m == 'dive': CAMK.append(key(tm, between(pk, k, .3 * sgn, .16, 1.75)))
        elif m == 'whip': CAMK.append(key(tm, from_dir(mid_target(pk, k), .15 * sgn, .05, d0 * 1.12), .14 * sgn))
        elif m == 'spiral': CAMK.append(key(tm, between(pk, k, .4 * sgn, .1, 1.6), .38 * sgn))
        elif m == 'push': CAMK.append(key(tm, from_dir(close(k)[1], 0, 0, d0 * 2.6)))
        elif m == 'orbit': CAMK.append(key(tm, between(pk, k, -.45 * sgn, .1, 1.5)))
        elif m == 'crane': CAMK.append(key(tm, from_dir(mid_target(pk, k), .1 * sgn, -.8, d0 * 2.3)))
        elif m == 'dolly': CAMK.append(key(tm, between(pk, k, .25 * sgn, .12, 1.7)))
        elif m == 'tilt': CAMK.append(key(tm, from_dir(mid_target(pk, k), .1 * sgn, .55, d0 * 1.6), -.06))
        elif m == 'slide': CAMK.append(key(tm, from_dir(mid_target(pk, k), 0, 0, d0 * 1.05)))
    # --- arrival
    foc_end = 1800.0
    if m == 'push':
        CAMK.append(key(ta, close(k, a0, b0, d0 * .84, dy=-40)))
        CAMK.append(key(ta + .4, close(k, a0, b0, d0 * 1.0)))
    elif m == 'orbit':
        CAMK.append(key(ta, close(k, .62 * sgn, .12, d0 * .95)))
    elif m == 'crane':
        CAMK.append(key(ta, close(k, a0, -.42, d0)))
    elif m == 'dolly':
        CAMK.append(key(ta, close(k, a0, b0, d0 * 1150 / 1800), 0.0, 1150.0)); foc_end = 2400.0
    elif m == 'tilt':
        CAMK.append(key(ta, close(k, a0, .42, d0), -.05))
    elif m == 'spiral':
        CAMK.append(key(ta, close(k, a0, b0, d0 * 1.02), .14 * sgn))
        CAMK.append(key(ta + .5, close(k, a0, b0, d0), .03))
    elif m == 'whip':
        CAMK.append(key(ta, close(k, a0, b0, d0), -.04 * sgn))
    else:
        CAMK.append(key(ta, close(k, a0, b0, d0 * 1.04)))
    # --- hold end (slow move while the viewer reads)
    if m == 'dolly':
        CAMK.append(key(tl, close(k, a0 * .6, b0 * .6, d0 * 2400 / 1800, dy=110), 0.0, 2400.0))
    elif m in ('orbit', 'crane', 'tilt'):
        CAMK.append(key(tl, close(k, a0 * .5, b0 * .5, d0 * .97, dy=110)))
    elif hd == 'push': CAMK.append(key(tl, close(k, a0 * .6, b0 * .6, d0 * .92, dy=110)))
    elif hd == 'slide': CAMK.append(key(tl, close(k, a0 * .6, b0 * .6, d0 * .98, dy=110, dx=90 * sgn)))
    elif hd == 'orbitd': CAMK.append(key(tl, close(k, a0 + .16 * sgn, b0, d0 * .97, dy=110)))
    else: CAMK.append(key(tl, close(k, a0 * .6, b0 * .6, d0 * 1.65 / 1.8, dy=110), 0.0, 1650.0))
    # --- the big reveal after F: whole floating card
    if k == 'F':
        CAMK.append(key(tl + .45, between('F', 'G', .38, .22, 3.1)))
        tgt = np.array(bw(0, 250))
        CAMK.append(key(14.5, from_dir(tgt, .42, .30, 9800)))
        CAMK.append(key(15.3, from_dir(tgt, .36, .26, 9300)))
        CAMK.append(key(15.75, between('F', 'G', -.25, .2, 2.4)))
CAMK.sort(key=lambda x: x[0])
print('camera moves:', MOVES, file=sys.stderr)


def camera(t):
    ks = [(k[0], k[1]) for k in CAMK]
    pos = hermite(ks, t)
    tgt = hermite([(k[0], k[2]) for k in CAMK], t)
    roll_k = float(hermite([(k[0], (k[3],)) for k in CAMK], t)[0])
    foc = float(hermite([(k[0], (k[4],)) for k in CAMK], t)[0])
    p2 = hermite(ks, min(DUR, t + .05))
    c0 = Cam(pos, tgt)
    lat = float(((p2 - pos) / .05) @ c0.r)
    roll = .03 + roll_k + max(-.08, min(.08, -lat * .00002))
    for k, ta, tl, a0, b0 in STOPS:   # punch + shake when a number lands
        if 'number' in TAGS[k]:
            d = t - (ta + .15)
            if 0 <= d < .7:
                pos = pos + c0.f * 140 * math.exp(-d * 8) * (1 - math.exp(-d * 60)); roll += .025 * math.exp(-d * 7) * math.sin(d * 55)
    D.FOC = foc
    return Cam(pos, tgt, roll), pos, tgt


# ---------------- stickers (raised elements on the board) ----------------
def arrive(k): return [s[1] for s in STOPS if s[0] == k][0]


def stickers(t):
    """list of (tex, block-local x, y, raise z, rot(yaw,pitch,roll), alpha, scale, appear time)"""
    S_ = []
    def add(tex, k, x, y, z, rr=(0, 0, 0), a=1.0, sc=1.0, tin=None):
        bx, by = bxy(*BLK[k])
        if tin is None: tin = arrive(k) - .25
        p = cl((t - tin) / .55) if tin > 0 else 1.0
        if p <= 0: return
        q = spring(p, 5.5)
        S_.append((tex, bx + x, by + y, z * q, rr, a * min(1, p * 3), sc * (.85 + .15 * q)))
    # A: plain posts fanned (they "pass by")
    for j, (x, y, r) in enumerate(((-300, 180, -9), (0, 120, 2), (300, 200, 10))):
        add(D.POSTS[j], 'A', x, y + 15 * math.sin(t * 1.3 + j), -60 - 30 * j, (0, 0, r), 1, .62)
    # B: plain post -> arrow -> ad
    add(D.POSTS[4], 'B', -300, 200, -60, (0, 0, -6), 1, .5)
    add(ARROW, 'B', 0, 200, -40, (0, 0, 0), 1, 1.0, tin=arrive('B') + .1)
    add(D.FLAT[3], 'B', 310, 200, -90, (0, 0, 5), 1, .5, tin=arrive('B') + .3)
    # C: hero ad with real layer depth
    for j, l in enumerate(D.HERO):
        add(l['tex'], 'C', l['dx'] * .98, 230 + l['dy'] * .98, -40 - 28 * j, (0, 0, 0), 1, .98, tin=arrive('C') - .3 + .07 * j)
    for j, l in enumerate(D.PERF):
        add(l['tex'], 'D', l['dx'] * .98, 200 + l['dy'] * .98, -40 - 28 * j, (0, 0, 0), 1, .98, tin=arrive('D') - .3 + .07 * j)
    for j, l in enumerate(D.CAFE):
        add(l['tex'], 'E', l['dx'] * .98, 200 + l['dy'] * .98, -40 - 28 * j, (0, 0, 0), 1, .98, tin=arrive('E') - .3 + .07 * j)
    # F: grid of finished ads
    for j in range(6):
        x = (j % 2) * 430 - 215; y = (j // 2) * 390 - 40
        add(D.FLAT[j], 'F', x, y, -50 - 20 * (j % 3), (0, 0, (-4, 3, -2, 5, 2, -3)[j]), 1, .42, tin=arrive('F') - .3 + .06 * j)
    # G: price tag + stars
    add(D.PRICE, 'G', 0, 230, -110, (0, 0, -4 + 3 * math.sin(t * 1.3)), 1, 1.05, tin=16.2)
    for j, (x, y) in enumerate(((330, -20), (-340, 420), (300, 520))):
        add(D.STARS[j], 'G', x, y, -150, (0, 0, (t - 16) * 80 * (1 if j % 2 else -1)), 1, .9, tin=16.45 + .1 * j)
    # H: phone showing this very board
    add(PHONE, 'H', 0, 260, -90, (0, 0, 3 * math.sin(t)), 1, .9)
    # I: comment + DM bubbles
    add(D.COMMENT, 'I', 0, -400, -80, (0, 0, -2), 1, .95, tin=21.35)
    add(D.DM1, 'I', 160, 0, -70, (0, 0, 0), 1, .9, tin=22.55)
    add(D.DM2, 'I', -110, 220, -90, (0, 0, 0), 1, .9, tin=23.05)
    return S_


# ---------------- renderer (floating shadow variant) ----------------
def draw(fr, cam, tex, pos, R, alpha=1.0, focus=2000.0, dof=.0016, shadow=.2, sh_off=26, sh_blur=16, scale=1.0, extra_blur=0.0, light=True):
    if alpha <= .01 or scale <= .005: return
    hw, hh = tex.w / 2 * scale, tex.h / 2 * scale
    loc = np.array([[-hw, -hh, 0], [hw, -hh, 0], [hw, hh, 0], [-hw, hh, 0]])
    C = cam.to_cam(loc @ R.T + np.asarray(pos, float))
    if (C[:, 2] < 80).any(): return
    F_ = D.FOC
    xs = W / 2 + F_ * C[:, 0] / C[:, 2]; ys = H / 2 + F_ * C[:, 1] / C[:, 2]
    zc = float(np.asarray(cam.to_cam(pos))[2])
    sc = F_ / zc
    sig = min(22.0, abs(zc - focus) * dof) + extra_blur
    sb = max(2.0, sh_blur * sc + sig); so = int(sh_off * sc)
    m = int(3 * sig + (3 * sb + so if shadow > 0 else 0) + 6)
    x0, y0 = int(max(0, math.floor(xs.min()) - m)), int(max(0, math.floor(ys.min()) - m))
    x1, y1 = int(min(W, math.ceil(xs.max()) + m)), int(min(H, math.ceil(ys.max()) + m))
    if x1 - x0 < 2 or y1 - y0 < 2: return
    sw = max(math.hypot(xs[1] - xs[0], ys[1] - ys[0]), math.hypot(xs[2] - xs[3], ys[2] - ys[3]))
    lvl = 0
    while lvl + 1 < len(tex.lv) and tex.lv[lvl + 1].shape[1] >= sw * 1.05: lvl += 1
    T = tex.lv[lvl]; th, tw = T.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [tw, 0], [tw, th], [0, th]]), np.float32(np.stack([xs - x0, ys - y0], 1)))
    bw_, bh_ = x1 - x0, y1 - y0
    patch = cv2.warpPerspective(T, M, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if sig > .6:
        if sig > 6:
            f = 4; sm = cv2.resize(patch, (max(1, bw_ // f), max(1, bh_ // f)), interpolation=cv2.INTER_AREA)
            patch = cv2.resize(cv2.GaussianBlur(sm, (0, 0), sig / f), (bw_, bh_), interpolation=cv2.INTER_LINEAR)
        else:
            patch = cv2.GaussianBlur(patch, (0, 0), sig)
    reg = fr[y0:y1, x0:x1].astype(np.float32)
    if shadow > 0:
        al = patch[..., 3]
        if sb > 8:
            f = 4; sm = cv2.resize(al, (max(1, bw_ // f), max(1, bh_ // f)), interpolation=cv2.INTER_AREA)
            sh = cv2.resize(cv2.GaussianBlur(sm, (0, 0), sb / f), (bw_, bh_), interpolation=cv2.INTER_LINEAR)
        else:
            sh = cv2.GaussianBlur(al, (0, 0), sb)
        if so > 0:
            sh = np.roll(sh, so, axis=0); sh[:so] = 0
        sa = sh.astype(np.float32)[..., None] * (shadow * alpha / 255.0)
        reg = reg * (1 - sa) + np.array(INK, np.float32) * sa
    a = patch[..., 3:4].astype(np.float32) * (alpha / 255.0)
    rgb = patch[..., :3].astype(np.float32) * alpha
    if light:
        n = R @ np.array([0, 0, -1.0]); vd = cam.pos - np.asarray(pos, float); vd /= np.linalg.norm(vd)
        rgb *= .9 + .1 * max(0.0, float(n @ vd))
    fr[y0:y1, x0:x1] = np.clip(reg * (1 - a) + rgb, 0, 255).astype(np.uint8)


# ---------------- guide dot ----------------
HITS = []
for k, ta, tl, a, b in STOPS:
    vis = {'A': (0, 120), 'B': (300, 200), 'C': (0, 60), 'D': (0, 40), 'E': (0, 40), 'F': (-215, -40), 'G': (40, 230), 'H': (0, 200), 'I': (0, -400)}[k]
    HITS.append((ta + .25, k, vis))
HITS += [(22.6, 'I', (160, 0)), (23.1, 'I', (-110, 220))]
HITS.sort()


def hit_pt(h, t):
    _, k, (x, y) = h; bx, by = bxy(*BLK[k]); return bw(bx + x, by + y, -120, t)


def dot_xy(t, cam):
    def scr(h):
        x, y, z = cam.proj(hit_pt(h, t)); return float(x), float(y)
    if t <= HITS[0][0] - .3:
        return 780 + 30 * math.sin(t * 3), 1450 + 30 * math.cos(t * 2.4)
    for i, h in enumerate(HITS):
        if t <= h[0]:
            if i == 0:
                tp = h[0] - .3; xa, ya = 780 + 30 * math.sin(tp * 3), 1450 + 30 * math.cos(tp * 2.4)
            else:
                tp = HITS[i - 1][0]; xa, ya = scr(HITS[i - 1])
            ms = max(tp + .12, h[0] - .28)
            if t < ms: return xa + 20 * math.sin(t * 3.1), ya + 20 * math.cos(t * 2.6)
            u = eo((t - ms) / (h[0] - ms)); xb, yb = scr(h)
            nx, ny = -(yb - ya), (xb - xa); nl = math.hypot(nx, ny) or 1
            arc = min(170, nl * .2) * math.sin(math.pi * u)
            return xa + (xb - xa) * u + nx / nl * arc, ya + (yb - ya) * u + ny / nl * arc
    x, y = scr(HITS[-1]); return x + 20 * math.sin(t * 3.1), y + 20 * math.cos(t * 2.6)


BGA = np.zeros((H, W, 3), np.uint8); BGA[:] = BG


def frame(t):
    fr = BGA.copy()
    cam, cpos, ctgt = camera(t)
    dist = float(np.linalg.norm(ctgt - cpos))
    focus = dist
    far = cl((dist - 2600) / 5000)
    soft = 2.6 * far               # details soft when the card is far
    bp, R = board_pose(t)
    # thickness (edge) behind the card, then the card with its floating shadow
    draw(fr, cam, EDGE, bp + R @ np.array([0, 0, 38.0]), R, 1.0, focus, shadow=.24, sh_off=420, sh_blur=150, extra_blur=soft * .5, light=False)
    draw(fr, cam, BOARD, bp, R, 1.0, focus, shadow=0, extra_blur=soft)
    items = []
    for tex, x, y, z, rr, a, sc in stickers(t):
        wp = bp + R @ np.array([x, y, z])
        items.append((float(cam.to_cam(wp)[2]), tex, wp, R @ rot(*rr), a, sc))
    items.sort(key=lambda it: -it[0])
    for zc, tex, wp, Rr, a, sc in items:
        draw(fr, cam, tex, wp, Rr, a, focus, shadow=.2, sh_off=26, sh_blur=14, scale=sc, extra_blur=soft)
    # dot
    for h in HITS:
        d = t - h[0]
        if 0 <= d < .5:
            x, y, _ = cam.proj(hit_pt(h, t)); u = d / .5
            D.screen_sprite(fr, D.RING, float(x), float(y), .2 + .8 * eo(u), (1 - u) * .85)
    dx, dy = dot_xy(t, cam)
    D.screen_sprite(fr, D.DOT, dx, dy, 1.0, 1.0, shadow=.25); D.screen_sprite(fr, D.DOTI, dx, dy)
    return fr


def render(t):
    dt = 1 / FPS
    a = camera(t)[1]; b = camera(min(DUR, t + dt))[1]
    v = float(np.linalg.norm(b - a))
    n = 1 if v < 40 else (3 if v < 160 else 5)
    if n == 1: return frame(t)
    acc = np.zeros((H, W, 3), np.float32)
    for i in range(n): acc += frame(t + dt * .6 * (i / (n - 1) - .5))
    return (acc / n).astype(np.uint8)


def events():
    E = {'pop': [], 'tick': [h[0] for h in HITS], 'land': [], 'impact': [16.25], 'whoosh': [], 'swoosh': [], 'riser': [(13.4, 14.45), (15.1, 16.2)], 'scroll': (0.0, 0.0), 'chime': 24.0, 'dur': DUR}
    for k, ta, tl, a, b in STOPS:
        E['land'].append(ta + .05)
        E['swoosh'] += [ta - .25 + .07 * j for j in range(3)]
    E['moves'] = []
    for i, (k, m, hd) in enumerate(MOVES):
        if i == 0: continue
        ta = STOPS[i][1]; tl0 = STOPS[i - 1][2]
        E['moves'].append((tl0, ta - tl0, m, 1 if i % 2 == 0 else -1))
    E['moves'].append((13.6, 1.0, 'reveal', 1))
    E['land'] += [21.35, 22.55, 23.05]
    json.dump(E, open(OUT + '/events.json', 'w'))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for x in sys.argv[2:]:
            cv2.imwrite(f'{OUT}/s_{x}.jpg', cv2.cvtColor(render(float(x)), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif mode == 'events':
        events()
    else:
        a, b, tag = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', f'{OUT}/part_{tag}.mp4'], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(render(n / FPS).tobytes())
        p.stdin.close(); p.wait()
