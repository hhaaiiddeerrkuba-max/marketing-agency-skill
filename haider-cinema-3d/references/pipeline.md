# Pipeline: commands, settings, checks

## Commands (`make.py`)
```
python3 my_film.py count                 how many plates
python3 my_film.py still 0.4,1.9,3.3     stills/      quality: PCT=45 SPP=8
nohup python3 my_film.py plates > plates.log 2>&1 &     plates/      PCT=67 SPP=4
python3 my_film.py look 0.4,1.9,3.3      check/       with captions and grade, works while plates are missing
python3 my_film.py sound                 audio.wav
python3 my_film.py all film.mp4          the rest + checks
```
Environment: `PCT` render size in % of 1080×1920 (67 = 720×1280) · `SPP` samples · `STEP` which frames are rendered (impact, motion, rest; default 1,2,4, long films 1,2,6) · `N` grid cells · `GEL_ASSETS` folder of downloaded models · `GEL_CACHE` folder of distance fields and the RIFE model · `GEL_VIEW` view transform.

## Film in rooms (`acts.Rooms`)
```
python3 my_film.py count                     plates and time
python3 my_film.py still 1.2,2.9             stills/       PCT=25 for a look, 67 for the storyboard
nohup python3 my_film.py preview &           preview/      15 fps for the whole film: PCT=25 SPP=4, about 2.5 s a frame
QN=160 GN=170 PCT=67 SPP=4 nohup python3 my_film.py plates &      then smooth.py, Post, qc.py as below
```
Moving preview for approval, then the final, with the `finish` function of the example:
```
python3 engine/smooth.py preview frames30 --from 15 --to 30 && python3 my_film.py film frames30 30 preview.mp4 preview     720p, second and scene name on it (`Post.marks`)
python3 engine/smooth.py plates frames60 && python3 my_film.py film frames60 60 film.mp4 && python3 engine/qc.py film film.mp4 --dur 40
```
Say with it that it is the low-quality version and what the final adds.

**Before the final export:** `python3 engine/qc.py soft plates frames60` finds the drawn frames that smeared (camera through an opening, splash, leap), prints the seconds for `FAST` and removes them; run `plates` and `smooth.py` again, then export. In the 40 s film 121 of 1250 drawn frames were replaced this way (20 minutes) and the passes through the openings became sharp.

## Which frames are rendered
The timeline runs at 60. `Film.need()` renders every frame around a hard impact, every 2nd while something moves, every 4th at rest. RIFE 4.25 lite draws the others (`smooth.py`, 23 MB, checked by its hash; without network it falls back to optical flow, which is weaker: then set `f.slow=[]` and check fast parts). Force a range with `f.fast=[(a,b)]`. Never go above 2 in motion: with gaps of 4 the jelly smeared, with gaps of 2 the drawn frames are as sharp as the rendered ones (compared on 24 December 2026).

## Finish (`post.py`)
```python
P=Post(frames,DUR,font=TITLE,body=BODY,pal=dict(violet=PRIMARY,cyan=SECONDARY,amber=ACCENT,ink=INK))
P.say(t0,t1,[[('عندك',.12),('فكرة؟',.45,'a')]],size=150,y=338)     # each word with the second it is spoken; 'a' = accent
P.dot(); P.hit(.45,.05); P.flash(3.2,.16)
P.ui(1.8,2.6,P.prompt('سويلي مروحة',1.8,2.3)); P.ui(3,5,P.progress('يطبع',lambda t:(t-3)/1.6)); P.ui(6,7,P.tag('جاهز'),pos=(540,420))
```
Words appear on their second and leave together. One or two words at a time, 130 to 150 px, at y 300 to 400 (above the object) or 1330 to 1450 (below it). Keep out of the top 220 px and the bottom 380 px. `P.comment([(18.9,'١'),(19.4,'٢')])` shows the comment field for a call to action.

## Sound (`sound.py`)
`Track(DUR,beats=[(.45,2),(1.6,1),(3.2,3)])` finds the tempo that puts these seconds on the beat (second value = weight). Parts: `light` before the peak, `air` (pad only) for .5 s before a hit, `full` after it. Gel: `splash` landing · `morph` (dur = length of the flow) · `pop` form complete · `freeze` · `melt` · `bloop`. Objects: `shutter siren typing click clang bell success`. Rooms: `T.sea(a,b)` waves · `T.tear(t)` a wall opens · `T.deep(a,b)` under water · `T.whale(t)` · `T.coin(t)`. `T.voice('voice.wav')` places the voice on top, everything else ducks. Master: −14 LUFS, peak under −1 dB.

## Checks (`qc.py`) and what to do
| Line | FIX means |
|---|---|
| plates … missing | run `plates` again |
| single odd frames | delete these plates, render again (a reflection dropped out for one frame) |
| every frame is new | even and odd frames differ a lot in motion: in-between frames were not drawn |
| longest frozen part | more than .35 s without any movement: give the camera a drift |
| loudness, true peak | run `sound` again |
| black, flash | look at that second in the film |

Then by eye: first frame has the subject in it · every word readable at phone size (view the sheet small) · no fallback glyphs · captions never on top of a gel word · colours as strong as in the raw plate · last form held at least 1 s.

## Faults that already happened
- **Skin folded for two frames after a hit**: the wobble must start from rest (`film.jiggle` does; do not replace the sine by a cosine).
- **Colours pale after the grade**: glow must react to local contrast, not to brightness.
- **Gel black**: faces or normals inside out, or no light box behind it.
- **Grey middle in a colour change**: use `f.mood`, never `blend` over time for the whole set.
- **Whole set frozen for a moment**: `anim` functions must depend on t everywhere.
- **Many lamps, slow plates**: `scene.cycles.use_light_tree=False` was 25 to 45 % faster with the same picture in the rooms film (already set in `Rooms`).
- **Caption hard to read on a golden sea**: dark band behind the line (`P.under`), 50 %, soft edges.
- **A word sounds like another word** («سعر» became «زعر»): an effect with a tone (splash, boom, whoosh) started together with س ش ص ف. Keep such effects .1 s away from the start of these letters or move the line by .08 s; compare the transcript of the mix with the transcript of the bare voice (`qc.py speech`).
- **`openvdb` import**: not available from pip; not needed.
- **bpy version**: written for Blender 5.3 as a module. If a socket name is unknown in another version, print `[i.name for i in kit.bsdf(m).inputs]`.
- **Poly Haven blocked by the network**: `kit.fetch` says so; use `objects.py`, or ask for a .glb.
