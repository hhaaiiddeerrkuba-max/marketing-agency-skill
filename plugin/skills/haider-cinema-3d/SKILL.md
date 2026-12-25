---
name: haider-cinema-3d
description: Strong 3D motion films, like Blender or After Effects work, at 60 fps. Jelly that morphs into any object or Arabic word, real scanned models, saturated colour, one shot without cuts, original sound. Use for ثري دي، 3D، مورف، جل، مادة هلامية، مجسمات حقيقية، شغل قوي، موشن مثل بلندر، ٦٠ فريم, or a card with cinema_3d.
---

# Cinema 3D by Haider: gel, real objects, 60 frames

A jelly material that forms itself into whatever is being said, real scanned objects, strong colour, many frames; and rooms: layers that turn to jelly, open in the middle, are flown through and finally seen from the side. Made and measured on real films (8.6 s and 40 s, December 2026). Works for any brand: colours and fonts come from the user's own identity card.

Speak to the user in their own language and dialect, short, for a phone. Work language here is English.

## What makes it this style (never drop one of these)
1. **One mass, one shot.** Jelly flows from form to form: word → object → word. No cuts, no cross-fades.
2. **Real things.** Scanned models with real textures, or jelly in their exact form. The jelly freezes into the real object and melts again.
3. **Saturated colour, never pastel.** Khronos view transform, subject in the colours opposite to the backdrop, light from behind. The set changes colour as a wave when the idea changes.
4. **Weight.** Fall, squash, wobble, settle. Volume never changes.
5. **60 frames per second**, sound on the exact frame.
6. **The user's identity card is the law**: colours, title font, spelling, pointer, forbidden things. Fonts only from `fonts/` or the card (the card's fonts lie in the agency skill, `assets/fonts/`; a variable font is fixed to one weight first: `fontTools.varLib.instancer.instantiateVariableFont(TTFont('Marhey-VF.ttf'),{'wght':700}).save('Marhey-Bold.ttf')`). Never a system font.

## Two kinds of film
| | One set | Rooms and layers |
|---|---|---|
| when | one subject, 6 to 15 s, a hook, an ad | a script with three or more ideas, 12 to 45 s |
| what | one mass changes form, the set changes colour | every idea is a room; walls turn to jelly and open; sea, under water, side view of everything on one table |
| start from | `examples/template.py` (`film.Film`) | `examples/rooms_film.py` (`acts.Rooms`), read `references/layers.md` first |

## Work order
1. **Script.** The user sends it, or it is written and approved first. Do not change their words. Read it whole, pick one object per idea with `references/scenes.md`, choose models with `references/models.md` + `models.jpg`.
2. **Beat table**: second · word · form · colour · camera · sound (format in `scenes.md`). With a voice: time it from the recording (`engine/qc.py speech file`). Without: the user records, or uses a voice tool they have; a paid or limited voice is generated only when they asked for one.
3. **Set up** (once per session, about 2 minutes):
   ```bash
   pip install --break-system-packages bpy scikit-image scipy onnxruntime opencv-python-headless pillow   # add faster-whisper when there is a voice
   mkdir -p film && cp -r <this skill>/engine <this skill>/fonts <this skill>/examples <this skill>/assets film/ && cd film && cp examples/template.py my_film.py      # or examples/rooms_film.py
   ```
4. **Show it cheap first** (low-resolution frames before any render). `python3 my_film.py still 0.0,0.5,1.6,3.4,...` (5 s each): look at every one yourself, fix, put them in one sheet with the captions. For anything over 12 s also a **moving preview**: low quality, with the voice, captions and the second in the corner (`references/pipeline.md`). **Wait for the user's yes before the full render.** If they said to go on without asking, continue and say which choices were made.
5. **Render**: `count` first and tell the user the real time (plates × 9 s; rooms × 11 s). Then `plates` in the background, `nohup`, log to a file; it goes from far-apart frames to the gaps, so look at the motion after the first eighth and stop early if something is wrong. It resumes where it stopped.
6. **Finish**: `all film.mp4` does smoothing, sound, export and checks. Look at `look` frames before the export and at `qc_sheet.jpg` after it.
7. **Deliver** the film + a cover (one plate at full quality), one line on what to change, and the honest limits below.

## Time (2 cores, no GPU, measured)
| | |
|---|---|
| One plate 720×1280, 4 samples | 8 to 10 s |
| Plates per second of film | about 30 (more around impacts, fewer at rest) |
| One in-between frame (RIFE) · one finished frame | 2 s · .3 s |
| 9 s film at full quality | 40 min of rendering + 12 min finishing |
| 40 s film in rooms (measured) | preview 26 min · final about 4 h of rendering + 1 h finishing |
| 20 to 30 s film | full quality: 2 to 2.5 h + 30 to 45 min. With `PCT=55 STEP=1,2,6` (about 6 s a plate): 1 to 1.5 h + 25 to 35 min, a little softer. Tell the user before starting |

A program left running after the reply ends is stopped after a few minutes: finish the render before the last message, or say clearly that it goes on when they write again.

## Files
| File | What |
|---|---|
| `engine/film.py` | the film: forms, flows, hits, drops, freeze, colour waves, floating drops, camera |
| `engine/sdf.py` | words, icons, logos, meshes as distance fields, and the morph itself |
| `engine/kit.py` | looks, `from_card` (any brand's colours), set and light, materials, camera path, real models |
| `engine/objects.py` | phone, laptop, mouse, podium, name plate, solid 3D words, metals, printed part |
| `engine/shots.py` | moves for real objects: drop, pop, printing, flying papers, self-moving mouse, podium vote |
| `engine/acts.py` | film in rooms: `Rooms`, jelly in one place (`Act`), jelly in flight (`blob`), swimming, spray, smooth paths (`tr`) |
| `engine/layers.py` | walls with thickness, the opening (`Gate`), water tank, light per room, cards, copies of light, lines that light up, sun |
| `engine/sea.py` | real sea: waves, rings, swells, loop |
| `engine/pictures.py` | real sky around its sun, sand, wood, a repeated design, a fingerprint |
| `engine/smooth.py` · `post.py` · `sound.py` · `qc.py` · `make.py` | 60 fps · grade, captions, interface · music and effects · checks · one command for all |
| `references/look.md` | colour, light, materials: read before the first still |
| `references/layers.md` · `rooms.jpg` | rooms, openings, side view, loop: numbers, code rules, faults · 16 frames of the 40 s film: the level to match |
| `references/gel-morph.md` | forms, flows, freeze, faults and cures |
| `references/motion.md` | weight, camera, rhythm |
| `references/scenes.md` · `models.md` · `models.jpg` | script → object, beat table, list of real models |
| `references/pipeline.md` | commands, settings, faults, checks |
| `references/card-3d.md` | identity card → this skill, codes C3-*, what every other section means at this level, stills and covers |
| `references/research.md` | sources, with date |
| `examples/template.py` | start here for one set |
| `examples/rooms_film.py` | start here for rooms: 12 s, sea → wall opens → cards → wall opens → whale under water → side view |
| `examples/gel_demo.py` | a finished 8.6 s film |
| `examples/real_props.py` | printed part, laptop that works alone, papers, chrome word, podiums |

## With the other skills
- `haider-marketing-agency` keeps the identity, the script gates and delivery; any strong 3D, morph or number 31 is built here.
- `haider-character-3d`: a 3D character that talks and points. Its frames and these can be cut together, or this skill makes the objects.
- Footage the user filmed: the agency's editing recipes; this skill can make inserts for it (`Post` takes any frames).

## Say it straight
- 60 fps: the file is 60. Instagram accepts it, and may play it at 30.
- Pronunciation cannot be judged by ear here: transcribe and compare with the text, and ask the user to listen.
- Music and effects are written in code here, so there is no copyright on them. Trend songs are added by the user inside Instagram.
- Never a real person's face, another brand's logo or a known character as a 3D form. The user's own logo only from their file.
- Report only checks that really ran.
