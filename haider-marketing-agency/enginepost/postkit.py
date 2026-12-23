"""postkit — static post engine (posts, carousels, covers, thumbnails).

Everything is drawn at a supersample factor (ss, default 2) and saved at the
target size, so edges, text and 3D objects stay crisp. Coordinates in every
public call are in OUTPUT pixels (e.g. 0..1080), never internal ones.

Main pieces
  Post(w, h, pal)          canvas, colours from the identity card
  .mask(fn) / .rgba(fn)    cairo drawing in output coordinates (antialiased)
  .fill / .over / .shadow  compositing helpers
  .clay(mask, col)         G08 / D3 soft clay surface
  .glass(mask)             D2 / GL-* glass that refracts what is behind it
  .text(...)               Arabic RTL via RAQM, whole words, never split
  objects3d.*              realistic 3D objects (see objects3d.py)
  .save(path)              PNG at output size (+ optional 2x)

Only Pillow, numpy, OpenCV and cairocffi are needed (pip install cairocffi).
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

try:
    import cairocffi as cairo
except ImportError:  # pragma: no cover
    cairo = None

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.normpath(os.path.join(HERE, '..', 'assets', 'fonts'))


def hx(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def font_path(name):
    """'Tajawal-ExtraBold' -> assets/fonts/Tajawal-ExtraBold.ttf (never a system font)."""
    p = name if os.path.isabs(name) else os.path.join(FONTS, name if name.endswith('.ttf') else name + '.ttf')
    if not os.path.exists(p):
        raise FileNotFoundError('font not in the skill: ' + p + '  (never fall back to a system font)')
    return p


DEFAULT_PAL = dict(background='#F2F5FF', ink='#0F1230', primary='#6A3DFF', secondary='#19D3FF',
                   accent='#FFB020', surface='#FFFFFF', muted='#5B5F86', highlight='#2BD4A0')


class Post:
    def __init__(self, w=1080, h=1350, pal=None, ss=2, bg=None):
        self.w, self.h, self.K = w, h, ss
        self.W, self.H = w * ss, h * ss
        p = dict(DEFAULT_PAL)
        p.update(pal or {})
        self.p = {k: hx(v) if isinstance(v, str) else np.asarray(v, np.float32) for k, v in p.items()}
        self.C = np.ones((self.H, self.W, 3), np.float32) * (self.p['background'] if bg is None else hx(bg) if isinstance(bg, str) else bg)

    # ---------- colour ----------
    def col(self, c):
        if isinstance(c, str):
            return self.p[c] if c in self.p else hx(c)
        return np.asarray(c, np.float32)

    # ---------- compositing (internal px) ----------
    def over(self, rgb, a, x=0, y=0):
        h, w = a.shape
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, self.W), min(y + h, self.H)
        if x0 >= x1 or y0 >= y1:
            return
        aa = a[y0 - y:y1 - y, x0 - x:x1 - x, None]
        sl = (slice(y0, y1), slice(x0, x1))
        self.C[sl] = self.C[sl] * (1 - aa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * aa

    def fill(self, color, a, x=0, y=0, op=1.0):
        c = self.col(color)
        self.over(np.broadcast_to(c, a.shape + (3,)), a * op, x, y)

    def put(self, sprite, cx, cy, shadow=None, op=1.0):
        """place an (rgb, alpha) sprite centred at output (cx, cy)."""
        rgb, a = sprite
        X, Y = int(cx * self.K - a.shape[1] / 2), int(cy * self.K - a.shape[0] / 2)
        if shadow:
            m = np.zeros((self.H, self.W), np.float32)
            h, w = a.shape
            x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + w, self.W), min(Y + h, self.H)
            if x0 < x1 and y0 < y1:
                m[y0:y1, x0:x1] = a[y0 - Y:y1 - Y, x0 - X:x1 - X]
            self.shadow(m, **(shadow if isinstance(shadow, dict) else {}))
        self.over(rgb, a * op, X, Y)

    # ---------- cairo ----------
    def _ctx(self, fmt, w=None, h=None):
        s = cairo.ImageSurface(fmt, w or self.W, h or self.H)
        c = cairo.Context(s)
        c.scale(self.K, self.K)
        return s, c

    def mask(self, draw):
        s, c = self._ctx(cairo.FORMAT_A8)
        draw(c)
        s.flush()
        st = s.get_stride()
        return np.frombuffer(s.get_data(), np.uint8).reshape(self.H, st)[:, :self.W].astype(np.float32) / 255

    def rgba(self, draw):
        s, c = self._ctx(cairo.FORMAT_ARGB32)
        draw(c)
        s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(self.H, self.W, 4).astype(np.float32) / 255
        al = a[..., 3]
        return np.clip(a[..., [2, 1, 0]] / np.maximum(al[..., None], 1e-4), 0, 1), al

    def draw(self, fn):
        rgb, a = self.rgba(fn)
        self.over(rgb, a)

    # ---------- effects ----------
    def blur(self, a, s):
        return cv2.GaussianBlur(a, (0, 0), max(s, 0.1))

    def shift(self, a, dx, dy):
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        return cv2.warpAffine(a, M, (a.shape[1], a.shape[0]))

    def shadow(self, mask, dx=0, dy=14, s=22, op=0.22, color='ink'):
        """D1 soft shadow; wide blurs are done at quarter size."""
        q = cv2.resize(mask, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        q = self.blur(self.shift(q, dx * self.K / 4, dy * self.K / 4), s * self.K / 4)
        self.fill(color, cv2.resize(q, (self.W, self.H)), op=op)

    def glow(self, mask, color, s=18, op=0.6):
        q = cv2.resize(mask, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        q = self.blur(q, s * self.K / 4)
        self.fill(color, np.clip(cv2.resize(q, (self.W, self.H)) * 1.6, 0, 1), op=op)

    def clay(self, mask, color, light=0.55, dark=0.25, r=10):
        """G08/D3 clay: fill + inner light (top-left) + inner shade (bottom-right)."""
        K = self.K
        self.fill(color, mask)
        hi = mask * np.clip(mask - self.blur(self.shift(mask, r * K, r * K), r * K), 0, 1)
        lo = mask * np.clip(mask - self.blur(self.shift(mask, -r * K, -r * K), r * K), 0, 1)
        self.fill(np.ones(3, np.float32), hi, op=light)
        self.fill('ink', lo, op=dark)

    def rim(self, mask, op=0.35, w=2):
        K = self.K
        self.fill(np.ones(3, np.float32), mask * np.clip(mask - self.blur(self.shift(mask, 0, w * K), w * K), 0, 1), op=op)

    def glass(self, mask, refr=14, bezel=12, disp=0.12, tint=0.10, frost=6, spec=1.0, shade=0.35, tint_col=None):
        """Glass surface of any shape (GL-WINDOW / GL-TEXT / GL-3D / D2 / D4).
        The convex bezel bends what is behind; the flat middle only frosts."""
        K = self.K
        m = (mask > 0.5).astype(np.uint8)
        if m.sum() == 0:
            return
        ys, xs = np.where(m)
        pad = int((refr + bezel + frost * 3 + 20) * K)
        y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, self.H)
        x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, self.W)
        mm = m[y0:y1, x0:x1]
        img = self.C[y0:y1, x0:x1].copy()
        d = cv2.distanceTransform(1 - mm, cv2.DIST_L2, 5) - cv2.distanceTransform(mm, cv2.DIST_L2, 5)
        ds = cv2.GaussianBlur(d, (0, 0), 1.2 * K)
        nx = cv2.Sobel(ds, cv2.CV_32F, 1, 0, ksize=3)
        ny = cv2.Sobel(ds, cv2.CV_32F, 0, 1, ksize=3)
        nl = np.sqrt(nx * nx + ny * ny) + 1e-5
        nx, ny = nx / nl, ny / nl
        depth = np.maximum(-ds, 0)
        t = np.clip(depth / (bezel * K), 0, 1)
        hh = 1 - np.sqrt(np.maximum(1 - (1 - t) ** 2, 0))
        hgt, wid = img.shape[:2]
        gx, gy = np.meshgrid(np.arange(wid, dtype=np.float32), np.arange(hgt, dtype=np.float32))
        src = cv2.GaussianBlur(img, (0, 0), frost * K * 0.5 + 0.3)
        R = refr * K
        ch = [cv2.remap(src[:, :, i], (gx - nx * hh * R * k).astype(np.float32), (gy - ny * hh * R * k).astype(np.float32),
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for i, k in ((0, 1 - disp), (1, 1.0), (2, 1 + disp))]
        tc = np.ones(3, np.float32) if tint_col is None else self.col(tint_col)
        col = np.stack(ch, -1) * (1 - tint) + tc * tint
        rimv = np.exp(-(depth / (1.7 * K)) ** 2)
        lt = nx * -0.55 + ny * -0.85
        col += (rimv * (np.maximum(lt, 0) ** 1.6 + 0.5 * np.maximum(-lt, 0) ** 1.6) * spec)[..., None]
        inner = np.clip(0.5 - ds, 0, 1)[..., None]
        sh = (np.exp(-np.maximum(ds, 0) / (12 * K)) * shade)[..., None] * (1 - inner)
        self.C[y0:y1, x0:x1] = np.clip(img * (1 - sh) * (1 - inner) + col * inner, 0, 1)

    # ---------- backgrounds ----------
    def gradient(self, c1, c2, angle=90):
        a = math.radians(angle)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        t = (xx / self.W - .5) * math.cos(a) + (yy / self.H - .5) * math.sin(a) + .5
        t = np.clip(t, 0, 1)[..., None]
        self.C = self.col(c1) * (1 - t) + self.col(c2) * t

    def blobs(self, items, blur=60, op=0.8):
        """items: [(cx, cy, r, colour), ...] soft colour blobs (B1 / BG-MESH)."""
        q = np.zeros((self.H // 4, self.W // 4, 3), np.float32)
        qa = np.zeros((self.H // 4, self.W // 4), np.float32)
        for cx, cy, r, c in items:
            tmp = np.zeros_like(qa)
            cv2.circle(tmp, (int(cx * self.K / 4), int(cy * self.K / 4)), max(int(r * self.K / 4), 1), 1, -1, cv2.LINE_AA)
            q = q * (1 - tmp[..., None]) + self.col(c) * tmp[..., None]
            qa = np.maximum(qa, tmp)
        s = blur * self.K / 4
        pm, qa = self.blur(q * qa[..., None], s), self.blur(qa, s)
        rgb = pm / np.maximum(qa[..., None], 1e-3)
        self.over(np.clip(cv2.resize(rgb, (self.W, self.H)), 0, 1), np.clip(cv2.resize(qa, (self.W, self.H)) * 1.3, 0, 1) * op)

    def grain(self, amt=0.03, seed=1):
        g = np.random.default_rng(seed).standard_normal((self.H // 2, self.W // 2, 1)).astype(np.float32)
        self.C += cv2.resize(g, (self.W, self.H))[..., None] * amt

    def vignette(self, amt=0.25, start=0.2):
        yy, xx = np.mgrid[0:self.H // 8, 0:self.W // 8].astype(np.float32)
        v = ((xx / (self.W / 8) - .5) ** 2 + (yy / (self.H / 8) - .5) ** 2)
        v = cv2.resize(v, (self.W, self.H))
        self.C *= (1 - np.clip(v - start, 0, 1) * amt)[..., None]

    def grade(self, look):
        """LK-* colour looks as simple, honest grades."""
        C = np.clip(self.C, 0, 1)
        L = (C * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
        if look == 'LK-WARM':
            C = C * [1.06, 1.0, 0.88] + (1 - L) * [0.02, 0.0, -0.02]
        elif look == 'LK-TEAL':
            C = C + (L - 0.5) * 0 + np.where(L > 0.5, [0.06, 0.02, -0.06], [-0.06, 0.02, 0.06])
        elif look == 'LK-FADE':
            C = 0.12 + C * 0.8
            C = C * 0.85 + L * 0.15
        elif look == 'LK-BW':
            C = np.repeat(np.clip((L - 0.5) * 1.35 + 0.5, 0, 1), 3, -1)
        elif look == 'LK-PASTEL':
            C = C * 0.7 + 0.3
        elif look == 'LK-NOIR':
            C = np.repeat(np.clip((L - 0.5) * 1.7 + 0.42, 0, 1), 3, -1) * [0.98, 0.98, 1.02]
        elif look == 'LK-NEON':
            C = np.clip((C - L) * 1.6 + L, 0, 1) * 1.05
        elif look == 'LK-VHS':
            r = np.roll(C[..., 0], 3 * self.K, 1)
            b = np.roll(C[..., 2], -3 * self.K, 1)
            C = np.stack([r, C[..., 1], b], -1)
            C[::4 * self.K] *= 0.9
        self.C = np.clip(C, 0, 1).astype(np.float32)

    # ---------- text ----------
    def text_mask(self, txt, font, size, rtl=True, tracking=0):
        f = ImageFont.truetype(font_path(font), int(size * self.K), layout_engine=ImageFont.Layout.RAQM)
        d = ImageDraw.Draw(Image.new('L', (8, 8)))
        kw = {'direction': 'rtl' if rtl else 'ltr'}
        l, t, r, b = d.textbbox((0, 0), txt, font=f, **kw)
        pad = 6 * self.K
        im = Image.new('L', (r - l + 2 * pad, b - t + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=255, **kw)
        return np.array(im).astype(np.float32) / 255

    def text(self, txt, font, size, color='ink', cx=None, cy=None, right=None, left=None, rtl=True,
             shadow=0.0, op=1.0, place=True):
        """place text; returns its box (x, y, w, h) in output px. Pass right= for RTL lines."""
        a = self.text_mask(txt, font, size, rtl)
        h, w = a.shape
        x = int(cx * self.K - w / 2) if cx is not None else int(right * self.K - w) if right is not None else int(left * self.K)
        y = int(cy * self.K - h / 2)
        if place:
            if shadow:
                self.fill('ink', self.blur(a, 3 * self.K), x + 2 * self.K, y + 4 * self.K, op=shadow)
            self.fill(color, a, x, y, op=op)
        return x / self.K, y / self.K, w / self.K, h / self.K

    def text_full_mask(self, txt, font, size, cx, cy, rtl=True):
        """full-canvas mask of a word (for GL-TEXT, gradients inside text, outlines)."""
        a = self.text_mask(txt, font, size, rtl)
        m = np.zeros((self.H, self.W), np.float32)
        h, w = a.shape
        x, y = int(cx * self.K - w / 2), int(cy * self.K - h / 2)
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, self.W), min(y + h, self.H)
        m[y0:y1, x0:x1] = a[y0 - y:y1 - y, x0 - x:x1 - x]
        return m

    # ---------- shapes ----------
    @staticmethod
    def rrect(c, x, y, w, h, r):
        r = min(r, w / 2, h / 2)
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        c.close_path()

    def rr_mask(self, x, y, w, h, r):
        return self.mask(lambda c: (self.rrect(c, x, y, w, h, r), c.fill()))

    def circle_mask(self, cx, cy, r):
        return self.mask(lambda c: (c.arc(cx, cy, r, 0, 2 * math.pi), c.fill()))

    # ---------- output ----------
    def image(self, scale=1.0):
        out = (np.clip(self.C, 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(out)
        tw, th = int(self.w * scale), int(self.h * scale)
        return im if im.size == (tw, th) else im.resize((tw, th), Image.LANCZOS)

    def save(self, path, scale=1.0, quality=92):
        im = self.image(scale)
        if path.lower().endswith(('.jpg', '.jpeg')):
            im.save(path, quality=quality)
        elif path.lower().endswith('.webp'):
            im.save(path, quality=quality, method=4)
        else:
            im.save(path)
        return path


SIZES = {'Z1': (1080, 1920), 'Z2': (1080, 1350), 'Z3': (1080, 1080), 'Z4': (1920, 1080), 'Z5': (1280, 720)}


def render_all(build, out_prefix, sizes=('Z2', 'Z3', 'Z1'), pal=None, ss=2, double=('Z2',), bg=None):
    """Render ONE design in several sizes. build(p) must place everything relative to
    p.w / p.h (e.g. p.w * 0.5, p.h * 0.12) and keep text inside the safe margins
    (6% sides; for Z1 stories keep key content between 14% and 80% of the height).
    Writes <out_prefix>_<Z>.png and, for sizes in `double`, a 2x copy. Returns the paths."""
    import os
    out = []
    for z in sizes:
        w, h = SIZES[z]
        for sc in ((1, 2) if z in double else (1,)):
            p = Post(w, h, pal, ss=ss * sc, bg=bg)
            build(p)
            path = f"{out_prefix}_{z}{'@2x' if sc == 2 else ''}_{w * sc}x{h * sc}.png"
            p.save(path, scale=sc)
            out.append(path)
    return out
