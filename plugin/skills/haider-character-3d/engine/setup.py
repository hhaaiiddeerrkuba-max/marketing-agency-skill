# Run once after copying the folder:  python3 setup.py [card.txt | primary=#...]
# Says what is missing, unpacks the body and the hands, finds the soles, paints the ready host in the card's colours.
import os,sys,json,base64,shutil,subprocess
from chrome import chrome
def missing():
    o=[]
    for m,p in(('numpy','numpy'),('scipy','scipy'),('cv2','opencv-python-headless'),('PIL','pillow'),('playwright','playwright')):
        try: __import__(m)
        except ImportError: o.append(p)
    if o: sys.exit('MISSING python packages: pip install --break-system-packages '+' '.join(o))
    print('chrome:',chrome() or 'not found, so the browser of playwright is used (playwright install chromium), or set CHROME=/path/to/chrome')
    print('ffmpeg:',shutil.which('ffmpeg') or 'MISSING: pictures work, films do not')
if __name__=='__main__': missing()
import numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__))+'/';e=lambda a,t:base64.b64encode(np.ascontiguousarray(a).astype(t).tobytes()).decode()
def body(d):
    b=np.load(d+'body.npz');w=b['w'].astype(float);w/=w.sum(1,keepdims=True);json.dump(dict(v=e(b['v']/64,'<f4'),n=e(b['n']/127,'<f4'),f=e(np.cumsum(b['f']),'<u4'),j=e(b['j'],'<f4'),w=e(w,'<f4'),p=e(b['p']/10,'<f4')),open(d+'body.json','w'))
def hands():
    b=np.load(ROOT+'hands.npz');B=json.load(open(ROOT+'hands_bones.json'));o={}
    for s in('right','left'): w=b[s+'_w'].astype(float).reshape(-1,4);w/=w.sum(1,keepdims=True);o[s]=dict(v=e(b[s+'_v']/2e5,'<f4'),n=e(b[s+'_n']/127,'<f4'),f=e(np.cumsum(b[s+'_f']),'<u4'),j=e(b[s+'_j'],'u1'),w=e(w,'<f4'),nail=e(b[s+'_nail']/500,'<f4'),**B[s])
    json.dump(o,open(ROOT+'hands.json','w'))
if __name__=='__main__':
    hands()
    import palette;own=[f'{ROOT}characters/{c}/card.txt' for c in sorted(os.listdir(ROOT+'characters')) if os.path.exists(f'{ROOT}characters/{c}/card.txt')];p=palette.read(sys.argv[1:] or own[:1]);print('colours:',p)   # no card given: the one that lies with the own character
    if os.path.exists(palette.H+'body.npz'): palette.paint(p)   # a package of one person may come without the host
    for c in sorted(os.listdir(ROOT+'characters')):
        d=ROOT+f'characters/{c}/'
        if os.path.exists(d+'body.npz'):
            body(d)
            if not os.path.exists(d+'sole.npz'): subprocess.run([sys.executable,ROOT+'sole.py'],env={**os.environ,'CHARACTER':c},check=True,stdout=subprocess.DEVNULL)
            if c!='host':   # an own character keeps its clothes; the stage behind it takes the colours of the card. "wear" in character.json: the colour of its jacket
                f=d+'character.json';j=json.load(open(f)) if os.path.exists(f) else dict(name=c);j['palette']=palette.stage(p,j.get('wear'),True);json.dump(j,open(f,'w'),indent=1)
            print('character ready:',c)
