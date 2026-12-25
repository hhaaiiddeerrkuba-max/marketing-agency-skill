"""Story moves with real objects (the ones from the «Opus 5.6» reel), ready to reuse. R=(first,last) plate frame, times in seconds, the named time is always the moment of impact, so sound and picture share one number."""
from objects import *
def orb(c,r,az,h):return (c[0]+r*math.sin(az),c[1]-r*math.cos(az),h)        # camera on a circle around c at height h
def enter(o,R,t,how='drop',d=.45,h=2.,idle=.25,out=None,kicks=(),turn=None):
  """how: drop (falls and bounces), pop (springs out of nothing), spin (arrives turning), rise, side. idle = slow turn (rad/s). out = second it leaves. kicks = seconds of a small hop. turn(t) = your own angle"""
  o.rotation_mode='XYZ';L,Q,Z=[tuple(v) for v in (o.location,o.rotation_euler,o.scale)];size=max(1e-3,max((o.matrix_world.to_scale())))
  def fn(T):
    u=T-t;p=cl((T-t+d)/d);x=z=0.;k=1.;a=turn(T) if turn else idle*(T-t)
    if how=='drop':z=h*(1-p*p) if u<0 else abs(math.sin(u*7.2))*.10*h*math.exp(-u*3.6)
    elif how=='pop':k=max(.001,spring(u+.08,6,12))
    elif how=='spin':a-=math.radians(200)*(1-eo(p,4));k=max(.001,eo(p,3))
    elif how=='rise':z=-h*(1-eo(p,4))
    elif how=='side':x=h*(1-back(p,1.2))
    for q in kicks:
      if T>q:w=math.exp(-(T-q)*5)*abs(math.sin(min(math.pi,(T-q)*11)));z+=.05*h*w;k*=1+.12*w;a+=0 if turn else .7*eo((T-q)/.7)
    if out:e=sst2((T-out)/.3);k*=max(.001,1-e);z+=.3*h*e
    return dict(location=(L[0]+x,L[1],L[2]+z),rotation_euler=(Q[0],Q[1],Q[2]+a),scale=(Z[0]*k,Z[1]*k,Z[2]*k))
  anim(o,R,fn);return o
def printing(e,R,t0,t1,hot='#FF6A1A',head=True):
  """the object is printed layer by layer from the bottom: hot edge, print head circling above it, head flies off at t1"""
  V,_=trimesh(e);lo,hi=V.min(0),V.max(0);H=float(hi[2]-lo[2]);c=(lo+hi)/2;s=H/.0585;pr=lambda T:-.02+1.06*sst((T-t0)/(t1-t0))
  for k in cutall(e,float(lo[2]),float(hi[2]),'below',hot,width=.030,strength=6.,noise=0.):asock(k,R,pr)
  if not head:return None
  br=mat('brass','#D9A45A',1,.2);al=mat('hal','#BFC1CC',1,.28);dk=mat('hdk','#101014',.4,.4);P=[lathe([(.0004,0),(.0011,0),(.0045,.0045),(.0045,.007),(.0065,.007),(.0065,.0115),(.003,.0115)],br,48),bevelbox('hb',(.022,.016,.011),(0,0,.018),al,.0012)]+[lathe([(.002,.026+i*.0028),(.0095,.026+i*.0028),(.0095,.0272+i*.0028),(.002,.0272+i*.0028)],al,48) for i in range(8)]+[lathe([(.0045,.0235),(.0045,.05)],al,32),bevelbox('fan',(.034,.028,.045),(0,.008,.072),dk,.003)];g=group(P,'head');g.scale=(s*.8,)*3;W=float(max(hi[0]-lo[0],hi[1]-lo[1]))
  def fn(T):
    a=T*21;r=W*(.30+.12*math.sin(T*7));up=eo((T-t1)/.35,2);dn=1-eo((T-t0+.5)/.45);z=float(lo[2])+H*cl(pr(T))+.008*s;return dict(location=(float(c[0])+r*math.cos(a)*(1-up)+W*up,float(c[1])+r*math.sin(a)*(1-up)+W*.6*up,z+3.2*H*up+1.6*H*dn))
  anim(g,R,fn);return g
def papers(target,R,t0,go,done,textures,n=36,size=(.21,.297),spread=.14,at=None,seed=4):
  """a mess of sheets lands at t0, at `go` it swirls into one point and `target` springs out of it at `done`"""
  q=random.Random(seed);M=[paper(p) if isinstance(p,str) else p for p in textures];at=at or tuple(target.location)
  for i in range(n):
    p=sheet('pg',*size,M[i%len(M)],nx=6,ny=6,curl=q.uniform(-.03,.05));s0=(at[0]+q.uniform(-1,1)*spread,at[1]+q.uniform(-1,1)*spread,.003+i*.0062+q.uniform(0,.004));r0,tx,ty,a,dl=q.uniform(-1.4,1.4),q.uniform(-.13,.13),q.uniform(-.13,.13),q.uniform(0,6.28),q.uniform(0,.16);d=i/n*.55;p.rotation_mode='XYZ'
    def fn(T,s0=s0,r0=r0,tx=tx,ty=ty,a=a,dl=dl,d=d):
      e=eo((T-t0-d+.32)/.38,2);w=sst((T-go-dl)/max(.2,done-go-.05));sw=math.sin(math.pi*w);k=1 if w<.82 else max(.001,1-(w-.82)/.18)
      return dict(location=(lerp(s0[0],at[0],w)+.30*sw*math.cos(a+3*w),lerp(s0[1],at[1],w)+.22*sw*math.sin(a+3*w),lerp(s0[2]+.75*(1-e),at[2],w)+.10*sw),rotation_euler=(tx+(1-e)*1.2+w*(1.25-tx)+sw*2*math.cos(a),ty*(1-w)+sw*1.8*math.sin(a),r0*(1-w)),scale=(k,)*3)
    anim(p,R,fn)
  return enter(target,R,done,'pop',idle=0,turn=lambda T:math.radians(200)*(1-eo((T-done)/.75,3)))
class Tasks:
  """The screen that works by itself: rows get ticked by a cursor, then a banner. draw() writes the picture sequence for a laptop or phone screen; cur(u) is the cursor (u = seconds since the shot began), also used to move the real mouse."""
  def __init__(s,rows,clicks,done,banner='خلص الشغل',font=None,wake=.55,size=(1600,1000),pal=None):s.rows,s.clicks,s.done,s.banner,s.font,s.wake,s.size=rows,list(clicks),done,banner,font,wake,size;s.pal={**dict(bg0='#0E0A2C',bg1='#24126A',row='#221D58',line='#4A42A0',on='#0D4A63',tick='#19D3FF',ban='#FFB020',ink='#0F1230'),**(pal or {})};n=len(rows);s.y=[130+i*(750//max(1,n)) for i in range(n)];s.P=[(640,860)]+[(1392,y+102) for y in s.y]+[(900,560)];s.K=[wake]+s.clicks+[done+.37]
  def cur(s,u):
    if u<=s.K[0]:return s.P[0]
    for i in range(len(s.K)-1):
      if u<s.K[i+1]:e=sst((u-s.K[i])/((s.K[i+1]-s.K[i])*.86));a,b=s.P[i],s.P[i+1];q=math.sin(math.pi*e);return a[0]+(b[0]-a[0])*e+(40 if i==0 else -60)*q,a[1]+(b[1]-a[1])*e-(30*q if i==0 else 0)
    return s.P[-1]
  def draw(s,out,dur,fps=RFPS):
    from PIL import Image,ImageDraw,ImageFont
    os.makedirs(out,exist_ok=True);F=lambda z:ImageFont.truetype(s.font,int(z),layout_engine=ImageFont.Layout.RAQM);kw=lambda t:{} if all(ord(c)<1000 for c in t) else dict(direction='rtl');W,H=s.size;p=s.pal;a,b=[np.array([int(p[k][i:i+2],16) for i in (1,3,5)],float) for k in ('bg0','bg1')];bg=Image.fromarray(np.repeat((a+(b-a)*np.linspace(0,1,H)[:,None])[:,None],W,1).astype(np.uint8))
    for f in range(int(dur*fps)+1):
      t=f/fps;im=bg.copy();d=ImageDraw.Draw(im)
      for r,tt,y in zip(s.rows,s.clicks,s.y):
        on=t>=tt;u=t-tt;d.rounded_rectangle((90,y,W-90,y+206),40,fill=p['on'] if on else p['row'],outline=p['tick'] if on else p['line'],width=8);c=62*(1+.18*math.exp(-u*10) if on else 1);cx,cy=1392,y+103;d.rounded_rectangle((cx-c,cy-c,cx+c,cy+c),30,fill=p['tick'] if on else p['bg0'],outline=p['tick'] if on else '#7F78D8',width=8)
        if on:q=[(cx-32,cy+2),(cx-8,cy+28),(cx+36,cy-24)];d.line(q[:2] if u<.06 else q,fill='#08142B',width=20,joint='curve')
        d.text((1280,y+100),r,font=F(112),fill='#FFFFFF',anchor='rm',**kw(r))
      x,y=s.cur(t)
      for tt in s.clicks:
        u=t-tt
        if 0<=u<.25:r=30+150*u/.25;d.ellipse((x-r,y-r,x+r,y+r),outline='#FFFFFF',width=max(1,int(12*(1-u/.25))))
      if s.banner and t>=s.done:
        k=spring((t-s.done)/.6);w,h=1120*k,330*k
        if w>40:L=Image.new('RGBA',(W,H),(6,4,24,int(170*min(1,(t-s.done)/.1))));D=ImageDraw.Draw(L);D.rounded_rectangle((W/2-w/2,H/2-h/2,W/2+w/2,H/2+h/2),int(80*k),fill=p['ban']);D.text((W/2,H/2-4),s.banner,font=F(max(8,170*k)),fill=p['ink'],anchor='mm',**kw(s.banner));im=Image.alpha_composite(im.convert('RGBA'),L).convert('RGB');d=ImageDraw.Draw(im)
      if t<s.done+.05:d.polygon([(x+a_*4.4,y+b_*4.4) for a_,b_ in ((0,0),(0,34),(8,27),(13,39),(19,36),(14,25),(25,25))],fill='#FFFFFF',outline='#08081A',width=7)
      im.save(f'{out}/u{f+1:04d}.png')
    return f'{out}/u0001.png'
def selfmouse(ms,R,T0,tasks,at=(0,0,0),reach=(.066,.040)):
  """a real mouse that nobody holds: it wakes, glides with the screen cursor and clicks by itself"""
  ms.rotation_mode='XYZ'
  def fn(T):
    u=T-T0;x,y=tasks.cur(u);x2,_=tasks.cur(u+.02);ck=sum(math.exp(-((u-c)/.035)**2) for c in tasks.clicks);w=math.exp(-((u-tasks.wake+.05)/.06)**2);return dict(location=(at[0]+(x-1000)/900*reach[0],at[1]-(y-560)/600*reach[1],at[2]+.004*w-.0012*ck),rotation_euler=(.02*ck,0,cl(-(x2-x)/420,-.3,.3)+.10))
  anim(ms,R,fn);return ms
def podiums(items,R,times,at=(0,0,0),gap=.165,glow=('#6A3DFF','#19D3FF','#FFB020'),steps=(0,.17,0),swing=.45):
  """a vote: each item stands on its own lit podium and hops when its word is said (times). swing = how far it turns left and right (0 = keeps turning)"""
  n=len(items)
  for i,(o,T) in enumerate(zip(items,times)):
    x=at[0]+((n-1)/2-i)*gap;z=steps[i%len(steps)];p,v=podium(.1,.09+z,glow[i%len(glow)]);p.location=(x,at[1]+(.16 if z else -.06),at[2]);asock(v,R,lambda t,T=T:.6+18*eo((t-T)/.1)*(math.exp(-max(0,t-T)*1.2)*.7+.3));o.location=(x,at[1]+(.16 if z else -.06),at[2]+.092+z+o.location[2]);enter(o,R,R[0]/RFPS+.25+.12*i,'pop',idle=.6,kicks=(T,),turn=(lambda t,i=i:swing*math.sin(1.3*t+i)) if swing else None)
def shake(t,hits,amp=.012):
  """camera shake after an impact; add it to the look-at point"""
  return sum(amp*math.exp(-(t-h)*9)*math.sin((t-h)*70) for h in hits if t>=h)
