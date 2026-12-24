"""凿面：把图上的明暗变成“两块平面夹一道硬棱”的起伏，代替圆滚滚的筋。
先找出亮的中线（脊）和暗的中线（谷），脊往两边按固定坡度落下去、谷往两边按固定坡度升上来，两坡相交的地方自己成硬边。"""
import numpy as np, numba as nb
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects
def lines(L,s,thr,minlen):
    """L 里的脊线：横着看是最高点、弯得够厉害。返回 (线, 弯的程度)。"""
    g=ndi.gaussian_filter(L,s); a=ndi.gaussian_filter(L,s,order=(0,2)); b=ndi.gaussian_filter(L,s,order=(2,0)); c=ndi.gaussian_filter(L,s,order=(1,1)); m=(a+b)/2; d=np.sqrt(((a-b)/2)**2+c*c); an=.5*np.arctan2(2*c,a-b)+np.pi/2; nx,ny=np.cos(an),np.sin(an); q=a*nx*nx+2*c*nx*ny+b*ny*ny; sw=np.abs(q-(m-d))>np.abs(q-(m+d)); nx,ny=np.where(sw,-ny,nx),np.where(sw,nx,ny)
    y,x=np.mgrid[0:L.shape[0],0:L.shape[1]]; at=lambda k: ndi.map_coordinates(g,[y+k*ny,x+k*nx],order=1,mode='nearest'); st=(d-m)*s*s; r=(g>=at(1))&(g>=at(-1))&(st>thr); r=skeletonize(ndi.binary_dilation(r)); return remove_small_objects(r,max_size=int(minlen),connectivity=2),st
@nb.njit(cache=True)
def cone(h,s):
    """坡度不超过 s 的上包络。"""
    H,W=h.shape; P=((0,1,1.),(1,0,1.),(1,1,1.41421356),(1,-1,1.41421356),(1,2,2.23606798),(1,-2,2.23606798),(2,1,2.23606798),(2,-1,2.23606798))
    for it in range(2):
        for k in range(2):
            sg=-1 if k==0 else 1
            for i in range(H):
                y=i if k==0 else H-1-i
                for j in range(W):
                    x=j if k==0 else W-1-j; v=h[y,x]
                    for dy,dx,d in P:
                        a=y+sg*dy; b=x+sg*dx
                        if 0<=a<H and 0<=b<W: v=max(v,h[a,b]-s*d)
                    h[y,x]=v
    return h
def along(v,m,s):
    """只顺着线抹匀，一条脊不会忽高忽低。"""
    return np.where(m,ndi.gaussian_filter(np.where(m,v,0),s)/np.maximum(ndi.gaussian_filter(m.astype(float),s),1e-6),0)
def chisel(L,S,big=(2.4,.17,1.1,6.0),amp=1.15,sat=.05,sc=.85,slope=(.75,1.0),soft=.14,minlen=2.6):
    """L 明暗 0..1，S 每参考像素几格。big=(大起伏高度, 饱和, 内尺度, 外尺度)；amp 棱高；sc 找线的尺度；slope 脊、谷两边的坡度。返回高度（参考像素）。"""
    L=L.astype(np.float64); A,q,g0,g1=big; h0=A*np.tanh((ndi.gaussian_filter(L,g0*S)-ndi.gaussian_filter(L,g1*S))/q); r,a=lines(L,sc*S,.003,minlen*S); v,b=lines(-L,sc*S,.003,minlen*S); a=along(np.tanh(a/sat),r,1.6*S); b=along(np.tanh(b/sat),v,1.6*S)
    h=np.maximum(h0,cone(np.where(r,h0+amp*a,-99.),slope[0]/S)); h=np.minimum(h,-cone(np.where(v,1.1*amp*b-h,-99.),slope[1]/S)); return ndi.gaussian_filter(h,soft*S).astype(np.float32)
def struts(L,S,sc=.8,amp=2.0,slope=.85,sat=.06,minlen=5,cut=1.0,big=.55,bright=(.20,.42)):
    """身上的骨筋：甲面留平，图上亮的线起一道利棱（越亮越突出就越高），最暗的缝往下切一刀。"""
    L=L.astype(np.float64); r,a=lines(L,sc*S,.004,minlen*S); v,b=lines(-L,sc*S,.004,minlen*S); g=ndi.gaussian_filter(L,.4*S); w=np.clip((g-bright[0])/(bright[1]-bright[0]),0,1); a=along(np.tanh(a/sat)*(.35+.65*w),r,2.0*S); b=along(np.tanh(b/sat),v,2.0*S)
    h0=big*np.tanh((ndi.gaussian_filter(L,1.8*S)-ndi.gaussian_filter(L,7*S))/.12); h=np.maximum(h0,cone(np.where(r,h0+amp*a,-99.),slope/S)); h=np.minimum(h,-cone(np.where(v,cut*b-h,-99.),1.1/S)); return ndi.gaussian_filter(h,.10*S).astype(np.float32)
