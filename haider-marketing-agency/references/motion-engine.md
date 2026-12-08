# Engine, motion language, sound, QC, max-effort mode

Colours, fonts and style always come from the identity card. Numbers here are starting values, not fixed rules; the user's request overrides them. Never claim a tool is installed without testing it.

## Environment check first (any platform)
Rendering (video, 3D, image files, the credit mark) needs a shell or code-interpreter sandbox with Python/Pillow and ffmpeg (Chrome only for the 3D engine). Test what exists before promising anything. In a plain chat with no sandbox, still do every part that is text or specs (hooks, scripts, storyboards, captions, voiceover text, content plans, design briefs, prompts for other tools) and state clearly which steps need a sandbox; never fake a render or a check.

## D. Shared engine (works in the cloud: no installs, often no Chrome)
- Check tools first: `ffmpeg`, Python PIL/cv2/numpy, node, Chrome. Default render: Python + Pillow frames piped as raw RGB into ffmpeg; Playwright/HTML canvas only if Chrome works; Remotion only if `npx remotion` runs.
- Output 1080×1920, 30 fps, H.264 CRF 18, yuv420p, AAC 192k, +faststart (plays on iPhone). Safe zone: top ~250, bottom ~380, sides ~65-90 px; key text above the last third.
- Arabic text: Pillow RAQM (`layout_engine=ImageFont.Layout.RAQM`, `direction='rtl'`); each word a sprite at ~1.3× supersample, placed right-to-left, revealed word by word with a spring pop; auto-fit line width. Arabic words are drawn whole; write Latin words (brand names, English terms) separately from Arabic; use Arabic-Indic digits only if the card says so.
- Motion language: one endless board with continuous camera glide, or meaning-linked UI objects; morph word↔shape with the whole word as one path; springs and soft bezier, never linear; anything on screen >2 s breathes; the guide dot is fast and reactive (D2) with a ripple on each hit; impact layer only on real hits (≈7% zoom punch, short shake, colour split, tiny flash), at most every 2-3 s. Change the style family each video unless the user asks for the same one. Do not use flat plain backgrounds unless the card says B3.
- Presets (names in `identity-system.md`): CAM-PUSH, CAM-GLIDE, CAM-MATCHZOOM, CAM-PARALLAX, CAM-PUNCH, CAM-HOLD; ANI-SPRING, FLOW, PHYSICS, STAGGER, BLURIN, MORPH, BREATHE, TRAIL. Name them in storyboards.
- Footage cutting: word-timed transcript; EDL on word boundaries with 60-80 ms padding and 10-20 ms crossfades; remove dead start/end, false starts (keep the last take), fillers only if the meaning is identical; pauses >0.30 s → 0.12-0.18 s; hide jump cuts with zoom alternation (1.00/1.12/1.00/1.18) or a graphic; a visual change every 3-5 s. Phone .mov may be rotated: probe it.
- Face-safe: track the face (tripod: one generous box checked on ~16 frames; moving head: skin mask + keyframes); register every caption/card box per frame; deliver only with 0 overlap frames. Cards sliding toward a face use ease-out, not spring overshoot.
- **3D:** any 3D ask uses the ready engine (`3d-method.md`, `engine3d/`). Never rebuild a 3D renderer from scratch.
- Character rig: parts on real joints, planted feet, elbow by foreshortening, nod on stressed words, shake on negation, idle breathing; mouth shapes checked at 4× before render; no AI video for the character.

## D1. Board journey + free morph (default for motion videos)
- **Big board, close camera.** Every phrase (split by meaning, 2-6 words) is written at its own spot on a large board. Stops go in all directions about 900-1100 board px apart, with the angle changing each stop (never a straight line, never a fixed screen spot).
- **Camera:** zoom ~1.18 at a phrase, easing out to ~1.05 while travelling; banks 2-5° into turns. It holds on each phrase with a slow drift (~70 px toward the next stop) and travels only in the last ~0.3-0.36 s on a Catmull-Rom curve, landing on the first word of the next phrase (arrive ~0.04 s after its start). Background blobs move with parallax 0.35; a thin thread draws the travelled path.
- **Words on the board:** word-by-word spring reveal on the spoken time, current word in the accent colour, slight tilt per phrase (±2-4°). Only the previous phrase stays faintly (30%, fading in 0.8 s).
- **Free morph object.** ONE object never cuts: it flies to every new phrase (start 0.42 s before it) on an arc that bends away from the words being read, leaning and stretching with speed (+12% at mid-flight). It morphs on key words: word ↔ circle / square / photo frame / avatar circle / next word, colours blending. Morph = liquid field mix: blur both masks with σ = 24·sin(πp), mix with eased p, threshold with smoothstep half-width w = 0.025 + 0.475(1−sin πp)^6, duration ~0.42 s starting 0.32 s before the word. Photos fill the shape only after it settles and fade before the next morph.
- **Morph style rule.** The SAME object transforms; it never exits and a new one never enters: chart → circle → rounded square → photo frame → mic → pointer → back. One object id for the whole sequence, area within 0.8-1.25× between states; data points travel to their new place; colours blend; the middle frame of a morph shows a real in-between shape, never a cross-fade; in 3D the flat object tilts, gets thickness by stacking slices, then becomes a box/sphere/card through the 3D engine with no cut.
- **Face rule:** photo states sit farther from the words (offset ~440-500) and fly on the arc away from them; QC must show 0 overlap frames.
- **HUD stays readable:** only small fixed elements (a checklist row at the top, a slim waveform at the bottom); everything else lives on the board.

## D2. Guide dot (fast, interactive, free)
- **Wander, then dash.** Between hits it wanders around the morph object on a smooth changing orbit (radius ~250±60, about 1.9 rad/s). It leaves 0.24 s before each hit and dashes there; it taps the first word of every phrase and every morph; after a hit it springs back out in ~0.28 s.
- **Arrive early:** it lands 1-2 frames before the element appears, so the hit seems to cause the element.
- **Feel:** anticipation (pull back 10-15 px for 2 frames), fast ease-out travel on a curved arc, small overshoot; squash-stretch along velocity (up to 1.35 × 0.8); trail length scales with speed.
- **Hit:** ripple + 6-10 sparks + the target gets a 4-6% bump.
- **Checks:** sample its position every frame; flag any hop slower than 0.4 s or any hit that lands after the element appears; fix before the full render.

## E. Sound
- Decide per project: voice / music / SFX / any mix / silent. Silent stays silent.
- Music and SFX are composed in code (original), each SFX exactly on a visual hit. No copyrighted tracks; trending audio is added by the user inside the platform at low volume.
- **Whooshes stay quiet:** morph whooshes about 25 dB under the voice, other SFX about 15-20 dB under, all sidechain-ducked by the voice; measure it.
- Voice chain: highpass 80-90 Hz, light `afftdn`, de-ess (cuts ~3.5 and 6.5 kHz), gentle compression (~2:1), small presence lift; music ~11-12 dB under speech and ducked.
- Master: alimiter ~0.89 then two-pass loudnorm to about −14 LUFS, true peak about −1.5 dB; verify with `ebur128`; audio length = video length.

## F. QC and delivery (every video)
1. Contact sheet of every beat (start, peak, end of each event) and full-size crops of every text line; look at all of them before the full render; fix, then render.
2. Checklist: the card's colours (hex) and fonts, Arabic letters connected and spelled right (read every word back against the source), safe zone, 0 face-overlap frames, guide dot timing, shakes only on hits, duration, loudness, plays on iPhone. Say honestly what could not be checked.
3. After the full render, extract frames from the final MP4 itself at each event and check again; anything off gets a fix and a re-render of that part.
4. Credit mark (SKILL.md section D), then send: MP4 + 4:5 cover (hook text + face, centre-safe) + a short report. Save project decisions to the user's Drive folder only with a yes.

## H. Max-effort mode (always on)
- **Understand fully first.** Read or transcribe all of the input; list the user's words, facts, timings and constraints before planning. Ask once if anything is unclear; never guess the meaning.
- **Plan in detail.** Every beat gets exact start/end times tied to the words or the beat grid (frame-accurate at 30 fps), a reason and the preset used. No element without a reason.
- **Timing:** visual events land on the spoken word within ±1 frame; captions appear on the word, never early; cuts sit on word boundaries; audio and video lengths match.
- **Text:** check every caption against the transcript word by word; Arabic shaping and joins correct; no fallback glyphs; nothing clipped by the safe zone or another element.
- **Motion:** no linear motion; springs settle without jitter; nothing pops in or out in one frame; impact only on real moments; no frame frozen for more than about 1 s.
- **Sound:** every SFX on its visual hit; the voice clear and never masked; loudness verified.
- **Iterate until it passes.** Render test stills, inspect, fix, repeat. Deliver only when the checklist passes; list anything that still could not be verified (for example listening by ear).
- **Report what changed** in plain words and say what the next improvement would be.
