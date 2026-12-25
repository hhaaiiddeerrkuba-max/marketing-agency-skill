"""Shapes as distance fields: any mesh, any Arabic word, any primitive. Fields blend, so one mass of gel can become anything.

G = Grid((-.6,-.6,0),(.6,.6,1.2),n=144)          # n = cells on the longest side
A = from_mesh(G, verts, tris, key='chair')         # cached in cache/
B = from_text(G, 'فكرة', font, height=.5)
D = morph(G, A, B, p, t)                           # p 0..1, volume kept
V, F = mesh(G, D)
"""
import os,hashlib,numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
CACHE=os.environ.get('GEL_CACHE','cache')
class Grid:
  def __init__(s,lo,hi,n=128):
    s.lo=np.array(lo,np.float32);s.hi=np.array(hi,np.float32);s.h=float((s.hi-s.lo).max()/(n-1));s.shape=tuple(int(round(v/s.h))+1 for v in (s.hi-s.lo))
    s.x,s.y,s.z=[(s.lo[i]+s.h*np.arange(s.shape[i],dtype=np.float32)).reshape([-1 if j==i else 1 for j in range(3)]) for i in range(3)]
  def key(s):return f'{s.lo.tolist()}{s.hi.tolist()}{s.shape}'
def _cache(G,key,fn):
  os.makedirs(CACHE,exist_ok=True);p=f"{CACHE}/{hashlib.md5((key+G.key()).encode()).hexdigest()[:14]}.npy"
  if os.path.exists(p):return np.load(p)
  a=fn().astype(np.float32);np.save(p,a);return a
def surface(V,F,count=260000,seed=0):
  V=np.asarray(V,np.float64);T=V[np.asarray(F)];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);a=np.linalg.norm(n,axis=1);ok=a>1e-14;T,n,a=T[ok],n[ok],a[ok];r=np.random.default_rng(seed)
  i=r.choice(len(T),count,p=a/a.sum());u,v=r.random(count),r.random(count);f=u+v>1;u[f],v[f]=1-u[f],1-v[f];P=T[i,0]+u[:,None]*(T[i,1]-T[i,0])+v[:,None]*(T[i,2]-T[i,0]);return P,(n/a[:,None])[i]
def from_points(G,P,N,thick=0.):
  """Signed distance from surface samples. thick>0 gives thin or open parts (sheets, wires) a body."""
  q=np.stack(np.broadcast_arrays(G.x,G.y,G.z),-1).reshape(-1,3);d,i=cKDTree(P).query(q,k=1,workers=-1);d=d.reshape(G.shape).astype(np.float32)
  wall=d<G.h*1.05;lab,_=nd.label(~wall);edge=np.unique(np.concatenate([lab[0].ravel(),lab[-1].ravel(),lab[:,0].ravel(),lab[:,-1].ravel(),lab[:,:,0].ravel(),lab[:,:,-1].ravel()]));out=np.isin(lab,edge[edge>0])
  side=((q-P[i])*N[i]).sum(1).reshape(G.shape);ins=np.where(wall,side<0,~out)
  if thick:ins&=True
  s=np.where(ins,-d,d)
  return np.minimum(s,d-thick) if thick else s
def from_mesh(G,V,F,key,thick=0.):return _cache(G,f'mesh{key}{thick}{len(V)}{np.asarray(V).sum():.4f}',lambda:from_points(G,*surface(V,F),thick))
def _icon(n,p=720):
  from PIL import Image,ImageDraw
  k=3;im=Image.new('L',(p*k,p*k),0);d=ImageDraw.Draw(im);u=p*k/100;P=lambda *a:[(x*u,y*u) for x,y in zip(a[::2],a[1::2])];C=lambda x,y,r,f=255:d.ellipse(((x-r)*u,(y-r)*u,(x+r)*u,(y+r)*u),fill=f);R=lambda x0,y0,x1,y1,r,f=255:d.rounded_rectangle((x0*u,y0*u,x1*u,y1*u),r*u,fill=f)
  def L(pts,w,f=255):
    q=P(*pts);d.line(q,fill=f,width=int(w*u),joint='curve')
    for x,y in q:d.ellipse((x-w*u/2,y-w*u/2,x+w*u/2,y+w*u/2),fill=f)
  if n=='heart':C(35,38,17);C(65,38,17);d.polygon(P(20.5,47,50,82,79.5,47,65,36,35,36),fill=255)
  elif n=='play':L((36,26,36,74,76,50,36,26),12);d.polygon(P(36,26,36,74,76,50),fill=255)
  elif n=='star':
    import math as m;d.polygon(P(*[c for i in range(10) for c in (50+(34 if i%2==0 else 15)*m.sin(i*m.pi/5),52-(34 if i%2==0 else 15)*m.cos(i*m.pi/5))]),fill=255)
  elif n=='bolt':d.polygon(P(58,14,26,56,47,56,40,86,74,42,53,42),fill=255)
  elif n=='check':L((24,52,43,71,78,32),15)
  elif n=='chat':R(18,22,82,66,16);d.polygon(P(32,60,30,84,54,64),fill=255);[C(x,44,4.6,0) for x in (36,50,64)]
  elif n=='pin':C(50,40,25);d.polygon(P(27.5,51,50,88,72.5,51),fill=255);C(50,40,10,0)
  elif n=='bell':C(50,24,6);d.pieslice((27*u,20*u,73*u,78*u),180,360,fill=255);d.rectangle((27*u,48*u,73*u,66*u),fill=255);R(20,63,80,74,5.5);C(50,79,7)
  elif n=='arrow':L((50,84,50,24),14);L((26,46,50,20,74,46),14)
  elif n=='cursor':d.polygon(P(30,16,30,76,44,63,54,86,65,81,55,59,74,58),fill=255)
  elif n=='plus':L((50,22,50,78),15);L((22,50,78,50),15)
  elif n=='bars':R(18,56,34,82,4);R(42,40,58,82,4);R(66,20,82,82,4)
  elif n=='question':d.arc((30*u,14*u,70*u,54*u),160,75,fill=255,width=int(13*u));L((51,50,50,62),13);C(50,81,7.6)
  elif n=='bag':R(24,36,76,84,7);d.arc((37*u,18*u,63*u,52*u),180,360,fill=255,width=int(7*u))
  elif n=='crown':d.polygon(P(18,74,14,32,34,50,50,22,66,50,86,32,82,74),fill=255);[C(x,y,5.5) for x,y in ((14,31),(50,20),(86,31))]
  else:raise KeyError(n)
  return np.asarray(im.resize((p,p),Image.LANCZOS))>127
ICONS=('heart','play','star','bolt','check','chat','pin','bell','arrow','cursor','plus','bars','question','bag','crown')
def _dist(m):return (nd.distance_transform_edt(~m)-nd.distance_transform_edt(m)).astype(np.float32)
def _mask(src):
  """'icon:heart', a picture file (dark shape on light, or transparent PNG) or a boolean array"""
  if isinstance(src,str) and src.startswith('icon:'):return _icon(src[5:])
  if isinstance(src,str):
    from PIL import Image;im=Image.open(src);a=np.asarray(im.convert('RGBA'));m=a[...,3]>127 if (a[...,3]<250).mean()>.02 else a[...,:3].mean(2)<128
  else:m=np.asarray(src)
  y,x=np.where(m);p=max(m.shape)//6;return np.pad(m[y.min():y.max()+1,x.min():x.max()+1],p)
def from_picture(G,src,height=.7,width=None,**k):
  """any flat silhouette (icon, logo, drawing) blown up into a 3D form"""
  m=_mask(src);y,x=np.where(m);return from_text(G,'pic:'+(src if isinstance(src,str) else hashlib.md5(m.tobytes()).hexdigest()),None,height,width,_field=(_dist(m),0,y.max()-y.min()+1,x.max()-x.min()+1),**k)
def _field2d(txt,font,px=640):
  from PIL import Image,ImageDraw,ImageFont
  f=ImageFont.truetype(font,px,layout_engine=ImageFont.Layout.RAQM);kw={} if all(ord(c)<1000 for c in txt) else dict(direction='rtl');b=f.getbbox(txt,**kw);pad=px//2
  im=Image.new('L',(b[2]-b[0]+2*pad,b[3]-b[1]+2*pad),0);ImageDraw.Draw(im).text((pad-b[0],pad-b[1]),txt,font=f,fill=255,**kw);m=np.asarray(im)>127
  return (nd.distance_transform_edt(~m)-nd.distance_transform_edt(m)).astype(np.float32),pad,b[3]-b[1],b[2]-b[0]
def from_text(G,txt,font,height=.4,width=None,center=(0,0,0),depth=.09,puff=1.,round_=.02,grow=0.,_field=None):
  """Arabic is shaped as one word (letters joined). puff=1 balloon letters, puff=0 flat extrusion with round edges."""
  def fn():
    d,pad,hp,wp=_field or _field2d(txt,font);k=height/hp
    if width and wp*k>width:k=width/wp
    H_,W_=d.shape;gx=np.broadcast_to(G.x,(G.shape[0],1,G.shape[2]))[:,0,:];gz=np.broadcast_to(G.z,(G.shape[0],1,G.shape[2]))[:,0,:];c=((H_/2)-(gz-center[2])/k,(gx-center[0])/k+W_/2)
    s=nd.map_coordinates(d,c,order=1,mode='nearest')*k-grow;s=s[:,None,:];y=np.abs(G.y-center[1])
    inner=-s.min();prof=depth*np.sqrt(np.clip(-s/inner,0,1)*(2-np.clip(-s/inner,0,1)));flat=np.where(s<0,depth,0.)
    th=prof*puff+flat*(1-puff);a=np.maximum(s,y-np.maximum(th,1e-4)) if puff<.5 else np.where(s<0,(y-th)*.75,np.sqrt(np.maximum(s,0)**2+y**2))
    if puff<.5:q=round_;u=np.maximum(s+q,0);w=np.maximum(y-depth+q,0);a=np.minimum(np.maximum(s+q,y-depth+q),0)+np.sqrt(u*u+w*w)-q
    return np.broadcast_to(a,G.shape).copy()
  return _cache(G,f'text{txt}{font}{height}{width}{center}{depth}{puff}{round_}{grow}',fn)
def sphere(G,c,r):return np.sqrt((G.x-c[0])**2+(G.y-c[1])**2+(G.z-c[2])**2)-np.float32(r)
def ellipsoid(G,c,r):
  k=np.sqrt(((G.x-c[0])/r[0])**2+((G.y-c[1])/r[1])**2+((G.z-c[2])/r[2])**2);return (k-1)*np.float32(min(r))
def box(G,c,s,r=.03):
  q=[np.abs(a-c[i])-(s[i]/2-r) for i,a in enumerate((G.x,G.y,G.z))];return np.sqrt(sum(np.maximum(v,0)**2 for v in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def smin(a,b,k):
  h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def soft(D,cells):return nd.gaussian_filter(D,cells,mode='nearest',truncate=2.5)
def volume(D,c=0.):return int((D<c).sum())
def level(D,vox):
  """iso level whose inside holds exactly vox cells: the mass stays the same while the form changes"""
  f=D.ravel();k=int(np.clip(vox,8,f.size-8));return float(np.partition(f,k)[k])
def noise(G,t,scale=6.,seed=0):
  r=np.random.default_rng(seed);o=0
  for i in range(4):
    a=r.normal(size=3);a=a/np.linalg.norm(a)*scale*(1+.55*i);o=o+np.sin(G.x*a[0]+G.y*a[1]+G.z*a[2]+r.uniform(0,6.28)+t*r.uniform(1.2,2.8)*(1 if i%2 else -1))/(1+.6*i)
  return (o/2.4).astype(np.float32)
def sst(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def morph(G,A,B,p,t=0.,As=None,Bs=None,front='up',spread=.55,wave=.018,core=.5,seed=0,vol=None):
  """p 0..1. As,Bs = soft() copies: the mass rounds off while it travels. front: up, down, out, in, x, all"""
  if p<=0:return A,0.
  if p>=1:return B,0.
  m=np.float32(np.sin(np.pi*p));As=A if As is None else As;Bs=B if Bs is None else Bs
  if front=='all':w=np.float32(sst(p))
  else:
    lo,hi=G.lo,G.hi;ph={'up':(G.z-lo[2])/(hi[2]-lo[2]),'down':(hi[2]-G.z)/(hi[2]-lo[2]),'x':(G.x-lo[0])/(hi[0]-lo[0])}.get(front)
    if ph is None:ph=np.sqrt((G.x-(lo[0]+hi[0])/2)**2+(G.y-(lo[1]+hi[1])/2)**2+(G.z-(lo[2]+hi[2])/2)**2)/(np.linalg.norm(hi-lo)/2)*1.15;ph=ph if front=='out' else 1-ph
    ph=ph+.10*noise(G,0,7.,seed+3);w=sst((p*(1+spread)-ph*1.0)/spread+0.0) if False else sst((p*(1+spread)-ph)/spread)
  r=np.float32(min(1,1.25*m));a=A+(As-A)*r;b_=B+(Bs-B)*r;D=a+(b_-a)*w
  D=D+(wave*m)*noise(G,t,8.,seed)
  va,vb=volume(A),volume(B)
  if core and m>.02:
    ca,cb=[np.array([float((np.broadcast_to(g,G.shape)[X<0]).mean()) for g in (G.x,G.y,G.z)]) for X in (A,B)];c=ca+(cb-ca)*sst(p);R=(3*(va+(vb-va)*p)*G.h**3/(4*np.pi))**(1/3)*core*m
    D=smin(D,sphere(G,c,R),.10+.10*m)
  return D,level(D,vol if vol else va+(vb-va)*sst(p))
def drops(G,D,items,k=.05):
  for c,r in items:
    if r>0:D=smin(D,sphere(G,c,r),k)
  return D
def mesh(G,D,c=0.,step=1):
  D=D.copy();big=float(D.max());D[0]=D[-1]=big;D[:,0]=D[:,-1]=big;D[:,:,0]=D[:,:,-1]=big
  V,F,N,_=marching_cubes(D,c,spacing=(G.h,)*3,step_size=step,allow_degenerate=False)
  T=V[F];fn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
  if (T.mean(1)*fn).sum()<0:F=F[:,::-1];fn=-fn        # faces look outward
  g=np.zeros_like(V)
  for i in range(3):np.add.at(g,F[:,i],fn)
  if (g*N).sum()<0:N=-N
  return (V+G.lo).astype(np.float32),np.ascontiguousarray(F).astype(np.int32),N.astype(np.float32)
