"""Hand-drawn plan layer for the board scene (scene 5). Builds texture slot 0 every frame: paper, ink strokes drawn by a pen
(the guide dot), marker fills that sweep in (roads, grass), and top-view car drawings that are traced, coloured, then drive.

Board coordinates: x to the right, z downward on the texture, both in [-B, B]. With the camera above and slightly toward +z,
the texture's top row (z = -B) is at the top of the screen. The pen position is returned as a 3D point (x, y, z) so the overlay
can project it with cam.proj().

    bd = Board(B=5, S=2048, paper=PAL.rgb('base'), ink=PAL.rgb('ink'))
    bd.stroke(points, t0, dur)                         # any polyline (use circle(), rect(), line(), rrect())
    bd.fill(layer_fn, mask='radial'|'angle'|..., t0, dur)
    car = Car('sedan', colour); bd.car(car, path, t_draw, trace=.36, speed=1.4)
    tex = bd.texture(t); pen = bd.pen(t)               # PIL image for R3D slot 0; (x, y, z) or None
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cam import clamp, eio, eo, ss


# ---------------- geometry helpers (board units)
def circle(cx, cz, r, n=96, a0=-math.pi/2):
    return [(cx+r*math.cos(a0+2*math.pi*k/n), cz+r*math.sin(a0+2*math.pi*k/n)) for k in range(n+1)]


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]


def rrect(x0, z0, x1, z1, r, n=8):
    pts = []
    for cx, cz, a in ((x1-r, z0+r, -math.pi/2), (x1-r, z1-r, 0), (x0+r, z1-r, math.pi/2), (x0+r, z0+r, math.pi)):
        pts += [(cx+r*math.cos(a+math.pi/2*k/n), cz+r*math.sin(a+math.pi/2*k/n)) for k in range(n+1)]
    return pts+[pts[0]]


def line(x0, z0, x1, z1): return [(x0, z0), (x1, z1)]


def arc(cx, cz, r, a0, a1, n=40): return [(cx+r*math.cos(a0+(a1-a0)*k/n), cz+r*math.sin(a0+(a1-a0)*k/n)) for k in range(n+1)]


def resample(pts, step):
    P = np.array(pts, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1]
    if L <= 0: return P, cum
    s = np.linspace(0, L, max(2, int(L/step)+1)); out = np.stack([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])], 1)
    return out, s


class Path:
    """Polyline with arc-length lookup: at(s) -> (x, z, heading)."""
    def __init__(self, pts):
        self.P, self.cum = resample(pts, .02); self.L = float(self.cum[-1])
    def at(self, s):
        s = min(max(s, 0), self.L-1e-6); i = int(np.searchsorted(self.cum, s)); i = min(max(i, 1), len(self.cum)-1)
        a, b = self.P[i-1], self.P[i]; f = (s-self.cum[i-1])/max(1e-9, self.cum[i]-self.cum[i-1]); p = a+(b-a)*f
        return float(p[0]), float(p[1]), math.atan2(b[1]-a[1], b[0]-a[0])


# ---------------- paper
def paper_texture(S, col, seed=3):
    rng = np.random.default_rng(seed); base = np.ones((S, S, 3), np.float32)*np.array(col, np.float32)
    low = Image.fromarray((rng.random((S//32, S//32))*255).astype(np.uint8)).resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(S/60))
    fib = Image.fromarray((rng.random((S, S))*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8))
    m = (np.asarray(low, np.float32)/255-.5)*10+(np.asarray(fib, np.float32)/255-.5)*9
    return Image.fromarray(np.clip(base+m[..., None], 0, 255).astype(np.uint8))


# ---------------- strokes
class Stroke:
    """A hand-drawn ink line revealed by the pen between t0 and t0+dur (constant pen speed, eased ends)."""
    def __init__(self, pts, t0, dur, width=.03, col=None, wobble=.018, seed=0):
        P, s = resample(pts, .025); L = s[-1] if len(s) else 0
        if wobble and len(P) > 2:                       # gentle hand wobble along the normal
            d = np.gradient(P, axis=0); nrm = np.stack([-d[:, 1], d[:, 0]], 1); nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True)+1e-9)
            off = wobble*(np.sin(s*2.3+seed)*.6+np.sin(s*6.1+seed*1.7)*.4)
            off *= np.minimum(1, np.minimum(s, L-s)/.15+.15)       # keep the ends where they should meet
            P = P+nrm*off[:, None]
        self.P, self.s, self.L = P, s, L; self.t0, self.dur, self.w, self.col = t0, dur, width, col
    @property
    def t1(self): return self.t0+self.dur
    def q(self, t): return eio(clamp((t-self.t0)/self.dur))*.15+clamp((t-self.t0)/self.dur)*.85
    def upto(self, t):
        q = self.q(t); n = int(np.searchsorted(self.s, q*self.L)); return self.P[:max(1, n+1)]
    def tip(self, t):
        P = self.upto(t); return (float(P[-1][0]), float(P[-1][1]))
    def start(self): return (float(self.P[0][0]), float(self.P[0][1]))
    def end(self): return (float(self.P[-1][0]), float(self.P[-1][1]))


# ---------------- top-view car drawings (proportions of real cars, metres; +x = front)
CAR_SIZES = dict(sedan=(4.8, 1.85), suv=(4.75, 1.95), hatch=(4.05, 1.78), pickup=(5.35, 1.95), van=(5.0, 2.0))


def _rbox(x0, x1, w0, w1, rf, rr, n=7, bulge=0., m=8):
    """Rounded top-view outline from rear x0 to front x1, half width w0 at the rear and w1 at the front, sides bulging slightly."""
    def hw(x): t = (x-x0)/(x1-x0); return w0+(w1-w0)*t+bulge*math.sin(math.pi*t)
    pts = []
    hf, hr = hw(x1-rf), hw(x0+rr)
    pts += [(x1-rf+rf*math.cos(a), -hf+rf+rf*math.sin(a)) for a in np.linspace(-math.pi/2, 0, n+1)]           # front, left
    pts += [(x1-rf+rf*math.cos(a), hf-rf+rf*math.sin(a)) for a in np.linspace(0, math.pi/2, n+1)]             # front, right
    pts += [(x, hw(x)) for x in np.linspace(x1-rf, x0+rr, m)[1:-1]]                                             # right side
    pts += [(x0+rr+rr*math.cos(a), hr-rr+rr*math.sin(a)) for a in np.linspace(math.pi/2, math.pi, n+1)]       # rear, right
    pts += [(x0+rr+rr*math.cos(a), -hr+rr+rr*math.sin(a)) for a in np.linspace(math.pi, 1.5*math.pi, n+1)]    # rear, left
    pts += [(x, -hw(x)) for x in np.linspace(x0+rr, x1-rf, m)[1:-1]]                                            # left side
    return [(float(a), float(b)) for a, b in pts]+[(float(pts[0][0]), float(pts[0][1]))]


def _quad(xr, xf, wr, wf, bow=0., n=10):
    """Glass panel: rear edge at xr (half width wr), front edge at xf (half width wf), front edge bowed forward."""
    pts = [(xr, -wr), (xf, -wf)]
    pts += [(xf+bow*math.cos(math.pi*(k/n-.5)), -wf+2*wf*k/n) for k in range(1, n)]
    pts += [(xf, wf), (xr, wr), (xr, -wr)]
    return pts


def car_parts(kind):
    L, W = CAR_SIZES[kind]; h = W/2; r = -L/2; f = L/2; P = {}
    if kind in ('sedan', 'hatch'):
        rr = .45 if kind == 'sedan' else .35
        P['body'] = _rbox(r, f, h-.02, h-.12, .55, rr, bulge=.05)
        wsr, wsf = (f-1.95, f-1.2) if kind == 'sedan' else (f-1.75, f-1.05)
        P['glass_f'] = _quad(wsr, wsf, h-.16, h-.3, bow=.1)
        rb = r+(1.15 if kind == 'sedan' else .55); P['roof'] = _rbox(rb, wsr, h-.2, h-.18, .12, .12)
        P['glass_r'] = _quad(rb-(.55 if kind == 'sedan' else .35), rb, h-.3, h-.2, bow=0.)
        P['lines'] = [[(wsf+.15, -h*.45), (f-.25, -h*.4)], [(wsf+.15, h*.45), (f-.25, h*.4)]]
    elif kind == 'suv':
        P['body'] = _rbox(r, f, h-.02, h-.08, .45, .35, bulge=.03)
        wsr, wsf = f-1.7, f-1.05; P['glass_f'] = _quad(wsr, wsf, h-.15, h-.28, bow=.08)
        rb = r+.45; P['roof'] = _rbox(rb, wsr, h-.17, h-.16, .1, .1)
        P['glass_r'] = _quad(r+.15, rb, h-.24, h-.2)
        P['lines'] = [[(rb+.15, -h+.27), (wsr-.15, -h+.27)], [(rb+.15, h-.27), (wsr-.15, h-.27)]]
    elif kind == 'pickup':
        P['body'] = _rbox(r, f, h-.02, h-.1, .5, .2, bulge=.02)
        wsr, wsf = f-1.95, f-1.25; P['glass_f'] = _quad(wsr, wsf, h-.15, h-.3, bow=.08)
        cab = wsr-1.0; P['roof'] = _rbox(cab, wsr, h-.18, h-.17, .1, .1)
        P['glass_r'] = _quad(cab-.12, cab, h-.22, h-.22)
        P['bed'] = _rbox(r+.12, cab-.25, h-.15, h-.15, .05, .05)
        P['lines'] = [[(r+.35+k*.45, -h+.2), (r+.35+k*.45, h-.2)] for k in range(int((cab-.4-r-.35)/.45)+1)]
    else:   # van
        P['body'] = _rbox(r, f, h-.02, h-.12, .45, .2, bulge=.02)
        wsr, wsf = f-1.25, f-.75; P['glass_f'] = _quad(wsr, wsf, h-.14, h-.28, bow=.06)
        P['roof'] = _rbox(r+.15, wsr, h-.14, h-.14, .08, .08)
        P['glass_r'] = None
        P['lines'] = [[(r+.6+k*.5, -h+.2), (r+.6+k*.5, h-.2)] for k in range(int((wsr-r-.8)/.5)+1)]
    mx = wsf-.05 if kind != 'van' else wsf
    P['mirrors'] = [[(mx, -h+.02), (mx-.12, -h-.16), (mx-.32, -h-.16), (mx-.3, -h+.02)], [(mx, h-.02), (mx-.12, h+.16), (mx-.32, h+.16), (mx-.3, h-.02)]]
    P['head'] = [[(f-.08, s*(h-.22)), (f-.32, s*(h-.12))] for s in (-1, 1)]
    P['tail'] = [[(r+.05, s*(h-.2)), (r+.05, s*(h-.06))] for s in (-1, 1)]
    return P


class Car:
    """A top-view car drawing. paths() -> ink polylines in trace order; sprite(px_per_m) -> finished coloured RGBA drawing."""
    def __init__(self, kind, colour, ink=(40, 36, 58), glass=(52, 62, 92)):
        self.kind, self.col, self.ink, self.glass = kind, tuple(colour), tuple(ink), tuple(glass); self.P = car_parts(kind); self._spr = {}

    def paths(self):
        out = [self.P['body'], self.P['glass_f'], self.P['roof']]
        if self.P.get('glass_r'): out.append(self.P['glass_r'])
        if self.P.get('bed'): out.append(self.P['bed'])
        return out

    def sprite(self, ppm):
        key = round(ppm, 2)
        if key in self._spr: return self._spr[key]
        L, W = CAR_SIZES[self.kind]; ss_ = 4; k = ppm*ss_; pad = int(.6*k); Wi, Hi = int(L*k)+2*pad, int((W+.5)*k)+2*pad
        def tp(pts): return [(Wi/2+x*k, Hi/2+y*k) for x, y in pts]
        im = Image.new('RGBA', (Wi, Hi), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sh = Image.new('L', (Wi, Hi), 0); ImageDraw.Draw(sh).polygon([(x+.14*k, y+.2*k) for x, y in tp(self.P['body'])], fill=120)
        im.paste((20, 16, 40, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(.18*k)))           # soft shadow on the paper
        body = self.col; roof = tuple(min(255, int(c*.82+255*.18)) for c in body); dark = tuple(int(c*.72) for c in body)
        lw = max(2, int(.07*k)); thin = max(1, int(.045*k))
        for m in self.P['mirrors']: d.polygon(tp(m), fill=body+(255,), outline=self.ink+(255,), width=thin)
        d.polygon(tp(self.P['body']), fill=body+(255,))
        if self.P.get('bed'): d.polygon(tp(self.P['bed']), fill=dark+(255,), outline=self.ink+(255,), width=thin)
        d.polygon(tp(self.P['roof']), fill=roof+(255,), outline=self.ink+(255,), width=thin)
        for g in ('glass_f', 'glass_r'):
            if self.P.get(g):
                d.polygon(tp(self.P[g]), fill=self.glass+(255,), outline=self.ink+(255,), width=thin)
                xs = [p[0] for p in self.P[g]]; ys = [p[1] for p in self.P[g]]; cx = (min(xs)+max(xs))/2   # glass highlight
                d.line(tp([(cx-.12, min(ys)*.55), (cx+.08, min(ys)*.1)]), fill=(255, 255, 255, 120), width=thin)
        for ln in self.P.get('lines', []): d.line(tp(ln), fill=dark+(255,), width=thin)
        L2, h = CAR_SIZES[self.kind][0]/2, CAR_SIZES[self.kind][1]/2
        for sgn in (-1, 1): d.line(tp([(-L2+.35, sgn*(h-.2)), (L2-.6, sgn*(h-.24))]), fill=dark+(200,), width=thin)   # shoulder lines
        d.line(tp([(L2-.9, 0), (L2-.25, 0)]), fill=(255, 255, 255, 70), width=lw)                                       # bonnet highlight
        d.line(tp(self.P['body']), fill=self.ink+(255,), width=lw, joint='curve')
        for sgn in (-1, 1):                                                                                             # lamps on top of the outline
            d.polygon(tp([(L2-.1, sgn*(h-.12)), (L2-.32, sgn*(h-.1)), (L2-.36, sgn*(h-.34)), (L2-.12, sgn*(h-.4))]), fill=(255, 238, 176, 255), outline=self.ink+(255,), width=thin)
            d.polygon(tp([(-L2+.08, sgn*(h-.08)), (-L2+.24, sgn*(h-.1)), (-L2+.24, sgn*(h-.36)), (-L2+.08, sgn*(h-.36))]), fill=(214, 52, 60, 255), outline=self.ink+(255,), width=thin)
        out = im.resize((max(1, Wi//ss_), max(1, Hi//ss_)), Image.LANCZOS); self._spr[key] = out; return out


# ---------------- the board
class Board:
    def __init__(self, B=5., S=2048, paper=(250, 246, 238), ink=(40, 36, 58), upm=8., seed=3, solid=False):
        """upm: metres per board unit for the cars (8 -> a 4.8 m sedan is 0.6 units long). solid=True: cars become 3D models (cars3d)."""
        self.B, self.S, self.k, self.ink, self.upm, self.solid = B, S, S/(2*B), tuple(ink), upm, solid
        self.base = paper_texture(S, paper, seed); self.strokes, self.fills, self.cars, self.pen_moves = [], [], [], []
        self._done_key, self._done = None, None
        yy, xx = np.mgrid[0:S, 0:S]; self.X = (xx+.5)/self.k-B; self.Z = (yy+.5)/self.k-B

    def px(self, x, z): return ((x+self.B)*self.k, (z+self.B)*self.k)

    # ---- content
    def stroke(self, pts, t0, dur, width=.03, col=None, wobble=.018):
        s = Stroke(pts, t0, dur, width, col or self.ink, wobble, seed=len(self.strokes)*1.3); self.strokes.append(s); return s

    def fill(self, draw_fn, t0, dur, mask='radial', centre=(0, 0), a0=-math.pi/2, feather=.25):
        """draw_fn(ImageDraw at 2x, to_px) paints the finished fill on a transparent layer; it appears with a sweep:
        'radial' grows from centre, 'angle' sweeps around centre starting at angle a0, 'fade' just fades in."""
        lay = Image.new('RGBA', (self.S*2, self.S*2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        draw_fn(d, lambda x, z: ((x+self.B)*self.k*2, (z+self.B)*self.k*2), self.k*2)
        lay = lay.resize((self.S, self.S), Image.LANCZOS); A = np.asarray(lay).astype(np.float32)
        dx, dz = self.X-centre[0], self.Z-centre[1]
        if mask == 'radial': field = np.hypot(dx, dz); fmax = float(field[A[..., 3] > 0].max()) if (A[..., 3] > 0).any() else 1.
        elif mask == 'angle': field = np.mod(np.arctan2(dz, dx)-a0, 2*math.pi); fmax = 2*math.pi
        else: field = np.zeros_like(self.X); fmax = 1.
        self.fills.append(dict(A=A, field=field.astype(np.float32), fmax=fmax, t0=t0, dur=dur, mask=mask, feather=feather))

    def car(self, car, path_pts, t_draw, trace=.36, colour_in=.14, go_delay=.08, speed=1.4, accel=.45):
        """The pen traces the car where the path starts, the colours wash in, then it drives along the path."""
        c = dict(car=car, path=Path(path_pts), t0=t_draw, trace=trace, cin=colour_in, go=t_draw+trace+go_delay, v=speed, acc=accel)
        x, z, hd = c['path'].at(0); segs = []
        for poly in car.paths():
            P = np.array(poly)/self.upm; R = np.array([[math.cos(hd), -math.sin(hd)], [math.sin(hd), math.cos(hd)]])
            segs.append((P@R.T)+np.array([x, z]))
        c['segs'] = segs; c['seglen'] = [float(np.sum(np.linalg.norm(np.diff(sg, axis=0), axis=1))) for sg in segs]
        self.cars.append(c); return c

    TYPES = dict(sedan=0, suv=1, hatch=2, van=3, pickup=4); LEN3D = dict(sedan=4.8, suv=4.76, hatch=4.0, van=5.0, pickup=5.34)

    def cars3d(self, t, rise=.32):
        """Uniforms for the 3D cars (set Board(solid=True)): each car pops up out of its drawing at 'go' and drives the same path.
        The 3D model is scaled so its length matches the drawing (real proportions for sedan / suv / hatch / van / pickup)."""
        cr, ct, cc = [], [], []
        for c in self.cars[:8]:
            kind = c['car'].kind; L2 = CAR_SIZES[kind][0]; k = (L2/self.LEN3D[kind])/self.upm
            q = (t-c['go']+.06)/rise; pop = 0. if q <= 0 else (1+.18*math.sin(math.pi*min(1, q)) if q < 1 else 1.)
            x, z, hd = self.car_pose(c, t); cr.append([x, z, hd, k*pop]); ct.append(float(self.TYPES[kind])); cc.append([v/255 for v in c['car'].col])
        n = len(cr); pad = 8-n
        return dict(uCN=n, uCR=cr+[[0, 0, 0, 0]]*pad, uCT=ct+[0.]*pad, uCCol=cc+[[1, 1, 1]]*pad)

    def move_pen(self, t0, t1, p_from, p_to, lift=.0):
        """An explicit pen move between two 3D points (for taps on buildings etc.)."""
        self.pen_moves.append((t0, t1, p_from, p_to, lift))

    # ---- state at time t
    def car_pose(self, c, t):
        tau = t-c['go']; a = c['acc']
        s = 0. if tau <= 0 else (c['v']*tau*tau/(2*a) if tau < a else c['v']*(tau-a/2))
        return c['path'].at(s)

    def _trace_upto(self, c, t):
        q = clamp((t-c['t0'])/c['trace']); tot = sum(c['seglen']); left = q*tot; out = []
        for sg, ln in zip(c['segs'], c['seglen']):
            if left <= 0: break
            if left >= ln: out.append(sg); left -= ln
            else:
                cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sg, axis=0), axis=1))]); n = int(np.searchsorted(cum, left))
                out.append(sg[:max(1, n+1)]); left = 0
        return out

    def pen(self, t):
        """Current pen tip as a 3D point, or None when the pen rests."""
        for t0, t1, a, b, lift in self.pen_moves:
            if t0 <= t < t1:
                q = eio((t-t0)/(t1-t0)); p = [a[i]+(b[i]-a[i])*q for i in range(3)]; p[1] += lift*math.sin(math.pi*q); return tuple(p)
        for s in self.strokes:
            if s.t0 <= t < s.t1: x, z = s.tip(t); return (x, 0., z)
        for c in self.cars:
            if c['t0'] <= t < c['t0']+c['trace']:
                pts = self._trace_upto(c, t); p = pts[-1][-1] if pts else c['segs'][0][0]; return (float(p[0]), 0., float(p[1]))
        ev = sorted([(s.t0, s.start(), s.t1, s.end()) for s in self.strokes] +
                    [(c['t0'], tuple(c['segs'][0][0]), c['t0']+c['trace'], tuple(c['segs'][0][0])) for c in self.cars], key=lambda e: e[0])
        for (a0, ap, a1, ae), (b0, bp, b1, be) in zip(ev, ev[1:]):    # glide between consecutive drawings
            if a1 <= t < b0:
                busy = any(t0 <= t < t1 for t0, t1, *_ in self.pen_moves)
                if busy: return None
                q = eio((t-a1)/max(1e-6, b0-a1)); x = ae[0]+(bp[0]-ae[0])*q; z = ae[1]+(bp[1]-ae[1])*q; return (x, .12*math.sin(math.pi*q), z)
        return None

    def events(self):
        """Times the pen finishes something (for dot ripples and sounds): (t, (x, y, z), kind)."""
        ev = [(s.t1, (s.end()[0], 0., s.end()[1]), 'stroke') for s in self.strokes]
        ev += [(c['t0']+c['trace'], (float(c['segs'][0][0][0]), 0., float(c['segs'][0][0][1])), 'car') for c in self.cars]
        return sorted(ev, key=lambda e: e[0])

    def texture(self, t):
        """Paper + finished fills + finished strokes are baked once and cached; per frame only the stroke being drawn,
        fills that are sweeping in, and the cars are added (about 0.1 s per frame at 2048 px)."""
        done = tuple(i for i, s in enumerate(self.strokes) if t >= s.t1)
        fdone = tuple(i for i, f in enumerate(self.fills) if t >= f['t0']+f['dur'])
        if done != self._done_key:                      # finished strokes are drawn once at 2x (anti-aliased)
            lay = Image.new('RGBA', (self.S*2, self.S*2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            for i in done: self._draw_stroke(d, self.strokes[i].P, self.strokes[i], 2)
            self._done = lay.resize((self.S, self.S), Image.LANCZOS); self._done_key = done; self._bkey = None
        if (done, fdone) != getattr(self, '_bkey', None):
            im = np.asarray(self.base).astype(np.float32)
            for i in fdone:
                a = self.fills[i]['A'][..., 3:4]/255; im = im*(1-a)+self.fills[i]['A'][..., :3]*a
            b = Image.fromarray(im.astype(np.uint8)); b.paste(self._done, (0, 0), self._done); self._baked = b; self._bkey = (done, fdone)
        out = self._baked
        active = [f for i, f in enumerate(self.fills) if f['t0'] <= t < f['t0']+f['dur']]
        if active:                                      # marker fills sweeping in, ink kept on top
            im = np.asarray(out).astype(np.float32)
            for f in active:
                q = clamp((t-f['t0'])/f['dur'])
                if f['mask'] == 'fade': m = np.full(f['field'].shape, eo(q), np.float32)
                else: front = eo(q)*(f['fmax']+f['feather']); m = np.clip((front-f['field'])/f['feather'], 0, 1)
                a = f['A'][..., 3:4]/255*m[..., None]; im = im*(1-a)+f['A'][..., :3]*a
            out = Image.fromarray(im.astype(np.uint8)); out.paste(self._done, (0, 0), self._done)
        else: out = out.copy()
        d = ImageDraw.Draw(out)
        for s in self.strokes:                          # the stroke being drawn right now
            if s.t0 <= t < s.t1: self._draw_stroke(d, s.upto(t), s, 1)
        for c in self.cars:
            if t < c['t0']: continue
            if t < c['t0']+c['trace']+c['cin']:
                for sg in self._trace_upto(c, t): d.line([self.px(*p) for p in sg], fill=self.ink, width=max(2, int(.022*self.k)), joint='curve')
            if t >= c['t0']+c['trace']:
                a = clamp((t-c['t0']-c['trace'])/c['cin']); x, z, hd = self.car_pose(c, t)
                if self.solid: a *= 1-clamp((t-c['go']+.05)/.22)                  # the 3D car rises out of the drawing and takes over
                if a <= .01: continue
                spr = c['car'].sprite(self.k/self.upm).rotate(-math.degrees(hd), Image.BICUBIC, expand=True)
                if a < .999: spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: int(v*a)))
                X, Y = self.px(x, z); out.paste(spr, (int(X-spr.size[0]/2), int(Y-spr.size[1]/2)), spr)
        return out

    def _draw_stroke(self, d, P, s, sc):
        if len(P) < 2: return
        w = max(1, int(s.w*self.k*sc)); pts = [((x+self.B)*self.k*sc, (z+self.B)*self.k*sc) for x, z in P]
        d.line(pts, fill=tuple(s.col)+((255,) if len(s.col) == 3 else ()), width=w, joint='curve')
        r = w/2
        for x, y in (pts[0], pts[-1]): d.ellipse([x-r, y-r, x+r, y+r], fill=tuple(s.col)+((255,) if len(s.col) == 3 else ()))
