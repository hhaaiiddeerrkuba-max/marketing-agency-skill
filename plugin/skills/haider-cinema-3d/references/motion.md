# Motion: what makes it smooth and expensive

## One take
The film is one shot: one set, one mass, one camera path. A new idea = the mass changes form and the set changes colour. Cuts are allowed only between two different worlds (gel set → desk with laptop), at most one or two in a film, on a hard beat, and hidden by a flash, a hit or something passing the lens.

## Weight
| Moment | Numbers |
|---|---|
| Falling | `z = h·(1-p²)`: slow at the top, fastest at impact. .45 to .55 s for 1.5 m |
| Impact | squash .35 to .45, deepest about .08 s after contact, stretch back, wobble 2.7 to 3.1 per second, gone in 1.2 s |
| Wind-up before a jump or a turn | 4 to 6 frames the other way, 5 to 10 % |
| Overshoot on arrival | 5 to 8 %, one time |
| Settle | the top, drops and bubbles stop later than the body |
| Rest | nothing is ever completely still: breathing .0035, camera drift 2 to 4 cm per second |

Volume stays constant in every squash (`film.jiggle` does it). An object that gets smaller when it squashes looks like a scaling bug.

## Camera
`f.shot=lambda t:(path(C,t,lambda p:p),path(A,t))`: `C` = positions, `A` = what it looks at, both smooth through every point.
- Distance about 2.6 to 3.1 m with a 50 mm lens for a 1.2 m subject; words need 3.0 to 3.2 and a straight view.
- Move during the flow (the strongest movement of camera and mass together), nearly stop while a word is read.
- Alternate: low and close → high and wide → side. Never the same move twice in a row.
- `f.shift=-.045` puts the subject above the middle and leaves the lower fifth free for the Instagram interface.
- `f.fstop` 5 to 6 for gel and words, 3 to 4 for real models close up.

## Rhythm
1. Voice first: transcribe it (`qc.py speech`) or time it by reading aloud. No voice: 110 to 118 beats per minute.
2. Write the beat table: second · word · form · colour · camera · sound.
3. Something new every 1.2 to 2 s. Something in the first .5 s (the ball already in the picture at frame 1).
4. Flows end exactly on the word. `Track(beats=[...])` fits the music's tempo to these moments, not the other way round.
5. One peak, about two thirds in: freeze to the real object + colour wave + drop in the music at the same frame. Before it .3 s of near silence.
6. End form = the message (a word or the product), held 1.2 s, wobble dying out.

## 60 frames
- The timeline is 60. Around hard impacts every frame is rendered, in motion every 2nd, at rest every 4th; RIFE draws the rest, captions and interface are drawn at 60. If a fast part smears, force it: `f.fast=[(a,b)]`.
- All movement has to be written as functions of time (seconds), never of frame numbers, so any frame rate gives the same film.
- Slow camera moves show stepping first: positions are never rounded (`post.paste` moves pictures by fractions of a pixel).
