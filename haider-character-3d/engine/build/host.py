# Builds the ready host: a robot in a hooded jacket. The body comes from a finished character, the head is made here in code.
#   python3 build/host.py <folder of a finished character with body.npz + sdf.npz>
# Run once; the result lies in characters/host. Colours are painted afterwards by palette.py.
import sys,os,numpy as np
from skimage.measure import marching_cubes
from scipy import ndimage as nd
from scipy.spatial import cKDTree
import fast_simplification as fs
SRC=sys.argv[1].rstrip('/')+'/';OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/characters/host/'
smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1));ip=lambda y,p:np.interp(y,[q[0] for q in p],[q[1] for q in p]);ln=lambda *a:np.sqrt(sum(q*q for q in a))
# ---- head, in the same units as every sheet: y down from the top of the head (0), x to his left, z forward
HW=[(2,15),(6,21.5),(13,25.6),(28,27),(50,26.6),(60,24.6),(66,20.6),(70.5,14)];ZB=[(2,-10),(6,-17),(13,-22.5),(28,-25),(48,-23),(60,-17),(66,-12),(70.5,-6)];ZF=[(2,12),(6,19),(13,24),(28,26.5),(50,26),(60,23.6),(66,20),(70.5,14)]
def head(x,y,z):
    q=np.clip(y,2,70.5);w,a,b=ip(q,HW),ip(q,ZB),ip(q,ZF);h=(b-a)/2;zc=(a+b)/2;r=(np.abs(x/w)**3+np.abs((z-zc)/h)**3)**(1/3);d=(r-1)*np.minimum(w,h);o=np.maximum(2-y,y-70.5);c=3.5;H=np.where(o>-c,np.sqrt(np.maximum(d+c,0)**2+np.maximum(o+c,0)**2)-c,d)
    bx=[np.abs(x)-19.6+8,np.abs(y-37)-19.4+8,np.abs(z-14)-14.6+8];v=ln(*[np.maximum(q,0) for q in bx])+np.minimum(np.maximum(np.maximum(bx[0],bx[1]),bx[2]),0)-8;H=smin(H,v,1.2)              # the screen stands out a little
    for s in(-1,1):
        rr=ln(y-37,z)-9.4;t=np.abs(x-s*27.4)-3.6;e=ln(np.maximum(rr+1.6,0),np.maximum(t+1.6,0))+np.minimum(np.maximum(rr+1.6,t+1.6),0)-1.6;H=smin(H,e,.8)                                                     # ears
    t=np.clip((4-y)/11,0,1);H=smin(H,ln(x,z+1,(y-(4-11*t)))-1.5,1.);return np.minimum(H,ln(x,y+9.4,z+1)-4.2)                                                                                        # antenna
g=.8;X=np.arange(-36,36+g,g);Y=np.arange(-18,76,g);Z=np.arange(-32,36,g);yy,xx,zz=np.meshgrid(Y,X,Z,indexing='ij');D=nd.gaussian_filter(head(xx,yy,zz).astype(np.float32),.7)
v,f,_,_=marching_cubes(D,0,spacing=(g,g,g));gr=np.gradient(D);ix=(v/g).T;n=np.stack([nd.map_coordinates(gr[k],ix,order=1) for k in(1,0,2)],1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;v=v[:,[1,0,2]]+np.array([X[0],Y[0],Z[0]])
if (np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])*n[f[:,0]]).sum(1).mean()<0: f=f[:,::-1]
def slim(v,n,j,w,p,f,keep):   # fewer triangles, same shape; everything else is taken from the nearest old point
    if keep==1: return v,n,j,w,p,f             # joints need every point: a coarser body folds worse, and check_motion.py says so
    a,b=fs.simplify(v.astype(np.float32),f.astype(np.int32),target_reduction=1-keep);i=cKDTree(v).query(a)[1];return a,n[i],j[i],w[i],p[i],b
z=np.load(SRC+'body.npz');V=z['v']/64;N=z['n']/127;Jn=z['j'];W=z['w'];P=z['p'];F=np.cumsum(z['f']).reshape(-1,3);parts=[]
lab=np.unique(P);lab=[q for q in lab if q!=10]                                    # 10 is the old head: left out
for q in lab:
    m=P==q;mp=np.cumsum(m)-1;ff=F[m[F].all(1)];parts.append(slim(V[m],N[m],Jn[m],W[m],P[m],mp[ff],1.))
k=len(v);parts.append(slim(v,n,np.tile(np.array([[3,0,0,0]],'u1'),(k,1)),np.tile(np.array([[255,0,0,0]],'u1'),(k,1)),np.full(k,10,'u1'),f,.95))
of=np.cumsum([0]+[len(q[0]) for q in parts]);V,N,Jn,W,P=[np.concatenate([q[i] for q in parts]) for i in range(5)];F=np.concatenate([q[5]+o for q,o in zip(parts,of)]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
os.makedirs(OUT,exist_ok=True);np.savez_compressed(OUT+'body.npz',v=np.round(V*64).astype('<i2'),n=np.round(N*127).astype('i1'),j=Jn.astype('u1'),w=W.astype('u1'),p=P.astype('u1'),f=np.diff(F.reshape(-1).astype('<i4'),prepend=0).astype('<i4'))
s=np.load(SRC+'sdf.npz');o,h=s['o'],float(s['h']);sh=s['H'].shape;a=[o[1]+h*np.arange(sh[0]),o[0]+h*np.arange(sh[1]),o[2]+h*np.arange(sh[2])];yy,xx,zz=np.meshgrid(*a,indexing='ij');np.savez_compressed(OUT+'sdf.npz',o=o,h=h,T=s['T'],LR=s['LR'],LL=s['LL'],H=np.clip(head(xx,yy,zz),-30,30).astype('<f2'))
print('points',len(V),'triangles',len(F),{q:os.path.getsize(OUT+q) for q in('body.npz','sdf.npz')})
