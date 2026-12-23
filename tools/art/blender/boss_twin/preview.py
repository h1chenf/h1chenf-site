"""快看：白模打光、把模型轮廓画回参考图上对形。"""
import numpy as np
from PIL import Image
from sdfkit import *
from refs import VIEW, REF, W, image
S_ = W+'shots/'
YAW = dict(front=0, side=90, back=180)
def shot(c, V, Q, v, ss=3, box=None):
    k = VIEW[c]; x = {'front': k['FX'], 'side': k['SX'], 'back': k['BX']}[v]; x0, y0, x1, y1 = box or (0, 0, 1024, 1024)
    # 像素中心对齐：图上 (x,y) 是像素中心
    return Shot(V, Q, yaw=YAW[v], W=x1-x0, H=y1-y0, cx=(x0+x1)/2-.5-x, cz=k['GZ']-((y0+y1)/2-.5), scale=1., ss=ss)
def outline(c, V, Q, v, name, box, z=3):
    """模型轮廓（红线）画在参考图上。"""
    s = shot(c, V, Q, v, z, box); m = s.hit; e = np.zeros_like(m); e[1:-1, 1:-1] = m[1:-1, 1:-1] & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    im = Image.fromarray(image(c, v)).crop(box); b = np.asarray(im.resize((im.width*z, im.height*z), Image.BICUBIC)).copy(); b[e] = (255, 30, 30); Image.fromarray(b).save(S_+name) if name else None; return b
def turn(V, Q, name=None, yaws=(0, 38, 90, 180), W_=420, H=900, cz=445, cx=0, scale=1., aod=40, base=(196, 192, 186), pitch=0):
    N = normals(V, Q); A = ao(V, Q, N, aod, 900); ims = []
    for y in yaws:
        a = np.radians(y); c = cx if np.ndim(cx) == 0 else np.dot(np.array(cx, float), [np.cos(a), np.sin(a), 0]); s = Shot(V, Q, yaw=y, pitch=pitch, W=W_, H=H, cz=cz, cx=c, scale=scale); ims.append(s.image(clay(s, N, A, base=base)))
    r = strip(ims)
    if name: Image.fromarray(r).save(S_+name)
    return r
def join(ims, name, bg=255):
    h = max(i.shape[0] for i in ims); Image.fromarray(np.hstack([np.pad(i, ((0, h-i.shape[0]), (0, 8), (0, 0)), constant_values=bg) for i in ims])).save(S_+name)
