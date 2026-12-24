"""幕布：真的按裁片挂上去、用绑带收、让它自己垂下来。结果存 npz。
用法：curtains.py 名字...（不给名字就全做，四个一起跑）"""
import sys, time, subprocess, numpy as np
from scipy.spatial import cKDTree
import kit as k
from kit import A, ss, noise1, rng
def ragged(W, Hq, seed, h=.03, big=.3, small=.06, notch=6, dep=.6):
    """撕烂的下摆，从左到右；Hq(q) 是各处的布长。"""
    g = rng(seed); x = np.arange(0, W + h / 2, h); q = x / W; y = -Hq(q) + big * noise1(x * .8, seed) + .5 * big * noise1(x * 2.1, seed + 1) + small * noise1(x * 9, seed + 2) + .6 * small * noise1(x * 21, seed + 3)
    for _ in range(notch): c = g.uniform(.03, .97) * W; w = g.uniform(.05, .18); d = dep * g.uniform(.4, 1.3); y += d * np.clip(1 - np.abs(x - c) / w, 0, 1) ** .8
    return np.stack([x, y], 1)
def drape(name, x0, x1, y, ztop, H, ties=(), ratio=2.0, pitch=.36, h=.08, seed=1, frames=170, hem={}, train=None, thick=.05, bend=6e-4, wind=(0, 0, 0), gust=0, boxes=(), ytilt=0, tears=(), top_drop=None, pleat=.5, deep=.22, lay=None):
    """一幅幕挂在杆上（x0→x1，x0 是靠柱子那头）。H=(靠柱那头, 靠台心那头) 绑带以下还有多长；没有绑带就是整幅长。
    ties: [(收到哪, 靠柱那头收在多长处, 靠台心那头收在多长处, 半径, 起帧, 止帧)]；两头不一样长，长出来的就坠成一兜。
    train: (下摆 x0, x1, y, 起帧, 止帧) 把拖尾拉开再松手；pleat 是下摆的褶密度（1 = 和杆上一样密），deep 是褶深。
    lay: (靠柱那头往台心扫多远, 靠台心那头扫多远, 往台前扫多远, 着地的那截多长)：train 改成布脚着地的那条线，再往下的一截顺着这个方向平铺在台上，褶子一层层倒着。"""
    v0, v1 = ties[0][1:3] if ties else (0, 0); Hq = lambda q: H[0] + (H[1] - H[0]) * q + v0 + (v1 - v0) * q ** 1.25; Wf = abs(x1 - x0) * ratio; UV, T = k.cut(np.vstack([ragged(Wf, Hq, seed, **hem), [[Wf, 0], [0, 0]]]), tears, h); n = len(UV); q = UV[:, 0] / Wf
    ph = 2 * np.pi * UV[:, 0] / (pitch * ratio); amp = pitch * .40 * (1 + .3 * noise1(q * 14, seed + 5)); z = ztop + UV[:, 1] * .985 + (0 if top_drop is None else top_drop(q))
    X = np.stack([x0 + (x1 - x0) * q + .02 * np.sin(2 * ph), y + ytilt * q + amp * np.sin(ph + .9 * noise1(q * 9, seed)), z], 1)
    lo = X[:, 2] < .05; X[lo, 1] -= (.05 - X[lo, 2]) * .9; X[lo, 2] = .05 + .02 * (.05 - X[lo, 2])       # 比杆高还长的那截先铺在台上
    c = k.Cloth(); c.add(UV, T, X, bend=bend); top = np.flatnonzero(UV[:, 1] > -h * .3); c.pin(top)
    j = top[cKDTree(UV[top, :1]).query(UV[:, :1])[1]]; i = np.flatnonzero(UV[:, 1] < -h); c.tether(i, j[i], np.linalg.norm(UV[i] - UV[j[i]], axis=1) * 1.004)
    for p, v0, v1, r, a, b in ties: vt = v0 + (v1 - v0) * q ** 1.25; ix = np.flatnonzero(np.abs(UV[:, 1] + vt) < h * .8); c.ring(ix, X[ix].mean(0), p, abs(x1 - x0) * .8, r, a, b)
    if train:
        tx0, tx1, ty, ta, tb = train; L = lay[3] if lay else .5; ix = np.flatnonzero(UV[:, 1] < -Hq(q) + L); qi, p_ = q[ix], ph[ix] * pleat + seed; tgt = np.stack([tx0 + (tx1 - tx0) * qi, ty + deep * np.sin(p_), np.full(len(ix), .035)], 1)
        if lay: s_ = np.clip((-Hq(qi) + L - UV[ix, 1]) / L, 0, 1.25); d = np.stack([lay[0] + (lay[1] - lay[0]) * qi, 0 * qi + lay[2]], 1); e = d / np.linalg.norm(d, axis=1, keepdims=True); o = deep * np.sin(p_) * (1 - .35 * s_); tgt = np.stack([tx0 + (tx1 - tx0) * qi + d[:, 0] * s_ - e[:, 1] * o * s_, ty + d[:, 1] * s_ + o * (1 - s_) + e[:, 0] * o * s_, .03 + (.055 - .03 * s_) * (1 + np.cos(p_))], 1)
        c.pin(ix, X[ix], tgt, ta, tb, tb + (12 if lay else 1))
    t = time.time(); R = c.run(frames=frames, floor=0, floor_mu=.6, thick=thick, self_every=3, wind=wind, gust=gust, boxes=boxes, damp=1.6)[0]; print(name, n, '点', round(time.time() - t, 1), 's', flush=True)
    np.savez(f'{k.WORK}/cloth_{name}.npz', X=R, T=T, UV=UV, W=Wf, H=np.array(H))
def swag(name, p0, p1, drop, seed=1, folds=7, h=.06, full=1.35, frames=130, y=None, tail=0):
    """楣幕的一兜：两头各捏成一把褶，中间自己坠下去。"""
    p0, p1 = A(*p0), A(*p1); L = np.linalg.norm(p1 - p0); Wt, Wb = L * 1.02, L * full + drop * 1.1; Hh = drop * 2.1
    t = np.linspace(0, 1, 60); bot = np.stack([-(Wb - Wt) / 2 + Wb * t, -Hh - .10 * noise1(t * 7, seed) - .05 * noise1(t * 23, seed + 1) - .12 * np.sin(np.pi * t)], 1); UV, T = k.cut(np.vstack([bot, [[Wt, 0], [0, 0]]]), (), h)
    v = -UV[:, 1] / Hh; hw = Wt / 2 + (Wb - Wt) / 2 * v; s = (UV[:, 0] - Wt / 2) / hw; X = p0 + (p1 - p0) * ((s + 1) / 2)[:, None]; X[:, 2] -= v * drop * .55 + drop * .9 * v * (1 - s ** 2); X[:, 1] += -.10 * np.sin(v * np.pi * folds) * (1 - .6 * s ** 2) - .1 * v
    c = k.Cloth(); c.add(UV, T, X, bend=4e-4); e = np.flatnonzero(np.abs(np.abs(s) - 1) < h * .8 / hw); ve = v[e]; sd = np.sign(s[e]); a = np.where(sd[:, None] < 0, p0, p1) + np.stack([0 * ve, -.07 * np.sin(ve * np.pi * folds), -.30 * ve], 1); c.pin(e, X[e], a, 0, 30); tp = np.flatnonzero((v < h * .3 / Hh) & (np.abs(s) < .98)); c.pin(tp)
    t = time.time(); R = c.run(frames=frames, thick=.045, self_every=3, damp=2.0)[0]; print(name, len(UV), '点', round(time.time() - t, 1), 's', flush=True); np.savez(f'{k.WORK}/cloth_{name}.npz', X=R, T=T, UV=UV, W=Wb, H=np.array([Hh, Hh]))
SET = {
    '黑幕_左': lambda n: drape(n, -9.3, -4.75, 3.55, 11.8, (4.85, 4.95), [((-8.45, 3.45, 4.75), 7.2, 8.9, .28, 5, 85)], ratio=2.2, pitch=.38, seed=3, train=(-9.5, -8.15, 3.2, 60, 110), pleat=1.0, deep=.20, hem=dict(big=.12, notch=4, dep=.5)),
    '白幕_左': lambda n: drape(n, -9.4, -3.6, 4.5, 11.8, (5.59, 5.65), [((-7.75, 4.45, 4.75), 7.4, 9.0, .50, 5, 85)], ratio=1.95, pitch=.27, seed=5, train=(-9.0, -6.35, 4.2, 60, 115), lay=(.05, .85, -.40, .62), h=.07, thick=.04, bend=1.6e-4, pleat=1.0, deep=.15, hem=dict(big=.16, notch=5, dep=.4)),
    '后幕_左': lambda n: drape(n, -8.4, -3.0, 6.6, 12.6, (5.9, 6.0), [((-7.0, 6.6, 5.7), 7.2, 9.7, .32, 5, 85)], ratio=1.9, pitch=.38, seed=8, train=(-10.4, -8.8, 6.4, 60, 110), hem=dict(big=.3, notch=8, dep=.8)),
    '黑幕_右': lambda n: drape(n, 9.3, 5.25, 3.55, 11.8, (4.65, 4.75), [((8.45, 3.45, 4.55), 7.4, 9.0, .28, 5, 85)], ratio=2.25, pitch=.38, seed=13, train=(9.5, 8.05, 3.2, 60, 110), pleat=1.0, deep=.20, hem=dict(big=.12, notch=4, dep=.5)),
    '白幕_右': lambda n: drape(n, 9.0, 2.7, 4.7, 11.8, (7.05, 6.52), [((6.75, 4.6, 6.05), 6.2, 8.6, .34, 5, 85)], ratio=1.95, pitch=.27, seed=16, train=(9.35, 6.55, 4.5, 60, 115), lay=(-.05, -.60, -.30, .42), h=.07, thick=.04, bend=1.6e-4, pleat=1.0, deep=.15, hem=dict(big=.16, notch=5, dep=.4)),
    '后幕_右': lambda n: drape(n, 8.8, 4.6, 7.2, 12.6, (4.9, 5.1), [((8.3, 7.2, 4.6), 8.1, 9.0, .40, 5, 85)], ratio=1.9, pitch=.38, seed=18, train=(10.0, 8.1, 7.0, 60, 110), hem=dict(big=.3, notch=8, dep=.8)),
    '楣幕_左1': lambda n: swag(n, (-6.5, 3.15, 10.9), (-3.0, 3.15, 11.5), 1.35, seed=21), '楣幕_左2': lambda n: swag(n, (-8.3, 3.15, 9.7), (-6.5, 3.15, 10.7), .75, seed=22),
    '楣幕_右1': lambda n: swag(n, (3.4, 3.15, 11.5), (6.5, 3.15, 10.8), 1.45, seed=23), '楣幕_右2': lambda n: swag(n, (6.5, 3.15, 10.6), (8.3, 3.15, 9.7), .75, seed=24),
}
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 1: SET[a[0]](a[0])
    else:
        todo = a or list(SET); run = []
        while todo or run:
            while todo and len(run) < 4: run.append(subprocess.Popen([sys.executable, __file__, todo.pop(0)]))
            run = [p for p in run if p.poll() is None]; time.sleep(.2)
