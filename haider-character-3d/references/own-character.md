# The user's own character

The ready host works at once. An own character is a job of several hours, once. Say so, and offer the host for the first videos in the meantime.

Only the user's own likeness, or a person who agreed to it. Never a celebrity, never a known character, never someone else's design.

## 1. The sheet
The user makes it in ChatGPT, Gemini or any image tool, from one clear photo. One prompt, one image, so it costs one generation:

```
Use the attached photo as the exact identity reference. Turn this person into a finished 3D animated-film character (sculpted 3D render, not flat drawing, not a photo). Make ONE image: a character sheet on a completely flat pure green background (#00FF00), no shadows on the background, no text, no grid.

ROW 1, full body, four views at exactly the same scale and height, feet on the same line: front, left side, back, right side. Straight legs, feet a little apart, arms straight and lifted about 40 degrees away from the body, open relaxed hands.
ROW 2, face from the front, seven times at exactly the same size and angle, neutral head position: 1 neutral with closed lips, 2 mouth open saying "ah", 3 wide "ee", 4 round "oh", 5 big smile, 6 eyes closed, 7 surprised.

Identical face, hair, clothes and proportions in every view. Simple clothes without text or logos. No green in clothes or hair. Even, soft light. Highest resolution.
```

Look at it before you build. Send it back for another try when: the four bodies differ in height, an arm touches the body, a side view is turned, clothes change between views, or a face is tilted. Another try is cheaper than repairing it in the model.

## 2. Measure
Copy `engine/build/measure.example.json` beside the sheet as `measure.json` and replace **every** number: it holds the measures of one finished character and fits nobody else.

| Part | What to measure |
|---|---|
| `views` | box of each full body `[x,y,width,height]`: the height goes exactly from the top of the hair to the sole. It is scaled to 392 units |
| `middle` | column of the body's middle in the front box, column of the ankle in the left box |
| `faces` | box of each face, all of the same size |
| `body.head_*` | per height: half width without ears, front and back edge from the side view. Leave the nose out: it is added as its own shape in `own.py` |
| `body.hood` · `torso` | collar or hood, and the upper body with its hem, same way |
| `joints` | shoulder, elbow, wrist, hip, knee, ankle from the front view; neck and chest from the side view |

A script that prints the outline per row helps: background = green clearly stronger than red and blue. Hair, hood, sleeves, trousers and shoes are shapes in `own.py body`; other clothes (skirt, robe, hijab, bag) need their own shape there. That is normal work, not an error.

## 3. Build
```bash
cd character
python3 build/own.py cut  measure.json     # optional: ESRGAN=RealESRGAN_x4plus.pth for a sharp enlargement (github.com/xinntao/Real-ESRGAN, releases)
python3 build/own.py body measure.json
python3 build/own.py face measure.json     # needs: pip install mediapipe, and FACE_MODEL=face_landmarker.task (storage.googleapis.com/mediapipe-models)
python3 setup.py card.txt
CHARACTER=me python3 look.py close.png ME-IDLE:60:0,4,130,0,-60 ME-IDLE:60:60,4,130,0,-60 ME-IDLE:60:180,4,130,0,-60 ME-WALK:60
CHARACTER=me python3 check_motion.py all 1080x1920
```
Head, neck, body and both legs are separate closed shapes. That is why nothing is pulled when the head turns or the legs cross.

## 4. Faults that happened, and their cure
| You see | Cause | Cure |
|---|---|---|
| a dark band around the throat when the head turns | the beard and its shadow in the front picture | `throat` in `own.py` paints one clean skin colour there, darker towards the jaw. It counts on a chin about 71 units below the hair: change the numbers for another head |
| green rim | background colour in the edge pixels | take the colour from inside the outline (`tex` does it), box of the view 1 px smaller |
| shoulder folds sharply when the arm goes up | joint too narrow | wider weights at the shoulder; the shoulder rises with the arm |
| hand goes through jacket or face | the clothes are thicker than the check knows | `sdf.npz` is written by `body`: build again after every change of shape |
| white points on closed eyes | triangles lie over each other | the 478 points in the same order for every expression; `face.js` evens the transparency |
| mouth jumps between sounds | faces not cut at the same size | same box size and position for all seven |
| profile looks flat | front picture stretched around the side | more of the side views on the head, or a three-quarter view in the sheet |
| skin colour of the hands differs | hands are their own model | `skin` in `character.json`: three numbers, linear |
| the wall behind swallows the clothes | the stage takes the colours of the card | `wear` in `character.json` (written by `body`, the colour of the jacket): `setup.py` keeps the wall different from it |

Show the user first: standing from four sides, then walking, then talking. Low quality is enough. **Wait for the yes.**

## 5. Keep it
`python3 pack.py 1` makes `character v1.zip`: the engine and `characters/me`, complete by itself, with a README. What must never change about the look goes into `characters/me/NOTES.md` first; it becomes the head of that README. The colours of the user's brand go into `characters/me/card.txt` (the COLORS lines of their card): `setup.py` takes them when it is given no other card. Put the zip into the user's own Drive folder «Marketing Agency Studio» and write its name into the identity card (`character_files:`). Every improvement gets the next number. It holds the user's face: never put it in a public place unless they ask for exactly that.
