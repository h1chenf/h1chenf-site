#!/usr/bin/env python3
"""找薄皮：存着的格子里，正面头一层石头只有几厘米厚、后头隔着一道窄空、再后头又是石头的地方。这种皮近看会戳出一块一块带尖角的黑片。skins.py 存档.bin …"""
import sys,numpy as np,struct
from scipy import ndimage as nd
for p in sys.argv[1:]:
    f=open(p,'rb'); q=f.read(28); ox,oy,oz,h=struct.unpack('<4f',q[:16]); nx,ny,nz=struct.unpack('<3i',q[16:]); s=2; a=np.memmap(p,np.float32,'r',28,(nz,ny,nx))
    st=np.zeros(((ny+s-1)//s,(nx+s-1)//s),np.uint8); t=np.zeros(st.shape,np.int16); g=t.copy(); z=np.zeros(st.shape,np.int16)
    for k in range(nz-1,-1,-1):
        c=a[k,::s,::s]<0
        n=(st==0)&c; st[n]=1; z[n]=k                      # 0 还没碰到，1 在头一层里，2 在空里，3 又碰到了，4 不算
        m=(st==1); t[m&c]+=1; e=m&~c; st[e]=2
        m=(st==2); g[m&~c]+=1; st[m&c]=3
        if k%16==0 and not ((st<3)).any(): break
    bad=(st==3)&(t*h<0.06)&(g*h<0.22); lab,n=nd.label(nd.binary_closing(bad,np.ones((3,3)))); area=nd.sum(bad,lab,range(1,n+1))*(h*s)**2*1e4 if n else np.zeros(0); big=[(area[i],i+1) for i in range(n) if area[i]>25]; big.sort(reverse=True)
    print(p.split('/')[-1].split('-')[0],'薄皮 %d 处'%len(big))
    for ar,i in big[:8]:
        y,x=np.nonzero(lab==i); print('    %4.0f 平方厘米  x %.2f y %.2f z %.2f　厚 %.1f 厘米，后头空 %.1f 厘米'%(ar,ox+x.mean()*s*h,oy+y.mean()*s*h,oz+np.median(z[lab==i])*h,t[lab==i].mean()*h*100,g[lab==i].mean()*h*100))
