"""针尖黑湖：把切好的十二层立起来，存给游戏。没有要算的光，光都在用户那张图里；水、倒影、雾是现算的。
用法：room.py [只改]          存 STAGE/针尖黑湖.bin、.json 和十几张贴图；只改：只换水、雾、镜头"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2, numpy as np
import pack, plan as p, water
from cut import ORDER, ss
A = lambda *a: np.array(a, float); NAME = '针尖黑湖'
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
FROM = pack.turn(p.CAM).round(4).tolist(); SHOT = (p.F / p.W, p.W / p.H, p.HORIZON / p.H); SHIFT = (0, (p.HORIZON - p.H / 2) / p.W)
part = lambda b: (b[0] / p.W, b[1] / p.H, (b[2] - b[0]) / p.W, (b[3] - b[1]) / p.H)          # 图上的左上右下 → 占几成
TIP = tuple(pack.turn(A(*p.AXIS, 0))[[0, 2]].round(4).tolist())          # 针尖在哪（Godot 的 x、z）
BEAT = (7.5, *TIP)


def roof(v): return 38 + (np.clip(v, 0, 400) / 330) ** 1.5 * 130          # 洞顶：画面最上头离得近，越往下越远
def lip(o, n):
    """这一层最底下的边在图上第几行（逐列），抹顺了。"""
    a = o[n][..., 3] > 128; x0, y0, x1, y1 = o[n + '_框']; h = np.where(a.any(0), a.shape[0] - 1 - a[::-1].argmax(0), 0) + y0; ok = a.any(0); u = np.arange(x0, x1); h = np.interp(u, u[ok], h[ok].astype(float)); from scipy import ndimage as ni; return u, ni.gaussian_filter1d(ni.maximum_filter1d(h, 25), 14, mode='nearest')


def depth(o, n, u, v):
    """图上每个点离镜头多远。"""
    s = p.shore(u) * .99; foot = np.interp(u, p.SHORE[:, 0], p.SHORE[:, 1])
    if n == '远': return np.minimum(s * (1 + .28 * ss(10, 260, foot - v)), roof(v))
    if n in ('乳左', '乳右'): return 40 + .012 * v
    if n == '塔左': return s * 1.28
    if n.startswith(('城', '近塔')): return s
    if n == '岛': return np.full_like(u, p.F * p.TALL / (821.5 - p.HORIZON) * .985)
    if n == '针':
        a = o[n][..., 3] > 200; x0, y0, x1, y1 = o[n + '_框']; r = np.arange(y0, y1); w = np.convolve(np.pad(a.sum(1) / 2.0, 20, mode='edge'), np.ones(41) / 41, 'valid'); R = np.interp(v, r, w); c = np.interp(v, [0, 820], [992, 1010]); return p.FAR_N - np.sqrt(np.maximum(R ** 2 - (u - c) ** 2, 0)) * p.FAR_N / p.F * .85
    q, h = lip(o, n); h = np.interp(u, q, h); near = p.F * p.TALL / (h - p.HORIZON) * .985; return near + 1.7 * ss(4, 74, h - v)          # 碎蜡滩：前沿贴着水，越往上越靠后


def cards(o):
    """每一层一张立着的网格，点都落在用户那个镜头的视线上。"""
    out = []
    for n in ORDER:
        x0, y0, x1, y1 = (float(q) for q in o[n + '_框']); y1 = min(y1, p.SHORE[:, 1].max() + 26) if n not in ('针', '岛', '礁左', '礁右') else y1; y0 = -34.0 if y0 <= 0 else y0; nu, nv = max(int((x1 - x0) / 14), 2), max(int((y1 - y0) / 14), 2); U, V = np.meshgrid(np.linspace(x0, x1, nu + 1), np.linspace(y0, y1, nv + 1)); X = p.at(U, V, depth(o, n, U, V)).reshape(-1, 3); i = np.arange(nu * (nv + 1)).reshape(nv + 1, nu)[:-1] + np.arange(nv)[:, None]; i = i.ravel(); F = np.r_[np.c_[i, i + nu + 1, i + 1], np.c_[i + 1, i + nu + 1, i + nu + 2]]; out.append(dict(名=f'图_{n}', 材=n, V=X, N=np.tile(A(0, -1, 0), (len(X), 1)), F=F, 块=1e9))
    return out


def meta(o):
    MATS = {n: dict(shader='photo', pic=f'图_湖_{n}', box=part(o[n + '_框']), **{'from': FROM}, shot=SHOT, order=i - 40) for i, n in enumerate(ORDER)}
    MATS['针'].update(puff='纹_雾', alive=.22, beat=(*BEAT, .35))
    lake = dict(shader='pond', skin='图_湖_水皮', box=part(water.BOX), **{'from': FROM}, shot=SHOT, wave='纹_静水', puff='纹_雾', beat=(*BEAT, .9), veil=0.0)
    s = np.arange(-p.WALK, p.WALK + .01, .5); foot = np.c_[s, 0 * s, 0 * s]; E = [p.eye(x) for x in s]
    return dict(mats=MATS, void=(.004, .005, .008), water=0.0, lake=dict(at=(0, 0, -60), size=(420, 240), mat=lake, mirror=True), mats_walk={'水': dict(veil=.85)}, fog=dict(far=(300.0, 90.0), top=0.0),
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=SHIFT)},
                way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(np.array([e for e, _ in E])).round(4).tolist(), look=pack.turn(np.array([d for _, d in E])).round(5).tolist(), lens=p.F / p.W, shift=SHIFT, wet=.2))


if __name__ == '__main__':
    o = np.load(f'{p.WORK}/层.npz'); o = {k: o[k] for k in o.files}; to = f'{STAGE}/{NAME}'
    cv2.imwrite(f'{STAGE}/图_湖_水皮.png', cv2.imread(f'{p.WORK}/图_水皮.png'))
    if '只改' in sys.argv: pack.retouch(to, meta(o))
    else:
        for n in ORDER: q = o[n]; cv2.imwrite(f'{STAGE}/图_湖_{n}.png', q[..., [2, 1, 0]] if n == '远' else q[..., [2, 1, 0, 3]])
        pack.save(to, cards(o), meta(o))
