"""Checks before anything is sent.
  python3 qc.py plates plates              # missing plates and single odd frames (a reflection that drops out for one frame)
  python3 qc.py film film.mp4 [--dur 8.6]  # format, frame rate, real motion between frames, black or frozen parts, loudness; writes qc_sheet.jpg
  python3 qc.py soft plates frames60       # drawn in-between frames that are softer than their neighbours: these seconds go into FAST and are rendered for real
  python3 qc.py speech film.mp4            # what a listener hears, word by word with times (faster-whisper)"""
import sys,os,glob,json,subprocess,re
import numpy as np,cv2
sh=lambda c:subprocess.run(c,capture_output=True,text=True)
def line(ok,name,val):print(('OK   ' if ok else 'FIX  ')+f'{name:<26}{val}');return ok
def odd(vals,k=6.):
  """indexes whose value differs from both neighbours while the neighbours agree"""
  v=np.asarray(vals,float);o=[]
  for i in range(1,len(v)-1):
    a=abs(v[i]-v[i-1]);b=abs(v[i]-v[i+1]);c=abs(v[i-1]-v[i+1])
    if min(a,b)>k and c<min(a,b)*.5:o.append(i)
  return o
def plates(d,n=None):
  F=sorted(p for p in glob.glob(d+'/*.png') if os.path.basename(p)[:-4].isdigit());I=[int(os.path.basename(p)[:-4]) for p in F];N=[int(x) for x in open(d+'/need.txt').read().split()] if os.path.exists(d+'/need.txt') else list(range(n or I[-1]+1));n=len(N);miss=sorted(set(N)-set(I));line(not miss,'plates',f'{len(I)} of {n}'+(f', missing {miss[:12]}' if miss else ''))
  S=[cv2.resize(cv2.imread(p),(18,32),interpolation=cv2.INTER_AREA).astype(float) for p in F];M=np.array(S);bad=set()
  for i in range(1,len(M)-1):
    if I[i+1]-I[i-1]>4:continue
    a=np.abs(M[i]-M[i-1]).mean(2);b=np.abs(M[i]-M[i+1]).mean(2);c=np.abs(M[i-1]-M[i+1]).mean(2);q=(np.minimum(a,b)>16)&(c<np.minimum(a,b)*.5)
    if q.mean()>.05:bad.add(I[i])
  line(not bad,'single odd frames',f'{sorted(bad)} look at them next to their neighbours' if bad else 'none');return not miss and not bad
def soft(d,fr,least=5):
  """the fastest moments (camera through an opening, splash, a leap) are where drawn frames smear; it also marks places that are only very fast, which costs render time and nothing else. Prints ranges for FAST and removes the soft frames, so that `plates` and then smooth.py make them new"""
  N=sorted(int(os.path.basename(p)[:-4]) for p in glob.glob(d+'/*.png') if os.path.basename(p)[:-4].isdigit());C={}
  def sh(i):
    if i not in C:
      if len(C)>8:C.pop(min(C))
      g=cv2.cvtColor(cv2.resize(cv2.imread(f'{fr}/{i:05d}.png'),(482,857),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY).astype(np.float32);C[i]=cv2.resize(np.abs(cv2.Laplacian(g,cv2.CV_32F)),(20,36),interpolation=cv2.INTER_AREA)
    return C[i]
  bad=[]
  for p,q in zip(N,N[1:]):
    if q-p<2 or not os.path.exists(f'{fr}/{q:05d}.png'):continue
    base=np.minimum(sh(p),sh(q));m=sh((p+q)//2)
    if ((base>3.5)&(m<base*.55)).sum()>=least:bad.append((p,q))
  G=[]
  for p,q in bad:
    if G and p-G[-1][1]<=6:G[-1][1]=q
    else:G.append([p,q])
  n=sum(q-p-1 for p,q in bad);line(not bad,'soft drawn frames',f'{n} frames. Add to FAST: '+', '.join(f'({p/60:.2f},{q/60:.2f})' for p,q in G) if bad else 'none')
  for p,q in G:
    for i in range(p+1,q):
      if i not in N and os.path.exists(f'{fr}/{i:05d}.png'):os.remove(f'{fr}/{i:05d}.png')
  if bad:print('their files were removed: add the ranges, then run `plates` and smooth.py again')
  return not bad
def film(p,dur=None,sheet='qc_sheet.jpg'):
  j=json.loads(sh(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p]).stdout);v=next(s for s in j['streams'] if s['codec_type']=='video');a=next((s for s in j['streams'] if s['codec_type']=='audio'),None);D=float(j['format']['duration']);n,m=map(int,v['avg_frame_rate'].split('/'));fps=n/m;ok=[]
  ok.append(line(v['width']*16==v['height']*9 and v['width']>=1080,'picture',f"{v['width']}x{v['height']} {v['codec_name']} {v.get('profile','')} {v['pix_fmt']}"));ok.append(line(fps>=59.9,'frames per second',f'{fps:.2f}'));ok.append(line(dur is None or abs(D-dur)<.12,'length',f'{D:.2f} s'));mb=os.path.getsize(p)/1e6;ok.append(line(mb<95,'size',f'{mb:.1f} MB'))
  c=cv2.VideoCapture(p);S=[];K=[];i=0;want={int(q) for q in np.linspace(0,max(0,int(D*fps)-2),24)}
  while True:
    r,f=c.read()
    if not r:break
    S.append(cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(54,96),interpolation=cv2.INTER_AREA).astype(np.float32))
    if i in want:K.append((i/fps,cv2.resize(f,(270,480),interpolation=cv2.INTER_AREA)))
    i+=1
  S=np.array(S);d=np.abs(np.diff(S,axis=0)).mean((1,2));L=S.mean((1,2));ok.append(line(L.min()>6,'darkest frame',f'{L.min():.0f} of 255 at {L.argmin()/fps:.2f} s'));still=d<.06;run=best=0;at=0
  for i,q in enumerate(still):
    run=run+1 if q else 0
    if run>best:best,at=run,i
  ok.append(line(best/fps<.35,'longest frozen part',f'{best/fps:.2f} s'+(f' ending at {at/fps:.2f} s' if best else '')));e,o=d[::2].mean(),d[1::2].mean();ok.append(line(min(e,o)/max(e,o,1e-6)>.55,'every frame is new',f'even {e:.2f} / odd {o:.2f} (equal = real 60)'));b=odd(L,5);ok.append(line(not b,'single flashes',[round(x/fps,2) for x in b] if b else 'none'))
  if a:
    t=sh(['ffmpeg','-v','info','-i',p,'-af','ebur128=peak=true','-f','null','-']).stderr;I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',t)[-1]);P=float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS',t)[-1]);ok.append(line(-16<I<-12.5,'loudness',f'{I} LUFS'));ok.append(line(P<-.9,'true peak',f'{P} dBFS'))
  else:ok.append(line(False,'sound','no audio track'))
  W=np.zeros((480*3,270*8,3),np.uint8)
  for q,(t,im) in enumerate(K[:24]):cv2.putText(im,f'{t:.2f}',(8,24),0,.7,(0,255,255),2);W[q//8*480:q//8*480+480,q%8*270:q%8*270+270]=im
  cv2.imwrite(sheet,W,[1,90]);print('sheet:',sheet);return all(ok)
def speech(p):
  from faster_whisper import WhisperModel
  x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32);m=WhisperModel(os.environ.get('WHISPER','small'),device='cpu',compute_type='int8')
  for s in m.transcribe(x,language='ar',word_timestamps=True)[0]:print(' '.join(f'{w.word.strip()}@{w.start:.2f}' for w in s.words))
if __name__=='__main__':
  a=sys.argv
  if a[1]=='plates':sys.exit(0 if plates(a[2],int(a[3]) if len(a)>3 else None) else 1)
  if a[1]=='film':sys.exit(0 if film(a[2],float(a[a.index('--dur')+1]) if '--dur' in a else None) else 1)
  if a[1]=='soft':sys.exit(0 if soft(a[2],a[3]) else 1)
  if a[1]=='speech':speech(a[2])
