"""Worked example: a 60 s voice-led sales explainer (stations, guide ball, CAM keys, word captions).
python3 sales_film.py still 1.0 12.6 45.7 | render f0 f1 out.mp4
Study the structure; never reuse its scenes, texts or timings for another video."""
import sys, json, os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from clay import *
HERE=os.path.dirname(os.path.abspath(__file__))
W,H,FPS,DUR=1080,1920,30,60.6
cl=lambda x,a=0.,b=1.:max(a,min(b,x))
def ss(t,a,b): p=cl((t-a)/(b-a)); return p*p*(3-2*p)
def eo(p): return 1-(1-cl(p))**3
def eio(p): p=cl(p); return 4*p**3 if p<.5 else 1-(-2*p+2)**3/2
def spr(t,t0,d=.75,k=6.5,f=2.3):           # wind-up + overshoot + settle
    p=(t-t0)/d
    if p<=0: return 0.
    if p>=1: return 1.
    return 1-math.exp(-k*p)*math.cos(f*math.pi*p)*(1-p)
def out(t,t1,d=.32):                          # anticipation then shrink away
    p=(t-t1)/d
    if p<=0: return 1.
    if p>=1: return 0.
    return (1+.12*math.sin(math.pi*min(1,p/.35))) if p<.35 else 1-eio((p-.35)/.65)
def bounce(t,t0,h=5.,d=.42):                   # falls from h, two damped bounces. returns y offset
    x=t-t0
    if x<0: return h
    if x<d: return h*(1-(x/d)**2)
    x-=d
    for hh,dd in ((h*.10,.30),(h*.025,.17)):
        if x<dd: u=x/dd; return hh*4*u*(1-u)
        x-=dd
    return 0.
def kick(t,t0,a=.12,k=9,w=24): d=t-t0; return a*math.exp(-k*d)*math.sin(w*d) if d>0 else 0.
# ------------------------------------------------ assets
O={}
def pr(lines,w,h,col=INK,size=.4,gap=1.35,yo=0):
    def f(d,s):
        n=len(lines); sz=size*s
        for i,l in enumerate(lines):
            c=col
            if isinstance(l,tuple): l,c=l
            dtext(d,(w*s/2,(h/2+yo+(i-(n-1)/2)*size*gap)*s),l,F(sz),tuple(c)+(255,))
    return f
def slab(txt,w,h,col,tc=INK,size=.42,dep=.16,r=.24,gloss=1.,gap=1.35): return shape(rr(w,h,r),w,h,dep,.08,col,gloss=gloss,printf=pr(txt if isinstance(txt,list) else [txt],w,h,tc,size,gap))
def bub(txt,w,h,col,tail,tc=INK,size=.42,dep=.24,rnd=.16,gap=1.35): return shape(bubble_f(w,h,min(w,h)*.25,tail),w,h,dep,rnd,col,printf=pr(txt,w,h,tc,size,gap,yo=-h*.1) if txt else None)
def tagf(d,s):
    d.polygon([(0,.75*s),(.55*s,0),(2.2*s,0),(2.2*s,1.5*s),(.55*s,1.5*s)],fill=255); d.ellipse((.40*s,.6*s,.70*s,.9*s),fill=0)
def qmark(d,s): dtext(d,(1.1*s,1.3*s),'؟',F(3.1*s),255)
def pause(d,s):
    for x in (.38,1.22): d.rounded_rectangle((x*s,.35*s,(x+.6)*s,2.25*s),.2*s,fill=255)
def ring(d,s):
    d.rounded_rectangle((0,0,1.5*s-1,.9*s-1),.45*s,fill=255); d.rounded_rectangle((.24*s,.24*s,1.26*s,.66*s),.21*s,fill=0)
def check(d,s): d.line([(.25*s,.95*s),(.75*s,1.45*s),(1.7*s,.4*s)],fill=255,width=int(.42*s),joint='curve'); [d.ellipse((x*s-.21*s,y*s-.21*s,x*s+.21*s,y*s+.21*s),fill=255) for x,y in((.25,.95),(1.7,.4),(.75,1.45))]
def cross(d,s): [(d.line([a,b],fill=255,width=int(.42*s)),[d.ellipse((p[0]-.21*s,p[1]-.21*s,p[0]+.21*s,p[1]+.21*s),fill=255) for p in(a,b)]) for a,b in(((.3*s,.3*s),(1.5*s,1.5*s)),((1.5*s,.3*s),(.3*s,1.5*s)))]
def arrow(d,s): d.rounded_rectangle((.42*s,.05*s,.88*s,1.1*s),.1*s,fill=255); d.polygon([(0,.85*s),(1.3*s,.85*s),(.65*s,1.65*s)],fill=255)
def plane(d,s): d.polygon([(0,1.0*s),(2.3*s,0),(1.55*s,1.95*s),(1.05*s,1.3*s)],fill=255)
def build():
    O.update(big=shape(bubble_f(3.3,2.3,.6,-1),3.3,2.3,.3,.2,WH,side=(206,212,242)), ghali=text3('غالي؟',1.0,RED,dep=.17,rnd=.07),
      tag=shape(tagf,2.2,1.5,.13,.08,AMB,printf=lambda d,s:dtext(d,(1.42*s,.75*s),'السعر',F(.44*s),INK+(255,))),
      mini=bub(None,1,.8,PRI,1,dep=.14,rnd=.1), miniw=bub(None,1,.8,WH,-1,dep=.14,rnd=.1), minic=bub(None,1,.8,CYA,1,dep=.14,rnd=.1), ball=sphere(.24,PRI),
      k25=text3('+25',1.15,PRI), k25b=text3('ألف مكالمة بيع',.62,INK,dep=.1,rnd=.05),
      seller=bub(['البيّاع'],2.4,1.9,PRI,-1,WH,.46), cust=bub(['الزبون'],2.4,1.9,WH,1,INK,.46), pct=morph_pair('70%','43%',.95,AMB), p57=text3('57%',.95,GRN),
      rack=slab([('نيل راكهام',PRI),'وفريقه'],2.9,1.5,WH,size=.44), k35=text3('35',1.25,PRI), k35b=text3('ألف لقاء بيع',.62,INK,dep=.1,rnd=.05),
      three=text3('3',2.1,PRI,dep=.32,rnd=.13), steps=text3('خطوات',.85,INK,dep=.14,rnd=.06),
      q=shape(qmark,2.2,2.6,.28,.14,CYA,tbf=pause), ask=text3('اسأل',1.05,PRI), hush=text3('اسكت',1.05,PRI), link=text3('اربط',1.05,PRI),
      askb=bub(['شنو أكثر شي','متعبك هسه؟'],3.5,1.9,WH,1,INK,.44), ring=shape(ring,1.5,.9,.12,.11,GRN),
      prob=bub(['مشكلته'],2.1,1.6,WH,-1,INK,.42), dotb=bub(None,2.7,1.7,WH,1), dot=sphere(.17,CYA),
      cross=shape(cross,1.8,1.8,.17,.1,RED), check=shape(check,2.0,1.8,.17,.1,GRN), arrow=shape(arrow,1.3,1.7,.15,.08,RED),
      good=bub([('إنت كلت التأخير متعبك',INK),('وهذا يوصلك اليوم',PRI)],4.1,2.0,WH,-1,size=.36,gap=1.55),
      cmp1=text3('مقارنةً',.95,PRI), cmp2=text3('بشنو؟',1.25,AMB,dep=.22,rnd=.09), pz=shape(pause,2.2,2.6,.28,.14,PRI), plane=shape(plane,2.3,1.95,.07,.05,CYA,printf=lambda d,s:d.polygon([(1.05*s,1.3*s),(2.3*s,0),(1.12*s,1.75*s)],fill=(12,120,190,255))),
      r1=slab('١ اسأل',2.9,.95,PRI,WH,.46),r2=slab('٢ اسكت',2.9,.95,CYA,INK,.46),r3=slab('٣ اربط بمشكلته',4.0,.95,AMB,INK,.44))
    for i,(n,c,tc) in enumerate([('ضمان',CYA,INK),('جودة',WH,INK),('توصيل',PRI,WH),('هدية',GRN,INK)]): O[f'f{i}']=slab(n,1.75,.72,c,tc,.40,dep=.42,r=.16)
    for i,(n,c) in enumerate([(['عدنا','ضمان'],WH),(['عدنا','توصيل'],WH),(['عدنا','جودة'],WH)]): O[f'd{i}']=slab(n,1.35,2.5,c,INK,.38,dep=.13,r=.2)
X=dict(a=0,b=14,c=28,d=42,e=49,f=56,g=68,h=82)
EV=[]   # (t,kind)
def pop(o,pos,t,t0,t1=None,s=1.,**k):
    if t<t0 or (t1 and t>t1+.33): return []
    a=spr(t,t0)*(out(t,t1) if t1 else 1); k=dict(k); k['yaw']=k.get('yaw',0)+(1-min(1,a))*55
    return [prim(O[o],pos,s*a,**k)] if a>.01 else []
def bob(t,p=0,a=.05): return a*math.sin(t*1.9+p)
rng=np.random.default_rng(5); SW=[(rng.uniform(-2.3,2.3),rng.uniform(-3.4,1.6),rng.uniform(-30,30),rng.uniform(.75,1.15)) for _ in range(17)]
SW=[(x if abs(x)>1.0 or z<-1.5 else x+math.copysign(1.1,x),z,y,s) for x,z,y,s in SW]
def world(t):
    P=[]; A=P.extend
    # ---- 1 hook
    if t<7:
        x=X['a']; k=1+kick(t,.9,.16)+.0; sway=math.sin(t*1.6)*4
        P.append(prim(O['big'],(x-.1,2.75+bob(t),0),1.0*k,yaw=-10+sway)); P.append(prim(O['ghali'],(x-.1-.44*math.sin(math.radians(-10+sway))*-1*-1,2.98+bob(t),-.43),(1+kick(t,.9,.35)),yaw=-10+sway,pitch=0,emi=.25*math.exp(-max(0,t-.9)*4) if t>.9 else 0))
        # tag swings in, is knocked over
        if t>1.75:
            a=spr(t,1.75,.8); q=eio((t-2.86)/.5); P.append(prim(O['tag'],(x+1.05+q*2.6,.95+math.sin(q*math.pi)*1.6,-1.3+q*2.5),.92*a*(1-ss(t,3.3,3.5)),yaw=14+q*200,roll=-8+kick(t,1.9,30,4,9)-q*160))
        for i,(sx,sz,sy,s0) in enumerate(SW):
            t0=3.95+i*.075; 
            if t>t0: P.append(prim(O['mini' if i%4 else 'minic'],(x+sx,.42*s0+bounce(t,t0,6),sz),s0,yaw=sy,roll=kick(t,t0+.42,14)))
    # ---- 2 data
    x=X['b']
    if 5.2<t<20:
        n=0
        for r in range(4):
            for c in range(5):
                t0=5.75+(c+r)*.12; n+=1
                A(pop('mini' if (c+r)%2 else 'miniw',(x-2.0+c*1.0,.33,-.8+r*1.15),t,t0,10.0+(c+r)*.03,.78,yaw=12*math.sin(c*2+r)))
        A(pop('k25',(x,3.55+bob(t),.6),t,7.75,9.95,1.15,yaw=-8+6*math.sin(t))); A(pop('k25b',(x,2.35+bob(t),.6),t,8.35,9.95,1,yaw=-8+6*math.sin(t)))
        m=eio((t-15.55)/.7); w=kick(t,16.0,.10)
        A(pop('seller',(x-.72-.42*m,2.75-.45*m+bob(t,1),.1),t,10.3,None,1.18-.38*m+w,yaw=-10)); A(pop('cust',(x+1.42-.35*m,1.45+1.25*m+bob(t,2),-.4),t,10.9,None,.60+.50*m-w,yaw=10))
        if t>11.85: A(pop('pct',(x-.72-.26*m,1.25-.35*m+bob(t,1),-1.0),t,11.85,None,1.0-.24*m+kick(t,15.9,.2),yaw=-10,mix=m,roll=kick(t,15.9,10)))
        A(pop('p57',(x+1.08,.95+bob(t,2),-1.0),t,18.15,None,.82,yaw=10))
    # ---- 3 features raise price
    x=X['c']
    if 18.8<t<30.6:
        A(pop('rack',(x,3.9+bob(t),.3),t,20.0,24.6,1.1,yaw=9*math.sin(t*1.1))); A(pop('k35',(x,2.3+bob(t),-.2),t,21.7,24.65,1.1,yaw=-6)); A(pop('k35b',(x,1.0+bob(t),-.3),t,22.4,24.7,1,yaw=-6))
        for i in range(4):
            t0=25.35+i*.42
            if t>t0: P.append(prim(O[f'f{i}'],(x-1.25,.37+i*.735+bounce(t,t0,6,.3),0),1,yaw=[-6,7,-4,9][i]-6,roll=kick(t,t0+.3,5)))
        g=.55
        for i in range(4): g+=.115*spr(t,25.65+i*.42,.5)
        g+=.17*spr(t,28.0,.6)
        A(pop('tag',(x+1.02-.1*(g-.55),.80*g+.02+.25*(g-.5),-.5-.5*(g-.5)),t,25.0,None,g,yaw=-10,roll=-6+kick(t,28.1,18,5,30),col=tuple(int(a+(b-a)*ss(t,27.9,28.3)) for a,b in zip(AMB,RED)) if t>27.9 else None))
    # ---- 4a ask
    x=X['d']
    if 29<t<36.8:
        A(pop('three',(x,2.9+bob(t),0),t,30.35,31.35,1.15,yaw=-14+t*4-120)); A(pop('steps',(x,.95,-.6),t,30.55,31.35,1,yaw=0))
        A(pop('q',(x+.0,4.15+bob(t),.4),t,31.7,35.1,1.0,yaw=-18+math.sin(t*2)*12)); A(pop('ask',(x,2.35,-.2),t,32.05,35.1,1.05,yaw=-5)); A(pop('askb',(x+.1,.86,-1.5),t,32.85,35.1,.76,yaw=6))
    # ---- 4b silence
    x=X['e']
    if 33.8<t<40:
        A(pop('q',(x,4.15,.4),t,35.0,None,1.0,yaw=-14*(1-eio((t-35.6)/.5)),mix=eio((t-35.62)/.4))); A(pop('hush',(x,2.35,-.1),t,35.72,None,.92,yaw=4))
        g=.62+.28*ss(t,36.8,38.3); A(pop('dotb',(x+.0,.70+.1*g,-1.3),t,36.75,None,g,yaw=-6))
        if t>37:
            for i in range(3): P.append(prim(O['dot'],(x+(i-1)*.62*g-.02,.70+.1*g+.17*g+max(0,math.sin(t*9-i*.9))*.16,-1.62),spr(t,37.0+i*.1)*g))
    # ---- 4c link price to the problem
    x=X['f']
    if 38<t<44:
        q=eo((t-39.75)/.75); b=kick(t,40.45,.10)
        A(pop('link',(x,4.35+bob(t),.2),t,39.45,None,1.05,yaw=-5))
        A(pop('tag',(x-2.6+1.45*q,2.35,0),t,38.95,None,.92+b,yaw=8,roll=-4)); A(pop('prob',(x+2.7-1.5*q,2.45,0),t,39.05,None,.95+b,yaw=-8))
        A(pop('ring',(x-.27,1.15,-1.25),t,40.35,None,.95,yaw=20,roll=0)); A(pop('ring',(x+.45,1.15,-1.25),t,40.5,None,.95,yaw=20,pitch=75))
        for i in range(3):
            if t>41.2: u=max(0,t-41.35-i*.08); P.append(prim(O[f'f{i}'],(x-1.6+i*1.6+u*(i-1)*3,.40+max(0,u*7-u*u*4),-2.2+u*3),.62*spr(t,41.0+i*.05)*(1-ss(u,.55,.9)),roll=u*(300-i*200),yaw=0))
    # ---- 5 say it like this (dominoes)
    x=X['g']
    if 41.8<t<51.4:
        for i,tw in enumerate((43.1,44.0,44.9)):
            f=eio((t-(46.02+i*.13))/.36); f=f+kick(t,46.38+i*.13,.05)
            ang=f*84; lo=spr(t,tw)
            if t>tw and t<47.3: P.append(prim(O[f'd{i}'],(x-1.52+i*1.5+math.sin(math.radians(ang))*1.0,1.25*math.cos(math.radians(ang))+.14,.2+i*.02),lo*(1-ss(t,46.9,47.2)),roll=-ang,yaw=-8*(1-f)))
        A(pop('cross',(x,3.55+bob(t),0),t,45.45,46.7,.95,yaw=-15+t*3-135))
        A(pop('good',(x,2.35+bob(t),0),t,46.55,None,.98+kick(t,48.78,.05),yaw=-5+math.sin(t*1.4)*4)); A(pop('check',(x+1.25,4.25+bob(t,1),-.4),t,48.72,None,.85,yaw=-12))
        c=ss(t,48.3,48.6)
    # ---- 6 payoff
    x=X['h']
    if t>49.6:
        back=eio((t-53.35)/.45)
        A(pop('big',(x-.1,3.0+1.75*back+bob(t),1.4*back),t,50.35,55.9,1-.32*back+kick(t,51.15,.14),yaw=-10)); A(pop('ghali',(x-.18,3.23+1.72*back+bob(t),-.43+1.52*back),t,50.95,55.9,1-.32*back,yaw=-10))
        dy=.55*ss(t,51.8,52.15)-.55*spr(t,52.3,.5); A(pop('tag',(x+.55,1.35-dy,-1.4),t,51.45,53.3,.85,yaw=10,roll=-6)); A(pop('arrow',(x-1.0,1.25-dy,-1.4),t,51.75,53.3,.8,yaw=-8)); A(pop('cross',(x-1.0,1.25,-1.8),t,52.25,53.3,.72,yaw=0))
        A(pop('cmp1',(x,2.75,-.2),t,53.85,55.35,1.15,yaw=-4)); A(pop('cmp2',(x,1.25,-.7),t,54.42,55.35,1.2,yaw=4,emi=.2*math.exp(-max(0,t-54.5)*5)))
        A(pop('pz',(x,2.6,-.3),t,55.42,56.3,1.15,yaw=0))
        for i,(k,yy) in enumerate((('r1',3.85),('r2',2.68),('r3',1.5))): A(pop(k,(x,yy+bob(t,i*.7,.035),0),t,56.62+i*.2,None,1.05,yaw=[-6,5,-4][i]))
        if t>56.35:
            u=(t-56.35)/1.9
            if u<1.25: P.append(prim(O['plane'],(x-3.6+u*7.2,1.2+3.3*eo(u)+.5*math.sin(u*6.3),-1.2),.62,yaw=0,roll=18*math.sin(u*6.3),pitch=-15))
    # ---- guide ball: one continuous path; lands exactly on the beats
    i=max([j for j,h in enumerate(HOPS) if h[0]<=t] or [0]); a=HOPS[i]; b=HOPS[min(i+1,len(HOPS)-1)]
    if b[0]>a[0] and b is not a:
        tr=min(b[0]-a[0],b[3]); u=cl((t-(b[0]-tr))/tr); p=[a[1]+(b[1]-a[1])*u,.24+b[4]*4*u*(1-u),a[2]+(b[2]-a[2])*u]
    else: p=[a[1],.24,a[2]]
    if i or t>0: P.append(prim(O['ball'],p,1,emi=.12))
    # floating accents for depth
    for j in range(-1,24):
        fx=j*4.3+1.7*math.sin(j*7.3); 
        if abs(fx-CX[0])<9 and min(abs(fx-q) for q in X.values())>1.9 and abs(fx-X['e'])>3.2: P.append(prim(O['dot'],(fx,3.2+2.2*math.sin(j*3.1)+.25*math.sin(t*.9+j),6.2+1.2*math.cos(j*5)),nosh=1,sc=1.0+.9*math.sin(j*2.2)**2,col=[AMB,PRI,CYA][j%3]))
    return P
CX=[0]
# land time, x, z, flight, height
HOPS=[(0,-1.7,-2.4,.1,0),(1.0,-1.5,-2.4,.45,.7),(2.86,1.0,-1.9,.55,1.6),(4.3,1.9,-3.2,.5,1.),(6.65,12.0,-2.2,1.0,3.),(8.3,13.0,-2.4,.4,.8),(11.85,12.4,-2.4,.5,1.),(15.9,14.0,-2.6,.5,1.6),(18.15,15.9,-2.6,.45,1.),(20.0,26.3,-2.0,.9,3.),(21.75,27.0,-2.2,.45,1.),(25.0,28.2,-2.3,.5,1.),(28.05,28.4,-2.6,.4,1.2),(30.35,40.6,-2.0,.9,3.),(32.1,40.3,-2.4,.45,1.),(35.0,47.6,-2.2,.9,2.6),(35.85,47.3,-2.4,.3,.5),(39.0,55.9,-2.6,.9,2.6),(40.45,56.1,-2.9,.4,1.2),(43.1,65.9,-1.6,.9,3.),(46.02,66.0,.0,.3,.9),(46.6,65.7,-2.2,.45,.8),(48.78,69.2,-2.2,.45,1.2),(50.6,80.2,-2.4,.8,3.),(52.28,80.9,-2.9,.4,1.2),(54.45,81.0,-2.7,.4,1.),(57.0,80.3,-2.2,.45,1.),(57.9,83.6,-2.4,.5,1.2)]
def K(t,x,y,dist,yaw=0,pit=6,z=0,roll=0):
    a,b=math.radians(yaw),math.radians(pit); tg=(x,y,z); return (t,(x+dist*math.sin(a)*math.cos(b),y+dist*math.sin(b),z-dist*math.cos(a)*math.cos(b)),tg,roll)
CAMK=[K(0,0,2.0,8.2,-6,5),K(1.7,0,1.95,8.9,2,6),K(3.7,.1,1.8,9.3,9,8),K(5.4,0,1.7,11.0,12,17),
 K(6.7,14,1.9,10.6,-14,20),K(9.6,14,2.05,9.9,6,15),K(11.0,14,1.75,9.6,-9,6),K(14.6,14,1.75,9.2,-13,6),K(16.4,14,1.75,10.1,8,7),K(18.9,14,1.7,9.8,10,7),
 K(20.2,28,2.35,9.8,-12,5),K(24.3,28,2.3,9.3,6,5),K(25.4,28,1.75,9.6,-10,9),K(27.8,28.1,1.75,9.9,7,9),K(28.9,28.15,1.7,9.6,10,8),
 K(30.4,42,2.0,9.4,-12,5),K(31.8,42,2.35,9.6,4,5),K(34.4,42,2.3,9.2,10,5),K(35.2,49,2.35,9.6,-10,5),K(36.3,49,2.35,9.4,0,5),K(38.3,49,2.3,8.9,2,5),
 K(39.3,56,2.35,9.7,-12,5),K(41.8,56,2.2,9.3,10,8),K(43.2,68,1.8,9.4,-14,8),K(45.8,68,1.9,9.4,10,8),K(47.0,68,2.2,9.5,6,6),K(49.72,68,2.3,9.7,-6,5),
 K(50.8,82,2.2,9.6,-10,5),K(53.0,82,2.2,9.4,8,5),K(54.6,82,2.35,9.3,2,5),K(56.2,82,2.35,9.0,0,5),K(57.4,82,2.2,9.7,-8,5),K(60.6,82,2.2,9.2,5,5)]
def herm(i,t):
    ts=[k[0] for k in CAMK]; P=[np.atleast_1d(np.array(k[i],float)) for k in CAMK]
    if t>=ts[-1]: return P[-1]
    j=max(q for q in range(len(ts)-1) if ts[q]<=t)
    def tan(q):
        if q in(0,len(ts)-1): return np.zeros_like(P[0])
        a,b=P[q]-P[q-1],P[q+1]-P[q]; m=(a/(ts[q]-ts[q-1])+b/(ts[q+1]-ts[q]))/2; m=np.where(a*b>0,np.sign(m)*np.minimum(np.abs(m),2.5*np.minimum(np.abs(a/(ts[q]-ts[q-1])),np.abs(b/(ts[q+1]-ts[q])))),0); return m
    h=ts[j+1]-ts[j];u=(t-ts[j])/h
    return (2*u**3-3*u*u+1)*P[j]+(u**3-2*u*u+u)*h*tan(j)+(-2*u**3+3*u*u)*P[j+1]+(u**3-u*u)*h*tan(j+1)
HIT=[.92,2.88,15.95,28.08,40.47,46.05,52.3,54.5]
def cam(t):
    p,g=herm(1,t),herm(2,t); s=np.zeros(3)
    for h in HIT:
        d=t-h
        if 0<=d<.4: s+=np.array([math.sin(d*85),math.cos(d*70),0])*.05*math.exp(-d*11)
    dn=np.array([0,-.5,0]); return Cam(p+s+dn*.6,g+s*.6+dn,float(herm(3,t)[0]))
def bg(c,t,w=W,h=H):
    a,b=max(8,w//8),max(8,h//8); yy,xx=np.mgrid[0:b,0:a].astype(np.float32); xx=xx/a*1080; yy=yy/b*1920
    im=np.ones((b,a,3),np.float32)*np.array(BGc,np.float32)/255; sh=c.pos[0]*95+c.f[0]*700
    for i,(cx,cy,r,col,al) in enumerate([(100,330,520,PRI,.36),(1000,620,480,CYA,.40),(700,1700,460,PRI,.18),(1700,300,520,AMB,.30),(1900,1300,480,PRI,.26),(2500,520,500,PRI,.34),(2700,1500,420,CYA,.24),(3200,700,500,CYA,.38),(3500,250,420,AMB,.26)]):
        per=3800; x=((cx-sh*.55+900)%per)-900; m=np.exp(-((xx-x)**2+(yy-cy-30*math.sin(t*.5+i))**2)/(2*(r*.5)**2))[...,None]*al; im=im*(1-m)+np.array(col,np.float32)/255*m
    return cv2.resize(im,(w,h),interpolation=cv2.INTER_CUBIC)
# ------------------------------------------------ captions
TXT="الزبون|كالك|غالي؟|يمكن|المشكلة|مو|بالسعر|يمكن|إنت|حچيت|هواي|شركة|اسمها|Gong|حللت|أكثر|من|25|ألف|مكالمة|بيع|أغلب|البيّاعين|يحچون|تقريباً|70%||من|الوقت|بس|بأنجح|المكالمات؟|البيّاع|حچى|43%||بس|والباقي|كله|للزبون|وباحث|اسمه|نيل|راكهام|درس|فريقه|35|ألف|لقاء|بيع|ولكى|شي|غريب|كل|ما|تعدد|مميزات|أكثر|الزبون|يفكر|بالسعر|أكثر|زين|شنو|تسوي؟|3|خطوات|الأولى|اسأل|شنو|أكثر|شي|متعبك|هسه؟|الثانية|اسكت|وخلّي|يكمّل|كلامه|للآخر|الثالثة|اربط|السعر|بمشكلته|مو|بالمميزات|يعني|لا تكول|عدنا|ضمان|وعدنا|توصيل|وعدنا|جودة|كول|إنت|كلت|التأخير|متعبك|وهذا|يوصلك|اليوم|والمرة|الجاية|من|يكلك|غالي|لا|تنزّل|السعر|اسأله|غالي|مقارنةً|بشنو؟|واسكت|دزها|لصاحبك|اللي|يبيع".split('|')
RAW=json.load(open(HERE+'/sales_words.json')); assert len(RAW)==len(TXT),(len(RAW),len(TXT))
WD=[dict(w=a,s=r['s'],e=r['e'],raw=r['w']) for a,r in zip(TXT,RAW) if a]
def groups():
    g=[];c=[];wd=0
    for i,x in enumerate(WD):
        w=F(70).getlength(x['w'],direction='ltr' if isl(x['w']) else 'rtl')+46
        if c and (len(c)>=4 or wd+w>860 or WD[c[-1]]['raw'][-1] in '.،؟' or x['s']-WD[c[-1]]['e']>.28): g.append(c);c=[];wd=0
        c.append(i);wd+=w
    return g+[c]
GR=groups()
def ptext(im,s,cx,cy,size,col,box=None,a=1.,wt='ExtraBold'):
    f=F(size,wt); b=tsize(s,f); w,h=b[2]-b[0],int(size*1.3); L2=Image.new('RGBA',(int(w)+60,h+30),(0,0,0,0)); d=ImageDraw.Draw(L2)
    if box: d.rounded_rectangle((8,4,L2.width-8,L2.height-4),22,fill=tuple(box)+(int(255*a),))
    di='ltr' if isl(s) else 'rtl'; asc=f.getmetrics()[0]
    d.text((30-b[0],L2.height/2-asc*.62),s,font=f,fill=tuple(col)+(int(255*a),),direction=di)
    im.alpha_composite(L2,(int(cx-L2.width/2),int(cy-L2.height/2)))
def overlay(fr,t):
    im=Image.fromarray(fr).convert('RGBA')
    for n,g in enumerate(GR):
        s0=WD[g[0]]['s']-.04; e0=min(WD[GR[n+1][0]]['s']-.04 if n+1<len(GR) else 58.6,WD[g[-1]]['e']+.7)
        if s0<=t<e0:
            wd=[F(70).getlength(WD[i]['w'],direction='ltr' if isl(WD[i]['w']) else 'rtl') for i in g]; tot=sum(wd)+36*(len(g)-1); x=W/2+tot/2; lay=Image.new('RGBA',(W,190),(0,0,0,0))
            dd=ImageDraw.Draw(lay); pp=min(1,eo((t-s0)/.14)); dd.rounded_rectangle((W/2-(tot/2+44)*pp,32,W/2+(tot/2+44)*pp,158),40,fill=(255,255,255,225))
            act=max([i for i in g if WD[i]['s']-.04<=t] or [g[0]])
            for i,w in zip(g,wd):
                if WD[i]['s']-.04>t: ptext(lay,WD[i]['w'],x-w/2,95,70,(178,184,212))
                else:
                    p=spr(t,WD[i]['s']-.06,.35); on=i==act; ptext(lay,WD[i]['w'],x-w/2,95+(1-min(1,p))*18,70,(255,255,255) if on else INK,PRI if on else None)
                x-=w+36
            im.alpha_composite(lay,(0,1378))
    def note(s,a,b,y=1600):
        o=ss(t,a,a+.25)*(1-ss(t,b-.25,b))
        if o>.02: ptext(im,s,W/2,y,30,(70,74,112),a=o,wt='Bold')
    note('المصدر: Gong Labs · 25,537 مكالمة B2B',10.4,19.0); note('المصدر: كتاب SPIN Selling · نيل راكهام',21.0,29.0); note('مثال توضيحي',46.6,49.7)
    return np.array(im.convert('RGB'))
def frame(t,w=W,h=H,aa=3,mb=True,ov=True):
    c=cam(t); CX[0]=c.pos[0]; n=1
    if mb:
        v=np.linalg.norm(cam(t+.016).pos-cam(max(0,t-.016)).pos); n=5 if v>.55 else 3 if v>.25 else 1
    acc=0
    for i in range(n):
        ti=t+((i+.5)/n-.5)*.018 if n>1 else t; ci=cam(max(0,ti)); acc=acc+render(world(max(0,ti)),ci,bg(ci,ti,w,h),.30,aa if n==1 else 2 if n==3 else 0)
    o=acc/n
    if 55.4<t<56.5: o=o*(1-.10*ss(t,55.4,55.6)*(1-ss(t,56.2,56.5)))
    fr=(np.clip(o,0,1)*255+np.random.default_rng(int(t*30)).uniform(-1.2,1.2,(h,w,1))).clip(0,255).astype(np.uint8)
    return overlay(fr,t) if ov and w==W else fr
if __name__=='__main__':
    build(); c=sys.argv[1]
    if c=='still':
        ims=[]
        for a in sys.argv[2:]:
            f=frame(float(a),aa=0,mb=False); f=cv2.resize(f,(360,640),interpolation=cv2.INTER_AREA); f=f.copy(); cv2.putText(f,a,(8,26),0,.8,(255,0,0),2); ims.append(f)
        n=6; ims+= [ims[0]*0]*((-len(ims))%n); cv2.imwrite('sheet.jpg',np.vstack([np.hstack(ims[i:i+n]) for i in range(0,len(ims),n)])[...,::-1])
    elif c=='render':
        import subprocess
        a,b,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','14','-threads','1','-pix_fmt','yuv420p',o],stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f/FPS).tobytes())
        p.stdin.close(); p.wait()
