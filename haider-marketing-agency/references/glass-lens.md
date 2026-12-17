# Glass lens (iOS 26 Liquid Glass) — D4, ANI-LENS, T-LENS, C-LENS

Reference: a real iPhone screen recording (a dark tab bar with a glass lens sliding between icons). Live interactive page: https://claude.ai/artifact/2Pqe9fqYq1q4AnhbHpw7sj (older, lens only). The newer single-file reference with all shapes is `assets/glass/lens-webgl.html`; the identity page opens it with the button «جرّب الزجاج الحي».

## What it is (not a frosted card)
A capsule of glass over finished content:
- **Magnifies** what is under it about 1.14x (1.2x while pressed).
- **The rim bends the background** (convex-lens profile: strong at the edge, almost zero in the middle), with a **rainbow R/G/B split** on the rim (about 16 %).
- A thin **specular rim**: bright toward the top-left light, softer on the opposite corner. Light white tint about 7 %. Soft dark shadow around it.
- **Motion:** it follows the finger with a spring, **stretches** along the travel direction (up to +46 px wide on a 393 px screen), **grows about 14 % while pressed**, and **settles with a small overshoot**. The icon under it looks filled and bright.
- It works over any content, also outside the bar.

## Which identity option uses it
| Code | Meaning |
|---|---|
| D4 | the whole look of the glass surfaces (depth and shadow section) |
| ANI-LENS | animation feel: a lens moves between elements |
| T-LENS | transition: the lens passes over the old scene and the new scene appears under it |
| C-LENS | the pointer (guide dot) is the lens |

## Build (video)
```python
from lens import LensMotion, apply_lens
m = LensMotion(x0, y0, s=W/393)
m.go(x1, y1, press=True)           # at the event frame; press=False on release
x, y, w, h, pr = m.step(1/30)      # every frame
frame = apply_lens(frame, x, y, w, h, s=W/393, press=pr)
```
1. Render the scene WITHOUT the lens as a normal frame (Pillow + saved fonts), then apply the lens on top.
2. The lens needs busy or high-contrast content under it; on flat colour the bending is invisible.
3. Sub-stepping is built in; do not replace it with one big Euler step (it explodes).
4. Sound: a soft glassy tick on press, a short airy whoosh while it travels (about 25 dB under the voice), a soft thump on the settle.
5. T-LENS: move the lens across the frame; left of it show the old scene, right of it the new one (cut the frame at the lens centre); apply the lens on the cut frame.
6. Check stills at the fastest moment (stretch) and at the settle (overshoot); the rim colours must show only on the edge.

## Parameters (393 px screen units, scaled by W/393)
`refr 26 · bezel 22 · disp 0.16 · mag 1.14 · spec 1.0 · tint 0.07 · base size 84x66 · corner 0.98`.
Higher `refr` + `bezel` = more liquid; `disp` 0 removes the rainbow.

## Web / Safari
The page above renders the same lens with WebGL (it samples a canvas texture, so it also works on iPhone Safari). CSS `backdrop-filter: url(#svg)` bending only works in Chromium, so use WebGL for the web.


## Glass as a surface (GL-TEXT, GL-WINDOW, GL-3D, GL-MORPH)

The glass is not only a lens. The same optics can take the shape of a word, a window/card, the silhouette of a 3D object, or morph between shapes, and whatever is behind it shows the same bending.

```python
from lens import text_mask, rrect_mask, morph_masks, apply_glass
m = text_mask(W, H, "موشن", font_path, 220, W/2, H/2)   # whole word, RTL (never split letters)
frame = apply_glass(frame, m)
# window: rrect_mask(W, H, cx, cy, w, h, r)   3D object: its alpha channel as the mask
# morph:  apply_glass(frame, morph_masks(mask_a, mask_b, t))   # SDF mix, refraction stays on all the way
```
Rules: the background behind the glass must keep moving; one glass surface per scene; never over the face; the preview on the identity page is a CSS approximation (real refraction only in Chrome), the engine is the real thing.


## Live WebGL reference: `assets/glass/lens-webgl.html`
One self-contained page (no libraries, works on iPhone Safari). Shapes: capsule, window, orb, **word** (any Arabic or Latin text) and **morph** (cycles capsule → window → orb → word). Same optics as `lens.py`: bezel refraction along the shape's distance-field gradient, R/G/B split on the rim, top-left specular, tint, shadow, stretch with speed, grows when pressed. Method for a word: render the word to a canvas, exact Euclidean distance transform in JS, upload it as an 8-bit signed-distance texture, mix it with the analytic rounded-rectangle distance for morphs. Reuse it as the starting point for any web build; for video use `lens.py`.

## For ChatGPT and other tools (no installed skill)
The identity card ends with a FILES block (`files_base`, `fonts_dir`, `pointers_dir`, `all_files_zip`, and for glass: `glass_engine_py`, `glass_live_reference_html`, `glass_how_to`). Rule: open those links if you can; if you cannot, ask the user to attach `haider-marketing-agency.zip` (in the repo root) and unzip it. Never replace a missing file with a system font. The glass in video needs a sandbox with Python + OpenCV + numpy; without one, deliver the CSS/WebGL page and say that the video render needs a sandbox.
