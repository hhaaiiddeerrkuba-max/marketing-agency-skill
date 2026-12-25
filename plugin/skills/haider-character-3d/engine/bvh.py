import numpy as np
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);o,z=np.ones_like(a),np.zeros_like(a)
    m={'X':[[o,z,z],[z,c,-s],[z,s,c]],'Y':[[c,z,s],[z,o,z],[-s,z,c]],'Z':[[c,-s,z],[s,c,z],[z,z,o]]}[ax];return np.moveaxis(np.array(m),-1,0)
def load(p):
    t=open(p).read().split('MOTION');J=[];st=[];nc=0
    for l in t[0].splitlines():
        w=l.split()
        if not w: continue
        if w[0] in('ROOT','JOINT'): J.append(dict(n=w[1],p=st[-1] if st else -1,o=None,c=[]));cur=len(J)-1
        elif w[0]=='End': J.append(dict(n=J[st[-1]]['n']+'_end',p=st[-1],o=None,c=[]));cur=len(J)-1
        elif w[0]=='{': st.append(cur)
        elif w[0]=='}': st.pop()
        elif w[0]=='OFFSET': J[cur]['o']=np.array(list(map(float,w[1:4])))
        elif w[0]=='CHANNELS': J[cur]['c']=[(nc+i,x) for i,x in enumerate(w[2:])];nc+=int(w[1])
    L=t[1].strip().splitlines();D=np.array([list(map(float,x.split())) for x in L[2:] if x.strip()]);n=len(D);G=[];P=[]
    for q in J:
        R=np.repeat(np.eye(3)[None],n,0);T=np.repeat(q['o'][None],n,0).astype(float)
        for i,x in q['c']:
            if x[1:]=='position': T[:,'XYZ'.index(x[0])]=D[:,i]+(0 if q['p']<0 else q['o']['XYZ'.index(x[0])])
            else: R=R@rot(x[0],np.radians(D[:,i]))
        if q['p']<0: G.append(R);P.append(T)
        else: G.append(G[q['p']]@R);P.append(P[q['p']]+np.einsum('nij,nj->ni',G[q['p']],T))
    N={q['n']:i for i,q in enumerate(J)};return dict(n=n,G={k:G[i] for k,i in N.items()},P={k:P[i] for k,i in N.items()},names=[q['n'] for q in J])
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        m=load(f'mocap/{f}.bvh');P=m['P'];print(f,m['n'],'hips0',P['Hips'][0].round(1),'hips1',P['Hips'][min(5,m['n']-1)].round(1));
        if f==sys.argv[1]:
            for k in m['names']: print(k,P[k][0].round(2),'rot0',np.degrees(np.arccos(np.clip((np.trace(m['G'][k][0])-1)/2,-1,1))).round(1))
