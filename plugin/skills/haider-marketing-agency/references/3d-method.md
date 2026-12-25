# 3D method: engine3d (real 3D from code, fast to reuse)

**Choose first.** Morph, gel, real objects, rooms, sea, «شغل قوي» → the skill `haider-cinema-3d`. A 3D character → the skill `haider-character-3d`. Objects written with one word → `engine3d/letters/`. This engine is for phone, map, city, stage and board, and for every 3D ask when those skills are not there.

Use it for: «الكاميرا تغطس بالشاشة», «خريطة 3D», «مسرح», «مدينة», a phone that turns, a 3D hook, or recipe 31 without the cinema skill. It is a method plus a ready engine, not a look: colours, scenes, objects, texts and camera paths change every video. Only the process and the engine files stay the same.

## 1. What is in `engine3d/`
| File | Job |
|---|---|
| `scene.html` | One WebGL2 raymarching (SDF) shader with no fixed colours. Scenes: 0 device (phone with a textured screen), 1 hub (centre + ring of icon districts + spokes), 2 stage (LED wall texture, faceless performer silhouette, crowd, light beams), 3 free (objects only), 4 city street (road, moving cars, lamps, buildings rising floor by floor, cranes, cinematic sunset to dusk). Up to 16 free objects can be added to scenes 0-3. |
| `r3d.py` | Headless Chrome (Playwright, SwiftShader) renderer. `R3D` sets any uniform by name and two textures (slot 0 screen/LED, slot 1 card objects). `render_frames()` is resumable: frames already on disk are skipped. `objects([...])` packs the free-object list. `python3 r3d.py` is a smoke test that renders all 4 scenes. |
| `cam.py` | Easing (ss, eio, eo, spring, pop, pulse, beat), `Path` (PCHIP time + Catmull-Rom camera keys with roll and fov), `OrbitPath` (keys as target, distance, azimuth, elevation 0-90°), `orbit`, `whip`, `device_view` (phone float + dive in/out), `dive_match` (fov for a seamless screen dive), `proj` (world point to pixel, identical to the shader), `device_point`, `hub_pos`. |
| `palette.py` | Palettes to shader uniforms and Pillow RGB. Presets `CLEAN`, `WARM`, `NIGHT`, or `custom={...}` built from the user's identity card (the card always wins). |
| `overlay.py` | 2D layer: `Fonts` (the identity fonts only, `.missing()` glyph check), RTL `sprite`, `pill`, `paste`, `label`/`label_box`, `Morph` (one liquid-morphing object), `Host` (sticker that stays on and moves), `Dot` (guide dot), `Captions`, `bloom`, `flash`, `QC` (face overlap + safe zone), `Encoder`, `sheet`, `mux`. |
| `audio.py` | `Mix`: voice chain, music in code (bpm, chords, pad/pluck/bass/kick/hat), SFX (whoosh, pop, chime, click, tick, typing, boom, crowd), ducking, two-pass loudnorm to −14 LUFS. |
| `words.py` | SRT (1 word per cue) to words, `tighten` (cut pauses and return voice segments), `phrases`, `find`. |
| `sketch.py` | The hand-drawn layer for the board scene: `Board` (paper + grid texture, ink `stroke`s drawn by the pen, marker `fill`s that sweep in, `car`s traced in top view then coloured, `cars3d` for the 3D models, `pen` position, `events` for ripples and sounds), shapes `circle`, `rect`, `rrect`, `line`, `arc`, and `Car` drawings (sedan, hatch, suv, pickup, van). |
| `shot.py` | `Shot(scene, t0, t1, view, uniforms, screen, card, inner, inner_mix, xfade_in)`. |
| `template/plan.py` | The only file to edit per video. The copy here is a working 6 s demo: phone, dive, hub map with labels, free objects, morph, host, dot, captions, sound. |
| `examples/board_plan.py` | Tested board film with script and titles: the dot draws the plan → towers rise → streets → trees → cars drawn then rising in 3D and driving; camera 45° → 90° → 0° street level → 90° → 50°. Copy it as plan.py to start any "drawn then built" video. |
| `examples/city_plan.py` | Tested city plan (street level with cars → buildings rise → crane-up reveal at dusk). Copy it as plan.py to start any city/street video. |
| `template/make.py` | Runner: `check`, `stills`, `3d`, `redo`, `comp`, `audio`, `mux`, `qc`, `all`. Never edit it per video. |

## 2. Fast start
```bash
E=<skill folder>/engine3d                 # e.g. find / -path '*haider-marketing-agency/engine3d/scene.html' 2>/dev/null
mkdir -p ~/work/<video> && cp $E/template/*.py ~/work/<video>/ && cd ~/work/<video>
mkdir -p fonts   # copy the identity fonts into fonts/ (from the user's Drive, or assets/fonts in this skill; never a system font)
export ENGINE3D=$E PROFILE=CLEAN          # or WARM, NIGHT; or custom colours from the identity card in plan.py
python3 make.py check                     # glyphs, shots cover 0..DUR with no gaps
python3 make.py stills 0 1.5 3 4.5 ...    # 3D + overlay stills -> stills.jpg; look at EVERY beat before rendering all
python3 make.py 3d 0 380                  # render in chunks that fit one 10-min shell call (see §8)
python3 make.py 3d 380 760
python3 make.py comp                      # overlay + QC (needs face_overlap_frames 0 and unsafe_frames 0)
python3 make.py audio && python3 make.py mux && python3 make.py qc 0 2 4 ...   # final_qc.jpg is pulled from the final MP4
```
Running the demo as-is (`python3 make.py all`) is the quickest way to check that Chrome and SwiftShader work in a new session.

## 3. Planning (before any code)
1. **Words first.** For a voice video: transcribe (Scriptivox SRT, 1 word per cue), then `words.from_srt` and `words.tighten`, and put every event on `W[i]['s']`. For a silent video, the approved caption timeline is the clock.
2. **Beats → shots.** Each beat says what the camera does and why, tied to a word. A typical arc: hook on a 3D object from frame 1 → camera move on the key word → dive into a screen or whip into a new space → reveal (map / stage / objects) → pull back out for the ending. One idea per shot. Vary the scene type, path and colours of states every video so it never looks like a template.
3. **Overlay.** One `Morph` object carries every title and card (states on key words). The host sticker (if this video has one) stays on screen and moves between free spots. The dot taps every new element. Captions sit at y≈1465 below everything.
4. **Sound.** Voice chain, music in code, one quiet SFX per visual hit (whoosh on camera moves, pop on morphs and pop-ins, chime on route steps).
5. **Approval gates still apply.** Script/captions approved → storyboard (beats table with times, scene, camera move, morph state, SFX) approved → stills sheet → full render.

## 4. Scene reference (uniforms)
Common: `uScene`, `uCam`, `uTgt`, `uFov` (radians, vertical), `uRoll`, `uT` (time), `uBeat` (0..1 pulse), palette (`uBgA` top, `uBgB` bottom, `uBase` surfaces, `uInk`, `uNight`, `uPal[6]` accents, `uBlobs` background blobs 0..1).
- **0 device:** `uPM` (rotation, use `cam.device_view`), `uPP`, `uDev` half size (.74, 1.56, .075 = phone; try (1.1, 1.5, .06) for a tablet), `uDevR` corner radius, `uScreenIn`, `uScreenOn`, `uCamBump`. Screen texture = slot 0 at the lit screen's aspect (540×1200 for the default phone).
- **1 hub:** `uN` districts (≤12), `uRing` radius, `uIcon[i]` icon id, `uIconCol[i]` palette index, `uPop[i]` scale (use `cam.pop`), `uGlow[i]` emissive bump (use `cam.pulse`), `uPath` spokes 0..1, `uHub` centre dome scale, `uSats` orbiting balls, `uSpin` district spin speed. World position of district i: `cam.hub_pos(i, n, ring)`.
- **2 stage:** LED wall texture in slot 0 (draw text, numbers or a waveform from the real voice on it), `uLed` (half x, half y, centre height), `uLights` (1 on, fade to ~.08 for a blackout), `uArm` (performer raises the mic), `uCrowd`. Beams use the palette. The performer is a faceless silhouette by design.
- **3 free:** `uGround` 1 for a floor; everything else is objects.
- **4 city street (cinematic light built in):** `uBuild` 0 = empty lots → about 1.08 = every building finished; buildings rise floor by floor in a wave from the camera end down the street (`uWave` 1; 0 = all together), raw-concrete top floor and tower cranes while building. `uDusk` 0 golden hour → 1 night (sky darkens, windows light up one by one, street lamps and car lights come on). `uSunAz` 0 puts the low sun at the end of the street (backlit, long shadows toward camera, glowing haze); larger values move it to the side. `uSunH` sun height (.02-.2), `uFog` haze (.008-.015), `uCarSpd` car speed (about 7), `uGrain` film grain. Layout (world units): road along z, |x| < 3.2; lanes x = −1.6 (cars toward +z) and +1.6 (toward −z); sidewalks to |x| 5.4; lamp poles every 8 at |x| 3.6; buildings from |x| 5.95 to about 9.9, one per 4.8 along z, up to about 21 tall. Camera: street level at x≈4.7, y≈.85 looking down −z (stay off the lamp line |x| 3.6 or a pole fills the frame); crane up to y≈11-16 behind for the reveal. Grade (film curve, contrast, cool shadows, warm highlights, vignette, grain) is applied in the shader for this scene.
- **5 board (drawing board, ink look built in):** a paper board seen from above with a soft grid; texture slot 0 is `Board.texture(t)` (strokes, fills, drawn cars). Buildings: `r3d.buildings([dict(pos, half, h, floor, g, col)])` (up to 24; `g` 0..1 builds floor by floor, the floor in progress glows). 3D cars: `Board(solid=True)` and `**bd.cars3d(t)` in the uniforms (up to 8; real-car proportions for sedan, suv, hatch, van, pickup, scaled to their drawing, they rise out of the drawing at `go` and drive the same path). `uInkK` ink outline strength, `uHatch` hatching in shadows. Free objects (trees, the pen) work here too.
- **Free objects (any scene, max 16):** `r3d.objects([dict(type, pos, size, rot=(x,y,z) radians, col=palette index or -1 for base, x=round radius or icon id, emit=0..1), ...])`. Types: `box` (size = half sizes), `sphere` (size.x = radius), `cyl` (radius, half height), `torus` (R, r), `capsule` (radius, half height), `icon` (size.x = scale, x = icon id, pivot at the base), `card` (half sizes; its front shows texture slot 1 - text, a photo, a UI).
- **Icon library (ids):** 0 mic, 1 globe, 2 cards/files, 3 brush, 4 nodes/links, 5 browser window, 6 tower/code, 7 database/memory, 8 clock, 9 phone/play, 10 chat bubble, 11 map pin, 12 gift box, 13 heart, 14 cube, 15 star.

## 5. Camera recipes (values that worked)
- **Path:** `cam.Path([(t, pos, tgt, roll[, fov]), ...])`. Put keys on word times. Roll ±.06-.14 rad on fast moves, 0 on holds. Keys 0.6-1.0 s apart for "fast", 1.5-2.5 s for calm. Never two keys at the same position (the camera would stop dead).
- **Phone float:** `cam.device_view(t, t0, t1, beat_fn=..., shake_at=word_time)` gives a gentle sway, beat kicks and a «no» shake (yaw 0.22 rad, decaying, on a negation word).
- **Dive into the screen (signature move):** the phone shot has `inner=<index of next shot>` and `inner_mix` ramping 0→1 over ~0.5 s from the dive start, so the screen already shows the next scene (rendered at `fov_tex`=1.0). The camera pushes from 6.35 to 2.6 units. The next shot has `xfade_in=.13` and **fov = `cam.dive_match(.75, 2.6, 1.49, 1.0)` up to and during the cross-fade**, then eases to its own fov (~.9) over 0.6-0.7 s. With a wrong fov the cross-fade shows a double image. Its first camera key is at the dive start, so the screen and the full frame show the same moving camera.
- **Pull back out into the phone (ending):** a device shot with `device_view(..., out=True)`, `inner=<scene shot>`, `inner_mix` 1 then fading to the phone UI near the end, `xfade_in=.13`. The scene shot eases its fov back to the matched fov in the last 0.5 s before the cut.
- **Whip:** `cam.whip(view, t, t0, t0+.16, angle=1.2-1.4, roll=.25, out=True)` to leave, and `out=False` with a negative angle to arrive; put `O.flash` on the cut frame and a whoosh 0.1 s before.
- **0° to 90° (board/any ground scene):** `cam.OrbitPath([(t, target, distance, azimuth°, elevation°, roll, fov), ...], ymin=.1)`. Elevation 89 = straight down (the plan reads like a map), 35-50 = the classic 3D look, 0-3 = eye level in the street. Never park: change azimuth 10-25° between keys. For eye-level shots, put the camera in a lane whose cars drive AWAY from it, and check `min distance camera-to-car` for every frame of that stretch (a car through the lens fills the frame with one colour); `ymin` stops the spline from dipping under the ground.
- **Map reveal:** pull up to a high key (y≈16, z≈11 for ring 4.3) for 0.5 s, hold with a slow drift while labels pop, then swoop low to one district.
- **Beat life:** `uBeat=cam.beat(t, bpm)` makes districts and crowd pulse; add `-.25*beat` to the phone distance for kicks.

## 6. Overlay recipes
- **Projection:** labels, dot targets and no-go boxes use `cam.proj(meta, world_point)`; `meta` (camera per frame) is saved by the 3D pass, so the 2D always matches the render. Keep labels inside y 500-1260, test `O.label_box(...)` against the host box before drawing, sort by depth (far first).
- **Morph:** `O.Morph([dict(t, w, h, fill, x, y, paint=O.text_paint(FONTS, [(text, size, colour), ...])), ...], shadow=accent)`. State at t=0 uses `pre=.4` so the hook reads on frame 1. Morph duration 0.42 s; states on key words; top of the box ≥ 250 px from the top edge.
- **Host sticker:** `O.Host(img, stops=[(t, x, y, scale)], nods=[word times], shakes=[negation times], beat_fn=...)`. Short moves arc, moves over 300 px pop out and pop in. Pick stops in free space for each shot (corners beside the action, never where captions or labels live). Use a head sticker only when the user gives one for this video.
- **Dot:** `O.Dot(colour)`; hits = morph state times + label times + buttons + a tap on the phone UI (`cam.device_point`). It arrives 0.2 s early, ripples, and returns.
- **Captions:** `O.Captions(W, phrases, FONTS, ink, hi)`; one highlighted word at a time.
- **Flashes:** `O.flash(cv, t, [cut times])` on every hard cut and whip.
- **QC inside overlay():** `qc.text(box)` for every text/card, `qc.face(host_box)`. `make.py comp` prints `face_overlap_frames` and `unsafe_frames`; both must be 0.

## 7. Sound recipe
`A.voice_file(path, SEGS)` (same segments as the words), `A.music(bpm, chords, style, level=-18)`, then SFX on the same times the visuals use: whoosh at dive/whip starts (quiet by design), pop on morph states and pop-ins, chime ladder on route steps, `crowd` + `boom` for a stage, `typing` for typed text. `make.py audio` prints LUFS, LRA, peak and the voice/music/SFX levels; check them against section E.

## 8. Speed and reuse (why it is fast now)
- Measured on this box (2 CPUs, SwiftShader): about 0.9-1.0 s per 720×1280 phone frame (including its inner screen render), 1.3-1.7 s for hub/free/stage frames, 3.2-4.4 s for city frames (long rays, long shadows), 3-7.6 s for board frames (slowest at low angles with all towers and cars in view; 13.8 s took about 45 minutes). 900×1600 costs about 1.6× more. A 25 s video at 720×1280 is about 15-20 minutes of 3D (city: about 45 minutes).
- A shell call stops at 10 minutes and background jobs die after the reply, so render in foreground chunks that take under about 8 minutes: about 350-380 frames for phone/hub/free/stage, about 80-120 for city (`make.py 3d 0 85`, then `85 165`, ...). Rendering is resumable, so a cut-off chunk just continues.
- Only the 3D pass is slow. Overlay, captions, morph, sticker, dot and sound changes need only `comp` (about 25 s per 6 s of video), `audio` and `mux`. `stills` always re-render their frames, but `3d` only fills MISSING frames: after changing shots, cameras, uniforms or textures, run `make.py redo f0 f1` for that range (or delete `f3d/`). `make.py` prints a note when plan.py is newer than the cached frames. It cannot see edits to scene.html: after changing the engine, delete `f3d/` before the full render (stills from an older shader would stay in the video).
- A new version with the same 3D: copy the folder and keep `f3d/` (or symlink it). A version that changes only one part re-renders only that range.
- Start every video with `stills` on each beat (12-16 frames, about 30 s) and fix there; never discover problems in the full render.
- Use 720×1280 by default; 900×1600 for a hero piece or close-ups of thin details.

## 9. QC for 3D (add to section F)
- Stills sheet of every beat; then frames from the final MP4 (`make.py qc`).
- `check` passes: no missing glyphs, shots cover the whole duration.
- Dive frames: no double image in the 0.13 s cross-fade (fov matched).
- Labels never clipped, never under the sticker, inside the safe zone. `face_overlap_frames` 0, `unsafe_frames` 0.
- Nothing frozen for more than about 1 s (breathing, beat pulse, slow drift).
- Loudness about −14 LUFS; every SFX on its visual event.
- Say what was not checked (by ear, on iPhone).

## 10. Pitfalls already solved (do not repeat)
- Wrong shader path (an old folder's scene.html) silently renders the old colours: the engine now has one `scene.html`; pass `scene=` only on purpose.
- Tajawal has no `←`, `✓`, `٬`: `make.py check` lists missing glyphs; draw arrows/ticks with `O.arrow` / `O.check`, write numbers without the Arabic thousands separator, write durations like `0:34` in Latin digits.
- Never glue Arabic letters to Latin; «Claude» is its own sprite. Use `١٩` not `#19`.
- Captions and labels overflowing: Captions wrap at 840 px; labels clamp inside the frame; limit label y range.
- A card fading while its child (a bar) did not: draw children with the same alpha (all `paste` calls take `a`).
- Sticker under text after a long hop: hops over 300 px pop out/in; host stops are placed per shot; QC proves 0 overlaps.
- Hook text not visible on frame 1: `text_paint(..., pre=.4)` for the first morph state.
- Two words highlighted at once in captions: fixed (one active word).
- Dive double image: destination fov must equal `dive_match` during the cross-fade.
- Real people: never model a real person's face or likeness in 3D (no 3D «Massari» from a photo). Use a faceless silhouette and their name as text only.
- Numbers on screen (followers, goals) only from a real source with the date; keep them in one variable in plan.py so a change only re-runs `comp`.

## 11. Extending the engine
- **New icon:** add a branch `if(i==16){...}` in `icon()` in scene.html (local unit space, base at y=0, about 1.2 tall) and add it to the table in §4.
- **New scene module:** write `vec2 mapX(vec3 p)` returning (distance, material id), add it to `map()` under a new `uScene` value, add materials in `main()` with unused ids (free ids: 2, 4-9, 22-23, 26-29, 34-39, 43-49, 58-59, 76-89, 102+; 60-75 are the free objects, 90-101 the city). Keep a bounding test so far rays skip it (see `rayMask` in the hub). For repeated parts (domain repetition, like the city cells), test the current and the nearer neighbour cell and clamp the distance to the edge of the tested cells (see `bldAll`), or tall parts further on get cut by over-long steps. A scene with its own look can have its own shading function and grade (see `shadeCity` / `gradeCity`).
- **New uniform:** declare it in scene.html, then pass it by name from plan.py; the page sets any active uniform automatically.
- **WebGL uniform types:** the page sets float, vec2, vec3, vec4, int and mat3 uniforms by name. A new uniform of another type needs a case in `setU` in scene.html, or it stays at zero without any error (that is how the 3D cars stayed invisible on the first board test).
- **Many repeated parts** (for example hundreds of nails on a board): do not use 16 free objects; write a module with domain repetition (like `crowd()` or the city), or use a Three.js page (see `khayt-w-athar/14-3d-mockup-method.md`).
- **Sound helpers for city scenes:** `A.rumble(t0, t1)` traffic bed, `A.passby(t)` a car crossing the camera (the example computes the crossing times from the same car layout as the shader), `A.riser(t0, t1)` + `A.boom(t1)` for the build-up and its finish.


## Deep layers and the floating card (`engine3d/deep-layers/`)
For **D3-LAYERS** and **D3-FLOAT** (and the CAM-AUTO camera rule) use the tested engines in `engine3d/deep-layers/` (see its README): `deep3d.py` + `fast.py` for posts that split into 3D layers, `board3d.py` for one floating card with a camera that dives, pulls back and dives again, `audio4.py` for music and one sound per camera move. Same order as above: stills of every beat → look and fix → render in chunks → sound → QC frames from the final MP4. Replace every placeholder text with the user's confirmed facts only.
