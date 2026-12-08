"""Headless-Chrome WebGL2 renderer for engine3d/scene.html (Playwright, CPU SwiftShader).

    from r3d import R3D, render_frames
    async with R3D(w=900, h=1600) as r:
        await r.tex(0, pil_image)                 # slot 0 = device screen / LED wall, slot 1 = textured card objects
        im = await r.frame(dict(uScene=1, uCam=[0,7,11], uTgt=[0,.3,0], uFov=.8, ...))

Every uniform in scene.html can be passed by name; anything not passed falls back to DEFAULTS.
Speed on this cloud box (2 CPUs, SwiftShader): about 0.6-1 s per 720x1280 frame, 1.5-3 s per 900x1600 frame.
"""
import asyncio, base64, io, json, math, os, shutil, sys, time
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, 'scene.html')


def find_chrome():
    for p in (os.environ.get('CHROME'), '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
              shutil.which('google-chrome') or '', shutil.which('chromium') or ''):
        if p and os.path.exists(p): return p
    return None   # let Playwright use its own bundled chromium if installed


ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--ignore-gpu-blocklist']

# neutral defaults: every value is overridden by the plan (palette comes from palette.py)
DEFAULTS = dict(uScene=1, uCam=[0, 3, 10], uTgt=[0, 0, 0], uFov=.8, uRoll=0., uT=0., uBeat=0.,
                uBgA=[.96, .95, .98], uBgB=[.90, .90, .96], uBase=[.98, .97, 1.], uInk=[.12, .11, .18], uNight=[.08, .05, .16],
                uPal=[[.5, .4, .95], [1, .55, .7], [.3, .8, .75], [1, .78, .3], [.4, .6, 1], [.9, .4, .3]], uBlobs=1.,
                uPM=[1, 0, 0, 0, 1, 0, 0, 0, 1], uPP=[0, 0, 0], uDev=[.74, 1.56, .075], uDevR=.13, uScreenIn=.07, uScreenOn=1., uCamBump=1.,
                uN=10, uRing=4.3, uHub=1., uPath=1., uSats=1., uSpin=.5,
                uIcon=list(range(10))+[0, 0], uIconCol=[0, 2, 1, 3, 0, 2, 4, 1, 3, 0, 0, 0], uPop=[1.]*12, uGlow=[0.]*12,
                uLights=1., uArm=0., uCrowd=1., uLed=[4.8, 2.3, 3.5],
                uBoard=[5., 5.], uCR=[[0, 0, 0, 0]]*8, uCT=[0.]*8, uCCol=[[1, 1, 1]]*8, uCN=0, uBN=0, uBP=[[0, 0, 1]]*24, uBS=[[.4, .4, .3]]*24, uBG=[0.]*24, uBC=[0.]*24, uInkK=1., uHatch=1.,
                uBuild=1., uDusk=.3, uCarSpd=7., uSunH=.09, uSunAz=.06, uFog=.011, uGrain=1., uWave=1.,
                uObjN=0, uOT=[0.]*16, uOP=[[0, 0, 0]]*16, uOS=[[.5, .5, .5]]*16, uOR=[[0, 0, 0]]*16, uOC=[0.]*16, uOX=[.1]*16, uOE=[0.]*16, uGround=0.)


def buildings(lst, n=24):
    """lst: dicts {pos:(x,z), half:(hx,hz), h: full height, floor: floor height, g: 0..1 build progress, col: palette index} -> board scene uniforms."""
    lst = lst[:n]; pad = n-len(lst)
    return dict(uBN=len(lst), uBP=[[float(b['pos'][0]), float(b['pos'][1]), float(b['h'])] for b in lst]+[[0, 0, 1]]*pad,
                uBS=[[float(b['half'][0]), float(b['half'][1]), float(b.get('floor', .3))] for b in lst]+[[.4, .4, .3]]*pad,
                uBG=[float(b.get('g', 1.)) for b in lst]+[0.]*pad, uBC=[float(b.get('col', 0)) for b in lst]+[0.]*pad)


def objects(lst):
    """lst: list of dicts {type, pos, size, rot=(0,0,0), col=palette index or -1 for base, x=round/icon id, emit=0}.
    type: 'box' 'sphere' 'cyl' 'torus' 'capsule' 'icon' 'card'. Returns the uniform dict for the free-object slots (max 16)."""
    TY = dict(box=0, sphere=1, cyl=2, torus=3, capsule=4, icon=5, card=6)
    lst = lst[:16]; pad = 16-len(lst)
    return dict(uObjN=len(lst), uOT=[float(TY[o['type']]) for o in lst]+[0.]*pad,
                uOP=[list(map(float, o['pos'])) for o in lst]+[[0, 0, 0]]*pad,
                uOS=[list(map(float, o['size'] if hasattr(o['size'], '__len__') else (o['size'],)*3)) for o in lst]+[[.5, .5, .5]]*pad,
                uOR=[list(map(float, o.get('rot', (0, 0, 0)))) for o in lst]+[[0, 0, 0]]*pad,
                uOC=[float(o.get('col', 0)) for o in lst]+[0.]*pad, uOX=[float(o.get('x', .1)) for o in lst]+[.1]*pad,
                uOE=[float(o.get('emit', 0)) for o in lst]+[0.]*pad)


class R3D:
    def __init__(self, w=720, h=1280, scene=SCENE, fmt='jpeg'):
        self.w, self.h, self.scene, self.fmt = w, h, scene, fmt

    async def __aenter__(self): await self.start(); return self
    async def __aexit__(self, *a): await self.stop()

    async def start(self):
        from playwright.async_api import async_playwright
        self.pw = await async_playwright().start(); exe = find_chrome()
        kw = dict(headless=True, args=ARGS)
        if exe: kw['executable_path'] = exe
        self.br = await self.pw.chromium.launch(**kw)
        self.pg = await self.br.new_page(viewport={'width': max(self.w, 400), 'height': max(self.h, 400)})
        self.errors = []
        self.pg.on('pageerror', lambda e: self.errors.append(str(e)))
        await self.pg.goto('file://'+os.path.abspath(self.scene))
        try: await self.pg.wait_for_function('window.ready==1', timeout=60000)
        except Exception: raise RuntimeError('scene.html did not compile: '+' | '.join(self.errors))
        self.names = set(await self.pg.evaluate('uniforms()'))

    async def tex(self, slot, im, q=92):
        b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=q)
        await self.pg.evaluate('([s,u])=>setTex(s,u)', [slot, 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()])

    async def frame(self, u, w=None, h=None, out_size=None):
        w, h = int(w or self.w), int(h or self.h); d = dict(DEFAULTS); d.update(u)
        d = {k: (list(v) if isinstance(v, tuple) else v) for k, v in d.items()}
        url = await self.pg.evaluate('([w,h,u,f])=>render(w,h,u,f)', [w, h, d, self.fmt])
        im = Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB')
        if out_size and im.size != tuple(out_size): im = im.resize(tuple(out_size), Image.LANCZOS)
        return im

    async def stop(self):
        await self.br.close(); await self.pw.stop()


def render_frames(frames, frame_fn, out_dir, w=720, h=1280, out_size=None, force=False, meta_path=None, log_every=15):
    """Render a list of frame indices with `async frame_fn(r, f) -> (PIL image, meta dict)`.
    Resumable: frames already on disk are skipped (unless force), so a crash or a re-run never starts over.
    Meta (camera per frame) is saved next to the frames for the overlay projection."""
    os.makedirs(out_dir, exist_ok=True); meta_path = meta_path or os.path.join(out_dir, 'meta.json')
    metas = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    todo = [f for f in frames if force or not (os.path.exists(f'{out_dir}/{f:05d}.jpg') and str(f) in metas)]
    if not todo: print('3D: nothing to render (all cached)'); return metas

    async def run():
        t0 = time.time()
        async with R3D(w, h) as r:
            for k, f in enumerate(todo):
                im, meta = await frame_fn(r, f)
                if out_size and im.size != tuple(out_size): im = im.resize(tuple(out_size), Image.LANCZOS)
                im.save(f'{out_dir}/{f:05d}.jpg', quality=94); metas[str(f)] = meta
                if k % log_every == 0 or k == len(todo)-1:
                    el = time.time()-t0; per = el/(k+1)
                    print(f'3D {k+1}/{len(todo)} frame {f}  {per:.2f}s/frame  eta {per*(len(todo)-k-1):.0f}s', flush=True)
                    json.dump(metas, open(meta_path, 'w'))
        json.dump(metas, open(meta_path, 'w'))
    asyncio.run(run()); return metas


if __name__ == '__main__':      # smoke test: python3 r3d.py  -> writes r3d_test_*.png and prints the speed
    async def main():
        async with R3D(540, 960) as r:
            print('uniforms:', len(r.names))
            for sc, u in ((1, dict(uCam=[0, 7.5, 11.5], uTgt=[0, .3, 0], uFov=.75)),
                          (0, dict(uCam=[0, .2, 4.4], uTgt=[0, 0, 0], uFov=.75, uPM=[math.cos(.4), 0, math.sin(.4), 0, 1, 0, -math.sin(.4), 0, math.cos(.4)])),
                          (2, dict(uCam=[0, 2.4, 11], uTgt=[0, 2.4, 0], uFov=.9)),
                          (3, dict(uCam=[0, 1.5, 6], uTgt=[0, .8, 0], uFov=.8, uGround=1., **objects([dict(type='icon', pos=(-1.6, 0, 0), size=.9, x=13, col=1),
                              dict(type='icon', pos=(0, 0, 0), size=.9, x=15, col=3), dict(type='icon', pos=(1.6, 0, 0), size=.9, x=12, col=0)]))),
                          (4, dict(uCam=[4.6, 9., 10.], uTgt=[0, 3., -18.], uFov=.85, uBuild=.6, uDusk=.4))):
                u['uScene'] = sc; t0 = time.time(); im = await r.frame(u); print('scene', sc, f'{time.time()-t0:.2f}s'); im.save(f'r3d_test_{sc}.png')
    asyncio.run(main())
