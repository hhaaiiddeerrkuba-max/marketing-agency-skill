# Letters engine: «مجسم من حروف»

3D objects whose whole surface is written with one word. The identity page previews with `letters3d.js`; `render.js` turns the same config into the finished mp4, so the film looks like the preview.

## Make the video from a card

1. The card's `config.json: {...}` line goes into `config.json`. No word yet (the card says it was left empty)? Ask for it first: it is the whole idea of this film.
2. Fonts are read from this skill's `assets/fonts/`: the title font named in `font`, and IBM Plex Mono for `panel: "code"`. For Tajawal the files `TajawalIraqi-*.ttf` are used by themselves, because the usual Tajawal has no گ چ ژ. A font of the user goes into a folder of its own: `--fonts DIR` (put both fonts there). Never swap a font silently. The script stops when a font is missing, or when the title font lacks a letter of the word or a caption, and names it.
3. Look first: `node render.js config.json still.jpg --still 5`. Show the user two or three stills.
4. After the user's yes: `node render.js config.json out.mp4`. About 0.4 to 0.6 s a frame at 1080x1920 on two CPU cores, so a 13 s loop at 60 fps takes 6 to 8 minutes. Run it in the background.
5. Look at frames of the finished file, then deliver.

Needs Node with Playwright, Chrome and ffmpeg. Options: `--size 1080x1350`, `--fps 60`, `--loops 2` (repeat the seamless loop), `--audio mix.wav`, `--silent`, `--fonts DIR`.

## config.json

| key | value |
|---|---|
| `word` | what everything is written with. Latin goes letter by letter, an Arabic word stays joined |
| `scenes` | `[{"s":"rose"},{"s":"bouquet"},{"s":"heart","c":"caption"},{"s":"word","w":"قهوتك"},{"s":"logo","img":"logo.png"}]`, one to five |
| `s` | rose, bouquet, heart, star, crescent, cup, gift, planet, phone, towers, word, logo |
| `palette` or `theme` | `{"p","s","a","ink","sf"}` from the identity card, or red, pink, white, gold, sky |
| `panel` | `code`, `text` (each scene's `c`), or `none` |
| `ring` `rays` `flakes` `sparks` | true or false |
| `speed` `bpm` `size` `fps` | 1, 126, `[1080,1920]`, 60 |

rose followed by bouquet is one move: the camera pulls back and the bouquet grows around the same rose. The last object flies back into the first, so the file loops without a visible cut.

## A new object

Add it to `SHAPES` in `letters3d.js`: `name: {ar, dur, cam: t => ({el, dist, ty, rot}), make(G) {...}}`. Use `patch(G, (u,v) => [x,y,z], {role, tip, ao})` for a surface (u runs along the text, v across the rows) or `inflate(G, canvasWithWhiteSilhouette, {w, d, r})` for a flat outline. Objects are about 2.8 wide around 0,0,0. Give it a few lines in `CODE` for the code panel.

## Sound

Without `--audio` the script makes its own original sound for the loop: soft kick on the beat, low chords, a swirl while the letters fly, a bell for every object that lands and every rose that opens. It is written next to the video as a wav. For a voice-over or another mix: `--audio mix.wav`. For a silent file: `--silent`.

The engine moves the bpm a little so that a loop holds whole bars. `Letters3D(...).scenes` gives the times: `t0` is when an object starts, `t0 + dur` when its letters take off (1.25 s in the air).
