"""Real objects at work, each a small shot on the same sets as the gel. Copy the one you need into your film.
  python3 real_props.py printed|laptop|papers|chrome|gold|vote  still 0.5,1.5   or   plates"""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,next(p for p in (H+'/engine',H+'/../engine') if os.path.exists(p+'/film.py')))
from shots import *
FONT=os.path.join(FONTS,'Almarai-ExtraBold.ttf');R=lambda d:(0,int(d*RFPS))
def printed(d=2.6):
  """a metal part grows layer by layer, the head flies off, the part turns in the light"""
  P=stage('night',c=(0,0,.040),s=.085,pool=False);r=R(d);m=metal('titanium');e=impeller(m);e.rotation_mode='XYZ';printing(e,r,.25,1.70);anim(e,r,lambda t:dict(rotation_euler=(0,0,.5*t+math.radians(300)*sst((t-1.70)/.8))))
  camera(lambda t:(orb((0,0),lerp(.34,.235,eo(t/.9))+.03*sst((t-1.7)/.8),lerp(-.9,.25,sst(t/2.3)),lerp(.16,.10,sst(t/1.9))),(0,0,lerp(.016,.032,sst(t/1.6)))),r,50,5.6,-.05);return d
def laptop_alone(d=2.9):
  """nobody touches it: the mouse wakes, glides, ticks three jobs, and the banner says it is done"""
  P=stage('violet',c=(0,0,.13),s=.21,pool=False);r=R(d);T=Tasks(['رتّب الملفات','سوّي التقرير','جهّز العرض'],(1.15,1.50,1.85),2.05,font=FONT);seq=T.draw('tex/ui',d);L=laptop(seq,1.15,seq=(0,r[1]+1));L.rotation_mode='XYZ';L.rotation_euler=(0,0,math.radians(5));L.location=(-.02,.05,.004)
  bevelbox('pad',(.30,.20,.003),(.10,-.175,.0055),mat('pad','#0B0A14',0,.85),.001);selfmouse(mouse(size=1.12),r,0,T,at=(.10,-.175,.007))
  a=path;C=[(0,(.25,-.50,.16)),(.55,(.22,-.52,.17)),(1.35,(-.04,-.80,.30)),(2.9,(.02,-.70,.27))];A=[(0,(.10,-.16,.02)),(.55,(.10,-.15,.02)),(1.35,(.0,.02,.10)),(2.9,(.0,.05,.115))];camera(lambda t:(a(C,t),a(A,t)),r,44,7,-.03);return d
def pages(n=3):
  from PIL import Image,ImageDraw
  os.makedirs('tex',exist_ok=True);o=[];q=random.Random(3)
  for k in range(n):
    im=Image.new('RGB',(620,877),'#F3F1EA');D=ImageDraw.Draw(im);D.rounded_rectangle((60,60,560,110+20*k),10,fill=('#4A1DFF','#00A3D9','#FF7A00')[k%3])
    for i in range(16):y=170+i*42;D.rounded_rectangle((560-q.randint(260,500),y,560,y+16),8,fill='#9A9CB0')
    p=f'tex/page{k}.png';im.save(p);o.append(p)
  return o
def appscreen():
  from PIL import Image,ImageDraw
  os.makedirs('tex',exist_ok=True);im=Image.new('RGB',(900,1900),'#FFB020');D=ImageDraw.Draw(im);D.rounded_rectangle((90,300,810,760),60,fill='#6A3DFF');D.rounded_rectangle((90,840,810,1300),60,fill='#19D3FF');D.rounded_rectangle((90,1380,810,1600),60,fill='#0F1230');im.save('tex/app.png');return 'tex/app.png'
def papers_to_one(d=2.8):
  """a mess of papers, one breath, one clean report on a clipboard"""
  P=stage('cyan',c=(0,0,.17),s=.30,pool=False);r=R(d);t=pages();c=model('clipboard',size=.30,loc=(0,0,.20),rot=(math.radians(80),0,math.radians(-8)),ground=False);b=next(o for o in tree(c) if o.type=='MESH');rep=sheet('rep',.198,.272,paper(t[0]),(0,-.022,min(v[2] for v in b.bound_box)+b.location.z+.0070),8,8,.002);rep.parent=c;papers(c,r,.35,1.25,1.80,t,n=34,at=(0,0,.20))
  camera(lambda t:(orb((0,0),lerp(1.15,.88,eo(t/.8)),lerp(.5,.05,sst(t/2.0)),lerp(.55,.27,sst((t-.8)/1.0))),(0,0,lerp(.08,.19,sst((t-.8)/.9)))),r,50,5.6,-.04);return d
def metal_word(txt,kind,look,d=2.4,h=.60):
  P=stage(look,c=(0,0,.6),pool=False);r=R(d);chromecard();w=word(txt,FONT,metal(kind),height=h,width=1.04,depth=.10,puff=0,round_=.03,grow=.012,n=300);w.location=(0,0,.62);enter(w,r,.55,'spin',d=.55,idle=0,turn=lambda t:.17*math.sin((t-.55)*1.7)*sst((t-.4)/.5))
  camera(lambda t:(orb((0,0),lerp(3.7,2.95,eo(t/.8))-.08*t,lerp(.45,-.16,sst(t/2.2)),lerp(.45,.92,eo(t/1.2))),(0,0,.62)),r,50,6,-.045);return d
def vote(d=3.0):
  """three choices on lit podiums; each one hops when its number is said"""
  P=stage('cyan',c=(0,0,.20),s=.36,pool=False);r=R(d);a=impeller(metal('gold'));a.scale=(1.55,)*3;b=phone(appscreen(),size=.17);c=mouse();c.scale=(1.6,)*3
  for o in (a,b,c):o.rotation_mode='XYZ'
  a.rotation_euler=(.18,0,0);b.rotation_euler=(math.radians(-6),0,.3);c.rotation_euler=(.80,0,.45);c.location=(0,0,.03);podiums([a,b,c],r,(1.0,1.45,2.2))
  camera(lambda t:(orb((0,0),lerp(1.65,1.22,eo(t/.9)),lerp(-.5,0,eo(t/1.2))+.06*math.sin(t*1.1),lerp(.70,.47,eo(t))),(0,0,.20)),r,52,8,-.05);return d
S_={'printed':printed,'laptop':laptop_alone,'papers':papers_to_one,'chrome':lambda:metal_word('خلصت','chrome','night'),'gold':lambda:metal_word('المدير','gold','violet'),'vote':vote}
if __name__=='__main__':
  n=sys.argv[1];still=sys.argv[2]=='still' if len(sys.argv)>2 else False;s=reset(pct=int(os.environ.get('PCT','40' if still else '67')),spp=int(os.environ.get('SPP','8' if still else '4')));d=S_[n]();out='stills' if still else 'plates_'+n;os.makedirs(out,exist_ok=True);F=[int(float(x)*RFPS) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else range(0,int(d*RFPS),2)
  for f in F:
    p=os.path.abspath(f'{out}/{n if still else ""}{f:05d}.png')
    if still or not os.path.exists(p):s.frame_set(f);s.render.filepath=p;t=time.time();bpy.ops.render.render(write_still=True);print('T',n,f,round(time.time()-t,1),flush=True)
