"""
lens.py — LENS: iOS 26 style glass lens for video (identity codes ANI-LENS, T-LENS, C-LENS, D4).

A capsule of glass that slides over a finished frame: it magnifies what is under it, bends the
background at its rim with a rainbow R/G/B split, has a thin specular rim, stretches along the
direction of travel, grows while pressed and settles with a small overshoot.

Pure numpy + OpenCV (no GPU). The lens only touches a small region, so it is cheap.

    from lens import LensMotion, apply_lens
    m = LensMotion(x0, y0)                 # spring state
    m.go(x1, y1, press=True)               # new target (press=True while "held")
    for f in range(n):
        cx, cy, w, h, pr = m.step(1/30)    # one video frame
        frame = apply_lens(frame, cx, cy, w, h, press=pr)

All sizes are in pixels of a 393 px wide phone screen and scale automatically with `s = W / 393`.
Run `python3 lens.py demo out.mp4` for a tab-bar demo (needs ffmpeg and the bundled fonts).

GLASS SURFACE (GL-TEXT / GL-WINDOW / GL-3D / GL-MORPH): same optics on any shape.
    from lens import text_mask, rrect_mask, morph_masks, apply_glass
    m = text_mask(W, H, "موشن", font_path, 220, W/2, H/2)      # or rrect_mask(...) or the alpha of a 3D render
    frame = apply_glass(frame, m)                                # morph: apply_glass(frame, morph_masks(a, b, t))
"""
import math, os, subprocess, sys
import numpy as np
import cv2


def _sdf(px, py, hx, hy, r):
    qx = np.abs(px) - hx + r
    qy = np.abs(py) - hy + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def apply_lens(img, cx, cy, w, h, s=None, refr=26, bezel=22, disp=0.16, mag=1.14,
               spec=1.0, tint=0.07, corner=0.98, press=0.0):
    """Return img (uint8 BGR) with one glass lens at (cx, cy), size w x h (pixels, already scaled).
    refr, bezel in 393-px-screen units (scaled by s). disp = rainbow split of the rim (0..0.4)."""
    H, W = img.shape[:2]
    if s is None:
        s = W / 393.0
    refr, bezel = refr * s, bezel * s
    mag = mag + 0.06 * press
    m = int(18 * s + 3 * bezel)
    x0, x1 = max(0, int(cx - w / 2 - m)), min(W, int(cx + w / 2 + m) + 1)
    y0, y1 = max(0, int(cy - h / 2 - m)), min(H, int(cy + h / 2 + m) + 1)
    if x1 <= x0 or y1 <= y0:
        return img
    roi = img[y0:y1, x0:x1]
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    px, py = gx - cx, gy - cy
    hx, hy = w / 2, h / 2
    r = min(hx, hy) * corner
    d = _sdf(px, py, hx, hy, r)
    e = 1.5
    nx = _sdf(px + e, py, hx, hy, r) - _sdf(px - e, py, hx, hy, r)
    ny = _sdf(px, py + e, hx, hy, r) - _sdf(px, py - e, hx, hy, r)
    nl = np.sqrt(nx * nx + ny * ny) + 1e-5
    nx, ny = nx / nl, ny / nl
    depth = np.maximum(-d, 0)
    t = np.clip(depth / bezel, 0, 1)
    hh = 1 - np.sqrt(np.maximum(1 - (1 - t) ** 2, 0))          # convex-lens edge profile
    bx, by = cx + px / mag, cy + py / mag                       # magnified centre
    chans = []
    for ch, k in ((0, 1 - disp), (1, 1.0), (2, 1 + disp)):      # B, G, R (OpenCV order)
        mx = (bx + nx * hh * refr * k).astype(np.float32)
        my = (by + ny * hh * refr * k).astype(np.float32)
        chans.append(cv2.remap(img[:, :, ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    col = np.stack(chans, -1).astype(np.float32)
    col = col * (1 - tint) + 255 * tint
    rim = np.exp(-(depth / (1.7 * s)) ** 2)
    lt = nx * -0.55 + ny * -0.85
    sp = rim * (np.maximum(lt, 0) ** 1.6 + 0.55 * np.maximum(-lt, 0) ** 1.6) * spec
    col += 255 * sp[..., None]
    inner = np.clip(0.5 - d, 0, 1)[..., None]
    sh = (np.exp(-np.maximum(d, 0) / (14 * s)) * 0.5)[..., None] * (1 - inner)
    base = roi.astype(np.float32)
    out = (base * (1 - sh)) * (1 - inner) + col * inner
    res = img.copy()
    res[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    return res


# ---------------------------------------------------------------------------
# GLASS AS A SURFACE (identity codes GL-TEXT, GL-WINDOW, GL-3D, GL-MORPH)
# The glass takes the shape of a mask: a word, a window/card, the silhouette of a 3D object,
# or a morph between shapes. Same optics as the lens, driven by a signed distance field.
# ---------------------------------------------------------------------------
def rrect_mask(W, H, cx, cy, w, h, r):
    """uint8 mask (255 inside) of a rounded rectangle."""
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return ((_sdf(gx - cx, gy - cy, w / 2, h / 2, min(r, w / 2, h / 2)) <= 0) * 255).astype(np.uint8)


def text_mask(W, H, text, font_path, size, cx, cy, rtl=True):
    """uint8 mask of a whole word/line (Arabic RTL via RAQM; never split letters)."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        f = ImageFont.truetype(font_path, size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        f = ImageFont.truetype(font_path, size)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    kw = {"direction": "rtl"} if rtl else {}
    try:
        bb = d.textbbox((0, 0), text, font=f, **kw)
    except Exception:
        bb = d.textbbox((0, 0), text, font=f)
        kw = {}
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), text, font=f, fill=255, **kw)
    return np.array(im)


def mask_sdf(mask):
    """Signed distance field (pixels): negative inside the shape, positive outside."""
    m = (mask > 127).astype(np.uint8)
    out = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    inn = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    return (out - inn).astype(np.float32)


def morph_masks(a, b, t):
    """Morph shape a into shape b (t 0..1): linear mix of the two SDFs. Returns an SDF."""
    t = t * t * (3 - 2 * t)
    sa = a if a.dtype == np.float32 else mask_sdf(a)
    sb = b if b.dtype == np.float32 else mask_sdf(b)
    return sa * (1 - t) + sb * t


def apply_glass(img, shape, s=None, refr=22, bezel=18, disp=0.12, mag=1.0, spec=1.0, tint=0.07,
                blur=1.2, shadow=0.45):
    """Glass surface in the shape of `shape` (uint8 mask or float SDF from morph_masks).
    Convex bezel bends what is behind it, flat middle only blurs a little, thin specular rim, soft shadow."""
    H, W = img.shape[:2]
    if s is None:
        s = W / 393.0
    d = shape if shape.dtype == np.float32 else mask_sdf(shape)
    if shape.shape[:2] != (H, W):
        d = cv2.resize(d, (W, H))
    refr, bezel = refr * s, bezel * s
    ds = cv2.GaussianBlur(d, (0, 0), 1.2 * s)
    nx = cv2.Sobel(ds, cv2.CV_32F, 1, 0, ksize=3)
    ny = cv2.Sobel(ds, cv2.CV_32F, 0, 1, ksize=3)
    nl = np.sqrt(nx * nx + ny * ny) + 1e-5
    nx, ny = nx / nl, ny / nl
    depth = np.maximum(-ds, 0)
    t = np.clip(depth / bezel, 0, 1)
    hh = 1 - np.sqrt(np.maximum(1 - (1 - t) ** 2, 0))
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    bx, by = gx, gy
    if mag != 1.0:
        ys, xs = np.where(d < 0)
        if len(xs):
            ccx, ccy = xs.mean(), ys.mean()
            bx, by = ccx + (gx - ccx) / mag, ccy + (gy - ccy) / mag
    src = cv2.GaussianBlur(img, (0, 0), blur * s) if blur else img
    chans = []
    for ch, k in ((0, 1 - disp), (1, 1.0), (2, 1 + disp)):
        mx = (bx - nx * hh * refr * k).astype(np.float32)
        my = (by - ny * hh * refr * k).astype(np.float32)
        chans.append(cv2.remap(src[:, :, ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    col = np.stack(chans, -1).astype(np.float32)
    col = col * (1 - tint) + 255 * tint
    rim = np.exp(-(depth / (1.7 * s)) ** 2)
    lt = nx * -0.55 + ny * -0.85
    sp = rim * (np.maximum(lt, 0) ** 1.6 + 0.55 * np.maximum(-lt, 0) ** 1.6) * spec
    col += 255 * sp[..., None]
    inner = np.clip(0.5 - ds, 0, 1)[..., None]
    sh = (np.exp(-np.maximum(ds, 0) / (12 * s)) * shadow)[..., None] * (1 - inner)
    base = img.astype(np.float32)
    out = (base * (1 - sh)) * (1 - inner) + col * inner
    return np.clip(out, 0, 255).astype(np.uint8)


class LensMotion:
    """Spring + stretch + press, sub-stepped so it never explodes (dt up to 1/30 is fine)."""

    def __init__(self, x, y, base_w=84, base_h=66, s=1.0):
        self.x, self.y, self.vx, self.vy = float(x), float(y), 0.0, 0.0
        self.tx, self.ty = self.x, self.y
        self.press, self.held, self.s = 0.0, False, s
        self.bw, self.bh = base_w, base_h

    def go(self, x, y, press=False):
        self.tx, self.ty, self.held = float(x), float(y), press

    def step(self, dt):
        k = 900.0 if self.held else 230.0
        c = 2 * math.sqrt(k) * (0.8 if self.held else 0.5)       # <1 damping = small overshoot
        n = max(1, math.ceil(dt / 0.004)); h = dt / n
        for _ in range(n):
            self.vx += (k * (self.tx - self.x) - c * self.vx) * h
            self.vy += (k * (self.ty - self.y) - c * self.vy) * h
            self.x += self.vx * h; self.y += self.vy * h
        self.press += ((1.0 if self.held else 0.0) - self.press) * min(1.0, dt * 14)
        sp = math.hypot(self.vx, self.vy) / self.s               # speed in 393-px units
        st, sq = min(sp * 0.055, 46), min(sp * 0.018, 9)
        z = 1 + 0.14 * self.press
        return self.x, self.y, (self.bw + st) * z * self.s, (self.bh - sq) * z * self.s, self.press


# ------------------------------------------------------------------ demo (tab bar) ----
def _demo(out, W=720, H=1560, fps=30):
    from PIL import Image, ImageDraw, ImageFont
    fd = os.environ.get("FONTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts"))
    fp = lambda n, sz: ImageFont.truetype(os.path.join(fd, n), sz, layout_engine=ImageFont.Layout.RAQM)
    s = W / 393.0
    img = Image.new("RGB", (W, H), (10, 10, 12)); d = ImageDraw.Draw(img)
    names = ["جهة اتصال نموذج ١", "مجموعة نموذج", "جهة اتصال نموذج ٢", "جهة اتصال نموذج ٣", "مجموعة نموذج ٢", "جهة اتصال نموذج ٤", "جهة اتصال نموذج ٥"]
    cols = [(45, 125, 111), (160, 90, 44), (91, 75, 255), (194, 57, 127), (42, 140, 255), (122, 138, 31), (208, 106, 42)]
    f1, f2 = fp("IBMPlexSansArabic-Bold.ttf", int(16 * s)), fp("IBMPlexSansArabic-Regular.ttf", int(13 * s))
    for i in range(9):
        y = int((100 + i * 76) * s); k = i % 7
        d.ellipse([W - 71 * s, y + 11 * s, W - 21 * s, y + 61 * s], fill=cols[k])
        d.text((W - 86 * s, y + 30 * s), names[k], font=f1, fill=(255, 255, 255), anchor="rs", direction="rtl")
        d.text((W - 86 * s, y + 54 * s), "رسالة نموذج للعرض فقط", font=f2, fill=(138, 138, 144), anchor="rs", direction="rtl")
    by = H - (74 + 18) * s
    d.rounded_rectangle([14 * s, by, W - 14 * s, by + 74 * s], radius=37 * s, fill=(28, 28, 31), outline=(60, 60, 66), width=2)
    tabs = ["التحديثات", "المكالمات", "المجتمعات", "المحادثات", "أنت"]
    tx = lambda i: (14 + (393 - 28) * (0.1 + 0.2 * i)) * s
    f3 = fp("IBMPlexSansArabic-Bold.ttf", int(11 * s))
    for i, t in enumerate(tabs):
        cx = tx(i)
        d.ellipse([cx - 13 * s, by + 16 * s, cx + 13 * s, by + 42 * s], outline=(154, 154, 160), width=int(2.3 * s))
        d.text((cx, by + 61 * s), t, font=f3, fill=(154, 154, 160), anchor="ms", direction="rtl")
    base = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    ty = by + 34 * s
    m = LensMotion(tx(3), ty, s=s)
    plan = [(0.5, 3, False), (0.6, 3, True), (1.4, 1, True), (2.0, 1, False), (2.9, 4, False), (3.9, 0, True), (4.5, 0, False), (6.0, 2, False)]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(6.8 * fps); j = 0
    for f in range(n):
        t = f / fps
        while j < len(plan) and t >= plan[j][0]:
            m.go(tx(plan[j][1]), ty, plan[j][2]); j += 1
        x, y, w, h, pr = m.step(1 / fps)
        p.stdin.write(apply_lens(base, x, y, w, h, s=s, press=pr).tobytes())
    p.stdin.close(); p.wait()
    print("wrote", out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        _demo(sys.argv[2] if len(sys.argv) > 2 else "lens_demo.mp4")
    else:
        print(__doc__)
