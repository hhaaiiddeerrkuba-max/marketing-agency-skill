"""A finished 8.6 s film: «عندك فكرة، نصوّرها، ونوصّلها للناس، يلا دز السكربت».
One mass, one shot: ball → word → real camera → real megaphone → word. Four set colours. 60 fps.
  python3 gel_demo.py still 0.0,0.55,1.7,3.4,5.9,8.0      python3 gel_demo.py all demo.mp4"""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,next(p for p in (H+'/engine',H+'/../engine') if os.path.exists(p+'/film.py')))
from film import *;from make import main
DUR=8.6;FONT=os.path.join(K.FONTS,'Almarai-ExtraBold.ttf');BODY=os.path.join(K.FONTS,'Almarai-Bold.ttf');T0=.45
def film():
  G=S.Grid((-.64,-.46,-.02),(.64,.46,1.24),int(os.environ.get('N','170')));f=Film(DUR,G,'night',center=(0,0,.6),base=(0,0,.0),height=1.0)
  def setup(f):
    c=model('vintage_video_camera',size=.92,loc=(0,0,.02),rot=(0,0,math.radians(-18)));m=model('Megaphone_01',size=.90,loc=(.03,0,.20),rot=(0,0,math.radians(30)))
    for e in (c,m):e['p0']=tuple(e.location)
    f.add('cam',mesh=c);f.add('mega',mesh=m,thick=.008)
  f.setup=setup;f.add('ball',fn=lambda G,t:S.sphere(G,(0,0,.30),.29))
  f.add('word',S.from_text(G,'فكرة',FONT,height=.66,width=1.02,center=(0,0,.62),depth=.15,puff=1.,grow=.016));f.add('yalla',S.from_text(G,'يلا',FONT,height=.74,width=.92,center=(0,0,.64),depth=.17,puff=1.,grow=.022))
  f.beads=11;f.lift=lambda t:0 if t>=T0 else 1.08*(1-(t/T0)**2)
  f.go(0,'ball',0);f.go(1.62,'word',.78,'out',wave=.02);f.go(3.20,'cam',.86,'up',wave=.022);f.go(5.35,'mega',.86,'x',wave=.022);f.go(7.45,'yalla',.80,'out',wave=.02)
  f.hit(T0,'squash',.42,3.0,4.4,.09).hit(T0,'ripple',.02,2.4,4.);f.hit(1.60,'squash',-.16,3.0,4.6,.12).hit(3.18,'squash',-.12,3.0,5).hit(5.33,'leanx',.10,2.8,4.5).hit(7.43,'squash',-.20,2.8,3.6,.13).hit(7.43,'twist',.16,2.0,3.4)
  r=np.random.default_rng(4)
  for i in range(7):a=i*.9+.3;f.drop(T0+.02,(.24*math.cos(a),.18*math.sin(a),.10),(1.0*math.cos(a)*r.uniform(.6,1),.55*math.sin(a),r.uniform(1.5,2.5)),r.uniform(.022,.045),t1=T0+.62)
  f.bubbles(16);f.freeze('cam',3.10,3.62,melt=(4.42,4.86),glow='#FFD9A0').freeze('mega',5.26,5.80,melt=(6.58,7.02),glow='#C8F6FF')
  f.turn=lambda t:.10*math.sin(1.1*t)*(1-sst((t-1.0)/.5))+.34*math.sin(2*math.pi*(t-3.2)/3.3)*sst((t-3.0)/.6)*(1-sst((t-4.5)/.6))-.34*math.sin(2*math.pi*(t-5.4)/3.2)*sst((t-5.2)/.6)*(1-sst((t-6.7)/.6))
  f.mood=[(0,'night'),(2.62,'cyan',1.),(4.78,'amber',1.),(6.80,'violet',1.)]
  IO=[(0,1.33),(.9,1.33),(1.6,1.20),(2.35,1.20),(3.1,1.33),(6.7,1.33),(7.4,1.20),(9,1.20)];f.ior=lambda t:float(np.interp(t,[a for a,_ in IO],[b for _,b in IO]))
  C=[(0,(.35,-2.95,.62)),(.9,(-.35,-2.75,.75)),(1.9,(.0,-3.05,.95)),(2.7,(.75,-2.75,.55)),(3.9,(-.55,-2.65,.95)),(4.8,(-.7,-3.0,.50)),(5.9,(.60,-2.65,.85)),(6.9,(.35,-3.1,.60)),(7.7,(0,-2.95,.90)),(8.6,(-.12,-2.75,.86))]
  A=[(0,(0,0,.86)),(T0+.05,(0,0,.40)),(1.5,(0,0,.62)),(8.6,(0,0,.62))];f.shot=lambda t:(path(C,t,lambda p:p),path(A,t));f.lens=50;f.shift=-.045;f.fstop=4.5;return f
def sound():
  from sound import Track
  T=Track(DUR,beats=[(T0,2),(1.62,1),(3.20,3),(5.35,2),(7.45,3)]);T.part(0,.43,'air').part(.43,2.35,'light').part(2.35,3.15,'air').part(3.18,4.9,'full').part(4.9,5.3,'air').part(5.33,6.95,'full').part(6.95,7.42,'air').part(7.42,8.35,'full');T.riser(2.3,3.2,.8).riser(6.7,7.45,.8)
  T.fx('whoosh',.24,.8,dur=.5).fx('splash',T0,1.).fx('boom',T0,.5).fx('morph',.90,.8,dur=.72).fx('pop',1.62,.8,note=520).fx('bell',1.64,.5,note=81)
  T.fx('morph',2.38,.85,dur=.82).fx('whoosh',2.95,.7).fx('freeze',3.12,.9,dur=.5).drop(3.20,.7).fx('shutter',3.66,1.1).fx('melt',4.42,.9)
  T.fx('morph',4.55,.8,dur=.8).fx('whoosh_l',5.1,.7).fx('freeze',5.28,.9,dur=.5).drop(5.35,.6).fx('siren',5.86,.55,dur=.45).fx('melt',6.58,.9)
  T.fx('morph',6.70,.8,dur=.75).fx('whoosh',7.2,.7).drop(7.45,.9).fx('success',7.50,.7).fx('bloop',7.62,.5,note=340).fx('bloop',7.86,.35,note=420);T.master('audio.wav')
def finish(frames):
  from post import Post
  P=Post(frames,DUR,font=FONT,body=BODY);Y=338
  P.say(.42,2.40,[[('عندك',.48)]],size=150,y=Y).say(3.22,4.62,[[('نصوّرها',3.26)]],size=150,y=296).say(5.36,6.72,[[('ونوصّلها',5.40),('للناس',5.66,'a')]],size=138,y=Y).say(7.48,8.75,[[('دز',7.62),('السكربت',7.80,'a')]],size=150,y=Y)
  P.hit(T0,.050).hit(3.20,.036).hit(5.35,.034).hit(7.45,.046);P.flash(3.20,.16).flash(7.45,.18);P.dot();return P
if __name__=='__main__':main(film,sound,finish,DUR)
