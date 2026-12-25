# proves that the checker still catches mistakes: takes a good move, breaks it on purpose in one way, and expects that rule to fire.
import sys,copy,json,base64,numpy as np,moves,check_motion as K
from retarget import *
OF={};i=0
for k in KEYS: n=4 if k in('pel','sp','ch','hd','ftR','ftL') else 1 if k[:3]=='toe' else 3;OF[k]=(i,i+n);i+=n
g=moves.build(['ME-IDLE','ME-COUNT']);X0={s['name']:np.frombuffer(base64.b64decode(s['X']),'<f4').reshape(s['n'],-1).copy() for s in g};S0={s['name']:s for s in g};T=[]
def case(rule,base,f,cam=None,obj=None,post=None):
    X=X0[base].copy();f(X);s=copy.deepcopy(S0[base]);s['X']=base64.b64encode(X.astype('<f4').tobytes()).decode();s['name']=f'{len(T)}-{rule}'
    if cam:s['c']['cam'].update(cam)
    if obj:s['c']['obj']=[dict(dict(type='cube',size=40,col='#F2B233',t0=0.),**obj)]
    T.append((rule,s,post))
def st(X,k,v): a,b=OF[k];X[:,a:b]=v
def ad(X,k,v,sl=slice(None)): a,b=OF[k];X[sl,a:b]+=v
def turn(X,k,ax,deg):
    a,b=OF[k];n=len(X);d=np.radians(np.broadcast_to(deg,(n,)))/2;q=np.concatenate([np.array(ax,float)[None]*np.sin(d)[:,None],np.cos(d)[:,None]],1);p=X[:,a:b];x1,y1,z1,w1=q.T;x2,y2,z2,w2=p.T;X[:,a:b]=np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],1)
n=len(X0['ME-IDLE']);t=np.arange(n)/60
case('slide','ME-IDLE',lambda X:ad(X,'pel_p',np.stack([40*t,0*t,0*t],1)))
case('swivel','ME-IDLE',lambda X:turn(X,'ftR',(0,1,0),np.clip((t-1)*220,0,70)))
case('below','ME-IDLE',lambda X:ad(X,'pel_p',[0,-6,0]))
case('air','ME-IDLE',lambda X:ad(X,'pel_p',[0,9,0]))
case('arm_in','ME-IDLE',lambda X:(st(X,'upR',[20,-55,2]),st(X,'foR',[30,-38,2])))
case('hand_in','ME-IDLE',lambda X:(st(X,'upR',[-24,-50,22]),st(X,'foR',[40,-14,16]),st(X,'FR',[.95,-.1,-.3]),st(X,'PR',[-.3,0,-.95]),st(X,'SR',[.09,.99,0])))
case('cross','ME-IDLE',lambda X:(st(X,'upR',[-12,-36,46]),st(X,'foR',[40,4,28]),st(X,'FR',[.85,.1,.5]),st(X,'upL',[12,-36,46]),st(X,'foL',[-40,4,28]),st(X,'FL',[-.85,.1,.5])))
case('elbow','ME-IDLE',lambda X:(st(X,'upR',[-50,-30,10]),st(X,'foR',[46,28,-4])))
case('knee','ME-IDLE',lambda X:(st(X,'thR',[-6,-66,-48]),st(X,'snR',[-6,-54,46])))
case('wrist','ME-IDLE',lambda X:(st(X,'upR',[-50,-30,20]),st(X,'foR',[-10,10,46]),st(X,'FR',[-1,0,0]),st(X,'PR',[0,-1,0]),st(X,'SR',[0,0,1])))
case('waist','ME-IDLE',lambda X:[turn(X,k,(0,1,0),80) for k in('ch','hd')])
case('pop','ME-IDLE',lambda X:ad(X,'pel_p',[0,0,18],slice(90,91)))
case('spin','ME-IDLE',lambda X:turn(X,'ch',(0,1,0),np.where(np.arange(n)==90,30,0)))
case('stretch','ME-IDLE',lambda X:st(X,'sway',[70,0,0]))
case('face','ME-IDLE',lambda X:None,dict(oy=-300,free=True))
case('hands','ME-COUNT',lambda X:None,dict(fh=170,ox=60,free=True))
case('obj','ME-IDLE',lambda X:None,dict(free=True),dict(at=[190,-60,20]))
case('obj_face','ME-IDLE',lambda X:None,None,dict(at=[10,-30,80]))
case('obj_in','ME-IDLE',lambda X:None,None,dict(at=[20,-150,10]))
def shift(Pr):
    for q in Pr:q['hy']+=.2
case('bg','ME-IDLE',lambda X:None,post=shift)
p=moves.Player(540,675,[s for _,s,_ in T],64);ok=0
for (r,s,post),(nm,at,n_) in zip(T,p.info):
    Pr=p.probe(range(at,at+n_))
    if post:post(Pr)
    o,_=K.check(s,Pr,540,675);hit=[e['rule'] for e in o];good=r in hit;ok+=good;print('caught ' if good else 'MISSED ',r,'| rules that fired:',sorted(set(hit)))
p.close();print(f'RESULT: {ok} of {len(T)} deliberate mistakes caught');sys.exit(ok!=len(T))
