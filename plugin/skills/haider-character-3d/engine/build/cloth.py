# From the pictures of a finished character's clothes: only light and folds (shade_*.jpg) and which cloth is where (cloth_*.png).
# No colour and no face stay in them, so palette.py can paint them in any brand.   python3 build/cloth.py <folder with b_front.jpg ...>
import sys,os,cv2,numpy as np
SRC=sys.argv[1].rstrip('/')+'/';OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/characters/host/'
for k in('front','back','left','right'):
    a=cv2.imread(SRC+f'b_{k}.jpg').astype(np.float32);b,g,r=a[...,0],a[...,1],a[...,2];L=.114*b+.587*g+.299*r;h,w=L.shape;y,x=np.indices(L.shape);u=x/4-142 if k in('front','back') else x*0.;yu=y/4-16;sat=np.maximum(np.maximum(b,g),r)-np.minimum(np.minimum(b,g),r)
    m=np.where(yu<214,1,3).astype(np.uint8)                                      # 1 jacket  2 shirt  3 trousers  4 shoes and metal  5 accent  6 neck
    if k=='front':
        sh=(L>105)&(np.abs(u)<17)&(yu>70)&(yu<214)&(sat<60);sh=cv2.morphologyEx(sh.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9)));n_,lab,st,_=cv2.connectedComponentsWithStats(sh);sh=lab==(1+st[1:,4].argmax());m[sh]=2;nk=cv2.morphologyEx(((np.abs(u)<19)&(yu>66)&(yu<101)&((r-b)>14)&~sh).astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)));n_,lab,st,_=cv2.connectedComponentsWithStats(nk);nk=lab==(1+st[1:,4].argmax());m[nk&~sh]=6;q=(np.abs(u)<20)&(yu>70)&(yu<200)&(m==1)&(L<26)&(cv2.dilate(sh.astype(np.uint8),np.ones((15,15)))>0);m[q]=2;L=np.where(q,205,L)
    else: sh=np.zeros_like(m,bool)
    m[(yu<214)&(yu>70)&(L>112)&(sat<46)&~sh&(m==1)&((np.abs(u)<60) if k in('front','back') else True)]=4
    m[(yu>358)&(L>112)&(sat<60)]=4;m[(yu>362)&((r-b)>48)&(L>80)]=5
    inside=cv2.erode((yu>95).astype(np.uint8),np.ones((3,3)))>0;body=(np.abs(u)<46) if k in('front','back') else (np.abs(x/4-w/8)<26)
    jk=np.median(L[(m==1)&inside&body]);tr=np.median(L[(m==3)&(yu>225)&(yu<360)&((np.abs(u)<42) if k in('front','back') else body)]);t=np.select([m==1,m==2,m==3,m>=4],[L/jk*100,L/2.36,L/tr*100,L/2.4],0)
    t=np.where(((r-b)>28)&(yu>214)&(m==3),100,t);cv2.imwrite(OUT+f'shade_{k}.jpg',np.clip(t,0,255).astype(np.uint8),[1,88]);cv2.imwrite(OUT+f'cloth_{k}.png',m*40,[16,9]);print(k,w,h,'jacket',round(float(jk)),'trousers',round(float(tr)),{int(i):int((m==i).sum()) for i in np.unique(m)},os.path.getsize(OUT+f'shade_{k}.jpg')//1024,os.path.getsize(OUT+f'cloth_{k}.png')//1024,'KB')
