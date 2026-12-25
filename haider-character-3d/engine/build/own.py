# The user's own character, from pictures to a model with bones. Read references/own-character.md first.
#   python3 build/own.py cut   measure.json     cut the views and the faces out of the sheet, enlarge them  -> work/
#   python3 build/own.py body  measure.json     body, bones, clothes                                       -> characters/me/
#   python3 build/own.py face  measure.json     expressions and the head picture                           -> characters/me/
#   then: python3 setup.py card.txt
# measure.json holds every number that belongs to one character. measure.example.json is a finished one: measure yours, do not reuse it.
import sys,os,json,base64,cv2,numpy as np
from scipy import ndimage as nd
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';OUT=HERE+'characters/me/';W_=HERE+'work/';os.makedirs(OUT,exist_ok=True);os.makedirs(W_,exist_ok=True)
cmd,MF=sys.argv[1],sys.argv[2];M=json.load(open(MF));DIR=os.path.dirname(os.path.abspath(MF))+'/'
def pic(k): return cv2.imread(DIR+M['pictures'][k])
def throat(a):   # the picture has the beard and its shadow painted on the throat. When the head turns they stay behind like a dark band: one clean skin colour there, darker towards the jaw in the same way as the neck itself (rig.js)
    a=a.astype(np.float32);h,w=a.shape[:2];yy,xx=np.indices((h,w));u=xx/4-142;y=yy/4-16
    base=np.median(np.median(a[int((79+16)*4):int((84+16)*4)],0)[np.abs(np.arange(w)/4-142)<9],0);s=np.clip((y-66)/20,0,1);s=s*s*(3-2*s);fill=base*(.62+.38*s)[...,None]
    k=np.clip((17.5-np.abs(u))/4,0,1)*np.clip((87-y)/6,0,1)*np.clip((y-48)/4,0,1);k=cv2.GaussianBlur(k.astype(np.float32),(0,0),3)[...,None];return np.clip(a*(1-k)+fill*k,0,255).astype(np.uint8)
def green(a): a=a.astype(int);return a[...,1]-np.maximum(a[...,0],a[...,2])      # how much more green than anything else: the background
def bigger(q,k=4):   # sharp enlargement if the network's file is there (Real-ESRGAN x4plus, BSD-3), else a plain one
    p=os.environ.get('ESRGAN',HERE+'RealESRGAN_x4plus.pth')
    if not os.path.exists(p): return cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4)
    import torch,torch.nn as nn,torch.nn.functional as F
    if not hasattr(bigger,'n'):
        class RDB(nn.Module):
            def __init__(s,n=64,g=32):
                super().__init__();[setattr(s,f'conv{i+1}',nn.Conv2d(n+i*g,g if i<4 else n,3,1,1)) for i in range(5)]
            def forward(s,x):
                f=[x]
                for i in range(4): f.append(F.leaky_relu(getattr(s,f'conv{i+1}')(torch.cat(f,1)),.2))
                return s.conv5(torch.cat(f,1))*.2+x
        class RRDB(nn.Module):
            def __init__(s): super().__init__();s.rdb1=RDB();s.rdb2=RDB();s.rdb3=RDB()
            def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*.2+x
        class Net(nn.Module):
            def __init__(s):
                super().__init__();s.conv_first=nn.Conv2d(3,64,3,1,1);s.body=nn.Sequential(*[RRDB() for _ in range(23)]);[setattr(s,q,nn.Conv2d(64,c,3,1,1)) for q,c in(('conv_body',64),('conv_up1',64),('conv_up2',64),('conv_hr',64),('conv_last',3))]
            def forward(s,x):
                a=lambda t:F.leaky_relu(t,.2);f=s.conv_first(x);f=f+s.conv_body(s.body(f));f=a(s.conv_up1(F.interpolate(f,scale_factor=2)));f=a(s.conv_up2(F.interpolate(f,scale_factor=2)));return s.conv_last(a(s.conv_hr(f)))
        n=Net();sd=torch.load(p,map_location='cpu',weights_only=True);n.load_state_dict(sd.get('params_ema',sd.get('params')));bigger.n=n.eval()
    with torch.inference_mode(): return (bigger.n(torch.from_numpy(q[...,::-1].astype(np.float32).copy()/255).permute(2,0,1)[None])[0].permute(1,2,0).numpy().clip(0,1)*255+.5).astype(np.uint8)[...,::-1]
if cmd=='cut':
    a=pic('body');P=16
    for k,(x,y,w,h) in M['views'].items():     # every view is cut to exactly 392 rows: from the top of the hair to the sole
        s=392/h;q=a[max(0,y-P):y+h+P,max(0,x-P):x+w+P];q=q if h==392 else cv2.resize(q,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC);cv2.imwrite(W_+f'u_{k}.png',bigger(q));print(k,q.shape,flush=True)
    for k,(p,x,y,w,h) in M['faces'].items(): cv2.imwrite(W_+f'f_{k}.png',bigger(pic(p)[y:y+h,x:x+w]));print(k,flush=True)
if cmd=='body':
    from skimage.measure import marching_cubes
    a=pic('body');m=green(a)<70
    def vw(k): x,y,w,h=M['views'][k];q=m[y:y+h,x:x+w];return q if h==392 else cv2.resize(q.astype(np.uint8),(round(w*392/h),392),interpolation=cv2.INTER_AREA)>0
    F=vw('front');L=vw('left');cxF,cxL=M['middle']['front'],M['middle']['left'];JN=M['joints'];B_=M['body']
    Y=np.arange(392);sm=lambda v,s=1.6:nd.gaussian_filter1d(np.array(v,float),s,mode='nearest')
    def rng(r): i=np.where(r)[0];return (i.min(),i.max()) if len(i) else (np.nan,np.nan)
    zf=np.array([cxL-rng(L[y])[0] for y in Y],float);zb=np.array([cxL-rng(L[y])[1] for y in Y],float);fw=np.array([(rng(F[y])[1]-rng(F[y])[0]+1)/2 for y in Y],float)
    ip=lambda y,p:np.interp(y,[q[0] for q in p],[q[1] for q in p])
    g=float(os.environ.get('G',1.0));X=np.arange(-132,132+g,g);Yv=np.arange(-6,398,g);Z=np.arange(-54,56,g);D=np.full((len(Yv),len(X),len(Z)),30.,np.float32);P={}
    smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1))
    def loft(name,y0,y1,xc,hw,z0,z1,p=2.2,cap=3.,cap0=None):   # superellipse stack, rounded at both ends
        E=np.full_like(D,30.)
        for i,y in enumerate(Yv):
            if y<y0-8 or y>y1+8: continue
            q=np.clip(y,y0,y1);w,c,a_,b_=hw(q),xc(q),z0(q),z1(q);w=max(w,1.2);h=max((b_-a_)/2,1.2);zc=(a_+b_)/2
            r=(np.abs((X[:,None]-c)/w)**p+np.abs((Z[None]-zc)/h)**p)**(1/p);d=(r-1)*min(w,h);o=max(y0-y,y-y1);cap_=cap0 if (cap0 and y<(y0+y1)/2) else cap;E[i]=np.maximum(d,o) if cap==0 else np.where(o>-cap_,np.sqrt(np.maximum(d+cap_,0)**2+max(o+cap_,0)**2)-cap_,d)
        P[name]=E;return E
    def tube(name,A,B,ra,rb,zs=1.):
        A,B=np.array(A,float),np.array(B,float);yy,xx,zz=np.meshgrid(Yv,X,Z,indexing='ij');e=B-A;q=np.stack([xx-A[0],yy-A[1],(zz-A[2])/zs],-1);t=np.clip((q@e)/(e@e),0,1);E=np.linalg.norm(q-t[...,None]*e,axis=-1)-(ra+(rb-ra)*t);P[name]=np.where(name in P,np.minimum(P.get(name,E),E),E).astype(np.float32) if name in P else E.astype(np.float32);return E
    # head: profile from the side view, the nose kept as a narrow ridge
    base=B_['head_front']
    jaw=B_['head_half_width']
    hb=B_['head_back']
    H=loft('head',0,74.5,lambda y:0.,lambda y:ip(y,jaw),lambda y:ip(y,hb),lambda y:ip(y,base),2.25,2.)
    yy,xx,zz=np.meshgrid(Yv,X,Z,indexing='ij')
    for q,(ny,nz,r) in enumerate(((36,29.5,3.),(41,31.5,3.4),(46,33.,3.9))): H=smin(H,np.sqrt((xx/1.05)**2+((yy-ny)/1.3)**2+(zz-nz)**2)-r,3.)
    H=smin(H,np.sqrt((xx/1.6)**2+((yy-47.5))**2+(zz-31)**2)-3.6,3.)
    for s in (-1,1): H=smin(H,(np.sqrt(((xx-s*25.)/3.4)**2+((yy-41)/8)**2+((zz+1)/5.4)**2)-1)*3.4,2.)
    P['head']=H.astype(np.float32)
    loft('neck',54,104,lambda y:0.,lambda y:13.5,lambda y:-15.,lambda y:13.,2.)
    o_=B_['hood'];loft('hood',*o_['rows'],lambda y:0.,lambda y:ip(y,o_['half_width']),lambda y:ip(y,o_['back']),lambda y:ip(y,o_['front']),2.4,4.)
    q_t=B_['torso'];loft('torso',*q_t['rows'],lambda y:0.,lambda y:ip(y,q_t['half_width']),lambda y:ip(y,q_t['back']),lambda y:ip(y,q_t['front']),2.7,3.)
    for s,n in ((-1,'aR'),(1,'aL')): tube(n,(s*49,107,-1),(s*79,153,1),18.6,15.4);tube(n,(s*79,153,1),(s*107,196,3),15.4,11.4)
    sg=[[],[]]
    for y in range(214,392):
        r=F[y];i=np.where(np.diff(np.r_[0,r.astype(int),0]))[0]
        b=[(int(i[k])-cxF,int(i[k+1])-1-cxF) for k in range(0,len(i),2) if i[k+1]-i[k]>8];b=[q for q in b if abs(sum(q)/2)<70]
        if len(b)==1: q=b[0];b=[(q[0],-1),(1,q[1])]
        b=sorted(b)[:2];[sg[k].append((y,(b[k][0]+b[k][1])/2,(b[k][1]-b[k][0]+1)/2)) for k in range(2)]
    for k,n in ((0,'lR'),(1,'lL')):
        t=np.array(sg[k]);c=sm(t[:,1],2);w=sm(t[:,2],2);z0=sm(zb,2);z1=sm(zf,2)
        cc=lambda y,t=t,c=c:np.interp(y,t[:,0],c);ww=lambda y,t=t,w=w:np.interp(y,t[:,0],w)
        A=loft(n,196,372,cc,ww,lambda y:np.interp(max(y,226),Y,z0),lambda y:np.interp(min(max(y,226),366),Y,z1),2.3,3.,17.).copy()
        B=loft(n+'s',366,391.5,cc,lambda y,t=t:np.interp(y,t[:,0],t[:,2]),lambda y:-22.5,lambda y:ip(y,[(366,14),(370,20),(376,32),(382,41),(387,46),(391.5,46)]),2.7,2.5);P[n]=smin(A,B,2.);del P[n+'s']
    loft('pelvis',182,240,lambda y:0.,lambda y:ip(y,[(182,42),(214,43.5),(226,42),(240,34)]),lambda y:-22.,lambda y:27.5,2.5,13.)
    b=smin(P['torso'],P['hood'],3.);b=smin(b,smin(P['aR'],P['aL'],1.),5.);hd_=P['head']
    # hair: raised locks on top instead of a smooth cap
    hy=1-np.clip((yy-10)/16,0,1);sw=(xx*.94-zz*.34+3.*np.sin(zz*.16))/10.5;fr=sw-np.floor(sw);lock=(fr**1.5)*np.clip((1-fr)/.12,0,1);sw2=(zz*.9+xx*.42)/13.;f2=sw2-np.floor(sw2);hd_=hd_-(3.6*lock*np.clip(.55+.02*zz,.25,1)+1.3*f2*np.clip((1-f2)/.2,0,1)-1.1)*hy*(np.abs(xx)<34)
    def mesh(b):
        b=nd.gaussian_filter(b.astype(np.float32),.8/g);v,f,_,_=marching_cubes(b,0,spacing=(g,g,g));v=v[:,[1,0,2]]+np.array([X[0],Yv[0],Z[0]]);gr=np.gradient(b);ix=((v-np.array([X[0],Yv[0],Z[0]]))/g)[:,[1,0,2]].T;n=np.stack([nd.map_coordinates(gr[k],ix,order=1) for k in (1,0,2)],1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        if (c*n[f[:,0]]).sum(1).mean()<0:f=f[:,::-1]
        return v,n,f
    MS=[mesh(q) for q in (b,P['pelvis'],P['lR'],P['lL'],hd_,P['neck'])];pid=np.concatenate([np.full(len(q[0]),i) for i,q in enumerate(MS)]);of=np.cumsum([0]+[len(q[0]) for q in MS]);v=np.concatenate([q[0] for q in MS]);n=np.concatenate([q[1] for q in MS]);f=np.concatenate([q[2]+of[i] for i,q in enumerate(MS)]);ix=((v-np.array([X[0],Yv[0],Z[0]]))/g)[:,[1,0,2]].T
    ss=lambda a_,b_,x:(lambda t:t*t*(3-2*t))(np.clip((x-a_)/(b_-a_),0,1))
    q3=max(1,int(round(3/g)));np.savez_compressed(OUT+'sdf.npz',o=np.array([X[0],Yv[0],Z[0]]),h=g*q3,T=np.minimum(P['torso'],P['hood'])[::q3,::q3,::q3].astype('<f2'),H=P['head'][::q3,::q3,::q3].astype('<f2'),LR=P['lR'][::q3,::q3,::q3].astype('<f2'),LL=P['lL'][::q3,::q3,::q3].astype('<f2'))
    S=lambda k:nd.map_coordinates(P[k],ix,order=1,mode='nearest');ss=lambda a_,b_,x:(lambda t:t*t*(3-2*t))(np.clip((x-a_)/(b_-a_),0,1))
    # bones: 0 pelvis 1 spine 2 chest 3 head 4 upR 5 foR 6 upL 7 foL 8 thR 9 shR 10 ftR 11 thL 12 shL 13 ftL
    W=np.zeros((len(v),14));y=v[:,1];ds={k:S(k) for k in P};body=np.minimum(ds['torso'],ds['hood'])
    pel=ss(150,205,y);che=1-ss(108,165,y);T=np.zeros_like(W);T[:,0]=pel;T[:,2]=che;T[:,1]=np.clip(1-pel-che,0,1)
    W+=T
    for k,u,fo,s in (('aR',4,5,-1),('aL',6,7,1)):
        A0,E0,C0=np.array([s*49,107]),np.array([s*79,153]),np.array([s*107,196]);d1=(E0-A0)/np.linalg.norm(E0-A0);t=(v[:,:2]-A0)@d1;w=ss(-15,27,t)*np.clip(ss(5,-4,ds[k]-body),0,1)*(v[:,0]*s>20);w=np.where((y>132)&(v[:,0]*s>62),1,w);w=np.where(y>232,0,w);e=ss(-13,13,(v[:,:2]-E0)@((C0-A0)/np.linalg.norm(C0-A0)))
        W*=(1-w)[:,None];W[:,u]+=w*(1-e);W[:,fo]+=w*e
    W[pid==1]=0;W[pid==1,0]=1
    for q,th in ((2,8),(3,11)):
        k=pid==q;kn=ss(290,318,y);an=ss(368,378,y);W[k]=0;W[k,th]=(1-kn)[k];W[k,th+1]=(kn*(1-an))[k];W[k,th+2]=(kn*an)[k]
    k=pid==4;W[k]=0;W[k,3]=1;k=pid==5;W[k]=0;q_=ss(94,66,y);W[k,3]=q_[k];W[k,2]=(1-q_)[k]
    W/=W.sum(1,keepdims=True);top=np.argsort(-W,1)[:,:4];tw=np.take_along_axis(W,top,1);tw/=tw.sum(1,keepdims=True)
    part=np.select([pid==4,pid==5,pid>0],[1.,.4,2.],0.);e=lambda q,t:base64.b64encode(np.ascontiguousarray(q).astype(t).tobytes()).decode()
    np.savez_compressed(OUT+'body.npz',v=np.round(v*64).astype('<i2'),n=np.round(n*127).astype('i1'),j=top.astype('u1'),w=np.round(tw*255).astype('u1'),p=np.round(part*10).astype('u1'),f=np.diff(f.reshape(-1).astype('<i4'),prepend=0).astype('<i4'));json.dump(JN,open(OUT+'joints.json','w'));print('points',len(v),'triangles',len(f))
    # view textures: hand erased from the side views, colour carried past the outline
    def tex(k,out,hand=None):
        t=cv2.imread(W_+f'u_{k}.png').astype(np.float32);ex=t[...,1]-np.maximum(t[...,0],t[...,2]);mk=cv2.erode((ex<18).astype(np.uint8),np.ones((9,9)))>0
        if hand:
            x0,x1,y0,y1=0,0,800,1060;hs=cv2.cvtColor(t.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2HSV);sk=(t[...,2]-t[...,0]>38)&(np.indices(ex.shape)[0]>y0)&(np.indices(ex.shape)[0]<y1);mk&=~(cv2.dilate(sk.astype(np.uint8),np.ones((17,17)))>0)
        i=nd.distance_transform_edt(~mk,return_distances=False,return_indices=True)
        if hand:   # fill along the row so jacket stays jacket and denim stays denim
            q=cv2.dilate(sk.astype(np.uint8),np.ones((17,17)))>0
            for r in np.where(q.any(1))[0]:
                g_=np.where(mk[r])[0]
                if len(g_): c_=np.where(q[r])[0];i[1][r,c_]=g_[np.abs(g_[None]-c_[:,None]).argmin(1)];i[0][r,c_]=r
        o=t[i[0],i[1]]
        if hand:
            yy_,xx_=np.where(sk);x0_,x1_=xx_.min()-26,xx_.max()+26;y0_,y1_=yy_.min()-34,yy_.max()+14;q=np.zeros(o.shape[:2],np.uint8);q[y0_:y1_,max(0,x0_):x1_]=255;hem=(213+16)*4;o8=o.clip(0,255).astype(np.uint8);up=o8.copy();src=up[y0_-60:y0_-4,max(0,x0_):x1_];hh=hem-y0_;rep=np.vstack([src[::-1],src]*8)[:hh];up[y0_:hem,max(0,x0_):x1_]=rep;dn=up;s2_=dn[y1_+4:y1_+70,max(0,x0_):x1_];hh=y1_-hem-10;dn[hem+10:y1_,max(0,x0_):x1_]=np.vstack([s2_,s2_[::-1]]*8)[:hh];qb=cv2.GaussianBlur(q,(0,0),7)[...,None]/255.;o=o*(1-qb)+cv2.GaussianBlur(dn,(0,0),1.5)*qb
        cv2.imwrite(OUT+out,o.clip(0,255).astype(np.uint8),[1,93]);print(k,o.shape)
    tex('front','t_front.jpg');tex('back','t_back.jpg');tex('left','t_left.jpg',True);tex('right','t_right.jpg',True)

if cmd=='face':
    # 1. landmarks of every expression (MediaPipe face landmarker)
    import mediapipe as mp
    from mediapipe.tasks import python as P
    from mediapipe.tasks.python import vision as V
    o=V.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_path=os.environ.get('FACE_MODEL',HERE+'face_landmarker.task')),output_face_blendshapes=True,num_faces=1,min_face_detection_confidence=.2,min_face_presence_confidence=.2)
    d=V.FaceLandmarker.create_from_options(o);R={}
    tf=cv2.imread(OUT+'t_front.jpg');H=tf[0:470,(284*2-240):(284*2+240)];cv2.imwrite(W_+'f_body.png',cv2.resize(H,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_CUBIC))
    vs=[]
    for k in ('body','neutral','ah','ee','oh','smile','shut','wow'):
        a=cv2.imread(W_+f'f_{k}.png');h,w=a.shape[:2];S=max(h,w)+240;q=np.full((S,S,3),190,np.uint8);oy,ox=(S-h)//2,(S-w)//2;q[oy:oy+h,ox:ox+w]=a;g=q.astype(int);q[(g[...,1]-np.maximum(g[...,0],g[...,2]))>60]=190
        r=d.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=q[...,::-1].copy()))
        if not r.face_landmarks: print(k,'no face');continue
        L=np.array([[p.x*S-ox,p.y*S-oy,p.z*S] for p in r.face_landmarks[0]]);R[k]=L.tolist();b={c.category_name:round(c.score,2) for c in r.face_blendshapes[0]};print(k,a.shape,len(L),'jawOpen',b['jawOpen'],'blink',b['eyeBlinkLeft'],b['eyeBlinkRight'],'smile',b['mouthSmileLeft'],'chin',L[152].round(1),'lips',L[13].round(1),L[14].round(1))
        v=a.copy()
        for i,p in enumerate(L): cv2.circle(v,(int(p[0]),int(p[1])),2,(255,60,255) if i<468 else (0,255,255),-1)
        for i in (13,14,78,308,152,159,145,386,374,10,234,454): cv2.circle(v,(int(L[i][0]),int(L[i][1])),4,(0,0,255),-1)
        vs.append(cv2.resize(v,(460,int(460*h/w)))[:460])
    json.dump(R,open(W_+'lm.json','w'));vs=[np.vstack([x,np.zeros((460-x.shape[0],460,3),np.uint8)]) for x in vs];cv2.imwrite(W_+'landmarks.png',np.vstack([np.hstack(vs[:4]),np.hstack(vs[4:8])]))

    # 2. the same 478 points in every expression, so that faces can flow into each other
    from scipy.spatial import Delaunay
    R={k:np.array(v) for k,v in json.load(open(W_+'lm.json')).items()}
    def sim(A,B):   # similarity A->B, 2D
        ma,mb=A.mean(0),B.mean(0);a,b=A-ma,B-mb;H=a.T@b;U,S,Vt=np.linalg.svd(H);d=np.sign(np.linalg.det(Vt.T@U.T));D=np.diag([1,d]);Q=Vt.T@D@U.T;s=(S*np.diag(D)).sum()/(a**2).sum();return s,Q,mb-s*Q@ma
    ap=lambda T,P:(T[0]*(T[1]@P.T)).T+T[2]
    B=R['body'][:,:2]/1.5;B=np.stack([(328+B[:,0])/4-142,B[:,1]/4-16],1)     # head units, y down
    T0=sim(R['neutral'][:468,:2],B[:468]);L0=ap(T0,R['neutral'][:,:2]);print('neutral->body scale',round(T0[0],4),'rms',np.sqrt(((L0-B)[:468]**2).sum(1).mean()).round(2))
    st=[10,151,9,8,168,6,197,195,5,4,1,2,67,297,109,338,103,332,54,284,21,251,162,389,127,356,234,454,93,323]
    K=['neutral','ah','ee','oh','smile','shut','wow'];L={'neutral':L0};TT={'neutral':T0}
    for k in K[1:]:
        T=sim(R[k][st,:2],L0[st]);L[k]=ap(T,R[k][:,:2]);TT[k]=T;print(k,'scale',round(T[0],4),'stable rms',np.sqrt(((L[k]-L0)[st]**2).sum(1).mean()).round(2),'chin',(L[k][152]-L0[152]).round(2),'brow',(L[k][105]-L0[105]).round(2))
    A=L['ah'][:478].copy();tri=Delaunay(A).simplices
    def area(P,t): a,b,c=P[t[:,0]],P[t[:,1]],P[t[:,2]];u,w=b-a,c-a;return u[:,0]*w[:,1]-u[:,1]*w[:,0]
    s=np.sign(area(A,tri));tri[s<0]=tri[s<0][:,[0,2,1]]
    for k in K: print(k,'folded',int((area(L[k],tri)<-.02).sum()),'of',len(tri))
    oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
    al=np.ones(478);al[oval]=0
    cy=L0[:,1];nose=L0[2,1];low=np.clip((cy-(nose-5.5))/6.,0,1);low=low*low*(3-2*low)
    inner=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95];isin=np.isin(tri,inner).all(1);print('mouth cavity tris',isin.sum())
    e=lambda a,t:base64.b64encode(np.ascontiguousarray(a).astype(t).tobytes()).decode();sz={k:cv2.imread(W_+f'f_{k}.png').shape for k in K}
    uv={k:np.stack([R[k][:,0]/sz[k][1],1-R[k][:,1]/sz[k][0]],1) for k in K}
    for k in K:   # spill-free colours, saved for the renderer
        a=cv2.imread(W_+f'f_{k}.png').astype(np.float32);mx=np.maximum(a[...,0],a[...,2]);g=a[...,1]-mx>14;m=(~cv2.dilate(g.astype(np.uint8),np.ones((7,7))).astype(bool))
        from scipy import ndimage as nd
        i=nd.distance_transform_edt(~m,return_distances=False,return_indices=True);a=a[i[0],i[1]];a[...,1]=np.minimum(a[...,1],np.maximum(a[...,0],a[...,2]));cv2.imwrite(OUT+f'face_{k}.jpg',a.clip(0,255).astype(np.uint8),[1,95])
    # static head picture: neutral close-up brought into head units (x -64..64, y -16..112), alpha where it is really head
    S=1024;M=np.array([[1,0,64],[0,1,16.]])*S/128;s,Q,t=T0;W=np.zeros((2,3));W[:,:2]=S/128*s*Q;W[:,2]=S/128*(t+np.array([64,16]))
    h=cv2.warpAffine(cv2.imread(OUT+'face_neutral.jpg'),W,(S,S),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE);cv2.imwrite(OUT+'head0.jpg',h,[1,94])
    json.dump(dict(K=K,n=478,tri=e(tri,'<u4'),L={k:e(L[k],'<f4') for k in K},uv={k:e(uv[k],'<f4') for k in K},al=e(al,'<f4'),low=e(low,'<f4'),chin={k:float(L[k][152,1]-L0[152,1]) for k in K},chinw={k:float((L[k][361,0]-L[k][132,0])/(L0[361,0]-L0[132,0])) for k in K}),open(OUT+'face.json','w'))
    # body textures with the head taken out, so the hood never borrows skin or hair
    for k in ('front','back','left','right'):
        a=cv2.imread(OUT+f't_{k}.jpg');f=a.astype(int);y,x=np.indices(f.shape[:2]);b_,g_,r_=f[...,0],f[...,1],f[...,2];navy=(b_>r_+3)&(np.maximum(b_,r_)<150)
        top=y<(100+16)*4;keep=navy|~top
        if k=='front': keep|=(np.abs(x/4-142)<19)&(y>(71+16)*4)
        keep=cv2.erode(keep.astype(np.uint8),np.ones((5,5)))>0;keep|=(y>(100+16)*4+8)
        if k in('front','back'): sk=(r_-b_>30)&(y>(176+16)*4)&(y<(262+16)*4)&(np.abs(x-a.shape[1]/2)>62*4);keep&=~(cv2.dilate(sk.astype(np.uint8),np.ones((25,25)))>0)
        i=nd.distance_transform_edt(~keep,return_distances=False,return_indices=True);o=a[i[0],i[1]];bl=cv2.GaussianBlur(o,(0,0),7);w=cv2.GaussianBlur((~keep).astype(np.float32),(0,0),2)[...,None];cv2.imwrite(OUT+f'b_{k}.jpg',(o*(1-w)+bl*w).astype(np.uint8),[1,93])
    cv2.imwrite(OUT+'b_front.jpg',throat(cv2.imread(OUT+'b_front.jpg')),[1,94])
    print('hands in front?',[cv2.imread(OUT+f'b_{k}.jpg').shape for k in ('front','back')])
    v=[cv2.resize(cv2.imread(OUT+f'b_{k}.jpg')[:900],None,fx=.5,fy=.5) for k in ('front','back','left','right')]+[cv2.resize(h,(450,450))];cv2.imwrite(W_+'clothes.png',np.hstack(v))

    j=np.median(cv2.imread(OUT+'b_front.jpg')[(110+16)*4:(200+16)*4,(142-42)*4:(142-24)*4].reshape(-1,3),0);json.dump(dict(name='me',wear='#%02X%02X%02X'%tuple(int(q) for q in j[::-1])),open(OUT+'character.json','w'))   # the colour of the jacket: palette.stage keeps the wall behind it different
