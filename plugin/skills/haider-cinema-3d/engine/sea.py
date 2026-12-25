"""Real sea: waves from an ocean spectrum (Tessendorf, FFT), swells that lift an object, rings around every splash, foam, a last second that flows back into the first one.
Under a real sky photo it reflects sun and clouds by itself: put a board with the sky behind it (layers.board + layers.picmat), or a world picture."""
import kit as K
from kit import *
class Ocean:
  """Tessendorf waves (FFT). 1 unit = about 8 m of real sea, so it moves slowly and looks big"""
  def __init__(s,N=256,L=4.2,g=1.25,wind=(-.30,-1.),V=1.25,Hs=.085,chop=.85,seed=5):
    s.N,s.L,s.g,s.chop=N,L,g,chop;k=2*np.pi*np.fft.fftfreq(N,L/N);kx,ky=np.meshgrid(k,k,indexing='ij');s.kx,s.ky=kx,ky;kk=np.hypot(kx,ky);kk[0,0]=1;w=np.array(wind)/np.hypot(*wind);c=(kx*w[0]+ky*w[1])/kk;Lw=V*V/g
    P=np.exp(-1/(kk*Lw)**2)/kk**4*(c**2*.85+.15)*np.where(c<0,.18,1)*np.exp(-(kk*.018)**2);P[0,0]=0;r=np.random.default_rng(seed);s.h0=(r.normal(size=(N,N))+1j*r.normal(size=(N,N)))*np.sqrt(P/2);s.h0c=np.conj(np.roll(np.flip(s.h0,(0,1)),1,(0,1)));s.w=np.sqrt(g*kk);s.kk=kk;s.a=1.;s.a=Hs/(4*s.at(0)[0].std())
  def at(s,t):
    e=np.exp(1j*s.w*t);H=(s.h0*e+s.h0c*np.conj(e))*s.a;f=np.fft.ifft2;q=s.N**2;h=f(H).real*q;dx=f(-1j*s.kx/s.kk*H).real*q;dy=f(-1j*s.ky/s.kk*H).real*q
    jx=f(s.kx**2/s.kk*H).real*q;jy=f(s.ky**2/s.kk*H).real*q;jxy=f(s.kx*s.ky/s.kk*H).real*q;c=s.chop;J=(1-c*jx)*(1-c*jy)-(c*jxy)**2;return h,-c*dx,-c*dy,J
class Sea:
  """A block of real sea with cut sides (seen from outside it looks like a slab of resin).
  sea=Sea(x=(-2.2,2.2),y=(-.7,5.7)); sea.bulge(x,y,width,fn(t)->height); sea.ring(t0,x,y,height); sea.loop=film length; sea.set(t) on every frame"""
  loop=None
  def __init__(s,x=(-2.2,2.2),y=(-.7,5.74),depth=.88,colors=('#0B0A20','#16204A','#1F4F7A','#5FB6C4'),**ocean):
    s.o=Ocean(**ocean);c=s.o.L/s.o.N;nx=int((x[1]-x[0])/c)+1;ny=int((y[1]-y[0])/c)+1;s.nx,s.ny=nx,ny;X=np.linspace(*x,nx);Y=np.linspace(*y,ny);s.X,s.Y=np.meshgrid(X,Y,indexing='ij');s.ix=np.arange(nx)%s.o.N;s.iy=np.arange(ny)%s.o.N
    ed=np.minimum(np.minimum(s.X-x[0],x[1]-s.X),np.minimum(s.Y-y[0],y[1]-s.Y));s.ed=np.clip(ed/.10,0,1);s.bul=[];s.ev=[];s.depth=depth
    I=lambda i,j:i*ny+j;i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij');a,b,c_,d=[q.ravel() for q in (I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1))];top=np.stack([a,b,c_,d],1)
    B=np.concatenate([[I(k,0) for k in range(nx)],[I(nx-1,k) for k in range(1,ny)],[I(k,ny-1) for k in range(nx-2,-1,-1)],[I(0,k) for k in range(ny-2,0,-1)]]);s.B=B;n=nx*ny;m=len(B);k=np.arange(m);side=np.stack([n+k,n+m+k,n+m+(k+1)%m,n+(k+1)%m],1);F=np.concatenate([top,side]);s.nf=len(top)
    me=bpy.data.meshes.new('sea');me.vertices.add(n+2*m);me.loops.add(len(F)*4);me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,len(F)*4,4,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),4,np.int32));mi=np.zeros(len(F),np.int32);mi[len(top):]=1;me.polygons.foreach_set('material_index',mi);sm=np.ones(len(F),bool);sm[len(top):]=False;me.polygons.foreach_set('use_smooth',sm);me.attributes.new('foam','FLOAT','POINT');me.attributes.new('hh','FLOAT','POINT')
    s.m=watermat(colors);me.materials.append(s.m);me.materials.append(resinmat(depth));s.ob=link(bpy.data.objects.new('sea',me));s.set(0)
  def bulge(s,x,y,sig,fn):s.bul.append((x,y,sig,fn));return s
  def ring(s,t0,x,y,A=.05,c=.85,d=1.5,w=.16):s.ev.append((t0,x,y,A,c,d,w));return s
  def set(s,t):
    h,dx,dy,J=s.o.at(t)
    if s.loop and t>s.loop-1.3:      # the last second flows into the waves of the first one, so the reel starts again without a jump
      w=min(1,max(0,(t-s.loop+1.3)/1.3));w=w*w*(3-2*w);h2=s.o.at(t-s.loop);h,dx,dy,J=[a*(1-w)+b*w for a,b in zip((h,dx,dy,J),h2)]
    ii=np.ix_(s.ix,s.iy);Z=h[ii].copy();DX=dx[ii]*s.ed;DY=dy[ii]*s.ed;foam=np.clip((.42-J[ii])/.40,0,1)*.8
    for x,y,sig,fn in s.bul:
      a=fn(t)
      if abs(a)>1e-4:r2=((s.X-x)**2+(s.Y-y)**2)/sig**2;q=np.exp(-r2);Z+=a*q;foam=foam+.16*min(1,abs(a)*4)*np.exp(-(np.sqrt(r2)-1.15)**2/.05)
    for t0,x,y,A,c,d,w in s.ev:
      u=t-t0
      if 0<u<4.5:
        r=np.hypot(s.X-x,s.Y-y);f=r-c*u-.05;e=A*math.exp(-d*u)*min(1,u/.05);W=w*(1+.5*u);Z+=e*np.exp(-(f/W)**2)*np.cos(5.2*f/W)-e*.9*np.exp(-(r/(.16+.12*u))**2)*math.cos(9*u)*math.exp(-2.2*u);foam=foam+np.clip(e/.05,0,1)*np.exp(-(f/(W*.42))**2)*.26+np.exp(-(r/(.10+.45*u))**2)*math.exp(-1.6*u)*np.clip(A/.06,0,1)*.26
    me=s.ob.data;n=s.nx*s.ny;m=len(s.B);P=np.empty((n+2*m,3),np.float32);P[:n,0]=(s.X+DX).ravel();P[:n,1]=(s.Y+DY).ravel();P[:n,2]=Z.ravel();P[n:n+m]=P[s.B];P[n+m:]=P[s.B];P[n+m:,2]=-s.depth;me.vertices.foreach_set('co',P.ravel());q=np.zeros(n+2*m,np.float32);q[:n]=np.clip(foam,0,1).ravel();me.attributes['foam'].data.foreach_set('value',q);q[:n]=Z.ravel();me.attributes['hh'].data.foreach_set('value',q);me.update();s.t=t;s.Z=Z
    s.m.node_tree.nodes['T'].outputs[0].default_value=t
def _n(m,t,**k):
  n=m.node_tree.nodes.new(t)
  for a,v in k.items():setattr(n,a,v)
  return n
def math_(m,op,a,b=None,c=None):
  n=_n(m,'ShaderNodeMath',operation=op);L=m.node_tree.links
  for i,v in enumerate((a,b,c)):
    if v is None:continue
    if hasattr(v,'links') or hasattr(v,'is_output'):L.new(v,n.inputs[i])
    else:n.inputs[i].default_value=v
  return n.outputs[0]
def rampn(m,fac,stops,ease='EASE'):
  c=_n(m,'ShaderNodeValToRGB');c.color_ramp.interpolation=ease;el=c.color_ramp.elements
  while len(el)<len(stops):el.new(.5)
  for q,(p,h) in zip(el,stops):q.position=p;q.color=(*hexl(h),1)
  m.node_tree.links.new(fac,c.inputs[0]);return c.outputs[0]
def watermat(cols=('#0B0A20','#16204A','#1F4F7A','#5FB6C4')):
  m=mat('water','#141231',0,.055);b=bsdf(m);L=m.node_tree.links;b.inputs['IOR'].default_value=1.333;b.inputs['Specular IOR Level'].default_value=.62
  h=_n(m,'ShaderNodeAttribute',attribute_name='hh').outputs['Fac'];mr=_n(m,'ShaderNodeMapRange');mr.inputs[1].default_value=-.055;mr.inputs[2].default_value=.085;L.new(h,mr.inputs[0]);col=rampn(m,mr.outputs[0],[(0,cols[0]),(.45,cols[1]),(.78,cols[2]),(1,cols[3])])
  f=_n(m,'ShaderNodeAttribute',attribute_name='foam').outputs['Fac'];g=_n(m,'ShaderNodeNewGeometry');v=_n(m,'ShaderNodeValue',name='T')
  def drift(vx,vy):          # small ripples travel with the wind: far cheaper than 4D noise
    c=_n(m,'ShaderNodeCombineXYZ');L.new(math_(m,'MULTIPLY',v.outputs[0],vx),c.inputs[0]);L.new(math_(m,'MULTIPLY',v.outputs[0],vy),c.inputs[1]);L.new(math_(m,'MULTIPLY',v.outputs[0],.045),c.inputs[2]);w=_n(m,'ShaderNodeVectorMath',operation='ADD');L.new(g.outputs['Position'],w.inputs[0]);L.new(c.outputs[0],w.inputs[1]);return w.outputs[0]
  n1=_n(m,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=17;n1.inputs['Detail'].default_value=3;n1.inputs['Roughness'].default_value=.62;L.new(drift(.02,.05),n1.inputs['Vector'])
  n2=_n(m,'ShaderNodeTexNoise');n2.inputs['Scale'].default_value=30;n2.inputs['Detail'].default_value=3;n2.inputs['Roughness'].default_value=.55;L.new(drift(.05,.11),n2.inputs['Vector'])
  k=math_(m,'MULTIPLY_ADD',n1.outputs[0],4.4,-2.55);fo=math_(m,'MULTIPLY',f,1.7);fo=_c=math_(m,'ADD',fo,k);cl_=_n(m,'ShaderNodeClamp');L.new(fo,cl_.inputs[0]);mx=math_(m,'MULTIPLY',cl_.outputs[0],math_(m,'MINIMUM',math_(m,'MULTIPLY',f,3.),1.))
  mc=_n(m,'ShaderNodeMixRGB');L.new(mx,mc.inputs[0]);L.new(col,mc.inputs[1]);mc.inputs[2].default_value=(.82,.86,.95,1);L.new(mc.outputs[0],b.inputs['Base Color']);L.new(math_(m,'MULTIPLY_ADD',mx,.5,.05),b.inputs['Roughness'])
  bu=_n(m,'ShaderNodeBump');bu.inputs['Strength'].default_value=.30;bu.inputs['Distance'].default_value=.010;L.new(n2.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal']);return m
def resinmat(depth=.88):
  m=mat('resin','#1B2F63',0,.06,Coat_Weight=1.);L=m.node_tree.links;g=_n(m,'ShaderNodeNewGeometry');sx=_n(m,'ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sx.inputs[0]);mr=_n(m,'ShaderNodeMapRange');mr.inputs[1].default_value=-depth;mr.inputs[2].default_value=.05;L.new(sx.outputs[2],mr.inputs[0]);c=rampn(m,mr.outputs[0],[(0,'#0A0820'),(.35,'#151E55'),(.75,'#1D5C96'),(.94,'#4FB7CF'),(1,'#C9F2F4')]);b=bsdf(m);L.new(c,b.inputs['Base Color']);L.new(c,b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.10;return m
