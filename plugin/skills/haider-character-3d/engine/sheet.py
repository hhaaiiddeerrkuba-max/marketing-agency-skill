import os as _os
ROOT=_os.path.dirname(_os.path.abspath(__file__))+'/'
import json,sys,base64,math,numpy as np
from playwright.sync_api import sync_playwright
from chrome import chrome
u=lambda p,m:'data:image/%s;base64,'%m+base64.b64encode(open(p,'rb').read()).decode()
# which character: the environment variable CHARACTER (a name in characters/, or a full path), else characters/me if it is there, else the ready host
def chdir_():
    c=_os.environ.get('CHARACTER') or ('me' if _os.path.isdir(ROOT+'characters/me') else 'host');p=c if _os.path.isabs(c) else ROOT+'characters/'+c;return p.rstrip('/')+'/'
CH=chdir_();R=ROOT
def data():
    c=json.load(open(CH+'character.json')) if _os.path.exists(CH+'character.json') else {};o=dict(body=json.load(open(CH+'body.json')),hands=json.load(open(ROOT+'hands.json')),cb=128,tex={k:u(CH+f+'.jpg','jpeg') for k,f in dict(tf='b_front',tb='b_back',tl='b_left',tr='b_right',hb='t_back',hl='t_left',hr='t_right',h0='head0').items()})
    if c.get('led'): o.update(led=1,face=dict(led=c['led']))
    else: o['face']={**json.load(open(CH+'face.json')),'img':{k:u(CH+f'face_{k}.jpg','jpeg') for k in('neutral','ah','ee','oh','smile','shut','wow')}}
    if _os.path.exists(CH+'joints.json'): o['joints']=json.load(open(CH+'joints.json'))
    for k in('skin','nail'):
        if k in c:o[k]=c[k]
    return o
def sheet(cells,out,w=180,h=230,cols=10):
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=chrome(),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=b.new_page(viewport={'width':w*cols,'height':h*math.ceil(len(cells)/cols)});pg.on('console',lambda m:print('C',m.text[:1800]) if 'stall' not in m.text else 0);pg.on('pageerror',lambda e:print('E',str(e)[:900]))
        pg.set_content('<body style="margin:0"></body>');pg.add_script_tag(path=R+'r/sheet.b.js');pg.evaluate('([d,o])=>go(d,o)',[data(),dict(w=w,h=h,cols=cols,cells=cells)]);pg.screenshot(path=out);b.close()
