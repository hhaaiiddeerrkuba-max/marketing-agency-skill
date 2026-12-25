# One film from a plan. Nothing is drawn before the check says PASS.
#   python3 film.py plan.json check              only the check
#   python3 film.py plan.json test.mp4 --low     small moving test: a third of the size, 30 frames a second
#   python3 film.py plan.json film.mp4           full size, 60 frames a second. Stopped halfway? The same command goes on where it was
# plan.json: {"size":"1080x1920","audio":"voice.wav","shots":[{"move":"ME-RUN"},
#             {"move":"ME-TALK2","from":0.1,"to":2.6,"set":{"bg":"#19B8F0","lo":[[0,{"smile":0.3}],[0.2,{"ah":0.8}]]}}]}
# "from" and "to" are seconds inside the move. "set" replaces single fields for this shot only: lo (mouth), up (eyes and brows), cam, obj, bg, light,
# eye, eyeW, look, blink, nod, lines, fR, fL. What each field holds: references/moves.md
import sys,os,json,copy,time,subprocess,numpy as np
import moves
def load(p):
    P=json.load(open(p,encoding='utf-8'));P['W'],P['H']=map(int,P.get('size','1080x1920').split('x'));ids=[s['move'] for s in P['shots']];miss=[i for i in ids if i not in moves.MOVES]
    if miss: sys.exit('no such move: '+', '.join(miss)+'. There are: '+' '.join(moves.MOVES))
    B={q['name']:q for q in moves.build(list(dict.fromkeys(ids)))};S=[]
    for i,s in enumerate(P['shots']):
        q=copy.deepcopy(B[s['move']]);q['name']=f"{i+1}-{s['move']}";q['c'].update(copy.deepcopy(s.get('set',{})));q['a']=int(round(s.get('from',0)*60));q['b']=min(q['n'],int(round(s.get('to',q['n']/60)*60)));S.append(q)
        if q['b']-q['a']<6: sys.exit(f"shot {i+1} ({s['move']}) is shorter than a tenth of a second: the move is {q['n']/60:.2f} s long")
    return P,S
def check(P,S):
    import check_motion as K
    k=540/min(P['W'],P['H']);w,h=round(P['W']*k),round(P['H']*k);p=moves.Player(w,h,S,64);bad=0
    for s,(nm,at,n) in zip(S,p.info):
        e=[x for x in K.check(s,p.probe(range(at,at+n)),w,h)[0] if not x['warn'] and any(b>s['a'] and a<s['b'] for a,b in x['frames'])];bad+=bool(e);print('FAIL' if e else 'PASS',nm,'; '.join(f"{x['rule']} {x['text']} {[f'{a/60:.2f}-{b/60:.2f}s' for a,b in x['frames'][:3]]}" for x in e))
    p.close();return bad
def work(plan,out,i,n,low):
    P,S=load(plan);k=1/3 if low else 1;W,H=round(P['W']*k/2)*2,round(P['H']*k/2)*2;st=2 if low else 1;F=[];p=moves.Player(W,H,S,256 if low else 768)
    for s,(nm,at,_) in zip(S,p.info): F+=[at+f for f in range(s['a'],s['b'])]
    F=F[::st]
    for j,f in enumerate(F):
        q=f'{out}/{j:06d}.jpg'
        if (j//24)%n==i and not os.path.exists(q): b=p.frame(f);open(q+'.t','wb').write(b);os.replace(q+'.t',q)
    p.close()
if __name__=='__main__':
    a=sys.argv
    if a[1]=='--worker': work(a[2],a[3],int(a[4]),int(a[5]),a[6]=='1');sys.exit()
    plan,out=a[1],a[2];low='--low' in a;P,S=load(plan)
    if check(P,S): sys.exit('NOT RENDERED: fix or replace the shots that say FAIL')
    if out=='check': sys.exit()
    fps=30 if low else 60;N=(sum(s['b']-s['a'] for s in S)+(1 if low else 0))//(2 if low else 1);d=os.path.splitext(os.path.abspath(out))[0]+('_low' if low else '')+'_frames';os.makedirs(d,exist_ok=True);n=max(1,min(4,os.cpu_count() or 1));t0=time.time();h0=len([x for x in os.listdir(d) if x.endswith('.jpg')]);print(N,'frames,',round(N/fps,2),'s of film,',h0,'already there',flush=True)
    W=[subprocess.Popen([sys.executable,os.path.abspath(__file__),'--worker',plan,d,str(i),str(n),'1' if low else '0']) for i in range(n)];told=0
    while any(w.poll() is None for w in W):
        time.sleep(5);h=len([x for x in os.listdir(d) if x.endswith('.jpg')])
        if h-h0>12 and time.time()-told>60: told=time.time();print(f'{h}/{N}  about {(N-h)*(time.time()-t0)/(h-h0)/60:.0f} min left',flush=True)
    h=len([x for x in os.listdir(d) if x.endswith('.jpg')])
    if h<N: sys.exit(f'{N-h} frames are missing: run the same command again')
    au=P.get('audio');au=au and os.path.join(os.path.dirname(os.path.abspath(plan)),au);c=['ffmpeg','-y','-loglevel','error','-framerate',str(fps),'-i',d+'/%06d.jpg']+(['-i',au] if au else [])+['-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','20' if low else '17','-preset','veryfast' if low else 'medium','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart']+(['-af','apad','-c:a','aac','-b:a','192k','-shortest'] if au else ['-an'])+[out];subprocess.run(c,check=True);print('done',out,f'{os.path.getsize(out)/1e6:.1f} MB',f'{time.time()-t0:.0f} s')
