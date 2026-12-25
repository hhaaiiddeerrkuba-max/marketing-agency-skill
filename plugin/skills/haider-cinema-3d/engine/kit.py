"""Blender (bpy + Cycles) kit: looks, light, materials, cameras, keyframes, real models. Times are seconds, sizes are metres, z is up, the camera looks along +y."""
import bpy,math,os,time,random,json,subprocess
import numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__));FONTS=os.environ.get('GEL_FONTS',os.path.join(HERE,'..','fonts'));ASSETS=os.environ.get('GEL_ASSETS','assets')
RFPS=int(os.environ.get('RFPS','60'))       # the timeline of the plates; which of these frames are really rendered is decided in film.py
# ------------------------------------------------ curves
def cl(x,a=0.,b=1.):return max(a,min(b,x))
def sst(p):p=cl(p);return p*p*(3-2*p)
def sst2(p):p=cl(p);return p*p*p*(p*(p*6-15)+10)
def eo(p,k=3):p=cl(p);return 1-(1-p)**k
def ei(p,k=3):return cl(p)**k
def spring(t,z=6.,w=12.):return 0. if t<=0 else 1-math.exp(-z*t)*math.cos(w*t)
def back(p,s=1.5):p=cl(p);p-=1;return p*p*((s+1)*p+s)+1
def lerp(a,b,p):return a+(b-a)*p
def vl(a,b,p):return tuple(lerp(x,y,p) for x,y in zip(a,b))
def path(keys,t,ease=sst2):
  """keys [(time,(x,y,z)),...] -> smooth point (Catmull-Rom through eased time): one camera move without a cut"""
  if t<=keys[0][0]:return keys[0][1]
  if t>=keys[-1][0]:return keys[-1][1]
  i=max(j for j in range(len(keys)-1) if keys[j][0]<=t);a,b=keys[i],keys[i+1];p=ease((t-a[0])/(b[0]-a[0]));P=[keys[max(0,i-1)][1],a[1],b[1],keys[min(len(keys)-1,i+2)][1]]
  return tuple(.5*((2*P[1][k])+(-P[0][k]+P[2][k])*p+(2*P[0][k]-5*P[1][k]+4*P[2][k]-P[3][k])*p*p+(-P[0][k]+3*P[1][k]-3*P[2][k]+P[3][k])*p**3) for k in range(len(a[1])))
def hexl(h):
  if not isinstance(h,str):return tuple(h)
  return tuple((((int(h[i:i+2],16)/255)+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (1,3,5))
# ------------------------------------------------ looks: backdrop, floor, gel colours (bottom to top), hidden light box, side strips, key
LOOKS=dict(
 night =dict(bg=[(0,'#070618'),(.40,'#150B52'),(.56,'#3F14D6'),(.72,'#1C0F78'),(1,'#070517')],floor='#0C0940',gel=['#00C8FF','#5B2BFF','#FF2E9A','#FFA000'],card=[(0,'#8A5BFF'),(.35,'#FFD9F2'),(.7,'#FFFFFF'),(1,'#FFC46B')],cs=2.3,L=('#2E7BFF','#FF3D8B'),key='#FFF4EA',neon=('#6A3DFF','#19D3FF'),dark=True),
 violet=dict(bg=[(0,'#2408A0'),(.42,'#4512FF'),(.60,'#8536FF'),(1,'#2A0AB8')],floor='#3510CC',gel=['#FF3D77','#FF5A1F','#FF9A00','#FFD24A'],card=[(0,'#FFB0C8'),(.5,'#FFF2D0'),(1,'#FFFFFF')],cs=2.2,L=('#19D3FF','#FFB020'),key='#FFFFFF',neon=('#19D3FF','#FFB020'),dark=True),
 day   =dict(bg=[(0,'#D3DAFF'),(.45,'#F2F5FF'),(.65,'#E6EBFF'),(1,'#C4CCFF')],floor='#E6EBFF',gel=['#00B0F0','#5018FF','#FF1F92','#FF8A00'],card=[(0,'#E9E4FF'),(.6,'#FFFFFF'),(1,'#FFF0D8')],cs=1.6,L=('#FFFFFF','#FFFFFF'),key='#FFFFFF',neon=('#6A3DFF','#19D3FF'),dark=False),
 amber =dict(bg=[(0,'#E85D00'),(.40,'#FF8A00'),(.58,'#FFB627'),(1,'#F26A00')],floor='#F07800',gel=['#19D3FF','#1F6BFF','#4A1DFF','#8A3DFF'],card=[(0,'#BFEFFF'),(.5,'#EFE6FF'),(1,'#FFFFFF')],cs=2.0,L=('#6A3DFF','#19D3FF'),key='#FFFFFF',neon=('#5B22FF','#19D3FF'),dark=True),
 cyan  =dict(bg=[(0,'#0062D6'),(.40,'#00A2F2'),(.58,'#2BDCFF'),(1,'#0050C8')],floor='#0078E0',gel=['#6A1DFF','#FF3D77','#FF7A00','#FFC52E'],card=[(0,'#FFD0E0'),(.5,'#FFF4DC'),(1,'#FFFFFF')],cs=2.0,L=('#FFB020','#6A3DFF'),key='#FFFFFF',neon=('#FFFFFF','#FFB020'),dark=True),
 sunset=dict(bg=[(0,'#1E0638'),(.34,'#7A0F70'),(.50,'#FF3F5E'),(.64,'#FF9A2E'),(1,'#34095E')],floor='#3E0B55',gel=['#5A2BFF','#2F6BFF','#19D3FF','#8CF2FF'],card=[(0,'#B9A6FF'),(.5,'#E8FBFF'),(1,'#FFFFFF')],cs=2.1,L=('#19D3FF','#FFB020'),key='#FFF0E0',neon=('#FFB020','#19D3FF'),dark=True))
def _hls(h,l=1.,s=1.,dh=0.):
  import colorsys;r,g,b=[int(h[i:i+2],16)/255 for i in (1,3,5)];H,L_,S_=colorsys.rgb_to_hls(r,g,b);r,g,b=colorsys.hls_to_rgb((H+dh)%1,cl(L_*l,.02,.97),cl(S_*s));return '#%02X%02X%02X'%tuple(int(round(v*255)) for v in (r,g,b))
def mixhex(a,b,p):return '#%02X%02X%02X'%tuple(int(round(int(a[i:i+2],16)*(1-p)+int(b[i:i+2],16)*p)) for i in (1,3,5))
def huemix(a,b,t):
  """from a to b around the colour wheel, never through grey"""
  import colorsys;A,B=[colorsys.rgb_to_hls(*[int(c[i:i+2],16)/255 for i in (1,3,5)]) for c in (a,b)];ha,hb=(B[0] if A[2]<.15 else A[0]),(A[0] if B[2]<.15 else B[0]);d=((hb-ha+.5)%1)-.5;r=colorsys.hls_to_rgb((ha+d*t)%1,A[1]+(B[1]-A[1])*t,A[2]+(B[2]-A[2])*t);return '#%02X%02X%02X'%tuple(int(round(v*255)) for v in r)
def gelpair(bg,a,b):
  """four gel colours from two brand colours: around the wheel through pink, red, orange or blue; if that road leads through lime green, one of the two (the farther from the backdrop) leads alone"""
  import colorsys;hue=lambda c:colorsys.rgb_to_hls(*[int(c[i:i+2],16)/255 for i in (1,3,5)])[0]*360;far=lambda c:abs((hue(c)-hue(bg)+180)%360-180)
  if 70<hue(huemix(a,b,.5))<172:g=max((a,b),key=far);return [_hls(g,.90,1.,-.03),g,_hls(g,1.08,1.,.02),_hls(g,1.18,1.,.04)]
  return [huemix(a,b,t) for t in (0,.33,.67,1)]
def from_card(primary,secondary,accent,prefix='id'):
  """Looks made from any identity card: the backdrop takes one brand colour, the gel takes the other two. Adds id_a (primary), id_b (secondary), id_c (accent), id_night, id_day to LOOKS and returns their names."""
  def look(bg,g1,g2,neon,dark=True,night=False):
    k=(.10,.34,1.,.10) if night else (.60,1.,1.14,.66);return dict(bg=[(0,_hls(bg,k[0])),(.42,_hls(bg,k[1])),(.58,_hls(bg,k[2])),(1,_hls(bg,k[3]))],floor=_hls(bg,.22 if night else .74),gel=gelpair(bg,g1,g2),card=[(0,mixhex(g1,'#FFFFFF',.62)),(.5,mixhex(g2,'#FFFFFF',.80)),(1,'#FFFFFF')],cs=2.1,L=neon,key='#FFFFFF',neon=neon,dark=dark)
  p,s,a=[c.upper() for c in (primary,secondary,accent)];n=[f'{prefix}_{q}' for q in ('a','b','c','night','day')]
  LOOKS[n[0]]=look(p,_hls(a,.92,1.,-.045),_hls(a,1.08,1.,.02),(s,a));LOOKS[n[1]]=look(s,p,a,('#FFFFFF',a));LOOKS[n[2]]=look(a,s,p,(p,s));LOOKS[n[3]]=look(p,s,a,(p,s),night=True)
  LOOKS[n[4]]=dict(LOOKS['day'],gel=gelpair('#FFFFFF',p,a),neon=(p,s),bg=[(0,mixhex(p,'#FFFFFF',.76)),(.45,mixhex(p,'#FFFFFF',.95)),(.65,mixhex(p,'#FFFFFF',.88)),(1,mixhex(p,'#FFFFFF',.70))],floor=mixhex(p,'#FFFFFF',.86));return n
VIEW=os.environ.get('GEL_VIEW','Khronos PBR Neutral')   # AgX fades bright colours toward white: never use it for this style
def reset(w=1080,h=1920,pct=67,spp=4,view=VIEW,exposure=0.,blur=False):
  bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.04;c.adaptive_min_samples=min(3,spp);c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='ACCURATE';c.denoising_quality='BALANCED'
  c.max_bounces=8;c.diffuse_bounces=1;c.glossy_bounces=2;c.transmission_bounces=6;c.transparent_max_bounces=40;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=5;c.blur_glossy=.6;c.use_light_tree=True
  r=s.render;r.use_persistent_data=True;r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=pct;r.fps=RFPS;r.use_motion_blur=blur;r.motion_blur_shutter=.4;r.image_settings.file_format='PNG';r.image_settings.compression=15
  s.view_settings.view_transform=view;s.view_settings.look='None';s.view_settings.exposure=exposure
  W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;n=W.node_tree;bg=next((x for x in n.nodes if x.type=='BACKGROUND'),None) or n.nodes.new('ShaderNodeBackground');bg.name='BG';bg.inputs[0].default_value=(.03,.02,.10,1);bg.inputs[1].default_value=.5
  if not any(x.type=='OUTPUT_WORLD' for x in n.nodes):n.links.new(bg.outputs[0],n.nodes.new('ShaderNodeOutputWorld').inputs[0])
  return s
def link(o):bpy.context.collection.objects.link(o);return o
def bsdf(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def outn(m):return next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
def mat(name,col='#CCCCCC',metal=0.,rough=.4,emis=None,es=0.,**k):
  m=bpy.data.materials.new(name);m.use_nodes=True;b=bsdf(m);b.inputs['Base Color'].default_value=(*hexl(col),1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
  if emis:b.inputs['Emission Color'].default_value=(*hexl(emis),1);b.inputs['Emission Strength'].default_value=es
  for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
  return m
def only(o,camera=True,diffuse=True,glossy=True,transmission=True,shadow=True):
  o.visible_camera=camera;o.visible_diffuse=diffuse;o.visible_glossy=glossy;o.visible_transmission=transmission;o.visible_shadow=shadow;return o
def panel(loc,rot,size,stops,strength,horizontal=False):
  """glowing card with a soft gradient: backdrop, softbox, light box"""
  bpy.ops.mesh.primitive_plane_add(size=1,location=loc,rotation=rot);o=bpy.context.object;o.scale=(size[0],size[1],1);m=bpy.data.materials.new('panel');m.use_nodes=True;n=m.node_tree;n.nodes.clear();out=n.nodes.new('ShaderNodeOutputMaterial');e=n.nodes.new('ShaderNodeEmission');e.inputs[1].default_value=strength;tc=n.nodes.new('ShaderNodeTexCoord');sx=n.nodes.new('ShaderNodeSeparateXYZ');cr=n.nodes.new('ShaderNodeValToRGB');n.links.new(tc.outputs['Generated'],sx.inputs[0]);n.links.new(sx.outputs[0 if horizontal else 1],cr.inputs[0]);n.links.new(cr.outputs[0],e.inputs[0]);n.links.new(e.outputs[0],out.inputs[0]);el=cr.color_ramp.elements;cr.color_ramp.interpolation='EASE'
  while len(el)<len(stops):el.new(.5)
  for q,(p,c) in zip(el,stops):q.position=p;q.color=(*hexl(c),1)
  o.data.materials.append(m);o['strength']=strength;return o
def ramp(o):return next(n for n in o.data.materials[0].node_tree.nodes if n.type=='VALTORGB').color_ramp.elements
def _samp(st,x):
  st=[(p,hexl(c)) for p,c in st]
  if x<=st[0][0]:return st[0][1]
  for (a,ca),(b,cb) in zip(st,st[1:]):
    if x<=b:return vl(ca,cb,sst((x-a)/(b-a+1e-9)))
  return st[-1][1]
def blend(a,b,p):
  """a look between two looks (every ramp resampled to the same stops)"""
  A,B=[LOOKS[q] if isinstance(q,str) else q for q in (a,b)];n=[i/7 for i in range(8)];m=[i/3 for i in range(4)];g=lambda q:[(i/(len(q['gel'])-1),c) for i,c in enumerate(q['gel'])]
  return dict(bg=[(x,vl(_samp(A['bg'],x),_samp(B['bg'],x),p)) for x in n],floor=vl(hexl(A['floor']),hexl(B['floor']),p),gel=[vl(_samp(g(A),x),_samp(g(B),x),p) for x in m],card=[(x,vl(_samp(A['card'],x),_samp(B['card'],x),p)) for x in m],cs=lerp(A['cs'],B['cs'],p),L=tuple(vl(hexl(A['L'][i]),hexl(B['L'][i]),p) for i in (0,1)),key=vl(hexl(A['key']),hexl(B['key']),p),neon=tuple(vl(hexl(A['neon'][i]),hexl(B['neon'][i]),p) for i in (0,1)),dark=A['dark'] if p<.5 else B['dark'])
def recolor(P,q,gelmat=None,sets=True):
  """push a look into a stage that already exists: colour can flow with the story"""
  if sets:
    for e,(p,c) in zip(ramp(P['wall']),q['bg']):e.position=p;e.color=(*hexl(c),1)
    bsdf(P['floor'].data.materials[0]).inputs['Base Color'].default_value=(*hexl(q['floor']),1)
  if 'box' in P:
    for e,(p,c) in zip(ramp(P['box']),q['card']):e.position=p;e.color=(*hexl(c),1)
    pstrength(P['box']).default_value=q['cs']
  if 'pool' in P:P['pool'].data.color=hexl(q['gel'][1])
  for i,s_ in enumerate(('left','right')):
    for j in (1,2):ramp(P[s_])[j].color=(*hexl(q['L'][i]),1)
  P['back'].data.color=hexl(q['L'][1]);P['key'].data.color=hexl(q['key'])
  for i,r_ in enumerate(('ring','ring2')):
    if r_ in P:bsdf(P[r_].data.materials[0]).inputs['Emission Color'].default_value=(*hexl(q['neon'][i]),1)
  for gm in (gelmat if isinstance(gelmat,(list,tuple)) else [gelmat] if gelmat else []):
    for e,c in zip(next(n for n in gm.node_tree.nodes if n.type=='VALTORGB').color_ramp.elements,q['gel']):e.color=(*hexl(c),1)
def duo(m,center,flat=None):
  """gives a wall or floor two looks and a round front between them. m.wave = socket with the radius of the new colour"""
  n=m.node_tree;g=n.nodes.new('ShaderNodeNewGeometry');vm=n.nodes.new('ShaderNodeVectorMath');vm.operation='DISTANCE';vm.inputs[1].default_value=center;n.links.new(g.outputs['Position'],vm.inputs[0]);no=n.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.3;no.inputs['Detail'].default_value=1;n.links.new(g.outputs['Position'],no.inputs['Vector']);ma=n.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';ma.inputs[1].default_value=.9;n.links.new(no.outputs[0],ma.inputs[0]);n.links.new(vm.outputs['Value'],ma.inputs[2]);v=n.nodes.new('ShaderNodeValue');v.name='WAVE';v.outputs[0].default_value=-9;su=n.nodes.new('ShaderNodeMath');su.operation='SUBTRACT';n.links.new(v.outputs[0],su.inputs[0]);n.links.new(ma.outputs[0],su.inputs[1]);mr=n.nodes.new('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=-.16;mr.inputs[2].default_value=.16;n.links.new(su.outputs[0],mr.inputs[0]);mx=n.nodes.new('ShaderNodeMixRGB');n.links.new(mr.outputs[0],mx.inputs[0])
  if flat is None:
    a=next(x for x in n.nodes if x.type=='VALTORGB');e=next(x for x in n.nodes if x.type=='EMISSION');b=n.nodes.new('ShaderNodeValToRGB');b.color_ramp.interpolation='EASE'
    while len(b.color_ramp.elements)<len(a.color_ramp.elements):b.color_ramp.elements.new(.5)
    n.links.new(a.inputs[0].links[0].from_socket,b.inputs[0]);n.links.new(a.outputs[0],mx.inputs[1]);n.links.new(b.outputs[0],mx.inputs[2]);n.links.new(mx.outputs[0],e.inputs[0]);a.name='LA';b.name='LB'
  else:mx.name='FL';n.links.new(mx.outputs[0],bsdf(m).inputs['Base Color'])
  return m
def pour(P,a,b,u,gelmat=None):
  """the set changes from look a to look b while u goes 0..1: the new colour runs over the floor, then opens as a circle on the wall behind the subject; light, gel and neon follow"""
  A,B=blend(a,a,0),blend(b,b,0);W=P['wall'].data.materials[0].node_tree.nodes;Fm=P['floor'].data.materials[0].node_tree.nodes;x,y,z=P['c'];s=P['s']
  if 'WAVE' not in W:duo(P['wall'].data.materials[0],(x,P['wy'],z+.1*s));duo(P['floor'].data.materials[0],P['c'],True)
  for nm,q in (('LA',A),('LB',B)):
    for e,(k,c) in zip(W[nm].color_ramp.elements,q['bg']):e.position=k;e.color=(*c,1)
  Fm['FL'].inputs[1].default_value=(*A['floor'],1);Fm['FL'].inputs[2].default_value=(*B['floor'],1);u=max(0.,u)
  Fm['WAVE'].outputs[0].default_value=99. if u>=1 else (-.5+4.1*(u/.55)**1.5)*s;W['WAVE'].outputs[0].default_value=99. if u>=1 else (-.45+4.1*(max(0,u-.27)/.73)**1.35)*s
  recolor(P,blend(a,b,sst((u-.20)/.62)),gelmat,sets=False)
def pstrength(o):return next(n for n in o.data.materials[0].node_tree.nodes if n.type=='EMISSION').inputs[1]
def aim(o,to):o.rotation_mode='QUATERNION';o.rotation_quaternion=(Vector(to)-Vector(o.location)).to_track_quat('-Z','Y')
def area(loc,to,size,col,e,size_y=None,glossy=True):
  l=bpy.data.lights.new('l','AREA');l.size=size;l.color=hexl(col);l.energy=e
  if size_y:l.shape='RECTANGLE';l.size_y=size_y
  o=link(bpy.data.objects.new('l',l));o.location=loc;aim(o,to);o.visible_glossy=glossy;return o
def stage(look='night',c=(0,0,.6),s=1.,floor_rough=.20,box=True,neon=True,wall=3.4,pool=True):
  """The whole set around point c, scaled by s: gradient wall, polished floor, hidden light box behind the gel, two side strips, top softbox, neon ring. Returns the parts so they can be animated."""
  q=LOOKS[look] if isinstance(look,str) else look;x,y,z=c;P={'c':c,'s':s,'wy':y+wall*s}
  P['wall']=panel((x,y+wall*s,z+.45*s),(math.pi/2,0,0),(12*s,7*s),q['bg'],1.0)
  bpy.ops.mesh.primitive_plane_add(size=16*s,location=(x,y,z-.6*s));f=bpy.context.object;f.name='floor';f.data.materials.append(mat('floor',q['floor'],0,floor_rough));P['floor']=f
  if box:P['box']=only(panel((x,y+1.15*s,z+.15*s),(math.pi/2,0,0),(2.7*s,2.4*s),q['card'],q['cs']),camera=False,diffuse=False,glossy=False,shadow=False)
  for k,sx,col in (('left',-1,q['L'][0]),('right',1,q['L'][1])):P[k]=only(panel((x+sx*1.55*s,y+.15*s,z+.25*s),(math.pi/2,0,-sx*math.radians(78)),(.55*s,2.3*s),[(0,'#000000'),(.25,col),(.75,col),(1,'#000000')],9.),camera=False,transmission=False)
  P['top']=only(panel((x,y-.5*s,z+1.9*s),(math.radians(20),0,0),(1.7*s,.8*s),[(0,'#000000'),(.5,q['key']),(1,'#000000')],7.),camera=False)
  P['front']=only(panel((x+.9*s,y-2.6*s,z+1.0*s),(math.radians(74),0,math.radians(20)),(1.5*s,1.9*s),[(0,'#000000'),(.3,q['key']),(.8,q['key']),(1,'#000000')],2.6),camera=False,transmission=False)
  P['key']=area((x-.8*s,y-2.4*s,z+2.*s),c,1.5*s,q['key'],(120 if q['dark'] else 100)*s*s,glossy=False);P['back']=area((x,y+2.2*s,z+1.1*s),c,1.8*s,q['L'][1],60*s*s,glossy=False)
  if pool:P['pool']=area((x,y,z-.18*s),(x,y,z-2*s),.55*s,q['gel'][1],9*s*s,glossy=False);P['pool'].visible_transmission=False;P['pool'].visible_camera=False      # coloured glow under the gel; pool=False when the subject is a real object
  if neon:
    P['ring'],P['ring_v']=ring((x,y+1.9*s,z+.35*s),1.05*s,q['neon'][0],11,.017*s);P['ring2'],P['ring2_v']=ring((x,y+1.95*s,z+.35*s),1.20*s,q['neon'][1],7,.009*s)
  return P
def neonmat(col,es,cam=.16):
  """tube keeps its colour for the camera while its full power lights the set"""
  m=mat('neon','#000000',0,.3,col,es);n=m.node_tree;b=bsdf(m);v=n.nodes.new('ShaderNodeValue');v.outputs[0].default_value=es;lp=n.nodes.new('ShaderNodeLightPath');mr=n.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value=1;mr.inputs[4].default_value=cam;n.links.new(lp.outputs['Is Camera Ray'],mr.inputs[0]);mu=n.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';n.links.new(v.outputs[0],mu.inputs[0]);n.links.new(mr.outputs[0],mu.inputs[1]);n.links.new(mu.outputs[0],b.inputs['Emission Strength']);return m,v.outputs[0]
def ring(loc,r,col,es,th=.018):
  bpy.ops.mesh.primitive_torus_add(location=loc,rotation=(math.pi/2,0,0),major_radius=r,minor_radius=th,major_segments=128,minor_segments=12);o=bpy.context.object;m,v=neonmat(col,es);o.data.materials.append(m);bpy.ops.object.shade_smooth();return o,v
# ------------------------------------------------ gel and the freeze front
def _front(n,z0,z1,axis=2,noise=.10):
  """0..1 position of a surface point along the front (with a wavy edge); returns the socket"""
  g=n.nodes.new('ShaderNodeNewGeometry');sx=n.nodes.new('ShaderNodeSeparateXYZ');n.links.new(g.outputs['Position'],sx.inputs[0]);mr=n.nodes.new('ShaderNodeMapRange');mr.clamp=False;mr.inputs[1].default_value=z0;mr.inputs[2].default_value=z1;n.links.new(sx.outputs[axis],mr.inputs[0]);no=n.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=4.5/max(.05,(z1-z0));no.inputs['Detail'].default_value=1.5;n.links.new(g.outputs['Position'],no.inputs['Vector']);ma=n.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';ma.inputs[1].default_value=noise*2;n.links.new(no.outputs[0],ma.inputs[0]);n.links.new(mr.outputs[0],ma.inputs[2]);su=n.nodes.new('ShaderNodeMath');su.operation='SUBTRACT';su.inputs[1].default_value=noise;n.links.new(ma.outputs[0],su.inputs[0]);return su.outputs[0]
def cut(m,z0,z1,keep='below',glow=None,width=.030,strength=5.,axis=2,noise=.10):
  """Clips a finished material at a moving front. keep 'below' = the real object that appears, 'above' = the gel that leaves. Returns the socket to animate (0..1)."""
  n=m.node_tree;out=outn(m);src=out.inputs[0].links[0].from_socket;ph=_front(n,z0,z1,axis,noise);v=n.nodes.new('ShaderNodeValue');v.outputs[0].default_value=0.
  c=n.nodes.new('ShaderNodeMath');c.operation='LESS_THAN' if keep=='below' else 'GREATER_THAN';n.links.new(ph,c.inputs[0]);n.links.new(v.outputs[0],c.inputs[1]);last=src
  if glow:
    d=n.nodes.new('ShaderNodeMath');d.operation='SUBTRACT';n.links.new(ph,d.inputs[0]);n.links.new(v.outputs[0],d.inputs[1]);ab=n.nodes.new('ShaderNodeMath');ab.operation='ABSOLUTE';n.links.new(d.outputs[0],ab.inputs[0]);k=n.nodes.new('ShaderNodeMapRange');k.inputs[1].default_value=0;k.inputs[2].default_value=width;k.inputs[3].default_value=1;k.inputs[4].default_value=0;n.links.new(ab.outputs[0],k.inputs[0]);e=n.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*hexl(glow),1);e.inputs[1].default_value=strength;mx=n.nodes.new('ShaderNodeMixShader');n.links.new(k.outputs[0],mx.inputs[0]);n.links.new(last,mx.inputs[1]);n.links.new(e.outputs[0],mx.inputs[2]);last=mx.outputs[0]
  tr=n.nodes.new('ShaderNodeBsdfTransparent');mi=n.nodes.new('ShaderNodeMixShader');n.links.new(c.outputs[0],mi.inputs[0]);n.links.new(tr.outputs[0],mi.inputs[1]);n.links.new(last,mi.inputs[2]);n.links.new(mi.outputs[0],out.inputs[0]);return v.outputs[0]
def gel(cols,z0=0.,z1=1.2,rough=.035,trans=.96,ior=1.34,absorb=0.,film=0.):
  """Jelly: clear body, wet skin, colour that runs from cols[0] at z0 to cols[-1] at z1, tinted shadow"""
  m=bpy.data.materials.new('gel');m.use_nodes=True;n=m.node_tree;b=bsdf(m);out=outn(m);ph=_front(n,z0,z1,2,.22);cr=n.nodes.new('ShaderNodeValToRGB');n.links.new(ph,cr.inputs[0]);el=cr.color_ramp.elements;cr.color_ramp.interpolation='EASE'
  while len(el)<len(cols):el.new(.5)
  for i,(q,c) in enumerate(zip(el,cols)):q.position=i/(len(cols)-1);q.color=(*hexl(c),1)
  n.links.new(cr.outputs[0],b.inputs['Base Color'])
  for a,v in {'Roughness':rough,'Transmission Weight':trans,'IOR':ior,'Coat Weight':1.,'Coat Roughness':.015,'Coat IOR':1.5}.items():b.inputs[a].default_value=v
  if film:b.inputs['Thin Film Thickness'].default_value=film;b.inputs['Thin Film IOR'].default_value=1.38
  lp=n.nodes.new('ShaderNodeLightPath');tr=n.nodes.new('ShaderNodeBsdfTransparent');mix=n.nodes.new('ShaderNodeMixShader');n.links.new(cr.outputs[0],tr.inputs[0]);n.links.new(lp.outputs['Is Shadow Ray'],mix.inputs[0]);n.links.new(b.outputs[0],mix.inputs[1]);n.links.new(tr.outputs[0],mix.inputs[2]);n.links.new(mix.outputs[0],out.inputs[0])
  if absorb:va=n.nodes.new('ShaderNodeVolumeAbsorption');va.inputs[0].default_value=(*hexl(cols[len(cols)//2]),1);va.inputs[1].default_value=absorb;n.links.new(va.outputs[0],out.inputs[1])
  return m
def put(o,V,F,N=None):
  """swap the mesh of o for new geometry (the gel gets a new skin every frame)"""
  old=o.data;me=bpy.data.meshes.new('gel')
  if len(V):
    me.vertices.add(len(V));me.vertices.foreach_set('co',np.asarray(V,np.float32).ravel());me.loops.add(len(F)*3);me.loops.foreach_set('vertex_index',np.asarray(F,np.int32).ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),3,np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));me.update()
    if N is not None:me.normals_split_custom_set_from_vertices(np.asarray(N,np.float32))
  for m in old.materials:me.materials.append(m)
  o.data=me;bpy.data.meshes.remove(old);return o
def blank(name,m):me=bpy.data.meshes.new(name);me.materials.append(m);return link(bpy.data.objects.new(name,me))
# ------------------------------------------------ camera and keys
def camera(fn,rng,lens=50,fstop=5.,shift=0.,near=.005):
  """fn(t)->(location,look at[,focus point[,lens]]). One key per plate frame."""
  c=bpy.data.cameras.new('cam');c.lens=lens;c.sensor_fit='VERTICAL';c.sensor_height=36;c.shift_y=shift;c.clip_start=near;o=link(bpy.data.objects.new('cam',c));bpy.context.scene.camera=o;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;o.rotation_mode='QUATERNION';pv=None
  for f in range(rng[0]-1,rng[1]+2):
    r=fn(f/RFPS);loc,to=r[0],r[1];foc=r[2] if len(r)>2 and r[2] else to;q=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y')
    if pv and pv.dot(q)<0:q.negate()
    pv=q.copy();o.location=loc;o.rotation_quaternion=q;c.dof.focus_distance=(Vector(foc)-Vector(loc)).length;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);c.dof.keyframe_insert('focus_distance',frame=f)
    if len(r)>3:c.lens=r[3];c.keyframe_insert('lens',frame=f)
  return o
def anim(o,rng,fn):
  for f in range(rng[0]-1,rng[1]+2):
    for k,v in fn(f/RFPS).items():setattr(o,k,v);o.keyframe_insert(k,frame=f)
def asock(sock,rng,fn):
  for f in range(rng[0]-1,rng[1]+2):sock.default_value=fn(f/RFPS);sock.keyframe_insert('default_value',frame=f)
def alight(l,rng,fn):
  for f in range(rng[0]-1,rng[1]+2):l.data.energy=fn(f/RFPS);l.data.keyframe_insert('energy',frame=f)
def group(objs,name='g'):
  e=link(bpy.data.objects.new(name,None))
  for o in objs:
    if o.parent is None:o.parent=e
  return e
# ------------------------------------------------ real models (Poly Haven, CC0: free for commercial use, no credit needed)
def fetch(a,res='2k'):
  d=f'{ASSETS}/{a}';g=f'{d}/{a}.gltf'
  if os.path.exists(g):return g
  def get(u,p):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    if subprocess.run(['curl','-sf','-A','haider-cinema-3d','-o',p,u]).returncode:raise RuntimeError(f'cannot download {u}: no network to polyhaven.com here. Use objects.py (phone, laptop, mouse, podium, word, plate...) or a .gltf the user sends, placed at {g}')
  get(f'https://api.polyhaven.com/files/{a}',f'{d}/files.json');j=json.load(open(f'{d}/files.json'))['gltf'];j=j.get(res) or j[sorted(j)[0]];j=j['gltf']
  for k,v in j['include'].items():get(v['url'],f'{d}/{k}')
  get(j['url'],g);return g
CLEAR={'alarm_clock_01','wall_clock','vintage_pocket_watch','pocket_watch','mantel_clock_01','vintage_grandfather_clock_01','vintage_telephone_wall_clock','digital_wrist_watch','lightbulb_01','Lantern_01','vintage_oil_lamp','magnifying_glass_01','round_spectacles','seadogs_compass','industrial_pipe_lamp'}
def model(a,res='2k',scale=1.,loc=(0,0,0),rot=(0,0,0),size=None,ground=True,glass=None):
  """imports a real model as one empty with its parts; size = longest side in metres; ground=True stands it on loc. glass=True: see through its glass (clock, bulb, lantern), False: keep it as a dark lens (camera), None: decided by the list CLEAR"""
  old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=os.path.abspath(fetch(a,res)));new=[o for o in bpy.data.objects if o not in old];bpy.context.view_layer.update();ms=[o for o in new if o.type=='MESH'];C=np.array([list(o.matrix_world@Vector(v)) for o in ms for v in o.bound_box]);lo,hi=C.min(0),C.max(0);k=scale*(size/(hi-lo).max() if size else 1.);e=link(bpy.data.objects.new(a,None))
  for o in new:
    if o.parent is None:o.parent=e;o.location=Vector(o.location)-Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2] if ground else (lo[2]+hi[2])/2))
  e.scale=(k,)*3;e.rotation_mode='XYZ';e.rotation_euler=rot;e.location=loc;bpy.context.view_layer.update();(a in CLEAR if glass is None else glass) and clearglass(e,a);return e
def clearglass(e,name=''):
  """light goes through the glass of clocks, bulbs, lanterns: without this everything behind the glass is black"""
  for m in {sl.material for o in tree(e) if o.type=='MESH' for sl in o.material_slots if sl.material and sl.material.node_tree}:
    b=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if not b:continue
    n=m.node_tree
    if 'glass' in m.name.replace(name,'').lower():      # the exported files lose the clear glass: give it back
      for k in ('Base Color','Alpha','Roughness','Metallic'):
        for l in list(b.inputs[k].links):n.links.remove(l)
      b.inputs['Base Color'].default_value=(.96,.98,1,1);b.inputs['Alpha'].default_value=1;b.inputs['Roughness'].default_value=.02;b.inputs['Metallic'].default_value=0;b.inputs['IOR'].default_value=1.2;b.inputs['Specular IOR Level'].default_value=.22;b.inputs['Transmission Weight'].default_value=1
    if not (b.inputs['Transmission Weight'].is_linked or b.inputs['Transmission Weight'].default_value>.05):continue
    out=outn(m);src=out.inputs[0].links[0].from_socket;lp=n.nodes.new('ShaderNodeLightPath');mx=n.nodes.new('ShaderNodeMath');mx.operation='MAXIMUM';n.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);n.links.new(lp.outputs['Is Diffuse Ray'],mx.inputs[1]);tr=n.nodes.new('ShaderNodeBsdfTransparent');mi=n.nodes.new('ShaderNodeMixShader');n.links.new(mx.outputs[0],mi.inputs[0]);n.links.new(src,mi.inputs[1]);n.links.new(tr.outputs[0],mi.inputs[2]);n.links.new(mi.outputs[0],out.inputs[0])
def tree(e):
  out=[];st=[e]
  while st:
    o=st.pop();out.append(o);st+=list(o.children)
  return out
def trimesh(e):
  """world-space triangles of an object and its children (modifiers applied): input for sdf.from_mesh"""
  bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();VV=[];FF=[];n=0
  for o in tree(e):
    if o.type not in ('MESH','CURVE','FONT') or o.hide_render:continue
    ev=o.evaluated_get(dg);m=ev.to_mesh();m.calc_loop_triangles();v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',f);M=np.array(o.matrix_world,np.float32);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3];VV.append(v);FF.append(f.reshape(-1,3)+n);n+=len(v);ev.to_mesh_clear()
  return np.concatenate(VV),np.concatenate(FF)
def cutall(e,z0,z1,keep='below',glow=None,**k):
  """puts the freeze front on every material of a real model; returns the sockets"""
  S=[];seen=set()
  for o in tree(e):
    if o.type!='MESH':continue
    for sl in o.material_slots:
      if sl.material and sl.material.name not in seen:seen.add(sl.material.name);S.append(cut(sl.material,z0,z1,keep,glow,**k))
  return S
