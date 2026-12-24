"""和参考图并排：上面是图，下面是模型，取景一样。compare.py w|m 输出.png [x0 x1 y0 y1 倍数]   不给范围就是整身三个面。"""
import sys, os, cv2, numpy as np
from view import *
from refs import REF, VIEW
from preview import strip
from PIL import Image
AX = dict(front=('FX', 0), side=('SX', 90), back=('BX', 180))
def pair(L, v, x0, x1, y0, y1, z, items=None, hide=()):
    k, yaw = AX[v]; I = cv2.cvtColor(cv2.imread(REF+f'{L.who}_{v}.png'), cv2.COLOR_BGR2RGB)[y0:y1, max(x0, 0):x1]; a = cv2.resize(I, (round((x1-x0)*z), round((y1-y0)*z)), interpolation=cv2.INTER_CUBIC if z > 1 else cv2.INTER_AREA); b = draw(items or [(L, L.V, L.N, L.T)], yaw=yaw, W_=a.shape[1], H=a.shape[0], cx=(x0+x1-1)/2-VIEW[L.who][k], cz=VIEW[L.who]['GZ']-(y0+y1-1)/2, scale=z, hide=hide); return a, b
def sheet(L, views, z=1., gap=8, hide=()):
    R = [pair(L, *q, z, hide=hide) if len(q) == 5 else pair(L, *q, hide=hide) for q in views]; return np.vstack([strip([r[0] for r in R], pad=gap, bg=255), np.full((gap, sum(r[0].shape[1] for r in R)+gap*(len(R)-1), 3), 255, np.uint8), strip([r[1] for r in R], pad=gap, bg=255)])
if __name__ == '__main__':
    who, out = sys.argv[1:3]; L = Look(who); a = sys.argv[3:]
    V = [(a[0], *(int(q) for q in a[1:5]), float(a[5]))] if a else [('front', 110, 910, 30, 975, 1.), ('side', 230, 860, 30, 975, 1.), ('back', 110, 910, 30, 975, 1.)]
    im = Image.fromarray(sheet(L, V)); F = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
    if os.path.exists(F):
        from PIL import ImageDraw, ImageFont
        d = ImageDraw.Draw(im); f = ImageFont.truetype(F, 30)
        for y, t in ((14, '你的图'), (im.height//2+18, '模型')): d.text((18, y), t, font=f, fill=(40, 40, 42))
    im.save(out)
