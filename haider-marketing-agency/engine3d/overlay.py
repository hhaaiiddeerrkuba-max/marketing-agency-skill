"""2D overlay layer drawn with Pillow on top of the 3D frames: Arabic text, cards, the morph object, the host sticker,
the guide dot, captions, labels, flashes, bloom, face-safe QC and the ffmpeg encoder.  No colours or texts are fixed here:
everything is passed in from the plan.

Main pieces
- Fonts(bold, medium)            : only the identity fonts saved by the user (Drive or assets/fonts). Refuses DejaVu/system fonts; .missing(text) lists glyphs the font lacks.
- sprite(text, size, col)        : RAQM right-to-left text sprite, supersampled, cached.
- pill / paste / soft_dot        : cards, placing with scale/alpha/rotation (returns the pixel box for QC).
- Morph(states)                  : ONE object that liquid-morphs between states (cards, titles, icons) - the house morph.
- Host(img, stops, ...)          : head sticker that stays on screen and moves between free spots (arc hops / pop jumps),
                                   nods on key words, shakes «no», bounces on the beat.
- Dot(col)                       : the guide dot: orbits, dashes to each hit 0.2 s early, ripple + sparks, speed trail.
- Captions(words, phrases)       : word-by-word captions with the active word highlighted, auto-wrap.
- QC                             : registers face boxes and text boxes per frame and reports overlaps (deliver only with 0).
- Encoder                        : raw RGB frames -> H.264 (CRF 17-18, yuv420p, faststart).
"""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from cam import clamp, eo, eio, spring

W, H = 1080, 1920
SS = 1.3                      # text supersampling


# ---------------- fonts
class Fonts:
    def __init__(self, bold, medium=None):
        for p in (bold, medium or bold):
            if not os.path.exists(p): raise FileNotFoundError(f'font not found: {p}  (copy it from the Drive fonts folder or assets/fonts first)')
            if 'dejavu' in p.lower() or p.startswith('/usr/share/fonts'): raise ValueError(f'system font refused: {p}')
        self.bold, self.medium = bold, medium or bold
        self._cmap = {}

    def missing(self, text, path=None):
        """Characters the font cannot draw (they would render as boxes/fallback). Check every on-screen string."""
        path = path or self.bold
        if path not in self._cmap:
            from fontTools.ttLib import TTFont
            self._cmap[path] = set(TTFont(path).getBestCmap().keys())
        return sorted({ch for ch in text if not ch.isspace() and ord(ch) not in self._cmap[path] and ord(ch) not in (0x200c, 0x200d, 0x200f, 0x200e)})


_FONT_CACHE, _SPR = {}, {}
def _font(path, size):
    k = (path, int(size))
    if k not in _FONT_CACHE: _FONT_CACHE[k] = ImageFont.truetype(path, int(size), layout_engine=ImageFont.Layout.RAQM)
    return _FONT_CACHE[k]


def is_rtl(txt): return any('؀' <= ch <= 'ۿ' or 'ݐ' <= ch <= 'ݿ' for ch in txt)


def sprite(txt, size, col, path, rtl=None):
    """-> (RGBA image at SS scale, width in output px). Paste with sc=1/SS. Arabic is shaped whole (RAQM) and drawn RTL;
    a Latin word such as Claude is drawn LTR. Mixed lines are fine with RAQM, but never glue Arabic letters to Latin."""
    rtl = is_rtl(txt) if rtl is None else rtl; k = (txt, size, tuple(col), path, rtl)
    if k in _SPR: return _SPR[k]
    f = _font(path, size*SS); kw = dict(direction='rtl') if rtl else {}
    l, t, r, b = f.getbbox(txt, **kw); asc, desc = f.getmetrics(); pad = int(26*SS)
    im = Image.new('RGBA', (r-l+2*pad, asc+desc+2*pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad-l, pad), txt, font=f, fill=tuple(col), **kw)
    _SPR[k] = (im, (r-l)/SS); return _SPR[k]


# ---------------- shapes
_PILL = {}
def pill(w, h, col, r=None, shadow=0, scol=None):
    """Rounded card (SS scale). shadow = alpha 0-255 of a soft drop shadow tinted scol."""
    k = (int(w), int(h), tuple(col), r, shadow, scol)
    if k in _PILL: return _PILL[k]
    m = 60 if shadow else 4; r = h/2 if r is None else r
    im = Image.new('RGBA', (int(w*SS)+2*m, int(h*SS)+2*m), (0, 0, 0, 0))
    if shadow:
        s = Image.new('L', im.size, 0); ImageDraw.Draw(s).rounded_rectangle([m, m+22, m+w*SS, m+h*SS+22], r*SS, fill=shadow)
        im.paste(tuple(scol or col)+(255,), (0, 0), s.filter(ImageFilter.GaussianBlur(26)))
    ImageDraw.Draw(im).rounded_rectangle([m, m, m+w*SS, m+h*SS], r*SS, fill=tuple(col)+(255,))
    _PILL[k] = im; return im


def soft_dot(r, col, a=255):
    s = int(r*2+16); im = Image.new('RGBA', (s*4, s*4), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([32, 32, s*4-32, s*4-32], fill=tuple(col)+(a,)); return im.resize((s, s), Image.LANCZOS)


def paste(cv, img, x, y, sc=1., a=1., rot=0.):
    """Paste centred at (x, y). Returns the pixel box (x0, y0, x1, y1) or None if invisible. Register text boxes in QC."""
    if a <= .01 or sc <= .01: return None
    if sc != 1.: img = img.resize((max(1, int(img.size[0]*sc)), max(1, int(img.size[1]*sc))), Image.BICUBIC)
    if rot: img = img.rotate(rot, Image.BICUBIC, expand=True)
    if a < .999: img = img.copy(); img.putalpha(img.getchannel('A').point(lambda v: int(v*a)))
    X, Y = int(x-img.size[0]/2), int(y-img.size[1]/2); cv.paste(img, (X, Y), img)
    return (X, Y, X+img.size[0], Y+img.size[1])


def text(cv, txt, size, col, x, y, fonts, a=1., sc=1., medium=False, rot=0.):
    s, w = sprite(txt, size, col, fonts.medium if medium else fonts.bold)
    b = paste(cv, s, x, y, sc/SS, a, rot)
    # tight box (sprite has padding): use the text width/height for QC
    return None if b is None else (x-w*sc/2, y-size*.62*sc, x+w*sc/2, y+size*.62*sc)


def arrow(d, x, y, size, col, direction='left'):
    """Arrow as a polygon (← and ✓ are missing from Tajawal: never type them as characters)."""
    s = size; k = -1 if direction == 'left' else 1
    d.polygon([(x+k*s*.5, y), (x-k*s*.1, y-s*.4), (x-k*s*.1, y-s*.14), (x-k*s*.5, y-s*.14), (x-k*s*.5, y+s*.14), (x-k*s*.1, y+s*.14), (x-k*s*.1, y+s*.4)], fill=col)


def check(d, x, y, size, col, width=None):
    w = width or max(3, int(size*.16)); d.line([(x-size*.4, y), (x-size*.1, y+size*.3), (x+size*.45, y-size*.35)], fill=col, width=w, joint='curve')


# ---------------- frame effects
def bloom(cv, thr=205, k=.38):
    a = np.asarray(cv).astype(np.float32); br = np.clip((a-thr)/50, 0, 1)*a
    sm = Image.fromarray(br.astype(np.uint8)).resize((cv.size[0]//4, cv.size[1]//4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize(cv.size, Image.BILINEAR)
    return Image.fromarray(np.clip(a+np.asarray(sm).astype(np.float32)*k, 0, 255).astype(np.uint8))


def flash(cv, t, times, col=(255, 255, 255), d=.12, k=.45):
    """White (or coloured) flash that decays over d seconds after each time in `times` - hides cuts and whips."""
    for tc in times:
        q = (t-tc)/d
        if 0 <= q < 1: cv = Image.blend(cv, Image.new('RGB', cv.size, col), k*(1-q))
    return cv


def ring(cv, x, y, q, col, sparks=()):
    """Ripple ring + sparks for a dot hit (q = 0..1 progress)."""
    if not (0 <= q < 1): return
    d = ImageDraw.Draw(cv); r = 30+110*eo(q); c = tuple(int(col[i]*(1-q)+244*q) for i in range(3))
    d.ellipse([x-r, y-r, x+r, y+r], outline=c, width=max(1, int(6*(1-q))+1))
    for j in range(8):
        sc = sparks[j % len(sparks)] if sparks else soft_dot(6, col)
        a = j*.78+x*.01; paste(cv, sc, x+math.cos(a)*170*q, y+math.sin(a)*170*q+60*q*q, 1, 1-q)


# ---------------- morph object (one shape, many states)
class Morph:
    """states: list of dict(t, w, h, fill, x, y, paint) - `paint(layer, lt, cx, cy, a)` draws the content (lt = time since the state began).
    The shape liquid-morphs (blurred mask mix + smoothstep threshold) over `mt` seconds starting 0.7*mt before each state time;
    the old content fades out in the first ~45 %, the new content fades in after. Use text_paint() for simple text states."""
    def __init__(self, states, mt=.42, shadow=None, radius='auto'):
        self.S = sorted(states, key=lambda s: s['t']); self.mt = mt; self.shadow = shadow; self.radius = radius

    def _mask(self, s, sc, ox, oy, Wd, Hd, k=.5):
        w, h = s['w'], s['h']; m = Image.new('L', (max(1, int(Wd*k)), max(1, int(Hd*k))), 0)
        r = s.get('r', min(w, h)/2*(.5 if min(w, h) > 200 and abs(w-h) > 40 else 1.))
        if abs(w-h) < 4 and 'r' not in s: r = w/2
        x0, y0 = (s['x']-w*sc/2-ox)*k, (s['y']-h*sc/2-oy)*k
        ImageDraw.Draw(m).rounded_rectangle([x0, y0, x0+w*sc*k, y0+h*sc*k], max(1, r*sc*k), fill=255); return m

    def index(self, t):
        j = 0
        for k, s in enumerate(self.S):
            if t >= s['t']-self.mt*.7: j = k
        return j

    def hit_times(self): return [(s['t'], s['x'], s['y']) for s in self.S[1:]]

    def draw(self, cv, t):
        """Draws the object; returns its box (register it as a text box in QC)."""
        j = self.index(t); cur = self.S[j]; prev = self.S[j-1] if j else cur
        if t < cur['t']-self.mt*.7 and j == 0 and cur['t'] > 0: return None          # first state not born yet
        q = 1. if j == 0 else clamp((t-(cur['t']-self.mt*.7))/self.mt)
        if cur.get('end') is not None and t > cur['end']: return None
        e = eio(q); breathe = 1+.012*math.sin(t*2.4); popk = 1+.06*math.sin(math.pi*min(1, q*1.4)) if q < 1 else 1
        if j == 0 and cur['t'] > 0:                                                      # birth: spring in
            b = spring((t-cur['t']+.1)/.45); breathe *= max(.01, b)
        xs = [prev['x']-prev['w']/2, prev['x']+prev['w']/2, cur['x']-cur['w']/2, cur['x']+cur['w']/2]
        ys = [prev['y']-prev['h']/2, prev['y']+prev['h']/2, cur['y']-cur['h']/2, cur['y']+cur['h']/2]
        ox, oy = max(0, int(min(xs))-80), max(0, int(min(ys))-80); Wd, Hd = min(W, int(max(xs))+80)-ox, min(H, int(max(ys))+80)-oy
        if q < 1:
            A = np.asarray(self._mask(prev, breathe, ox, oy, Wd, Hd)).astype(np.float32)/255
            B = np.asarray(self._mask(cur, breathe*popk, ox, oy, Wd, Hd)).astype(np.float32)/255
            mix = A*(1-e)+B*e; sig = 24*math.sin(math.pi*q)*.5
            if sig > .5: mix = np.asarray(Image.fromarray((mix*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sig))).astype(np.float32)/255
            wd = .025+.475*(1-math.sin(math.pi*q))**6; m = np.clip((mix-.5+wd)/(2*wd), 0, 1); m = m*m*(3-2*m)
            M = Image.fromarray((m*255).astype(np.uint8)).resize((Wd, Hd), Image.BILINEAR)
            col = tuple(int(prev['fill'][i]*(1-e)+cur['fill'][i]*e) for i in range(3))
        else:
            M = self._mask(cur, breathe, ox, oy, Wd, Hd).resize((Wd, Hd), Image.BILINEAR); col = tuple(cur['fill'])
        if self.shadow:
            sh = Image.new('RGBA', (Wd, Hd), tuple(self.shadow)+(0,)); sh.putalpha(M.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v*.30))); cv.paste(sh, (ox, oy+12), sh)
        body = Image.new('RGBA', (Wd, Hd), col+(0,)); body.putalpha(M.point(lambda v: int(v*.96))); cv.paste(body, (ox, oy), body)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for st, a in (((prev, clamp(1-q*2.2)), (cur, clamp((q-.45)*2.2))) if q < 1 else ((cur, 1.),)):
            if a > .02 and st.get('paint'): st['paint'](L, max(0, t-st['t']), st['x'], st['y'], a)
        Lc = L.crop((ox, oy, ox+Wd, oy+Hd)); Lc.putalpha(Image.fromarray(np.minimum(np.asarray(Lc.getchannel('A')), np.asarray(M)).astype(np.uint8)))
        cv.paste(Lc, (ox, oy), Lc)
        w_, h_ = (cur['w'], cur['h']) if q >= 1 else (max(prev['w'], cur['w']), max(prev['h'], cur['h']))
        cx_, cy_ = (cur['x'], cur['y']) if q >= 1 else (prev['x']*(1-e)+cur['x']*e, prev['y']*(1-e)+cur['y']*e)
        return (cx_-w_/2, cy_-h_/2, cx_+w_/2, cy_+h_/2)


def text_paint(fonts, lines, gap=None, pre=0.):
    """Painter for a Morph state: lines = [(text, size, colour[, medium]), ...] centred, stacked, each line springs in.
    pre: seconds already 'played' at the state start - use pre=.4 on the hook state at t=0 so the text is readable on frame 1."""
    def paint(L, lt, cx, cy, a):
        g = gap or max(l[1] for l in lines)*1.22; y0 = cy-(len(lines)-1)*g/2
        for k, ln in enumerate(lines):
            q = spring((lt+pre-k*.06)/.35); text(L, ln[0], ln[1], ln[2], cx, y0+k*g+10*(1-min(1, q)), fonts, a*clamp(q*2), .85+.15*min(1, q), medium=len(ln) > 3 and ln[3])
    return paint


# ---------------- host sticker (always on screen)
class Host:
    """stops: [(t, x, y, scale), ...]. Moves between stops in `dur` s: short moves arc (bend px), moves longer than `jump` px
    pop out and pop back in (never fly across text). nods: word times -> small nod; shakes: times -> «no» shake.
    Keep stops in free space: QC must show 0 overlap between this box and every text box."""
    def __init__(self, img, stops, nods=(), shakes=(), beat_fn=None, dur=.45, jump=300, bend=-110, width=300):
        self.img = img.resize((width, int(width*img.size[1]/img.size[0])), Image.LANCZOS) if img.size[0] != width else img
        self.stops = sorted(stops); self.nods = list(nods); self.shakes = list(shakes); self.beat = beat_fn; self.dur, self.jump, self.bend = dur, jump, bend

    def at(self, t):
        k = max([i for i, s in enumerate(self.stops) if t >= s[0]] or [0]); x, y, s = self.stops[k][1:]
        if k > 0:
            q = (t-self.stops[k][0])/self.dur
            if q < 1:
                px, py, ps = self.stops[k-1][1:]
                if math.hypot(x-px, y-py) > self.jump:
                    if q < .5: x, y, s = px, py, ps*(1-eio(q*2))
                    else: s = s*spring((q-.5)/.5*1.2)
                else:
                    e = eio(q); x = px+(x-px)*e; y = py+(y-py)*e+self.bend*math.sin(math.pi*q); s = (ps+(s-ps)*e)*(1+.15*math.sin(math.pi*q))
        rot = 3*math.sin(t*2.1); s *= 1+.035*(self.beat(t) if self.beat else 0)
        for n in self.nods:
            if 0 <= t-n < .32: rot += 6*math.sin((t-n)/.32*math.pi)
        for n in self.shakes:
            if n-.02 <= t < n+.7: rot += 11*math.sin((t-n)*22)*math.exp(-(t-n)*4)
        return x, y+7*math.sin(t*2.6), s, rot

    def box(self, t, inset=30):
        x, y, s, _ = self.at(t); w, h = self.img.size[0]*s/2, self.img.size[1]*s/2
        return (x-w+inset, y-h+inset, x+w-inset, y+h-inset)

    def draw(self, cv, t):
        x, y, s, r = self.at(t); return paste(cv, self.img, x, y, s, 1., r)


# ---------------- guide dot
class Dot:
    """hits: list of (t, x, y). The dot orbits `home` and dashes to each hit 0.2 s before it (arc), ripples on arrival,
    then springs back in 0.24 s. Trail length grows with speed. Feed it every new element (morph state, label, card, button)."""
    def __init__(self, col, r=21, glow=60, home=(540, 1000), orbit=(330, 250), spark_cols=None):
        self.col = tuple(col); self.D = soft_dot(r, col); self.G = soft_dot(glow, col, 80).filter(ImageFilter.GaussianBlur(12))
        self.home_c, self.orb = home, orbit; self.sp = [soft_dot(6, c) for c in (spark_cols or [col])]

    def pos(self, t, hits):
        hx_, hy_ = self.home_c[0]+self.orb[0]*math.cos(t*2.4), self.home_c[1]+self.orb[1]*math.sin(t*1.7)
        for th, x, y in hits:
            if th-.2 <= t < th+.24:
                if t < th: q = eo((t-(th-.2))/.2); return hx_+(x-hx_)*q, hy_+(y-hy_)*q-90*math.sin(math.pi*q), 1., None
                q = eo((t-th)/.24); return x+(hx_-x)*q, y+(hy_-y)*q, .5, (x, y, (t-th)/.45)
        return hx_, hy_, 0., None

    def draw(self, cv, t, hits):
        hits = sorted(hits)
        for k in range(9, 0, -1):
            px, py, sp, _ = self.pos(t-k/120, hits); paste(cv, self.D, px, py, 1-k*.07, (.45*(1-k/10))*(.35+.65*sp))
        px, py, sp, rg = self.pos(t, hits)
        if rg: ring(cv, rg[0], rg[1], rg[2], self.col, self.sp)
        paste(cv, self.G, px, py); paste(cv, self.D, px, py); return (px, py)


# ---------------- captions
class Captions:
    """words: [dict(t=text, s=start, e=end)], phrases: [(first_word_index, last_word_index)].
    Word-by-word reveal on the spoken time, active word on a highlight chip, auto-wrap at maxw, card behind."""
    def __init__(self, words, phrases, fonts, ink, hi, hi_text=(255, 255, 255), card=(255, 255, 255), y=1465, size=80, maxw=840, lh=104):
        self.W, self.P, self.f = words, phrases, fonts; self.ink, self.hi, self.hit, self.card = tuple(ink), tuple(hi), tuple(hi_text), tuple(card)
        self.y, self.size, self.maxw, self.lh = y, size, maxw, lh

    def draw(self, cv, t, boxes=None):
        cur = None
        for k, (a, b) in enumerate(self.P):
            nxt = min(self.W[self.P[k+1][0]]['s'], self.W[b]['e']+.5) if k+1 < len(self.P) else self.W[b]['e']+.5
            if self.W[a]['s']-.02 <= t < nxt: cur = (a, b, nxt)
        if not cur: return
        a, b, nxt = cur; out = clamp((nxt-t)/.08); words = self.W[a:b+1]; sp = 20
        tws = [sprite(w['t'], self.size, self.ink, self.f.bold)[1] for w in words]; lines, ln, cw = [], [], 0
        for w, tw in zip(words, tws):
            if ln and cw+sp+tw > self.maxw: lines.append(ln); ln, cw = [], 0
            cw += (sp if ln else 0)+tw; ln.append((w, tw))
        lines.append(ln); y0 = self.y-(len(lines)-1)*self.lh/2
        bw = max(sum(tw for _, tw in l)+sp*(len(l)-1) for l in lines)
        cb = paste(cv, pill(bw+70, 120+self.lh*(len(lines)-1), self.card, r=40, shadow=50, scol=self.hi), 540, self.y+6, (.94+.06*spring((t-self.W[a]['s'])/.3))/SS, .93*out)
        if cb is not None and boxes is not None: boxes.append((540-(bw+70)/2, self.y+6-(60+self.lh*(len(lines)-1)/2), 540+(bw+70)/2, self.y+6+(60+self.lh*(len(lines)-1)/2)))
        for li, l in enumerate(lines):
            lw = sum(tw for _, tw in l)+sp*(len(l)-1); x = 540+lw/2; y = y0+li*self.lh
            for w, tw in l:                                  # right-to-left placement
                cx = x-tw/2; x -= tw+sp
                if t < w['s']-.03: continue
                wi = self.W.index(w); nxt_s = self.W[wi+1]['s']-.03 if wi+1 < len(self.W) else 1e9
                act = w['s']-.03 <= t < min(w['e']+.1, nxt_s); q = spring((t-w['s']+.03)/.32)   # one highlighted word at a time
                if act: paste(cv, pill(tw+24, 90, self.hi, r=28), cx, y+6, (.85+.15*q)/SS, out)
                s_, _ = sprite(w['t'], self.size, self.hit if act else self.ink, self.f.bold)
                paste(cv, s_, cx, y+20*(1-eo(clamp((t-w['s']+.03)/.2))), (.7+.3*q)/SS, out*clamp((t-w['s']+.05)/.07))


def label_box(txt, x, y, fonts, ink, sc=1., size=44, num=None):
    """The exact box label() will occupy (after clamping inside the frame) - test it against the host box BEFORE drawing."""
    _, w = sprite(txt, size, ink, fonts.bold); bw = w+78+(58 if num else 0); x = min(W-bw/2*sc-18, max(bw/2*sc+18, x))
    return (x-bw/2*sc, y-39*sc, x+bw/2*sc, y+39*sc)


def label(cv, txt, x, y, fonts, ink, dot_col, a=1., sc=1., card=(255, 255, 255), size=44, num=None, num_col=None, hot=0.):
    """Map label pill with a coloured dot (and optional route number). Clamped inside the frame. Returns its box."""
    s, w = sprite(txt, size, ink, fonts.bold); bw = w+78+(58 if num else 0)
    x = min(W-bw/2*sc-18, max(bw/2*sc+18, x)); xr = x+bw/2*sc
    paste(cv, pill(bw, 78, card, shadow=60, scol=dot_col), x, y, sc/SS, a); paste(cv, soft_dot(12, dot_col), xr-32*sc, y, sc, a)
    paste(cv, s, xr-(58+w/2)*sc, y-2*sc, sc/SS, a)
    if num is not None:
        bx = xr-(58+w+12+27)*sc; paste(cv, pill(54, 54, num_col or dot_col), bx, y, sc*(1+.18*hot)/SS, a)
        ns, _ = sprite('٠١٢٣٤٥٦٧٨٩'[num % 10], 36, (255, 255, 255), fonts.bold); paste(cv, ns, bx, y-2*sc, sc/SS, a)
    return (x-bw/2*sc, y-39*sc, x+bw/2*sc, y+39*sc)


# ---------------- QC
def inter(a, b, pad=0):
    return not (a[2] < b[0]-pad or a[0] > b[2]+pad or a[3] < b[1]-pad or a[1] > b[3]+pad)


class QC:
    """Per frame: qc.face(box) for the sticker/face, qc.text(box) for every text/card; qc.end(fi) records overlaps.
    Also flags text in the unsafe zones (top 250 px, bottom 380 px) when safe=True."""
    def __init__(self, safe_top=250, safe_bottom=380): self.over, self.unsafe = [], []; self._f, self._t = [], []; self.st, self.sb = safe_top, safe_bottom
    def face(self, b):
        if b: self._f.append(b)
    def text(self, b, safe=True):
        if b: self._t.append((b, safe))
    def end(self, fi):
        for f in self._f:
            for b, _ in self._t:
                if inter(f, b): self.over.append((fi, tuple(int(v) for v in b)))
        for b, safe in self._t:
            if safe and (b[1] < self.st or b[3] > H-self.sb): self.unsafe.append((fi, tuple(int(v) for v in b)))
        self._f, self._t = [], []
    def report(self):
        fo = sorted(set(f for f, _ in self.over)); fu = sorted(set(f for f, _ in self.unsafe))
        return dict(face_overlap_frames=len(fo), first_overlaps=self.over[:5], unsafe_frames=len(fu), first_unsafe=self.unsafe[:5])


# ---------------- output
class Encoder:
    def __init__(self, path, w=W, h=H, fps=30, crf=17):
        self.p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                                   '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    def write(self, im): self.p.stdin.write(im.convert('RGB').tobytes())
    def close(self): self.p.stdin.close(); self.p.wait()
    def __enter__(self): return self
    def __exit__(self, *a): self.close()


def sheet(ims, path, cols=6, tw=216, th=384, labels=None, fonts=None):
    rows = (len(ims)+cols-1)//cols; s = Image.new('RGB', (tw*min(cols, len(ims)), th*rows), (20, 20, 20))
    for i, im in enumerate(ims):
        s.paste(im.resize((tw, th)), ((i % cols)*tw, (i//cols)*th))
        if labels: ImageDraw.Draw(s).text(((i % cols)*tw+6, (i//cols)*th+4), str(labels[i]), fill=(255, 255, 0))
    s.save(path, quality=88); return path


def mux(video, audio, out):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-i', audio, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    return out
