# the real underside of both shoes, taken from the mesh: the points that can touch the floor
import os as _os
ROOT=_os.path.dirname(_os.path.abspath(__file__))+'/'
import json,base64,numpy as np
from sheet import CH
B=json.load(open(CH+'body.json'));f=lambda s,t:np.frombuffer(base64.b64decode(s),t);v=f(B['v'],'<f4').reshape(-1,3)*[1,-1,1];p=f(B['p'],'<f4');o={}
for S,k in(('R',-1),('L',1)):
    m=(p>1.5)&(v[:,0]*k>0)&(v[:,1]<-388.5)&(v[:,2]<28);q=v[m];q=q[np.argsort(q[:,1])];c=[q[0]]      # farthest points, spread over the sole
    d=np.linalg.norm(q-q[0],axis=1)
    for _ in range(27): i=d.argmax();c.append(q[i]);d=np.minimum(d,np.linalg.norm(q-q[i],axis=1))
    o[S]=np.array(c);print(S,o[S].min(0).round(1),o[S].max(0).round(1))
np.savez(CH+'sole.npz',**o)
