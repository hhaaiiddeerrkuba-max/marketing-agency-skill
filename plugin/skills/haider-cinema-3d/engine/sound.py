"""Original music and effects written in code (no samples, no licences), locked to the picture and mixed around the voice.
  T=Track(8.6, beats=[.52,1.62,3.2,5.35,7.45])        # moments that must fall on the beat; the tempo is fitted to them
  T.part(.5,3.0,'light').part(3.0,8.2,'full').drop(3.2).riser(2.2,3.2)
  T.fx('splash',.52).fx('morph',1.2,dur=.8).fx('freeze',3.1).fx('melt',4.4); T.voice('vo.wav'); T.master('audio.wav')"""
import json,subprocess,os,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;mf=lambda m:440*2**((m-69)/12);T_=lambda d:np.arange(int(d*SR))/SR
def _f(x,k,w,o=2):return sosfilt(butter(o,w,k,fs=SR,output='sos'),x)
bp=lambda x,a,b,o=2:_f(x,'band',[a,b],o);lp=lambda x,f,o=2:_f(x,'low',f,o);hp=lambda x,f,o=2:_f(x,'high',f,o)
VOICE='highpass=f=85,afftdn=nr=8:nf=-45,equalizer=f=3500:t=q:w=2:g=-1.5,equalizer=f=6500:t=q:w=3:g=-2.5,equalizer=f=3000:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2:attack=8:release=120:makeup=3,alimiter=limit=0.89'
class Track:
  PROG=['Am','F','C','G'];CH=dict(Am=(57,60,64),F=(53,57,60),C=(48,55,64),G=(55,59,62),Dm=(50,57,65),E=(52,56,59),Em=(52,55,59),Bb=(53,58,62));ROOT=dict(Am=33,F=29,C=36,G=31,Dm=38,E=28,Em=28,Bb=34)
  def __init__(s,dur,beats=(),bpm=None,lo=104,hi=136,prog=None,seed=11):
    s.D=dur;s.N=int((dur+.8)*SR);s.r=np.random.default_rng(seed);s.B={k:np.zeros((2,s.N)) for k in ('kick','drum','mus','fx')};s.parts=[];s.v=None;s.kt=[];s.prog=prog or s.PROG;s.off=0.
    b=[x if isinstance(x,tuple) else (x,1) for x in beats];best=None
    for q in ([bpm] if bpm else np.arange(lo,hi,.25)):
      p=60/q
      for o in np.arange(0,p,.01):
        e=sum(w*abs(((t-o)/p+.5)%1-.5)*p for t,w in b)+abs(q-124)*.0006
        if best is None or e<best[0]:best=(e,q,o)
    s.bpm,s.off=float(best[1]),float(best[2]);s.b=60/s.bpm;s.down=int(round((b[0][0]-s.off)/s.b))%4 if b else 0
  def nz(s,d):return s.r.standard_normal(int(d*SR))
  def add(s,bus,t,x,g=1.,pan=0.):
    x=np.atleast_2d(x)
    if x.shape[0]==1:a=(pan+1)*np.pi/4;x=np.vstack([x[0]*np.cos(a),x[0]*np.sin(a)])*1.2
    i=int(t*SR);k=max(0,-i);i=max(0,i);n=min(x.shape[1]-k,s.N-i)
    if n>0:s.B[bus][:,i:i+n]+=g*x[:,k:k+n]
  # ---- instruments
  def kick(s):t=T_(.34);x=np.sin(2*np.pi*np.cumsum(46+120*np.exp(-t*38))/SR)*np.exp(-t*9.5);x[:240]+=.5*s.r.standard_normal(240)*np.linspace(1,0,240);return np.tanh(1.7*x)*.9
  def clap(s):t=T_(.28);e=sum(np.exp(-np.maximum(0,t-d)*(230 if i<2 else 24))*(t>=d) for i,d in enumerate((0,.011,.022)));return bp(s.nz(.28),900,5200)*e*.55
  def hat(s,op=False):t=T_(.16 if op else .05);return hp(s.nz(.16 if op else .05),7500)[:len(t)]*np.exp(-t*(22 if op else 95))*.30
  def pluck(s,m,d=.5,br=1.):
    t=T_(d);f=mf(m);x=np.zeros_like(t)
    for k in range(1,14):
      if f*k>14000:break
      for q in (.997,1.003):x+=np.sin(2*np.pi*f*k*q*t+k)*np.exp(-t*(5+k*2.6/br))/k
    return x*.16*np.minimum(1,t/.003)
  def bass(s,m,d=.3):t=T_(d);f=mf(m);x=sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(2.5+k*1.3))/k for k in range(1,10));return np.tanh(1.5*x)*.42*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.02)
  def pad(s,ms,d):
    t=T_(d);o=[]
    for c in (1,-1):o.append(sum(sum(np.sin(2*np.pi*mf(m)*(1+q*c)*k*t+s.r.random()*6)/k**1.4 for k in range(1,7)) for m in ms for q in (-.006,0,.007)))
    return np.array(o)*.018*np.minimum(1,t/.12)*np.minimum(1,(d-t)/.12)
  def bell(s,m,d=1.3):t=T_(d);f=mf(m);return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*q) for r,a,q in ((1,1,3.2),(2.,.5,5),(2.76,.38,7),(5.4,.2,12)))*.24
  # ---- arrangement
  def part(s,a,b,kind='full'):s.parts.append((a,b,kind));return s     # full, light (no kick), sneak (dry plucks), air (pad only)
  def _arr(s):
    k_=lambda t:next((k for a,b,k in s.parts if a-.02<=t<b-.02),None);n=0
    while s.off+(n-8)*s.b<s.D:
      t=s.off+(n-8)*s.b;q=n-8-s.down;k=k_(t)
      if t>=0 and k in('full','light'):
        if k=='full':s.kt.append(t);s.add('kick',t,s.kick());s.add('drum',t+s.b/2,s.hat(True),.55,.25)
        if q%4 in (1,3):s.add('drum',t,s.clap(),.8 if k=='full' else .45,.05)
        for z in (.25,.75):s.add('drum',t+s.b*z,s.hat(),.6,-.3)
      if t>=0 and k=='sneak':s.add('drum',t+s.b/2,bp(s.nz(.05),1600,3600)*np.exp(-T_(.05)*110),.55,.3)
      n+=1
    for bar in range(-2,int(s.D/(4*s.b))+2):
      c=s.prog[bar%len(s.prog)];t0=s.off+(s.down+4*bar)*s.b;ms=s.CH[c];rt=s.ROOT[c]
      if any(k_(t0+i*s.b) for i in range(4)):
        q=s.pad(ms,4*s.b);w=np.array([1. if k_(t0+i/SR) in('full','light','air') else 0. for i in range(0,q.shape[1],480)]);s.add('mus',t0,q*np.interp(np.arange(q.shape[1]),np.arange(len(w))*480,w),1.3)
      for i in range(16):
        t=t0+i*s.b/4;k=k_(t)
        if t<0 or not k:continue
        if k=='full' and i%4!=1:s.add('mus',t,s.bass(rt+(12 if i%8==7 else 0),s.b/4*.95),.95)
        if k in('full','light') and (k=='full' or i in (0,3,6,8,11,14)):
          x=s.pluck((ms[0]+12,ms[1]+12,ms[2]+12,ms[1]+24)[(i*3+bar)%4],.42,1.5 if k=='full' else .9);g=.6 if k=='full' else .42;s.add('mus',t,x,g,-.35 if i%2 else .35);s.add('mus',t+s.b*.75,x,g*.32,.6 if i%2 else -.6)
        if k=='sneak' and i in (0,4,6,8,12,15):s.add('mus',t,s.pluck((45,48,47,45,41,44)[(0,4,6,8,12,15).index(i)],.3,.55),1.5,-.1)
  def riser(s,a,b,g=.9):d=b-a;t=T_(d);p=t/d;n=s.nz(d)[:len(t)];x=bp(n,500,1800)*(1-p)+hp(n,3500)*p;s.add('fx',a,(x*.55+.35*np.sin(2*np.pi*np.cumsum(180+900*p**2.4)/SR))*p**2.1*np.minimum(1,(d-t)/.015),g);return s
  def drop(s,t,g=.95):s.fx('boom',t,g);return s
  # ---- effects, each placed on the exact picture moment
  def fx(s,name,t,g=1.,pan=0.,dur=None,note=None):
    A=lambda x,gg=1.,p=pan,dt=0.:s.add('fx',t+dt,x,g*gg,p)
    if name in('whoosh','whoosh_l'):
      d=dur or .42;u=T_(d);p=u/d;n=s.nz(d)[:len(u)];x=(bp(n,250,1100)*np.sin(np.pi*p)+bp(n,1100,4200)*np.exp(-((p-.45)/.2)**2)*.9)*np.sin(np.pi*p**.7)**2;q=(np.linspace(-.7,.7,len(u))*(1 if name=='whoosh' else -1)+1)*np.pi/4;s.add('fx',t-d*.45,np.array([np.cos(q),np.sin(q)])*x*.62,g)
    elif name=='boom':u=T_(1.1);A(np.tanh(1.6*np.sin(2*np.pi*np.cumsum(34+62*np.exp(-u*9))/SR)*np.exp(-u*3.6))*.8+lp(s.nz(1.1),600)*np.exp(-u*7)*.5)
    elif name=='click':u=T_(.035);A(np.sin(2*np.pi*(note or 2100)*u)*np.exp(-u*170)*.6+hp(s.nz(.035),3000)*np.exp(-u*240)*.35)
    elif name=='key':u=T_(.05);A(bp(s.nz(.05),1300,5200)*np.exp(-u*120)*.55+np.sin(2*np.pi*(210+60*s.r.random())*u)*np.exp(-u*85)*.35)
    elif name=='typing':
      q=t
      while q<t+(dur or .8):s.fx('key',q,.5*g*(.7+.6*s.r.random()),s.r.uniform(-.4,.4));q+=.045+.02*s.r.random()
    elif name=='bell':A(s.bell(note or 84))
    elif name=='success':A(s.bell(83),.6);A(s.bell(88),.6,pan+.2,.07)
    elif name=='pop':u=T_(.12);A(np.sin(2*np.pi*((note or 700)+900*u)*u)*np.exp(-u*30)*.5)
    elif name=='clang':u=T_(1.2);A(sum(a*np.sin(2*np.pi*f*u)*np.exp(-u*q) for f,a,q in ((430,.8,5),(1170,.6,6.5),(1890,.45,8),(2730,.3,10),(4110,.2,14)))*.26+hp(s.nz(1.2),2500)*np.exp(-u*60)*.4)
    elif name=='bonk':u=T_(.5);A(np.sin(2*np.pi*np.cumsum(230*np.exp(-u*5)+90+26*np.sin(2*np.pi*13*u)*np.exp(-u*4))/SR)*np.exp(-u*6.5)*.8+bp(s.nz(.5),300,1500)*np.exp(-u*70)*.8)
    # gel family
    elif name=='bloop':u=T_(.22);f=(note or 260)*(1+1.7*(u/.22)**1.6);A(np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*np.minimum(1,u/.22))**1.2*np.exp(-u*5)*.6)
    elif name=='splash':
      A(bp(s.nz(.55),350,2600)*np.exp(-T_(.55)*9)*.6);u=T_(.3);A(np.sin(2*np.pi*np.cumsum(190*np.exp(-u*9)+55)/SR)*np.exp(-u*8)*.9)
      for i in range(7):s.fx('bloop',t+.05+.075*i+.03*s.r.random(),g*(.42-.045*i),s.r.uniform(-.7,.7),note=300+90*i+60*s.r.random())
    elif name=='morph':   # wet stretch: moving vowel over filtered noise, with small bubbles
      d=dur or .8;u=T_(d);p=u/d;w=np.sin(np.pi*p)**1.3;f=95+150*np.sin(np.pi*p*1.0)**2+26*np.sin(2*np.pi*7.5*u);x=sum(np.sin(2*np.pi*np.cumsum(f*k)/SR)/k for k in (1,2,3,4));n=s.nz(d)[:len(u)];x=np.tanh(x)*.28*w+bp(n,500,1700)*w*(.5+.5*np.sin(2*np.pi*11*u))**2*.45;q=np.sin(2*np.pi*.8*u)*.5;s.add('fx',t,np.array([x*np.cos((q+1)*np.pi/4),x*np.sin((q+1)*np.pi/4)])*1.2,g)
      for i in range(int(d*9)):s.fx('bloop',t+d*(.12+.8*s.r.random()),g*.22,s.r.uniform(-.6,.6),note=260+420*s.r.random())
    elif name=='freeze':  # crystals growing
      d=dur or .55;u=T_(d);A(hp(s.nz(d)[:len(u)],5200)*(s.r.random(len(u))>.986)*2.2*np.sin(np.pi*u/d))
      for i in range(9):A(s.bell(88+int(s.r.choice([0,3,5,7,10,12])),.7),.16,s.r.uniform(-.8,.8),d*i/9)
    elif name=='melt':
      d=dur or .45;u=T_(d);A(np.sin(2*np.pi*np.cumsum(420*np.exp(-u*4.2)+70+18*np.sin(2*np.pi*9*u))/SR)*np.sin(np.pi*u/d)**.8*.42)
      for i in range(6):s.fx('bloop',t+d*s.r.random(),g*.25,s.r.uniform(-.6,.6),note=520-60*i)
    elif name=='shutter':
      for dt,q in ((0,1.),(.055,.8)):s.fx('click',t+dt,g*q,pan,note=1500);A(bp(s.nz(.05),900,4200)*np.exp(-T_(.05)*85)*.7,q,pan,dt)
    elif name=='siren':u=T_(dur or .5);A(np.tanh(2.2*np.sin(2*np.pi*np.cumsum(620+260*np.sin(2*np.pi*3.2*u))/SR))*.22*np.sin(np.pi*u/u[-1])**.6)
    else:raise KeyError(name)
    return s
  # ---- rooms: sea, under water, a skin of jelly that opens, a creature, coins
  def sea(s,a,b,g=.30):
    """waves under everything between a and b"""
    r,d=s.r,b-a;t=T_(d);n=np.array([lp(r.standard_normal(len(t)),700)*.9+bp(r.standard_normal(len(t)),900,5200)*.22 for _ in (0,1)]);w=np.array([.55+.45*np.sin(2*np.pi*.19*t+p)**2 for p in (0,1.1)]);s.add('fx',a,n*w*np.minimum(1,t/.4)*np.minimum(1,(d-t)/.5),g);return s
  def deep(s,a,b,g=.55):
    """inside the water: closed low sound and rising bubbles"""
    r,d=s.r,b-a;t=T_(d);n=np.array([lp(r.standard_normal(len(t)),220) for _ in (0,1)])*2.2+.25*np.sin(2*np.pi*48*t);s.add('fx',a,n*np.minimum(1,t/.08)*np.minimum(1,(d-t)/.25),g)
    for i in range(int(d*13)):s.fx('bloop',a+d*r.random(),.20*r.uniform(.4,1),r.uniform(-.9,.9),note=r.uniform(260,900))
    return s
  def tear(s,t0,d=.6,g=1.):
    """the jelly skin of a wall opens (Gate: from `torn` to `wide`)"""
    u=T_(d);p=u/d;s.add('fx',t0,bp(s.r.standard_normal(len(u)),180,900)*np.sin(np.pi*p)**1.2*.8+np.sin(2*np.pi*np.cumsum(70+260*p**1.7)/SR)*np.sin(np.pi*p)*.5,g);return s
  def whale(s,t0,g=.55,k=1.):
    """call of a big animal, with two echoes. k = pitch"""
    d=1.5;t=T_(d);p=t/d;f=k*(150+190*np.sin(np.pi*p)**1.6-70*p);x=sum(np.sin(2*np.pi*np.cumsum(f*q)/SR+q)/q**1.5 for q in (1,2,3))*np.sin(np.pi*p)**1.1*.42
    for u,v,pan in ((0,1,0.),(.33,.35,.6),(.62,.18,-.6)):s.add('fx',t0+u,x,g*v,pan)
    return s
  def coin(s,t0,g=.4,pan=0.):u=T_(.7);s.add('fx',t0,sum(a*np.sin(2*np.pi*f*u)*np.exp(-u*q) for f,a,q in ((2650,.5,9),(4120,.4,11),(5480,.28,14),(7300,.2,18)))*.32,g,pan);return s
  def voice(s,path,at=0.,chain=True):
    raw=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',path]+(['-af',VOICE] if chain else [])+['-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float);s.v=np.zeros(s.N);i=int(at*SR);n=min(len(raw),s.N-i);s.v[i:i+n]=raw[:n];return s
  def master(s,out,music_db=-14.5,fx_db=-15.5,lufs=-14,tp=-1.5):
    s._arr();rms=lambda x:float(np.sqrt((x**2).mean()+1e-12));db=lambda x:round(20*np.log10(rms(x)),1);ir=np.vstack([s.r.standard_normal(int(.9*SR)) for _ in (0,1)])*np.exp(-T_(.9)*6.5);ir[:,:int(.012*SR)]=0;ir/=np.sqrt((ir**2).sum(1,keepdims=True));rev=lambda B,w:B+w*np.array([fftconvolve(hp(B[c],250),ir[c])[:s.N] for c in (0,1)]);t=np.arange(s.N)/SR;sc=np.ones(s.N)
    for k in s.kt:m=t>=k;sc[m]=np.minimum(sc[m],1-.62*np.exp(-(t[m]-k)/.11))
    mus=rev(s.B['mus'],.22)*sc+(s.B['kick']+rev(s.B['drum'],.10))*.62;fx=rev(s.B['fx'],.18);on=lambda x:x[np.abs(x)>1e-3] if (np.abs(x)>1e-3).any() else x
    if s.v is not None:
      act=np.abs(s.v)>.01;ref=rms(s.v[act]);e=np.convolve(np.abs(s.v),np.ones(int(.09*SR))/int(.09*SR),'same');dk=np.clip(e/(ref*.8),0,1);gm=ref*10**((music_db+3)/20)/rms(on(mus));gf=ref*10**((fx_db+2)/20)/rms(on(fx));mix=s.v+mus*gm*(1-.42*dk)+fx*gf*(1-.30*dk);print('voice',db(s.v[act]),'music under it',db((mus*gm*(1-.42*dk))[:,act]),'effects under it',db((fx*gf*(1-.3*dk))[:,act]))
    else:gm=.13/rms(on(mus)) if s.parts else 0.;gf=.13/rms(on(fx));mix=mus*gm+fx*gf
    mix=np.tanh(mix*1.02)/1.02;mix.T.astype(np.float32).tofile('mix.f32');base=['ffmpeg','-y','-v','info','-f','f32le','-ar',str(SR),'-ac','2','-i','mix.f32'];r=subprocess.run(base+['-af',f'alimiter=limit=0.89,loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(r[r.rindex('{'):r.rindex('}')+1])
    af=f"alimiter=limit=0.89,loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=192000,alimiter=limit=0.78:attack=1:release=50:level=false,aresample={SR},atrim=0:{s.D},afade=t=out:st={s.D-.25:.3f}:d=0.25";subprocess.run(base+['-af',af,'-ar',str(SR),out],check=True,capture_output=True);os.remove('mix.f32');o=subprocess.run(['ffmpeg','-v','info','-i',out,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;rep=[[l.strip() for l in o.splitlines() if k in l][-1] for k in ('I:','Peak:')];print('tempo',s.bpm,'offset',round(s.off,2),rep);return rep
