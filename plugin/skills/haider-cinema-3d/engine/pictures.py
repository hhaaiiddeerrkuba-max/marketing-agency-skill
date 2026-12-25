"""Pictures the rooms need: a real sky (CC0 photo) cut around its sun, real sand and wood, the repeated design and its copy of light, a grown fingerprint. Everything is made or fetched once and kept."""
import os,math,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw
ASSETS=os.environ.get('GEL_ASSETS','assets')
def poly(kind,a,res):
  """kind 'hdri' or 'texture' from Poly Haven (CC0, free for commercial work)"""
  p=f'{ASSETS}/{kind}/{a}_{res}.'+('hdr' if kind=='hdri' else 'jpg')
  if os.path.exists(p):return p
  os.makedirs(os.path.dirname(p),exist_ok=True);g=lambda u,o:subprocess.run(['curl','-sf','-A','haider-cinema-3d','-o',o,u]).returncode
  if g(f'https://api.polyhaven.com/files/{a}',p+'.json'):raise RuntimeError('no network to polyhaven.com here: ask for a photo of a sky or a texture and pass its path')
  j=json.load(open(p+'.json'));u=j['hdri'][res]['hdr']['url'] if kind=='hdri' else (j.get('Diffuse') or j.get('diff'))[res]['jpg']['url']
  if g(u,p):raise RuntimeError('download failed: '+u)
  return p
def sky(out='tex/sky.hdr',src=None,W=1400,cu=.602,half=21.,top=58.,wide=4.5,high=6.02,sun=(0.,1.02),r=.56,gold=(1.05,.50,.12),lift=(.15,.09,.32),want=.5):
  """picture for a sky board of wide x high metres (bottom edge = horizon) with the sun at sun=(x,z), radius r. src: any 360 degree .hdr; cu = where its sun is, 0..1 from the left; half, top = degrees shown to each side and upward.
  gold: colour the highlights are led to (the accent of the card). lift: colour of the upper sky"""
  src=src or poly('hdri','belfast_sunset_puresky','8k');os.makedirs(os.path.dirname(out) or '.',exist_ok=True);H=int(W*high/wide*1.02);a=cv2.imread(src,cv2.IMREAD_UNCHANGED).astype(np.float32);h,w=a.shape[:2]
  x=np.linspace(-1,1,W)[None].repeat(H,0);y=np.linspace(1,0,H)[:,None].repeat(W,1);u=(cu+x*half/360)%1;v=.5-(y*top+.6)/180
  b=np.maximum(cv2.remap(a,(u*w).astype(np.float32),(v*h).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP),0);L=b.mean(2,keepdims=True);t=L*want;b=b*(t/(1+t)/np.maximum(L,1e-6));g=b.mean(2,keepdims=True)
  hot=np.clip((g-.50)/.35,0,1);b=np.maximum(g+(b-g)*(2.3-1.1*hot),0);au=np.array(gold[::-1],np.float32);b=b*(1-.72*hot)+au*g*1.35*.72*hot;up=np.clip((y-.30)/.70,0,1)[...,None];b=b*(1-.55*up)+np.array(lift[::-1],np.float32)*.16*up
  gx=x*wide/2-sun[0];gz=y*high-.02-sun[1];rr=np.sqrt(gx*gx+gz*gz);b=b+au*.9*(.95*np.exp(-np.maximum(rr-r+.04,0)/.22)+.38*np.exp(-np.maximum(rr-r+.04,0)/.75))[...,None];b=np.clip(b,0,4).astype(np.float32);cv2.imwrite(out,b);cv2.imwrite(out[:-4]+'_view.jpg',((np.clip(b,0,1)**(1/2.2))*255).astype(np.uint8));return out
def card(out='tex/card.png',back='#A9A5BE',soft='#DAD8E4',mid='#8783A0',line='#F4F4F7',dark='#58546C',W=500,H=680):
  """a small design without any words: for a wall of the same design. Use the colours of the card"""
  os.makedirs(os.path.dirname(out) or '.',exist_ok=True);s=2;im=Image.new('RGB',(W*s,H*s),back);d=ImageDraw.Draw(im);q=lambda *a:[v*s for v in a]
  d.rounded_rectangle(q(36,36,W-36,370),28*s,fill=soft);d.ellipse(q(330,84,400,154),fill=back);d.polygon(q(60,340,180,170,268,292,322,226,440,340),fill=mid);d.rounded_rectangle(q(110,410,W-36,452),21*s,fill=line)
  for y in (474,522):d.rounded_rectangle(q(200,y,W-36,y+32),16*s,fill=soft)
  d.rounded_rectangle(q(150,588,350,648),30*s,fill=dark);im.resize((W,H),Image.LANCZOS).save(out);return out
def lightcopy(out='tex/holo.png',W=500,H=680):
  """the same design as lines of light with scan lines, for layers.lightpicture"""
  os.makedirs(os.path.dirname(out) or '.',exist_ok=True);s=2;m=Image.new('L',(W*s,H*s),0);d=ImageDraw.Draw(m);q=lambda *a:[v*s for v in a];w=7*s
  for box,r,c in (((8,8,W-8,H-8),38,255),((36,36,W-36,370),28,210),((110,410,W-36,452),21,230),((200,474,W-36,506),16,190),((200,522,W-36,554),16,190),((150,588,350,648),30,255)):d.rounded_rectangle(q(*box),r*s,outline=c,width=w)
  d.ellipse(q(330,84,400,154),outline=230,width=w);d.line(q(60,340,180,170,268,292,322,226,440,340),fill=230,width=w,joint='curve');g=np.asarray(m.resize((W,H),Image.LANCZOS)).astype(np.float32);l=np.zeros_like(g);l[::6]=60;l[1::6]=60;Image.fromarray(np.clip(g+l*.55+22,0,255).astype(np.uint8)).save(out);return out
def finger(out='tex/finger.png',h=680,w=500):
  """fingerprint for layers.revealmat. Grown, not drawn: ridges form by themselves along a loop-shaped flow, so every line ends and forks like a real print"""
  OUT=out
  y,x=np.mgrid[0:h,0:w].astype(np.float32);X=(x-w/2)/(w/2);Y=(y-h*.44)/(w/2);core=[(0.02,-.10),(-.03,.14)];delta=[(-.78,.98),(.80,1.02)]
  th=np.zeros_like(X)
  for a,b in core:th+=.5*np.arctan2(Y-b,X-a)
  for a,b in delta:th-=.5*np.arctan2(Y-b,X-a)
  th=th+math.pi/2*0;r=np.random.default_rng(11);im=r.normal(size=(h,w)).astype(np.float32);n=36;lam=9.2;K=[]
  g=13;yy,xx=np.mgrid[-g:g+1,-g:g+1].astype(np.float32)
  for i in range(n):
    t=math.pi*i/n;u=-xx*math.sin(t)+yy*math.cos(t);v=xx*math.cos(t)+yy*math.sin(t);k=np.exp(-(u*u+v*v)/(2*4.1**2))*np.cos(2*math.pi*u/lam);k-=k.mean();K.append(k/np.abs(k).sum())
  idx=(np.round((th%math.pi)/math.pi*n).astype(int))%n
  for it in range(26):
    o=np.zeros_like(im)
    for i in range(n):
      m=idx==i
      if m.any():o[m]=cv2.filter2D(im,-1,K[i],borderType=cv2.BORDER_REFLECT)[m]
    im=np.tanh(o*9/(o.std()*3+1e-6))
  e=((X/.86)**2+((Y-.16)/(1.18+.0*Y))**2);edge=e+.10*cv2.GaussianBlur(r.normal(size=(h,w)).astype(np.float32),(0,0),22)*22*.5
  big=cv2.resize(im,(w*3,h*3),interpolation=cv2.INTER_CUBIC);ed=cv2.resize(edge,(w*3,h*3),interpolation=cv2.INTER_CUBIC);mask=np.clip((.93-ed)/.10,0,1);rid=np.clip((big-.05)*2.6+.5,0,1)*mask
  rr=np.hypot(cv2.resize(X,(w*3,h*3)),cv2.resize(Y,(w*3,h*3))-.02);rr=np.clip(rr/1.35,0,1)
  out=np.zeros((h*3,w*3,3),np.uint8);out[...,2]=(rid*255);out[...,1]=(rr*255);out[...,0]=(mask*255);os.makedirs(os.path.dirname(OUT) or '.',exist_ok=True);cv2.imwrite(OUT,out);return OUT
