"""Start here: copy next to the skill folder, change the words, forms, times. Then: still -> (approval) -> all"""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,next(p for p in (H+'/engine',H+'/../engine') if os.path.exists(p+'/film.py')))
from film import *;from make import main
DUR=6.0;FONT=os.path.join(K.FONTS,'Almarai-ExtraBold.ttf');BODY=os.path.join(K.FONTS,'Almarai-Bold.ttf')
# second · word · form · colour: the same numbers drive picture, captions and sound
T_LAND,T_WORD,T_REAL,T_END=.45,1.40,2.90,4.80
def film():
  G=S.Grid((-.64,-.46,-.02),(.64,.46,1.24),int(os.environ.get('N','170')))
  f=Film(DUR,G,'night',base=(0,0,0),height=1.)
  def setup(f):                                                             # real models stand in the scene from the start
    e=K.model('alarm_clock_01',size=.95,loc=(0,0,.03),rot=(0,0,math.radians(-16)));e['p0']=tuple(e.location);f.add('clock',mesh=e,thick=.010)
  f.setup=setup
  f.add('ball',fn=lambda G,t:S.sphere(G,(0,0,.30),.29))
  f.add('word',S.from_text(G,'وقتك',FONT,height=.70,width=1.02,center=(0,0,.62),depth=.15,grow=.016))
  f.add('end',S.from_picture(G,'icon:heart',height=.86,center=(0,0,.60),depth=.20))
  f.lift=lambda t:0 if t>=T_LAND else 1.3*(1-(t/T_LAND)**2)
  f.go(0,'ball',0);f.go(T_WORD,'word',.75,'out',wave=.02);f.go(T_REAL,'clock',.85,'up',wave=.022);f.go(T_END,'end',.80,'in',wave=.02)
  f.hit(T_LAND,'squash',.40,2.7,4.4,.10).hit(T_LAND,'ripple',.02,2.4,4.).hit(T_WORD,'squash',-.16,3.,4.6,.12).hit(T_REAL,'squash',-.12,3.,5.).hit(T_END,'squash',-.22,2.8,3.6,.13)
  for i in range(6):a=i*1.05+.3;f.drop(T_LAND+.02,(.24*math.cos(a),.18*math.sin(a),.10),(.8*math.cos(a),.5*math.sin(a),1.6+.15*i),.022+.004*i,t1=T_LAND+.62)
  f.bubbles(14);f.freeze('clock',T_REAL-.10,T_REAL+.42,melt=(T_END-1.0,T_END-.55),glow='#FFD9A0')
  f.mood=[(0,'night'),(T_REAL-.60,'cyan',1.),(T_END-.65,'violet',1.)]
  f.ior=lambda t:float(np.interp(t,[T_LAND+.4,T_WORD,T_WORD+.7,T_REAL-.1],[1.33,1.17,1.17,1.33]))
  C=[(0,(.35,-2.9,.50)),(.8,(-.30,-2.8,.75)),(1.7,(0,-3.05,.92)),(2.7,(.70,-2.75,.60)),(3.8,(-.50,-2.65,.92)),(4.9,(0,-3.0,.75)),(6.0,(.12,-2.75,.80))]
  f.shot=lambda t:(path(C,t,lambda p:p),(0,0,.60));f.turn=lambda t:.10*math.sin(1.1*t);f.shift=-.045;f.fstop=6
  return f
def sound():
  from sound import Track
  T=Track(DUR,beats=[(T_LAND,2),(T_WORD,1),(T_REAL,3),(T_END,3)]);T.part(T_LAND,T_REAL-.6,'light').part(T_REAL-.6,T_REAL-.05,'air').part(T_REAL-.02,DUR-.3,'full').riser(T_REAL-.8,T_REAL,.8)
  T.fx('splash',T_LAND).fx('morph',T_WORD-.72,.8,dur=.7).fx('pop',T_WORD,.8,note=520).fx('morph',T_REAL-.82,.85,dur=.8).fx('freeze',T_REAL-.08,.9,dur=.5).drop(T_REAL,.7).fx('melt',T_END-1.,.9).fx('morph',T_END-.75,.8,dur=.7).drop(T_END,.8).fx('success',T_END+.05,.7)
  # T.voice('voice.wav')
  T.master('audio.wav')
def finish(frames):
  from post import Post
  P=Post(frames,DUR,font=FONT,body=BODY);P.dot()
  P.say(.05,2.1,[[('عندك',.10)]],size=150,y=338);P.say(T_REAL+.02,T_END-.75,[[('ماكو',T_REAL+.05),('وقت؟',T_REAL+.25,'a')]],size=150,y=338)
  for t,p in ((T_LAND,.05),(T_REAL,.036),(T_END,.045)):P.hit(t,p)
  P.flash(T_REAL,.16);return P
if __name__=='__main__':main(film,sound,finish,DUR)
