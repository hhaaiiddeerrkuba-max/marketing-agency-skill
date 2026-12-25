"""The gel film runner. A film is one mass of gel on one timeline, never a cut:

  f = Film(dur=8, look='night', grid=S.Grid(...))
  f.add('word', S.from_text(...)); f.add('cam', mesh=model_empty)          # shapes
  f.go(1.2,'word',.9,'out'); f.go(3.1,'cam',1.0,'up')                      # be 'word' at 1.2 s after a .9 s morph ...
  f.freeze('cam', 3.1, 3.7, melt=(5.0,5.5))                                # gel turns into the real model, later melts back
  f.hit(1.2,'squash',.22); f.drop(...); f.turn = lambda t: angle; f.shot = lambda t: (location, look_at)
  f.run()                                                                  # python film.py [plates | still 1.2,4.0 | count]
"""
import sys,os,time,math
import numpy as np
import kit as K,sdf as S
from kit import *
def jiggle(V,t,hits,base,H,breath=.0035):
  """Every hit leaves a decaying wobble that climbs the body (the top answers later than the base): that lag is what reads as jelly. Squash is a local strain added up from the base, so the skin can never fold and the volume stays the same."""
  V=V.astype(np.float64);h_=np.linspace(0,1.6,240);cx,cy=base[0],base[1]
  def wave(z,t0,amp,fr,dm,lag):w=2*math.pi*fr;p=math.atan(w/dm)/w;u=np.maximum(t-t0-lag*z,0);return amp/(math.exp(-dm*p)*math.sin(w*p))*np.exp(-dm*u)*np.sin(w*u)     # starts from rest, reaches amp a quarter wave later
  for h in hits:
    t0,kind,amp=h[:3];fr=h[3] if len(h)>3 else 3.1;dm=h[4] if len(h)>4 else 4.2;lag=h[5] if len(h)>5 else .10
    if t<t0 or t-t0>2.6:continue
    z=np.clip((V[:,2]-base[2])/H,0,1.6)
    if kind=='squash':
      s=np.clip(1-wave(h_,t0,amp,fr,dm,lag),.45,1.7);Z=np.concatenate([[0],np.cumsum((s[1:]+s[:-1])/2*np.diff(h_))]);sx=1/np.sqrt(np.interp(z,h_,s));up=V[:,2]>base[2];V[up,2]=base[2]+H*np.interp(z[up],h_,Z);V[:,0]=cx+(V[:,0]-cx)*sx;V[:,1]=cy+(V[:,1]-cy)*sx
    elif kind in('leanx','leany'):V[:,0 if kind=='leanx' else 1]+=wave(z,t0,amp,fr,dm,lag)*H*z**1.4
    elif kind=='twist':a=wave(z,t0,amp,fr,dm,lag);c,q=np.cos(a),np.sin(a);x,y=V[:,0]-cx,V[:,1]-cy;V[:,0],V[:,1]=cx+c*x-q*y,cy+q*x+c*y
    elif kind=='ripple':
      d=V-np.array(base)-[0,0,H/2];r=np.linalg.norm(d,axis=1)+1e-6;w=amp*K.sst((t-t0)/.06)*np.exp(-dm*(t-t0))*np.sin(28*r/H-2*np.pi*fr*(t-t0));V+=d/r[:,None]*w[:,None]
  if breath:
    d=V-np.array(base)-[0,0,H/2];n=d/(np.linalg.norm(d,axis=1)[:,None]+1e-6);V+=n*(breath*H*(np.sin(5.2*V[:,2]/H+2.3*t)+np.sin(6.1*V[:,0]/H-1.9*t)))[:,None]
  return V.astype(np.float32)
def normals(V,F):
  T=V[F];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);o=np.stack([sum(np.bincount(F[:,i],n[:,k],len(V)) for i in range(3)) for k in range(3)],1);return (o/(np.linalg.norm(o,axis=1)[:,None]+1e-12)).astype(np.float32)
class Film:
  def __init__(s,dur,grid,look='night',center=(0,0,.6),scale=1.,out='plates',base=None,height=None,**mt):
    s.dur,s.G,s.look,s.c,s.s,s.out,s.mt=dur,grid,look,center,scale,out,mt;s.R=(0,int(round(dur*RFPS)));s.sh={};s.keys=[];s.hits=[];s.dr=[];s.bub=[];s.fz={};s.turn=lambda t:0.;s.shot=None;s.lens=50;s.fstop=5.;s.shift=0.;s.setup=None;s.vis=lambda t:1.;s.breath=.0035;s.base=base or (center[0],center[1],float(grid.lo[2])+.05);s.H=height or float(grid.hi[2]-grid.lo[2])*.8;s.lift=lambda t:0.;s.mood=None;s.each=None;s.ior=None;s.fast=None;s.slow=None;s.beads=0;s.reallight=1.8
  # shapes ------------------------------------------------
  def add(s,name,field=None,fn=None,soft=5.,mesh=None,thick=.010,inflate=.004,smooth=1.1):
    """field = a fixed distance field, fn(G,t) = a moving one, mesh = a real model (empty) already standing in its place"""
    s.sh[name]=dict(D=field,fn=fn,soft=soft,mesh=mesh,thick=thick,inflate=inflate,smooth=smooth);return s
  def go(s,t,name,dur=.9,front='up',**k):s.keys.append((t,name,dur,front,k));return s     # t = the moment the new form is complete
  def hit(s,t,kind='squash',amp=.2,*a):s.hits.append((t,kind,amp,*a));return s
  def drop(s,t0,p,v,r,t1=9e9,g=5.):s.dr.append((t0,p,v,r,t1,g));return s
  def bubbles(s,n=14,box=.8,seed=2,r=(.007,.02)):
    q=np.random.default_rng(seed);lo,hi=s.G.lo,s.G.hi;m=(lo+hi)/2;s.bub+=[(m+(q.random(3)-.5)*(hi-lo)*box*[.7,.45,.8],q.uniform(*r),q.random()*6.28) for _ in range(n)];return s
  def freeze(s,name,t0,t1,melt=None,z=None,glow='#FFFFFF'):s.fz[name]=dict(t=(t0,t1),melt=melt,z=z,glow=glow);return s
  # state -------------------------------------------------
  def _prep(s):
    for n,h in s.sh.items():
      if h['mesh'] is not None:
        V,F=trimesh(h['mesh']);h['D']=S.from_mesh(s.G,V,F,n,h['thick'])-np.float32(h['inflate'])
      if h['D'] is not None and h['smooth']:h['D']=S.soft(h['D'],h['smooth'])
      if h['D'] is not None:h['S']=S.soft(h['D'],h['soft'])
  def field(s,name,t):
    h=s.sh[name]
    if h['fn']:D=h['fn'](s.G,t).astype(np.float32);D=np.broadcast_to(D,s.G.shape).copy();return D,D
    return h['D'],h['S']
  def gel(s,t):
    ks=sorted(s.keys,key=lambda k:k[0]);cur=ks[0]
    for i,k in enumerate(ks):
      if t>=k[0]:cur=k
      elif t>k[0]-k[2]:
        A,As=s.field(cur[1],t);B,Bs=s.field(k[1],t);D,c=S.morph(s.G,A,B,K.sst((t-k[0]+k[2])/k[2]) if k[4].get('ease',1) else (t-k[0]+k[2])/k[2],t,As,Bs,front=k[3],**{q:v for q,v in k[4].items() if q!='ease'});break
    else:D,c=s.field(cur[1],t)[0],0.
    if 'c' not in dir():D,c=s.field(cur[1],t)[0],0.
    D=D-np.float32(c);it=[]
    for t0,p,v,r,t1,g in s.dr:
      u=t-t0
      if 0<=u and t<=t1+.25:q=(p[0]+v[0]*u,p[1]+v[1]*u,p[2]+v[2]*u-.5*g*u*u);it.append((q,r*min(1,u/.08)*(1-K.sst((t-t1)/.25))))
    if it:D=S.drops(s.G,D,it,.045)
    for p,r,ph in s.bub:
      q=p+np.array([.012*math.sin(1.3*t+ph),.01*math.cos(1.1*t+ph),.02*math.sin(.7*t+ph)]);D=np.maximum(D,-(S.sphere(s.G,q,r))) if r>0 else D
    V,F,N=S.mesh(s.G,D,0.);V=jiggle(V,t,s.hits,s.base,s.H,s.breath);return V,F,normals(V,F)
  def front(s,n,t):
    z=s.fz[n];a=K.sst2((t-z['t'][0])/(z['t'][1]-z['t'][0]));m=z['melt'];a=a*(1-K.sst2((t-m[0])/(m[1]-m[0]))) if m else a;return -.35+1.7*a
  # scene -------------------------------------------------
  def build(s,pct=60,spp=5):
    sc=K.reset(pct=pct,spp=spp);s.P=K.stage(K.blend(s.look,s.look,0) if s.mood else s.look,s.c,s.s)
    if s.setup:s.setup(s)
    s._prep();q=K.blend(s.look,s.look,0);lo,hi=float(s.G.lo[2]),float(s.G.hi[2]);m=s.gm=K.gel(q['gel'],lo+.12*(hi-lo),lo+.86*(hi-lo),**s.mt);s.ob=K.blank('gel',m);s.ob.rotation_mode='XYZ';s.gs=[];s.gm2=K.gel(q['gel'],lo+.12*(hi-lo),lo+.86*(hi-lo),**s.mt) if s.beads else None;s.base_l=(s.P['key'].data.energy,K.pstrength(s.P['front']).default_value,s.P['pool'].data.energy)
    if s.beads:s._beads(q)
    for n,z in s.fz.items():
      e=s.sh[n]['mesh'];V,_=trimesh(e);a,b=z['z'] or (float(V[:,2].min()),float(V[:,2].max()));r=[(k,'v') for k in K.cutall(e,a,b,'below',z['glow'])];g=K.cut(m,a,b,'above',None);z['s']=[k for k,_ in r];z['g']=g;e['on']=1
      for k in z['s']:K.asock(k,s.R,lambda t,n=n:s.front(n,t))
      t0,t1=z['t'][0]-.05,(z['melt'][1]+.05 if z['melt'] else 9e9)
      K.asock(g,s.R,lambda t,n=n,t0=t0,t1=t1:s.front(n,t) if t0<=t<=t1 else -9.)
      for o in tree(e):
        for f in range(s.R[0]-1,s.R[1]+2):o.hide_render=not(t0<=f/RFPS<=t1);o.keyframe_insert('hide_render',frame=f)
      rz=e.rotation_euler.z;K.anim(e,s.R,lambda t,e=e,rz=rz:dict(rotation_euler=(e.rotation_euler.x,e.rotation_euler.y,rz+s.turn(t)),location=s._spin(e['p0'] if 'p0' in e else tuple(e.location),t)))
    K.anim(s.ob,s.R,lambda t:dict(rotation_euler=(0,0,s.turn(t)),location=(lambda p:(p[0],p[1],p[2]+s.lift(t)))(s._spin((0,0,0),t))));K.camera(s.shot,s.R,s.lens,s.fstop,s.shift)
    return sc
  def _beads(s,q):
    """drops hanging in the air around the subject: depth for the eye, and every hit pushes them outward"""
    r=np.random.default_rng(8);k=s.s
    for i in range(s.beads):
      a=(i+.5)/s.beads*2*math.pi+r.uniform(-.2,.2);sx=math.copysign(1,math.cos(a));x=sx*r.uniform(.40,.66)*k;z=(.02+.50*math.sin(a)+r.uniform(-.06,.06))*k;y=r.uniform(.05,.75)*k;rad=r.choice([.015,.025,.040,.058],p=[.25,.30,.28,.17])*k;ph=r.uniform(0,6.28)
      bpy.ops.mesh.primitive_uv_sphere_add(radius=rad,segments=40,ring_count=24);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(s.gm2);d=np.array([x,y*.3,z]);d=d/np.linalg.norm(d)
      def fn(t,x=x,y=y,z=z,d=d,ph=ph):
        w=sum(min(.4,abs(h[2]))*.42*math.exp(-3.2*(t-h[0]))*math.sin(min(math.pi,(t-h[0])*5.2)) for h in s.hits if t>h[0] and h[1] in('squash','leanx','leany'))*k;return dict(location=(s.c[0]+x+d[0]*w+.018*k*math.sin(.9*t+ph),s.c[1]+y+d[1]*w,s.c[2]+z+d[2]*w+.028*k*math.sin(1.3*t+ph*2)))
      K.anim(o,s.R,fn)
  def _spin(s,p,t):
    a=s.turn(t);x,y=p[0]-s.c[0],p[1]-s.c[1];return (s.c[0]+math.cos(a)*x-math.sin(a)*y,s.c[1]+math.sin(a)*x+math.cos(a)*y,p[2])
  def frame(s,f):
    t=f/RFPS
    if s.vis(t)>0:V,F,N=s.gel(t)
    else:V=np.zeros((0,3));F=np.zeros((0,3),int);N=None
    K.put(s.ob,V,F,N)
    if s.mood:
      i=max([j for j,m in enumerate(s.mood) if m[0]<=t] or [0]);a=s.mood[max(0,i-1)][1];b=s.mood[i][1];d=s.mood[i][2] if len(s.mood[i])>2 else 1.;K.pour(s.P,a,b,(t-s.mood[i][0])/d if i else 9.,[m for m in (s.gm,s.gm2) if m])
    if s.fz:r=max(K.sst(s.front(n,t)) for n in s.fz);w=1+(s.reallight-1)*r;s.P['pool'].data.energy=s.base_l[2]*(1-r);s.P['key'].data.energy=s.base_l[0]*w;K.pstrength(s.P['front']).default_value=s.base_l[1]*w      # real things need more light from the front than gel
    if s.ior:bsdf(s.gm).inputs['IOR'].default_value=s.ior(t)
    if s.each:s.each(s,t)
  def busy(s):
    """time spans in which something changes: flows, hits, drops, freezes, colour waves"""
    I=[(k[0]-k[2],k[0]) for k in s.keys if k[2]>0]+[(h[0],h[0]+.45) for h in s.hits]+[(d[0],min(d[4],s.dur)+.3) for d in s.dr]+[(z['t'][0]-.05,z['t'][1]+.05) for z in s.fz.values()]+[(z['melt'][0]-.05,z['melt'][1]+.05) for z in s.fz.values() if z['melt']]+[(m[0],m[0]+(m[2] if len(m)>2 else .8)) for m in (s.mood or [])[1:]];return I
  def steps(s):return tuple(int(x) for x in os.environ.get('STEP','1,2,4').split(','))
  def need(s):
    """which frames of the 60 per second are rendered: all of them around a hard impact, every 2nd in motion, every 4th while things rest (STEP=1,2,4). RIFE draws the others."""
    k1,k2,k3=s.steps()
    if RFPS<60:return list(range(s.R[1]))
    fast=s.fast if s.fast is not None else [(h[0]-.24,h[0]+.22) for h in s.hits if h[1]=='squash' and abs(h[2])>=.3];I=lambda t,L,e=0:any(a-e<=t<=b+e for a,b in L);B=s.busy();step=lambda f:k1 if I(f/RFPS,fast) else k3 if (I(f/RFPS,s.slow) if s.slow is not None else not I(f/RFPS,B,.04)) else k2
    n=s.R[1];return sorted({f for f in range(n) if f%step(f)==0}|{n-1})
  def _order(s):
    F=s.need();o=[F[-1]];seen={F[-1]}          # far apart first, then the gaps: the whole motion can be judged after the first eighth
    k=s.steps()[1]
    for st in (k*8,k*4,k*2,k,1):
      for f in F:
        if f%st==0 and f not in seen:o.append(f);seen.add(f)
    return o
  def run(s,argv=None):
    a=(argv or sys.argv)[1:] or ['plates']
    if a[0]=='count':print(len(s.need()),'plates');return
    still=a[0]=='still';sc=s.build(int(os.environ.get('PCT','45' if still else '67')),int(os.environ.get('SPP','8' if still else '4')));out='stills' if still else s.out;os.makedirs(out,exist_ok=True);fs=[int(float(x)*RFPS) if '.' in x else int(x) for x in a[1].split(',')] if len(a)>1 else s._order()
    if not still:open(f'{out}/need.txt','w').write(' '.join(map(str,s.need())))
    t0=time.time();k=0
    for f in fs:
      p=os.path.abspath(f'{out}/{f:05d}.png')
      if not still and os.path.exists(p):continue
      t=time.time();s.frame(f);sc.frame_set(f);t1=time.time();sc.render.filepath=p;bpy.ops.render.render(write_still=True);k+=1;print('T',f,'gel',round(t1-t,2),'render',round(time.time()-t1,2),f'done {k} mean {(time.time()-t0)/k:.1f}s',flush=True)
