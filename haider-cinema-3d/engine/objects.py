"""Ready objects built in code (all real-world size unless said). Each returns one empty (root) that can be moved, animated, or handed to the gel as a target: S.from_mesh(G,*trimesh(root),key='name')."""
from kit import *
import sdf as S
def bevelbox(name,size,loc,m,bev=.003,seg=3):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=seg
  o.data.materials.append(m);o.data.polygons.foreach_set('use_smooth',[True]*6);o.modifiers.new('w','WEIGHTED_NORMAL');return o
def rawmesh(name,V,F,m,smooth=True):
  me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.update();me.materials.append(m)
  if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
  return link(bpy.data.objects.new(name,me))
def lathe(prof,m,n=128,name='lathe'):
  k=len(prof);return rawmesh(name,[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in prof for i in range(n)],[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)],m)
def screenmat(path,strength=1.1,seq=None,rough=.2):
  """glowing screen. path = picture, or first picture of a numbered sequence with seq=(first plate frame, count)"""
  m=mat('screen','#000000',0,rough);n=m.node_tree;i=n.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(path));b=bsdf(m)
  if seq:i.image.source='SEQUENCE';u=i.image_user;u.frame_start,u.frame_duration=seq;u.frame_offset=0;u.use_auto_refresh=True
  n.links.new(i.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=strength;return m
def paper(path,rough=.6):
  m=mat('paper','#FFFFFF',0,rough);n=m.node_tree;i=n.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(path));n.links.new(i.outputs[0],bsdf(m).inputs['Base Color']);return m
def sheet(name,w,h,m,loc=(0,0,0),nx=1,ny=1,curl=0.,corner=0.):
  """flat or curled sheet with UVs, lying in x-y, top toward +y"""
  V=[];U=[]
  for j in range(ny+1):
    for i in range(nx+1):u,v=i/nx,j/ny;V.append((w*(u-.5),h*(v-.5),curl*((u-.5)**2*2+(v-.5)**2+(u-.5)*(v-.5))));U.append((u,v))
  F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)];o=rawmesh(name,V,F,m);l=o.data.uv_layers.new()
  for p in o.data.polygons:
    for q in p.loop_indices:l.data[q].uv=U[o.data.loops[q].vertex_index]
  o.location=loc;return o
def phone(screen=None,strength=1.2,seq=None,size=.86,body='#5A5D70',metal=1.):
  """modern phone standing up, screen toward the camera (-y). size = height in metres of the prop"""
  k=size/.150;w,h,t=.0715*k,.150*k,.0082*k;fr=mat('frame',body,metal,.22);gl=mat('glass','#030305',0,.06,Coat_Weight=1.);p=[bevelbox('body',(w,t,h),(0,0,h/2),fr,.0104*k,8)]
  p[0].modifiers['b'].limit_method='NONE';f=bevelbox('front',(w*.965,t*.12,h*.982),(0,-t*.47,h/2),gl,.0092*k,8);f.modifiers['b'].width=t*.05;p.append(f)
  if screen:s=sheet('scr',w*.925,h*.955,screenmat(screen,strength,seq),(0,-t*.545,h/2));s.rotation_mode='XYZ';s.rotation_euler=(math.pi/2,0,0);p.append(s)
  c=bevelbox('cam',(w*.30,t*.4,w*.62),(w*.26,t*.62,h*.84),fr,t*.18,4);p.append(c)
  for i in (0,1):L=lathe([(.0001,0),(.0078*k,0),(.0086*k,-.0008*k),(.0086*k,.002*k)],gl);L.rotation_mode='XYZ';L.rotation_euler=(-math.pi/2,0,0);L.location=(w*.26,t*.86,h*.84+(i*2-1)*w*.15);p.append(L)
  return group(p,'phone')
def mouse(glow='#19D3FF',size=1.):
  m=mat('ms','#0A0A0D',0,.36,Coat_Weight=.4,Coat_Roughness=.2);mr=mat('rub','#060606',0,.8);mg=mat('glow','#000000',0,.4,glow,7);N=64;Kk=20;V=[];F=[]
  def r(a):
    c,s=math.cos(a),math.sin(a);n=2.7;d=(abs(c/.031)**n+abs(s/.058)**n)**(-1/n);x,y=d*c,d*s;return x*(1-.13*math.exp(-((y-.004)/.022)**2)),y
  for k in range(Kk+1):
    p=k/Kk*math.pi/2;w=math.cos(p)**.55 if k<Kk else 0.;h=math.sin(p)**.9
    for i in range(N):x,y=r(2*math.pi*i/N);yy=y*w-.006*h;V.append((x*w,yy,.003+h*max(.036*(1-.32*((yy+.012)/.06)**2),.01)))
  F=[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(Kk) for i in range(N)];b=rawmesh('mouse',V,F,m);s=b.modifiers.new('sol','SOLIDIFY');s.thickness=.0022;s.offset=-1;cs=[]
  for sz,loc in (((.0011,.056,.05),(0,.036,.03)),((.07,.001,.05),(0,.008,.036)),((.0085,.024,.05),(0,.032,.036))):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);c=bpy.context.object;c.scale=sz;c.hide_render=True;q=b.modifiers.new('c','BOOLEAN');q.object=c;q.operation='DIFFERENCE';q.solver='EXACT';cs.append(c)
  bpy.ops.mesh.primitive_cylinder_add(radius=.0105,depth=.0062,location=(0,.032,.0245),rotation=(0,math.pi/2,0),vertices=64);w=bpy.context.object;w.data.materials.append(mr);x=w.modifiers.new('b','BEVEL');x.width=.0012;x.segments=3;bpy.ops.object.shade_smooth()
  bpy.ops.mesh.primitive_uv_sphere_add(radius=1,location=(0,-.004,.004));g=bpy.context.object;g.scale=(.0275,.052,.022);g.data.materials.append(mr)
  bpy.ops.mesh.primitive_torus_add(location=(0,0,.0025),major_radius=.03,minor_radius=.0012,major_segments=96);t=bpy.context.object;t.scale=(.98,1.86,1);t.data.materials.append(mg);e=group([b,w,g,t]+cs,'mouse');e.scale=(size,)*3;return e
def laptop(screen,strength=1.1,seq=None,tilt=74,size=1.):
  """aluminium laptop, .33 m wide, hinge at the back, screen picture 16:10"""
  al=mat('alu','#A9ABB6',1,.26);bk=mat('key','#0A0A0D',0,.42);tp=mat('tp','#93969F',1,.4);P=[bevelbox('base',(.33,.225,.012),(0,0,.006),al,.004)]
  for r in range(5):
    for c in range(14):
      if r==4 and 3<c<9:continue
      P.append(bevelbox('k',(.0166,.0162,.002),(-.1305+c*.0201,.072-r*.0192,.0128),bk,.0006,2))
  P+=[bevelbox('sp',(.098,.0162,.002),(-.01,.072-4*.0192,.0128),bk,.0006,2),bevelbox('tpd',(.12,.07,.0006),(0,-.068,.0122),tp,.0002,1)]
  lid=bevelbox('lid',(.33,.212,.006),(0,.106,0),al,.003);bz=bevelbox('bz',(.322,.204,.0006),(0,.106,.0032),bk,.0002,1);sc=sheet('scr',.314,.19625,screenmat(screen,strength,seq,.25),(0,.107,.004));g=group([lid,bz,sc],'lid');g.location=(0,.108,.0125);g.rotation_mode='XYZ';g.rotation_euler=(math.radians(tilt),0,0);e=group(P+[g],'laptop');e.scale=(size,)*3;return e
def impeller(m=None,R=.05,H=.055):
  m=m or mat('ti','#C9C7D1',1,.22);sf=lambda u:(.0095+(R-.0095)*(u**2.4),H-.001-(H-.008)*(1-(1-u)**1.9));o=[lathe([(.0001,H),(.008,H),(.0095,H-.001)]+[sf(i/24) for i in range(1,25)]+[(R,.0045),(R-.001,.003),(.018,.003),(.018,0),(.0001,0)],m,name='hub')]
  for b in range(14):
    u0=.34 if b%2 else .05;V=[];F=[]
    for i in range(27):
      u=u0+i/26*(.95-u0);r,z=sf(u);r2=max(r,r+(R*.62-r)*(1-u)**.8*.95);z2=z+.0135*u+.004
      for j in range(9):q=j/8;rr=lerp(r-.0004,r2,q);a=2*math.pi*b/14+1.15*(u**.9)-.55*(1-u)*q;V.append((rr*math.cos(a),rr*math.sin(a),lerp(z-.0008,z2,q)))
    F=[(i*9+j,i*9+j+1,(i+1)*9+j+1,(i+1)*9+j) for i in range(26) for j in range(8)];x=rawmesh('bl',V,F,m);s=x.modifiers.new('s','SOLIDIFY');s.thickness=.0011;s.offset=0;o.append(x)
  return group(o,'impeller')
def podium(r=.1,h=.09,glow='#6A3DFF',body='#0B0B14'):
  st=mat('ped',body,.1,.18,Coat_Weight=1.);m,v=neonmat(glow,6,.2);p=lathe([(.0001,h),(r*.96,h),(r,h-.004),(r,0)],st);bpy.ops.mesh.primitive_torus_add(location=(0,0,h-.012),major_radius=r*1.004,minor_radius=.0024,major_segments=128);t=bpy.context.object;t.data.materials.append(m);e=group([p,t],'podium');return e,v
def word(txt,font,m,height=.4,width=None,depth=.05,puff=0.,grow=0.,round_=.015,n=220,center=(0,0,0)):
  """a solid 3D word in any language and any material (chrome, gold, leather...). Arabic letters stay joined."""
  w=width or height*3.4;G=S.Grid((center[0]-w*.62,center[1]-depth*1.6-.02,center[2]-height*.75),(center[0]+w*.62,center[1]+depth*1.6+.02,center[2]+height*.75),n);D=S.soft(S.from_text(G,txt,font,height,width,center,depth,puff,round_,grow),.8);V,F,N=S.mesh(G,D,0.);o=blank('word',m);put(o,V,F,N);return o
def plate(txt,font,w=.5,h=.15,metal='#D9780F',ink='#0A0705',tilt=74):
  """engraved metal name plate"""
  from PIL import Image,ImageDraw,ImageFont
  W,H=1600,int(1600*h/w);im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im);f=ImageFont.truetype(font,int(H*.56),layout_engine=ImageFont.Layout.RAQM);kw={} if all(ord(c)<1000 for c in txt) else dict(direction='rtl');d.text((W/2,H*.47),txt,font=f,fill=255,anchor='mm',**kw);d.rounded_rectangle((W*.022,H*.08,W*.978,H*.92),H*.07,outline=255,width=max(3,H//42));os.makedirs('tex',exist_ok=True);p=os.path.abspath('tex/plate.png');im.save(p)
  m=mat('gold',metal,1,.28);n=m.node_tree;b=bsdf(m);i=n.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(p);mx=n.nodes.new('ShaderNodeMixRGB');mx.inputs[1].default_value=(*hexl(metal),1);mx.inputs[2].default_value=(*hexl(ink),1);n.links.new(i.outputs[0],mx.inputs[0]);n.links.new(mx.outputs[0],b.inputs['Base Color']);bu=n.nodes.new('ShaderNodeBump');bu.invert=True;bu.inputs['Strength'].default_value=.6;bu.inputs['Distance'].default_value=.004;n.links.new(i.outputs[0],bu.inputs['Height']);n.links.new(bu.outputs[0],b.inputs['Normal'])
  e=group([sheet('pl',w,h,m,(0,0,.0115)),bevelbox('pb',(w*1.02,h*1.06,.022),(0,0,0),mat('gold2',metal,1,.2),.004)],'plate');e.rotation_mode='XYZ';e.rotation_euler=(math.radians(tilt),0,0);return e
METALS=dict(chrome=('#F2F0F8',1,.06),gold=('#FFB13B',1,.16),rose=('#F08A7A',1,.18),titanium=('#C9C7D1',1,.24),black=('#0A0A0E',.4,.25))
def metal(kind='chrome'):c,m,r=METALS[kind];return mat(kind,c,m,r)
def chromecard(c=(0,0,.6),s=1.,strength=2.):
  """sky and horizon that flat chrome needs in front of it, seen only in reflections. Put it behind the camera."""
  o=panel((c[0],c[1]-6*s,c[2]+1.6*s),(math.pi/2,0,math.pi),(16*s,11*s),[(0,'#06060F'),(.22,'#3C6E8C'),(.30,'#DDF4FF'),(.335,'#FFFFFF'),(.345,'#0A0624'),(.40,'#2A1C78'),(.47,'#B9A6EE'),(.55,'#FFFFFF'),(.565,'#59C8F2'),(.62,'#F4FAFF'),(.63,'#0A0624'),(.75,'#4A2AB0'),(.9,'#FFFFFF')][:13],strength);return only(o,camera=False,diffuse=False,shadow=False,transmission=False)
