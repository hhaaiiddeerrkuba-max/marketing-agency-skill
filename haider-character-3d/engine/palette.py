# Dresses the ready host and the stage in the user's own colours.
#   python3 palette.py card.txt                         reads the COLORS block of an identity card
#   python3 palette.py primary=#6A3DFF accent=#FFB020   or single colours; what is not given keeps its default
import sys,os,re,json,cv2,numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__))+'/';H=ROOT+'characters/host/'
BASE=dict(ink='#0F1230',primary='#6A3DFF',secondary='#19B8F0',accent='#FFB020',highlight='#2BC495',surface='#FFFFFF',stop='#E0393E')
rgb=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],float);hx=lambda c:'#%02X%02X%02X'%tuple(int(round(min(255,max(0,q)))) for q in c);mix=lambda a,b,t:np.array(a)*(1-t)+np.array(b)*t
def read(args):
    p=dict(BASE)
    for a in args:
        if '=' in a and not os.path.exists(a): k,v=a.split('=',1);p[k.strip()]=v.strip()
        else:
            for k,v in re.findall(r'^\s*(ink|primary|secondary|accent|highlight|surface):\s*(#[0-9A-Fa-f]{6})',open(a,encoding='utf-8').read(),re.M): p[k]=v.upper()
    if lum(rgb(p['ink']))>.35: p['ink']=hx(rgb(p['ink'])*.3)          # the dark set stays dark
    if lum(rgb(p['surface']))<.6: p['surface']='#FFFFFF'
    return p
lum=lambda c:float((np.array(c)*[.299,.587,.114]).sum()/255);far=lambda a,b:float(np.linalg.norm(a-b))
def stage(p,wear=None,own=False):   # the colours behind and beside the character: a wall in the colour of the jacket would swallow it, and so would a thing in the colour of the wall
    q=dict(p)
    if own and (not wear or far(rgb(p['primary']),rgb(wear))>=105): q['secondary']=p['primary']   # the host wears the main colour, an own character does not: so it becomes the wall
    if (lambda c,d:c[0]-c[2]<d[0]-d[2])(rgb(q['accent']),rgb(q['highlight'])): q['accent'],q['highlight']=q['highlight'],q['accent']   # the warmer one is the warm wall
    def away(c,o,need,dark=False):   # one step lighter or darker at a time, in the direction it already leans to
        t=[12,14,34] if (dark and lum(o)>.2) or lum(c)<lum(o) or lum(c)>.9 else [255,255,255]
        return next((mix(c,t,k) for k in np.arange(0,.75,.05) if far(mix(c,t,k),o)>=need),mix(c,t,.7))
    if wear:
        for k in('secondary','accent','highlight','stop'): q[k]=hx(away(rgb(q[k]),rgb(wear),105,k=='stop'))
    for k in('accent','highlight'): q[k]=hx(away(rgb(q[k]),rgb(q['secondary']),62))
    return q
def light(p):   # the face is made of light: the first bright and strong colour of the card, else the second one made brighter
    for k in('secondary','accent','highlight'):
        c=rgb(p[k])
        if lum(c)>=.42 and c.max()-c.min()>=.35*c.max(): return c
    c=rgb(p['secondary'])
    while lum(c)<.56: c=mix(c,[255,255,255],.08)
    return c
def paint(p):
    C={k:rgb(v) for k,v in p.items()};pants=mix(C['ink'],[255,255,255],.17);shell=mix([246,248,255],C['primary'],.05)
    def tone(c,t): return c*np.minimum(t,1.3)[...,None]+(255-c)*np.clip((t-1.3)*.35,0,.5)[...,None]
    for k in('front','back','left','right'):
        t=cv2.imread(H+f'shade_{k}.jpg',0).astype(np.float32)/100;m=cv2.imread(H+f'cloth_{k}.png',0)//40;o=np.zeros(t.shape+(3,));s=0.
        for i,(c,q) in {1:(C['primary'],t**.9),2:(C['surface'],t),3:(pants,t),4:(np.array([250.,250,252]),t),5:(C['accent'],np.clip(t*1.6,0,1.15)),6:(mix(C['ink'],[90,95,120],.35),np.full_like(t,.8))}.items():
            w=cv2.GaussianBlur((m==i).astype(np.float32),(0,0),1.);o+=tone(c,q)*w[...,None];s=s+w
        cv2.imwrite(H+f'b_{k}.jpg',np.clip(o/np.maximum(s,1e-3)[...,None],0,255)[...,::-1].astype(np.uint8),[1,93])
        if k!='front':   # the shell of the head from behind and from the sides, with the ears
            a=np.empty(t.shape+(3,));a[:]=shell;h,w=t.shape;yy,xx=np.indices(t.shape);cx={'back':w/2,'left':62*4,'right':61*4}[k];dy=yy/4-16-37;dx=(xx-cx)/4;r=np.hypot(dx,dy)
            if k!='back':
                for R,c in((10.4,C['accent']),(6.6,C['ink']),(2.6,C['secondary'])): z=np.clip((R-r)*4+.5,0,1)[...,None];a=a*(1-z)+c*z
            top=np.clip((3.2-(yy/4-16))*3,0,1)[...,None];tip=np.clip((-4.6-(yy/4-16))*3,0,1)[...,None];a=a*(1-top)+mix(C['ink'],[120,125,150],.4)*top;a=a*(1-tip)+C['accent']*tip;cv2.imwrite(H+f't_{k}.jpg',np.clip(a,0,255)[...,::-1].astype(np.uint8),[1,93])
    S=1024;yy,xx=np.indices((S,S));X=xx/8-64;Y=yy/8-16;a=np.empty((S,S,3));a[:]=shell                                                    # the front of the head: shell, dark screen, ears, antenna
    box=lambda hw,hh,r,cy:np.hypot(np.maximum(np.abs(X)-hw+r,0),np.maximum(np.abs(Y-cy)-hh+r,0))+np.minimum(np.maximum(np.abs(X)-hw+r,np.abs(Y-cy)-hh+r),0)-r;cov=lambda d:np.clip(.5-d*8,0,1)[...,None]
    z=cov(box(19.4,19.2,8.2,37));a=a*(1-z)+mix(C['ink'],[150,158,190],.45)*z;scr=mix(C['ink'],[8,10,26],.62);z=cov(box(18.2,18.0,7.2,37));g=np.clip((37-Y)/18,-1,1)[...,None];a=a*(1-z)+(scr+np.array([10,13,24])*(g*.5+.5))*z
    ear=np.clip((np.abs(X)-26.9)*6,0,1)[...,None]*np.clip((11-np.abs(Y-37))*6,0,1)[...,None];a=a*(1-ear)+C['accent']*ear;top=np.clip((3.2-Y)*3,0,1)[...,None];a=a*(1-top)+mix(C['ink'],[120,125,150],.4)*top;tip=np.clip((-4.6-Y)*3,0,1)[...,None];a=a*(1-tip)+C['accent']*tip
    cv2.imwrite(H+'head0.jpg',np.clip(a,0,255)[...,::-1].astype(np.uint8),[1,94]);lin=lambda c:[round(float((q/255)**2.2),4) for q in c]
    json.dump(dict(name='host',led=dict(color=hx(light(p))),skin=lin(shell*.96),nail=lin(shell*.96),palette=stage(p,p['primary'])),open(H+'character.json','w'),indent=1)
if __name__=='__main__': p=read(sys.argv[1:]);paint(p);print('painted:',p)
