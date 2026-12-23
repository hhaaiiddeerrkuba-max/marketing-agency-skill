# Clay 3D engine (glossy solid objects and Arabic words in real 3D)

Real ray-marched 3D from code: soft shadows, softbox highlights, floor reflection, adaptive edge smoothing. No Chrome or GPU. Needs Python (numpy, cv2, Pillow with RAQM) and gcc. About 1.5 s per 1080x1920 frame per core (a 60 s film is roughly 25-30 min on two cores).

**Choose it for:** voice-led explainers and ads with big solid objects, 3D Arabic titles, number morphs, before/after, stacks, dominoes; and matching stills and carousels. For a phone, map, city or stage use `../scene.html` (3d-method.md); for posts split into layers use `../deep-layers/`.

| Call | Makes |
|---|---|
| `text3('كلمة', h, colour)` | a whole Arabic or Latin word as a solid object (letters stay joined) |
| `morph_pair('70%', '43%', h, colour)` + `prim(..., mix=0..1)` | one object that reshapes from one text to the other |
| `shape(draw_fn, w, h, depth, rounding, colour, printf=..., tbf=...)` | any 2D drawing as a solid; `printf` prints text on its face; `tbf` is a second drawing to morph into |
| `bubble_f`, `rr`, `sphere` | speech bubble, rounded slab, ball |
| `prim(obj, (x,y,z), scale, yaw, pitch, roll, col=, emi=, nosh=1)` | places an object in a frame; floor is y=0; `nosh=1` = casts no shadow |
| `Cam(pos, target, roll, foc)` · `render(prims, cam, background)` | the picture, float RGB 0..1 |

**Method**
1. Get the voice first, align the words, then hang every pop, hit and camera key on a word time.
2. Put each scene at its own x station (about 14 units apart) in one world; one camera flies between them, no cuts.
3. Use the helpers in the example: `spr` (overshoot and settle), `out` (wind-up then shrink), `bounce`, `kick`.
4. Leave a station only after its last word is spoken, and start the next scene while the camera is still travelling, so no frame is empty.
5. Visible width at distance 9.5 is about 5 units: check both edges on stills. Text printed on a face must be fitted to its width.
6. Preview with `aa=0`, look at a sheet of 20-30 moments, fix, then render in two parallel halves. Later fixes: re-render only the changed frame ranges and splice them.
7. Colours and fonts come from the identity card. Screen text uses the card's spelling.

Example: `examples/sales_film.py` (structure only, never a template to copy).
