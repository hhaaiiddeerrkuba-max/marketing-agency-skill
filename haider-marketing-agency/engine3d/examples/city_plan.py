"""EXAMPLE (tested 7/12/2026, 8 s, about 3.7 s per 720x1280 frame): copy next to make.py as plan.py.
City street test: street with cars at golden hour -> buildings rise floor by floor -> camera cranes up -> dusk, windows light up."""
import os, sys, math
sys.path.insert(0, os.environ['ENGINE3D'])                      # export ENGINE3D=<skill>/engine3d
import numpy as np
import cam, palette, overlay as O
from cam import eio, ss
from shot import Shot
NAME = 'city_rise_test'; FPS = 30; BPM = 70; DUR = 8.0; SIZE3D = (720, 1280)
PAL = palette.make(os.environ.get('PROFILE', 'CLEAN')); FONTS = O.Fonts('fonts/Tajawal-Black.ttf')
CAR_SPD = 7.; B0, B1 = 1.6, 6.4                                  # build window
path = cam.Path([(0.0, (4.75, .85, 9.0), (.6, 1.25, -20), .015, .9),      # street level on the sidewalk, sun at the end of the street
                 (2.2, (4.6, 1.1, 3.5), (.2, 1.6, -20), -.02, .9),       # slow dolly, cars pass
                 (4.3, (5.6, 4.8, 1.0), (0, 3.2, -18), .035, .87),       # crane up while the buildings rise
                 (6.3, (4.8, 11.5, 7.5), (0, 3.4, -19), -.02, .85),
                 (8.0, (2.6, 16.5, 15.0), (0, 3.0, -20), 0., .85)])     # wide reveal at dusk
def build(t): return 1.08*eio((t-B0)/(B1-B0))
def dusk(t): return .04+.72*eio((t-4.0)/4.0)
def uni(t): return dict(uBuild=build(t), uDusk=dusk(t), uCarSpd=CAR_SPD, uSunH=.09-.06*eio((t-3)/5), uSunAz=.06, uFog=.011)
SHOTS = [Shot('city', 0, DUR, path, uniforms=uni)]
ALL_TEXT = []
def overlay(cv, t, meta, qc): return cv
def car_passes(t_end=4.5):
    """Times when a car crosses the camera plane (same car layout as the shader) -> pass-by sounds."""
    ev = []; ts = np.arange(0, t_end, 1/FPS)
    for L, (dir_, lx) in enumerate(((1., -1.6), (-1., 1.6))):
        for c in range(-30, 30):
            if (c % 4) > 2.5: continue
            dz = [((c+.5)*9.5+1.3*math.sin(c*1.7)+dir_*CAR_SPD*t)-path(t)['cam'][2] for t in ts]
            for i in range(1, len(ts)):
                if dz[i-1]*dz[i] < 0: ev.append((ts[i], abs(lx-path(ts[i])['cam'][0])))
    return ev
def sound(A):
    A.music(bpm=BPM, chords='Am F C G', style='pad+bass', level=-15)
    A.rumble(0, DUR, .8)
    for t, dx in car_passes(): A.passby(t, g=1.2/max(1., dx*.6))
    A.riser(B0+.2, B1, .8); A.boom(B1, .7)
    for k in range(6): A.pop(B0+.4+k*.75, 300+k*40, .35)
    A.chime(6.6, 76, .5); A.chime(6.9, 83, .4)
