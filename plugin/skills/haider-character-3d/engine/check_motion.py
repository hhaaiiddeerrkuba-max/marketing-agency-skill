# Movement check. Reads the exact pose of every frame from the player (the same numbers that get drawn) and fails a move
import os as _os
ROOT=_os.path.dirname(_os.path.abspath(__file__))+'/'
# when something a viewer would call a mistake happens. Run it before every render, in the size of the video:
#   python3 check_motion.py all 1080x1920      (a reel, the default)      python3 check_motion.py ME-WOW,ME-POINT 1080x1350
# Every mistake the user reports becomes a new rule or a tighter limit here, and a line in errors_log.json.
import sys,json,base64,numpy as np
import moves
from sheet import CH
from retarget import J,V,GY,sdf,S01,nz
from scipy.ndimage import gaussian_filter1d
gf_=lambda a:gaussian_filter1d(a,1.5,mode='nearest')
f_=lambda s,t:np.frombuffer(base64.b64decode(s),t)
LIM=dict(slip=1.8,swivel=26.,below=1.2,air=3.,arm_in=3.6,hand_in=2.2,cross=2.4,elbow=152.,knee=150.,wrist=72.,twist=112.,neck=60.,waist=62.,pop=9.,spin=16.,stretch=.8,stretch_joint=1.6,freeze=.35,balance=30.)
NAME=dict(swivel='القدم تفتر بمكانها بدون سبب',slide='الحذاء ينزلق وهو على الأرض',below='الحذاء نازل جوه الأرض',air='واگف بالهوا',arm_in='الذراع داخل الجسم',hand_in='الإيد داخلة بالجسم أو الوجه',cross='الإيدين داخلات ببعض',elbow='الكوع طاوي زايد',knee='الركبة غلط',wrist='الرسغ مكسور',twist='الإيد ملفوفة زايد',neck='الرگبة لافة زايد',waist='الخصر لاف زايد',pop='نطة مفاجئة بالحركة',spin='لفة مفاجئة',stretch='الجسم مسحوب',limb='طول الذراع أو الرجل تغير',freeze='جامد بدون حركة',balance='مايل ومو متوازن',face='الوجه طالع من الكادر',hands='الإيد طالعة من الكادر وهي تأشر',obj='المجسم طالع من الكادر',obj_face='المجسم مغطي الوجه أو وراه',obj_in='المجسم داخل الجسم',bg='خط الأرض والخلفية مو بمكانه')
def quat2R(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(q.shape[:-1]+(3,3))
B=json.load(open(CH+'body.json'));v=f_(B['v'],'<f4').reshape(-1,3).astype(float)*[1,-1,1];jn=f_(B['j'],'<f4').reshape(-1,4).astype(int);wt=f_(B['w'],'<f4').reshape(-1,4).astype(float);part=f_(B['p'],'<f4');fa=f_(B['f'],'<u4').reshape(-1,3)
rng=np.random.default_rng(3);wb=lambda *b:(wt*np.isin(jn,b)).sum(1)
fa=fa[np.linalg.norm(np.cross(v[fa[:,1]]-v[fa[:,0]],v[fa[:,2]]-v[fa[:,0]]),axis=1)>.25];FS=fa[rng.choice(len(fa),26000,replace=False)]
TOR=(np.isin(jn[FS],(0,1,2,3))|(wt[FS]<.02)).all((1,2))   # chest, belly, neck and head, where any pulling shows at once
pk=lambda m,n:(lambda i:i if len(i)<=n else rng.choice(i,n,replace=False))(np.flatnonzero(m))
ARM={'R':pk((wb(5)>.97)&(v[:,1]<-160),500),'L':pk((wb(7)>.97)&(v[:,1]<-160),500)};SHOE={'R':pk((part>1.5)&(v[:,0]<0)&(v[:,1]<-381),500),'L':pk((part>1.5)&(v[:,0]>0)&(v[:,1]<-381),500)}
H=json.load(open(ROOT+'hands.json'));HV={};HB={}
for S,k in(('R','right'),('L','left')):
    h=H[k];hv=f_(h['v'],'<f4').reshape(-1,3);hj=f_(h['j'],'u1').reshape(-1,4).astype(int);hw=f_(h['w'],'<f4').reshape(-1,4).astype(float);q=np.arange(0,len(hv),max(1,len(hv)//700));HV[S]=(hv[q].astype(float),hj[q],hw[q]);HB[S]=[b[0] for b in h['bones']],np.array([b[1] for b in h['bones']],float)
PIV={0:'pel',1:'sp',2:'ch',3:'hd',4:'shR',5:'elR',6:'shL',7:'elL',8:'hipR',9:'knR',10:'anR',11:'hipL',12:'knL',13:'anL'}
def skin(vr,j_,w_,br,bd,pt,jaw,toe,sway,thA,thB):   # the vertex shader, in numpy. br,bd: (n,14,4)
    p=np.repeat(vr[None],len(br),0);x,y,z=vr.T;ss=lambda a,b,t:S01(a,b,t) if a<b else 1-S01(b,a,t)
    jw=((pt>.5)&(pt<1.5))*ss(-46.,-68.,y)*ss(-8.,12.,z);p[...,1]-=jaw[:,:1]*jw;p[...,0]*=1+jaw[:,1:2]*jw
    t=np.where(x<0,toe[:,:1],toe[:,1:2])*np.where(pt<1.5,0,1)*ss(-368.,-376.,y)*ss(12.,34.,z);c,s=np.cos(t),np.sin(t);qx,qy=p[...,1]+389,p[...,2]-23;p[...,1]=-389+qx*c+qy*s;p[...,2]=23+qy*c-qx*s
    r0=br[:,j_[:,0]];r=r0*w_[None,:,:1];d=bd[:,j_[:,0]]*w_[None,:,:1]
    for i in(1,2,3):
        rk=br[:,j_[:,i]];s_=np.where((rk*r0).sum(-1)<0,-1.,1.)*w_[None,:,i];r=r+rk*s_[...,None];d=d+bd[:,j_[:,i]]*s_[...,None]
    l=np.linalg.norm(r,axis=-1,keepdims=True);r/=l;d/=l;q,w=r[...,:3],r[...,3:];dq,dw=d[...,:3],d[...,3:];P=p+2*np.cross(q,np.cross(q,p)+w*p)+2*(w*dq-dw*q+np.cross(q,dq))
    am=np.where(j_[:,0]>3.5,0.,1.);k=np.where(pt<.3,ss(-120.,-213.,y)*am+.55*am*ss(-6.,-34.,z)*ss(-104.,-84.,y),0);P+=sway[:,None]*k[None,:,None]
    m=(pt<.3)&(y<-150)
    if m.any():
        for i in(0,1):
            a=thA[:,None,3*i+i:3*i+i+3];rr=thA[:,None,4*i+3];b=thB[:,None,4*i:4*i+3];e=b-a;q_=P[:,m]-a;t=np.clip((q_*e).sum(-1)/np.maximum((e*e).sum(-1),1e-6),0,1);q_=q_-e*t[...,None];l=np.linalg.norm(q_,axis=-1)+1e-4;P[:,m]+=(q_/l[...,None])*(np.maximum(0,rr-l)*ss(-150.,-190.,y[m]))[...,None]
    return P
def body_d(Bn,p):   # distance from points (n,m,3) to jacket / head / legs. Bn: name -> (R (n,3,3), pivot, world pivot (n,3))
    n,m,_=p.shape;L=lambda k:np.einsum('nji,nmj->nmi',Bn[k][0],p-Bn[k][2][:,None])+Bn[k][1]
    D=np.zeros((n,m));W=np.zeros((n,m))
    for k,w in(('pel',lambda y:S01(150,205,y)),('sp',lambda y:np.clip(1-S01(150,205,y)-(1-S01(108,165,y)),0,1)),('ch',lambda y:1-S01(108,165,y))):
        l=L(k).reshape(-1,3);d=sdf('T',l)[0].reshape(n,m);ww=w(-l[:,1]).reshape(n,m)+1e-6;D+=ww*d;W+=ww
    o={'jacket':D/W};l=L('hd').reshape(-1,3);o['head']=sdf('H',l)[0].reshape(n,m);best=np.full((n,m),30.)
    for k,q in(('thR','LR'),('snR','LR'),('thL','LL'),('snL','LL')):
        l=L(k).reshape(-1,3);d=sdf(q,l)[0].reshape(n,m);y=-l[:,1].reshape(n,m);best=np.minimum(best,np.where((y<306) if k[:2]=='th' else (y>302),d,30.))
    o['legs']=best;return o
def runs(m,k=1):   # frame ranges where something is wrong
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0]));return [(int(a),int(b)-1) for a,b in zip(e[::2],e[1::2]) if b-a>=k]
def check(shot,Pr,W=1080,Hh=1920):
    n=len(Pr);g=lambda k:np.array([p[k] for p in Pr],float);b=g('b').reshape(n,14,8);br,bd=b[...,:4],b[...,4:];R=quat2R(br);t=2*(br[...,3:]*bd[...,:3]-bd[...,3:]*br[...,:3]+np.cross(br[...,:3],bd[...,:3]));jaw,toe,sway=g('jaw'),g('toe'),g('sway');thA=g('thA').reshape(n,8);thB=g('thB').reshape(n,8);jt={k:np.array([p['jt'][k] for p in Pr]) for k in Pr[0]['jt']};out=[];info={}
    piv={i:J[k] for i,k in PIV.items()};wp=lambda i:np.einsum('nij,j->ni',R[:,i],piv[i])+t[:,i];Bn={k:(R[:,i],piv[i],wp(i)) for i,k in((0,'pel'),(1,'sp'),(2,'ch'),(3,'hd'),(8,'thR'),(9,'snR'),(11,'thL'),(12,'snL'))}
    sk=lambda ix:skin(v[ix],jn[ix],wt[ix],br,bd,part[ix],jaw,toe,sway,thA,thB)
    def bad(rule,m,val,k=1,warn=False):
        r=runs(m,k)
        if r: out.append(dict(rule=rule,text=NAME[rule],frames=r,worst=round(float(val),2),warn=warn))
    # feet
    low={}
    for S in'RL':
        P=sk(SHOE[S]);y=P[...,1]-GY;low[S]=y.min(1);w=P.copy();c=np.take_along_axis(P,np.argsort(P[...,1],1)[:,:40,None],1);st=low[S]<1.
        # speed of the part of the sole that touches the ground, seen on the same points in two frames
        ds=np.zeros(n)
        for i in range(1,n):
            k=(y[i]<1.2)&(y[i-1]<1.2)
            if k.sum()>12 and st[i] and st[i-1]: ds[i]=np.sort(np.linalg.norm((P[i,k]-P[i-1,k])[:,[0,2]],axis=1))[3]*60   # a rolling or pivoting shoe has one spot that stands still
        yf=np.unwrap(np.arctan2(R[:,10 if S=='R' else 13][:,0,2],R[:,10 if S=='R' else 13][:,2,2]));yp=np.unwrap(np.arctan2(R[:,0][:,0,2],R[:,0][:,2,2]));rt=lambda a:np.abs(np.gradient(gf_(a)))*60*57.3;sw_=np.where(st,np.maximum(0,rt(yf)-1.5*rt(yp)),0);info['swivel'+S]=round(float(sw_.max()));sw_=np.convolve(np.where(sw_>40,sw_,0),np.ones(12),'full')[:n]/60;bad('swivel',sw_>LIM['swivel'],sw_.max())
        sl=np.convolve(ds,np.ones(8),'full')[:n]/60;info['slip'+S]=round(float(sl.max()),2);bad('slide',sl>LIM['slip'],sl.max());bad('below',low[S]<-LIM['below'],-low[S].min())
    lo=np.minimum(low['R'],low['L']);info['lowest']=round(float(lo.min()),2)
    if not shot['air']: bad('air',lo>LIM['air'],lo.max(),2)
    # arms and hands against the body
    hp={}
    for S in'RL':
        d=body_d(Bn,sk(ARM[S]));dd=np.minimum(np.minimum(d['jacket'],d['head']),d['legs']);m=np.sort(dd,1)[:,:12].mean(1);info['arm'+S]=round(float(m.min()),1);bad('arm_in',m<-LIM['arm_in'],-m.min(),2)
        x=g(S);M=x[:,:16].reshape(n,4,4).transpose(0,2,1);bm=x[:,16:].reshape(n,25,4,4).transpose(0,1,3,2);hv,hj,hw=HV[S];h1=np.c_[hv,np.ones(len(hv))];q=sum(np.einsum('nmij,mj->nmi',bm[:,hj[:,k]],h1)*hw[None,:,k,None] for k in range(4));P=np.einsum('nij,nmj->nmi',M,q)[...,:3];hp[S]=P
        nm,bp=HB[S];jp=np.einsum('nij,nbj->nbi',M,np.einsum('nbij,bj->nbi',bm,np.c_[bp,np.ones(25)]))[...,:3];info.setdefault('hj',{})[S]=jp
        d=body_d(Bn,P);dd=np.minimum(np.minimum(d['jacket'],d['head']),d['legs']);fwd=np.linalg.norm(P-jt['wr'+S][:,None],axis=-1)>9;m=np.where(fwd,dd,30);m=np.sort(m,1)[:,:10].mean(1);info['hand'+S]=round(float(m.min()),1);bad('hand_in',m<-LIM['hand_in'],-m.min(),2)
    # one arm against the other: capsules along the forearm and every finger
    def caps(S):
        nm,_=HB[S];jp=info['hj'][S];o=[(jt['el'+S]*.6+jt['wr'+S]*.4,jt['wr'+S],12.)]
        for fi in('index','middle','ring','pinky'): c=[jp[:,nm.index(f'{fi}-finger-{q}')] for q in('metacarpal','phalanx-proximal','phalanx-intermediate','phalanx-distal','tip')];o+=[(a,b_,r) for a,b_,r in zip(c[:-1],c[1:],(4.2,3.6,3.2,2.9))]
        c=[jp[:,nm.index(f'thumb-{q}')] for q in('metacarpal','phalanx-proximal','phalanx-distal','tip')];o+=[(a,b_,r) for a,b_,r in zip(c[:-1],c[1:],(4.4,3.6,3.2))];return o
    def segd(a,b_,c,d):   # closest distance of two segments, sampled finely enough for this scale
        u=np.linspace(0,1,7);p=a[:,None]+(b_-a)[:,None]*u[None,:,None];e=d-c;l=np.maximum((e*e).sum(-1),1e-6);tt=np.clip(((p-c[:,None])*e[:,None]).sum(-1)/l[:,None],0,1);return np.linalg.norm(p-c[:,None]-e[:,None]*tt[...,None],axis=-1).min(1)
    cr,cl=caps('R'),caps('L');far=np.linalg.norm(jt['wrR']-jt['wrL'],axis=1).min()
    if far<110:
        m=np.min([segd(a,b_,c,d)-r1-r2 for a,b_,r1 in cr for c,d,r2 in cl],0);info['cross']=round(float(m.min()),1);bad('cross',m<-LIM['cross'],-m.min(),2)
    # joints
    ang=lambda a,b_:np.degrees(np.arccos(np.clip((nz(a)*nz(b_)).sum(-1),-1,1)));fwP=R[:,0]@V(0,0,1)
    for S,k in(('R',-1),('L',1)):
        e=ang(jt['el'+S]-jt['sh'+S],jt['wr'+S]-jt['el'+S]);bad('elbow',e>LIM['elbow'],e.max(),2);hk=info['hj'][S];nm=HB[S][0];F=nz(hk[:,nm.index('middle-finger-phalanx-proximal')]-hk[:,nm.index('wrist')]);Sd=hk[:,nm.index('index-finger-phalanx-proximal')]-hk[:,nm.index('pinky-finger-phalanx-proximal')];Sd=nz(Sd-(Sd*F).sum(-1,keepdims=True)*F);Pm=np.cross(Sd,F)*(1 if k<0 else -1);ax=nz(jt['wr'+S]-jt['el'+S]);w=ang(F,ax);info['wrist'+S]=round(float(w.max()));bad('wrist',w>LIM['wrist'],w.max(),2)
        hg=np.cross(jt['el'+S]-jt['sh'+S],jt['wr'+S]-jt['el'+S]);ok=e>28;hg=nz(hg)*(-k)*-1.;pm=nz(Pm-(Pm*ax).sum(-1,keepdims=True)*ax);tw=np.degrees(np.arctan2((np.cross(hg,pm)*ax).sum(-1),(hg*pm).sum(-1)));tw=np.where(ok&(w<60),np.abs(tw),0);info['twist'+S]=round(float(tw.max()));bad('twist',tw>LIM['twist'],tw.max(),3,True)
        kn=jt['kn'+S]-wp(8 if S=='R' else 11);an=jt['an'+S]-jt['kn'+S];q=ang(kn,an);mid=(wp(8 if S=='R' else 11)+jt['an'+S])/2;fw=R[:,10 if S=='R' else 13]@V(0,0,1)+fwP;rev=((jt['kn'+S]-mid)*nz(fw)).sum(-1)<-5;bad('knee',(q>LIM['knee'])|(rev&(q>14)),q.max(),2)
    rel=lambda a,b_:np.degrees(2*np.arccos(np.clip(np.abs((br[:,a]*br[:,b_]).sum(-1)),0,1)));q=rel(2,3);info['neck']=round(float(q.max()));bad('neck',q>LIM['neck'],q.max(),2);q=rel(0,2);info['waist']=round(float(q.max()));bad('waist',q>LIM['waist'],q.max(),2)
    # sudden jumps: a joint whose speed changes from one frame to the next far more than its neighbours in time
    wst=0
    for k in jt:
        x=jt[k];a=np.zeros(n);a[1:-1]=np.linalg.norm(x[2:]-2*x[1:-1]+x[:-2],axis=1);md=np.array([np.median(a[max(0,i-7):i+8]) for i in range(n)]);m=(a>LIM['pop']*(1.6 if shot['air'] else 1))&(a>4*md+2);wst=max(wst,a.max());bad('pop',m,a.max())
    info['pop']=round(float(wst),1);wst=0
    for i in range(14):
        q=br[:,i];a=np.zeros(n);st=np.degrees(2*np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)),0,1)));a[1:-1]=np.abs(st[1:]-st[:-1]);md=np.array([np.median(a[max(0,i_-7):i_+8]) for i_ in range(n)]);m=(a>LIM['spin'])&(a>4*md+3);wst=max(wst,a.max());bad('spin',m,a.max())
    info['spin']=round(float(wst),1)
    # stretched skin: how much every triangle grew against the sheet
    ix=np.unique(FS);re=np.searchsorted(ix,FS);sel=np.arange(0,n,3);P=skin(v[ix],jn[ix],wt[ix],br[sel],bd[sel],part[ix],jaw[sel],toe[sel],sway[sel],thA[sel],thB[sel]);e1,e2=v[FS[:,1]]-v[FS[:,0]],v[FS[:,2]]-v[FS[:,0]];ux=nz(e1);uy=nz(e2-(e2*ux).sum(-1,keepdims=True)*ux);a11=(e1*ux).sum(-1);a12=(e2*ux).sum(-1);a22=(e2*uy).sum(-1)
    E1=P[:,re[:,1]]-P[:,re[:,0]];E2=P[:,re[:,2]]-P[:,re[:,0]];f1=E1/a11[None,:,None];f2=(E2-f1*a12[None,:,None])/a22[None,:,None];c11,c22,c12=(f1*f1).sum(-1),(f2*f2).sum(-1),(f1*f2).sum(-1);s1=np.sqrt((c11+c22)/2+np.sqrt(((c11-c22)/2)**2+c12**2));ar=a11*a22
    pc=(ar*TOR*(s1>1.75)).sum(1)/(ar*TOR).sum()*100;pj=(ar*~TOR*(s1>2.6)).sum(1)/(ar*~TOR).sum()*100;info['stretch%']=[round(float(pc.max()),2),round(float(pj.max()),2)];mm=np.zeros(n,bool)
    for i,q,w in zip(sel,pc,pj): mm[i:i+3]|=(q>LIM['stretch'])|(w>LIM['stretch_joint'])
    shot['_s1']=(sel,s1,ar);bad('stretch',mm,max(pc.max(),pj.max()),2)
    dl=np.max([np.abs(np.linalg.norm(jt[a]-jt[b_],axis=1)/np.linalg.norm(J[a]-J[b_])-1) for a,b_ in(('shR','elR'),('elR','wrR'),('shL','elL'),('elL','wrL'),('knR','anR'),('knL','anL'))],0)*100;info['limb%']=round(float(dl.max()),2);bad('limb',dl>1.,dl.max())
    # alive: head and hands never stop completely for more than a second, the weight stays over the feet, the face stays in the picture
    mv_=np.max([np.linalg.norm(np.diff(jt[k],axis=0,prepend=jt[k][:1]),axis=1)*60 for k in('hd','wrR','wrL')],0);w=np.array([mv_[i:i+60].max() for i in range(max(1,n-60))]) if n>70 else np.array([9.]);bad('freeze',w<LIM['freeze'],w.min())
    st=(low['R']<1.5)&(low['L']<1.5);c=wp(0)*.45+wp(2)*.55;fL,fR=jt['anL'],jt['anR'];e=(fL-fR)*[1,0,1];tt=np.clip((((c-fR)*[1,0,1])*e).sum(-1)/np.maximum((e*e).sum(-1),1e-6),0,1);q=np.linalg.norm((c-fR-e*tt[:,None])*[1,0,1],axis=1);info['balance']=round(float(q[st].max()),1) if st.any() else None
    if not shot['air']: bad('balance',st&(q>LIM['balance']),q[st].max() if st.any() else 0,6,True)
    # inside the picture
    vp=g('vp').reshape(n,4,4).transpose(0,2,1)
    def pr(x): y=np.einsum('nij,nj->ni',vp,np.c_[x,np.ones(n)]);return y[...,:2]/y[...,3:]
    hd_=lambda q:np.einsum('nij,j->ni',R[:,3],V(*q)-J['hd'])+wp(3);c4=[pr(hd_(q)) for q in((0,2,0),(-30,-35,5),(30,-35,5),(0,-76,20))];q=np.max([np.abs(c) for c in c4],0);tall=W*1.4<Hh
    bad('face',(q[:,0]>.98)|(q[:,1]>.99)|((c4[0][:,1]>.90) if tall else False),q.max(),3)   # in a reel the top of the picture is under the app's buttons
    for S in'RL':   # a hand that is up and talking stays in the picture, to the fingertips
        up=np.einsum('nji,nj->ni',R[:,2],jt['wr'+S]-wp(2))[:,1]>-34;q=np.max([np.abs(pr(info['hj'][S][:,HB[S][0].index(k)])).max(1) for k in('index-finger-tip','middle-finger-tip','pinky-finger-tip','thumb-tip')],0);bad('hands',up&(q>1.),q[up].max() if up.any() else 0,5)
    # the objects beside him: whole in the picture, never on his face, never inside him
    ob=[p.get('ob') or [] for p in Pr]
    if any(ob):
        mo,mf,mi=[np.zeros(n,bool) for _ in range(3)];w1=w2=0;w3=99.;fc=hd_((0,-38,10))
        for i in range(n):
            for x,y,z,s_,size,held in ob[i]:
                if s_<size*.8: continue
                h=vp[i]@[x,y,z,1.];a=np.abs(h[:2]/h[3])+s_*.6*np.linalg.norm(vp[i,:2,:3],axis=1)/h[3];mo[i]|=a.max()>1.;w1=max(w1,a.max())
                f=vp[i]@[*fc[i],1.];d=np.abs(h[:2]/h[3]-f[:2]/f[3])/np.linalg.norm(vp[i,:2,:3],axis=1)*f[3];o=max(0.,(s_*.5+30-d[0])/30)*max(0.,(s_*.5+38-d[1])/38);mf[i]|=o>.12;w2=max(w2,o)
                q=body_d({k:(a_[i:i+1],b_,c_[i:i+1]) for k,(a_,b_,c_) in Bn.items()},np.array([[[x,y,z]]],float));q=min(q['jacket'][0,0],q['head'][0,0],q['legs'][0,0])-s_*.42;mi[i]|=q<-4;w3=min(w3,q)
        info['obj']=[round(float(w1),2),round(float(w2),2),round(float(w3),1)];bad('obj',mo,w1,4);bad('obj_face',mf,w2,3);bad('obj_in',mi,-w3,2)
    # the floor line sits where the camera says it is
    if 'hy' in Pr[0]:
        A_=np.stack([vp[:,0,:3],vp[:,1,:3],vp[:,3,:3]],1);cp=-np.einsum('nij,nj->ni',np.linalg.inv(A_),np.stack([vp[:,0,3],vp[:,1,3],vp[:,3,3]],1));f=vp[:,3,:3]*[1,0,1];far=cp+nz(f)*45000;far[:,1]=GY;q=np.abs(pr(far)[:,1]-g('hy'));info['bg']=round(float(q.max()),3);bad('bg',q>.08,q.max(),1)
    info.pop('hj');return out,info
def run(ids,W=540,Hh=960,verbose=True):
    sh=moves.build(ids);p=moves.Player(W,Hh,sh,64);res={}
    for s,(nm,at,n) in zip(sh,p.info):
        o,i=check(s,p.probe(range(at,at+n)),W,Hh);res[nm]=dict(errors=[e for e in o if not e['warn']],warnings=[e for e in o if e['warn']],info=i)
        if verbose:
            print(('FAIL ' if res[nm]['errors'] else 'PASS '),nm,n,'frames',json.dumps(i,ensure_ascii=False))
            for e in o: print('     ','!' if not e['warn'] else '~',e['rule'],e['text'],'worst',e['worst'],'at',[f'{a/60:.2f}-{b/60:.2f}s' for a,b in e['frames'][:4]],'' if len(e['frames'])<5 else f"+{len(e['frames'])-4}")
    p.close();return res
if __name__=='__main__':
    ids=list(moves.MOVES) if len(sys.argv)<2 or sys.argv[1]=='all' else sys.argv[1].split(',');W,Hh=map(int,(sys.argv[2] if len(sys.argv)>2 else '1080x1920').lower().split('x'));k=540/min(W,Hh)
    r=run(ids,round(W*k),round(Hh*k));bad=[k for k in r if r[k]['errors']];json.dump(dict(size=f'{W}x{Hh}',moves=r),open(ROOT+f'check_report_{W}x{Hh}.json','w'),ensure_ascii=False,indent=1)
    print('RESULT:',f'{len(r)-len(bad)} of {len(r)} moves pass at {W}x{Hh}','' if not bad else 'fix: '+', '.join(bad));sys.exit(1 if bad else 0)
