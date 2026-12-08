"""Shot = one continuous piece of 3D between t0 and t1 (seconds). The plan is a list of shots in time order with no gaps.

    Shot('device', 0, 1.7, view=..., screen=ui_fn, inner=1, inner_mix=lambda t: ss((t-.9)/.5))   # phone; its screen dives into shot 1
    Shot('hub', 1.7, 4.2, view=cam.Path([...]), uniforms=lambda t: dict(uN=6, uPop=[...]), xfade_in=.13)
    Shot('stage', ..., screen=led_fn)          # LED wall texture comes from `screen` too (slot 0)
    Shot('free', ..., uniforms=lambda t: r3d.objects([...]))

view(t) -> dict(cam, tgt, roll[, fov][, uPM, uPP]) - a cam.Path works directly.
uniforms(t) -> any scene.html uniforms (pops, glows, icons, objects, lights...).
screen(t) -> PIL image for texture slot 0 (phone screen / LED wall); card(t) -> PIL image for slot 1 (textured card objects).
inner / inner_mix: the phone screen shows shot `inner` rendered at fov_tex, blended in by inner_mix(t) - the dive.
    screen_px must have the lit screen's aspect: (uDev.x-uScreenIn)/(uDev.y-uScreenIn) = .67/1.49 -> (540, 1200) for the default phone.
    The destination shot must use fov = cam.dive_match(...) at the cut and during its xfade_in window, then ease to its own fov.
xfade_in: seconds of cross-fade from the previous shot into this one (0.13 s closes a dive; 0 = hard cut, hide it with a flash).
"""
SCENES = dict(device=0, hub=1, stage=2, free=3, city=4, board=5)


class Shot:
    def __init__(self, scene, t0, t1, view, fov=.8, uniforms=None, screen=None, card=None, inner=None, inner_mix=None,
                 fov_tex=1.0, screen_px=(540, 1200), xfade_in=0., name=None):
        self.scene = SCENES[scene] if isinstance(scene, str) else int(scene); self.t0, self.t1 = float(t0), float(t1)
        self.view, self.fov, self.uniforms, self.screen, self.card = view, fov, uniforms, screen, card
        self.inner, self.inner_mix, self.fov_tex, self.screen_px, self.xfade_in = inner, inner_mix, fov_tex, screen_px, xfade_in
        self.name = name or scene

    def __repr__(self): return f'Shot({self.name} {self.t0:.2f}-{self.t1:.2f})'
