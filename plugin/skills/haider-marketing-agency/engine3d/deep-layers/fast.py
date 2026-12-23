"""Fast cut of the deep-layers ad: time-remap (faster holds/moves), camera punches on hits, real motion blur on fast moves."""
import sys, os, json, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deep3d as D

OUT = os.path.join(os.environ.get('WORK', os.getcwd()), 'out6'); os.makedirs(OUT, exist_ok=True)
FPS = 30
# scene-time segments and their speed (scene seconds per output second)
SEG = [(0.0, 1.15), (2.6, 1.45), (4.85, 1.4), (8.3, 1.6), (11.1, 1.4), (13.2, 1.4), (15.2, 1.45), (18.2, 1.3), (20.6, 1.4), (23.3, 1.4), (26.0, 1.45)]
SCENE_END = 29.0


def speed_raw(ts):
    s = SEG[0][1]
    for t0, v in SEG:
        if ts >= t0: s = v
    return s


# build smooth mapping scene->output
_ts = np.arange(0, SCENE_END + 1e-9, 1 / 600)
_v = np.array([speed_raw(x) for x in _ts])
k = int(.35 * 600); ker = np.ones(k) / k
_vs = np.convolve(np.pad(_v, (k // 2, k - k // 2 - 1), mode='edge'), ker, mode='valid')
_to = np.concatenate([[0], np.cumsum((1 / 600) / _vs[:-1])])
DUR = float(_to[-1])


def scene_t(to): return float(np.interp(to, _to, _ts))
def out_t(ts): return float(np.interp(ts, _ts, _to))


# camera punches (scene times): caption starts + layer landings + card arrivals
PUNCH = [c[0] + .1 for c in D.CAPS if c[0] > 0] + [D.IN_T[k] for k in D.IN_T] + [2.7, 11.15, 13.15]
SHAKE = [18.62]
_cam0 = D.camera


def camera(t):
    cam, pos, tgt = _cam0(t)
    push = 0.0
    for p in PUNCH:
        d = t - p
        if 0 <= d < .6: push += 70 * math.exp(-d * 9) * (1 - math.exp(-d * 60))
    roll = 0.0
    for p in SHAKE:
        d = t - p
        if 0 <= d < .7: roll += .03 * math.exp(-d * 7) * math.sin(d * 55); push += 120 * math.exp(-d * 8) * (1 - math.exp(-d * 60))
    if push == 0 and roll == 0: return cam, pos, tgt
    pos2 = pos + cam.f * push
    c0 = D.Cam(pos2, tgt + cam.f * push, 0.0)
    base_roll = math.atan2(float(cam.r @ c0.d), float(cam.r @ c0.r))
    return D.Cam(pos2, tgt + cam.f * push, base_roll + roll), pos2, tgt + cam.f * push


D.camera = camera


def cam_speed(ts, dt):
    a = _cam0(ts)[1]; b = _cam0(min(SCENE_END, ts + dt))[1]
    return float(np.linalg.norm(b - a)) / dt


def render(to):
    ts = scene_t(to)
    dts = scene_t(min(DUR, to + 1 / FPS)) - ts
    v = cam_speed(ts, max(1e-3, dts))           # world units per scene second
    vs = v * dts                                   # displacement within one output frame
    n = 1 if vs < 25 else (3 if vs < 90 else 5)
    if n == 1: return D.frame(ts)
    acc = np.zeros((D.H, D.W, 3), np.float32)
    for i in range(n):
        acc += D.frame(ts + dts * .55 * (i / (n - 1) - .5))
    return (acc / n).astype(np.uint8)


def events():
    D._anchors()
    E = {}
    E['pop'] = [out_t(x) for x in D.caption_words()]
    E['tick'] = [out_t(h) for h, _ in D.hit_targets()]
    E['land'] = [out_t(D.IN_T[k]) for k in D.IN_T] + [out_t(x) for x in (11.15, 13.15, 23.6, 26.3, 26.85)]
    E['impact'] = [out_t(2.68), out_t(18.62)]
    E['whoosh'] = []
    for kk in range(1, len(D.CAMK)):
        t0, p0 = D.CAMK[kk - 1][0], np.array(D.CAMK[kk - 1][1]); t1, p1 = D.CAMK[kk][0], np.array(D.CAMK[kk][1])
        if np.linalg.norm(p1 - p0) > 700: E['whoosh'].append((out_t(t0), out_t(t1) - out_t(t0), float(np.sign((p1 - p0)[0]) or 1)))
    E['swoosh'] = [out_t(D.IN_T[k] - .5) for k in D.IN_T] + [out_t(4.9), out_t(8.2)]
    E['riser'] = [(out_t(14.3), out_t(15.3)), (out_t(17.5), out_t(18.55))]
    E['scroll'] = (0.0, out_t(2.6))
    E['chime'] = out_t(27.2)
    E['dur'] = DUR
    json.dump(E, open(OUT + '/events.json', 'w'))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'info':
        print('DUR', DUR, 'frames', int(round(DUR * FPS)))
    elif mode == 'still':
        for x in sys.argv[2:]:
            cv2.imwrite(f'{OUT}/s_{x}.jpg', cv2.cvtColor(render(float(x)), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif mode == 'events':
        events()
    else:
        a, b, tag = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{D.W}x{D.H}', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', f'{OUT}/part_{tag}.mp4'], stdin=subprocess.PIPE)
        for n in range(a, b):
            p.stdin.write(render(n / FPS).tobytes())
        p.stdin.close(); p.wait()
