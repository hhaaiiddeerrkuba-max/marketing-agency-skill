# Rooms and layers: fly through a wall that turned to jelly

The idea: layers look as if they turn into jelly, hollow out from the middle, we pass through the middle to the next one, like one complete 3D object; possibly inside the water; then everything is filmed from the side as if it stands on a surface. This file is how that was made for a 40 s film (December 2026). `rooms.jpg` shows 16 frames of it: look at it before you start, this is the level to reach. `examples/rooms_film.py` is a complete 12 s film with the same parts: copy it and change words, forms, times, and above all the rooms: sea, laptop and whale belonged to that script, the next one gets its own.

## When
A script with three or more ideas. Each idea gets its own **room**; the wall between two rooms is the change of idea. One subject only: stay with one set and `gel-morph.md`.

## The world
Camera flies along +y, z up, floors and water at z=0. A room is 5 to 6.5 m long, walls are 3 to 4.5 m wide and 5.5 to 6.5 m high, everything stands on **one table**, so the side view at the end is true and not a trick. Keep nothing outside the walls that must not be seen from the side.

| Part | Call | Notes |
|---|---|---|
| sea | `Sea(x,y)` + `bulge` `ring` `loop` | ocean spectrum, not noise: noise looks like plastic. 1 unit = 8 m, so it moves slowly and looks big |
| sky wall | `board(...)` + `picmat(pictures.sky())` + `sundisc` | a real sky photo cut around its sun; the water reflects it, that alone makes the sea look real |
| wall | `board(name,y,outer,holes,front,edge,back)` | real thickness and a gold edge: from the side it reads as a solid layer |
| opening | `Gate(name,y,z,colours,J,H,(wet,torn,wide))` + `gate.sock=[holeize(material,0,z) ...]` for every material that has to open | J = radius that turns to jelly, H = radius of the hole |
| repeated designs | `cardmesh(pictures.card())`, one mesh, many objects | the ones in the middle sink into the jelly, the others swing on the wave |
| screen, copies of light | `objects.laptop`, `lightpicture(pictures.lightcopy())` | |
| lines that light up | `revealmat(pictures.finger(),x,z)` | fingerprint = personal touch |
| under water | `Tank(y0,y1,sand,edge)` | bright far water, light shafts, moving lines on the sand, rising air |
| creature | `Act` + `assets/whale.npz` or `K.trimesh(K.model('bronze_ray_statue'))` + `a.warp=swim(...)` | jelly in the exact form of a scanned statue, then it swims |
| price, number | solid gold word (`S.from_text` → `S.mesh`, `mat('gold','#FFC53F',1,.12)`) that shoots out of the sea + `goldsky` + `ring` + `Spray` at the exit | without `goldsky` the letters are brown |
| light | `strips(...)` per room, `dim(...)` | each room has its own light and only burns while it can be seen |
| outside | `studio(sky)`, walnut table, three large lights | come up while the camera leaves |

## The opening, second by second
Hit on the wall = `t`. The numbers that worked:

| t | What |
|---|---|
| t − .35 | the ball of jelly winds up .15 s backward, then flies at the wall |
| t | contact: `wet` begins, a wave runs outward, drops fly toward the camera (`Spray.ring`) |
| t + .28 to .65 | the middle swells toward the viewer and tears (`torn`) |
| t − .05 to t + .3 | the lamps of the next room come on **before** the skin tears: the jelly glows and the hole shows a lit room, not a black one. Lamps of that room that stand on this side of the wall (`key`, `front` of `strips`) wait until the camera is through, or they paint stripes on the wall |
| t + .78 to 1.15 | hole wide open, edge = a thick wobbling ring (`wide`) |
| t + 1.05 to 1.4 | the camera goes through the middle, 2.5 to 4 m/s, both sides already lit |
| + .35 | it brakes in front of the next subject |

Slow at the hit, fast through the hole, slow again: that change of speed is the feeling of depth. H at least .6 when the camera passes, or the ring clips the lens.

## Leaving and looking from the side
Out through the glass of the tank (`Tank.set(outside=...)`), one turn of 2 s to a high side view (12 to 16 m away, lens 40, `fstop` .14 to .2: the set looks like a model on a table), hold 1 s, then the jelly itself leaps back through every ring to the first room. The way back needs big arcs and a trail of drops, or nobody sees it at that distance. Gold numbers on the table edge (١٢٣٤) help to read the order.

## Loop
Last form falls into the sea at −.7 s, its ring is also drawn at `t − DUR` in the first second (`ring(t0−DUR,...)`), `sea.loop=DUR` flows the waves back, camera and light keys of the end equal those of the start. First and last frame are then the same picture.

## Code rules
- Subclass `acts.Rooms`: one method per room, list of seconds in which it can be seen (this halves the time), `camera(t)`.
- Everything is a function of the second. Paths with `tr(...)`: passes every key and never overshoots.
- `python3 my_film.py still 1.2,2.9` → `preview` (15 fps, PCT=25) → voice + captions on the preview → **the user's yes** → `plates`.
- Give every Gate, Act and Sea a finer grid only for the final: `QN=160 GN=170 WN=380 ICO=6`.
- `FAST`: every impact, every tear, every pass through a hole. `REST`: only where the camera and the subject both nearly stand.

## Time (2 cores, no GPU, measured on this film)
| | |
|---|---|
| preview, 25 %, 15 fps, 40 s of film (601 frames) | 26 min |
| one final plate, 67 %, 4 samples | 6 to 16 s, usually 11 |
| 40 s film | 1150 plates = about 4 h, + 45 min smoothing, + 15 min finishing |

Tell the user these numbers before starting. What saved time: light tree off (25 to 45 % faster with this many lights, same picture), rooms hidden when not visible, 4 samples + denoiser instead of 6 (compared: same). What did not: two workers at once.

## Faults that happened here
| You saw | Cure |
|---|---|
| jelly black in a dark room | a little light of its own (`innerlight`, `Gate glow`) |
| patches on the sand like a giraffe | light lines = distance to the edge of the cells, not the cells |
| orange balls instead of air | `airmat`: only the rim shines |
| foam everywhere, sea looks dirty | foam only on the steepest crests |
| light copies flickered 15 times a second | at most three soft dips a second: hard flicker over half the picture is unpleasant and can hurt people with epilepsy |
| whale grey as soon as the camera left the water | glass of the tank nearly clear while the camera is close (`Tank`), bluer only from far away |
| gold letters brown and flat | `layers.goldsky` between camera and letters, neutral bands, letters lean back .30 → .13 rad |
| gold words unreadable on golden water | dark band behind captions, 50 %, soft edge |
| leaps invisible from the side | ball .6 m, arcs 1.5 m above the walls, slower, with a trail |
| a hidden room still cost time | list its seconds in `ROOMS` |
| background of the side view black | `studio()`: the camera sees a soft studio, reflections still see the sky |
