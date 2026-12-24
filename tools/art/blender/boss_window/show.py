"""python show.py 名字 输出.png [k=2] [yaw=] [pitch=] [box=] [over=1] ：只搭几个部件，快看一眼。名字用逗号隔开，取自 parts.MAKE。"""
import sys, time, numpy as np
from PIL import Image
import parts, view
from kit import normals
def grab(names): return [(n, *normals(m)[:3], mt) for n, (m, mt) in parts.get(names).items()]
if __name__ == '__main__':
    t = time.time(); a = [x for x in sys.argv[1:] if '=' not in x]; o = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); P = grab(a[0].split(',')); box = [float(v) for v in o.get('box', '0,0,832,1248').split(',')]; k = float(o.get('k', 1)); ims = []
    for yw in o.get('yaw', '0').split(','):
        c = [float(v) for v in o.get('ctr', '0,0,0').split(',')]; im, hit, _, _ = view.shade([p[1:] for p in P], float(yw), float(o.get('pitch', 0)), box, k, ctr=c); 
        if o.get('over'): R = np.asarray(Image.open('/home/user/work/wk/ref/orig.png').convert('RGB').resize((int(832*k), int(1248*k)), 3)).astype(float); x0, y0, x1, y1 = [int(v*k) for v in box]; R = R[y0:y1, x0:x1]; ims += [R.astype(np.uint8), im, (R*.5+im[:R.shape[0], :R.shape[1]]*.5).astype(np.uint8)]
        else: ims.append(im)
    h = min(i.shape[0] for i in ims); Image.fromarray(np.hstack([i[:h] for i in ims])).save(a[1], compress_level=1); print(len(P), '件', sum(len(p[3]) for p in P), '面', f'{time.time()-t:.1f}s')
