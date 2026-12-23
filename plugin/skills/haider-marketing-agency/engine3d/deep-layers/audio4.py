"""Music + motion SFX (whoosh, swoosh, impact, riser, scroll ticks) for the fast 3D-layers ad. Stereo, all synthesized."""
import numpy as np, wave, json
SR = 44100
import os
OD = os.environ.get('OD', os.path.join(os.environ.get('WORK', os.getcwd()), 'out6'))
E = json.load(open(OD + '/events.json'))
DUR = E['dur']; N = int(SR * DUR) + SR // 2
rng = np.random.default_rng(5)
mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))
BPM = 124; BEAT = 60 / BPM


def tt(d): return np.arange(int(d * SR)) / SR
def hz(m): return 440 * 2 ** ((m - 69) / 12)


def add(buf, t, x, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    if x.ndim == 1:
        l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
        x = np.stack([x * l, x * r], 1) * 1.41
    j = min(N, i + len(x)); buf[i:j] += x[:j - i] * g


def onepole(x, a):  # lowpass, a in (0,1)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y


def svf_bp(x, f, q=.7):
    """state-variable bandpass with time-varying cutoff f (array, Hz)"""
    lp = bp = 0.0; y = np.empty_like(x)
    F = 2 * np.sin(np.pi * np.clip(f, 20, SR / 6) / SR); Q = 1 / q
    for i in range(len(x)):
        hp = x[i] - lp - Q * bp
        bp += F[i] * hp; lp += F[i] * bp; y[i] = bp
    return y


# ---------- motion SFX ----------
def whoosh(d, direction=1.0, lo=350, hi=2600):
    """air whoosh: noise through a band-pass that sweeps up then down, stereo pan across"""
    t = tt(d); n = rng.standard_normal(len(t))
    p = t / d
    f = lo + hi * np.sin(np.pi * p) ** 1.5
    y = svf_bp(n, f, .9)
    env = np.sin(np.pi * np.clip(p, 0, 1)) ** 2 * (0.6 + .4 * p)
    y = y * env; y /= (np.abs(y).max() + 1e-9)
    pan = direction * (p * 2 - 1) * .8
    L = y * np.sqrt((1 - pan) / 2); R = y * np.sqrt((1 + pan) / 2)
    return np.stack([L, R], 1) * 1.3


def swoosh(d=.32):
    """short bright swish for flying layers"""
    t = tt(d); n = rng.standard_normal(len(t)); p = t / d
    f = 1500 + 5000 * p ** 1.3
    y = svf_bp(n, f, 1.4) * np.sin(np.pi * p) ** 1.5
    return y / (np.abs(y).max() + 1e-9)


def impact():
    t = tt(1.1)
    f = 48 + 90 * np.exp(-t * 22)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    n = rng.standard_normal(len(t)); crack = onepole(n, .25) * np.exp(-t * 38)
    tail = onepole(rng.standard_normal(len(t)), .02) * np.exp(-t * 3) * .6
    y = sub * 1.0 + crack * .7 + tail
    return y / (np.abs(y).max() + 1e-9)


def riser(d):
    t = tt(d); p = t / d; n = rng.standard_normal(len(t))
    y = svf_bp(n, 400 + 5200 * p ** 2, 1.2) * p ** 2
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * p ** 2) / SR) * p ** 3 * .35
    y = y / (np.abs(y).max() + 1e-9) + tone
    return y * np.minimum(1, (d - t) / .03)


def pop():
    t = tt(.12); f = 900 * np.exp(-t * 16) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 34)


def tick():
    t = tt(.04); return np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 110)


def thud():
    t = tt(.22); f = 130 * np.exp(-t * 20) + 55
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)


def chime(f0, d=1.3):
    t = tt(d); x = 0
    for k, m in enumerate((1, 2, 3)): x = x + np.sin(2 * np.pi * f0 * m * t) * np.exp(-t * (3 + 2 * k)) / m
    return x * np.minimum(1, t / .004)


def swirl(d):
    """spinning whoosh: pans left-right while sweeping"""
    t = tt(d); p = t / d; n = rng.standard_normal(len(t))
    y = svf_bp(n, 600 + 3000 * np.sin(np.pi * p), 1.1) * np.sin(np.pi * p) ** 2
    y /= (np.abs(y).max() + 1e-9)
    pan = np.sin(2 * np.pi * 3 * p)
    return np.stack([y * np.sqrt((1 - pan) / 2), y * np.sqrt((1 + pan) / 2)], 1) * 1.3


def vertigo(d):
    """dolly-zoom swell: falling tone + low air"""
    t = tt(d); p = t / d
    tone = np.sin(2 * np.pi * np.cumsum(420 - 260 * p) / SR) * np.sin(np.pi * p) * .5
    air = svf_bp(rng.standard_normal(len(t)), 250 + 500 * p, .8) * np.sin(np.pi * p)
    y = tone + air / (np.abs(air).max() + 1e-9) * .6
    return y / (np.abs(y).max() + 1e-9)


# ---------- music ----------
def kick():
    t = tt(.26); f = 50 + 120 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
def hat():
    t = tt(.05); n = rng.standard_normal(len(t)); n = n - np.concatenate([[0], n[:-1]])
    return n * np.exp(-t * 95) * .45
def clap():
    t = tt(.18); n = rng.standard_normal(len(t))
    e = np.exp(-t * 26) + .5 * np.exp(-((t - .012) * 300) ** 2) + .4 * np.exp(-((t - .024) * 300) ** 2)
    return n * e * .5
def bass(m, d):
    t = tt(d); f = hz(m)
    x = np.tanh(2.2 * np.sin(2 * np.pi * f * t)) * .7 + .3 * np.sin(2 * np.pi * 2 * f * t)
    return x * np.minimum(1, t / .008) * np.exp(-t * 2.6)
def pluck(m, d=.26):
    t = tt(d); f = hz(m)
    x = np.sin(2 * np.pi * f * t) * .7 + np.sin(2 * np.pi * 2 * f * t) * .25 + np.sign(np.sin(2 * np.pi * f * t)) * .12
    return x * np.exp(-t * 14) * np.minimum(1, t / .003)
def pad(ms, d):
    t = tt(d); x = 0
    for m in ms:
        f = hz(m); x = x + np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.005 * t)
    return x * np.minimum(1, t / .4) * np.minimum(1, (d - t) / .3) / len(ms)


chords = [([57, 60, 64], 33), ([53, 57, 60], 29), ([48, 52, 55], 36), ([55, 59, 62], 31)]
end = DUR - .9
nb = int(DUR / BEAT) + 1
for b in range(nb):
    t = b * BEAT
    if t > end: break
    add(mus, t, kick(), .95)
    add(mus, t + BEAT / 2, hat(), .55, .25)
    add(mus, t + BEAT * .75, hat(), .3, -.25)
    if b % 2 == 1: add(mus, t, clap(), .45)
for bar in range(int(DUR / (4 * BEAT)) + 1):
    t = bar * 4 * BEAT
    if t > end: break
    ch, bm = chords[bar % 4]
    for q in range(8): add(mus, t + q * BEAT / 2, bass(bm, BEAT * .48), .42)
    add(mus, t, pad(ch, 4 * BEAT), .14)
    arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 24, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12]
    for e in range(8): add(mus, t + e * BEAT / 2, pluck(arp[e]), .17, (-.4 if e % 2 else .4))
add(mus, end, kick(), 1.0); add(mus, end, pad(chords[0][0], 1.2), .2)
tm = np.arange(N) / SR
mus *= np.clip((DUR + .3 - tm) / .8, 0, 1)[:, None]
# duck music under impacts
for k in E['impact']:
    i0 = int(k * SR); i1 = min(N, i0 + int(.5 * SR))
    mus[i0:i1] *= (1 - .45 * np.exp(-np.arange(i1 - i0) / SR * 6))[:, None]

# ---------- place SFX ----------
for t0, d, s in E['whoosh']: add(sfx, t0 - .05, whoosh(max(.35, min(1.1, d)), s), .55)
for t0, d, m, s in E.get('moves', []):
    d = max(.3, min(1.4, d))
    if m == 'whip': add(sfx, t0 + d * .15, whoosh(d * .7, s, 600, 3400), .75)
    elif m == 'spiral': add(sfx, t0, swirl(d), .6)
    elif m == 'push': add(sfx, t0, riser(d * .85), .35); add(sfx, t0 + d - .02, impact(), .45)
    elif m == 'orbit': add(sfx, t0 - .1, whoosh(d * 1.3, s, 250, 1500), .45)
    elif m == 'crane': add(sfx, t0, whoosh(d * 1.1, s, 180, 1200), .55); add(sfx, t0 + d * .5, riser(d * .5), .2)
    elif m == 'dolly': add(sfx, t0 + d * .4, vertigo(1.4), .5)
    elif m == 'tilt': add(sfx, t0, whoosh(d, s, 400, 2200), .5)
    elif m == 'slide': add(sfx, t0, whoosh(d * .9, s, 900, 2000), .42)
    elif m == 'reveal': add(sfx, t0, whoosh(d * 1.3, s, 200, 1600), .55)
    else: add(sfx, t0 - .05, whoosh(d, s), .55)
for k in E['swoosh']: add(sfx, k, swoosh(), .28, float(rng.uniform(-.6, .6)))
for k in E['land']: add(sfx, k, thud(), .45); add(sfx, k, pop(), .22)
for k in E['impact']: add(sfx, k, impact(), .9)
for a, b in E['riser']: add(sfx, a, riser(b - a), .38)
for k in E['pop']: add(sfx, k, pop(), .13, float(rng.uniform(-.3, .3)))
for k in E['tick']: add(sfx, k, tick(), .3)
s0, s1 = E['scroll']   # fast feed scroll: ticks slowing down
t = s0
while s1 > s0 and t < s1:
    add(sfx, t, tick(), .16, float(rng.uniform(-.5, .5)))
    p = (t - s0) / (s1 - s0); t += .045 + .2 * p ** 2
if s1 > s0: add(sfx, s0, whoosh(.9, -1), .5)
for i, f in enumerate((1046.5, 1318.5, 1568.0)): add(sfx, E['chime'] + i * .1, chime(f), .3)

mix = mus * .42 + sfx * .8
mix = np.tanh(mix * 1.05) * .92
mix = mix[:int(SR * DUR)]
pcm = (mix * 32767).astype(np.int16)
with wave.open(OD + '/mix.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', float(np.abs(mix).max()), DUR)
