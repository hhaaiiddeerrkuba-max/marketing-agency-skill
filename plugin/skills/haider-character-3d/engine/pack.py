# Saves a character as one file that works by itself:  python3 pack.py 2            -> ../character v2.zip   (the next number after the last one)
#                                                      python3 pack.py 2 "my name"  -> ../my name v2.zip
# In it: the engine and characters/me. Out: everything that setup.py makes again. characters/me/NOTES.md, if it is there, becomes part of the README.
import os,sys,zipfile
ROOT=os.path.dirname(os.path.abspath(__file__));n=sys.argv[1];name=sys.argv[2] if len(sys.argv)>2 else 'character'
own=[c for c in sorted(os.listdir(ROOT+'/characters')) if c!='host' and os.path.exists(f'{ROOT}/characters/{c}/body.npz')]
if not own: sys.exit('no own character in characters/: the ready host comes with the skill and needs no package')
notes=''.join(open(f'{ROOT}/characters/{c}/NOTES.md',encoding='utf-8').read().strip()+'\n\n' for c in own if os.path.exists(f'{ROOT}/characters/{c}/NOTES.md'))
README=f'''# {name} v{n}

{notes}## Work order
A character with its engine, complete by itself. Made with the skill `haider-character-3d` (github.com/hhaaiiddeerrkuba-max/marketing-agency-skill). When that skill is installed, its SKILL.md holds the table of moves by meaning and how to write a new one.
1. `cd character && python3 setup.py card.txt`: unpacks, says what is missing, gives the stage the colours of the identity card (without a card: those in `characters/me/card.txt`). The character keeps its own clothes.
2. Read `errors_log.json`: mistakes that were solved, so that they do not come back.
3. Storyboard, one row per sentence: second, words, move, face, camera, object. The move acts out what the sentence means. Never the same move twice in a row. Wait for the yes.
4. `plan.json` (written like the head of `film.py`), then `python3 film.py plan.json check`. Only moves that say PASS are rendered. A new gesture is data: `moves_list.py`.
5. `python3 film.py plan.json test.mp4 --low`. Look at the frames, send it, wait for the yes.
6. `python3 film.py plan.json film.mp4`: full size, 60 frames a second. It goes on where it stopped.

## A mistake in the movement
Write it into `errors_log.json` (seen, cause, cure, rule), turn it into a rule or a tighter limit in `check_motion.py`, add a case to `test_checker.py`, fix the cause. Then `python3 check_motion.py all 1080x1920`, `python3 check_motion.py all 1080x1350`, `python3 test_checker.py`, `python3 pack.py <next number>`, and save the zip beside the last one.
'''
out=os.path.join(os.path.dirname(ROOT),f'{name} v{n}.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.writestr('character/README.md',README)
    for d,ds,fs in os.walk(ROOT):
        ds[:]=sorted(x for x in ds if x not in('__pycache__','node_modules','work','host') and not x.endswith('_frames'));r=os.path.relpath(d,ROOT)
        for f in sorted(fs):
            if f in('hands.json','body.json','README.md') or f.startswith('check_report') or f.lower().endswith(('.mp4','.wav','.log','.zip')): continue
            z.write(os.path.join(d,f),os.path.normpath(os.path.join('character',r,f)))
print(out,round(os.path.getsize(out)/1e6,1),'MB')
