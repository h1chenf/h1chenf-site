"""素模图：不渲染，几秒一张。"""
import paths, numpy as np
from sdfkit import *
from PIL import Image
U = 500.
def clayview(V, Q, yaw=0, pitch=0, W=420, H=620, cz=.88, cx=0, scale=.62, base=(196, 192, 186), a=None):
    P = np.asarray(V, np.float32)*U; N = normals(P, Q); s = Shot(P, Q, yaw, pitch, W, H, cx*U, cz*U, scale, 2); return s.image(clay(s, N, a, base=base))
