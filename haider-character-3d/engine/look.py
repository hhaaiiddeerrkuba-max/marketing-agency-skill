# zoomed stills: python3 look.py out.png ME-THINK:84:yaw,pit,fh,ox,oy ...
import sys,io,numpy as np,moves
from PIL import Image,ImageDraw
cells=[a.split(':') for a in sys.argv[2:]];ids=list(dict.fromkeys(c[0] for c in cells));out=[]
sh=moves.build(ids)
import copy
allsh=[]
for c in cells:
    s=copy.copy(next(q for q in sh if q['name']==c[0]));s['c']=copy.deepcopy(s['c']);
    if len(c)>2 and c[2]:
        y,p,f,ox,oy=map(float,c[2].split(','));s['c']['cam']=dict(yaw=y,pit=p,fh=f,ox=ox,oy=oy,fov=24,punch=0)
    allsh.append(s)
W,H=520,650;P=moves.Player(W,H,allsh,512);im=Image.new('RGB',(W*min(4,len(cells)),H*((len(cells)+3)//4)))
for k,(c,(nm,at,n)) in enumerate(zip(cells,P.info)): im.paste(Image.open(io.BytesIO(P.frame(at+min(n-1,int(c[1]))))),((k%4)*W,(k//4)*H))
im.save(sys.argv[1]);P.close()
