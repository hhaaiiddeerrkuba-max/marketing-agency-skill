"""One script per film. At the end of it:  if __name__=='__main__':main(film,sound,finish,DUR)
  python3 my_film.py still 0.4,1.9,3.3     storyboard frames in the real look -> stills/
  python3 my_film.py plates                all 3D plates (resumable, far apart first) -> plates/
  python3 my_film.py smooth                60 fps -> frames60/
  python3 my_film.py sound                 music, effects, voice -> audio.wav
  python3 my_film.py look 0.4,1.9,3.3      finished frames with captions -> check/   (works before all plates exist)
  python3 my_film.py export film.mp4       final file, then the checks
  python3 my_film.py all film.mp4          everything above that is still missing"""
import sys,os,subprocess,glob
E=os.path.dirname(os.path.abspath(__file__))
def _py(*a):return subprocess.run([sys.executable,*a]).returncode
def _near(plates,n,fps,rfps,out='near60'):
  """stand-in for frames60 while plates are still rendering: every frame points to the nearest finished plate"""
  k=sorted(int(os.path.basename(p)[:-4]) for p in glob.glob(plates+'/*.png'));os.makedirs(out,exist_ok=True)
  for i in range(n):
    q=min(k,key=lambda v:abs(v-i*rfps/fps));p=f'{out}/{i:05d}.png'
    if os.path.islink(p):os.unlink(p)
    os.symlink(os.path.abspath(f'{plates}/{q:05d}.png'),p)
  return out
def main(film,sound,finish,dur,plates='plates',frames='frames60',fps=60):
  import kit as K
  a=sys.argv[1:] or ['all','film.mp4'];c=a[0];N=lambda:open(plates+'/need.txt').read().split() if os.path.exists(plates+'/need.txt') else ['x'];left=lambda:[f for f in N() if not os.path.exists(f'{plates}/{int(f):05d}.png')] if N()!=['x'] else ['x'];done=lambda:not left()
  if c in('still','plates','count'):film().run(['x']+a);return
  if c=='smooth':return _py(E+'/smooth.py',plates,frames,'--from',str(K.RFPS),'--to',str(fps))
  if c=='sound':sound();return
  if c=='look':
    P=finish(frames if len(glob.glob(frames+'/*.png'))>=dur*fps-1 else _near(plates,int(dur*fps),fps,K.RFPS));P.still([float(x) for x in a[1].split(',')]);print('check/');return
  if c=='all' and not done():_py(os.path.abspath(sys.argv[0]),'plates')
  if not done():print(f'{len(left())} plates are still missing: run `plates` again, it goes on where it stopped');sys.exit(1)
  if _py(E+'/qc.py','plates',plates):print('delete the odd plates and run `plates` again before going on')
  if len(glob.glob(frames+'/*.png'))<dur*fps-1:_py(E+'/smooth.py',plates,frames,'--from',str(K.RFPS),'--to',str(fps))
  if not os.path.exists('audio.wav'):sound()
  out=a[1] if len(a)>1 else 'film.mp4';finish(frames).export(out,'audio.wav');sys.exit(_py(E+'/qc.py','film',out,'--dur',str(dur)))
