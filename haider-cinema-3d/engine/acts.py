"""Pieces of a long film in several rooms: smooth paths, the jelly in one place (Act), the jelly in flight (blob), drops, and the film itself (Rooms): only what the camera can see is loaded, every frame is a function of its second.
Nothing here uses keyframes, so any second can be rendered alone, in any order, at any size."""
import sys,time
from layers import *
from film import jiggle
from scipy.interpolate import PchipInterpolator as _PC
def tr(*keys):
  """keys (second, value or tuple) -> function of time: passes every key, never overshoots, no jump in speed. Camera, flights, lens, everything"""
  T=[k[0] for k in keys];V=np.array([np.atleast_1d(np.array(k[1],float)) for k in keys]);p=_PC(T,V,axis=0)
  def fn(t):v=p(min(max(t,T[0]),T[-1]));return tuple(float(x) for x in v) if len(v)>1 else float(v[0])
  return fn
def on(t,a,b,fa=.3,fb=.3):return sst((t-a)/fa)*(1-sst((t-b)/fb))         # 0..1..0 window with soft ends
def ico(n=5):
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n,radius=1);o=bpy.context.object;me=o.data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);F=np.empty(len(me.polygons)*3,np.int32);me.polygons.foreach_get('vertices',F);bpy.data.objects.remove(o);return V.reshape(-1,3),F.reshape(-1,3)
_I={}
def _ico(n):
  if n not in _I:_I[n]=ico(n)
  return _I[n]
NONE=(np.zeros((0,3)),np.zeros((0,3),int),None)
def balls(items,n=2):
  """many small spheres in one mesh. items (x,y,z,r) or (x,y,z,r,stretch in z)"""
  if not items:return NONE
  D,F=_ico(n);V=np.concatenate([D*np.array([q[3],q[3],q[3]*(q[4] if len(q)>4 else 1)],np.float32)+np.array(q[:3],np.float32) for q in items]);return V.astype(np.float32),np.concatenate([F+i*len(D) for i in range(len(items))]),None
def blob(t,at,r,v=(0,0,0),st=.09,wob=.05,n=5):
  """ball of jelly in flight: stretched along its way (v = speed), wobbling, volume kept"""
  D,F=_ico(n);v=np.array(v,float);sp=float(np.linalg.norm(v));w=.6*np.sin(D@np.array([3.1,1.7,2.3])+5.1*t)+.4*np.sin(D@np.array([-2.2,3.9,1.4])-6.3*t);P=D*(1+wob*w)[:,None]
  if sp>1e-3:u=v/sp;k=1+min(.9,st*sp);a=P@u;tail=1+.20*min(1,st*sp*1.4)*a;P=(P-np.outer(a,u))*(np.clip(tail,.5,1.5)/math.sqrt(k))[:,None]+np.outer(a*k,u)
  P=(P*r+np.array(at)).astype(np.float32);return P,F,normals(P,F)
def speed(p,t):return tuple((a-b)/.02 for a,b in zip(p(t+.01),p(t-.01)))
class Act:
  """The jelly in one place: named forms on one grid, flowing into each other.
  a=Act((0,2.6,0),(-.68,-.42,-.34),(.68,.42,1.3)); a.add('word',S.from_text(a.G,...)); a.real('bulb',model); a.go(.8,'word',.9,'up'); a.hit(.78,'squash',-.1); a.drop(...); a.bubbles(16); V,F,N=a.mesh(t)"""
  def __init__(s,at,lo,hi,n=None,base=0.,H=1.1):s.at=np.array(at,float);s.G=S.Grid(lo,hi,n or int(os.environ.get('GN','104')));s.f={};s.k=[];s.h=[];s.d=[];s.base=(0,0,base);s.H=H;s.turn=lambda t:0.;s.off=lambda t:(0,0,0);s.size=lambda t:1.;s.warp=None;s.air=[]
  def add(s,n,D,soft=5.,smooth=1.):D=S.soft(D,smooth) if smooth else D;s.f[n]=(D,S.soft(D,soft));return s
  def real(s,n,e,thick=.008,inflate=.003):V,F=trimesh(e);D=S.from_mesh(s.G,V-s.at.astype(np.float32),F,n+'v2',thick)-np.float32(inflate);return s.add(n,D,smooth=.8)       # the exact form of a model that already stands in its place
  def go(s,t,n,d=.9,front='up',**k):s.k.append((t,n,d,front,k));return s       # t = the second the form is complete
  def hit(s,*a):s.h.append(a);return s
  def drop(s,t0,p,v,r,t1=9e9,g=5.):s.d.append((t0,p,v,r,t1,g));return s
  def bubbles(s,n,seed=2,r=(.011,.024),box=(.80,.62,.80)):q=np.random.default_rng(seed);lo,hi=s.G.lo,s.G.hi;m=(lo+hi)/2;s.air+=[(m+(q.random(3)-.5)*(hi-lo)*np.array(box),q.uniform(*r),q.random()*6.28) for _ in range(n)];return s
  def mesh(s,t):
    cur=s.k[0];D=None;c=0.
    for k in s.k:
      if t>=k[0]:cur=k
      elif t>k[0]-k[2]:A,As=s.f[cur[1]];B,Bs=s.f[k[1]];D,c=S.morph(s.G,A,B,sst((t-k[0]+k[2])/k[2]),t,As,Bs,front=k[3],**k[4]);break
    if D is None:D=s.f[cur[1]][0]
    D=D-np.float32(c);it=[]
    for t0,p,v,r,t1,g in s.d:
      u=t-t0
      if 0<=u and t<=t1+.25:it.append(((p[0]+v[0]*u,p[1]+v[1]*u,p[2]+v[2]*u-.5*g*u*u),r*min(1,u/.08)*(1-sst((t-t1)/.25))))
    if it:D=S.drops(s.G,D,it,.045)
    for p,r,ph in s.air:           # only where the jelly is thick enough to hold a bubble
      q=p+np.array([.014*math.sin(1.3*t+ph),.008*math.cos(1.1*t+ph),.022*math.sin(.7*t+ph)]);i=tuple(np.clip(((q-s.G.lo)/s.G.h).round().astype(int),0,np.array(s.G.shape)-1));k=r*sst((-float(D[i])-r*.9)/(r*1.2))
      if k>s.G.h*.9:D=np.maximum(D,-(S.sphere(s.G,q,k)))
    V,F,N=S.mesh(s.G,D,0.);V=jiggle(V,t,s.h,s.base,s.H,.0035)
    if s.warp:V=s.warp(V,t).astype(np.float32);return V,F,normals(V,F)
    k=s.size(t);a=s.turn(t);V=(V-np.array([0,0,.55]))*k+np.array([0,0,.55]) if k!=1 else V
    if a:c_,q=math.cos(a),math.sin(a);V=V@np.array([[c_,q,0],[-q,c_,0],[0,0,1]])
    V=(V+s.at+np.array(s.off(t))).astype(np.float32);return V,F,normals(V,F)
def swim(length,turnpath,place_,size,beat=.62,fin=.22):
  """warp for a creature whose head points to +x: the body waves from head to tail, side fins row. turnpath(t)->(roll,pitch,yaw), place_(t)->position, size(t)->scale"""
  def fn(V,t):
    q=np.clip((length/2-V[:,0])/length,0,1);ph=2*math.pi*(.85*q-beat*t);A=.071*length*q**1.7;V=V.copy();V[:,2]+=A*np.sin(ph);V[:,0]+=A*.35*np.cos(ph);f=np.clip((np.abs(V[:,1])-fin)/.5,0,1);V[:,2]+=.076*length*f**1.3*np.sin(2*math.pi*beat*t+1.1);r,p,y=turnpath(t);return (V*size(t))@np.array(Euler((r,-p,y),'XYZ').to_matrix()).T+np.array(place_(t))
  return fn
from mathutils import Euler
class Spray:
  """drops of every splash in one mesh. s.burst(second,x,y,count,sideways,up,radius); s.ring(second,(x,y,z),count) = a skin that tears, drops fly toward the camera"""
  def __init__(s,cols=('#8FD8EE','#BFEFF7','#E6FAFD','#FFFFFF'),seed=4,floor=-.02):s.o=blank('spray',gel(list(cols),-.1,1.2,trans=.92,ior=1.30));s.q=np.random.default_rng(seed);s.S=[];s.floor=floor
  def burst(s,t0,x,y,n,vr,vz,r):
    q=s.q
    for i in range(n):a=q.uniform(0,6.28);w=q.uniform(.35,1);s.S.append((t0+q.uniform(0,.05),(x+.05*math.cos(a),y+.05*math.sin(a),0.),(vr*w*math.cos(a),vr*w*math.sin(a),vz*q.uniform(.5,1.1)),r*q.uniform(.45,1.25)))
    return s
  def ring(s,t0,c,n,v=2.2,r=(.012,.036)):
    q=s.q
    for i in range(n):a=q.uniform(0,6.28);e=q.uniform(.2,1.);s.S.append((t0+q.uniform(0,.05),(c[0]+.2*math.cos(a),c[1],c[2]+.2*math.sin(a)),(v*e*math.cos(a),-q.uniform(.14,1.1)*v,v*e*math.sin(a)+.7),q.uniform(*r)))
    return s
  def set(s,t,more=()):
    I=[]
    for t0,p,v,r in s.S:
      u=t-t0
      if 0<u<1.6:
        z=p[2]+v[2]*u-3.1*u*u
        if z>=s.floor:I.append((p[0]+v[0]*u,p[1]+v[1]*u,z,r*min(1,u/.05),1+.25*abs(v[2]-6.2*u)/3))
    put(s.o,*balls(I+list(more)))
def gelramp(m):return next(n for n in m.node_tree.nodes if n.type=='VALTORGB').color_ramp.elements
def tint(m,a,b,p):
  """jelly colour between two sets of four colours"""
  for e,x,y in zip(gelramp(m),a,b):e.color=(*vl(hexl(x),hexl(y),p),1)
def innerlight(m,k=.13):
  """a little light of its own, so jelly never turns black in a dark room. Returns the socket"""
  b=bsdf(m);m.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket,b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=k;return b.inputs['Emission Strength']
def place(o,loc=None,rot=None,sc=None):
  if loc is not None:o.location=loc
  if rot is not None:o.rotation_mode='XYZ';o.rotation_euler=rot
  if sc is not None:o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc
def show(o,v):
  for q in tree(o):q.hide_render=not v
class Rooms:
  """Base of a film in rooms. Subclass it, write one method per room (each adds functions of time to self.up), list them in ROOMS with the seconds in which the room can be seen, give camera(t).
  class My(Rooms):
    DUR=20.; ROOMS=[('sea',(-1,6)),('room1',(3,11),(15,18)),...]; FAST=[(4.5,4.8)]; REST=[(7,8)]
    def sea(s):... s.up.append(lambda t:s.water.set(t))
    def camera(s,t): return position, look at, focus point, lens, fstop
  if __name__=='__main__': My.main()   ->  still 1.2,3.4 | preview folder | count | plates folder"""
  DUR=10.;ROOMS=[];FAST=[];REST=[]
  def __init__(s):
    s.sc=reset(pct=int(os.environ.get('PCT','25')),spp=int(os.environ.get('SPP','4')));c=s.sc.cycles;c.max_bounces=7;c.transmission_bounces=6;c.glossy_bounces=3;c.use_light_tree=False;s.up=[];d=bpy.data.cameras.new('cam');d.sensor_fit='VERTICAL';d.sensor_height=36;d.clip_start=.01;d.clip_end=200;d.dof.use_dof=True;d.shift_y=-.03;s.cam=link(bpy.data.objects.new('cam',d));s.sc.camera=s.cam;s.cam.rotation_mode='QUATERNION';s.start();s.gr=[];seen=set(bpy.data.objects)
    for name,*w in s.ROOMS:getattr(s,name)();new=[o for o in bpy.data.objects if o not in seen];seen|=set(new);s.gr.append(dict(w=w,o=new,base=[o.hide_render for o in new],on=None))
  def start(s):pass                      # materials and pictures shared by the rooms
  def set(s,t):
    for g in s.gr:
      v=any(a<=t<=b for a,b in g['w'])
      if v and g['on'] is not True:
        for o,h in zip(g['o'],g['base']):o.hide_render=h
      g['on']=v
    for u in s.up:u(t)
    for g in s.gr:
      if not g['on']:
        for o in g['o']:
          if not o.hide_render:o.hide_render=True
    C,A,F,l,f=s.camera(t);c=s.cam;c.location=C;c.rotation_quaternion=(Vector(A)-Vector(C)).to_track_quat('-Z','Y');c.data.lens=l;c.data.dof.focus_distance=(Vector(F)-Vector(C)).length;c.data.dof.aperture_fstop=f
  def render(s,t,out):
    a=time.time();s.set(t);b=time.time();q=out+'.tmp.png';s.sc.render.filepath=os.path.abspath(q);bpy.ops.render.render(write_still=True);os.replace(q,out);print(f't {t:.2f} geometry {b-a:.2f} render {time.time()-b:.2f}',flush=True)
  @classmethod
  def need(c):
    """which frames of the 60 per second are rendered: every one in FAST, every 4th in REST, every 2nd elsewhere"""
    I=lambda t,L:any(a<=t<=b for a,b in L);n=int(c.DUR*60);return sorted({i for i in range(n+1) if i%(1 if I(i/60,c.FAST) else 4 if I(i/60,c.REST) else 2)==0}|{n})
  @staticmethod
  def order(F):
    o=[];seen=set()
    for st in (32,16,8,4,2,1):
      for i in F:
        if i%st==0 and i not in seen:seen.add(i);o.append(i)
    return o+[i for i in F if i not in seen]
  @classmethod
  def main(c):
    a=sys.argv[1:] or ['count']
    if a[0]=='count':n=len(c.need());print(n,'plates, about',round(n*12/3600,1),'h at PCT=67 SPP=4 on 2 cores');return
    f=c()
    if a[0]=='still':
      os.makedirs('stills',exist_ok=True)
      for x in a[1].split(','):f.render(float(x),f'stills/{int(round(float(x)*60)):05d}.png')
      return
    fps=15 if a[0]=='preview' else 60;d=a[1] if len(a)>1 else ('preview' if fps==15 else 'plates');os.makedirs(d,exist_ok=True);F=list(range(int(c.DUR*15)+1)) if fps==15 else c.need()
    if fps==60:open(f'{d}/need.txt','w').write(' '.join(map(str,F)))
    for i in c.order(F):
      if not os.path.exists(f'{d}/{i:05d}.png'):f.render(i/fps,f'{d}/{i:05d}.png')
