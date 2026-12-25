# identity/ is the source of the identity page. This packs it into ONE file that works anywhere, also offline:
#   haider-marketing-agency/assets/identity-system.html
# Moving pictures are made smaller, films become moving pictures, and the pictures come last in the file, so the page answers before they arrive.
#   python3 tools/build_page.py        needs: pip install pillow, and ffmpeg
import os,re,io,sys,json,base64,subprocess,tempfile
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';I=R+'identity/';OUT=sys.argv[1] if len(sys.argv)>1 else R+'haider-marketing-agency/assets/identity-system.html'
rd=lambda p:open(I+p,encoding='utf-8').read();safe=lambda s:re.sub(r'</(script)',r'<\\/\1',s,flags=re.I)
def moving(p,w,fps,q):   # a smaller copy of a moving picture
    im=Image.open(p);n=getattr(im,'n_frames',1)
    if n==1: return open(p,'rb').read()
    F=[];t=0
    for k in range(n): im.seek(k);F.append((t,im.convert('RGB')));t+=im.info.get('duration',50) or 50
    P=[];st=1000/fps;i=0
    for j in range(max(1,round(t/st))):
        while i+1<n and F[i+1][0]<=j*st+1: i+=1
        P.append(F[i][1].resize((w,round(F[i][1].height*w/F[i][1].width)),Image.LANCZOS))
    b=io.BytesIO();P[0].save(b,'WEBP',save_all=True,append_images=P[1:],duration=round(st),loop=0,quality=q,method=5);return b.getvalue()
def film(p,w,fps,q):     # a film as a moving picture: it plays inside one single file on every phone
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-vf',f'fps={fps},scale={w}:-2:flags=lanczos',d+'/%04d.png'],check=True);P=[Image.open(d+'/'+f).convert('RGB') for f in sorted(os.listdir(d))]
        b=io.BytesIO();P[0].save(b,'WEBP',save_all=True,append_images=P[1:],duration=round(1000/fps),loop=0,quality=q,method=5);return b.getvalue()
SET=dict(ME=(240,10,46),C3=(200,10,42),U=(172,8,40),films={'pp/FV-ME.webp':(300,12,44),'pp/FV-LETTERS.webp':(240,10,36)})   # width, frames a second, quality
def pictures():
    o={}
    for k in('pp','pt'):
        for f in sorted(os.listdir(I+k)):
            p=f'{k}/{f}'
            if f.endswith('.mp4'): continue
            if os.path.exists(I+p[:-5]+'.mp4'): o[p]=film(I+p[:-5]+'.mp4',*SET['films'].get(p,(228,10,36)))
            else: o[p]=moving(I+p,*SET.get(f.split('-')[0],(196,10,42)))
    return o
h=rd('index.html');P=pictures()
first=[x for x in re.findall(r'im:"(pp/[^"]+)"',h)]+[f'pp/{x}.webp' for x in('LY-CENTER','CR-PANO','LY-HERO','LY-GRID')]+[f'pt/P{i:02d}.png' for i in range(1,27)]
order=[*dict.fromkeys(x for x in first if x in P)];order+=sorted((x for x in P if x not in order),key=lambda x:(x.split('/')[1].split('-')[0] in('ME','C3','U'),not x.startswith('pp/ME'),x))
one=lambda a,b,s:(lambda n:s.replace(a,b) if n==1 else sys.exit(f'{n} times in the page: {a}'))(s.count(a))
h=one('<link rel="stylesheet" href="fonts.css">','<style>'+rd('fonts.css')+'</style>',h)
for f in('data.js','demos.js','engine/letters3d.js'): h=one(f'<script src="{f}"></script>',('<script>window.PPD={}</script>\n' if f=='data.js' else '')+'<script>\n'+safe(rd(f))+'\n</script>',h)
mime=lambda p:'image/png' if p.endswith('png') else 'image/webp';parts=[];cur=[];size=0
for p in order:
    s=json.dumps(p)+':"data:'+mime(p)+';base64,'+base64.b64encode(P[p]).decode()+'"';cur.append(s);size+=len(s)
    if size>400000: parts.append(cur);cur=[];size=0
if cur: parts.append(cur)
tail='<script type="text/plain" id="glassdoc">'+safe(rd('glass.html'))+'</script>\n'+'\n'.join('<script>Object.assign(PPD,{'+',\n'.join(c)+'});PPA()</script>' for c in parts)+'\n</body>'
i=h.rindex('</body>');h=h[:i]+tail+h[i+7:]
open(OUT,'w',encoding='utf-8').write(h);G={}
for p in P: k=p.split('/')[1].split('-')[0].split('.')[0];G[k]=G.get(k,0)+len(P[p])
print(OUT,round(len(h.encode())/1e6,2),'MB',len(P),'pictures in',len(parts),'parts',{k:v//1024 for k,v in sorted(G.items(),key=lambda q:-q[1])[:6]})
