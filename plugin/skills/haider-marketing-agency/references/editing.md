# Editing talking footage, gestures, one-shape morph and short ads

Numbers here are starting values; the user's words win. Used by 1, 2, 4, 5, 8, 10, 28, 29.

## 1. Cut plan (EDL) before any design
1. Remove dead footage before the first word and after the last. Start on the first word or on the cold open.
2. A phrase restarted within ~2 s keeps the last complete take. Fillers go only when the meaning stays the same.
3. Gaps over 0.30 s become 0.12-0.18 s. Keep a dramatic pause the meaning needs.
4. Never cut a sentence that carries meaning without asking.
5. Cut on word boundaries: 60-80 ms padding, 10-20 ms audio crossfade.
6. Hide each jump cut: 1.00 → 1.12 → 1.00 → 1.18 centred on the face, or a graphic. No treatment more than 3 times in a row. A visual change every 3-5 s.
7. Write `edl.json`; captions, graphics and effects use output time mapped through it. Give the user a table: kept / removed / why.

## 2. First 1.5 seconds
Frame 1 already moves and the person already talks: no logo intro. Write 5 candidates (3-6 words on screen + the shot that opens), score on curiosity, clarity, truth, motion. Strong default: 1-2 s from the payoff moment, then back to the start. A small proof by second 3-5 and a loop the ending closes. Change the hook format between videos.

## 3. Face-safe
Tripod: one generous head box checked on ~16 frames. Moving head: tracked keyframes every 0.3-0.5 s, checked on a gridded sheet. No text or card touches the box enlarged by 10%. Register every overlay box, save the overlaps, deliver at 0. Text zones at 1080x1920: clear of the top 250, the bottom 340-420, 65 at the sides. No room → shrink the footage into a card.

## 4. Silent gestures
Events need 3+ stable frames; debounce 0.4 s; show a time table to correct. Default map: point = key fact, open palm = question, peace = two options, thumbs up = verdict, fist = impact, swipe = next scene, pinch = zoom, N fingers = item N, hands apart = before/after. One idea per gesture, 2-4 words, sound on the hit. Filming brief: vertical, tripod, eye level, plain wall, hands in frame, 1 s between gestures, each one twice.

## 5. One shape that never cuts (UI morph loop)
8-12 states, one per phrase: button, loader, check, player, slider, toggle, tab lens, chart, search box, toast, back to the button. Words come from the user. A pointer causes every change with a real click or drag. Everything is a function of time (closed-form springs); content swaps with a short blur; last frame = first frame. No glow or particles on the interface.

## 6. Short ad, 8-20 s
Order: brief → assets table (never crop a logo from a screenshot) → ending → storyboard of 5-10 shots → stills → render → sound. Each shot turns into the next; the key thing stays dead centre; fast first, then slow for longer; each word rises a little out of blur. Only brands the user owns or may use.

## 7. Style families, so videos do not look alike
Dark glass cards · light app dashboard · paper collage · navy showreel with a radar · warm studio glow · lab notebook with stickers · board journey · clay objects. Use a different one from the last video unless the user asks for the same.

## 8. Known traps
Arabic glued to Latin renders reversed: write the Latin word alone. Right-to-left charts need the x axis flipped. Counters that run through random digits look like invented numbers. Hue drift must not pass through green by accident. A progress bar must not sit on the captions.
