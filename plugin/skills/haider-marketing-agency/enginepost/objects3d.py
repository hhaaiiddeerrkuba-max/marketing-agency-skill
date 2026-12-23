"""objects3d — realistic 3D objects for static posts, drawn per pixel (no 3D engine needed).

Every object returns a sprite (rgb, alpha) at the post's internal resolution;
place it with  post.put(sprite, cx, cy, shadow={...}).
Sizes are in OUTPUT pixels. Colours are names from the card ('primary', 'accent'...)
or hex codes.

How the realism works (keep it when adding objects):
  normals  : sphere / ellipsoid (analytic), inflate(mask) (any 2D shape becomes a
             puffy 3D body: star, heart, letters, icons), revolve(profile) (bottles,
             jars, cups), flat faces for boxes.
  shading  : key light top-left, warm bounce from below, Fresnel rim, a horizon
             environment reflection, a soft window reflection with panes, a tiny
             pin highlight, ambient occlusion near contact edges.
  materials: gloss, matte, satin, metal, glitter, clay, plastic, ice, paper.
Add a new object as a function here and a line in OBJECTS at the bottom.
"""
import math
import numpy as np, cv2

try:
    import cairocffi as cairo
except ImportError:  # pragma: no cover
    cairo = None

L_KEY = np.array([-0.45, -0.6, 0.66], np.float32); L_KEY /= np.linalg.norm(L_KEY)
H_KEY = L_KEY + np.array([0, 0, 1], np.float32); H_KEY /= np.linalg.norm(H_KEY)
WHITE = np.ones(3, np.float32)


def _c(post, c):
    return post.col(c)


# ------------------------------------------------------------------ normals
def sphere_n(n, rx=1.0, ry=1.0):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = (xx - n / 2 + .5) / (n / 2 - 2) / rx
    v = (yy - n / 2 + .5) / (n / 2 - 2) / ry
    d2 = u * u + v * v
    rr = (n / 2 - 2) * min(rx, ry)
    cov = np.clip((1 - np.sqrt(d2)) * rr + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    return u, v, nz, cov


def inflate(alpha, radius=None, round_=True):
    """2D mask -> puffy normals. radius = bevel width in px (None = fully round)."""
    m = (alpha > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5).astype(np.float32)
    R = float(d.max()) if radius is None else float(radius)
    R = max(R, 1.0)
    t = np.clip(d / R, 0, 1)
    h = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * R if round_ else t * R
    h = cv2.GaussianBlur(h, (0, 0), max(R * 0.08, 0.8))
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8
    gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    nz = np.ones_like(h)
    l = np.sqrt(gx * gx + gy * gy + 1)
    return -gx / l, -gy / l, nz / l


def revolve(n, profile, top=0.06, bottom=0.96):
    """profile(t) -> radius 0..1 for t 0..1 down the object. Returns u, v, nx, ny, nz, cov."""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    t = (yy / n - top) / (bottom - top)
    tt = np.clip(t, 0, 1)
    r = profile(tt) * (n / 2 - 2)
    dr = (profile(np.clip(tt + 0.005, 0, 1)) - profile(np.clip(tt - 0.005, 0, 1))) / 0.01 * (n / 2 - 2) / ((bottom - top) * n)
    x = xx - n / 2 + .5
    inside = (t >= 0) & (t <= 1) & (np.abs(x) < r)
    q = np.clip(x / np.maximum(r, 1e-3), -1, 1)
    nzz = np.sqrt(np.clip(1 - q * q, 0, 1))
    nx, ny, nz = q, -dr * nzz, nzz
    l = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    cov = np.clip((r - np.abs(x)) + 0.5, 0, 1) * inside
    edge_t = np.clip(np.minimum(t, 1 - t) * n * (bottom - top) + 0.5, 0, 1)
    return q, t, nx / l, ny / l, nz / l, cov * edge_t


# ------------------------------------------------------------------ shading
def shade(nx, ny, nz, base, mat='gloss', rng=None, env_low=None, env_high=None, sheen=None):
    rng = rng or np.random.default_rng(1)
    base = np.asarray(base, np.float32)
    ndl = np.clip(nx * L_KEY[0] + ny * L_KEY[1] + nz * L_KEY[2], 0, 1)
    ndh = np.clip(nx * H_KEY[0] + ny * H_KEY[1] + nz * H_KEY[2], 0, 1)
    bounce = np.clip(ny * 0.8 + nz * 0.2, 0, 1)
    lo = np.array([0.22, 0.17, 0.16], np.float32) if env_low is None else env_low
    hi = np.array([1.0, 0.97, 0.93], np.float32) if env_high is None else env_high
    Rx, Ry, Rz = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1
    hor = np.clip(0.5 - Ry * 1.2, 0, 1)[..., None]
    env = lo * (1 - hor) + hi * hor
    fres = (0.04 + 0.96 * (1 - np.clip(nz, 0, 1)) ** 4)[..., None]
    diff = base * (0.2 + 0.92 * ndl[..., None]) + base * 0.25 * bounce[..., None]
    if mat in ('gloss', 'plastic'):
        k = 0.05 + 0.8 * fres if mat == 'gloss' else 0.04 + 0.5 * fres
        col = diff * (1 - k) + env * k
        wx, wy = (Rx + 0.52) / 0.26, (Ry + 0.58) / 0.22
        win = np.clip(1.6 - np.maximum(np.abs(wx), np.abs(wy)) * 1.6, 0, 1) ** 1.5
        pane = np.clip(np.minimum(np.abs(wx), np.abs(wy)) * 14, 0, 1)
        win = win * (0.35 + 0.65 * pane) * (Rz > -0.2) * (0.95 if mat == 'gloss' else 0.55)
        col = col + win[..., None] + (ndh ** 220 * 1.1)[..., None]
        col = col + (np.clip(nx * 0.5 + ny * 0.62 + nz * 0.6, 0, 1) ** 6 * 0.16)[..., None] * [1, .85, .7]
    elif mat == 'metal':
        envm = env * (0.35 + 0.9 * base)
        col = base * 0.25 * (0.3 + ndl[..., None]) + envm * (0.55 + 0.45 * ndl[..., None])
        col = col + (ndh ** 60 * 0.9)[..., None] * (0.6 + 0.4 * base) + (ndh ** 400 * 0.8)[..., None]
        band = np.exp(-((Ry + 0.15) / 0.12) ** 2)[..., None]
        col = col * (1 - 0.35 * band)
    elif mat == 'glitter':
        noise = cv2.GaussianBlur(rng.random(nx.shape).astype(np.float32), (0, 0), 0.6)
        col = diff * (0.82 + 0.36 * noise[..., None])
        sp = rng.random(nx.shape) > 0.985
        spark = cv2.GaussianBlur((sp * rng.random(nx.shape) * (0.4 + ndl)).astype(np.float32), (0, 0), 0.7) * 6
        col = col + np.clip(spark, 0, 1.4)[..., None] * [1, .95, .85]
        k = 0.06 + 0.3 * fres
        col = col * (1 - k) + env * k + (ndh ** 18 * 0.5)[..., None]
    elif mat == 'clay':
        wrap = np.clip((nx * L_KEY[0] + ny * L_KEY[1] + nz * L_KEY[2] + 0.35) / 1.35, 0, 1)
        col = base * (0.32 + 0.78 * wrap[..., None]) + base * 0.18 * bounce[..., None]
        col = col + (ndh ** 14 * 0.16)[..., None] + fres * 0.12
    elif mat == 'satin' or mat == 'matte':
        col = diff + ((1 - nz) ** 2.2)[..., None] * (0.25 if mat == 'satin' else 0.1) * (base * 0.5 + 0.5)
        col = col + (ndh ** (10 if mat == 'satin' else 6) * (0.28 if mat == 'satin' else 0.08))[..., None]
    elif mat == 'ice':
        col = base * (0.62 + 0.4 * ndl[..., None]) + env * 0.3 * (0.5 + 0.5 * fres) + (ndh ** 80 * 0.9)[..., None]
        col = col + fres * 0.35
    elif mat == 'paper':
        noise = cv2.GaussianBlur(rng.random(nx.shape).astype(np.float32), (0, 0), 1.0)
        col = diff * (0.96 + 0.08 * noise[..., None])
    else:
        col = diff
    return np.clip(col, 0, 1.2).astype(np.float32)


def _ao_edge(alpha, r):
    m = (alpha > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    return np.clip(d / max(r, 1), 0, 1)


def _sprite_ctx(n_w, n_h):
    s = cairo.ImageSurface(cairo.FORMAT_A8, n_w, n_h)
    return s, cairo.Context(s)


def _amask(n_w, n_h, draw):
    s, c = _sprite_ctx(n_w, n_h)
    draw(c)
    s.flush()
    return np.frombuffer(s.get_data(), np.uint8).reshape(n_h, s.get_stride())[:, :n_w].astype(np.float32) / 255


def _comp(dst, a_dst, rgb, a, x=0, y=0):
    h, w = a.shape
    if np.ndim(rgb) == 1:
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), (h, w, 3))
    H, W = a_dst.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    aa = a[y0 - y:y1 - y, x0 - x:x1 - x, None]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - aa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * aa
    a_dst[y0:y1, x0:x1] = a_dst[y0:y1, x0:x1] + aa[..., 0] * (1 - a_dst[y0:y1, x0:x1])


def puffy(post, s, draw, color, mat='clay', bevel=None, w=None, h=None, seed=1):
    """any cairo shape (drawn in a 0..1 box) -> puffy 3D sprite of size s (output px)."""
    K = post.K
    W_, H_ = int((w or s) * K), int((h or s) * K)
    a = _amask(W_, H_, lambda c: (c.scale(W_, H_), draw(c)))
    nx, ny, nz = inflate(a, None if bevel is None else bevel * K)
    rgb = shade(nx, ny, nz, _c(post, color), mat, np.random.default_rng(seed))
    ao = _ao_edge(a, 3 * K)
    rgb = rgb * (0.85 + 0.15 * ao[..., None])
    return rgb, a


# ------------------------------------------------------------------ occasions
def bauble(post, s, color='primary', mat='gloss', band='accent', cap='#C9A04A', seed=1):
    """Christmas tree ball with gold cap and loop (no string; draw the string on the canvas)."""
    K = post.K
    n = int(s * K)
    u, v, nz, cov = sphere_n(n)
    rng = np.random.default_rng(seed)
    rgb = shade(u, v, nz, _c(post, color), mat, rng)
    if band is not None:
        a = math.radians(18)
        ly = v * math.cos(a) - nz * math.sin(a)
        ndl = np.clip(u * L_KEY[0] + v * L_KEY[1] + nz * L_KEY[2], 0, 1)
        bm = np.clip(np.clip(1 - np.abs(ly + 0.05) / 0.07, 0, 1) ** 0.6 * (nz > 0) * 1.3, 0, 1)
        bc = _c(post, band) * (0.35 + 0.9 * ndl[..., None]) * (0.75 + 0.5 * rng.random(u.shape)[..., None])
        bc = bc + (rng.random(u.shape) > 0.93)[..., None] * 0.55 * ndl[..., None]
        rgb = rgb * (1 - bm[..., None]) + bc * bm[..., None]
    rgb *= (0.65 + 0.35 * np.clip((v + 0.82) / 0.25, 0, 1))[..., None]
    # cap
    H = int(n * 1.22)
    out = np.zeros((H, n, 3), np.float32); al = np.zeros((H, n), np.float32)
    off = H - n
    _comp(out, al, rgb, cov, 0, off)
    cw, ch = int(n * 0.22), int(n * 0.12)
    cap_rgb, cap_a = cylinder(post, cw / K, ch / K, cap, 'metal')
    _comp(out, al, cap_rgb, cap_a, n // 2 - cw // 2, off - int(ch * 0.8))
    ring = _amask(n, H, lambda c: (c.set_line_width(max(2.2 * K, n * 0.012)), c.arc(n / 2, off - ch * 0.95, ch * 0.42, 0, 2 * math.pi), c.stroke()))
    _comp(out, al, np.broadcast_to(_c(post, cap) * 0.85, out.shape).copy(), ring)
    return out, al


def cylinder(post, w, h, color, mat='metal', ridges=9):
    K = post.K
    W_, H_ = max(int(w * K), 4), max(int(h * K), 4)
    xx = np.linspace(-1, 1, W_, dtype=np.float32)[None, :].repeat(H_, 0)
    nz = np.sqrt(np.clip(1 - xx * xx, 0, 1))
    ny = np.zeros_like(xx)
    rgb = shade(xx, ny, nz, _c(post, color), mat)
    if ridges:
        rid = 0.85 + 0.15 * np.cos(np.arcsin(np.clip(xx, -1, 1)) * ridges * 2)
        rgb[int(H_ * 0.4):] *= rid[int(H_ * 0.4):, :, None]
    a = _amask(W_, H_, lambda c: (_rr(c, 0, 0, W_, H_, min(W_, H_) * 0.18), c.fill()))
    rgb[: max(2, int(H_ * 0.12))] = np.minimum(rgb[: max(2, int(H_ * 0.12))] * 1.25, 1.2)
    return rgb, a


def _rr(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def star(post, s, color='#E8B84A', mat='metal', points=5, inner=0.45, bevel=None):
    def d(c):
        for i in range(points * 2):
            ang = -math.pi / 2 + i * math.pi / points
            r = 0.48 if i % 2 == 0 else 0.48 * inner
            x, y = 0.5 + r * math.cos(ang), 0.53 + r * math.sin(ang)
            (c.move_to if i == 0 else c.line_to)(x, y)
        c.close_path(); c.fill()
    return puffy(post, s, d, color, mat, bevel)


def heart(post, s, color='#E0405E', mat='gloss'):
    def d(c):
        c.move_to(0.5, 0.9)
        c.curve_to(0.05, 0.6, 0.0, 0.3, 0.2, 0.17); c.curve_to(0.35, 0.07, 0.48, 0.18, 0.5, 0.3)
        c.curve_to(0.52, 0.18, 0.65, 0.07, 0.8, 0.17); c.curve_to(1.0, 0.3, 0.95, 0.6, 0.5, 0.9)
        c.close_path(); c.fill()
    return puffy(post, s, d, color, mat)


def check(post, s, color='highlight', mat='clay'):
    def d(c):
        c.set_line_width(0.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(0.18, 0.52); c.line_to(0.42, 0.75); c.line_to(0.84, 0.28); c.stroke()
    return puffy(post, s, d, color, mat)


def arrow(post, s, color='primary', mat='clay'):
    def d(c):
        c.move_to(0.08, 0.42); c.line_to(0.56, 0.42); c.line_to(0.56, 0.22); c.line_to(0.94, 0.5)
        c.line_to(0.56, 0.78); c.line_to(0.56, 0.58); c.line_to(0.08, 0.58); c.close_path(); c.fill()
    return puffy(post, s, d, color, mat, bevel=s * 0.07)


def cursor(post, s, color='surface', mat='plastic'):
    def d(c):
        c.move_to(0.22, 0.08); c.line_to(0.22, 0.82); c.line_to(0.4, 0.66); c.line_to(0.52, 0.94)
        c.line_to(0.64, 0.89); c.line_to(0.52, 0.62); c.line_to(0.76, 0.62); c.close_path(); c.fill()
    rgb, a = puffy(post, s, d, color, mat, bevel=s * 0.05)
    # dark outline like a real pointer
    K = post.K
    edge = a - cv2.erode((a > 0.5).astype(np.uint8), np.ones((max(2, int(2.5 * K)),) * 2, np.uint8)).astype(np.float32)
    rgb = rgb * (1 - np.clip(edge, 0, 1)[..., None] * 0.9) + _c(post, 'ink') * np.clip(edge, 0, 1)[..., None] * 0.9
    return rgb, a


def chat(post, s, color='secondary', mat='clay'):
    def d(c):
        _rr(c, 0.06, 0.12, 0.88, 0.6, 0.2); c.fill()
        c.move_to(0.25, 0.68); c.line_to(0.2, 0.92); c.line_to(0.45, 0.7); c.close_path(); c.fill()
    rgb, a = puffy(post, s, d, color, mat, bevel=s * 0.12)
    K = post.K; n = rgb.shape[0]
    for i in range(3):
        dot = _amask(rgb.shape[1], n, lambda c, i=i: (c.arc((0.32 + i * 0.18) * rgb.shape[1], 0.42 * n, 0.045 * n, 0, 2 * math.pi), c.fill()))
        rgb = rgb * (1 - dot[..., None]) + WHITE * 0.96 * dot[..., None]
    return rgb, a


def bell(post, s, color='#E8B84A', mat='metal'):
    def d(c):
        c.move_to(0.5, 0.12)
        c.curve_to(0.74, 0.12, 0.78, 0.4, 0.8, 0.58); c.curve_to(0.82, 0.7, 0.92, 0.74, 0.92, 0.8)
        c.line_to(0.08, 0.8); c.curve_to(0.08, 0.74, 0.18, 0.7, 0.2, 0.58); c.curve_to(0.22, 0.4, 0.26, 0.12, 0.5, 0.12)
        c.close_path(); c.fill(); c.arc(0.5, 0.86, 0.08, 0, 2 * math.pi); c.fill(); c.arc(0.5, 0.1, 0.05, 0, 2 * math.pi); c.fill()
    return puffy(post, s, d, color, mat)


def pin(post, s, color='#E0405E', mat='gloss'):
    def d(c):
        c.move_to(0.5, 0.95); c.curve_to(0.2, 0.6, 0.14, 0.5, 0.14, 0.38); c.arc(0.5, 0.38, 0.36, math.pi, 0)
        c.curve_to(0.86, 0.5, 0.8, 0.6, 0.5, 0.95); c.close_path(); c.fill()
    rgb, a = puffy(post, s, d, color, mat)
    n = a.shape[0]
    hole = _amask(a.shape[1], n, lambda c: (c.arc(0.5 * a.shape[1], 0.38 * n, 0.13 * n, 0, 2 * math.pi), c.fill()))
    rgb = rgb * (1 - hole[..., None]) + WHITE * 0.97 * hole[..., None]
    return rgb, a


def crescent(post, s, color='#E8B84A', mat='metal'):
    def d(c):
        c.arc(0.5, 0.5, 0.42, 0, 2 * math.pi); c.fill()
        c.set_operator(cairo.OPERATOR_CLEAR); c.arc(0.66, 0.4, 0.36, 0, 2 * math.pi); c.fill()
    return puffy(post, s, d, color, mat)


def snowflake(post, s, color='#EAF4FF', mat='ice'):
    def d(c):
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(0.07)
        for k in range(6):
            a = k * math.pi / 3
            ca, sa = math.cos(a), math.sin(a)
            c.move_to(0.5, 0.5); c.line_to(0.5 + 0.44 * ca, 0.5 + 0.44 * sa)
            for t, L in ((0.22, 0.12), (0.34, 0.08)):
                px, py = 0.5 + t * ca, 0.5 + t * sa
                for sg in (-1, 1):
                    b = a + sg * math.pi / 4
                    c.move_to(px, py); c.line_to(px + L * math.cos(b), py + L * math.sin(b))
        c.stroke(); c.arc(0.5, 0.5, 0.08, 0, 2 * math.pi); c.fill()
    return puffy(post, s, d, color, mat)


def balloon(post, s, color='#E0405E', mat='gloss'):
    K = post.K
    n = int(s * K)
    u, v, nz, cov = sphere_n(n, 0.82, 1.0)
    rgb = shade(u, v, nz, _c(post, color), mat)
    H = int(n * 1.12)
    out = np.zeros((H, n, 3), np.float32); al = np.zeros((H, n), np.float32)
    _comp(out, al, rgb, cov)
    knot = _amask(n, H, lambda c: (c.move_to(n * .44, n * 1.04), c.line_to(n * .56, n * 1.04), c.line_to(n * .5, n * .97), c.close_path(), c.fill()))
    _comp(out, al, np.broadcast_to(_c(post, color) * 0.7, out.shape).copy(), knot)
    return out, al


def lantern(post, s, frame='#C9A04A', glow='#FFC86B'):
    """Ramadan lantern (فانوس): metal frame, glowing coloured glass, dome and ring."""
    K = post.K
    w, h = int(s * 0.62 * K), int(s * K)
    out = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.float32)
    body = _amask(w, h, lambda c: (c.scale(w, h), c.move_to(.2, .3), c.line_to(.8, .3), c.line_to(.9, .62), c.line_to(.7, .84), c.line_to(.3, .84), c.line_to(.1, .62), c.close_path(), c.fill()))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((xx - w / 2) / (w * .28)) ** 2 + ((yy - h * .58) / (h * .2)) ** 2))
    glass = _c(post, glow) * (0.55 + 0.75 * g[..., None])
    _comp(out, al, np.clip(glass, 0, 1.3), body)
    # frame drawn as strokes then inflated
    fa = _amask(w, h, lambda c: (c.scale(w, h), c.set_line_width(.035), c.move_to(.2, .3), c.line_to(.8, .3), c.line_to(.9, .62),
                                 c.line_to(.7, .84), c.line_to(.3, .84), c.line_to(.1, .62), c.close_path(), c.stroke(),
                                 c.move_to(.5, .3), c.line_to(.5, .84), c.stroke(), c.move_to(.1, .62), c.line_to(.9, .62), c.stroke(),
                                 c.move_to(.2, .3), c.curve_to(.25, .12, .75, .12, .8, .3), c.close_path(), c.fill(),
                                 c.rectangle(.25, .84, .5, .06), c.fill(), c.arc(.5, .07, .045, 0, 2 * math.pi), c.set_line_width(.025), c.stroke()))
    nx, ny, nz = inflate(fa, 3 * K)
    _comp(out, al, shade(nx, ny, nz, _c(post, frame), 'metal'), fa)
    return out, al


def gift(post, s, color='primary', ribbon='accent', mat='satin'):
    """gift box in 3/4 view with ribbon and a puffy bow."""
    K = post.K
    n = int(s * K)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    base = _c(post, color); rb = _c(post, ribbon)
    # faces: front-left, front-right, top (isometric-ish)
    P = lambda pts: _amask(n, n, lambda c: (c.scale(n, n), c.move_to(*pts[0]), [c.line_to(*p) for p in pts[1:]], c.close_path(), c.fill()))
    top = [(.5, .3), (.92, .42), (.5, .54), (.08, .42)]
    left = [(.08, .42), (.5, .54), (.5, .96), (.08, .84)]
    right = [(.5, .54), (.92, .42), (.92, .84), (.5, .96)]
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    for pts, k, grad in ((left, 0.78, (xx - .08) * 0.25), (right, 0.58, -(xx - .5) * 0.2), (top, 1.08, -(yy - .3) * 0.3)):
        m = P(pts)
        col = base * (k + grad[..., None]) * (0.97 + 0.03 * np.random.default_rng(3).random((n, n, 1)))
        _comp(out, al, np.clip(col, 0, 1.2), m)
    # ribbons
    for pts, k in (([(.27, .36), (.33, .34), (.75, .48), (.69, .5)], 1.1), ([(.69, .36), (.75, .38), (.31, .5), (.27, .48)], 1.1),
                   ([(.26, .48), (.32, .5), (.32, .91), (.26, .89)], 0.8), ([(.68, .5), (.74, .48), (.74, .89), (.68, .91)], 0.62)):
        m = P(pts)
        sh = 0.92 + 0.12 * np.sin(yy * 40)[..., None]
        _comp(out, al, np.clip(rb * k * sh + 0.06, 0, 1.2), m)
    # edge highlights
    edge = _amask(n, n, lambda c: (c.scale(n, n), c.set_line_width(.006), c.move_to(.08, .42), c.line_to(.5, .54), c.line_to(.92, .42), c.move_to(.5, .54), c.line_to(.5, .96), c.stroke()))
    _comp(out, al, np.broadcast_to(WHITE, out.shape).copy(), edge * 0.35)
    # bow: two puffy loops + knot
    for sg in (-1, 1):
        lp = _amask(n, n, lambda c, sg=sg: (c.scale(n, n), c.move_to(.5, .38), c.curve_to(.5 + sg * .08, .18, .5 + sg * .3, .16, .5 + sg * .24, .33),
                                            c.curve_to(.5 + sg * .2, .4, .5 + sg * .08, .42, .5, .38), c.close_path(), c.fill()))
        nx, ny, nz = inflate(lp)
        _comp(out, al, shade(nx, ny, nz, rb, 'satin'), lp)
    kn = _amask(n, n, lambda c: (c.scale(n, n), c.arc(.5, .38, .045, 0, 2 * math.pi), c.fill()))
    nx, ny, nz = inflate(kn)
    _comp(out, al, shade(nx, ny, nz, rb * 0.9, 'satin'), kn)
    return out, al


def confetti(post, s, colors=('primary', 'secondary', 'accent', 'highlight'), count=26, seed=4):
    """3D confetti curls and pieces (each a twisted ribbon with shading)."""
    K = post.K
    n = int(s * K)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    rng = np.random.default_rng(seed)
    for i in range(count):
        cx, cy = rng.uniform(.1, .9) * n, rng.uniform(.1, .9) * n
        L, w = rng.uniform(.06, .14) * n, rng.uniform(.015, .03) * n
        ang = rng.uniform(0, math.pi)
        col = _c(post, colors[i % len(colors)])
        m = _amask(n, n, lambda c: (c.translate(cx, cy), c.rotate(ang), c.set_line_width(w), c.set_line_cap(cairo.LINE_CAP_ROUND),
                                    c.move_to(-L / 2, 0), c.curve_to(-L / 6, -L * .35, L / 6, L * .35, L / 2, 0), c.stroke()))
        tw = 0.7 + 0.5 * np.abs(np.sin(np.linspace(0, 6, n)))[None, :]
        _comp(out, al, np.clip(col * tw[..., None] + 0.05, 0, 1.2), m)
    return out, al


# ------------------------------------------------------------------ products
def bottle(post, s, color='#2E8A57', mat='gloss', cap='ink', label='surface', label_text=None):
    K = post.K
    n = int(s * K)
    prof = lambda t: np.where(t < 0.12, 0.16, np.where(t < 0.3, 0.16 + (t - 0.12) / 0.18 * 0.28, 0.44 - np.clip((t - 0.93) / 0.07, 0, 1) * 0.04))
    u, t, nx, ny, nz, cov = revolve(n, prof, top=0.1, bottom=0.97)
    rgb = shade(nx, ny, nz, _c(post, color), mat)
    lab = ((t > 0.48) & (t < 0.8)).astype(np.float32) * cov
    if label is not None:
        lrgb = shade(nx, ny * 0, nz, _c(post, label), 'paper')
        rgb = rgb * (1 - lab[..., None]) + lrgb * lab[..., None]
    capm = ((t >= -0.02) & (t < 0.12)).astype(np.float32)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    _comp(out, al, rgb, cov)
    cr, ca = cylinder(post, s * 0.2, s * 0.1, cap, 'plastic', ridges=14)
    _comp(out, al, cr, ca, n // 2 - cr.shape[1] // 2, int(n * 0.04))
    return out, al


def jar(post, s, color='surface', lid='accent', mat='plastic'):
    K = post.K
    n = int(s * K)
    prof = lambda t: 0.46 - 0.04 * (1 - np.sin(np.clip(t, 0, 1) * math.pi))
    u, t, nx, ny, nz, cov = revolve(n, prof, top=0.3, bottom=0.95)
    rgb = shade(nx, ny, nz, _c(post, color), mat)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    _comp(out, al, rgb, cov)
    cr, ca = cylinder(post, s * 0.5, s * 0.16, lid, 'plastic', ridges=24)
    _comp(out, al, cr, ca, n // 2 - cr.shape[1] // 2, int(n * 0.17))
    return out, al


def tube(post, s, color='surface', cap='primary', mat='plastic'):
    K = post.K
    w, h = int(s * 0.42 * K), int(s * K)
    a = _amask(w, h, lambda c: (c.scale(w, h), c.move_to(.04, .06), c.line_to(.96, .06), c.line_to(.82, .78), c.line_to(.18, .78), c.close_path(), c.fill()))
    nx, ny, nz = inflate(a, w * 0.35)
    rgb = shade(nx, ny, nz, _c(post, color), mat)
    crimp = (np.arange(h)[:, None] < h * 0.09).astype(np.float32) * a
    rgb = rgb * (1 - 0.2 * crimp[..., None] * (np.sin(np.arange(w) * 0.6 / post.K)[None, :, None] > 0))
    out = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.float32)
    _comp(out, al, rgb, a)
    cr, ca = cylinder(post, s * 0.26, s * 0.2, cap, 'plastic', ridges=18)
    _comp(out, al, cr, ca, w // 2 - cr.shape[1] // 2, int(h * 0.77))
    return out, al


def bag(post, s, color='accent', mat='paper'):
    K = post.K
    n = int(s * K)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    base = _c(post, color)
    P = lambda pts: _amask(n, n, lambda c: (c.scale(n, n), c.move_to(*pts[0]), [c.line_to(*p) for p in pts[1:]], c.close_path(), c.fill()))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    side = P([(.68, .3), (.84, .26), (.84, .9), (.68, .96)])
    front = P([(.14, .3), (.68, .3), (.68, .96), (.14, .96)])
    _comp(out, al, np.clip(base * (0.62 + (yy[..., None] - .3) * 0.1), 0, 1), side)
    _comp(out, al, np.clip(base * (0.95 - (xx[..., None] - .14) * 0.15 - (yy[..., None] - .3) * 0.08), 0, 1), front)
    fold = P([(.14, .3), (.68, .3), (.68, .36), (.14, .36)])
    _comp(out, al, np.clip(base * 0.82, 0, 1), fold * 0.6)
    for x0 in (.3, .5):
        h_ = _amask(n, n, lambda c, x0=x0: (c.scale(n, n), c.set_line_width(.022), c.set_line_cap(cairo.LINE_CAP_ROUND), c.move_to(x0, .33), c.curve_to(x0, .08, x0 + .12, .08, x0 + .12, .33), c.stroke()))
        nx, ny, nz = inflate(h_)
        _comp(out, al, shade(nx, ny, nz, _c(post, 'ink') * 0.8 + 0.1, 'satin'), h_)
    return out, al


def card3d(post, s, color='ink', accent='accent'):
    """bank-style card / gift card with chip, sheen and thickness."""
    K = post.K
    w, h = int(s * K), int(s * 0.63 * K)
    a = _amask(w, h + int(3 * K), lambda c: (_rr(c, 0, 0, w, h, h * 0.09), c.fill()))
    out = np.zeros((h + int(3 * K), w, 3), np.float32); al = np.zeros_like(a)
    thick = _amask(w, h + int(3 * K), lambda c: (_rr(c, 0, 3 * K, w, h, h * 0.09), c.fill()))
    _comp(out, al, np.broadcast_to(_c(post, color) * 0.6, out.shape).copy(), thick)
    yy, xx = np.mgrid[0:a.shape[0], 0:w].astype(np.float32)
    base = _c(post, color)
    g = base * (0.9 + 0.25 * (1 - yy / h)[..., None]) + _c(post, accent) * 0.25 * np.clip(1 - np.hypot(xx - w, yy) / (w * 0.8), 0, 1)[..., None]
    sheen = np.exp(-(((xx - yy * 1.4) - w * 0.35) / (w * 0.08)) ** 2)[..., None] * 0.18
    _comp(out, al, np.clip(g + sheen, 0, 1.2), a)
    chip = _amask(w, a.shape[0], lambda c: (_rr(c, w * .1, h * .36, w * .14, h * .22, h * .03), c.fill()))
    nx, ny, nz = inflate(chip, 2 * K)
    _comp(out, al, shade(nx, ny, nz, np.array([.85, .7, .35], np.float32), 'metal'), chip)
    return out, al


def cup(post, s, color='surface', sleeve='primary', lid='ink'):
    K = post.K
    n = int(s * K)
    prof = lambda t: 0.36 + 0.08 * (1 - t)
    u, t, nx, ny, nz, cov = revolve(n, prof, top=0.16, bottom=0.97)
    rgb = shade(nx, ny, nz, _c(post, color), 'matte')
    sl = ((t > 0.35) & (t < 0.7)).astype(np.float32)
    rgb = rgb * (1 - sl[..., None]) + shade(nx, ny, nz, _c(post, sleeve), 'paper') * sl[..., None]
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    _comp(out, al, rgb, cov)
    cr, ca = cylinder(post, s * 0.47, s * 0.07, lid, 'plastic', ridges=0)
    _comp(out, al, cr, ca, n // 2 - cr.shape[1] // 2, int(n * 0.11))
    return out, al


def phone(post, s, screen=None, color='ink'):
    """phone body with metal rim, glass glare; screen = (rgb, a) sprite or None (gradient UI)."""
    K = post.K
    w, h = int(s * 0.5 * K), int(s * K)
    out = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.float32)
    body = _amask(w, h, lambda c: (_rr(c, 0, 0, w, h, w * 0.16), c.fill()))
    nx, ny, nz = inflate(body, 3 * K)
    _comp(out, al, shade(nx, ny, nz, _c(post, color) * 0.7 + 0.08, 'metal'), body)
    sx, sy, sw, sh = int(w * .05), int(h * .025), int(w * .9), int(h * .95)
    scr = _amask(w, h, lambda c: (_rr(c, sx, sy, sw, sh, w * 0.12), c.fill()))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if screen is None:
        g = _c(post, 'primary') * (1 - yy / h)[..., None] + _c(post, 'secondary') * (yy / h)[..., None]
        for i in range(4):
            card = _amask(w, h, lambda c, i=i: (_rr(c, w * .14, h * (.22 + i * .17), w * .72, h * .12, w * .05), c.fill()))
            g = g * (1 - card[..., None] * 0.85) + WHITE * card[..., None] * 0.85
        _comp(out, al, g, scr)
    else:
        rgb, a = screen
        rgb = cv2.resize(rgb, (sw, sh)); a = cv2.resize(a, (sw, sh))
        tmp = np.zeros_like(out); tmp[sy:sy + sh, sx:sx + sw] = rgb
        _comp(out, al, tmp, scr)
    isl = _amask(w, h, lambda c: (_rr(c, w * .36, h * .035, w * .28, h * .03, h * .015), c.fill()))
    _comp(out, al, np.zeros_like(out), isl)
    glare = np.clip((xx / w * 0.6 - yy / h + 0.15) * 3, 0, 1) * np.clip((yy / h - xx / w * 0.6 + 0.02) * 6, 0, 1) * 0 + \
        np.clip(1 - np.abs((xx / w) * 0.9 + (yy / h) - 0.55) / 0.18, 0, 1) * 0.12
    _comp(out, al, np.broadcast_to(WHITE, out.shape).copy(), scr * glare)
    return out, al


def calendar(post, s, color='surface', head='#E0405E', day='12', font='Tajawal-ExtraBold'):
    K = post.K
    n = int(s * K)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    body = _amask(n, n, lambda c: (_rr(c, n * .08, n * .14, n * .84, n * .78, n * .14), c.fill()))
    nx, ny, nz = inflate(body, n * .06)
    _comp(out, al, shade(nx, ny, nz, _c(post, color), 'clay'), body)
    top = _amask(n, n, lambda c: (_rr(c, n * .08, n * .14, n * .84, n * .26, n * .14), c.rectangle(n * .08, n * .3, n * .84, n * .1), c.fill()))
    top = top * body
    _comp(out, al, shade(nx, ny, nz, _c(post, head), 'clay'), top)
    for x in (.32, .68):
        r = _amask(n, n, lambda c, x=x: (_rr(c, n * (x - .035), n * .05, n * .07, n * .18, n * .035), c.fill()))
        nx2, ny2, nz2 = inflate(r)
        _comp(out, al, shade(nx2, ny2, nz2, np.array([.75, .75, .8], np.float32), 'metal'), r)
    t = post.text_mask(day, font, s * 0.34, rtl=False)
    th, tw = t.shape
    tmp = np.zeros((n, n), np.float32)
    y0, x0 = int(n * .64 - th / 2), int(n / 2 - tw / 2)
    tmp[max(y0, 0):y0 + th, max(x0, 0):x0 + tw] = t[:min(th, n - y0), :min(tw, n - x0)]
    _comp(out, al, np.broadcast_to(_c(post, 'ink'), out.shape).copy(), tmp)
    return out, al


# ------------------------------------------------------------------ glass & clay shapes
def ball(post, s, color='primary', mat='clay', squash=1.0, seed=1):
    K = post.K
    n = int(s * K)
    u, v, nz, cov = sphere_n(n, 1.0, squash)
    return shade(u, v, nz, _c(post, color), mat, np.random.default_rng(seed)), cov


def torus(post, s, color='accent', mat='clay', thick=0.32, tilt=0.55):
    def d(c):
        c.translate(.5, .5); c.scale(1, tilt); c.set_line_width(thick * 0.5 / tilt * tilt); c.arc(0, 0, 0.5 - thick * 0.25, 0, 2 * math.pi); c.stroke()
    return puffy(post, s, d, color, mat)


def pill(post, s, c1='primary', c2='surface', mat='gloss', angle=-35):
    K = post.K
    n = int(s * K)
    a1 = _amask(n, n, lambda c: (c.translate(n / 2, n / 2), c.rotate(math.radians(angle)), _rr(c, -n * .42, -n * .15, n * .84, n * .3, n * .15), c.fill()))
    half = _amask(n, n, lambda c: (c.translate(n / 2, n / 2), c.rotate(math.radians(angle)), c.rectangle(-n * .5, -n * .5, n * .5, n), c.fill()))
    nx, ny, nz = inflate(a1)
    r1 = shade(nx, ny, nz, _c(post, c1), mat)
    r2 = shade(nx, ny, nz, _c(post, c2), mat)
    return r1 * half[..., None] + r2 * (1 - half[..., None]), a1


def blob(post, s, color='secondary', mat='gloss', seed=2):
    rng = np.random.default_rng(seed)
    pts = [(.5 + .32 * math.cos(t) * rng.uniform(.75, 1.1), .5 + .32 * math.sin(t) * rng.uniform(.75, 1.1)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]

    def d(c):
        n_ = len(pts)
        c.move_to(*pts[0])
        for i in range(n_):
            p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n_]
            q = pts[(i + 2) % n_]
            c.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (q[0] - p1[0]) / 6, p2[1] - (q[1] - p1[1]) / 6, *p2)
        c.close_path(); c.fill()
    return puffy(post, s, d, color, mat)


def memphis(post, s, kind='tri', color='accent', mat='clay'):
    def d(c):
        if kind == 'tri':
            c.move_to(.5, .12); c.line_to(.9, .84); c.line_to(.1, .84); c.close_path(); c.fill()
        elif kind == 'zig':
            c.set_line_width(.12); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.move_to(.08, .6)
            for i in range(1, 6):
                c.line_to(.08 + i * .17, .4 if i % 2 else .6)
            c.stroke()
        elif kind == 'plus':
            c.rectangle(.38, .12, .24, .76); c.rectangle(.12, .38, .76, .24); c.fill()
        elif kind == 'half':
            c.arc(.5, .62, .4, math.pi, 0); c.close_path(); c.fill()
        else:
            _rr(c, .14, .14, .72, .72, .16); c.fill()
    return puffy(post, s, d, color, mat, bevel=s * 0.08)


def arch(post, s, color='secondary', mat='clay'):
    def d(c):
        c.move_to(.12, .92); c.line_to(.12, .5); c.arc(.5, .5, .38, math.pi, 0); c.line_to(.88, .92); c.line_to(.66, .92)
        c.line_to(.66, .5); c.arc_negative(.5, .5, .16, 0, math.pi); c.line_to(.34, .92); c.close_path(); c.fill()
    return puffy(post, s, d, color, mat, bevel=s * 0.09)


def cube(post, s, color='primary', mat='clay'):
    """rounded cube in 3/4 view (three shaded faces with soft bevels)."""
    K = post.K
    n = int(s * K)
    out = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    base = _c(post, color)
    faces = (([(.5, .1), (.9, .3), (.5, .5), (.1, .3)], np.array([0, -1, .4])),
             ([(.1, .3), (.5, .5), (.5, .92), (.1, .72)], np.array([-1, .2, .6])),
             ([(.5, .5), (.9, .3), (.9, .72), (.5, .92)], np.array([1, .2, .6])))
    for pts, nn in faces:
        m = _amask(n, n, lambda c, pts=pts: (c.scale(n, n), c.move_to(*pts[0]), [c.line_to(*p) for p in pts[1:]], c.close_path(), c.fill()))
        nx, ny, nz = inflate(m, n * 0.05)
        nn = nn / np.linalg.norm(nn)
        fx, fy, fz = nx * 0.5 + nn[0] * 0.5, ny * 0.5 + nn[1] * 0.5, nz * 0.5 + nn[2] * 0.5
        l = np.sqrt(fx * fx + fy * fy + fz * fz) + 1e-6
        _comp(out, al, shade(fx / l, fy / l, fz / l, base, mat), m)
    return out, al


def bubble(post, s, seed=1):
    """soap bubble: transparent middle, iridescent thin-film rim, two window highlights."""
    K = post.K
    n = int(s * K)
    u, v, nz, cov = sphere_n(n)
    ang = np.arctan2(v, u)
    film = (1 - nz) ** 1.6
    hue = (ang / (2 * math.pi) + film * 1.5) % 1.0
    hsv = np.stack([hue * 179, np.full_like(hue, 140), np.full_like(hue, 255)], -1).astype(np.uint8)
    rgbc = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(np.float32) / 255
    a = cov * np.clip(0.08 + film * 0.9, 0, 1)
    ndh = np.clip(u * H_KEY[0] + v * H_KEY[1] + nz * H_KEY[2], 0, 1)
    spec = ndh ** 120
    rgb = rgbc * 0.85 + spec[..., None]
    a = np.clip(a + spec * 0.9, 0, 1)
    return np.clip(rgb, 0, 1.2), a


OBJECTS = {
    # occasions
    'OB-BAUBLE': ('كرة شجرة', lambda p, s: bauble(p, s, 'primary', 'gloss')),
    'OB-GIFT': ('هدية بشريطة', lambda p, s: gift(p, s)),
    'OB-STAR': ('نجمة ذهبية', lambda p, s: star(p, s)),
    'OB-SNOW': ('ندفة ثلج', lambda p, s: snowflake(p, s)),
    'OB-LANTERN': ('فانوس', lambda p, s: lantern(p, s)),
    'OB-CRESCENT': ('هلال', lambda p, s: crescent(p, s)),
    'OB-BALLOON': ('بالون', lambda p, s: balloon(p, s, 'primary')),
    'OB-CONFETTI': ('قصاصات احتفال', lambda p, s: confetti(p, s)),
    # products
    'OB-BOTTLE': ('قنينة', lambda p, s: bottle(p, s, 'primary')),
    'OB-JAR': ('علبة كريم', lambda p, s: jar(p, s)),
    'OB-TUBE': ('تيوب', lambda p, s: tube(p, s)),
    'OB-BAG': ('كيس تسوق', lambda p, s: bag(p, s)),
    'OB-CARD': ('كارت', lambda p, s: card3d(p, s)),
    'OB-CUP': ('كوب', lambda p, s: cup(p, s)),
    'OB-BOX': ('علبة منتج', lambda p, s: cube(p, s, 'surface', 'matte')),
    # glass & clay
    'OB-GSPHERE': ('كرة زجاج', None),  # drawn on the canvas with post.glass (needs what is behind)
    'OB-BALL': ('كرة كلاي', lambda p, s: ball(p, s, 'primary', 'clay')),
    'OB-TORUS': ('حلقة', lambda p, s: torus(p, s)),
    'OB-PILL': ('كبسولة', lambda p, s: pill(p, s)),
    'OB-BLOB': ('كتلة سائلة', lambda p, s: blob(p, s)),
    'OB-MEMPHIS': ('أشكال ميمفس', lambda p, s: memphis(p, s, 'tri')),
    'OB-ARCH': ('قوس', lambda p, s: arch(p, s)),
    'OB-CUBE': ('مكعب مدور', lambda p, s: cube(p, s)),
    'OB-BUBBLE': ('فقاعة', lambda p, s: bubble(p, s)),
    # icons
    'OB-PHONE': ('موبايل', lambda p, s: phone(p, s)),
    'OB-HEART': ('قلب', lambda p, s: heart(p, s)),
    'OB-CHECK': ('صح', lambda p, s: check(p, s)),
    'OB-CAL': ('تقويم', lambda p, s: calendar(p, s)),
    'OB-ARROW': ('سهم', lambda p, s: arrow(p, s)),
    'OB-CURSOR': ('مؤشر ماوس', lambda p, s: cursor(p, s)),
    'OB-CHAT': ('فقاعة كلام', lambda p, s: chat(p, s)),
    'OB-BELL': ('جرس', lambda p, s: bell(p, s)),
    'OB-PIN': ('دبوس موقع', lambda p, s: pin(p, s)),
}
