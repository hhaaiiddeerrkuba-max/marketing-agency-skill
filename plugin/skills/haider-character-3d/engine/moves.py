# The move library. Every move is plain data: a recorded body, plus what the script adds on top (hands, fingers, face, eyes, camera, objects).
import os as _os
ROOT=_os.path.dirname(_os.path.abspath(__file__))+'/'
# Nothing here is drawn by hand, and nothing is rendered before check_motion.py says PASS.
import sys,os,json,base64,math,time,numpy as np
from retarget import *
from sheet import data,CH
from chrome import chrome
_p={**dict(ink='#0F1230',secondary='#19B8F0',accent='#FFB020',highlight='#2BC495',surface='#FFFFFF',stop='#E0393E'),**(json.load(open(CH+'character.json')).get('palette',{}) if os.path.exists(CH+'character.json') else {})}
INK,COOL,WARM,FRESH,PAPER,STOP=[_p[k] for k in('ink','secondary','accent','highlight','surface','stop')]   # the stage: colours of the identity card (palette.py)
nzv=lambda *a:(np.array(a,float)/np.linalg.norm(a)).tolist()
def A(p,F,P,e=None,w=1.,sh=None,on=None):   # one hand position: wrist, finger direction, palm direction, elbow hint, how much it takes over
    o=dict(p=list(map(float,p)),F=nzv(*F),P=nzv(*P),w=w)
    if e is not None:o['e']=list(map(float,e))
    if sh is not None:o['sh']=list(map(float,sh))
    if on:o['on']=on   # 'hd': the hand is placed on the head and follows it
    return o
off=lambda a:dict(a,w=0.)
MOVES={}
def M(id,clip_,start,segs,face,c,arms=None,body=None,head=None,air=False,calm=None):
    MOVES[id]=dict(clip=clip_,start=start,segs=segs,face=face,c=c,arms=arms,body=body,head=head,air=air,calm=(.7 if arms else 0.) if calm is None else calm)
TALK=lambda T,a=.12,s=0:[[round(a+i*.115+.02*math.sin(i*2.1+s),3),q] for i,q in enumerate((['ah','ee','rest','oh','ah','rest','ee','ah','oh','rest','ah','ee','shut','oh','ah','ee','rest']*6)[s:int((T-a)/.115)+s])]
def mouth(seq,amp=.8,base=None):
    base=base or {'smile':.25};o=[[0,dict(base)]]
    for t,q in seq: o.append([t,dict(base) if q=='rest' else {**{k:v*.3 for k,v in base.items()},q:amp*(.75 if q in('ee','shut') else 1)}])
    return o
exec(open(ROOT+'moves_list.py').read())
def build(ids):
    o=[]
    for id in ids:
        q=MOVES[id];ti=remap(q['start'],q['segs']);m,P,R,P0=clip(q['clip'],0,0,face=q['face'],ti=ti);F=solve(P,R,P0,arms=q['arms'],body=q['body'],head=q['head'],calm=q['calm'],air=q['air']);X=pack(F).astype('<f4')
        o.append(dict(name=id,n=int(F['n']),X=base64.b64encode(X.tobytes()).decode(),c=q['c'],air=bool(q['air']),drive={S:[[t,a['w']] for t,a in q['arms'][S]] for S in q['arms']} if q['arms'] else {}))
    return o
class Player:
    def __init__(s,W,H,shots,face=384):
        from playwright.sync_api import sync_playwright
        s.pw=sync_playwright().start();s.b=s.pw.chromium.launch(executable_path=chrome(),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        s.pg=s.b.new_page(viewport={'width':W,'height':H});s.pg.on('console',lambda m:print('C',m.text[:1500]) if 'stall' not in m.text else 0);s.pg.on('pageerror',lambda e:print('E',str(e)[:1200]))
        s.pg.set_content('<body style="margin:0"></body>');s.pg.add_script_tag(path=ROOT+'r/player.b.js');d=data();d['shots']=[{k:v for k,v in q.items()} for q in shots];s.n=s.pg.evaluate('([d,o])=>setup(d,o)',[d,dict(w=W,h=H,face=face)]);s.info=s.pg.evaluate('()=>info()')
    def frame(s,i): return base64.b64decode(s.pg.evaluate('n=>frame(n)',int(i)).split(',')[1])
    def probe(s,idx): return s.pg.evaluate('a=>a.map(i=>probe(i))',[int(i) for i in idx])
    def close(s): s.b.close();s.pw.stop()
if __name__=='__main__':
    import io
    from PIL import Image,ImageDraw
    cmd=sys.argv[1];ids=list(MOVES) if len(sys.argv)<3 or sys.argv[2]=='all' else sys.argv[2].split(',')
    if cmd=='sheet':   # contact sheet: one row per move
        k=int(sys.argv[4]) if len(sys.argv)>4 else 10;W,H=(180,225) if len(sys.argv)<6 else tuple(map(int,sys.argv[5].split('x')));sh=build(ids);p=Player(W*2,H*2,sh,256);im=Image.new('RGB',(W*k,(H+14)*len(ids)),'#111')
        for r,(nm,at_,n) in enumerate(p.info):
            for c,i in enumerate(np.linspace(0,n-1,k).astype(int)): im.paste(Image.open(io.BytesIO(p.frame(at_+i))).resize((W,H),Image.LANCZOS),(c*W,r*(H+14)+14));ImageDraw.Draw(im).text((c*W+3,r*(H+14)+1),f'{nm} {i/60:.2f}s',fill='#fff')
        im.save(sys.argv[3]);p.close()
    if cmd=='preview':   # small looping pictures for the identity card
        out=sys.argv[3];os.makedirs(out,exist_ok=True);fps=int(sys.argv[4]) if len(sys.argv)>4 else 20;Q=int(sys.argv[5]) if len(sys.argv)>5 else 62;sh=build(ids);p=Player(640,800,sh,384);t=time.time()
        for nm,at_,n in p.info:
            fr=[Image.open(io.BytesIO(p.frame(at_+int(i)))).convert('RGB').resize((320,400),Image.LANCZOS) for i in np.arange(0,n-.5,60/fps)];fr[0].save(f'{out}/{nm}.webp',save_all=True,append_images=fr[1:],duration=int(round(1000/fps)),loop=0,quality=Q,method=6);print(nm,len(fr),'frames',os.path.getsize(f'{out}/{nm}.webp')//1024,'KB',round(time.time()-t),'s',flush=True)
        p.close()
