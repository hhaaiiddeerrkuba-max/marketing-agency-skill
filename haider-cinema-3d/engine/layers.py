"""Layers you fly through: standing boards with real thickness, a jelly skin that opens in the middle of each one, light for every room, a tank of water, and the studio you see when the camera leaves the set and looks from the side.
World: x right, y forward (the camera flies along +y), z up, water and floors at z=0. One room = about 5 m between two boards."""
import os
from sea import *
from sea import _n
import sdf as S,objects as O
from film import normals
# ---------------------------------------------------------------- nodes
def _mk(n,k,**q):
  o=n.nodes.new(k)
  for a,v in q.items():setattr(o,a,v)
  return o
def emitmat(name,build,add=True):
  """glowing see-through material; build(m) returns (colour socket or hex, strength socket)"""
  m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear();o=_mk(n,'ShaderNodeOutputMaterial');e=_mk(n,'ShaderNodeEmission');c,k=build(m)
  if isinstance(c,str):e.inputs[0].default_value=(*hexl(c),1)
  else:n.links.new(c,e.inputs[0])
  n.links.new(k,e.inputs[1])
  if add:t=_mk(n,'ShaderNodeBsdfTransparent');a=_mk(n,'ShaderNodeAddShader');n.links.new(e.outputs[0],a.inputs[0]);n.links.new(t.outputs[0],a.inputs[1]);n.links.new(a.outputs[0],o.inputs[0])
  else:n.links.new(e.outputs[0],o.inputs[0])
  return m
# ---------------------------------------------------------------- boards and light
def rrect(w,h,r,cx=0,cy=0,n=14,cw=False):
  P=[]
  for (sx,sy,a0) in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
    for i in range(n+1):a=math.radians(a0+90*i/n);P.append((cx+sx*(w/2-r)+r*math.cos(a),cy+sy*(h/2-r)+r*math.sin(a)))
  return P[::-1] if cw else P
def circle(r,cx=0,cy=0,n=96):return [(cx+r*math.cos(-2*math.pi*i/n),cy+r*math.sin(-2*math.pi*i/n)) for i in range(n)]
def board(name,y,outer,holes,front,edge,back,t=.12,bev=.014):
  """a standing board with real thickness, cut-outs and a metal edge. coordinates = (x,z) of the set"""
  c=bpy.data.curves.new(name,'CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=t/2-bev;c.bevel_depth=bev;c.bevel_resolution=2;c.offset=-bev
  for P in [outer]+holes:
    s=c.splines.new('POLY');s.points.add(len(P)-1)
    for q,(a,b) in zip(s.points,P):q.co=(a,b,0,1)
    s.use_cyclic_u=True
  o=link(bpy.data.objects.new(name,c));bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);o=link(bpy.data.objects.new(name,me));o.rotation_euler=(math.pi/2,0,0);o.location=(0,y,0);me.materials.clear()
  for m in (front,edge,back):me.materials.append(m)
  N=np.empty(len(me.polygons)*3,np.float32);me.polygons.foreach_get('normal',N);nz=N[2::3];me.polygons.foreach_set('material_index',np.where(nz>.98,0,np.where(nz<-.98,2,1)).astype(np.int32));me.polygons.foreach_set('use_smooth',np.abs(nz)<.98);me.update();return o
def picmat(path,x,z,emit=1.,rough=.5,name='pic',hdr=False):
  """a picture on a board: x,z = the area of the set it covers"""
  m=mat(name,'#000000',0,rough);L=m.node_tree.links;b=bsdf(m);g=_n(m,'ShaderNodeNewGeometry');sx=_n(m,'ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sx.inputs[0]);cb=_n(m,'ShaderNodeCombineXYZ')
  for i,(q,(a,c)) in enumerate(((0,x),(2,z))):
    r=_n(m,'ShaderNodeMapRange');r.clamp=False;r.inputs[1].default_value=a;r.inputs[2].default_value=c;L.new(sx.outputs[q],r.inputs[0]);L.new(r.outputs[0],cb.inputs[i])
  i=_n(m,'ShaderNodeTexImage',extension='EXTEND');i.image=bpy.data.images.load(os.path.abspath(path));L.new(cb.outputs[0],i.inputs[0])
  if emit:L.new(i.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=emit
  else:L.new(i.outputs[0],b.inputs['Base Color'])
  m['img']=i.name;return m
def block(x,y,z,col,rough=.16,coat=1.,bev=.03):return O.bevelbox('block',(x[1]-x[0],y[1]-y[0],z[1]-z[0]),((x[0]+x[1])/2,(y[0]+y[1])/2,(z[0]+z[1])/2),mat('block',col,0,rough,Coat_Weight=coat),bev,4)
def strips(c,s=1.,L=('#928DAB','#DDAA3C'),key='#FFFFFF',card=None,cs=2.,pool=None,k=1.):
  """light around one place of the set: two side strips, soft top, front, key and back; card = hidden light box behind the jelly"""
  x,y,z=c;P={};blk=lambda col:[(0,'#000000'),(.25,col),(.75,col),(1,'#000000')]
  if card:P['box']=only(panel((x,y+1.15*s,z+.15*s),(math.pi/2,0,0),(2.7*s,2.4*s),card,cs*k),camera=False,diffuse=False,glossy=False,shadow=False)
  for n,sx,col in (('left',-1,L[0]),('right',1,L[1])):P[n]=only(panel((x+sx*1.55*s,y+.15*s,z+.25*s),(math.pi/2,0,-sx*math.radians(78)),(.55*s,2.3*s),blk(col),9.*k),camera=False,transmission=False,shadow=False)
  P['top']=only(panel((x,y-.5*s,z+1.9*s),(math.radians(20),0,0),(1.7*s,.8*s),[(0,'#000000'),(.5,key),(1,'#000000')],7.*k),camera=False,shadow=False);P['front']=only(panel((x+.9*s,y-2.6*s,z+1.*s),(math.radians(74),0,math.radians(20)),(1.5*s,1.9*s),[(0,'#000000'),(.3,key),(.8,key),(1,'#000000')],2.6*k),camera=False,transmission=False,shadow=False)
  P['key']=area((x-.8*s,y-2.4*s,z+2.*s),c,1.5*s,key,110*s*s*k,glossy=False);P['back']=area((x,y+1.7*s,z+1.6*s),c,1.4*s,L[1],60*s*s*k,glossy=False)
  P['_']={n:(o.data.energy if o.type=='LIGHT' else pstrength(o).default_value) for n,o in P.items()};return P
def dim(P,k,skip=()):
  for n,b in P['_'].items():
    if n in skip:continue
    o=P[n];v=b*max(0.,k);o.hide_render=v<1e-3
    if o.type=='LIGHT':o.data.energy=v
    else:pstrength(o).default_value=v
def studio(sky,low='#0E0B22',mid='#4A3F96',high='#0D0A20'):
  """what reflections see = the real sky; what the camera sees behind the table = a violet studio"""
  W=bpy.context.scene.world;n=W.node_tree;n.nodes.clear();o=n.nodes.new('ShaderNodeOutputWorld');e=n.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath(sky));b1=n.nodes.new('ShaderNodeBackground');b1.name='ENV';n.links.new(e.outputs[0],b1.inputs[0]);b2=n.nodes.new('ShaderNodeBackground');b2.name='STU';tc=n.nodes.new('ShaderNodeTexCoord');sx=n.nodes.new('ShaderNodeSeparateXYZ');n.links.new(tc.outputs['Generated'],sx.inputs[0]);r=n.nodes.new('ShaderNodeValToRGB');r.color_ramp.interpolation='EASE';el=r.color_ramp.elements;st=[(0,low),(.40,mixhex(low,mid,.12)),(.52,mid),(.62,mixhex(low,mid,.45)),(1,high)]
  while len(el)<len(st):el.new(.5)
  for q,(p,c) in zip(el,st):q.position=p;q.color=(*hexl(c),1)
  mr=n.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=-1;n.links.new(sx.outputs[2],mr.inputs[0]);n.links.new(mr.outputs[0],r.inputs[0]);n.links.new(r.outputs[0],b2.inputs[0]);lp=n.nodes.new('ShaderNodeLightPath');mx=n.nodes.new('ShaderNodeMixShader');n.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);n.links.new(b1.outputs[0],mx.inputs[1]);n.links.new(b2.outputs[0],mx.inputs[2]);n.links.new(mx.outputs[0],o.inputs[0]);return b1.inputs[1],b2.inputs[1]
# ---------------------------------------------------------------- the jelly skin
def smax(a,b,k):return -S.smin(-a,-b,k)
def holeize(m,cx,cz):
  """the board disappears inside a circle whose radius is the returned socket"""
  n=m.node_tree;L=n.links;out=outn(m);src=out.inputs[0].links[0].from_socket;g=n.nodes.new('ShaderNodeNewGeometry');sx=n.nodes.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sx.inputs[0]);a=math_(m,'SUBTRACT',sx.outputs[0],cx);b=math_(m,'SUBTRACT',sx.outputs[2],cz);d=math_(m,'SQRT',math_(m,'ADD',math_(m,'MULTIPLY',a,a),math_(m,'MULTIPLY',b,b)));v=n.nodes.new('ShaderNodeValue');v.outputs[0].default_value=-1;c=math_(m,'LESS_THAN',d,v.outputs[0]);t=n.nodes.new('ShaderNodeBsdfTransparent');mx=n.nodes.new('ShaderNodeMixShader');L.new(c,mx.inputs[0]);L.new(src,mx.inputs[1]);L.new(t.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0]);return v.outputs[0]
class Gate:
  def __init__(s,name,y,cz,cols,J,H,T,n=int(os.environ.get('QN','112')),ior=1.28,half=.06,hits=(),close=None,glow=.55):
    """T = (first wet, torn open, wide open). J = radius that turns to jelly, H = radius of the opening"""
    s.y,s.cz,s.J1,s.H1,s.T,s.half,s.hits=y,cz,J,H,T,half,hits;R=J+.16;s.G=S.Grid((-R,-.36,-R),(R,.36,R),n);G=s.G;s.r=np.sqrt(G.x**2+G.z**2)+np.float32(1e-4);s.th=np.arctan2(np.broadcast_to(G.z,(G.shape[0],1,G.shape[2])),np.broadcast_to(G.x,(G.shape[0],1,G.shape[2]))).astype(np.float32);s.close=close;s.glow=glow;s.m=K.gel(cols,cz-J,cz+J,trans=.95,ior=ior);b=bsdf(s.m);b.inputs['Base Color'].links and s.m.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket,b.inputs['Emission Color']);s.em=b.inputs['Emission Strength'];s.ob=blank(name,s.m);s.sock=[]
  def radii(s,t):
    a,b,c=s.T;u=t-a;J=s.J1*(1-math.exp(-u*3.1/(b-a))) if u>0 else 0.;v=(t-b)/(c-b);h=s.H1*(1-math.exp(-3.4*max(0,v))*math.cos(2.6*max(0,v))) if v>0 else 0.;J=min(J,s.J1);h=max(0.,min(h,J-.10))
    if s.close and t>s.close:q=(t-s.close);h=h*max(0,1-sst(q/.55));J=J*(1-sst((q-.38)/.50))
    return J,h
  def set(s,t):
    J,h=s.radii(t);on_=J>.05;s.ob.hide_render=not on_
    for q in s.sock:q.default_value=J-.045 if on_ else -1
    if not on_:return
    s.em.default_value=s.glow*(1-.72*sst((t-s.T[1])/(s.T[2]-s.T[1])))
    G=s.G;r,th=s.r,s.th;u=t-s.T[0];amp=.075*math.exp(-1.15*max(0,u-.1))*min(1,u/.08)+.010
    for t0 in s.hits:
      if t>t0:amp+=.055*math.exp(-1.7*(t-t0))*min(1,(t-t0)/.05)
    edge=np.clip((J-r)/.22,0,1);y0=(amp*np.sin(13.*r-10.5*u)+amp*.45*np.sin(2*th+4.1*u)*np.sin(7*r-7*u))*edge;b=t-s.T[1];swell=-.17*math.exp(-((b+.02)/.13)**2) if h<=.02 or b<.25 else 0.;y0=y0+swell*np.clip(1-(r/max(J,.1))**2,0,1)
    w=1+(.05+.9*amp)*np.sin(3*th+2.6*t)+(.03+.6*amp)*np.sin(5*th-3.7*t)+.02*np.sin(8*th+5*t);D=np.abs(G.y-y0)-np.float32(s.half+.022);D=smax(D,r-np.float32(J),.05)
    if h>.01:H=h*w;b=np.float32(math.sqrt(max(1e-6,h*h*s.half*1.5/(math.pi*(h+.12)))));b=min(b,.15);D=smax(D,H-r,.05);D=S.smin(D,np.sqrt((r-(H+b*.75))**2+(G.y-y0)**2)-b,.09)
    V,F,N=S.mesh(G,np.asarray(np.broadcast_to(D,G.shape),np.float32),0.)
    if len(V):V=V+np.array([0,s.y,s.cz],np.float32);put(s.ob,V,F,normals(V,F))
    else:s.ob.hide_render=True
# ---------------------------------------------------------------- things that stand in the rooms
def cardmesh(picture,w=.50,h=.66,r=.05,t=.032,body='#54379C'):
  """rounded plate with a picture on its front (-y), one mesh for many objects: link(bpy.data.objects.new('card',mesh))"""
  import bmesh
  P=rrect(w,h,r);n=len(P);V=[(x,-t/2,z) for x,z in P]+[(x,t/2,z) for x,z in P];F=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)];me=bpy.data.meshes.new('card');me.from_pydata(V,[],F);me.materials.append(O.paper(picture,.35));me.materials.append(mat('cardbody',body,0,.4));me.polygons.foreach_set('material_index',[0]+[1]*(len(F)-1));uv=me.uv_layers.new()
  for l in me.loops:x,_,z=V[l.vertex_index];uv.data[l.index].uv=(x/w+.5,z/h+.5)
  me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();return me
def lightpicture(picture,col='#A99BFF',strength=1.5):
  """hologram: white lines on black become lines of light. Returns (material, strength socket)"""
  h=[]
  def b(m):n=m.node_tree;i=_mk(n,'ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(picture));i.image.colorspace_settings.name='Non-Color';v=_mk(n,'ShaderNodeValue').outputs[0];v.default_value=strength;h.append(v);return col,math_(m,'MULTIPLY',i.outputs[0],v)
  return emitmat('light picture',b),h[0]
def revealmat(picture,x,z,base='#1B1640',glow='#FFA21F',strength=1.75):
  """lines on a wall that light up from the middle outward (fingerprint, circuit, map). picture: red = lines, green = distance from the middle 0..1. Returns (material, front socket: -.3 hidden .. 1.25 all lit)"""
  m=picmat(picture,x,z,0,.42,'reveal');n=m.node_tree;L=n.links;b=bsdf(m);im=n.nodes[m['img']];im.image.colorspace_settings.name='Non-Color'
  for l in list(b.inputs['Base Color'].links):L.remove(l)
  b.inputs['Base Color'].default_value=(*hexl(base),1);b.inputs['Coat Weight'].default_value=.5;sp=_mk(n,'ShaderNodeSeparateColor');L.new(im.outputs[0],sp.inputs[0]);f=_mk(n,'ShaderNodeValue').outputs[0];f.default_value=-1
  d=math_(m,'SUBTRACT',f,sp.outputs[1]);q=_mk(n,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');q.inputs[1].default_value=0;q.inputs[2].default_value=.10;L.new(d,q.inputs[0]);e=math_(m,'MULTIPLY_ADD',math_(m,'POWER',math_(m,'MAXIMUM',math_(m,'SUBTRACT',1.,math_(m,'ABSOLUTE',math_(m,'MULTIPLY',d,7.))),0.),2.),2.6,1.);v=math_(m,'MULTIPLY',math_(m,'MULTIPLY',sp.outputs[0],q.outputs[0]),e);b.inputs['Emission Color'].default_value=(*hexl(glow),1);L.new(math_(m,'MULTIPLY',v,strength),b.inputs['Emission Strength'])
  u=_mk(n,'ShaderNodeBump');u.inputs['Strength'].default_value=.5;u.inputs['Distance'].default_value=.02;L.new(sp.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal']);return m,f
GOLDSKY=[(0,'#6E5A44'),(.16,'#A8967A'),(.22,'#F2E6CF'),(.265,'#FFFFFF'),(.30,'#EADCC0'),(.34,'#6B563C'),(.39,'#B7A588'),(.45,'#F0E4CC'),(.50,'#FFFFFF'),(.54,'#EADCC0'),(.585,'#6B563C'),(.62,'#A8967A'),(.68,'#EFE2C8'),(.76,'#FFFFFF'),(.86,'#E8DABD'),(1,'#B7A588')]
def goldsky(y,x=0.,z=(-.4,3.2),w=7.,stops=GOLDSKY):
  """Gold and chrome letters show only what stands in front of them; alone in a room they are brown. This is a one-sided card of light bands between camera and letters (about 1.6 m before them), seen by nothing but reflections.
  The bands are neutral because the metal's own colour multiplies them (orange bands turn gold into copper). Metal: mat('gold','#FFC53F',1,.12). Let the letters lean back and straighten slowly (rotation x -.30 -> -.13 while they are read): the bands slide over them and the gold is alive.
  Returns (strength socket 0..1, place socket of a slanted light that runs over the letters: -2.6 -> 1.6 in .85 s)"""
  bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,(z[0]+z[1])/2),rotation=(math.pi/2,0,0));o=bpy.context.object;o.scale=(w,z[1]-z[0],1);only(o,camera=False,diffuse=False,transmission=False,shadow=False);m=bpy.data.materials.new('goldsky');m.use_nodes=True;n=m.node_tree;n.nodes.clear();g=_mk(n,'ShaderNodeNewGeometry');q=_mk(n,'ShaderNodeSeparateXYZ');n.links.new(g.outputs['Position'],q.inputs[0]);X=math_(m,'SUBTRACT',q.outputs[0],x)
  c=rampn(m,math_(m,'ADD',math_(m,'MULTIPLY',math_(m,'SUBTRACT',q.outputs[2],z[0]),1/(z[1]-z[0])),math_(m,'MULTIPLY',math_(m,'SINE',math_(m,'MULTIPLY',X,2.3)),.012)),stops);v=_mk(n,'ShaderNodeValue').outputs[0];k=_mk(n,'ShaderNodeValue').outputs[0];v.default_value=-9;k.default_value=1.
  d=math_(m,'ABSOLUTE',math_(m,'SUBTRACT',math_(m,'ADD',X,math_(m,'MULTIPLY',q.outputs[2],-.5)),v));b=math_(m,'POWER',math_(m,'MAXIMUM',math_(m,'SUBTRACT',1.,math_(m,'MULTIPLY',d,3.4)),0.),1.5);e=_mk(n,'ShaderNodeEmission');n.links.new(c,e.inputs[0]);n.links.new(math_(m,'MULTIPLY_ADD',b,2.6,1.35),e.inputs[1]);t=_mk(n,'ShaderNodeBsdfTransparent');mx=_mk(n,'ShaderNodeMixShader');n.links.new(math_(m,'MULTIPLY',g.outputs['Backfacing'],k),mx.inputs[0]);n.links.new(t.outputs[0],mx.inputs[1]);n.links.new(e.outputs[0],mx.inputs[2]);u=_mk(n,'ShaderNodeOutputMaterial');n.links.new(mx.outputs[0],u.inputs[0]);o.data.materials.append(m);return k,v
def sundisc(c,r=.56,inner=(1,.86,.50),outer=(1,.50,.08),seen=1.7,light=7.):
  """a sun: golden for the eye, much stronger for the water that reflects it"""
  bpy.ops.mesh.primitive_circle_add(vertices=128,radius=r,fill_type='NGON',location=c,rotation=(math.pi/2,0,0));o=bpy.context.object
  def b(m):
    n=m.node_tree;g=_mk(n,'ShaderNodeNewGeometry');v=_mk(n,'ShaderNodeVectorMath',operation='DISTANCE');v.inputs[1].default_value=c;n.links.new(g.outputs['Position'],v.inputs[0]);cr=_mk(n,'ShaderNodeValToRGB');n.links.new(v.outputs['Value'],cr.inputs[0]);el=cr.color_ramp.elements;el[0].position=0;el[0].color=(*inner,1);el[1].position=min(1,r);el[1].color=(*outer,1);lp=_mk(n,'ShaderNodeLightPath');k=_mk(n,'ShaderNodeMapRange');n.links.new(lp.outputs['Is Camera Ray'],k.inputs[0]);k.inputs[3].default_value=light;k.inputs[4].default_value=seen;return cr.outputs[0],k.outputs[0]
  m=emitmat('sun',b,add=False);o.data.materials.append(m);return o,m
def airmat():
  """a bubble of air under water: thin bright skin, nothing inside"""
  m=bpy.data.materials.new('air');m.use_nodes=True;n=m.node_tree;n.nodes.clear();o=_mk(n,'ShaderNodeOutputMaterial');t=_mk(n,'ShaderNodeBsdfTransparent');t.inputs[0].default_value=(.86,.97,1,1);g=_mk(n,'ShaderNodeBsdfGlossy');g.inputs[0].default_value=(1,1,1,1);g.inputs['Roughness'].default_value=.03;e=_mk(n,'ShaderNodeEmission');e.inputs[0].default_value=(*hexl('#BFF3FF'),1);e.inputs[1].default_value=.75;w=_mk(n,'ShaderNodeLayerWeight');w.inputs[0].default_value=.22;a=_mk(n,'ShaderNodeAddShader');n.links.new(g.outputs[0],a.inputs[0]);n.links.new(e.outputs[0],a.inputs[1]);x=_mk(n,'ShaderNodeMixShader');n.links.new(w.outputs['Facing'],x.inputs[0]);n.links.new(t.outputs[0],x.inputs[1]);n.links.new(a.outputs[0],x.inputs[2]);n.links.new(x.outputs[0],o.inputs[0]);return m
class Tank:
  """A room of water between y0 and y1: bright far water, sand with moving light lines, shafts of light, rising air, glass walls that exist only for a camera outside.
  k=Tank(16.08,22.6,sand='sand.jpg',edge=gold); k.set(t, light 0..1, outside=camera has left, inside=draw shafts)"""
  def __init__(s,y0,y1,sand,edge,X=2.0,H=4.5,floor=-.42,z0=-.9,center=1.0,box=((0,'#0A2F86'),(.30,'#FF5A1A'),(.62,'#FFC27A'),(1,'#F4FFFF')),seed=12,air=90):
    s.y0,s.y1,s.X,s.H=y0,y1,X,H;s.clock=[];ym=(y0+y1)/2;D=y1-y0;hh=H-z0;zm=(H+z0)/2
    def far(m):n=m.node_tree;g=_mk(n,'ShaderNodeNewGeometry');x=_mk(n,'ShaderNodeSeparateXYZ');n.links.new(g.outputs['Position'],x.inputs[0]);r=_mk(n,'ShaderNodeMapRange');r.inputs[1].default_value=z0;r.inputs[2].default_value=H;n.links.new(x.outputs[2],r.inputs[0]);v=_mk(n,'ShaderNodeValue');v.outputs[0].default_value=1.05;return rampn(m,r.outputs[0],[(0,'#06123A'),(.30,'#0B3A8C'),(.62,'#1592CE'),(.86,'#63DDF0'),(1,'#D8FBFF')]),v.outputs[0]
    fm=emitmat('far water',far,add=False)
    for loc,rot,sz in (((0,y1-.05,zm),(math.pi/2,0,0),(2*X,hh)),((-X+.03,ym,zm),(math.pi/2,0,math.pi/2),(D-.04,hh-.04))):o=panel(loc,rot,sz,[(0,'#000000'),(1,'#FFFFFF')],1);o.data.materials.clear();o.data.materials.append(fm);sz[0]!=2*X and only(o,diffuse=False)
    m=mat('sand','#D8C39A',0,.9);n=m.node_tree;L=n.links;i=_mk(n,'ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(sand));g=_mk(n,'ShaderNodeNewGeometry');mp=_mk(n,'ShaderNodeMapping');mp.inputs['Scale'].default_value=(.33,)*3;L.new(g.outputs['Position'],mp.inputs[0]);L.new(mp.outputs[0],i.inputs[0]);h=_mk(n,'ShaderNodeHueSaturation');h.inputs['Value'].default_value=2.3;h.inputs['Saturation'].default_value=1.25;L.new(i.outputs[0],h.inputs['Color']);L.new(h.outputs[0],bsdf(m).inputs['Base Color'])
    t=_mk(n,'ShaderNodeValue');s.clock.append((t.outputs[0],.40));nz=_mk(n,'ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.6;L.new(g.outputs['Position'],nz.inputs['Vector']);ad=_mk(n,'ShaderNodeVectorMath',operation='MULTIPLY_ADD');L.new(nz.outputs[1],ad.inputs[0]);ad.inputs[1].default_value=(.35,)*3;L.new(g.outputs['Position'],ad.inputs[2]);v=_mk(n,'ShaderNodeTexVoronoi',voronoi_dimensions='4D',feature='DISTANCE_TO_EDGE');v.inputs['Scale'].default_value=2.6;L.new(ad.outputs[0],v.inputs['Vector']);L.new(t.outputs[0],v.inputs['W']);n2=_mk(n,'ShaderNodeTexNoise');n2.inputs['Scale'].default_value=.9;L.new(g.outputs['Position'],n2.inputs['Vector'])
    c=math_(m,'MULTIPLY',math_(m,'POWER',math_(m,'MAXIMUM',math_(m,'SUBTRACT',1.,math_(m,'MULTIPLY',v.outputs[0],8.5)),0.),2.2),math_(m,'MAXIMUM',math_(m,'MULTIPLY_ADD',n2.outputs[0],3.4,-1.0),.12));b=bsdf(m);b.inputs['Emission Color'].default_value=(*hexl('#9FEFFF'),1);L.new(math_(m,'MULTIPLY',c,.85),b.inputs['Emission Strength'])
    nx,ny=90,150;xs=np.linspace(-X+.02,X-.02,nx);ys=np.linspace(y0,y1-.06,ny);O.rawmesh('sand',[(x,y,floor+.06+.045*math.sin(6.5*y+1.2*math.sin(2.1*x))+.05*math.sin(1.3*x+.7*y)+.10*sst((y-y0-3.4)/3)) for x in xs for y in ys],[(a*ny+q,(a+1)*ny+q,(a+1)*ny+q+1,a*ny+q+1) for a in range(nx-1) for q in range(ny-1)],m);block((-X,X),(y0,y1),(z0,floor),'#9C7F4E',.8,0.)
    def ray(m):n=m.node_tree;L=n.links;tc=_mk(n,'ShaderNodeTexCoord');x=_mk(n,'ShaderNodeSeparateXYZ');L.new(tc.outputs['UV'],x.inputs[0]);cb=_mk(n,'ShaderNodeCombineXYZ');t=_mk(n,'ShaderNodeValue');s.clock.append((t.outputs[0],.22));oi=_mk(n,'ShaderNodeObjectInfo');L.new(math_(m,'MULTIPLY',x.outputs[0],7.),cb.inputs[0]);L.new(math_(m,'ADD',t.outputs[0],math_(m,'MULTIPLY',oi.outputs['Random'],40.)),cb.inputs[1]);nz=_mk(n,'ShaderNodeTexNoise');nz.inputs['Detail'].default_value=1.;nz.inputs['Scale'].default_value=1.;L.new(cb.outputs[0],nz.inputs['Vector']);k=math_(m,'POWER',math_(m,'MAXIMUM',math_(m,'MULTIPLY_ADD',nz.outputs[0],4.2,-1.95),0.),1.4);e=math_(m,'MULTIPLY',math_(m,'SMOOTH_MIN',math_(m,'MULTIPLY',x.outputs[0],5.),math_(m,'MULTIPLY',math_(m,'SUBTRACT',1.,x.outputs[0]),5.),.3),math_(m,'POWER',x.outputs[1],1.5));return '#BDF4FF',math_(m,'MULTIPLY',math_(m,'MULTIPLY',k,math_(m,'MINIMUM',math_(m,'MAXIMUM',e,0.),1.)),.42)
    rm=emitmat('shaft of light',ray);s.ray=[]
    for x,q,w,a in ((-.5,.74,2.6,.16),(.5,.60,2.2,-.12),(-.2,.43,1.8,.10),(.35,.28,1.4,-.08)):o=only(O.sheet('ray',w,5.2,rm),diffuse=False,glossy=False,transmission=False,shadow=False);o.rotation_euler=(math.pi/2,a,0);o.location=(x,y0+q*D,1.75);s.ray.append(o)
    g_=bpy.data.materials.new('tank glass');g_.use_nodes=True;n=g_.node_tree;n.nodes.clear();o=_mk(n,'ShaderNodeOutputMaterial');t=_mk(n,'ShaderNodeBsdfTransparent');t.inputs[0].default_value=(.80,.94,1.,1);gl=_mk(n,'ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.04;fr=_mk(n,'ShaderNodeFresnel');fr.inputs[0].default_value=1.38;mx=_mk(n,'ShaderNodeMixShader');n.links.new(fr.outputs[0],mx.inputs[0]);n.links.new(t.outputs[0],mx.inputs[1]);n.links.new(gl.outputs[0],mx.inputs[2]);e=_mk(n,'ShaderNodeEmission');e.inputs[0].default_value=(*hexl('#0F62B8'),1);e.inputs[1].default_value=.08;ad=_mk(n,'ShaderNodeAddShader');n.links.new(mx.outputs[0],ad.inputs[0]);n.links.new(e.outputs[0],ad.inputs[1]);n.links.new(ad.outputs[0],o.inputs[0]);s.glass=[]
    for loc,rot,sz in (((X,ym,zm),(math.pi/2,0,math.pi/2),(D,hh)),((-X,ym,zm),(math.pi/2,0,-math.pi/2),(D,hh)),((0,y0-.005,zm),(math.pi/2,0,0),(2*X,hh))):bpy.ops.mesh.primitive_plane_add(size=1,location=loc,rotation=rot);q=bpy.context.object;q.scale=(sz[0],sz[1],1);q.data.materials.append(g_);s.glass.append(q)
    for x in (-X,X):
      for y in (y0,y1):O.bevelbox('post',(.07,.07,hh),(x,y,zm),edge,.01,2)
      O.bevelbox('rail',(.07,D,.07),(x,ym,H),edge,.01,2)
    for y in (y0,y1):O.bevelbox('rail',(2*X+.07,.07,.07),(0,y,H),edge,.01,2)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,ym,H-.12));q=bpy.context.object;q.scale=(2*X-.04,D-.04,1);w=mat('tank top','#2C9CCB',0,.08);n=w.node_tree;u=_mk(n,'ShaderNodeBump');nz=_mk(n,'ShaderNodeTexNoise');nz.inputs['Scale'].default_value=5;n.links.new(nz.outputs[0],u.inputs['Height']);u.inputs['Strength'].default_value=.5;u.inputs['Distance'].default_value=.1;b=bsdf(w);n.links.new(u.outputs[0],b.inputs['Normal']);b.inputs['Emission Color'].default_value=(*hexl('#3FC4E8'),1);b.inputs['Emission Strength'].default_value=.35;q.data.materials.append(w);s.glass.append(q)
    s.L=strips((0,y0+3.12,1.0),1.15,('#38C6FF','#FFB52E'),'#CFF6FF',card=list(box),cs=1.0);s.sun=area((0,y0+2.92,3.4),(0,y0+3.12,0),2.6,'#BDF3FF',260,glossy=False);q=np.random.default_rng(seed);s.bub=[(q.uniform(-.65,.65)*X,q.uniform(y0+.9,y1-1.1),q.uniform(.35,.85),q.uniform(.008,.030),q.uniform(0,6.28),q.uniform(0,4.)) for _ in range(air)];s.air=blank('air',airmat())
  def set(s,t,light=1.,outside=False,inside=True,more=()):
    """more = extra bubbles now: (x,y,z,radius)"""
    from acts import balls
    dim(s.L,light);s.sun.data.energy=260*light
    for v,k in s.clock:v.default_value=t*k
    for o in s.glass:o.hide_render=not outside
    for o in s.ray:o.hide_render=not inside
    B=[(x+.05*math.sin(3*t+p),y+.05*math.cos(2.6*t+p),-.3+((z+v*t)%3.7),r*(1+.5*((z+v*t)%3.7)/3.7)) for x,y,v,r,p,z in s.bub]+list(more);put(s.air,*balls(B))
