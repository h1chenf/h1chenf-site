# 从参考图里描线：多尺度亮脊检测 → 非极大抑制 → 连线，给每条线宽度和亮度
import numpy as np, sys
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
S=4
def ridges(path, sig=(0.7,1.0,1.5,2.2), lo=2.0, hi=5.0, minlen=8):
    im=Image.open(path).convert('RGB'); W,H=im.size; L=np.asarray(im.convert('L').resize((W*S,H*S),Image.BICUBIC),np.float32)
    best=np.zeros_like(L); scale=np.zeros_like(L); ang=np.zeros_like(L)
    for s in sig:
        q=s*S; g=lambda o: ndi.gaussian_filter(L,q,order=o)*q*q
        Hyy,Hxx,Hxy=g((2,0)),g((0,2)),g((1,1)); tr=(Hxx+Hyy)/2; de=np.sqrt(((Hxx-Hyy)/2)**2+Hxy**2); l1=tr-de; l2=tr+de
        r=np.where(l1<0,-l1-np.maximum(np.abs(l2),0)*0.6,0); r=np.maximum(r,0)
        a=0.5*np.arctan2(2*Hxy,Hxx-Hyy)  # 主曲率方向（最大特征值方向），线方向=a（因 l1 最负对应 a+90）
        m=r>best; best[m]=r[m]; scale[m]=s; ang[m]=a[m]
    return L,best,scale,ang
if __name__=='__main__':
    for v in ('front','side','back'):
        L,R,Sc,A=ridges(f'ref/{v}.png'); np.savez_compressed(f'ridge_{v}.npz',R=R.astype(np.float16),S=Sc.astype(np.float16),A=A.astype(np.float16)); print(v,np.percentile(R[R>0],[50,80,90,95,99]))
        Image.fromarray(np.clip(R*8,0,255).astype(np.uint8)).save(f'ridge_{v}.png')
