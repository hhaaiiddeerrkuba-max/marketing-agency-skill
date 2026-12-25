---
name: haider-character-3d
description: "A fixed 3D character that talks, points, counts and reacts in the user's videos and posts, with 3D objects beside it: a ready robot host in the brand's colours, or the user's own character. Use for شخصية ثري دي، كاركتر، شخصية تحچي، روبوت مقدّم، avatar, mascot, 3D presenter, or a card with character_moves."
---

# Character 3D by Haider: one character, every video

A real 3D model with bones, not a picture that is pulled around. Bodies move with recordings of real people, hands and face follow the script, and **no move is rendered before an automatic check says PASS**. Speak to the user in their own language and dialect, short, for a phone. Work language here is English.

## Which character
Take the first one that exists, and keep it for good: the same character in every video, only the movement changes.
1. **The card says where it is** (`character_files:`).
2. **The user's own package**: Google Drive folder «Marketing Agency Studio» (any subfolder), a zip whose name starts with «character» or «مجسم الشخصية». Highest version number wins. It is complete by itself: unzip it, read its README and work inside it.
3. **`engine/characters/me/`**, if the user's own character was built in this session (`references/own-character.md`).
4. **The ready host** `engine/characters/host/`: a robot in a hooded jacket with a face of light. It takes the colours of the card and works at once.

Tell the user in one line which one you use. Nobody else's face: only the user's own likeness or a person who agreed, never a celebrity and never a known character.

## Set up (once per session, about 20 seconds)
```bash
cp -r <this skill>/engine character && cd character
python3 setup.py card.txt            # the identity card saved as text; or primary=#6A3DFF accent=#FFB020 ... The host wears the main colour, the stage takes the others
python3 moves.py sheet all all.png 8 # every move on one sheet: look at it before you choose
```
Needs Python with playwright, scipy, opencv and pillow, Google Chrome (or Chromium), and ffmpeg. `setup.py` names what is missing. No sandbox: write the storyboard and say that the film itself needs one.

## Work order
1. **Script.** The user sends it (and the voice recording, if there is one). Do not change their words.
2. **Storyboard**, one row per sentence: second · words · move · face · camera · object that appears. Choose the move by what the sentence means (table below). Never the same move twice in a row, never the sequence of the last video. **Wait for the yes.**
3. **Plan** as `plan.json` (head of `engine/film.py`). A new gesture that is not in the library is written as data: `references/moves.md`.
4. **Check:** `python3 film.py plan.json check`. It runs in the size of the video, because a reel shows less to the sides than a post. FAIL = fix or replace that shot. `film.py` refuses to render before that.
5. **Moving test:** `python3 film.py plan.json test.mp4 --low`. Look at the frames yourself (one sheet, start, peak and end of every shot), then send it. **Wait for the yes.**
6. **Full render:** `python3 film.py plan.json film.mp4`, in the background with `nohup`; it says how long it takes and goes on where it stopped. Captions, music and effects are added after it with the agency skill.
7. **Deliver** film + cover, one line on what to change, and the honest limits below.

A post or cover: one frame at the clearest moment of the move, `moves.Player(1080,1350,moves.build(['ME-POINT']),1024).frame(n)`, face and both hands inside.

## Moves by meaning
| The sentence | Move |
|---|---|
| plain talk, explaining | `ME-TALK` … `ME-TALK6`: six parts, every sentence takes another one |
| names a thing or a tool | `ME-POINT` (points at it) · `ME-HOLD` (it stands on the palm) |
| list, steps, numbers | `ME-COUNT` |
| question, then the answer | `ME-THINK` |
| surprise, strong result, hook | `ME-WOW` |
| myth, common mistake | `ME-NO` |
| something failed | `ME-FAIL` |
| not sure, comparing | `ME-SHRUG` |
| tested tip | `ME-OK` |
| funny moment | `ME-LAUGH` |
| comments, save, share | `ME-CTA` |
| hello, goodbye | `ME-WAVE` |
| story, from one point to the next | `ME-WALK` |
| fast start | `ME-RUN` · `ME-TURN` |
| next idea | `ME-SWIPE` |
| small detail, something low | `ME-DOWN` |
| peak, once in a film | `ME-JUMP` |
| waiting, listening | `ME-IDLE`: the character never freezes |

`ME-AUTO` in a card means: do exactly this. Codes printed beside it are wishes: each of them must appear, on the line it fits.

**3D objects** appear beside the character only when the words name something, on the empty side, never in front of the face. Simple solid objects are in the player (`obj`); strong real objects, jelly and Arabic 3D words come from the skill `haider-cinema-3d` and are cut in as their own shots.

## Getting better every time
Read `engine/errors_log.json` before the first shot. When the user says something in the movement is wrong:
1. Write it into `errors_log.json`: what was seen, the cause, the cure, the rule.
2. Turn it into a rule or a tighter limit in `check_motion.py`, and add a case to `test_checker.py` that breaks a good move in exactly that way.
3. Fix the cause. Then run all three: `check_motion.py all 1080x1920`, `check_motion.py all 1080x1350`, `test_checker.py`.
4. The user has an own package in Drive: `python3 pack.py <next number>` and save the zip beside the last one.

The check catches: a shoe that slides, turns on the spot, floats or sinks; an arm, hand or thumb inside the body, the face or the other arm; elbow, knee, wrist, neck and waist bent too far; sudden jumps; stretched skin or limbs; freezing; face, raised hand or object cut by the edge; an object on the face or inside the body; a floor line in the wrong place. It lowers mistakes, it does not replace looking.

## Say it straight
- Tested on two characters (the ready host and one own character), 25 moves, in 1080×1920 and 1080×1350. Other bodies need their own check.
- The mouth is set by keys in the plan. With a recording: time them from the voice, and look at it together with the sound. This was tried with written speech only, not with a real voice yet.
- An own character is a long job (hours) and depends on a good sheet: say so before starting. The ready host works at once.
- Time, measured on two CPU cores without a GPU: a low test of 8 seconds about a minute and a half; full size about .7 s a frame, so 30 seconds of film take a good 20 minutes. Tell the user before starting.
- 60 frames per second in the file; Instagram may show 30.
- Report only checks that really ran.

## Files
| File | What |
|---|---|
| `engine/setup.py` · `palette.py` | unpack, colours of the card for host and stage |
| `engine/moves_list.py` · `moves.py` | the library, every move is data · building, player, sheets, previews |
| `engine/film.py` | plan → check → test → film |
| `engine/check_motion.py` · `test_checker.py` · `errors_log.json` | the check · proof that it catches mistakes · what was learned |
| `engine/retarget.py` · `bvh.py` · `scan.py` · `mocap/` | recording → body, find parts of other recordings |
| `engine/look.py` · `montage.py` | close look at any second · short previews |
| `engine/pack.py` | an own character and the engine as one zip for the user's Drive |
| `engine/r/` | the 3D player (three.js) with its sources; after a change: `cd r && npm i three esbuild && npx esbuild player.js --bundle --format=iife --outfile=player.b.js` |
| `engine/build/` | how the host and an own character are made |
| `references/moves.md` | write or change a move |
| `references/own-character.md` | the user's own character: prompt for the sheet, building, faults |
| `engine/CREDITS.md` | recordings, hands and libraries used, and their terms |
