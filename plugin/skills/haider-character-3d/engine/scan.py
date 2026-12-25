import sys,numpy as np
from retarget import *
from sheet import sheet
cells=[]
for a in sys.argv[2:]:
    q=a.split(':');nm=q[0];fr=int(q[1]);to=int(q[2]);k=int(q[3]) if len(q)>3 else 10;yaw=float(q[4]) if len(q)>4 else 0
    m,P,R,P0=clip(nm,fr,to,face=fr);F=solve(P,R,P0);X=pack(F);n=F['n'];print(nm,m['n'],'->',n,'pel y',X[:,1].min().round(1),X[:,1].max().round(1),'travel',np.abs(X[:,[0,2]]).max(0).round())
    for i in np.linspace(0,n-1,k).astype(int): cells.append(dict(pose=X[i].tolist(),cam=[yaw,6,470,-200]))
sheet(cells,sys.argv[1])
