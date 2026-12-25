# one preview that shows the main idea: the move changes with the sentence.  python3 montage.py out.webp ME-THINK:2.05-2.85 ...
import sys,io,os,numpy as np,moves
from PIL import Image
P_=[(a.split(':')[0],*map(float,a.split(':')[1].split('-'))) for a in sys.argv[2:]];ids=list(dict.fromkeys(q[0] for q in P_));p=moves.Player(640,800,moves.build(ids),384);at={nm:(a,n) for nm,a,n in p.info};fr=[]
for nm,a,b in P_:
    for t in np.arange(a,b-1e-6,1/20): fr.append(Image.open(io.BytesIO(p.frame(at[nm][0]+min(at[nm][1]-1,int(round(t*60)))))).convert('RGB').resize((320,400),Image.LANCZOS))
p.close();fr[0].save(sys.argv[1],save_all=True,append_images=fr[1:],duration=50,loop=0,quality=60,method=6);print(len(fr),'frames',os.path.getsize(sys.argv[1])//1024,'KB')
