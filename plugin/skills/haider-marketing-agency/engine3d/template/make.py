"""Runner for a 3D video. Never edit this file per video: edit plan.py.

    python3 make.py check                 # fonts/glyphs, shots cover the whole duration, timings sane
    python3 make.py stills 0.5 1.8 3.2    # 3D + overlay stills -> stills.jpg (look at them before any full render)
    python3 make.py 3d [f0 f1]            # render 3D frames to f3d/ (resumable, cached: only missing frames render)
    python3 make.py redo f0 f1            # re-render a frame range after changing that part of the 3D (others stay cached)
    python3 make.py comp                  # overlay all frames -> silent.mp4 + QC report (face overlaps, unsafe text)
    python3 make.py audio                 # plan.sound() -> audio.wav at -14 LUFS
    python3 make.py mux                   # final  <NAME>.mp4
    python3 make.py qc 0.5 2 4            # frames pulled from the FINAL mp4 -> final_qc.jpg
    python3 make.py all                   # check, 3d, comp, audio, mux, qc
"""
import asyncio, glob, json, math, os, sys, subprocess, time


def _engine():
    for p in (os.environ.get('ENGINE3D'), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'),
              *glob.glob('/root/.claude/skills/**/engine3d', recursive=True), *glob.glob('/mnt/skills/**/engine3d', recursive=True)):
        if p and os.path.exists(os.path.join(p, 'scene.html')): return os.path.abspath(p)
    sys.exit('engine3d not found: set ENGINE3D=/path/to/haider-studio/engine3d')


sys.path.insert(0, _engine())
from PIL import Image
import r3d, cam, overlay as O
import plan as P

FPS = P.FPS; NF = int(round(P.DUR*FPS)); F3D = 'f3d'


def shot_at(t):
    for s in P.SHOTS:
        if s.t0 <= t < s.t1: return s
    return P.SHOTS[-1] if t >= P.SHOTS[-1].t1 else P.SHOTS[0]


def next_shot(s):
    i = P.SHOTS.index(s); return P.SHOTS[i+1] if i+1 < len(P.SHOTS) else None


async def render_shot(r, s, t, w=None, h=None, fov=None, inner_depth=0):
    """Render one shot at time t. A device shot whose screen shows another shot (s.inner) renders that one first into slot 0."""
    v = s.view(t); u = dict(P.PAL.uniforms()); u.update(uScene=s.scene, uT=t, uBeat=cam.beat(t, P.BPM))
    u.update(s.uniforms(t) if s.uniforms else {}); u.update(uCam=v['cam'], uTgt=v['tgt'], uRoll=v.get('roll', 0.), uFov=fov or v.get('fov', s.fov))
    for k in ('uPM', 'uPP'):
        if k in v: u[k] = v[k]
    scr = s.screen(t) if s.screen else None
    mix = s.inner_mix(t) if (s.inner is not None and s.inner_mix) else 0.
    if mix > .001 and inner_depth == 0:
        inner = P.SHOTS[s.inner]; sw, sh = s.screen_px
        im_in, _ = await render_shot(r, inner, t, sw, sh, fov=s.fov_tex, inner_depth=1)
        im_in = im_in.resize((sw, sh)); scr = Image.blend(scr.resize((sw, sh)).convert('RGB'), im_in, mix) if scr is not None else im_in
    if scr is not None: await r.tex(0, scr)
    if s.card: await r.tex(1, s.card(t))
    im = await r.frame(u, w, h)
    meta = dict(t=t, scene=s.scene, shot=P.SHOTS.index(s), cam=u['uCam'], tgt=u['uTgt'], fov=u['uFov'], roll=u['uRoll'])
    if 'uPM' in u: meta.update(uPM=list(map(float, u['uPM'])), uPP=list(map(float, u['uPP'])))
    return im, meta


async def frame3d(r, f):
    t = f/FPS; s = shot_at(t); im, meta = await render_shot(r, s, t)
    n = next_shot(s)
    if n is not None and n.xfade_in > 0 and t >= n.t0-n.xfade_in:         # cross-fade into the next shot (e.g. end of a dive)
        im2, m2 = await render_shot(r, n, t); q = cam.ss((t-(n.t0-n.xfade_in))/n.xfade_in)
        im = Image.blend(im, im2, q); meta['next'] = m2; meta['xq'] = q
        if q > .5: meta, meta['prev'] = dict(m2, next=None), meta
    return im, meta


def cmd_check():
    ok = True; txt = ''.join(P.ALL_TEXT)
    miss = P.FONTS.missing(txt)
    if miss: ok = False; print('MISSING GLYPHS (draw them as shapes or change the text):', miss)
    ts = sorted((s.t0, s.t1) for s in P.SHOTS)
    if ts[0][0] > 0: ok = False; print('no shot at t=0')
    for (a0, a1), (b0, b1) in zip(ts, ts[1:]):
        if abs(a1-b0) > 1e-6: ok = False; print('gap/overlap between shots at', a1, b0)
    if ts[-1][1] < P.DUR-1e-6: ok = False; print('shots end before DUR', ts[-1][1], P.DUR)
    print('check:', 'OK' if ok else 'FIX ABOVE', f'| {NF} frames, {P.DUR:.2f}s, {len(P.SHOTS)} shots'); return ok


def overlay_frame(fi, meta, qc=None):
    t = fi/FPS; cv = Image.open(f'{F3D}/{fi:05d}.jpg').convert('RGB')
    if cv.size != (O.W, O.H): cv = cv.resize((O.W, O.H), Image.LANCZOS)
    if getattr(P, 'BLOOM', True): cv = O.bloom(cv)          # set BLOOM = False in plan.py for paper / drawn looks
    qc = qc or O.QC(); cv = P.overlay(cv, t, meta, qc); qc.end(fi); return cv


def stale_note():
    m = f'{F3D}/meta.json'
    if os.path.exists(m) and os.path.getmtime('plan.py') > os.path.getmtime(m):
        print('NOTE: plan.py changed after the last 3D render. Cached frames keep the OLD 3D. If you changed shots/cameras/uniforms/textures,'
              ' run  make.py redo f0 f1  for that time range (or delete f3d/ for everything). Overlay/sound-only edits need nothing.')


def cmd_stills(ts):
    frames = sorted(set(min(NF-1, int(round(float(x)*FPS))) for x in ts))
    r3d.render_frames(frames, frame3d, F3D, *P.SIZE3D, out_size=(O.W, O.H), force=True)     # stills always show the current plan
    meta = json.load(open(f'{F3D}/meta.json')); qc = O.QC()
    ims = [overlay_frame(f, meta[str(f)], qc) for f in frames]
    O.sheet(ims, 'stills.jpg', cols=min(6, len(ims)), labels=[f'{f/FPS:.2f}s' for f in frames]); print('stills.jpg', qc.report())


def cmd_3d(a=None, b=None, force=False):
    if not force: stale_note()
    a = int(a) if a is not None else 0; b = int(b) if b is not None else NF
    r3d.render_frames(list(range(a, min(b, NF))), frame3d, F3D, *P.SIZE3D, out_size=(O.W, O.H), force=force)


def cmd_comp():
    stale_note(); meta = json.load(open(f'{F3D}/meta.json')); qc = O.QC(); t0 = time.time()
    missing = [f for f in range(NF) if str(f) not in meta]
    if missing: sys.exit(f'3D frames missing: {missing[:5]}... run make.py 3d first')
    with O.Encoder('silent.mp4', fps=FPS) as enc:
        for fi in range(NF):
            enc.write(overlay_frame(fi, meta[str(fi)], qc))
            if fi % 60 == 0: print(f'comp {fi}/{NF} {time.time()-t0:.0f}s', flush=True)
    rep = qc.report(); json.dump(rep, open('qc.json', 'w'), indent=1); print('QC', rep)
    if rep['face_overlap_frames']: print('!! face/sticker overlaps: move the host stops or the cards, then re-run comp')


def cmd_audio():
    import audio
    A = audio.Mix(P.DUR); P.sound(A); return A.master('audio.wav')


def cmd_mux():
    O.mux('silent.mp4', 'audio.wav', f'{P.NAME}.mp4')
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{P.NAME}.mp4'], capture_output=True, text=True).stdout.strip()
    print(f'{P.NAME}.mp4', d, 's')


def cmd_qc(ts):
    ims = []
    for x in ts:
        out = f'_qc_{x}.png'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(x), '-i', f'{P.NAME}.mp4', '-frames:v', '1', out], check=True)
        ims.append(Image.open(out).convert('RGB')); os.remove(out)
    O.sheet(ims, 'final_qc.jpg', cols=min(8, len(ims)), labels=[f'{x}s' for x in ts]); print('final_qc.jpg')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if c == 'check': cmd_check()
    elif c == 'stills': cmd_stills(sys.argv[2:])
    elif c == '3d': cmd_3d(*sys.argv[2:4])
    elif c == 'redo': cmd_3d(sys.argv[2], sys.argv[3], force=True)
    elif c == 'comp': cmd_comp()
    elif c == 'audio': cmd_audio()
    elif c == 'mux': cmd_mux()
    elif c == 'qc': cmd_qc(sys.argv[2:] or [f'{x*P.DUR/8:.2f}' for x in range(8)])
    elif c == 'all':
        if not cmd_check(): sys.exit(1)
        cmd_3d(); cmd_comp(); cmd_audio(); cmd_mux(); cmd_qc([f'{x*P.DUR/8:.2f}' for x in range(8)])
