"""拆层：照新工程的镜头拿光线碰一遍模型，存每个像素是哪一块、哪样东西、朝哪边、在哪儿；再算几样光，都只当“这儿亮不亮”的底数，颜色由画法自己定。
先跑 get_village.py（村）或 get_stage.py（台）和 get_hero.py。
用法：layers.py 村 <人站在哪儿的 X> [出=名字]      出到 LAND_WORK/村/<名字>/：形.npz、光.npz、镜头.json；半分钟上下
      layers.py 台 [X]                              裁缝戏台，同样"""
import json, os, pickle, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import cam          # noqa: E402  要抢在 fight/cast.py 前头，它认的是名字叫 cam 的镜头
sys.path[1:1] = [os.path.join(HERE, '..', 'fight'), os.path.join(HERE, '..', 'street'), os.path.join(HERE, '..', 'underground')]
import cast          # noqa: E402
WORK = os.path.expanduser(os.environ.get('LAND_WORK', '~/work/land'))
SOFT = ('moss', 'leaf', 'bamboo-g', 'straw', 'hemp', 'indigo', 'npc-dark', 'water', 'skin', 'hemp-pale', 'indigo-pale', 'white-cloth', '墨', '白', '黑', '体', '布', '盒', '铜', '玻', '线', '木', '石', '人', '她')
# 村：人走在 Y=-1 这条线上；路面三级（village.py 的 Z_A、Z_B、Z_C），两段石阶；房间左右两头是旧长卷的两头
VILLAGE = dict(line=-1.0, room=(-2.0, 38.6), key=(-.354, -.612, .707), reach=60.0, dome=True)          # key：天光从左前上方斜下来（strips.py 的 KEY 45,-30）
# 台：镜头是用户那张概念图的镜头（fight/tailor/cam.py 的数，换成 4K），现有的戏台图全是它拍的；key：台前上方那盏大灯；屋里没有天，“天”改成四周一米半以内有多空
STAGE = dict(line=0.0, key=(0, -.92, .38), reach=1.5, dome=False, fixed=dict(eye=(0., -16., 1.055), f=1152 * 2160 / 768, level=569 * 2160 / 768))


def village_floor(x):
    """村里的路在 x 这儿多高。"""
    return float(np.interp(x, [1.65, 4.0, 28.15, 29.6], [0, 1.35, 1.35, 2.35]))
def hero(x, floor, line):
    Z = np.load(f'{WORK}/人.npz'); V = Z['V'] + [x, line, floor]; return V.astype(np.float32), Z['T'].astype(np.int64), np.ones((len(V), 1), np.float32)


def round_off(A, s=2.4):
    """戏台上衣裳下摆撕开的边在模型上是一格一格的小台阶，这里磨圆（照 fight/tailor/layers.py 的做法）：每一条布的形状糊一下再收紧，多出来、少掉的像素照最近的抄。"""
    import cv2
    kind, hit = A['样'].astype(int), A['有']; names = [str(q) for q in A['名']]
    for i in [i for i, q in enumerate(names) if q.startswith('白_裙')]:
        m = hit & (kind == i)
        if not m.any(): continue
        y, x = np.nonzero(m); z = np.s_[max(y.min() - 12, 0):y.max() + 13, max(x.min() - 12, 0):x.max() + 13]; q = m[z]; new = cv2.GaussianBlur(q.astype(np.float32), (0, 0), s) > .46
        for src, ch in ((q, new & ~q), (~q, q & ~new)):
            _, lab = cv2.distanceTransformWithLabels((~src).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); at = np.zeros(lab.max() + 1, np.int64); at[lab[src]] = np.flatnonzero(src); f = at[lab[ch]]
            for k in ('有', '样', '块', '朝', '在', '深浅', '顺', '量'): a = A[k][z]; v = a.reshape(-1, *a.shape[2:])[f] if a.flags['C_CONTIGUOUS'] else a.copy().reshape(-1, *a.shape[2:])[f]; a[ch] = v
    return A
def _light(a):
    """一小把点：头顶的天看得见多少；斜下来的天光照到多少（影子的边是软的）；每盏灯照到多少。"""
    P, N, seed, n, key, lamps, reach, dome = a; g = np.random.default_rng(seed); S = cast.scene(); o = (P + N * .012).astype(np.float32); m = len(P); sky, sun, lamp = (np.zeros(m, np.float32) for _ in range(3))
    t = np.where(np.abs(N[:, 2:3]) < .9, np.float32([[0, 0, 1]]), np.float32([[1, 0, 0]])); X = np.cross(t, N); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(N, X); key = np.asarray(key, np.float32); key /= np.linalg.norm(key)
    for i in range(n):
        u, v = (i + g.random(m)) / n, 2 * np.pi * g.random(m); r = np.sqrt(u)[:, None]; D = (X * r * np.cos(v)[:, None] + Y * r * np.sin(v)[:, None] + N * np.sqrt(1 - u)[:, None]).astype(np.float32)
        sky += (S.run(o, D, np.full(m, reach, np.float32)) < 0) * (np.clip(.25 + .75 * D[:, 2], 0, None) if dome else 1)          # 阴天：头顶最亮，平着看过去暗，朝下的不算
    for i in range(max(n // 3, 4)):
        D = key + g.normal(0, .09, (m, 3)).astype(np.float32); D /= np.linalg.norm(D, axis=1, keepdims=True); c = np.clip((D * N).sum(1), 0, 1); k = c > 0; hit = np.full(m, 1); hit[k] = S.run(o[k], D[k], np.full(int(k.sum()), 60.0, np.float32)); sun += np.where(hit < 0, c, 0) / max(n // 3, 4)
    for at, watts in lamps:
        q0 = np.asarray(at, np.float32) - P; d0 = np.linalg.norm(q0, axis=1); near = d0 < 3.2 * watts ** .5
        if not near.any(): continue
        for i in range(4):
            q = q0[near] + g.normal(0, .12, (int(near.sum()), 3)).astype(np.float32); d = np.linalg.norm(q, axis=1); D = (q / d[:, None]).astype(np.float32); c = np.clip((D * N[near]).sum(1), 0, 1) * .85 + .15; hit = S.run(o[near], D, (d - .05).astype(np.float32)); lamp[near] += np.where(hit < 0, c * watts / (d * d + .25), 0) / 4
    return np.stack([sky / n, sun, lamp], 1)
def light(A, key, lamps, n=36, reach=60.0, dome=True):
    m = A['有']; P, N = A['在'][m], A['朝'][m]; k = np.array_split(np.arange(len(P)), 48); out = np.zeros((*m.shape, 3), np.float32)
    with ProcessPoolExecutor(4) as ex: out[m] = np.concatenate(list(ex.map(_light, [(P[i], N[i], j, n, key, lamps, reach, dome) for j, i in enumerate(k)])))
    return out


if __name__ == '__main__':
    t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True); where = sys.argv[1]; arg = [a for a in sys.argv[2:] if '=' not in a]; opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
    x = float(arg[0]) if arg else (-2.2 if where == '台' else 0.0); K = VILLAGE if where == '村' else STAGE; floor = village_floor(x) if where == '村' else 0.0; OUT = f"{WORK}/{where}/{opt.get('出', '%g' % x)}"; os.makedirs(OUT, exist_ok=True); import shutil; shutil.rmtree(f'{OUT}/画/存', ignore_errors=True)          # 上一回存的版面不能再用了
    P = pickle.load(open(f'{WORK}/{where}/件.pkl', 'rb')); P = {n: (q[0], q[1], np.asarray(q[2], np.float32).reshape(len(q[0]), -1)[:, :1]) for n, q in P.items()}
    if opt.get('人', '有') != '没': P['墨_人'] = hero(x, floor, K['line'])
    lamps = [(q['at'], q['watts']) for q in json.load(open(f'{WORK}/{where}/灯.json'))] if os.path.exists(f'{WORK}/{where}/灯.json') else []
    cam.fixed(**K['fixed'], line=K['line']) if 'fixed' in K else cam.aim(x, floor, K['line'], room=K['room']); cam.keep(f'{OUT}/镜头.json'); cast.load(P, SOFT); say('收好', len(cast.G['T']), '面', '镜头在', cam.EYE.round(2)); cast.scene()
    A = round_off(cast.shape()); A['朝'] = A['朝'].astype(np.float16); A['顺'] = A['顺'].astype(np.float16); np.savez(f'{OUT}/形.npz', **A); say('碰完', '碰到东西的占', A['有'].mean().round(3))
    B = cast.shape(step=2.0); L = light(B, K['key'], lamps, reach=K['reach'], dome=K['dome']); np.savez(f'{OUT}/光.npz', 天=L[..., 0].astype(np.float16), 日=L[..., 1].astype(np.float16), 灯=L[..., 2].astype(np.float16)); say('光', [round(float(L[..., i][B['有']].mean()), 3) for i in range(3)])
