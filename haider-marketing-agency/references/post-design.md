# Post mode: still designs (posts, carousels, covers, thumbnails)

Use this file whenever the card's `type` is بوست / كاروسل / غلاف / ثمبنيل, the card has a `POST MODE` block, or the user asks for any still image (menu 22, 26, 27, a redesign of a post they sent). A post is NOT a frozen video: nothing moves, there is no sound, but **every option in the card still counts**. Each motion, camera, transition, pointer, effect and 3D option is built as its STILL form (table at the end). Never drop an option because "it is for video".

## 1. Order of work
1. **Read the card** (identity-system.md). Colours and fonts come from the card. If the user says to take colours from a post or image they sent, sample those colours instead and say which hex codes you used (the fonts and style still come from the card).
2. **Copy is fixed.** Use the user's text exactly (spelling, numbers, prices, phone numbers, address, handle). Never add facts, prices, offers or reviews. When redesigning an existing post, list every text line from it first and check each one is in the new design.
3. **Logo** only from the user's original file. If only a screenshot exists, cut it from the screenshot (key out the flat background, upscale at most 2x), use it small, and ask for the original file.
4. **Choose the layout** (`LY-*`, default LY-CENTER): a vertical stack (title, hero object or photo, price card, list panel, CTA, footer) with fixed gaps. 3D objects sit beside the stack, never over text.
5. **Pick the still forms** of the selected options from the table, plus 3D objects (`OB-*`) only where the copy names or implies them (a gift for an offer, baubles for Christmas, a crescent and lantern for Ramadan, a phone for an app).
6. **Build once, deliver every size**: write one `build(p)` with positions relative to `p.w` / `p.h` and call `render_all` (section 3). Default sizes: Z2 1080x1350 (also at 2x), Z3 1080x1080, Z1 1080x1920. Re-flow, never crop.
7. **QC** (section 5), then send the PNGs.

## 2. Realism rules (what made the approved Christmas post work)
- 3D objects are shaded per pixel (objects3d.py): key light from the top-left, a warm bounce from below, Fresnel rim, horizon reflection, a soft window reflection with panes, a tiny pin highlight, and ambient occlusion where parts touch. Never draw a "3D" object as a flat circle with a gradient.
- Every object gets a soft contact or drop shadow in the direction of the light (D1), stronger near the object.
- Depth: 1-3 copies of the hero object, blurred (sigma about 9 px at 1080) and partly outside the frame, behind everything. Sharp objects sit in front.
- Hanging objects hang from the top edge on a thin string in the card's accent or gold colour; the string ends at the cap loop. A small ribbon bow on the string is allowed for gifts and Christmas.
- Materials by meaning: gloss (glass ornaments, plastic), glitter (party, Christmas), satin (ribbons, fabric), metal (gold, chrome, bells, stars), clay (friendly UI, icons), ice (snow), paper (bags, labels).
- Glass (D2, GL-*, D4) needs busy content behind it, or the bending does not show. Put colour shapes or text behind the glass first, then apply `p.glass(mask)`.
- Light grade at the end: a soft vignette (0.15-0.25) and very light grain (0.005-0.01). No heavy filters on faces or products.
- Draw at 2x supersampling (Post default `ss=2`) so edges and text stay crisp; deliver the 4:5 also at 2160x2700 when the user wants high resolution.

## 3. Engine (`enginepost/`, Python + Pillow + numpy + OpenCV + cairocffi)
```
pip install cairocffi --break-system-packages   # if missing
import sys; sys.path.insert(0, '<skill>/enginepost')
from postkit import Post, render_all
import objects3d as O

def build(p):                      # p.w, p.h = output size; draw relative to them
    u = min(p.w, p.h) / 1080       # one unit = 1 px of a 1080-wide post
    p.gradient('background', '#FFFFFF', 90)
    p.text('عنوان', 'Tajawal-ExtraBold', 84*u, 'ink', cx=p.w/2, cy=p.h*.25)
    p.put(O.bauble(p, 190*u, 'primary', 'gloss', band='accent'), p.w*.12, p.h*.4,
          shadow=dict(dx=20*u, dy=36*u, s=36*u, op=.22))
    m = p.rr_mask(p.w*.06, p.h*.6, p.w*.88, 250*u, 46*u); p.clay(m, 'surface')

render_all(build, 'out/post', sizes=('Z2','Z3','Z1'), pal=CARD_COLOURS, double=('Z2',))
```
- `postkit.Post`: `gradient`, `blobs`, `grain`, `vignette`, `grade(LK-*)`, `mask/rgba/draw` (cairo, output coordinates), `fill`, `over`, `put(sprite, cx, cy, shadow=...)`, `shadow`, `glow`, `clay`, `rim`, `glass(mask)`, `text(...)` (Arabic RTL through RAQM, whole words, `right=` for RTL lines), `text_full_mask` (for GL-TEXT, gradients inside letters, outlines), `rr_mask`, `circle_mask`, `save`.
- Fonts come only from `assets/fonts/` (`font_path` raises an error instead of falling back to a system font).
- `objects3d.OBJECTS` lists every object (code, Arabic name, maker). Add new objects there; they appear in the identity page after `previews.py` is run again.
- `examples/christmas_offer.py` is a full worked example (fictional brand) with the stack layout, hanging baubles, depth blur, price card, list panel and all three sizes.
- `previews.py OUT --pal '{"primary":"#..."}'` re-draws the 300+ identity-page examples in the user's own colours (about 30 s).

## 4. Carousels
- `CS-*` sets the slide count; one idea per slide; slide 1 is the hook, the last slide is the CTA with the logo.
- Continuity (`CR-*`, `T*`, `TP-*`): CR-PANO = one wide canvas cut into slides (build at width x N, then slice); CR-THREAD = one line crossing every seam; CR-OBJ = the same 3D object moves position slide by slide; CR-NUM = numbered steps. Elements that cross a seam must line up exactly across the cut.
- Every slide still respects the safe margins (6% sides) and is readable on its own.

## 5. QC before sending (every still)
1. Every text line read back against the source, word by word (numbers, phone numbers, prices, spelling). Arabic letters joined, no boxes or fallback glyphs (arrows like ← are not in every font: use · or words).
2. Nothing overlaps text: objects, strings, glows and blurred depth objects stay off the copy.
3. Contrast of every text/background pair is at least 4.5:1 for small text.
4. Each size checked as an image (look at it), not only the main one; Z1 key content between 14% and 80% of the height.
5. Colours are the card's hex codes (or the user's chosen post colours), fonts are the card's files.
6. No credit mark or author handle on the user's files (SKILL.md section D).

## 6. Motion -> still (every option code)
The Arabic line shown under each option in the identity page comes from `enginepost/static_map.py`; this is the same table in English. `SO-*` (sound) and `ED-*` (edit rhythm) do not apply to stills and are hidden in post mode. `T*`, `TP-*`, `CS-*`, `CR-*` apply to carousels.

| code | in a still post |
|---|---|
| Z1 | 1080x1920 still; key content between 14% and 80% of the height (story UI safe) |
| Z2 | 1080x1350 default post; also export a 2x copy |
| Z3 | 1080x1080; re-flow the same build, do not crop |
| Z4 | 1920x1080 banner/cover; stack becomes two columns |
| Z5 | 1280x720 thumbnail; 3-5 words, one subject |
| B1 | soft blurred colour blobs (static) |
| B2 | mesh/aurora gradient frozen at its best frame |
| B3 | plain soft colour |
| B4 | gradient + film grain 3-7% |
| B5 | two frosted glass panels over colour blobs (glass refracts what is behind) |
| B6 | warm woven paper texture |
| B7 | dark night base with one soft light |
| BG-MESH | mesh gradient, best frame |
| BG-AURORA | aurora light bands, frozen |
| BG-GRAIN | gradient + grain |
| BG-BLUEPRINT | blueprint grid (only on request) |
| BG-DOTS | dot grid with radial size falloff |
| BG-ISO | faint isometric grid |
| BG-WAVES | layered waves at the bottom |
| BG-BLOB | glossy 3D metaball blobs |
| BG-BOKEH | bokeh circles, depth by size |
| BG-RAYS | god rays from the top |
| BG-PARTICLES | scattered light dust |
| BG-WARP | radial star streaks |
| BG-CODE | columns of digits |
| BG-SYNTH | synthwave sun + perspective grid |
| BG-RINGS | concentric rings |
| BG-STRIPES | diagonal stripes |
| BG-HALFTONE | halftone dots |
| BG-MEMPHIS | puffy 3D Memphis shapes scattered (OB-MEMPHIS) |
| BG-MARBLE | liquid marble |
| BG-SPOT | spotlight cone on the subject |
| BG-GLASSBLOBS | colour shapes behind frosted glass |
| BG-TOPO | topographic lines |
| BG-HEX | glowing hex grid |
| BG-CONFETTI | 3D confetti around the title (OB-CONFETTI) |
| BG-CLOUDS | soft clay clouds |
| R0 | radius 0 |
| R1 | radius 16 |
| R2 | radius 28 |
| R3 | full capsule |
| D0 | flat |
| D1 | soft drop shadow |
| D2 | glass surface (refraction, rim, frost) |
| D3 | clay: inner light + inner shade + soft shadow |
| D4 | one Liquid Glass lens frozen over the key element |
| V1 | lots of space, one calm object |
| V2 | diagonals, huge type, high contrast |
| V3 | contrast, one light, grain, vignette |
| V4 | bright colours, playful 3D, confetti |
| V5 | black/gold, minimal, big margins |
| V6 | grid, numbers, cool light |
| V7 | warm grade, human props |
| G01 | cinematic glass |
| G02 | cartoon, thick outline |
| G03 | clean type and space |
| G04 | gallery, one accent |
| G05 | night neon glow |
| G06 | paper collage |
| G07 | Swiss grid |
| G08 | soft clay |
| M01 | morph shown as a sequence of states along one path, last one sharp |
| M02 | kinetic type frozen: mixed sizes, tilts, colours |
| M03 | flat 2D shapes |
| M04 | isometric blocks |
| M05 | realistic 3D objects (objects3d) |
| M06 | glass cards |
| M07 | neon glow text |
| M08 | single-line drawing |
| M09 | 3D bar chart (real numbers only) |
| M10 | cut-out paper |
| M11 | retro sun and grid |
| M12 | puffy Memphis shapes |
| M13 | aurora gradient |
| M14 | hand-drawn lines |
| M15 | chalkboard |
| M16 | stacked UI cards |
| M17 | particles |
| M18 | lit grid |
| M19 | clay blobs |
| M20 | board journey as a map: stops + path |
| M21 | glossy metaballs |
| M22 | RGB split + slice shift |
| M23 | halftone |
| M24 | paper layers |
| M25 | low-poly |
| M26 | wireframe hologram |
| M27 | cel cartoon |
| M28 | stop-motion: a few clay states |
| M29 | duotone |
| M30 | rubber-hose figure |
| M31 | type collage |
| M32 | flip tiles mid-flip |
| M33 | layered depth with blur |
| M34 | HUD rings and numbers |
| M35 | ink marble |
| M36 | kaleidoscope |
| M37 | origami facets |
| M38 | pixel art |
| M39 | nested frames (infinite zoom) |
| M40 | light leak |
| ANI-SPRING | squash + bounce marks around the object |
| ANI-FLOW | curved path + faint ghosts |
| ANI-PHYSICS | stacked objects with contact shadows |
| ANI-STAGGER | cascading offset items |
| ANI-BLURIN | words from sharp to blurred |
| ANI-MORPH | morph sequence |
| ANI-BREATHE | soft halo rings |
| ANI-TRAIL | ghost trail |
| ANI-POP | burst marks |
| ANI-WIPE | diagonal reveal edge |
| ANI-SLIDE | side speed lines |
| ANI-DRAW | half-drawn stroke with the pen on it |
| ANI-LENS | glass lens frozen on the key item |
| CAM-PUSH | tight crop, subject fills the frame |
| CAM-GLIDE | wide shot, background motion blur |
| CAM-MATCHZOOM | frame within frame |
| CAM-PARALLAX | depth layers, near/far blur |
| CAM-PUNCH | tilted, impact rays |
| CAM-HOLD | centred calm frame |
| CAM-ORBIT | 3/4 angle + dotted orbit |
| CAM-DIVE | screen in perspective |
| CAM-WHIP | strong horizontal motion blur |
| CAM-AUTO | per-slide angle by meaning |
| T1 | morph across slides |
| T2 | nested frame into next slide |
| T3 | motion blur at the slide edge |
| T4 | glass strip on the seam |
| T5 | liquid crossing the seam |
| T6 | white glow on the seam |
| T7 | card half on the next slide |
| T8 | one panorama across slides |
| T-LENS | lens on the seam |
| D3-PHONE | phone in 3D at an angle |
| D3-MAP | hub map |
| D3-STAGE | night stage |
| D3-CITY | city at dusk |
| D3-BOARD | board from above |
| D3-OBJ | free 3D objects |
| D3-MOCK | product on a plinth |
| D3-FLOAT | floating card |
| D3-LAYERS | exploded layers |
| D3-NONE | 2D only |
| C01 | click ripple rings |
| C02 | press halo |
| C03 | target rings |
| C04 | trail |
| C05 | lagging dot |
| C06 | magnetic glow |
| C07 | dotted curved path |
| C08 | smooth path |
| C09 | three pointer states |
| C10 | motion ghosts |
| C11 | tilted pointer |
| C12 | faded pointer |
| C-LENS | pointer as a glass lens |
| GL-TEXT | the word is glass (refracts what is behind) |
| GL-WINDOW | glass window/card |
| GL-3D | glass object |
| GL-MORPH | glass states in sequence |
| LK-WARM | warm grade |
| LK-TEAL | teal & orange |
| LK-FADE | faded film |
| LK-BW | B&W |
| LK-VHS | VHS |
| LK-PASTEL | pastel |
| LK-NOIR | noir |
| LK-NEON | neon pop |
| TX-TYPE | text + caret |
| TX-POP | one word bigger with burst marks |
| TX-MASK | line half-revealed under a mask |
| TX-BLUR | words sharp→blur |
| TX-STRETCH | stretched word |
| TX-DECODE | scrambled glyphs above the word |
| TX-WAVE | staggered words |
| TX-SLAM | huge tilted word |
| TX-HILITE | highlighter behind a word |
| TX-FLIP | words in perspective |
| TX-GRADIENT | gradient inside letters |
| TX-NEON | neon |
| TX-KARAOKE | one word coloured, rest dim |
| TX-SPLIT | split line |
| TX-OUTLINE | outline then fill |
| TX-ELASTIC | dropped word with contact shadow |
| TP-WHIP | motion blur |
| TP-ZOOM | nested frame |
| TP-MATCH | same shape same spot each slide |
| TP-SHAPE | circle reveal |
| TP-GLITCH | glitch |
| TP-LEAK | light leak |
| TP-PUSH | card pushing in |
| TP-CROSSZOOM | cross zoom |
| TP-SPIN | spin |
| TP-LIQUID | liquid |
| TP-BLINDS | blinds |
| TP-GRID | grid tiles |
| TP-PAGE | page curl |
| TP-FLASH | flash |
| FX-RGB | chromatic split |
| FX-SHAKE | tilt + impact lines |
| FX-SPEED | speed lines |
| FX-PUNCH | big word + rays |
| FX-FLASHF | white flash glow |
| FX-VIGNETTE | vignette |
| FX-FLARE | lens flare |
| FX-SHINE | diagonal shine |
| FX-RIPPLE | click rings |
| FX-BURST | particle burst |
| FX-PARALLAX | depth layers |
| FX-FILMBURN | film burn glow |
| FX-FREEZE | stamp over the product |
| FX-RAMP | ghost spacing fast→slow |
| FX-SCAN | scanlines |
| FX-ZOOMBLUR | radial ghost copies |
| SB-PSC | carousel problem → solution → result → CTA |
| SB-BA | before/after split |
| SB-LIST | numbered list |
| SB-QA | question, answer next slide |
| SB-JOURNEY | journey map |
| SB-ZOOM | nested frames |
| SB-REVEAL | curtain reveal |
| SB-STAT | big stat + bars |
| MP-EASE | ghost spacing eases out |
| MP-WINDUP | anticipation pose |
| MP-FOLLOW | follow-through trail |
| MP-ARC | arc path |
| MP-SQUASH | squash on contact |
| MP-OVERSHOOT | overshoot marks |
| MP-SECOND | secondary sparkles |
| MP-WEIGHT | weight, contact shadow |
| LI-SPOT | spotlight |
| LI-RIM | rim light |
| LI-GLOW | glow |
| LI-DIM | dim to focus |
| LI-GOLD | golden light |
| LI-FLAT | flat light |
| NR-PROBLEM | open on a problem |
| NR-MECH | cause shown as a picture |
| NR-RULES | one rule per slide |
| NR-ONE | one idea |
| NR-LOOP | question chain |
| NR-PROOF | real dated proof only |
| CT-KEYWORD | message field with the keyword |
| CT-SAVE | save icon CTA |
| CT-SEND | send CTA |
| CT-DM | DM CTA |
| CT-END | end slide with handle |
| HD-TRACKS | progress tracks |
| HD-CHECK | checklist |
| HD-WAVE | waveform decor |


Post-only options: `LY-*` layout, `PH-*` photo treatment, `OB-*` 3D objects (objects3d.py), `CS-*` carousel slide count, `CR-*` carousel continuity.
