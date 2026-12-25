# From a script to scenes

## Pick the picture for every line
Read the whole script, then for each line ask: **what object would a hand point at?** An object the viewer knows beats a clever symbol. Abstract lines get a word in gel or an icon. One object per idea, never two at once.

| The line is about | Form | Move |
|---|---|---|
| three or more ideas | rooms, one per idea | `layers.md`: walls turn to jelly and open |
| «anything you can imagine», ambition | whale of jelly swimming under water | `acts.swim`, `layers.Tank` |
| everybody makes the same | wall of 35 equal plates that flips as a wave | `layers.cardmesh` |
| your own touch, personal | fingerprint that lights up on the wall | `layers.revealmat(pictures.finger())` |
| copies, no soul | copies of light out of a laptop screen | `layers.lightpicture` |
| price, final number | solid gold number that shoots out of the sea | `objects.word`, `Spray`, `sea.ring` |
| quality, a treasure | real shell that turns, a pearl inside | `K.model('lambis_shell')` |
| write to me | chat bubble of jelly → paper plane into the sea | `from_picture`, `tr` path |
| idea, question | gel ball that falls and splashes → the word | `from_text`, `drop` |
| filming, content | vintage video camera (`vintage_video_camera`), phone | gel → freeze to real |
| announcing, reach, people | megaphone (`Megaphone_01`), `icon:bell`, `icon:chat` | front `x`, siren sound |
| money, price | coins from `lathe` in gold, `icon:bag` | drop, clang |
| work that does itself | laptop + mouse nobody holds | `shots.Tasks`, `shots.selfmouse` |
| making, building | object printed layer by layer | `shots.printing` |
| mess → order | flying papers that become one report | `shots.papers` |
| boss, position, name | engraved gold plate | `objects.plate`, `enter(...,'drop')` |
| result, version, number | chrome or gold word | `objects.word(...,metal('chrome'))` + `chromecard` |
| choose, vote, compare | three lit podiums | `shots.podiums` |
| speed | long stretch with `leanx`, camera whip | front `x`, whoosh |
| love, follow, save | `icon:heart`, `icon:plus`, `icon:star` | front `out`, pop |
| home, comfort, emptiness | a chair alone under light (`mid_century_lounge_chair`) | slow orbit |
| time | alarm clock model | hands turn, ticking |

Real models (Poly Haven, CC0, scanned): `curl -s 'https://api.polyhaven.com/assets?type=models'` lists all of them (about 400 with categories and tags). Search the list for the noun before building anything by hand. A product or logo of the user comes only from the user's own file (photo → `from_picture` silhouette, or a .glb).

## Beat table (always written before any render)
```
t     word            form                     colour   camera          sound
0.0   عندك            ball falls               night    low, close      whoosh → splash .52
1.6   فكرة            gel word                 night    straight, slow  morph, pop
3.2   نصوّرها         gel camera → real one    cyan     round the left  freeze, drop, shutter
5.35  ونوصّلها        gel → real megaphone     amber    round the right siren
7.45  يلا             gel word                 violet   push in         drop, bell
```

## Storyboard = real stills
`python3 my_film.py still 0.4,1.9,3.3,3.9,5.9,8.0` renders the key moments in the real look (6 to 12 s each). Put them in one sheet with the caption under each and show it. This is the approval gate: nothing is rendered in full before the user says yes to script and board. Changes are cheap here and expensive after.

## Mixing gel with other worlds
A film can hold two worlds: the gel set, and a small real set (desk, podiums, printer bed). Let the gel carry the viewer across: the gel becomes the laptop, freezes to the real laptop, the camera moves in, and the desk world begins on that object. On the way back the object melts.
