# Gel: one mass that becomes anything

## The idea
Every form (a mesh, an Arabic word, an icon, a logo, a ball) is turned into a **distance field** on one grid. Fields can be mixed, so the material flows from one form to the next with no cut, no cross-fade, no matching of points. A new skin is cut from the field on every frame.

Three things make it read as jelly and not as a computer morph:
1. **Volume never changes** while it travels (`sdf.level` picks the surface that holds the same amount of material).
2. **A front travels through the form**: one part has already changed, another has not yet.
3. **The top answers later than the base** after every hit (`film.jiggle`, lag .10 to .13 s).

## Grid
`G=S.Grid((-.64,-.46,-.02),(.64,.46,1.24),170)` = the room the gel may use, in metres, and cells on the longest side.
- 128 for tests, 170 for finals, 200 if letters are small. Time per frame .3 / .6 / 1 s (render time is far more).
- Every form must fit inside with a margin of about 4 cells, or it is cut flat at the edge.

## Forms
| Form | Call | Note |
|---|---|---|
| Arabic word | `S.from_text(G,'فكرة',FONT,height=.66,width=1.02,center=(0,0,.62),depth=.15,puff=1,grow=.016)` | joined letters, RTL handled. 2 to 5 letters read best. `grow` thickens thin strokes. Short words: larger `height` |
| Icon | `S.from_picture(G,'icon:heart',height=.8,center=(0,0,.6),depth=.16)` | heart play star bolt check chat pin bell arrow cursor plus bars question bag crown |
| Logo or drawing | `S.from_picture(G,'logo.png',...)` | dark shape on light, or transparent PNG. Only the user's own logo file |
| Real model | `f.add('cam',mesh=K.model('vintage_video_camera',size=.92,...))` | the field is built once (about 40 s at 128, cached) |
| Any built object | `f.add('phone',mesh=O.phone(...))` | same path |
| Moving form | `f.add('ball',fn=lambda G,t:S.sphere(G,(0,0,.3),.29))` | for bouncing, stretching, two balls joining |

## Film
```python
f.go(1.62,'word',.78,'out',wave=.02)   # complete at 1.62 s after a .78 s flow
f.hit(1.60,'squash',-.16,3.0,4.6,.12)  # amount, wobbles per second, damping, lag
f.drop(.54,(x,y,z),(vx,vy,vz),r,t1=1.1)  # a drop that leaves and is swallowed again at t1
f.bubbles(16); f.beads=11              # air inside the jelly, drops around it
f.freeze('cam',3.10,3.62,melt=(4.42,4.86))
```
- **Length of a flow:** .65 to .95 s. Under .5 s nobody sees it, over 1.2 s it drags. Then hold the form for at least .9 s (a word: 1.1 s).
- **Fronts:** `out` for words · `up` for standing objects · `x` for long objects · `in` for an ending · `down` after an impact from above. Do not repeat the same front twice in a row.
- **Completion lands on the word or the beat**, not the start of the flow.
- **Hits:** arrival of a word `squash -.16`, landing of a ball `squash .42` + `ripple .02`, long object `leanx .10`, ending `twist .16`. Three wobbles are enough.

## Freeze: gel becomes the real thing
The gel first takes the exact form of a real model. Then a glowing front climbs: gel above it, the real textured object below it. Backwards = it melts. This is the strongest moment of the style; use it on the one or two objects that matter, 1.1 to 1.6 s fully real in between. The model stands in the scene from the start (`f.setup`), with `e['p0']=tuple(e.location)` so it turns with the gel.

## If it goes wrong
| You see | Reason and cure |
|---|---|
| Letters thin, dark edges | `grow` .012 to .024, IOR 1.20 while the word is shown, `depth` .13 to .17 |
| Word unreadable | fewer letters, `puff=.6`, camera straight on (x within .35), hold longer |
| Form pops at the end of a flow | the volumes of the two forms are very different: scale one, or put a ball between |
| Holes in thin parts (wires, handles) | `thick=.010` to `.016` on `add` |
| Surface looks stepped | grid 170 to 200, `smooth=1.1` to `1.5` |
| Black gel | normals inside out: `sdf.mesh` already repairs this; check that you did not flip faces yourself |
| Drops look like balls | smaller radius (.02 to .045), faster start, swallow them within .7 s |
