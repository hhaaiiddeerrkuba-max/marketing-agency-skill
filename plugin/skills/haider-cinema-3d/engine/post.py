"""Finishing at 60 fps: grade, light layer, captions, interface pieces, export.
  P=Post('frames60',8.6,font='fonts/Almarai-ExtraBold.ttf')
  P.say(0.2,1.4,[[('عندك',.2),('فكرة؟',.5,'a')]])         # lines of (word, time[, 'a' accent or '#HEX'])
  P.ui(1.8,2.6,P.prompt('سويلي مروحة معدنية',1.8,2.3)); P.hit(.52); P.export('film.mp4','audio.wav')
Text picks its own colour from what is behind it, so it stays readable on dark and bright sets."""
import cv2,numpy as np,math,sys,os,subprocess,glob,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageColor
RAQ=ImageFont.Layout.RAQM
def cl(x,a=0.,b=1.):return max(a,min(b,x))
def sst(p):p=cl(p);return p*p*(3-2*p)
def eo(p,k=3):p=cl(p);return 1-(1-p)**k
def expo(p):p=cl(p);return 1. if p>=1 else 1-2**(-10*p)
def spring(t,z=6.5,w=10.5):return 0. if t<=0 else 1-math.exp(-z*t)*math.cos(w*t)
def pop(u,d=.42):return spring(u/d) if u>0 else 0.
def isl(t):return all(ord(c)<1000 for c in t)
def dirn(t):return {} if isl(t) else dict(direction='rtl')
def rgba(s):return Image.new('RGBA',s,(0,0,0,0))
def rgb(c):return ImageColor.getrgb(c) if isinstance(c,str) else tuple(int(v) for v in c)
def lab(c):return cv2.cvtColor(np.uint8([[rgb(c)[::-1]]]),cv2.COLOR_BGR2LAB)[0,0].astype(float)
def lumi(c):
  v=[x/255/12.92 if x<=10 else ((x/255+.055)/1.055)**2.4 for x in rgb(c)];return .2126*v[0]+.7152*v[1]+.0722*v[2]
def contrast(a,b):a,b=sorted((lumi(a),lumi(b)));return (b+.05)/(a+.05)
def readable(c,bg,need=3.4):
  """same hue, darker on bright sets and lighter on dark sets until it reads"""
  t=(10,8,40) if lumi(bg)>.18 else (255,255,255);c=rgb(c)
  for i in range(12):
    if contrast(c,bg)>=need:break
    c=tuple(int(x+(y-x)*.12) for x,y in zip(c,t))
  return c
def paste(fr,im,cx,cy,sc=1.,al=1.,rot=0.):
  if al<=.01 or sc<=.01:return
  if abs(sc-1)>.004:im=im.resize((max(1,int(im.width*sc)),max(1,int(im.height*sc))),Image.BILINEAR)
  if abs(rot)>.05:im=im.rotate(rot,Image.BICUBIC,expand=True)
  H,W=fr.shape[:2];x=cx-im.width/2;y=cy-im.height/2;a=np.asarray(im,np.uint8);fx,fy=x-math.floor(x),y-math.floor(y)
  if fx>.02 or fy>.02:a=cv2.warpAffine(a,np.float32([[1,0,fx],[0,1,fy]]),(im.width+1,im.height+1),flags=cv2.INTER_LINEAR)   # sub-pixel: no stepping at 60 fps
  x,y=math.floor(x),math.floor(y);h,w=a.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
  if x1<=x0 or y1<=y0:return
  a=a[y0-y:y1-y,x0-x:x1-x];r=fr[y0:y1,x0:x1];k=(a[...,3:].astype(np.uint16)*int(al*256))>>8;r[:]=((r*(255-k)+a[...,:3]*k)//255).astype(np.uint8)
class Post:
  PAL=dict(white='#FFFFFF',ink='#0F1230',violet='#6A3DFF',cyan='#19D3FF',amber='#FFB020',green='#2BD4A0')
  GRADE=dict(sat=1.06,contrast=.55,gamma=1.0,bloom=.34,streak=.45,dust=22,grain=4,vignette=.16,sharp=.42,shade=.0)
  def __init__(s,frames,dur,fps=60,size=(1080,1920),font=None,body=None,pal=None,grade=None):
    s.src=frames;s.dur=dur;s.fps=fps;s.W,s.H=size;s.N=int(round(dur*fps));s.font=font;s.body=body or font;s.pal={**s.PAL,**(pal or {})};s.g={**s.GRADE,**(grade or {})};s.caps=[];s.uis=[];s.hits=[];s.flashes=[];s.under=[];s.over=[];s.dotc=None;s._f={}
    q=np.random.default_rng(5);s.gr=[q.integers(0,max(1,s.g['grain'])+1,(s.H,s.W,1),dtype=np.uint8).repeat(3,2) for _ in range(6)];x=np.arange(256)/255;c=s.g['contrast'];s.lut=np.clip(255*((x**s.g['gamma'])*(1-c)+c*(.5-np.cos(np.pi*np.clip(x,0,1))/2)*.55+c*.45*x),0,255).astype(np.uint8);w=np.array([.114,.587,.299]);s.M=(np.eye(3)*s.g['sat']+(1-s.g['sat'])*np.tile(w,(3,1))).astype(np.float32)
    y,x=np.mgrid[0:s.H,0:s.W];d=np.hypot((x/s.W-.5)*.8,(y/s.H-.48));s.vg=(256*(1-s.g['vignette']*np.clip((d-.28)/.42,0,1)**2)).astype(np.uint16)[...,None];random.seed(9);s.du=[(random.random(),random.random(),random.uniform(-.03,.03),random.uniform(-.035,-.006),random.choice((0,0,1,1,2,3)),random.random()*6.28) for _ in range(s.g['dust'])]
  def F(s,z,body=False):
    k=(int(z),body)
    if k not in s._f:s._f[k]=ImageFont.truetype(s.body if body else s.font,int(z),layout_engine=RAQ)
    return s._f[k]
  # -------------------------------------------- plates and grade
  def plate(s,f):
    p=f'{s.src}/{f:05d}.png';return cv2.imread(p if os.path.exists(p) else sorted(glob.glob(s.src+'/*.png'))[-1])
  def grade(s,im,t,f):
    g=s.g;W,H=s.W,s.H;im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4)
    if g['sharp']:im=cv2.addWeighted(im,1+g['sharp'],cv2.GaussianBlur(im,(0,0),1.5),-g['sharp'],0)
    z=1.;dx=dy=ca=0.
    for h,p in s.hits:
      u=t-h
      if 0<=u<.5:e=math.exp(-u*10);z+=p*e;dx+=p*170*math.sin(u*62)*e;dy+=p*150*math.cos(u*55)*e;ca+=p*90*e
    if z!=1 or dx or dy:im=cv2.warpAffine(im,np.float32([[z,0,W/2*(1-z)+dx],[0,z,H*.46*(1-z)+dy]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    if ca>.6:
      for ch,q in ((0,1),(2,-1)):k=1+q*ca/W;im[...,ch]=cv2.warpAffine(im[...,ch],np.float32([[k,0,W/2*(1-k)],[0,k,H/2*(1-k)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    im=cv2.LUT(cv2.transform(im,s.M),s.lut);q=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA);b=g['bloom'];near=cv2.GaussianBlur(cv2.resize(q,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),7);hot=cv2.subtract(q,cv2.convertScaleAbs(cv2.resize(near,(W//4,H//4),interpolation=cv2.INTER_LINEAR),alpha=1.06));k=np.clip((q.max(2).astype(np.int16)-150)*4,0,255).astype(np.uint8);hot=cv2.multiply(hot,cv2.merge([k,k,k]),scale=1/255);L=cv2.addWeighted(cv2.GaussianBlur(hot,(0,0),4),1.1*b,cv2.GaussianBlur(hot,(0,0),18),2.0*b,0)   # only what is brighter than its surroundings glows: a bright wall keeps its colour
    if g['streak']:w=((q*np.clip((q.min(2).astype(np.int16)-232)*12,0,255).astype(np.uint16)[...,None])>>8).astype(np.uint8);L=cv2.add(L,cv2.convertScaleAbs(cv2.GaussianBlur(w,(0,0),sigmaX=34,sigmaY=.7),alpha=g['streak']))
    d=np.zeros_like(q);h_,w_=q.shape[:2]
    for x,y,vx,vy,r,ph in s.du:
      a=.16+.20*math.sin(t*2.1+ph)
      if a>.03:v=int(255*a*(1,.75,.45,.28)[r]);cv2.circle(d,(int(((x+vx*t)%1)*w_*8),int(((y+vy*t)%1)*h_*8)),int((r+.8)*8),(v,int(v*.92),int(v*.9)),-1,cv2.LINE_AA,3)
    L=cv2.add(L,cv2.GaussianBlur(d,(0,0),.9));im=cv2.add(im,cv2.resize(L,(W,H),interpolation=cv2.INTER_LINEAR))
    fl=sum(p*math.exp(-(t-h)*14) for h,p in s.flashes if 0<=t-h<.4)
    if fl>.01:im=cv2.addWeighted(im,1,np.full_like(im,255),min(.8,fl),0)
    im=((im.astype(np.uint16)*s.vg)>>8).astype(np.uint8)
    if g['grain']:im=cv2.subtract(cv2.add(im,s.gr[f%6]),(g['grain']/2,)*3+(0,))
    return im[...,::-1].copy()
  # -------------------------------------------- captions
  def say(s,t0,t1,lines,size=104,y=1400,style='rise',x=None):s.caps.append(dict(t0=t0,t1=t1,lines=lines,size=size,y=y,style=style,x=x));return s
  def hit(s,t,p=.045):s.hits.append((t,p));return s
  def flash(s,t,p=.35):s.flashes.append((t,p));return s
  def _colors(s,c):
    f=int((c['t0']+.18)*s.fps);im=cv2.resize(s.plate(min(f,s.N-1)),(270,480));f2=int((c['t1']-.1)*s.fps);im2=cv2.resize(s.plate(cl(f2,0,s.N-1)),(270,480));n=len(c['lines']);y0=int((c['y']-n*c['size']*.8)/4);y1=int((c['y']+n*c['size']*.8)/4);bg=np.concatenate([im[max(0,y0):y1,30:240],im2[max(0,y0):y1,30:240]]).reshape(-1,3).mean(0)[::-1];L=lab(bg);wh,ik=s.pal['white'],s.pal['ink'];base=wh if L[0]<158 else ik;B=lab(base);best=max((s.pal[k] for k in ('amber','cyan','violet','white','ink') if s.pal[k]!=base),key=lambda c_:min(np.linalg.norm((lab(c_)-L)*[1.5,1,1]),1.5*np.linalg.norm(lab(c_)-B),150)+.15*np.linalg.norm(lab(c_)-L));return base,readable(best,bg),tuple(int(v*.30) for v in bg)
  def _layout(s,c):
    base,acc,sh=s._colors(c);out=[];n=len(c['lines']);lh=c['size']*1.34;y0=c['y']-(n-1)*lh/2
    for j,l in enumerate(c['lines']):
      z=c['size'];f=s.F(z);gap=z*.32;ad=[f.getlength(w[0],**dirn(w[0])) for w in l];tw=sum(ad)+gap*(len(l)-1)
      if tw>s.W*.88:z*=s.W*.88/tw;f=s.F(z);gap=z*.32;ad=[f.getlength(w[0],**dirn(w[0])) for w in l];tw=sum(ad)+gap*(len(l)-1)
      rtl=any(not isl(w[0]) for w in l);x=(c['x'] or s.W/2)+(tw/2 if rtl else -tw/2)
      for w,a in zip(l,ad):
        col=base if len(w)<3 else acc if w[2]=='a' else w[2];pd=int(z*.42);h=int(z*1.72);m=Image.new('L',(int(a)+2*pd,h+2*pd),0);ImageDraw.Draw(m).text((pd,pd+z*1.14),w[0],font=f,fill=255,anchor='ls',**dirn(w[0]));q=m.filter(ImageFilter.GaussianBlur(z*.13)).point(lambda v:min(255,int(v*(1.5 if base==s.pal['white'] else .0))));im=rgba(m.size);im.paste((*sh,255),(0,0),q);im.paste(Image.new('RGBA',m.size,rgb(col)+(255,)),(0,0),m);cx=x-a/2 if rtl else x+a/2;out.append((im,cx,y0+j*lh,w[1],a,z));x+=-(a+gap) if rtl else (a+gap)
    return out
  def _say(s,fr,t):
    for c in s.caps:
      if not c['t0']-.05<=t<c['t1']+.02:continue
      if 'L' not in c:c['L']=s._layout(c)
      ex=sst((t-(c['t1']-.14))/.14)
      for im,cx,cy,tw,a,z in c['L']:
        u=t-tw+.03
        if u<=0:continue
        if c['style']=='rise':      # each word climbs out of its own line and leaves upward
          e=expo(u/.42);o=(1-e)*z*1.25-ex*z*.9;al=cl(u/.09)*(1-ex);paste(fr,im,cx,cy+o,1+.05*math.exp(-u*8),al,(1-e)*5)
        elif c['style']=='blur':
          e=expo(u/.38);q=im.filter(ImageFilter.GaussianBlur((1-e)*z*.22)) if e<.97 else im;paste(fr,q,cx,cy+(1-e)*z*.35,1.12-.12*e,cl(u/.12)*(1-ex))
        else:e=pop(u,.40);paste(fr,im,cx,cy+36*(1-min(1,e)),.62+.38*e,cl(u/.05)*(1-ex),4*(1-min(1,e)))
  def dot(s,color='violet'):
    r=66;y,x=np.mgrid[-r:r+1,-r:r+1];d=np.hypot(x,y)/r;a=np.clip(1-d,0,1)**2.2*200;c=rgb(s.pal.get(color,color));k=np.clip((.17-d)*r/1.5,0,1);im=np.zeros((2*r+1,2*r+1,4),np.uint8)
    for i in range(3):im[...,i]=np.clip(c[i]*(1-k)+255*k,0,255)
    im[...,3]=np.maximum(a,k*255);s.dotc=(Image.fromarray(im),c);return s
  def _dot(s,fr,t):
    if not s.dotc:return
    T=sorted((tw,cx,cy+z*.62) for c in s.caps for (_,cx,cy,tw,a,z) in (c.get('L') or c.setdefault('L',s._layout(c))))
    if not T:return
    def at(t):
      p=T[0];n=None
      for h in T:
        if h[0]<=t:p=h
        else:n=h;break
      bx,by=p[1]+15*math.sin(t*5),p[2]+8*math.cos(t*7)
      if n:
        d=min(.18,n[0]-p[0]);e=sst((t-(n[0]-d))/d) if d>0 else 1;return bx+(n[1]-bx)*e,by+(n[2]-by)*e-46*math.sin(math.pi*e)
      return bx,by
    if not any(c['t0']-.2<=t<c['t1'] for c in s.caps):return
    for j in range(5,0,-1):x,y=at(t-j*.010);paste(fr,s.dotc[0],x,y,.64-.07*j,.28)
    x,y=at(t);paste(fr,s.dotc[0],x,y,.8,1)
    for h,hx,hy in T:
      u=t-h
      if 0<=u<.32:s.ring(fr,hx,hy,10+60*eo(u/.32),s.dotc[1],1-u/.32,6)
  def ring(s,fr,x,y,r,c,al,w=8):
    k=int(r+w+4);o=rgba((2*k,2*k));ImageDraw.Draw(o).ellipse((k-r,k-r,k+r,k+r),outline=rgb(s.pal.get(c,c) if isinstance(c,str) else c)+(int(255*cl(al)),),width=int(w));paste(fr,o,x,y)
  # -------------------------------------------- interface pieces (each returns fn(t)->picture)
  def ui(s,t0,t1,fn,pos=(540,318),enter=(0,-180),leave=(0,-240),z=1.):s.uis.append((t0,t1,fn,pos,enter,leave,z));return s
  def box(s,w,h,r,fill,ol=None,ow=4):im=rgba((w*2,h*2));ImageDraw.Draw(im).rounded_rectangle((3,3,w*2-4,h*2-4),r*2,fill=fill,outline=ol,width=ow*2);return im.resize((w,h),Image.LANCZOS)
  def shadow(s,im,b=18,o=.6):q=rgba((im.width+90,im.height+90));m=Image.new('L',q.size,0);m.paste(im.split()[3],(45,55));q.paste((6,5,24,255),(0,0),m.filter(ImageFilter.GaussianBlur(b)).point(lambda v:int(v*o)));q.alpha_composite(im,(45,45));return q
  def _send(s,d,x,y,r,on):
    d.ellipse((x-r,y-r,x+r,y+r),fill=s.pal['amber'] if on else s.pal['violet']);k=r/44;c=s.pal['ink'] if on else '#FFFFFF';d.line((x,y+22*k,x,y-20*k),fill=c,width=9);d.line((x-18*k,y-4*k,x,y-22*k,x+18*k,y-4*k),fill=c,width=9,joint='curve')
  def prompt(s,text,t_type,t_send,w=900):
    def fn(t):
      im=s.box(w,136,68,rgb(s.pal['ink'])+(244,),s.pal['violet'],5);d=ImageDraw.Draw(im);s_=text[:int(cl((t-t_type)/max(.01,t_send-t_type-.06))*len(text)+.001)];f=s.F(54,True);rt=not isl(text);X=w-52
      if s_:d.text((X,68),s_,font=f,fill='white',anchor='rm',**dirn(text))
      x=X-(f.getlength(s_,**dirn(text)) if s_ else 0)-12
      if int(t*6)%2==0:d.rectangle((x-5,40,x,96),fill=s.pal['cyan'])
      s._send(d,76,68,46*(1-.16*math.exp(-((t-t_send)/.05)**2)),t>t_send-.03);return s.shadow(im)
    return fn
  def progress(s,label,p,done='جاهز',w=640):
    """p(t) 0..1: tie it to what the picture shows"""
    def fn(t):
      q=cl(p(t))
      if q>=1:
        tw=int(s.F(52).getlength(done,**dirn(done)));W=tw+190;im=s.box(W,136,68,rgb(s.pal['ink'])+(244,),s.pal['amber'],5);d=ImageDraw.Draw(im);d.text((W-108,66),done,font=s.F(52),fill='white',anchor='rm',**dirn(done));x=W-62;d.ellipse((x-36,32,x+36,104),fill=s.pal['amber']);d.line((x-17,69,x-4,83,x+19,54),fill=s.pal['ink'],width=10,joint='curve');return s.shadow(im)
      im=s.box(w,136,68,rgb(s.pal['ink'])+(244,),s.pal['violet'],5);d=ImageDraw.Draw(im);d.text((w-46,54),label,font=s.F(44),fill='white',anchor='rm',**dirn(label));d.text((52,54),f'{int(q*100)}%',font=s.F(48),fill=s.pal['cyan'],anchor='lm');d.rounded_rectangle((48,92,w-48,108),8,fill='#2c2766');d.rounded_rectangle((w-48-(w-96)*max(.03,q),92,w-48,108),8,fill=s.pal['cyan']);return s.shadow(im)
    return fn
  def tag(s,text,color='amber',ink=None,size=52,down=True):
    c=s.pal.get(color,color);f=s.F(size);w=int(f.getlength(text,**dirn(text)))+76;h=int(size*1.95);im=rgba((w,h+30));im.paste(s.box(w,h,h//2,c),(0,0));d=ImageDraw.Draw(im)
    if down:d.polygon([(w/2-24,h-6),(w/2+24,h-6),(w/2,h+26)],fill=c)
    d.text((w/2,h/2-2),text,font=f,fill=ink or s.pal['ink'],anchor='mm',**dirn(text));q=s.shadow(im);return lambda t:q
  def pill(s,text,color='violet',size=46):c=s.pal.get(color,color);f=s.F(size);w=int(f.getlength(text,**dirn(text)))+74;im=s.box(w,int(size*1.95),int(size*.97),rgb(s.pal['ink'])+(246,),c,4);ImageDraw.Draw(im).text((w/2,size*.95),text,font=f,fill='white',anchor='mm',**dirn(text));q=s.shadow(im);return lambda t:q
  def badge(s,n,color='violet'):
    c=s.pal.get(color,color);im=rgba((340,340));d=ImageDraw.Draw(im);d.ellipse((20,20,320,320),fill=c,outline='white',width=14);d.text((170,170),str(n),font=s.F(200),fill='white' if lab(c)[0]<150 else s.pal['ink'],anchor='mm');q=s.shadow(im.resize((170,170),Image.LANCZOS));return lambda t:q
  def comment(s,keys,hint='اكتب تعليق',t_send=9e9,w=860):
    """keys [(time,text)...]: what is typed in the comment field"""
    def fn(t):
      im=s.box(w,120,60,rgb(s.pal['ink'])+(246,),'#ffffff',4);d=ImageDraw.Draw(im);v=[k for q,k in keys if q<=t]
      if v:d.text((w-60,59),v[-1],font=s.F(70),fill=s.pal['amber'],anchor='rm',**dirn(v[-1]))
      else:d.text((w-60,59),hint,font=s.F(44,True),fill='#b9b6dd',anchor='rm',**dirn(hint))
      s._send(d,68,60,42*(1-.18*math.exp(-((t-t_send)/.05)**2)),t>=t_send-.03);return s.shadow(im)
    return fn
  def _ui(s,fr,t):
    for t0,t1,fn,pos,en,lv,z in s.uis:
      if t0<=t<t1:
        e=pop(t-t0,.44);o=sst((t-(t1-.15))/.15);x,y=pos(t) if callable(pos) else pos;k=1-min(1,e);paste(fr,fn(t),x+en[0]*k+lv[0]*o,y+en[1]*k+lv[1]*o,z*(.74+.26*e)*(1-.2*o),cl((t-t0)/.07)*(1-o))
  # -------------------------------------------- export
  def frame(s,f):
    t=f/s.fps;fr=s.grade(s.plate(f),t,f)
    for g in s.under:g(s,fr,t)
    s._say(fr,t);s._dot(fr,t);s._ui(fr,t)
    for g in s.over:g(s,fr,t)
    return fr
  def still(s,times,out='check'):
    os.makedirs(out,exist_ok=True)
    for t in times:f=min(s.N-1,int(round(t*s.fps)));Image.fromarray(s.frame(f)).save(f'{out}/{f:05d}.jpg',quality=93)
  def band(s,dark=.50,light=.13,split=900):
    """the picture gets a little darker behind the words (soft edges), so white and gold read on a bright sea or sky. Lines above y=split get `light`"""
    yy,xx=np.mgrid[0:s.H:4,0:s.W:4].astype(np.float32);k0=s.H/1920;keep={}
    def fn(p,fr,t):
      best={}
      for c in p.caps:
        a=max(0,min(1,(t-c['t0'])/.16))*max(0,min(1,(c['t1']+.05-t)/.16))
        if a>0 and c['size']>60:q=(c['y'],len(c['lines']));best[q]=max(best.get(q,0),a)
      for (y,n),a in best.items():
        if (y,n) not in keep:keep[(y,n)]=cv2.resize(np.exp(-((yy-(y-10)*k0)/((90+75*n)*k0))**4)*(1-.35*((xx-s.W/2)/(s.W/2))**4),(s.W,s.H))
        m=(256*(1-(dark if y>split else light)*a*keep[(y,n)])).astype(np.uint16)[...,None];fr[:]=((fr.astype(np.uint16)*m)>>8).astype(np.uint8)
    s._colors=lambda c:(s.pal['white'],s.pal['amber'],rgb(s.pal['ink']));s.under.append(fn);return s      # on a dark band: white words, accent word in the card's gold
  def marks(s,scenes):
    """second and scene name on top, only for a preview: the answer is then as short as «عدل الثانية 12». scenes=[(0,'١ الهوك'),(4.3,'٢ التحدي')]"""
    f=ImageFont.truetype(s.body or s.font,34,layout_engine=RAQ);acc=s.pal.get('amber','#FFB020')
    def fn(p,fr,t):
      n='مشهد '+[x for x in scenes if x[0]<=t+1e-6][-1][1];L=rgba((1080,84));d=ImageDraw.Draw(L);d.rounded_rectangle((30,8,206,72),32,fill=(9,8,12,150));d.text((118,39),f'{t:04.1f} s',font=f,fill='#FFFFFF',anchor='mm');w=int(f.getlength(n,direction='rtl'))+60;d.rounded_rectangle((1050-w,8,1050,72),32,fill=(9,8,12,150));d.text((1050-w/2,39),n,font=f,fill=acc,anchor='mm',direction='rtl');paste(fr,L,s.W/2,96)
    s.over.append(fn);return s
  def export(s,out,audio=None,crf=18,maxrate='22M',width=None):
    c=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{s.W}x{s.H}','-r',str(s.fps),'-i','-']+(['-i',audio,'-c:a','aac','-b:a','192k','-shortest'] if audio else [])+['-c:v','libx264','-preset','slow','-profile:v','high','-crf',str(crf),'-x264-params','aq-mode=3:aq-strength=1.1:deblock=1,0','-maxrate',maxrate,'-bufsize','44M','-g',str(s.fps//2),'-pix_fmt','yuv420p','-vf',(f'scale={width}:-2:flags=area:' if width else 'scale=')+'out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out];p=subprocess.Popen(c,stdin=subprocess.PIPE)
    for f in range(s.N):p.stdin.write(s.frame(f).tobytes())
    p.stdin.close();return p.wait()
