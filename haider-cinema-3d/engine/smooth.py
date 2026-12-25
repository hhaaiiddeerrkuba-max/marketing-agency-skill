"""60 fps from fewer plates (any spacing).  python3 smooth.py plates frames60 [--from 60] [--to 60] [--cuts 104,292]
RIFE 4.25 lite (hzwer, MIT licence) draws the in-between frames; without the model it falls back to optical flow. Never bridges a cut."""
import os,sys,glob,hashlib,subprocess,time,argparse
import numpy as np,cv2
URL='https://huggingface.co/t9749/rife-4.25-lite-onnx/resolve/main/rife_v425lite.onnx';SHA='702802d0862ab78f2d72133c6bc3768e7e89b81756f7cd51d1055a2fe3d06577'
def weights():
  p=os.path.join(os.environ.get('GEL_CACHE','cache'),'rife425lite.onnx')
  if not os.path.exists(p):os.makedirs(os.path.dirname(p),exist_ok=True);subprocess.run(['curl','-sfL','-o',p,URL])
  ok=os.path.exists(p) and hashlib.sha256(open(p,'rb').read()).hexdigest()==SHA
  return p if ok else None
class Mid:
  def __init__(s):
    s.n=None
    try:
      import onnxruntime as o;p=weights()
      if p:q=o.SessionOptions();q.intra_op_num_threads=os.cpu_count();q.log_severity_level=3;s.n=o.InferenceSession(p,q,providers=['CPUExecutionProvider'])
    except Exception as e:print('RIFE not available, optical flow instead:',e)
  def __call__(s,A,B,t):
    if s.n is None:return s.flow(A,B,t)
    h,w=A.shape[:2];H,W=(h+63)//64*64,(w+63)//64*64;f=lambda x:np.pad(x,((0,H-h),(0,W-w),(0,0)),'edge')[...,::-1].astype(np.float32).transpose(2,0,1)[None]/255
    y=s.n.run(None,{'img0':f(A),'img1':f(B),'timestep':np.full((1,1,1,1),t,np.float32)})[0][0].transpose(1,2,0)[:h,:w,::-1];return np.clip(y*255+.5,0,255).astype(np.uint8)
  def flow(s,A,B,p):
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);a,b=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (A,B)];u,v=d.calc(a,b,None),d.calc(b,a,None);h,w=a.shape;gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    return cv2.addWeighted(cv2.remap(A,gx-p*u[...,0],gy-p*u[...,1],1,borderMode=1),1-p,cv2.remap(B,gx-(1-p)*v[...,0],gy-(1-p)*v[...,1],1,borderMode=1),p,0)
if __name__=='__main__':
  a=argparse.ArgumentParser();a.add_argument('src');a.add_argument('dst');a.add_argument('--from',dest='fr',type=float,default=60);a.add_argument('--to',type=float,default=60);a.add_argument('--cuts',default='');z=a.parse_args();os.makedirs(z.dst,exist_ok=True);cuts=[int(x) for x in z.cuts.split(',') if x]
  F={int(os.path.basename(p)[:-4]):p for p in glob.glob(z.src+'/*.png') if os.path.basename(p)[:-4].isdigit()};K=sorted(F);n=int(round((K[-1]+1)*z.to/z.fr));mid=Mid();t0=time.time();made=0;buf={}
  def rd(i):
    if i not in buf:
      if len(buf)>3:buf.pop(min(buf))
      buf[i]=cv2.imread(F[i])
    return buf[i]
  for i in range(n):
    p=f'{z.dst}/{i:05d}.png';x=i*z.fr/z.to
    if os.path.exists(p):continue
    lo=max([k for k in K if k<=x+1e-6] or [K[0]]);hi=min([k for k in K if k>=x-1e-6] or [K[-1]])
    if lo==hi or any(lo<c<=hi for c in cuts):im=rd(lo if not cuts or x-lo<=hi-x or lo==hi else hi)
    else:im=mid(rd(lo),rd(hi),(x-lo)/(hi-lo));made+=1
    cv2.imwrite(p,im,[cv2.IMWRITE_PNG_COMPRESSION,1])
  print(f'{n} frames, {made} drawn in between, {time.time()-t0:.0f}s, model:','RIFE' if mid.n else 'optical flow')
