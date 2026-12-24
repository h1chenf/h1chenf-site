"""把 ridge.py 的亮脊图连成折线：每条线 = (点列 px, 半宽, 亮度, 强度)。结果给雕刻脚本当“描线稿”。"""
import numpy as np, sys, os, pickle
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
from skimage.filters import apply_hysteresis_threshold
S=4; REF='/home/user/work/b2/'
NB=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def link(sk):
    """骨架像素 → 路径（在交叉点按方向最顺的接起来）。"""
    H,W=sk.shape; pts=np.argwhere(sk); idx={(y,x):i for i,(y,x) in enumerate(map(tuple,pts))}
    nb=[[idx[(y+a,x+b)] for a,b in NB if (y+a,x+b) in idx] for y,x in map(tuple,pts)]; deg=np.array([len(n) for n in nb])
    # 去掉交叉处的对角冗余：若经直邻可达则不走斜邻
    P=pts; nb2=[]
    for i,n in enumerate(nb):
        s=set(n); keep=[]
        for j in n:
            d=P[j]-P[i]
            if abs(d[0])+abs(d[1])==2 and any((P[k]-P[i]).tolist() in ([d[0],0],[0,d[1]]) for k in s): continue
            keep.append(j)
        nb2.append(keep)
    deg=np.array([len(n) for n in nb2]); segs=[]; seen=set()
    node=deg!=2
    for i in np.flatnonzero(node):
        for j in nb2[i]:
            if (i,j) in seen: continue
            path=[i,j]; seen.add((i,j)); 
            while not node[path[-1]]:
                n=[k for k in nb2[path[-1]] if k!=path[-2]]
                if not n: break
                path.append(n[0])
                if len(path)>5000: break
            seen.add((path[-1],path[-2])); segs.append(path)
    return pts,segs,node
def join(pts,segs,ang=40,minspur=4*S):
    """剪短刺，再把方向顺的线段首尾相接。"""
    from collections import defaultdict
    for rnd in range(2):
        end=defaultdict(list)
        for k,s in enumerate(segs):
            end[s[0]].append((k,0)); end[s[-1]].append((k,1))
        keep=[]
        for k,s in enumerate(segs):
            fr=(len(end[s[0]])==1)+(len(end[s[-1]])==1)
            if fr>=1 and len(s)<minspur and not (fr==2 and len(s)>=minspur*0.8): continue
            keep.append(s)
        segs=keep
    end=defaultdict(list)
    for k,s in enumerate(segs):
        end[s[0]].append((k,0)); end[s[-1]].append((k,1))
    def dirn(s,e,m=10):
        a=pts[s[0]] if e==0 else pts[s[-1]]; b=pts[s[min(m,len(s)-1)]] if e==0 else pts[s[max(-m-1,-len(s))]]; d=(b-a).astype(float); return d/max(np.hypot(*d),1e-6)
    link={}
    for n,L in end.items():
        c=[]
        for i in range(len(L)):
            for j in range(i+1,len(L)):
                if L[i][0]==L[j][0]: continue
                dot=-dirn(segs[L[i][0]],L[i][1])@dirn(segs[L[j][0]],L[j][1]); c.append((dot,L[i],L[j]))
        used=set()
        for dot,a,b in sorted(c,reverse=True):
            if dot<np.cos(np.radians(ang)) or a in used or b in used: continue
            used|={a,b}; link[a]=b; link[b]=a
    out=[]; done=set()
    for k in range(len(segs)):
        if k in done: continue
        # 往一头走到底
        cur=(k,0); vis={k}
        while cur in link and link[cur][0] not in vis: o=link[cur]; vis.add(o[0]); cur=(o[0],1-o[1])
        path=[]; st=cur; seen=set()
        while True:
            q,e=st; seen.add(q); s=segs[q] if e==0 else segs[q][::-1]; path+=s if not path else s[1:]; ot=(q,1-e)
            if ot in link and link[ot][0] not in seen: st=link[ot]
            else: break
        done|=seen; out.append(path)
    return out
def trace(view,box,lo=0.35,hi=0.9,minlen=7,smooth=1.2,step=1.6,exclude=None,poly=None):
    d=np.load(REF+f'ridge_{view}.npz'); x0,y0,x1,y1=[int(v*S) for v in box]; R=d['R'][y0:y1,x0:x1].astype(np.float32); Sc=d['S'][y0:y1,x0:x1].astype(np.float32)
    im=Image.open(REF+f'ref/{view}.png').convert('L'); L=np.asarray(im.resize((im.width*S,im.height*S),Image.BICUBIC),np.float32)[y0:y1,x0:x1]
    m=np.ones_like(R,bool)
    def pm(ps):
        i=Image.new('L',(R.shape[1],R.shape[0]),0); dr=ImageDraw.Draw(i)
        for p in ps: dr.polygon([((x-box[0])*S,(y-box[1])*S) for x,y in p],fill=1)
        return np.asarray(i)>0
    if poly: m&=pm(poly)
    if exclude: m&=~pm(exclude)
    Ls=ndi.gaussian_filter(np.where(m,L,0),6*S)/np.maximum(ndi.gaussian_filter(m.astype(np.float32),6*S),1e-3)
    Rn=R/(Ls*0.10+5); Rn[~m]=0
    hy=apply_hysteresis_threshold(Rn,lo,hi); hy=ndi.binary_opening(hy,iterations=1)|(Rn>hi*1.5); sk=skeletonize(hy); DT=ndi.distance_transform_edt(hy)
    pts,segs,_=link(sk); paths=join(pts,segs); out=[]
    for p in paths:
        q=pts[p].astype(float); n=len(q)
        if n<minlen*S: continue
        w=DT[pts[p][:,0],pts[p][:,1]]/S; l=ndi.maximum_filter(L,5)[pts[p][:,0],pts[p][:,1]]; r=Rn[pts[p][:,0],pts[p][:,1]]
        k=smooth*S; q=np.stack([ndi.gaussian_filter1d(q[:,i],k,mode='nearest') for i in (0,1)],1); w=ndi.gaussian_filter1d(w,k*1.5,mode='nearest'); l=ndi.gaussian_filter1d(l,k*1.5,mode='nearest'); r=ndi.gaussian_filter1d(r,k*1.5,mode='nearest')
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]/S; m2=max(3,int(s[-1]/step)+1); u=np.linspace(0,s[-1],m2)
        f=lambda a: np.interp(u,s,a)
        out.append(dict(p=np.stack([f(q[:,1])/S+box[0],f(q[:,0])/S+box[1]],1),w=f(w),l=f(l),r=f(r),len=s[-1]))
    return out
def overlay(view,lines,box,k=5,name='ov.png'):
    im=Image.open(REF+f'ref/{view}.png').convert('RGB').crop(box); im=im.resize((im.width*k,im.height*k),Image.LANCZOS); im=Image.blend(im,Image.new('RGB',im.size,(0,0,0)),.35); d=ImageDraw.Draw(im); rng=np.random.default_rng(1)
    for t in lines:
        c=tuple(int(v) for v in rng.integers(90,255,3)); p=[((x-box[0])*k,(y-box[1])*k) for x,y in t['p']]; d.line(p,fill=c,width=max(1,int(np.mean(t['w'])*k*0.8)))
    im.save(REF+name)
if __name__=='__main__':
    import time; t=time.time()
    a=trace('front',(400,220,620,500)); print(len(a),time.time()-t); overlay('front',a,(400,220,620,500),4,'ov_f.png')
    a=trace('side',(385,250,520,500)); print(len(a),time.time()-t); overlay('side',a,(385,250,520,500),5,'ov_s.png')
