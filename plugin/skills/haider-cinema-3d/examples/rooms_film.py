"""A film in rooms, 12 s: real sea -> the wall turns to jelly and opens -> room of repeated designs -> opens again -> inside the water with a whale of jelly -> out through the glass -> all layers from the side on one table.
Start here when the script has several ideas and one shot has to pass through all of them. Colours: the user's card. Run: python3 rooms_film.py still 1.2,2.9,... then preview, then plates."""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,next(p for p in (H+'/engine',H+'/../engine') if os.path.exists(p+'/film.py')))
from acts import *;import pictures as P
FONT=os.environ.get('TITLE',os.path.join(K.FONTS,'Almarai-ExtraBold.ttf'));WORD='شغلك'
Y1,Y2,Y3=5.8,10.9,17.4;C1,C2=1.02,1.06                      # two walls, the end of the tank; height of the openings
WATER=['#2383BE','#3FA9D4','#7FD6E8','#D2F6FA'];HONEY=['#FF5200','#FF8A00','#FFBA22','#FFE394'];CORAL=['#FF2E00','#FF6A1A','#FF8F3A','#FFC48A']
class My(Rooms):
  DUR=12.
  ROOMS=[('sea',(-1,3.9),(9.7,99)),('cards',(2.6,7.6),(9.7,99)),('tank',(5.9,99)),('table',(9.7,99)),('jelly',(-1,99))]
  FAST=[(2.86,3.05),(3.55,3.75),(6.08,6.2),(6.36,6.6),(7.1,7.3)];REST=[(1.2,1.7),(4.6,5.3),(8.4,9.2)]
  def start(s):
    s.gold=mat('gold edge','#E2A12E',1,.20);s.env,s.stu=studio(P.sky());s.back=lambda:mat('back','#1D1838',0,.5)
    s.side=lambda t:sst((t-9.75)/.6)                       # 0 inside the rooms, 1 when the camera stands outside
  def sea(s):
    s.water=Sea(x=(-2.2,2.2),y=(-.7,Y1-.06));f=picmat('tex/sky.hdr',(-2.25,2.25),(-.02,6.0),1.25,.6,'sky',hdr=True);d=s.back();board('sky',Y1,rrect(4.5,6.5,.38,0,2.35),[],f,s.gold,d);sun,m=sundisc((0,Y1-.066,C1))
    s.g1=Gate('gate1',Y1,C1,['#FF5A1F','#FF9A12','#FFC23A','#FFE9A8'],.86,.62,(2.25,2.90,3.40),hits=(2.90,),glow=1.0);s.g1.sock=[holeize(q,0,C1) for q in (f,d,m)];s.L1=strips((0,2.6,.55),1.,('#B9B4FF','#FFC66B'),'#FFF4E6')
    a=s.A1=Act((0,2.6,0),(-.68,-.42,-.34),(.68,.42,1.30),base=-.05);G=a.G;a.add('dome',S.smin(S.ellipsoid(G,(0,0,-.10),(.40,.34,.44)),S.sphere(G,(0,0,-.34),.34),.2));a.add('word',S.from_text(G,WORD,FONT,height=.68,width=1.18,center=(0,0,.72),depth=.125,puff=.55,grow=.010),smooth=.7);a.add('ball',S.sphere(G,(0,0,.62),.30))
    a.go(-1,'dome',0);a.go(.95,'word',.90,'up',wave=.022,core=.4);a.go(2.36,'ball',.40,'in');a.bubbles(16,3);a.hit(.93,'squash',-.10,3.0,5.2,.12);s.water.bulge(0,2.6,.36,lambda t:.20*(1-sst(t/1.0)));s.water.ring(.9,0,2.6,.05,1.,1.5,.18)
    def up(t):s.water.set(t);s.g1.set(t);dim(s.L1,max(1-sst((t-3.1)/.5),.0));s.env.default_value=.80*max(1-sst((t-3.1)/.5),.18+.5*s.side(t))
    s.up.append(up)
  def cards(s):
    f=mat('wall','#33206B',0,.30,Coat_Weight=.6);d=s.back();board('wall',Y2,rrect(3.0,5.5,.32,0,1.85),[],f,s.gold,d);block((-1.5,1.5),(Y1+.07,Y2-.07),(-.9,-.02),'#38246F',.14)
    s.g2=Gate('gate2',Y2,C2,['#5B3BFF','#8E7CFF','#C9BEFF','#FFE3A8'],1.04,.82,(6.10,6.40,6.90),glow=.30);s.g2.sock=[holeize(q,0,C2) for q in (f,d)];me=cardmesh(P.card());s.cd=[]
    for i in range(5):
      for j in range(7):x=(i-2)*.575;z=C2+(j-3)*.735;s.cd.append((link(bpy.data.objects.new('card',me)),x,z,math.hypot(i-2,(j-3)*1.1),math.hypot(x,z-C2),(-1)**(i+j)*.7))
    s.L2=strips((0,8.6,.6),1.,('#B8A8FF','#FFB52E'),'#FFF6EC',card=[(0,'#5A22C8'),(.30,'#FF6A12'),(.62,'#FFD79A'),(1,'#FFFFFF')],cs=1.05);s.w2=area((0,8.9,3.6),(0,10.9,1.2),1.6,'#E6DEFF',230,glossy=False)
    a=s.A2=Act((0,8.6,0),(-.62,-.42,-.04),(.62,.42,1.26));G=a.G;a.add('ball',S.sphere(G,(0,0,.62),.30));a.add('play',S.from_picture(G,'icon:play',height=.84,center=(.03,0,.62),depth=.17));a.go(3.74,'ball',0);a.go(4.28,'play',.56,'out',wave=.02);a.go(5.76,'ball',.32,'in');a.bubbles(26,5,(.012,.027),(.72,.40,.66));a.hit(4.28,'squash',-.15,3.,4.6,.12);a.turn=lambda t:.32*math.sin(1.25*(t-4.3))
    def up(t):
      for o,x,z,far,r,k in s.cd:
        p=sst((t-4.5-.16*far)/.42);y=Y2-.095-.20*math.sin(math.pi*p);rot=[0,0,math.pi*(1-p)];u=t-6.10-.10*r;size=1.
        if r<1.12:q=sst(u/.20);y+=.13*q;size=1-.55*q;o.hide_render=q>=1;rot[1]=.5*q*k                       # the cards in the middle sink into the jelly
        elif u>0:e=math.exp(-3.6*u);rot[1]=.13*k*(e*math.sin(15*u)+.6*(1-math.exp(-6*u)));y-=.10*e*math.sin(13*u)     # the others swing on the wave
        place(o,(x,y,z),rot,max(.01,size))
      k=on(t,2.3,7.2,.4,.4);dim(s.L2,max(k,.35*s.side(t)));s.w2.data.energy=230*max(k,.9*s.side(t));s.g2.set(t)
    s.up.append(up)
  def tank(s):
    s.k=Tank(Y2+.08,Y3,P.poly('texture','sand_03','2k'),s.gold);w=np.load(os.path.join(HERE,'..','assets','whale.npz')) if os.path.exists(os.path.join(HERE,'..','assets','whale.npz')) else np.load('assets/whale.npz');a=s.A3=Act((0,0,0),(-1.17,-.82,-.62),(1.17,.82,.62),n=int(int(os.environ.get('GN','104'))*1.35),base=-.62,H=1.2);G=a.G
    a.add('whale',S.from_mesh(G,w['V'],w['F'],'whale',.010)-np.float32(.004),smooth=1.);a.add('ball',S.sphere(G,(0,0,0),.40),smooth=0);a.go(7.34,'ball',0);a.go(8.20,'whale',.80,'x',wave=.02);a.bubbles(60,9,(.018,.040),(.84,.34,.52))
    pos=tr((7.34,(-.10,14.1,1.16)),(8.2,(-.16,14.7,1.04)),(9.4,(.05,14.4,1.24)),(12.,(0,14.2,1.45)));yaw=tr((7.34,-.3),(8.2,-.70),(9.2,-.90),(10.,-.3),(12.,0));pitch=tr((7.34,0),(8.2,.50),(9.2,.38),(12.,.14));big=tr((7.34,.70),(9.8,.72),(10.8,1.45),(12.,1.45));a.warp=swim(2.1,lambda t:(.10*math.sin(1.1*t),pitch(t),yaw(t)),pos,big)
    s.up.append(lambda t:s.k.set(t,max(on(t,6.05,9.9,.35,.5),.9*s.side(t)),outside=s.C(t)[0]>1.9,inside=6.0<t<9.95))
  def table(s):
    bpy.ops.mesh.primitive_plane_add(size=120,location=(0,8,-1.02));o=bpy.context.object;m=mat('table','#3A2A22',0,.30,Coat_Weight=.35,Coat_Roughness=.12);n=m.node_tree;i=n.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(P.poly('texture','walnut_veneer','4k')));g=n.nodes.new('ShaderNodeNewGeometry');q=n.nodes.new('ShaderNodeMapping');q.inputs['Scale'].default_value=(1/34,)*3;n.links.new(g.outputs['Position'],q.inputs[0]);n.links.new(q.outputs[0],i.inputs[0]);h=n.nodes.new('ShaderNodeHueSaturation');h.inputs['Value'].default_value=.55;n.links.new(i.outputs[0],h.inputs['Color']);n.links.new(h.outputs[0],bsdf(m).inputs['Base Color']);o.data.materials.append(m);O.bevelbox('plinth',(5.0,19.4,.10),(0,8.4,-.965),s.gold,.03,3)
    s.R=[area((-10,-3,15),(0,8,0),8,'#FFF0DC',21000),area((13,18,9),(0,11,0),7,'#A99BFF',6000),area((5,-9,9),(0,6,0),5,'#FFFFFF',5200)];E=[l.data.energy for l in s.R]
    for i,(x,y) in enumerate(((2.28,Y1-.6),(1.56,Y2-.6),(2.06,Y3-.7))):place(O.word('١٢٣'[i],FONT,s.gold,height=.42,depth=.03,n=90),(x,y,-.45),(0,0,math.pi/2))
    def up(t):
      for l,e in zip(s.R,E):l.data.energy=e*s.side(t);l.hide_render=s.side(t)<.005
    s.up.append(up)
  def jelly(s):
    s.m=gel(HONEY,-.05,1.15,trans=.97,ior=1.30);s.glow=innerlight(s.m);s.o=blank('gel',s.m);s.drops=Spray().burst(.05,0,2.55,26,.9,2.3,.024).burst(2.5,0,2.7,24,.8,1.6,.022).ring(2.90,(0,Y1-.1,C1),44).ring(6.10,(0,Y2-.18,C2),60)
    p1=tr((2.36,(0,2.6,.62)),(2.52,(0,2.44,.42)),(2.70,(0,3.8,1.24)),(2.90,(0,5.70,1.03)),(3.22,(0,7.4,.98)),(3.74,(0,8.6,.62)));p2=tr((5.76,(0,8.6,.62)),(5.92,(0,8.30,.74)),(6.10,(0,10.72,1.06)),(6.44,(0,12.0,1.20)),(7.34,(-.10,14.1,1.16)))
    def up(t):
      if t<2.36:M=s.A1.mesh(t)
      elif t<3.74:M=blob(t,p1(t),.30,speed(p1,t),.11)
      elif t<5.76:M=s.A2.mesh(t)
      elif t<7.34:M=blob(t,p2(t),.30-.02*sst((t-6.9)/.4),speed(p2,t),.075)
      else:M=s.A3.mesh(t)
      put(s.o,*M);s.drops.set(t);w=sst((t-6.9)/.5)
      for e,a,b,c in zip(gelramp(s.m),WATER,HONEY,CORAL):e.color=(*vl(hexl(a),vl(hexl(b),hexl(c),w),sst((t-3.0)/.5)),1)
    s.up.append(up);s.C=tr((0,(-.12,-.34,.60)),(2.1,(-.08,-.05,.64)),(2.54,(-.04,-.14,.70)),(2.96,(0,1.30,.90)),(3.3,(0,3.45,1.01)),(3.62,(0,5.75,1.02)),(3.96,(.03,6.02,1.0)),(5.2,(-.16,5.96,1.04)),(6.12,(-.05,5.90,1.04)),(6.57,(0,6.35,1.05)),(6.88,(0,8.1,1.06)),(7.18,(0,10.85,1.08)),(7.6,(0,11.5,1.30)),(8.6,(-.12,11.65,1.18)),(9.4,(.10,11.75,1.16)),(9.7,(2.35,11.8,1.5)),(10.2,(8.2,12.4,3.0)),(10.7,(13.4,7.6,7.4)),(11.4,(13.2,-5.2,17.4)),(12.,(12.6,-6.4,17.8)))
    s.L=tr((0,(0,2.6,.60)),(2.1,(0,2.6,.62)),(2.5,(0,3.2,.74)),(2.96,(0,5.8,1.0)),(3.62,(0,8.6,.96)),(3.96,(0,8.6,.68)),(5.74,(0,8.7,.74)),(6.24,(0,10.9,1.04)),(6.84,(0,11.6,1.02)),(7.18,(0,14.2,1.10)),(9.4,(0,14.4,1.16)),(9.7,(.2,14.2,1.2)),(10.2,(0,13.6,1.0)),(10.7,(0,11.0,.8)),(11.4,(0,8.9,.4)),(12.,(0,8.7,.4)));s.F=tr((0,4.),(9.3,4.),(10.3,.7),(11.4,.16),(12.,.14))
  def camera(s,t):A=s.L(t);return s.C(t),A,A,44-4*s.side(t),s.F(t)
def sound():
  """every sound on the second the picture shows it; a voice goes in with T.voice('voice.wav')"""
  from sound import Track
  D=My.DUR;T=Track(D,beats=[(2.90,1),(6.10,2),(9.72,2)],lo=96,hi=122,prog=['Am','F','C','G']);T.part(0,2.6,'light').part(2.9,5.7,'full').part(6.1,7.1,'full').part(7.2,9.4,'air').part(9.72,D-.3,'full')
  T.sea(0,3.6).fx('morph',.10,.7,dur=.85).fx('splash',.08,.5).fx('bloop',.95,.8,note=240).fx('bloop',2.36,.8,note=200).fx('whoosh',2.70,.8,dur=.5).fx('splash',2.90,.9).tear(2.90,.55,.9).fx('whoosh',3.62,1.1,dur=.6).fx('morph',3.74,.6,dur=.56).fx('pop',4.28,.7)
  for i in range(14):T.fx('click',4.52+.05*i,.30,(-.6 if i%2 else .6),note=1300+45*i)
  T.fx('whoosh_l',5.94,.7,dur=.34).fx('boom',6.10,.8).fx('splash',6.10,1.).tear(6.28,.7).fx('splash',7.14,1.2).fx('boom',7.18,.7).deep(7.18,9.70).fx('morph',7.42,.5,dur=.8).whale(8.2).fx('splash',9.70,.7).fx('whoosh_l',9.9,1.,dur=.9)
  T.master('audio.wav',music_db=-15.5,fx_db=-14.5)
def finish(frames,fps=60,preview=False):
  """captions on the second they are spoken, darker behind the words; preview=True adds second and scene name"""
  from post import Post
  P=Post(frames,My.DUR,fps=fps,font=FONT,body=os.path.join(K.FONTS,'Almarai-Bold.ttf'),pal=dict(amber='#FFC64D'),grade=dict(sat=1.05,contrast=.45,bloom=.30,streak=.30,grain=3,vignette=.14));y=1490
  P.say(.10,2.2,[[('شغلك',.30,'a')]],size=130,y=y).say(4.0,5.7,[[('يشبه',4.05),('غيره؟',4.35,'a')]],size=112,y=y).say(7.6,9.3,[[('خليه',7.7),('يعيش',8.05,'a')]],size=112,y=y).say(10.4,11.8,[[('كلها',10.5),('بلقطة',10.8),('وحدة',11.1,'a')]],size=104,y=y);P.band()
  if preview:P.marks([(0,'١ البحر'),(3.62,'٢ الكروت'),(7.18,'٣ جوّه الماي'),(9.7,'٤ من الجانب')])
  return P
if __name__=='__main__':
  a=sys.argv[1:]
  if a[:1]==['film']:P=finish(a[1],float(a[2]),'preview' in a);P.export(a[3],'audio.wav' if os.path.exists('audio.wav') else None,crf=21 if 'preview' in a else 18,width=720 if 'preview' in a else None)      # film <frames> <fps> <out.mp4> [preview]
  elif a[:1]==['sound']:sound()
  elif a[:1]==['look']:finish(a[1],float(a[2]),True).still([float(x) for x in a[3].split(',')])
  else:My.main()
