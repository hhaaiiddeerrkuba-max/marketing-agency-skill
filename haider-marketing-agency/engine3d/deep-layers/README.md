# deep-layers — طبقات ثري دي + بطاقة طايرة + كاميرا تلقائية

Tested Python engines (Pillow + OpenCV + numpy + ffmpeg, no 3D library) for the two identity options **D3-LAYERS** and **D3-FLOAT**, and the camera rule **CAM-AUTO**. They are working examples: copy the folder, change the texts, palette and blocks, render.

| File | What it makes |
|---|---|
| `animatic.py` | Shared helpers: palette (`BG INK PRI SEC ACC`), Arabic text with RAQM (`txt`), rounded cards, pills, circles, stars, photo cards, sample ad cards (`mk_ad`). |
| `deep3d.py` | **D3-LAYERS**: flat posts explode into 3D layers (photo, title, price, shapes) with depth of field, soft shadows and a Hermite camera path. |
| `fast.py` | Fast cut of `deep3d.py`: time remap, punches on hits, shake, sub-frame motion blur. |
| `board3d.py` | **D3-FLOAT** + **CAM-AUTO**: one big card floating in the air (thickness, shadow, slow bob). The camera dives to a block, pulls back (card tilted, details soft), dives to the next. Each block has tags (question, image, contrast, many, number, self, cta); the move is picked from the tags, never the same as the last two moves. `SEED` changes the pick. |
| `lens.py` | **LENS** (D4, ANI-LENS, T-LENS, C-LENS): iOS 26 glass lens. `apply_lens(frame, cx, cy, w, h)` bends and magnifies what is under it with a rainbow rim and a specular edge; `LensMotion` gives the spring, the stretch and the press. `python3 lens.py demo out.mp4` renders a tab-bar demo. |
| `audio4.py` | Original music + SFX from `events.json`: each camera move gets its own sound (whip, spiral/swirl, push riser+impact, orbit, crane, dolly-zoom vertigo, tilt, slide, reveal). |

## Run
```bash
export WORK=$PWD            # outputs go to $WORK/outN
export FONTS_DIR=../../assets/fonts   # default; Tajawal and IBM Plex Sans Arabic are bundled
export PHOTOS_DIR=./photos  # optional: your own real photos; missing ones become soft placeholders
python3 board3d.py still 2.0 9.0          # stills to check (look at every beat first)
python3 board3d.py events                 # events.json for the sound
python3 board3d.py render 0 369 a         # render a frame range (chunks of ~350-380 frames)
OD=$WORK/out8 python3 audio4.py           # mix.wav from events.json
```
Join the parts with ffmpeg concat, mux `mix.wav` (AAC 192k), master to about -14 LUFS, true peak about -1.5 dB.

## Rules
- Texts, prices and numbers in the examples are placeholders: replace them only with the user's real, confirmed facts. Every sample card stays labelled «نموذج».
- Fonts only from the identity card (bundled or the user's). Never a system font.
- Colours from the identity card; change the palette in `animatic.py`.
- CAM-AUTO table (word/image meaning → move): question → whip / spiral / push · single image → orbit / crane / dolly-zoom · before/after → slide / whip · many works → crane + full reveal · price/number → push + punch shake · self/intro → dolly · CTA → tilt / dive. Never the same move twice in a row.
