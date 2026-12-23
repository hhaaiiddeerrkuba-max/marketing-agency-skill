"""Palettes -> shader uniforms + overlay RGB tuples. Nothing in the engine has a fixed colour: pick a profile or pass your own.

    P = palette.make('CLEAN')                            # or 'WARM', 'NIGHT', or palette.make(custom={...})
    P.uniforms()  -> dict for R3D.frame (uBgA, uBgB, uBase, uInk, uNight, uPal)
    P.rgb('ink'), P.acc(0) -> (r,g,b) tuples for Pillow

A palette has: bg_top, bg_bottom (background gradient), base (3D surfaces: platform, cards), ink (text, device body),
night (dark scenes such as the stage), and 6 accents (accent[0] = main colour, [1..5] = supporting).
The guide-dot colour and caption highlight are chosen in the plan, usually accent[2] and accent[0].
Always take the colours from the user's identity card (the user's own colours win over these presets).
"""

def hx(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


PROFILES = {
    # Neutral starter presets. The identity card colours replace them via palette.make(custom={...}).
    'CLEAN': dict(bg_top='#F2F5FF', bg_bottom='#DDE4FF', base='#FFFFFF', ink='#0F1230', night='#12143A',
                  accent=['#6A3DFF', '#19D3FF', '#FFB020', '#2BD4A0', '#A898FA', '#5B5F86']),
    'WARM': dict(bg_top='#FFFAF2', bg_bottom='#F8DEC9', base='#FFFDF8', ink='#1F2F66', night='#141A33',
                 accent=['#E4572E', '#F2B84B', '#1E4FD8', '#1F2F66', '#B8975A', '#77716A']),
    'NIGHT': dict(bg_top='#1A1F3D', bg_bottom='#0B0D1F', base='#262B52', ink='#F4F6FF', night='#05060F',
                  accent=['#8B7BFF', '#3DE0FF', '#FFC448', '#4DF0B5', '#FF7BAC', '#9AA3D6']),
}


class Palette:
    def __init__(self, d): self.d = d

    def rgb(self, key): return hx(self.d[key])
    def acc(self, i): return hx(self.d['accent'][i % len(self.d['accent'])])
    @staticmethod
    def f(h): return [c/255. for c in hx(h)]

    def uniforms(self, blobs=1.):
        d = self.d; acc = (d['accent']+d['accent'])[:6]
        return dict(uBgA=self.f(d['bg_top']), uBgB=self.f(d['bg_bottom']), uBase=self.f(d['base']), uInk=self.f(d['ink']),
                    uNight=self.f(d['night']), uPal=[self.f(a) for a in acc], uBlobs=blobs)


def make(name=None, custom=None):
    d = dict(PROFILES[name]) if name else {}
    if custom: d.update(custom)
    for k in ('bg_top', 'bg_bottom', 'base', 'ink', 'night', 'accent'):
        if k not in d: raise ValueError(f'palette is missing {k}')
    return Palette(d)
