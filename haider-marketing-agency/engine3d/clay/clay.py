"""Clay 3D engine: every 2D shape or Arabic word becomes a real, lit, glossy 3D object. See README.md.
Fonts: set CLAY_FONTS to a folder of identity fonts (default: this skill's assets/fonts). Colours below are samples; take them from the identity card."""
import ctypes, math, numpy as np, cv2, os
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
import subprocess, tempfile, hashlib
def _load():
    """compile clay.c once per machine into the temp folder (needs gcc)"""
    src=HERE+'/clay.c'; tag=hashlib.md5(open(src,'rb').read()).hexdigest()[:8]; so=os.path.join(tempfile.gettempdir(),f'clay_{tag}.so')
    if not os.path.exists(so):
        tmp=f'{so}.{os.getpid()}'; subprocess.run(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC','-o',tmp,src,'-lm'],check=True); os.replace(tmp,so)
    return ctypes.CDLL(so)
L=_load(); fp=ctypes.POINTER(ctypes.c_float)
def _p(a): return a.ctypes.data_as(fp)
FD=os.environ.get('CLAY_FONTS',os.path.join(HERE,'../../assets/fonts'))+'/'
FAMILY=os.environ.get('CLAY_FAMILY','Almarai')
INK=(15,18,48); PRI=(106,61,255); CYA=(25,211,255); AMB=(255,176,32); WH=(250,251,255); RED=(255,84,112); GRN=(43,212,160); BGc=(242,245,255)
_fc={}
def F(size,w='ExtraBold'):
    k=(int(size),w)
    if k not in _fc: _fc[k]=ImageFont.truetype(FD+f'{FAMILY}-{w}.ttf',int(size),layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def isl(s): return not any('\u0600'<=c<='\u06ff' for c in s)
def tsize(s,f):
    d='ltr' if isl(s) else 'rtl'; return f.getbbox(s,direction=d,language='en' if d=='ltr' else 'ar')
def dtext(d,xy,s,f,fill,anchor='mm'):
    di='ltr' if isl(s) else 'rtl'; b=f.getbbox(s,direction=di,language='en' if di=='ltr' else 'ar')
    x=xy[0]-(b[0]+b[2])/2; y=xy[1]-(b[1]+b[3])/2 if anchor=='mm' else xy[1]
    d.text((x,y),s,font=f,fill=fill,direction=di,language='en' if di=='ltr' else 'ar')
NT=[0]; NA=[0]; TEX={}; ALB={}
def reg_sdf(mask,upp,pad=0):
    """mask: L image (hi-res). upp: local units per mask px. returns (id,hw,hh)"""
    m=np.array(mask); m=cv2.copyMakeBorder(m,24,24,24,24,cv2.BORDER_CONSTANT,value=0)
    b=(m>127).astype(np.uint8)
    d=(cv2.distanceTransform(1-b,cv2.DIST_L2,5)-cv2.distanceTransform(b,cv2.DIST_L2,5)).astype(np.float32)
    d+= -np.where((m>8)&(m<247),(m.astype(np.float32)/255-.5)*.6,0)
    d=cv2.GaussianBlur(d,(0,0),1.6)*upp
    h,w=d.shape; s=min(1,760/max(w,h)); ds=cv2.resize(d,(max(8,round(w*s)),max(8,round(h*s))),interpolation=cv2.INTER_AREA).astype(np.float32)
    i=NT[0]; NT[0]+=1; ds=np.ascontiguousarray(ds); L.set_tex(i,ds.shape[1],ds.shape[0],_p(ds)); return i,w*upp/2,h*upp/2
def reg_alb(im):
    a=np.array(im.convert('RGBA')).astype(np.float32)/255; a=cv2.copyMakeBorder(a,24,24,24,24,cv2.BORDER_CONSTANT,value=(0,0,0,0))
    a=np.ascontiguousarray(a); i=NA[0]; NA[0]+=1; L.set_alb(i,a.shape[1],a.shape[0],_p(a)); return i
class Obj:
    def __init__(s,tid,hw,hh,dep,rnd,col,side=None,gloss=1.0,alb=-1,tb=None):
        s.t=tid;s.hw=hw;s.hh=hh;s.dep=dep;s.rnd=rnd;s.col=col;s.side=side or tuple(c*.82 for c in col);s.gloss=gloss;s.alb=alb;s.tb=tid if tb is None else tb
        s.brad=math.sqrt(hw*hw+hh*hh+dep*dep)
def text3(s,h=1.0,col=PRI,side=None,dep=.17,rnd=.07,w='ExtraBold',box=None):
    f=F(300,w); b=tsize(s,f); W,H=b[2]-b[0]+8,b[3]-b[1]+8
    if box: W2,H2=int(box[0]*W),int(box[1]*H)
    else: W2,H2=W,H
    im=Image.new('L',(W2,H2),0); dtext(ImageDraw.Draw(im),(W2/2,H2/2),s,f,255)
    u=h/H; i,hw,hh=reg_sdf(im,u); return Obj(i,hw,hh,dep,rnd,col,side)
def morph_pair(sa,sb,h,col,dep=.17,rnd=.07,side=None):
    f=F(300); bs=[tsize(s,f) for s in (sa,sb)]; W=max(b[2]-b[0] for b in bs)+8; H=max(b[3]-b[1] for b in bs)+8; ids=[]
    for s in (sa,sb):
        im=Image.new('L',(W,H),0); dtext(ImageDraw.Draw(im),(W/2,H/2),s,f,255); i,hw,hh=reg_sdf(im,h/H); ids.append(i)
    return Obj(ids[0],hw,hh,dep,rnd,col,side,tb=ids[1])
SS=300 # px per unit for shapes
def shape(drawf,w,h,dep,rnd,col,side=None,gloss=1.0,printf=None,tbf=None):
    def mk(fn):
        im=Image.new('L',(int(w*SS*2),int(h*SS*2)),0); fn(ImageDraw.Draw(im),SS*2); im=im.resize((int(w*SS),int(h*SS)),Image.LANCZOS); return reg_sdf(im,1/SS)
    i,hw,hh=mk(drawf); tb=mk(tbf)[0] if tbf else None
    al=-1
    if printf: im=Image.new('RGBA',(int(w*SS),int(h*SS)),(0,0,0,0)); printf(ImageDraw.Draw(im),SS); al=reg_alb(im)
    return Obj(i,hw,hh,dep,rnd,col,side,gloss,al,tb)
def rr(w,h,r,pad=0):
    return lambda d,s: d.rounded_rectangle((pad*s,pad*s,(w-pad)*s,(h-pad)*s),r*s,fill=255)
def bubble_f(w,h,r,tail):
    """bubble body on top, tail at the bottom; tail -1 left, 1 right"""
    def f(d,s):
        th=h*.2; d.rounded_rectangle((0,0,w*s-1,(h-th)*s),r*s,fill=255)
        x=.24*w if tail<0 else .76*w; q=.13*min(w,1.8)
        d.polygon([((x-q)*s,(h-th-.12)*s),((x+q)*s,(h-th-.12)*s),((x+tail*q*1.0)*s,(h-.02)*s)],fill=255)
    return f
def sphere(r,col,gloss=1.4):
    o=Obj(0,r,r,r,0,col,gloss=gloss); o.sph=1; o.brad=r*1.01; return o
def R(yaw=0,pitch=0,roll=0):
    y,p,r=map(math.radians,(yaw,pitch,roll))
    Ry=np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]]);Rx=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]]);Rz=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]])
    return Ry@Rx@Rz
def prim(o,pos,sc=1,yaw=0,pitch=0,roll=0,mix=0,col=None,emi=0,nosh=0,side=None):
    a=np.zeros(40,np.float32); a[0]=getattr(o,'sph',0); a[1:4]=pos; a[4:13]=R(yaw,pitch,roll).ravel(); a[13]=max(sc,0)
    a[14:18]=o.hw,o.hh,o.dep,min(o.rnd,o.dep*.98); a[18:21]=np.array(col or o.col)/255; a[21]=o.gloss; a[22]=o.t;a[23]=o.tb;a[24]=mix;a[25]=o.alb;a[26]=emi;a[27]=nosh;a[28]=o.brad;a[29:32]=np.array(side or (tuple(c*.82 for c in col) if col else o.side))/255
    return a
class Cam:
    def __init__(s,pos,tgt,roll=0,foc=1.05):
        s.pos=np.array(pos,float); f=np.array(tgt,float)-s.pos; f/=np.linalg.norm(f); r=np.cross([0,1,0],f); r/=np.linalg.norm(r); d=np.cross(r,f)*1.0
        d=-np.cross(f,r); c,q=math.cos(roll),math.sin(roll); s.r=r*c+d*q; s.d=-r*q+d*c; s.f=f; s.foc=foc
        if s.d[1]>0: s.d=-s.d
    def arr(s): return np.concatenate([s.pos,s.r,s.d,s.f,[s.foc]]).astype(np.float32)
    def proj(s,P,W,H):
        v=np.asarray(P,float)-s.pos; z=v@s.f; return W/2+s.foc*H*(v@s.r)/z, H/2+s.foc*H*(v@s.d)/z, z
def render(prims,cam,bg,refl=.55,aa=3):
    H,W=bg.shape[:2]; ps=np.ascontiguousarray(np.stack(prims).astype(np.float32)); out=np.empty((H,W,3),np.float32); b=np.ascontiguousarray(bg.astype(np.float32)); c=cam.arr()
    L.render(_p(ps),len(prims),_p(c),W,H,_p(b),_p(out),ctypes.c_float(refl),aa); return np.clip(out,0,1)
L.render.argtypes=[fp,ctypes.c_int,fp,ctypes.c_int,ctypes.c_int,fp,fp,ctypes.c_float,ctypes.c_int]
