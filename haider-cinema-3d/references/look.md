# Look: why it is vivid and not pastel

The user's words after the first reel: strong, but the colours and the 3D must be better, real, never pastel. These are the settings that fixed it. Change them only for a reason.

## 1. The view transform decides everything
| View | Result on a violet set with orange gel |
|---|---|
| AgX (Blender default) | fades bright saturated colour toward grey-white: this was the pastel look |
| Filmic | the same problem, a little less |
| **Khronos PBR Neutral** (`kit.VIEW`, default here) | brand colour stays brand colour; made for product pictures |
| ACES 2.0 | second choice, more contrast, hues shift a little |

Never switch to AgX for this style. Use it only when the user asks for a soft film look.

## 2. The set (`kit.stage`)
One call builds it: gradient wall, polished floor (roughness .20), two neon rings behind, and light nobody sees:
- **Hidden light box behind the gel**, seen only by rays that pass through it. Glass and gel are lit from behind (the rule of glassware photography); without this box gel turns black on a dark set.
- **Two side strips** in the look's two light colours: they draw the bright edges that show the form.
- **Top softbox and front softbox**, not visible to the camera: the wet highlight on top, and enough light on real models.
- **Key light 120 W** (dark sets) or 100 W (bright sets) at scale 1; energy grows with scale squared. Real models get 1.8 times that by themselves.
- A coloured pool of light under the gel, so it sits in the set. It goes out while a real object is shown; for a shot with real objects only use `stage(...,pool=False)`, or it tints them from inside.

`stage(look, c, s)`: `c` = middle of the subject, `s` = scale. A subject 1.2 m tall uses `s=1`. Something of .1 m uses `s=.09`.

## 3. Looks
`night` violet-black with pink, orange gel · `violet` strong violet with orange gel · `cyan` blue-cyan with violet, pink, orange gel · `amber` orange with cyan, violet gel · `day` near-white with saturated gel · `sunset` magenta to orange with blue gel.

Rule for a new look: **the gel takes the colours opposite to the backdrop.** Same hue in both and the subject disappears.

**From any identity card:** `names=K.from_card('#6A3DFF','#19D3FF','#FFB020')` adds `id_a` (primary backdrop), `id_b` (secondary), `id_c` (accent), `id_night`, `id_day`. Backdrop, neon and gel stay inside the brand colours; tested with green-yellow-red, gold-brown-ivory and violet-cyan-amber. Use these for every project whose colours are not violet, cyan, amber. A quiet identity (ivory, gold, wood) uses `id_day` or `id_night` for the whole film and one `pour` at the peak.

**Colour as story:** `f.mood=[(0,'night'),(2.62,'cyan',1.),(4.78,'amber',1.)]`: at 2.62 s the new colour runs over the floor from under the subject, then opens as a circle on the wall behind it, one second in all (`kit.pour`). Start it .55 to .65 s before the new form is complete, so the circle opens at the moment of the hit. Give each idea of the script its own colour. Never cross-fade two sets: the middle is grey. Under .8 s the wall changes in four frames and looks like a cut.

## 4. Materials
| Material | How | Note |
|---|---|---|
| Gel | `kit.gel(cols,z0,z1)` rough .035, transmission .96, coat 1, IOR 1.34 | words: IOR 1.20 (`f.ior`), or the edges go dark |
| Real models | `kit.model('vintage_video_camera')` from Poly Haven, CC0, scanned textures | the strongest answer to "it must look real". Clocks, bulbs, lanterns get see-through glass by themselves (list `kit.CLEAR`); force it with `glass=True`, keep dark lenses with `glass=False` |
| Chrome, gold, titanium | `objects.metal('chrome')` + `objects.chromecard()` | metal shows only what is around it: without the card flat chrome looks grey |
| Neon | `kit.neonmat` | the tube is dimmed for the camera only, so it keeps its colour |
| Screens | `objects.screenmat(picture, seq=(first,count))` | emission 1.1 to 1.2 |

## 5. Finish (`post.py`)
Glow comes only from what is brighter than its surroundings. A glow that starts from absolute brightness bleaches a whole orange or cyan wall: that mistake was made and fixed. Saturation 1.06 at most, vignette .16, grain 4. If a graded frame looks paler than its plate, the grade is wrong, not the plate: compare the two side by side.

Caption colour is chosen from what is behind it (white on dark sets, ink on bright ones) and the accent word is darkened or lightened until it reads (contrast 3.4).

## 6. When a still looks weak
| You see | Do |
|---|---|
| Gel black or muddy | light box missing or same hue as wall; raise `cs`, change gel colours |
| Dial or bulb behind glass is black | `glass=True` on `kit.model` |
| Gel disappears in the set | use the opposite hue, or `mood` earlier |
| Real model too dark | `f.reallight` 1.8 to 2.4: front and key light rise only while a real object is shown |
| Set looks empty | `f.beads=11`: drops hanging in the air, pushed outward by every hit; none in front of the words |
| Everything flat | more side strip (9 to 14), darker wall edges, camera lower |
| Looks like a render, not a photo | real model instead of a primitive, aperture `f.fstop` 3 to 4.5, a slow camera |
| Noise in the shadows | `SPP` 5 to 8 for that shot only |
