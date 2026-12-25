import os as _os
ROOT=_os.path.dirname(_os.path.abspath(__file__))+'/'
from sheet import CH
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from bvh import load
V=lambda *a:np.array(a,float)
J=dict(pel=V(0,-205,4),sp=V(0,-178,3),ch=V(0,-138,2),hd=V(0,-70,-3),shR=V(-44,-103,-1),shL=V(44,-103,-1),elR=V(-79,-153,1),elL=V(79,-153,1),wrR=V(-106,-194,3),wrL=V(106,-194,3),hipR=V(-23,-222,4),hipL=V(23,-222,4),knR=V(-31,-304,1),knL=V(31,-304,1),anR=V(-38,-374,-6),anL=V(38,-374,-6));GY=-391.5
if _os.path.exists(CH+'joints.json'): import json as _json;J.update({k:V(*v) for k,v in _json.load(open(CH+'joints.json')).items()})   # another body: its own joints, same names, same units
LEG=153.4*(np.linalg.norm(J['knL']-J['hipL'])+np.linalg.norm(J['anL']-J['knL']))/153.1404549
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
mv=lambda R,v:np.einsum('nij,...j->ni',R,v) if v.ndim==1 else np.einsum('nij,nj->ni',R,v)
def swing(a,b):   # minimal rotation a->b per frame
    a,b=nz(a),nz(b);v=np.cross(a,b);c=(a*b).sum(-1);k=1/np.maximum(1+c,1e-6);K=np.zeros((len(a),3,3));K[:,0,1]=-v[:,2];K[:,0,2]=v[:,1];K[:,1,0]=v[:,2];K[:,1,2]=-v[:,0];K[:,2,0]=-v[:,1];K[:,2,1]=v[:,0];return np.eye(3)+K+(K@K)*k[:,None,None]
def ry(a): c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def ortho(R): U,_,Vt=np.linalg.svd(R);return U@Vt
def rotvec(R):
    c=np.clip((np.trace(R,axis1=1,axis2=2)-1)/2,-1,1);a=np.arccos(c);v=np.stack([R[:,2,1]-R[:,1,2],R[:,0,2]-R[:,2,0],R[:,1,0]-R[:,0,1]],1);return v*(a/np.maximum(2*np.sin(a),1e-6))[:,None]
def expm(q):
    a=np.linalg.norm(q,axis=1);u=q/np.maximum(a,1e-9)[:,None];K=np.zeros((len(q),3,3));K[:,0,1]=-u[:,2];K[:,0,2]=u[:,1];K[:,1,0]=u[:,2];K[:,1,2]=-u[:,0];K[:,2,0]=-u[:,1];K[:,2,1]=u[:,0];return np.eye(3)+np.sin(a)[:,None,None]*K+(1-np.cos(a))[:,None,None]*(K@K)
def smooth(R,s): return ortho(gf(R,s,axis=0,mode='nearest')) if s else R
def slerpR(A,B,w):   # blend rotations by weight (n,)
    return ortho(A*(1-w)[:,None,None]+B*w[:,None,None])
def remap(start,segs,s=5.):
    v=np.concatenate([np.full(int(round(d*60)),k) for d,k in segs]);v=gf(v,s,mode='nearest');return start+np.r_[0,np.cumsum(v*2)[:-1]]
def clip(name,a,b,face=None,speed=1.,sm=1.2,ti=None):   # frames a..b at 120 fps -> 60 fps, facing +z at frame `face`
    m=load(ROOT+f'mocap/{name}.bvh');n=int((b-a)/2/speed)+1;ti=np.clip(a+np.arange(n)*2*speed if ti is None else ti,0,m['n']-1);n=len(ti);G0={k:v[0] for k,v in m['G'].items()};P0={k:v[0] for k,v in m['P'].items()};i0=np.floor(ti).astype(int);i1=np.minimum(i0+1,m['n']-1);w=(ti-i0)
    P={k:v[i0]*(1-w)[:,None]+v[i1]*w[:,None] for k,v in m['P'].items()};R={k:ortho((v[i0]*(1-w)[:,None,None]+v[i1]*w[:,None,None]))@G0[k].T for k,v in m['G'].items()}
    for B in('Left','Right'):   # what a flat foot looks like for this person, taken from the whole recording
        a_=m['P'][B+'Foot'];y_=a_[1:,1];t_=m['P'][B+'ToeBase'][1:,1];v_=np.linalg.norm(np.gradient(a_[1:],axis=0),axis=1)*120;st_=v_<2.5;k=st_&(y_<np.percentile(y_[st_],25)+.45) if st_.sum()>20 else st_
        P0['ay'+B],P0['ty'+B]=(np.percentile(y_[st_],30),np.percentile(t_[st_],30)) if st_.sum()>60 else (np.percentile(y_,4),np.percentile(t_,4))
        P0['cal'+B]=nz((np.transpose(m['G'][B+'Foot'][1:][k]@G0[B+'Foot'].T,(0,2,1))@V(0,1,0)).mean(0)) if k.sum()>4 else V(0,1,0)
    hp_=m['G']['Hips'][1:]@V(0,0,1);hy=np.arctan2(hp_[:,0],hp_[:,2]);hv=np.linalg.norm(np.gradient(m['P']['Hips'][1:],axis=0),axis=1)*120
    for B,k_ in(('Left',1),('Right',-1)):   # and how far he turns his toes out when he just stands
        d_=(m['G'][B+'Foot'][1:]@G0[B+'Foot'].T)@V(0,0,1);a_=(np.arctan2(d_[:,0],d_[:,2])-hy+np.pi)%(2*np.pi)-np.pi;v_=np.linalg.norm(np.gradient(m['P'][B+'Foot'][1:],axis=0),axis=1)*120;k=(v_<2.)&(hv<3.);P0['yc'+B]=np.clip(k_*np.radians(9)-np.median(a_[k]),-.7,.7) if k.sum()>30 else 0.
    for B in('Left','Right'):   # wrist bending: keep how it moves, drop the constant offset of the glove markers
        g=lambda k:m['G'][k][1:]@m['G'][k][:1].transpose(0,2,1);L_=rotvec(np.einsum('nji,njk->nik',g(B+'Hand'),g(B+'FingerBase')));w0=np.median(L_,0);q=rotvec(np.einsum('nji,njk->nik',R[B+'Hand'],R[B+'FingerBase']))-w0;q=q*1.15;l_=np.linalg.norm(q,axis=1,keepdims=True);q=q*np.minimum(1,.75/np.maximum(l_,1e-6)*np.tanh(l_/.75));R[B+'Hand']=R[B+'Hand']@expm(q)
    f=int(np.argmin(np.abs(ti-(a if face is None else face))));h=R['Hips'][f]@V(0,0,1);yaw=np.arctan2(h[0],h[2]);Y=ry(-yaw)
    for k in P: P[k]=(P[k])@Y.T
    for k in R: R[k]=smooth(Y@R[k],sm)          # deltas from the T pose, turned to face the lens
    o=P['Hips'][0]*V(1,0,1);
    for k in P: P[k]=gf(P[k]-o,sm,axis=0,mode='nearest') if sm else P[k]-o
    return m,P,R,P0
def ivals(st): e=np.flatnonzero(np.diff(np.r_[0,st.astype(int),0]));return [(e[i],e[i+1]-1) for i in range(0,len(e),2)]
def spans(st,gap,least):   # clean a yes/no signal: close short holes, drop short blips
    st=st.copy()
    for a,b in ivals(~st):
        if a>0 and b<len(st)-1 and b-a+1<=gap: st[a:b+1]=True
    for a,b in ivals(st):
        if b-a+1<least and a>0 and b<len(st)-1: st[a:b+1]=False
    return st
def plant(g,S):   # a shoe that carries weight rolls or pivots over the floor, it never slides. between steps the correction fades over
    ft,an,st=g['ft'],g['an'],g['st'];n=len(an);W=np.einsum('nij,mj->nmi',ft,SOLE[S]-J['an'+S]);h=W[...,1];sp_=np.linalg.norm(np.gradient(an[:,None]+W,axis=0)[...,[0,2]],axis=-1)*60 if n>2 else np.zeros(h.shape)
    w=np.exp(-(h-h.min(1,keepdims=True))/.45)*np.exp(-gf(sp_,2.,axis=0,mode='nearest')/14.)+1e-9;w=gf(w/w.sum(1,keepdims=True),1.5,axis=0,mode='nearest');d=np.zeros((n,3));iv=ivals(st)
    for a,b in iv:
        X=np.zeros((b-a+1,3))
        for t in range(a,b): X[t+1-a]=X[t-a]-((W[t+1]-W[t])*((w[t]+w[t+1])/2)[:,None]).sum(0)/((w[t]+w[t+1])/2).sum()
        o=an[a:b+1];e=X-o;e=e-np.median(e,0);m=np.linalg.norm(e[:,[0,2]],axis=1).max();d[a:b+1]=e*min(1,15/max(m,1e-6))
    for k,(a,b) in enumerate(iv):   # swing: ease from the last footprint to the next
        nx=iv[k+1][0] if k+1<len(iv) else min(n,b+16);to=d[nx].copy() if k+1<len(iv) else np.zeros(3)
        for t in range(b+1,nx): u=(t-b)/(nx-b);u=u*u*(3-2*u);d[t]=d[b]*(1-u)+to*u
    if iv:
        a=iv[0][0]
        for t in range(max(0,a-15),a): u=(t-max(0,a-15))/max(1,a-max(0,a-15));u=u*u*(3-2*u);d[t]=d[a]*u
    return d*V(1,0,1)
if not all(_os.path.exists(CH+q) for q in('sole.npz','body.json')): raise SystemExit(f'{CH} is not unpacked yet: run  python3 setup.py  first')
SOLE={k:v for k,v in np.load(CH+'sole.npz').items()}
_s=np.load(CH+'sdf.npz');_o,_h=_s['o'],float(_s['h']);_G={k:_s[k].astype(np.float32) for k in('T','H','LR','LL')}
from scipy.ndimage import map_coordinates
def sdf(k,p):   # signed distance and outward direction in rest space (y up)
    ix=np.stack([(-p[:,1]-_o[1])/_h,(p[:,0]-_o[0])/_h,(p[:,2]-_o[2])/_h]);f=lambda i:map_coordinates(_G[k],i,order=1,mode='nearest');d=f(ix);g=np.stack([f(ix+np.array([[0],[.7],[0]]))-f(ix-np.array([[0],[.7],[0]])),-(f(ix+np.array([[.7],[0],[0]]))-f(ix-np.array([[.7],[0],[0]]))),f(ix+np.array([[0],[0],[.7]]))-f(ix-np.array([[0],[0],[.7]]))],1)
    lim=np.array(_G[k].shape)[:,None];out=((ix<0)|(ix>lim-1)).any(0);return np.where(out,30.,d),nz(g)
S01=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def body_dist(B,p):   # B: bone -> (R, pivot, world pivot). distance from the jacket, the head and the legs
    best=np.full(len(p),30.);G=np.zeros_like(p);T_=np.zeros(len(p));Gt=np.zeros_like(p);W_=np.zeros(len(p))
    for k,w in(('pel',lambda y:S01(150,205,y)),('sp',lambda y:np.clip(1-S01(150,205,y)-(1-S01(108,165,y)),0,1)),('ch',lambda y:1-S01(108,165,y))):
        R_,pv,wp=B[k];l=np.einsum('nji,nj->ni',R_,p-wp)+pv;d,g=sdf('T',l);ww=w(-l[:,1])+1e-6;T_+=ww*d;Gt+=ww[:,None]*mv(R_,g);W_+=ww
    best=T_/W_;G=nz(Gt)
    for k,q in(('hd','H'),('thR','LR'),('snR','LR'),('thL','LL'),('snL','LL')):
        R_,pv,wp=B[k];l=np.einsum('nji,nj->ni',R_,p-wp)+pv;d,g=sdf(q,l);y=-l[:,1];ok=np.ones(len(p),bool) if k=='hd' else (y<306) if k[:2]=='th' else (y>302);d=np.where(ok,d,30.);m=d<best;best=np.where(m,d,best);G=np.where(m[:,None],mv(R_,g),G)
    return best,G
def seg_seg(p,a,b):   # distance from points to a capsule axis
    e=b-a;t=np.clip(((p-a)*e).sum(1)/np.maximum((e*e).sum(1),1e-6),0,1);q=p-a-e*t[:,None];d=np.linalg.norm(q,axis=1);return d,nz(q)
def springs(keys,n,f=2.4,z=.72):   # keys: (time, vector) -> n frames, eased, tiny overshoot
    ks=sorted(((t,np.atleast_1d(np.array(v,float))) for t,v in keys),key=lambda q:q[0]);x=ks[0][1].copy();v=np.zeros_like(x);o=np.zeros((n,len(x)));w=2*np.pi*f;i=0
    for k in range(n):
        o[k]=x
        for s in range(8):
            t=k/60+s/480
            while i+1<len(ks) and ks[i+1][0]<=t:i+=1
            v+=(w*w*(ks[i][1]-x)-2*z*w*v)/480;x=x+v/480
    return o
def rotv(ax,deg):   # per-frame rotation about a fixed axis
    a=np.radians(deg);c,s=np.cos(a),np.sin(a);x,y,z=ax;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]],float);return np.eye(3)+s[:,None,None]*K+(1-c)[:,None,None]*(K@K)
def solve(P,R,P0,arm=1.,wide=0.,arms=None,body=None,head=None,calm=0.,air=False):
    n=len(P['Hips']);legB=np.mean([np.linalg.norm(P0[s+'UpLeg']-P0[s+'Leg'])+np.linalg.norm(P0[s+'Leg']-P0[s+'Foot']) for s in('Left','Right')]);s=LEG/legB*.995;H0=P0['Hips'][1]-(P0['LeftFoot'][1]+P0['RightFoot'][1])/2
    F={};pel=P['Hips']*s;s2=(J['pel'][1]-J['anL'][1])/H0;af=(P0['ayLeft']+P0['ayRight'])/2;pel[:,1]=(P['Hips'][:,1]-af)*s2+J['anL'][1]-1.5
    q={'pel':R['Hips'],'sp':slerpR(R['LowerBack'],R['Spine'],np.full(n,.6)),'ch':R['Spine1'],'hd':slerpR(R['Neck1'],R['Head'],np.full(n,.8))}
    if calm: q['hd']=slerpR(q['hd'],q['ch'],np.full(n,calm))   # a scripted gesture needs a steadier head than the recording
    if body:   # (time, [bend forward, turn, tilt, hips up/down, hips side])
        k_=springs(body,n,2.2,.7);yaw_=np.arctan2(q['pel'][:,0,2],q['pel'][:,2,2]);Y_=np.stack([ry(a) for a in yaw_])
        for b_,m_ in(('sp',.5),('ch',1.),('hd',.55)): q[b_]=Y_@rotv((0,1,0),k_[:,1]*m_)@rotv((1,0,0),k_[:,0]*m_)@rotv((0,0,1),k_[:,2]*m_)@np.transpose(Y_,(0,2,1))@q[b_]
        pel[:,1]+=k_[:,3];pel+=mv(Y_,V(1,0,0))*k_[:,4:5]
    if head:   # (time, [down, turn, tilt])
        k_=springs(head,n,2.8,.7);yaw_=np.arctan2(q['ch'][:,0,2],q['ch'][:,2,2]);Y_=np.stack([ry(a) for a in yaw_]);q['hd']=Y_@rotv((0,1,0),k_[:,1])@rotv((1,0,0),k_[:,0])@rotv((0,0,1),k_[:,2])@np.transpose(Y_,(0,2,1))@q['hd']
    L1=np.linalg.norm(J['knL']-J['hipL']);L2=np.linalg.norm(J['anL']-J['knL']);leg={}
    HR={S:np.minimum(P[B+'Foot'][:,1]-P0['ay'+B],P[B+'ToeBase'][:,1]-P0['ty'+B])*s for S,B in(('R','Right'),('L','Left'))};base=np.zeros(n) if air else gf(np.maximum(0,np.minimum(HR['R'],HR['L'])),2.,mode='nearest')   # nobody floats: unless he jumps or runs, the lower shoe is on the floor
    for S,B in(('R','Right'),('L','Left')):
        ft=R[B+'Foot'];ft=ft@swing(V(0,1,0)[None],P0['cal'+B][None])[0]@ry(P0['yc'+B]);A_,T_=P[B+'Foot'],P[B+'ToeBase'];spd=lambda x:np.linalg.norm(np.gradient(x,axis=0),axis=1)*60*s
        hr=HR[S]-base;st=spans((hr<(3.4 if air else 6.5))&(np.minimum(spd(A_),spd(T_))<42.),3,5);st=st|((np.convolve(st,np.ones(5),'same')>0)&(hr<(5. if air else 7.)))      # when this shoe carries weight
        fz=ft@V(0,0,1);yw=np.unwrap(np.arctan2(fz[:,0],fz[:,2]));y0=yw.copy();py=np.unwrap(np.arctan2(q['pel'][:,0,2],q['pel'][:,2,2]));dy=np.zeros(n);iv=ivals(st)
        for a,b in iv:   # a planted shoe keeps its direction, unless the whole body is turning
            k_=S01(25.,70.,np.degrees(np.ptp(py[a:b+1])));dy[a:b+1]=(np.median(yw[a:b+1])-yw[a:b+1])*(1-k_)
        for (a,b),(c_,_) in zip(iv,iv[1:]+[(min(n,(iv[-1][1] if iv else 0)+13),0)]):
            for t in range(b+1,c_): u=(t-b)/(c_-b);u=u*u*(3-2*u);dy[t]=dy[b]*(1-u)+(dy[c_] if c_<n else 0)*u
        if iv:
            for t in range(max(0,iv[0][0]-12),iv[0][0]): u=(t-iv[0][0]+12)/12;dy[t]=dy[iv[0][0]]*u*u*(3-2*u)
        dy=gf(dy,1.5,mode='nearest');ft=np.stack([ry(a) for a in dy])@ft;yw=yw+dy;pt=np.degrees(np.arcsin(np.clip(-fz[:,1],-1,1)));Y_=np.stack([ry(a) for a in yw]);wf=gf(st.astype(float),2.5,mode='nearest');age=np.full(n,99)
        for a,b in iv: age[a:b+1]=np.arange(b-a+1) if a>0 else 99
        w_=1-S01(9.,20.,np.abs(pt));w_=np.where(pt<0,np.maximum(w_,S01(4.,11.,age)),w_);pk=pt*(1-wf*gf(w_,1.5,mode='nearest'));noroll=Y_@rotv((1,0,0),pk);ft=slerpR(ft,noroll,np.maximum(wf*.95,.45))
        ph=np.degrees(np.arcsin(np.clip(-(ft@V(0,0,1))[:,1],-1,1)));ex=np.maximum(0,ph-50);ft=ft@rotv((1,0,0),-(ex-9*np.tanh(ex/9)))      # a heel lifts to about 59 degrees, as far as toes bend
        so=SOLE[S]-J['an'+S];sole=[V(0,GY,-20)-J['an'+S]*V(0,1,1),V(0,GY,27)-J['an'+S]*V(0,1,1)];low=np.einsum('nij,mj->nmi',ft,so)[...,1].min(1)
        fr=np.arange(n);on=fr[st];far=np.abs(fr[:,None]-on[None]).min(1) if len(on) else np.full(n,99);c=np.where(st,0,np.maximum(hr-1.6,3.*S01(0,3.5,far)));c=gf(c,1.1,mode='nearest');c=np.where(st&(c<.35),0,c);an=A_*s;an[:,1]=GY+c-low
        ph=np.degrees(np.arcsin(np.clip(-(ft@V(0,0,1))[:,1],-1,1)));ball=an[:,1]+mv(ft,sole[1])[:,1]-GY;toe=np.clip(ph,0,62)*(1-np.clip((ball-3)/12,0,1));toe=np.clip(np.maximum(toe,np.where(ph>0,ph-np.degrees(np.arcsin(np.clip((ball-1.5)/22,-.2,1))),0)),0,62);leg[S]=dict(ft=ft,an=an,toe=gf(toe,1.),fw=R[B+'UpLeg']@V(0,0,1),c=c,st=st)
    ax_=q['pel']@V(1,0,0);ax_[:,1]=0;ax_=nz(ax_)      # room for the sneakers: feet never overlap
    for S,k in(('R',-1),('L',1)):
        l=((leg[S]['an']-pel)*ax_).sum(1)*k;m_=21.;l2=m_+6*np.logaddexp(0,(l-m_)/6);leg[S]['an']+=ax_*(k*gf(l2-l,12,mode='nearest'))[:,None]
    for S in'RL': leg[S]['an']+=plant(leg[S],S)
    for S in'RL':   # a shoe on its way never brushes the floor
        g=leg[S];b_=np.stack([g['an']+mv(g['ft'],V(0,GY,z)-J['an'+S]*V(0,1,1)) for z in(-20.,27.)],1);v_=np.linalg.norm(np.gradient(b_,axis=0)[...,[0,2]],axis=-1).min(1)*60;up=np.where(g['st'],0,np.maximum(0,1.9*S01(3.,11.,v_)-g['c']));g['an'][:,1]+=up;g['c']=g['c']+up
    for _ in range(4):   # hips stay where both legs can really reach: never overstretched, never folded flat
        lo_,up_=np.zeros(n),np.zeros(n)
        for S in'RL':
            hp=pel+mv(q['pel'],J['hip'+S]-J['pel']);d=hp-leg[S]['an'];r=(L1+L2)*.9985;hor=np.hypot(d[:,0],d[:,2]);w=1-S01(1.,6.,leg[S]['c']);lo_=np.maximum(lo_,w*(d[:,1]-np.sqrt(np.maximum(r*r-hor**2,1))));up_=np.maximum(up_,w*(np.sqrt(np.maximum(74.**2-hor**2,0))-d[:,1]))
        pel[:,1]+=gf(np.maximum(up_,0),2.5,mode='nearest')-gf(np.maximum(lo_,0),2.5,mode='nearest')
    F['pel_p']=pel;
    for k in q: F[k]=q[k]
    at=lambda k,p,o,c:mv(q[k],J[c]-J[p])+o
    osp=at('pel','pel',pel,'sp');och=at('sp','sp',osp,'ch');F['ohd']=at('ch','ch',och,'hd')
    for S,B in(('R','Right'),('L','Left')):
        g=leg[S];hp=pel+mv(q['pel'],J['hip'+S]-J['pel']);d=g['an']-hp;D=np.linalg.norm(d,axis=1);D2=np.clip(D,50.,(L1+L2)*.9985);u=nz(d);ca=np.clip((L1**2+D2**2-L2**2)/(2*L1*D2),-1,1);hs_,ks_,as_=P[B+'UpLeg'],P[B+'Leg'],P[B+'Foot'];e_=nz(as_-hs_);kp=(ks_-hs_)-((ks_-hs_)*e_).sum(1,keepdims=True)*e_;kp=kp*s/18.;tf=g['ft']@V(0,0,1)+.5*(q['pel']@V(0,0,1));tf[:,1]=0;tf=nz(tf);kp=kp+np.maximum(0,-(kp*tf).sum(1,keepdims=True))*tf   # a knee never bends backwards, it follows the toes
        po_=gf(.55*kp/np.maximum(1,np.linalg.norm(kp,axis=1,keepdims=True))+.6*tf+.15*g['fw'],2.,axis=0,mode='nearest');pole=nz(po_-(po_*u).sum(1,keepdims=True)*u);kn=hp+u*(L1*ca)[:,None]+pole*(L1*np.sqrt(1-ca**2))[:,None];an=hp+u*D2[:,None];F['th'+S]=kn-hp;F['sn'+S]=an-kn;F['ft'+S]=g['ft'];F['toe'+S]=g['toe']
    for S,B in(('R','Right'),('L','Left')):
        k=1 if S=='L' else -1;off=P0[B+'Arm']-P0[B+'Shoulder'];sh=np.clip(s*(mv(R[B+'Shoulder'],off)-mv(R['Spine1'],off))*.8,-13,13);sh=sh+(mv(q['ch'],springs([(t,a_.get('sh',[0,0,0])) for t,a_ in arms[S]],n,2.3,.72)) if arms and S in arms else 0);sp=at('ch','ch',och,'sh'+S)+sh;a1=np.linalg.norm(J['el'+S]-J['sh'+S]);a2=np.linalg.norm(J['wr'+S]-J['el'+S])
        up=nz(P[B+'ForeArm']-P[B+'Arm']);fo=nz(P[B+'Hand']-P[B+'ForeArm']);fo0=fo;T=q['sp'];cen=osp
        h0=R[B+'Hand'];fd=nz(P0[B+'Hand']-P0[B+'ForeArm']);w3=np.zeros((n,1))
        def place(sp):
            el=sp+up*a1;wr=el+fo*a2;fw_=mv(h0,fd);pw_=mv(h0,V(0,-1,0));w3=np.zeros((n,1))
            if arms and S in arms:   # the script's own hand positions, laid over the recorded arms
                K_=arms[S];a_f=2.3;g_=lambda c,d:springs([(t,a.get(c,d)) for t,a in K_],n,a_f,.74);w_=np.clip(springs([(t,[a['w']]) for t,a in K_],n,2.3,.95)[:,0],0,1)
                hw=np.clip(springs([(t,[1. if a.get('on')=='hd' else 0.]) for t,a in K_],n,a_f,.95),0,1);tg=mv(q['ch'],g_('p',J['wr'+S])-J['ch'])+och;tg=tg*(1-hw)+(mv(q['hd'],g_('p',J['wr'+S])-J['hd'])+F['ohd'])*hw;hint=mv(q['ch'],g_('e',[k*.6,-.75,-.25]));d=tg-sp;D=np.clip(np.linalg.norm(d,axis=1),18,(a1+a2)*.995);u=nz(d);ca=np.clip((a1**2+D**2-a2**2)/(2*a1*D),-1,1);po=nz(hint-(hint*u).sum(1,keepdims=True)*u);el2=sp+u*(a1*ca)[:,None]+po*(a1*np.sqrt(1-ca**2))[:,None];wr2=sp+u*D[:,None]
                w3=w_[:,None];el=sp+nz(nz(el-sp)*(1-w3)+nz(el2-sp)*w3)*a1;wr=el+nz(nz(wr-sp-up*a1)*(1-w3)+nz(wr2-el2)*w3)*a2
                f2=mv(q['ch'],nz(g_('F',[k*.5,-.8,.2])));p2=mv(q['ch'],nz(g_('P',[-k*.8,-.2,-.4])));f2=nz(f2*(1-hw)+mv(q['hd'],nz(g_('F',[k*.5,-.8,.2])))*hw);p2=nz(p2*(1-hw)+mv(q['hd'],nz(g_('P',[-k*.8,-.2,-.4])))*hw);fw_=nz(fw_*(1-w3)+f2*w3);pw_=nz(pw_*(1-w3)+p2*w3)
            return el,wr,fw_,pw_,w3
        el,wr,fw_,pw_,w3=place(sp)      # the shoulder rises with a lifted arm, as a real one does
        ev=np.degrees(np.arccos(np.clip(-np.einsum('nji,nj->ni',q['ch'],nz(el-sp))[:,1],-1,1)));lf=gf(S01(50.,145.,ev),2.,mode='nearest')[:,None];rise=mv(q['ch'],V(-k*4.,12.,0))*lf;sh=sh+rise;sp=sp+rise;el,wr,fw_,pw_,w3=place(sp)
        g_=leg[S];B_={'pel':(q['pel'],J['pel'],pel),'sp':(q['sp'],J['sp'],osp),'ch':(q['ch'],J['ch'],och),'hd':(q['hd'],J['hd'],F['ohd'])}
        for S2 in'RL':
            h_=pel+mv(q['pel'],J['hip'+S2]-J['pel']);r1=J['kn'+S2]-J['hip'+S2];Rt=swing(mv(q['pel'],r1),F['th'+S2])@q['pel'] if 'th'+S2 in F else None
            if Rt is None: continue
            kn_=h_+F['th'+S2];Rs=swing(mv(Rt,J['an'+S2]-J['kn'+S2]),F['sn'+S2])@Rt;B_['th'+S2]=(Rt,J['hip'+S2],h_);B_['sn'+S2]=(Rs,J['kn'+S2],kn_)
        for S2 in'RL':
            if 'th'+S2 not in B_: B_['th'+S2]=(np.repeat(np.eye(3)[None],n,0),J['hip'+S2],np.full((n,3),9e3));B_['sn'+S2]=B_['th'+S2]
        F['_B']=B_
        hang=S01(.25,.8,(el-wr)[:,1]/a2)[:,None]*.85   # a hanging forearm travels out with its elbow, a gesturing hand stays where it was
        if arms and S in arms: hang=hang*(1-w3)
        def relax(el,wr,it):
            for _ in range(it):
                fw=swing(fo0 if not(arms and S in arms) else fo0,nz(wr-el));fh=nz(mv(fw,nz(fw_)) if not(arms and S in arms) else fw_);dE=np.zeros_like(el);dW=np.zeros_like(wr)
                for t_,r_ in((.55,7.5),(.8,11.),(1.,12.5)):   # puffy cloth gives way a little
                    d,g=body_dist(B_,sp+(el-sp)*t_);dE=np.maximum(np.abs(dE),np.abs(np.clip(r_-d,0,9)[:,None]*g/t_*.7))*np.sign(dE+np.clip(r_-d,0,9)[:,None]*g+1e-9)
                for t_,r_ in((.3,12.6),(.65,11.6),(1.,10.6)):
                    d,g=body_dist(B_,el+(wr-el)*t_);x=np.clip(r_-d,0,9)[:,None]*g*.7/max(t_,.45);dW+=x*.6
                for l_,r_ in((12.,8.5),(26.,7.5),(38.,5.5)):
                    d,g=body_dist(B_,wr+fh*l_);dW+=np.clip(r_-d,0,9)[:,None]*g*.45
                ph_=nz(mv(fw,nz(pw_)) if not(arms and S in arms) else pw_);sh_=np.cross(ph_,fh)*k;d,g=body_dist(B_,wr+fh*17+sh_*10+ph_*4);dW+=np.clip(6.-d,0,9)[:,None]*g*.6;d,g=body_dist(B_,wr+fh*20-sh_*8);dW+=np.clip(6.-d,0,9)[:,None]*g*.45   # thumb side and little finger side
                if 'up'+('R' if S=='L' else 'L') in F and S=='L':   # and the two arms keep out of each other
                    a_=F['_elR'];b_=F['_wrR'];c_=b_+F['FR']*34
                    for q0,q1,rr in((a_,b_,12.5),(b_,c_,8.)):
                        for l0,r_ in((el+(wr-el)*.6,12.5),(wr,11.),(wr+fh*20,7.)): d,g=seg_seg(l0,q0,q1);dW+=np.clip(rr+r_-d,0,9)[:,None]*g*.4
                e0=el;el=sp+nz(el+dE-sp)*a1;wr=el+nz(wr+(el-e0)*hang+dW-el)*a2
            return el,wr
        el,wr=relax(el,wr,8);el=gf(el,1.8,axis=0,mode='nearest');wr=gf(wr,1.8,axis=0,mode='nearest');el=sp+nz(el-sp)*a1;wr=el+nz(wr-el)*a2;el,wr=relax(el,wr,5);el=gf(el,1.,axis=0,mode='nearest');wr=gf(wr,1.,axis=0,mode='nearest')
        F['up'+S]=el-sp;F['fo'+S]=wr-el;F['sh'+S]=sh;F['_el'+S]=el;F['_wr'+S]=wr
        if arms and S in arms: f_=nz(gf(fw_,1.,axis=0,mode='nearest'));p=nz(gf(pw_,1.,axis=0,mode='nearest'))
        else: h=smooth(swing(fo0,wr-el)@h0,1.);f_=mv(h,fd);p=mv(h,V(0,-1,0))
        ax=nz(wr-el);cs=(f_*ax).sum(1);lim=np.cos(np.radians(62));w=np.clip((lim-cs)/.4,0,1)[:,None];f_=nz(f_*(1-w)+ax*w)
        p=nz(p-(p*f_).sum(1,keepdims=True)*f_);F['F'+S]=f_;F['P'+S]=p;F['S'+S]=np.cross(p,f_) if k>0 else np.cross(f_,p)
    # loose cloth: the hem trails the hips on a spring
    x=pel.copy();v=np.zeros(3);sw=np.zeros_like(pel);y=pel[0].copy();w_=2*np.pi*2.6
    for i in range(n):
        for _ in range(6): v+=(w_*w_*(x[i]-y)-2*.32*w_*v)/360;y=y+v/360
        sw[i]=y-x[i]
    F['sway']=np.clip(gf(sw,1.,axis=0,mode='nearest')*V(.17,.30,.17),-11,11);F['n']=n;return F
def quat(R):
    t=np.stack([1+R[:,0,0]-R[:,1,1]-R[:,2,2],1-R[:,0,0]+R[:,1,1]-R[:,2,2],1-R[:,0,0]-R[:,1,1]+R[:,2,2],1+R[:,0,0]+R[:,1,1]+R[:,2,2]],1);i=t.argmax(1);q=np.zeros((len(R),4))
    for n_,(M,k) in enumerate(zip(R,i)):
        s=2*np.sqrt(max(t[n_,k],1e-12))
        q[n_]=[(s/4,(M[0,1]+M[1,0])/s,(M[0,2]+M[2,0])/s,(M[2,1]-M[1,2])/s),((M[0,1]+M[1,0])/s,s/4,(M[1,2]+M[2,1])/s,(M[0,2]-M[2,0])/s),((M[0,2]+M[2,0])/s,(M[1,2]+M[2,1])/s,s/4,(M[1,0]-M[0,1])/s),((M[2,1]-M[1,2])/s,(M[0,2]-M[2,0])/s,(M[1,0]-M[0,1])/s,s/4)][k]
    return q
KEYS=['pel_p','sway','pel','sp','ch','hd']+[a+s for s in'RL' for a in('up','fo','F','S','P','sh')]+[a+s for s in'RL' for a in('th','sn','ft','toe')]
def pack(F):
    o=[]
    for k in KEYS:
        v=F[k];o.append(quat(v) if v.ndim==3 else v[:,None] if v.ndim==1 else v)
    return np.concatenate(o,1)
