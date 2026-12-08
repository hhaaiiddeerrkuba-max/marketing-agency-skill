"""Camera + timing maths shared by the 3D render and the 2D overlay (so labels sit exactly on 3D points).

Key ideas (all learned on the Claude-map reels):
- A camera path is a list of keys (time, position, target, roll[, fov]). Time -> key index uses PCHIP (monotone, no overshoot in time),
  and position/target/roll use Catmull-Rom between keys, so the camera never stops dead at a key and never goes backwards in time.
- proj() uses exactly the shader's ray maths (uv = (frag - res/2)/res.y, f = .5/tan(fov/2), roll), so a world point lands on the
  same pixel in Python as in the render. Use it for labels, dot targets, sticker no-go boxes.
- dive_match(): the "camera dives into the phone screen" cut. Render the next scene into the phone texture at FOV_TEX, push the
  phone camera to DIST where the screen fills the frame, then cut/cross-fade to the full-frame scene rendered at the matched fov.
"""
import math
import numpy as np

FPS = 30


# ---------------- easing
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ss(x): x = clamp(x); return x*x*(3-2*x)
def eio(x): x = clamp(x); return .5-.5*math.cos(math.pi*x)            # ease in-out (sine)
def eo(x): x = clamp(x); return 1-(1-x)**3                            # ease out (cubic)
def ei(x): x = clamp(x); return x**3
def spring(x, k=6., w=9.):                                           # 0 -> 1 with a soft overshoot (never use for things sliding toward a face)
    return 0. if x <= 0 else 1-math.exp(-k*x)*math.cos(w*x)
def pulse(t, t0, width=.35): return math.exp(-((t-t0)/width)**2)     # glow / highlight bump around t0
def pop(t, t0, d=.4, over=.28):                                       # scale-in 0 -> 1 with overshoot, for 3D objects (uPop)
    q = (t-t0)/d; return 0. if q <= 0 else (1+over*math.sin(math.pi*q) if q < 1 else 1.)
def beat(t, bpm=96., decay=7.):                                       # 1 on every beat, decays; drive uBeat and small bounces
    b = 60./bpm; x = (t % b)/b; return math.exp(-x*decay)


# ---------------- paths
def _cr(arr, u):
    i = int(min(len(arr)-2, max(0, math.floor(u)))); f = u-i
    p0, p1, p2, p3 = arr[max(0, i-1)], arr[i], arr[i+1], arr[min(len(arr)-1, i+2)]
    return .5*((2*p1)+(-p0+p2)*f+(2*p0-5*p1+4*p2-p3)*f*f+(-p0+3*p1-3*p2+p3)*f**3)


class Path:
    """keys: [(t, pos, tgt, roll), ...] or with a 5th value fov. Times must increase.
    hold=True keeps the first/last key outside the time range."""
    def __init__(self, keys):
        from scipy.interpolate import PchipInterpolator
        self.keys = sorted(keys, key=lambda k: k[0]); n = len(self.keys)
        if n == 1: self.keys = self.keys*2; self.keys[1] = (self.keys[0][0]+1,)+tuple(self.keys[0][1:]); n = 2
        self.t = np.array([k[0] for k in self.keys], float)
        self.tu = PchipInterpolator(self.t, np.arange(n, dtype=float))
        self.pos = np.array([k[1] for k in self.keys], float); self.tgt = np.array([k[2] for k in self.keys], float)
        self.roll = np.array([(k[3] if len(k) > 3 else 0.) for k in self.keys], float)
        self.fov = np.array([(k[4] if len(k) > 4 else np.nan) for k in self.keys], float)

    def u(self, t): return float(self.tu(min(max(t, self.t[0]), self.t[-1])))

    def __call__(self, t):
        """-> dict(cam, tgt, roll[, fov])"""
        u = self.u(t); out = dict(cam=_cr(self.pos, u).tolist(), tgt=_cr(self.tgt, u).tolist(), roll=float(_cr(self.roll, u)))
        if not np.isnan(self.fov).any(): out['fov'] = float(_cr(self.fov, u))
        return out


class OrbitPath:
    """Camera keys as angles around a target: (t, target(x,y,z), distance, azimuth deg, elevation deg[, roll rad[, fov]]).
    Elevation 0 = eye level with the target, 90 = straight down (kept at 89.4 so the image never flips). Azimuth 0 = camera on +z.
    Values are blended like Path (PCHIP time + Catmull-Rom), so the camera keeps moving through every key.
    ymin: lowest camera height (keeps eye-level shots above the ground when the spline dips). Keep eye-level cameras out of car lanes."""
    def __init__(self, keys, ymin=None):
        rows = []; self.ymin = ymin
        for k in keys:
            t, tg, d, az, el = k[:5]; roll = k[5] if len(k) > 5 else 0.; fov = k[6] if len(k) > 6 else np.nan
            rows.append((t, list(tg), d, math.radians(az), math.radians(min(89.4, max(-10., el))), roll, fov))
        rows.sort(key=lambda r: r[0]); self.rows = rows
        from scipy.interpolate import PchipInterpolator
        self.t = np.array([r[0] for r in rows], float); self.tu = PchipInterpolator(self.t, np.arange(len(rows), dtype=float))
        self.v = np.array([r[1]+[r[2], r[3], r[4], r[5]] for r in rows], float); self.fov = np.array([r[6] for r in rows], float)

    def __call__(self, t):
        u = float(self.tu(min(max(t, self.t[0]), self.t[-1]))); x, y, z, d, az, el, roll = _cr(self.v, u)
        el = min(math.radians(89.4), max(0., el)); c = math.cos(el); cy = y+d*math.sin(el)
        if self.ymin is not None: cy = max(cy, self.ymin)                     # never dip under the ground between keys
        out = dict(cam=[x+d*c*math.sin(az), cy, z+d*c*math.cos(az)], tgt=[x, y, z], roll=float(roll), el=math.degrees(el))
        if not np.isnan(self.fov).any(): out['fov'] = float(_cr(self.fov, u))
        return out


def orbit(t, t0, t1, centre, radius, height, a0, a1, look_y=None, roll=0.):
    """Circular move around a point from angle a0 to a1 (radians), eased."""
    a = a0+(a1-a0)*eio((t-t0)/(t1-t0)); c = np.array(centre, float)
    return dict(cam=[c[0]+math.cos(a)*radius, height, c[2]+math.sin(a)*radius], tgt=[c[0], c[1] if look_y is None else look_y, c[2]], roll=roll)


def whip(view, t, t0, t1, angle=1.4, roll=.25, out=True):
    """Whip-pan: swing the look direction by `angle` around y. out=True accelerates away (leave a scene),
    out=False decelerates in (arrive). Put a white flash / motion blur on the overlay at the fastest frame."""
    k = clamp((t-t0)/(t1-t0)); e = k*k if out else 1-(1-k)**3
    a = angle*e if out else angle*(1-e)
    pos = np.array(view['cam'], float); v = np.array(view['tgt'], float)-pos; c, s = math.cos(-a), math.sin(-a)
    v = np.array([v[0]*c-v[2]*s, v[1], v[0]*s+v[2]*c]); r = dict(view); r['tgt'] = (pos+v).tolist(); r['roll'] = view.get('roll', 0.)+(roll*k if out else roll*(1-e)); return r


# ---------------- device (phone) helpers
def rot3(yaw=0., pitch=0., roll=0.):
    ca, sa, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Ry@Rx@Rz


def dive_match(fov_dev=.75, dist=2.6, screen_half_h=1.49, fov_tex=1.0):
    """Returns the fov for the full-frame scene that matches what the phone screen showed at the cut.
    fov_dev: camera fov while filming the phone; dist: camera distance at the cut; screen_half_h: half height of the lit screen
    (uDev.y - uScreenIn); fov_tex: fov used to render the next scene into the phone texture."""
    f = .5/math.tan(fov_dev/2)
    return 2*math.atan((.5*dist/f)/screen_half_h*math.tan(fov_tex/2))


def device_view(t, t0, t1, far=6.35, near=2.6, yaw0=-.30, pitch0=.08, lift=.48, sway=True, beat_fn=None, shake_at=None, out=False):
    """Phone floating in front of the camera; between t0 and t1 the camera dives into the screen (or out of it when out=True).
    Returns dict(cam, tgt, fov is NOT set, uPM, uPP) ready for the shader. shake_at: time of a «no» head-shake of the phone."""
    q = eio((t-t0)/(t1-t0)); q = 1-q if out else q; qq = q**1.5
    kick = (.05*beat_fn(t) if beat_fn else 0.)*(1-q)
    no = .22*math.sin((t-shake_at)*26)*math.exp(-(t-shake_at)*4) if (shake_at is not None and t > shake_at) else 0.
    sw = (.10*math.sin(t*2.6)+.05*math.sin(t*5.1)) if sway else 0.
    yaw = (yaw0+sw+no)*(1-q); pitch = (pitch0+kick)*(1-q); roll = (.05*math.sin(t*1.9)+.06*kick)*(1-q); bob = .05*math.sin(t*2.1)*(1-q)
    z = far+(near-far)*qq-(.25*beat_fn(t) if beat_fn else 0.)*(1-q); ty = lift*(1-q)
    R = rot3(yaw, pitch, roll)
    return dict(cam=[0., .1*(1-q), z+.075], tgt=[0., ty+bob, .075*q], roll=0., uPM=R.flatten().tolist(), uPP=[0, bob, 0], R=R, q=q)


# ---------------- projection (identical to the shader)
def basis(cam, tgt, roll=0.):
    cam, tgt = np.array(cam, float), np.array(tgt, float); fw = tgt-cam; fw /= np.linalg.norm(fw)
    rt0 = np.cross(fw, [0, 1, 0]); rt0 /= np.linalg.norm(rt0); up0 = np.cross(rt0, fw)
    rt = rt0*math.cos(roll)+up0*math.sin(roll); up = up0*math.cos(roll)-rt0*math.sin(roll); return cam, fw, rt, up


def proj(view, P, W=1080, H=1920):
    """view: dict(cam, tgt, fov, roll). Returns (x, y, depth) in output pixels or None when behind the camera."""
    cam, fw, rt, up = basis(view['cam'], view['tgt'], view.get('roll', 0.)); f = .5/math.tan(view['fov']/2)
    v = np.array(P, float)-cam; x, y, z = v@rt, v@up, v@fw
    if z <= .05: return None
    return (x*f/z*H+W/2, H/2-y*f/z*H, z)


def device_point(view, lx, ly, dev=(.74, 1.56, .075), W=1080, H=1920):
    """Screen pixel of a point on the phone screen given in local units (lx, ly). view needs cam,tgt,fov,uPM,uPP."""
    R = np.array(view['uPM']).reshape(3, 3); wpt = R@np.array([lx, ly, dev[2]+.001])+np.array(view['uPP'])   # shader: local = R^T (p - pp)
    return proj(view, wpt, W, H)


def hub_pos(i, n, ring):
    """World position (base) of district i on the hub ring; same formula as bpos() in the shader."""
    a = i*2*math.pi/max(n, 1)+.3; r = ring*(1+.08*math.sin(i*1.7)); return np.array([math.cos(a)*r, 0., math.sin(a)*r])
