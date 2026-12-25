# Writing a move

A move is one line of data in `engine/moves_list.py`: a recorded body, and what the script adds on top.

```python
M('ME-NAME','18_08',520,[(2.8,.9)],560,          # recording, first frame (120 per second), [(seconds, speed)], frame in which the person faces the camera
  dict(base,bg=WARM,                              # everything the picture needs, see below
    cam=dict(yaw=[[0,8],[2.8,-6]],pit=2,fh=[[0,326],[2.8,300]],ox=-8,oy=[[0,-140],[2.8,-130]],fov=24,punch=0),
    fR=[[0,'relax'],[.3,'point']],fL=[[0,'relax']],blink=[.3,1.6],nod=[.5],
    up=[[0,{'smile':.35}],[.4,{'ee':.5}]],lo=mouth(TALK(2.6)),
    obj=[dict(type='cube',at=[122,-66,20],size=40,col=COOL,t0=.6)]),
  arms=dict(R=[(0,off(restR)),(.4,A((-60,-96,56),(-.05,1,.1),(.1,0,1),[-.5,-.85,-.2]))]),
  body=[(0,[0,0,0,0,0]),(.4,[3,-5,2,-1,-2])],head=[(0,[0,0,0]),(.4,[2,13,2])])
```
`[[second,value],...]` is a value that changes, eased between its keys. A single number stays.

**Units.** The character is 392 high. y goes up, 0 is the top of the head, −392 the floor. x is to the character's left, z to the front. Shoulders (±44, −103), elbows (±79, −153), wrists (±106, −194), hips −222, chest about 38 in front of the middle.

| Field | Holds |
|---|---|
| `bg` | stage colour: `INK COOL WARM FRESH STOP` from the card, or a hex colour that differs clearly from the jacket |
| `cam` | `yaw` degrees around, `pit` up, `fh` height of the picture in units (300 = waist up, 460 = whole body), `ox oy` what it looks at, `fov`, `shake=[seconds of hits]`. The camera steps back by itself when the video is narrow; `tight=True` stays closer, `free=True` switches that off |
| `light` | direction, `[-.42,.82,.6]` from the character's right |
| `fR fL` | finger poses: `relax open palm fist semi point pinch two three chin brow thumb` |
| `up` · `lo` | eyes and brows · mouth: weights of `ah ee oh smile shut wow`. Nothing = neutral |
| `eye eyeW` | a point to look at, in body units, and how much (0 to 1). Without it: the viewer |
| `look` | how much the head turns to the viewer, .75 is natural |
| `blink nod` | seconds |
| `lines` | speed lines: `dict(mode=0,a=[[.3,0],[.4,1],[.9,0]])`, mode 0 from the middle, 1 vertical |
| `obj` | `cube ball ring`; `at` in body units or `'palmL' 'palmR'`; `size`, `col`, `t0`, `t1` |
| `arms` | per side a list of (second, `A(wrist, finger direction, palm direction, elbow hint, weight, shoulder, on='hd')`). `on='hd'` keeps the hand on the head. `off(...)` gives the arm back to the recording |
| `body` · `head` | small accents: bend, turn, tilt, up, side · down, turn, tilt (degrees, units) |
| `air` | `True` only when both feet really leave the floor |

## What makes it look alive
- A gesture starts .1 to .2 s before its word and hits on it. Then a small drop (8 to 10 units) as the beat.
- The body goes with the hand: 3 to 5 degrees, not more. The head arrives before the body in a turn.
- Two hands never do the same thing in the same second: shift one by .03 to .07 s.
- Something always moves: breath, blink, weight. The check fails a shot that freezes.
- Strong and fast only in the hook, the peak and between two ideas. In between it is calm.

## The mouth with a real voice
Time the words from the recording, then set keys: open vowels (ا، ع، ح) `ah`, wide ones (ي، س، ش) `ee`, round ones (و، ض) `oh`, closed lips (م، ب، ف) `shut`, pauses the resting smile. About eight keys per second, weight .5 to .9 by loudness, 30 to 50 ms before the sound. Look at the test together with the sound before the full render.

## Another recording
`mocap/idx.txt` lists about 2500 recordings with a description. One file:
`curl -O https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/<subject, three digits>/<name>.bvh` into `engine/mocap/`.
`python3 scan.py out.png 18_08:400:900:12` shows frames 400 to 900 as twelve pictures.
**Read the description and look at the sheet before you use it.** Two recordings that fitted every number as «talking» were a chicken dance.

Then: `python3 check_motion.py ME-NAME 1080x1920`, `python3 look.py out.png ME-NAME:60 ME-NAME:60:40,0,170,0,-60` for a close look, and only then into a plan.
