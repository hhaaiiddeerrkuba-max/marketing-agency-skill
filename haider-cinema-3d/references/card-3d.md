# The identity card and this skill

A card (`=== VISUAL IDENTITY ===`) stays the law: colours, fonts, spelling, pointer, forbidden things. This skill takes from it and gives it a stronger body.

## Reading the card
| In the card | Becomes here |
|---|---|
| primary, secondary, accent | `K.from_card(primary,secondary,accent)` → looks `id_a id_b id_c id_night id_day`. Violet #6A3DFF, cyan #19D3FF, amber #FFB020 are already tuned as `night violet cyan amber day` |
| visual_style G05, background B7, mood V2/V3/V6 | dark sets: `night`, then colour waves |
| visual_style G01/G03/G04, light background, mood V1/V5 | `day` / `id_day`, one wave at the peak |
| title font and weight | `Post(font=...)`, `S.from_text(...,font)`, `objects.word(...)`; body font → `Post(body=...)` |
| pointer P01, C01, C05 | `P.dot()` : the halo dot that jumps from word to word with a ring |
| other pointers | the picture from the agency skill, pasted with `post.paste` on the tracked point |
| M01, ANI-MORPH, T1, M21, T5 | gel morph (this is what they look like at full strength) |
| M05, D3-OBJ, D3-FLOAT | real model or gel → freeze |
| CAM-GLIDE, CAM-ORBIT, CAM-PUSH, CAM-DIVE | one camera path (`motion.md`) |
| spelling, never_show | captions; checked before every render |

## The CINEMA 3D block (page section «سينما 3D», line `cinema_3d:` in the card)
| Code | Means | Build it with |
|---|---|---|
| C3-LAYERS | every idea is a room; the camera flies from one into the next | `layers.md`, `Rooms` |
| C3-GATE | the wall turns to jelly, tears in the middle, the camera goes through | `layers.Gate`, `holeize` |
| C3-TABLE | at the end all layers are seen from the side, standing on one table | `layers.studio`, the `table` room of `examples/rooms_film.py` |
| C3-SEA | real sea, sun and sky; things come out of the water | `sea.Sea`, `pictures.sky`, `layers.sundisc` |
| C3-WATER | water taken from the sea becomes the jelly, and returns | `Act` with a dome in the sea, `sea.bulge`, `acts.tint` |
| C3-DEEP | a room full of water: shafts of light, sand, air | `layers.Tank` |
| C3-CREATURE | an animal of jelly that lives and swims | `acts.swim`, `assets/whale.npz` |
| C3-LOOP | the last second flows back into the first | `layers.md` section Loop |
| C3-GEL | a jelly mass takes the form of every thing that is named | `gel-morph.md`, `Film.go` |
| C3-FREEZE | the jelly hardens into the real object, and melts back | `Film.freeze`, `K.model` |
| C3-WORD | Arabic word made of jelly, letters joined | `S.from_text`, IOR 1.20 |
| C3-ICON | icon or the user's logo as a jelly form | `S.from_picture` |
| C3-SPLASH | falls, splashes, drops fly and return | `Film.drop`, `hit('squash')`, `hit('ripple')` |
| C3-JELLY | everything that lands wobbles, the top later than the base | `film.jiggle` |
| C3-REAL | scanned real objects, never drawn primitives | `models.md` |
| C3-METAL | chrome, gold or titanium word or object | `objects.word`, `metal`, `chromecard` |
| C3-BUILD | the object is built in front of the viewer, layer by layer | `shots.printing` |
| C3-SELF | screen and mouse work by themselves | `shots.Tasks`, `shots.selfmouse` |
| C3-POUR | the colour of the whole set flows out of the object when the idea changes | `f.mood`, `kit.pour` |
| C3-VIVID | saturated colour, never pastel | Khronos view, opposite colours, `look.md` |
| C3-NIGHT | dark neon studio | look `night` / `id_night` |
| C3-DAY | bright white studio | look `day` / `id_day` |
| C3-ONETAKE | one shot, no cut, one camera path | `motion.md` |
| C3-60 | 60 frames per second | `smooth.py`, `post.py` |
| C3-WET | sound of the material: bloop, splash, freeze, melt | `sound.py` |

C3-SEA, C3-WATER, C3-DEEP and C3-CREATURE are places and beings, not a habit: even when they are fixed in the card, use them where the script calls for them.

Nothing chosen but the request is strong, 3D, morph or «مثل بلندر»: three or more ideas in the script → C3-LAYERS, C3-GATE, C3-TABLE, C3-GEL, C3-FREEZE, C3-REAL, C3-VIVID, C3-ONETAKE, C3-LOOP, C3-60, C3-WET; one subject → C3-GEL, C3-FREEZE, C3-POUR, C3-VIVID, C3-ONETAKE, C3-60, C3-WET. First code in the list = the leading one; the others support it.

## The other sections of the card at the level of this skill
When a card has any C3 code (or M05, D3-OBJ, D3-LAYERS, D3-MOCK), the options of all other sections mean the following. New cards (page v8) print these lines under SECTIONS AT CINEMA LEVEL; for older cards use this table yourself.

**Motion style**

| Code | At cinema level |
|---|---|
| M01 | one jelly mass on a distance field: volume constant, a front travels through it, .65-.95 s, complete exactly on the word; never a flat shape morph |
| M02 | the key word is a solid body (jelly from_text or gold objects.word) that arrives with weight and a splash; the other words stay captions in the title font |
| M04 | high side view of the whole set on a table, lens 40, very shallow focus, like a photographed model |
| M05 | scanned CC0 models, path traced, with textures, real shadows and reflections; reached through jelly: exact form, freeze into the real object, melt again. Never drawn primitives, never flat shading |
| M06 | clear jelly or glass with real refraction (IOR 1.28-1.34), light box behind it, air bubbles inside, wet highlights |
| M07 | neon tubes are real lamps in the set and show in floor and jelly |
| M16 | interface cards are plates with thickness on a wall: they flip as a wave from the middle and swing when something hits the wall (cardmesh) |
| M17 | particles are drops of the same material: 12-90 per impact, refracting, falling back into the water (Spray) |
| M20 | rooms in one line on one table; the camera flies through the middle of every wall |
| M21 | real liquid: ocean waves, or drops that join the jelly in its distance field |
| M24 | layers are standing walls with thickness and a gold edge; depth comes from passing them |
| M26 | copies of light: planes of thin lines with scan lines leave the real laptop screen one after the other (about .06 s apart), hang in depth, flicker and fall when the idea ends (lightpicture) |
| M33 | true depth: rooms behind walls that open, not cut-out pictures sliding over each other |
| M34 | interface only on the screen of a real laptop or phone standing in the set |
| M39 | every opening is one step of the zoom: the next room is already visible in the hole; the last form falls back into the first frame, so it never ends |

**Animation**

| Code | At cinema level |
|---|---|
| ANI-SPRING | arrival squash .10-.16, about 3 wobbles per second, damping 4.6-5.2, the top .10-.13 s later than the base, volume constant |
| ANI-FLOW | every path is a smooth function of time that passes all its points without overshoot or stop (acts.tr) |
| ANI-PHYSICS | fall z=h(1-p^2); every hit gives squash, drops, a ring on the water and its sound on the same frame |
| ANI-STAGGER | a wave from the middle: .16-.20 s later per step of distance, every element settles by itself |
| ANI-MORPH | same as M01: jelly mass, travelling front, volume constant, complete on the word |
| ANI-BREATHE | breathing .0035, bubbles rise inside the jelly, camera drifts 2-4 cm per second while something is read |
| ANI-TRAIL | a trail of drops that shrink within .6 s behind a fast ball of jelly |
| ANI-POP | comes out of the water fast, a little too far, settles in .5 s, with ring and drops at the exit |
| ANI-WIPE | the colour of the whole set runs over floor and wall (C3-POUR); never a flat wipe |
| ANI-DRAW | lines in relief on the wall light up from the middle outward, for example a fingerprint for «your own touch» (revealmat) |

**Camera**

| Code | At cinema level |
|---|---|
| CAM-PUSH | push .3-.5 m in 2 s while the mass forms, lens 44, nearly still when it is complete |
| CAM-GLIDE | one path through all rooms, smooth through every key, strongest move while the mass flows |
| CAM-MATCHZOOM | the opening frames the next subject; the camera goes through and lands in front of it |
| CAM-PARALLAX | real layers instead of sliding pictures: ring near, subject in the middle, wall far, all at their own speed; slow at the hit, 2.5-4 m/s through the hole, brake within .35 s; at the end the side view that proves it |
| CAM-PUNCH | zoom punch .03-.05 and shake that dies in .3 s, only when something in the set really hits |
| CAM-HOLD | 2-4 cm per second drift while a word or price is read |
| CAM-ORBIT | 20-30 degrees around the object while it is real, or half a turn of the object itself |
| CAM-DIVE | dive through an opening into water: bubbles, shafts of light, closed sound, then a slow swimming camera |
| CAM-WHIP | out through the glass side and round to the table view: 2 m to 13 m away in about 1.2 s, then a soft brake |

**Transitions**

| Code | At cinema level |
|---|---|
| T1 | the next scene is the same jelly in another form; the set changes with a colour wave |
| T2 | through the hole of the wall into the next room |
| T5 | the form melts, falls into the sea and comes out as the next one; or the wall itself turns to jelly (C3-GATE) |
| T8 | one camera path, no cut and no cross-fade in the whole film |
| TP-ZOOM | through the hole of the wall into the next room |
| TP-MATCH | sun, ring and ball have the same circle on screen, one becomes the other |
| TP-SHAPE | the wall opens from the middle as jelly |
| TP-LIQUID | the wall turns to jelly and tears |

**Background, depth, mood**

| Code | At cinema level |
|---|---|
| B7 | dark room with its own lamps; reflections of floor and jelly do the work |
| BG-WAVES | real sea with sun and sky (C3-SEA) |
| BG-RAYS | shafts of light in deep water (C3-DEEP) |
| BG-PARTICLES | air bubbles or drops in real depth, in and out of focus |
| BG-BLOB | one jelly mass with real refraction instead of flat blobs |
| BG-BOKEH | real lens blur: fstop 3-5 close, .14-.2 from the side |
| BG-RINGS | rings run over real water from every touch |
| BG-SPOT | all lamps of the room go down, one stays on the subject |
| BG-CLOUDS | a real sky photo behind the set, reflected by the water (pictures.sky) |
| D2 | real refraction, thickness and wet highlights |
| D3 | inflated forms are jelly with bubbles inside, not matte clay |
| V3 | 44 mm lens, shallow focus, one take, low sun or one lamp |

**Light**

| Code | At cinema level |
|---|---|
| LI-SPOT | all lamps of the room drop to about 20 % in .1 s exactly on the word; the only light left belongs to the subject (screen line, bulb) |
| LI-RIM | two coloured strip lamps outside the picture draw the wet edges |
| LI-GLOW | the object gives the light itself (filament, screen, lit lines); glow in post only from local contrast |
| LI-DIM | room lamps dim within .1 s on the word, the subject keeps its light |
| LI-GOLD | low sun straight behind the subject, gold highlights on water, coins and numbers |

**Effects**

| Code | At cinema level |
|---|---|
| FX-SHAKE | camera shake only on a real impact, gone in .3 s |
| FX-BURST | drops that refract and fall |
| FX-RIPPLE | a ring runs over the water from the touch |
| FX-FREEZE | the jelly hardens into the real object with a glowing front (C3-FREEZE) |
| FX-FLARE | streaks only from the brightest points of water, gold and glass |
| FX-PARALLAX | real rooms and walls, see CAM-PARALLAX |
| FX-RAMP | the change of speed is in the camera path: slow at the wall, fast in the hole, slow in the room |

**Storyboard and call to action**

| Code | At cinema level |
|---|---|
| SB-PSC | problem in a dark room, the wall opens, the solution stands in a bright one |
| SB-BA | before in the first room, after behind the opening, both on the table at the end |
| SB-LIST | one room per point, gold numbers on the edge of the table |
| SB-JOURNEY | fly through all rooms, then the side view of the whole journey on one table |
| SB-ZOOM | rooms inside openings, last frame = first frame |
| SB-REVEAL | the product stands behind a wall that turns to jelly and opens; it is lit before the camera arrives |
| SB-STAT | the number is solid gold and shoots out of the sea on its word |
| CT-DM | jelly chat bubble -> paper plane that flies into the sea, then the glass button with the pointer |
| CT-SEND | paper plane of jelly takes a curve and dives; ring and splash |
| CT-SAVE | bookmark icon as jelly, then the glass button |

**3D scenes, text, sound**

| Code | At cinema level |
|---|---|
| D3-PHONE | real phone model whose screen is a lamp in the set |
| D3-OBJ | scanned CC0 model by meaning (references/models.jpg), reached through jelly, real for 1.1-3 s |
| D3-MOCK | the user's own .glb, or the outline of their product photo in jelly; then it freezes into the product |
| D3-BOARD | the rooms from above and from the side on one table |
| D3-LAYERS | walls with real thickness that open in the middle (C3-LAYERS, C3-GATE) |
| D3-STAGE | dark studio with neon rings and a polished floor |
| D3-FLOAT | plate with thickness that hangs, swings and reacts to hits |
| TX-ELASTIC | the key word is jelly (C3-WORD) |
| SO-SFX | splash, bloop, tear, freeze and melt made for the picture (C3-WET), 13-15 dB under the voice |

## As a still (post, carousel, cover)
Render one plate at `PCT=100 SPP=24` at the peak moment (half frozen, half gel is the best cover), 4:5 with `K.reset(w=1080,h=1350)`, then type with the agency skill's post engine or `Post.still`. A carousel = the same mass in another form on every slide, set colour changes per slide.

## Block to paste under an existing card
```
CINEMA 3D (skill haider-cinema-3d)
cinema_3d: PRIMARY[C3-LAYERS] | FIXED[C3-GATE, C3-TABLE, C3-GEL, C3-FREEZE, C3-REAL, C3-WORD, C3-SEA, C3-WATER, C3-VIVID, C3-ONETAKE, C3-LOOP, C3-60, C3-WET]
sets: one room and one colour per idea, all standing on one table
rule: 3D objects are real scanned models or gel in their exact form; never flat, never pastel; captions stay in my title font.
```
