"""镜头怎么跟着人走：人一直往屏幕右边跑，路拐弯的时候镜头绕着人转过去。
出图、挑哪些面看得见、游戏里跟拍，用的都是这一份。
用法：follow.py 存 镜头.json      每 0.5 米一个点，给游戏里用
      follow.py 查              一米一米地看：人在不在画面当中、有没有被挡住，镜头会不会扎进石头里、转得急不急。
                               开头几米镜头不动，人从左边跑进来，不算"""
import json, sys, numpy as np
import plan as p
from kit import A, unit
import kit as k
# 走到哪一段的几成：(镜头在人的哪边, 看出去的方向)。一米 72 像素左右，和前几间一样大
SHOTS = [('石台', 0.0, (9.8, 1.2, 2.5), (-1, .03, .13)), ('石台', .30, (9.8, .8, 2.5), (-1, .06, .13)), ('石台', .43, (8.2, -1.6, 2.6), (-1, .27, .09)), ('石台', .58, (5.9, -4.2, 2.6), (-.76, .66, .05)), ('石台', .72, (5.2, -5.6, 2.8), (-.62, .80, .03)), ('石台', .84, (3.7, -6.8, 3.0), (-.42, .90, .0)), ('石台', .97, (.6, -7.8, 3.6), (-.02, 1, -.06)),
         ('长阶', .15, (-4.6, -7.0, 4.6), (.52, .86, -.14)), ('长阶', .30, (-7.6, -4.2, 5.2), (.88, .48, -.19)), ('长阶', .46, (-9.0, -1.0, 5.6), (1, .10, -.22)), ('长阶', .74, (-9.0, -1.0, 5.6), (1, .10, -.22)), ('长阶', .96, (-7.4, -5.6, 5.7), (.80, .60, -.22)),
         ('转角', .5, (-1.4, -9.3, 5.7), (.12, 1, -.25)), ('陡阶', .08, (5.4, -7.2, 5.8), (-.64, .77, -.25)), ('陡阶', .34, (8.6, -1.8, 6.0), (-1, .18, -.25)), ('陡阶', .80, (8.6, .6, 6.2), (-1, .02, -.27)), ('小露台', .5, (8.4, -3.4, 5.4), (-1, .34, -.20)),
         ('窄桥', .10, (4.6, -7.6, 6.2), (-.50, .86, -.30)), ('窄桥', .85, (3.6, -8.2, 6.0), (-.38, .92, -.28)), ('圆台', .40, (5.4, -5.8, 4.0), (-.62, .78, -.15)), ('圆台', 1.0, (4.8, -7.2, 3.2), (-.52, .86, -.08))]

OPEN = (8.0, 17.0)                               # 走到第几米离开开头那个镜头、第几米跟上


def path(step=.5):
    """(人的脚, 镜头, 看出去的方向, 第几段)，沿路每隔 step 米一个。"""
    C, I = p.route(step); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; e = np.linspace(0, q[-1], round(q[-1] / step) + 1); I = I[np.minimum(np.searchsorted(q, e), len(I) - 1)]; C = np.stack([np.interp(e, q, C[:, i]) for i in range(3)], -1); q = e; names = [n for n, _ in p.ROUTE]; span = {n: (q[I == i].min(), q[I == i].max()) for i, n in enumerate(names)}; at = np.array([span[n][0] + t * (span[n][1] - span[n][0]) for n, t, _, _ in SHOTS]); D = np.array([d for _, _, d, _ in SHOTS], float); L = np.array([unit(A(*l)) for _, _, _, l in SHOTS])
    f = np.linspace(-6, 6, 25); w = np.exp(-(f / 2.6) ** 2 / 2); w /= w.sum()                       # 前后六米抹匀：镜头转弯不顿
    def smooth(T): return sum(w_ * np.stack([np.interp(q + s, at, T[:, i]) for i in range(3)], -1) for s, w_ in zip(f, w))
    h = np.stack([np.interp(q + s, q, C[:, 2]) for s in np.linspace(-1.2, 1.2, 9)]).mean(0); foot = np.c_[C[:, :2], h]; t = k.ss(*OPEN, q)[:, None]; return C, p.CAM * (1 - t) + (foot + smooth(D)) * t, unit(p.FWD * (1 - t) + unit(smooth(L)) * t), I      # 开头停在概念图那个角度，人跑进画面以后再跟上去


if __name__ == '__main__' and sys.argv[1:2] == ['存']:
    C, E, L, I = path(); json.dump(dict(step=.5, names=[n for n, _ in p.ROUTE], part=I.tolist(), foot=C.round(3).tolist(), eye=E.round(3).tolist(), look=L.round(4).tolist()), open(sys.argv[2], 'w'), ensure_ascii=False); print(len(C), '个点，全长', round(.5 * len(C)), '米')


def check():
    """人身上取十五个点，从镜头往那儿看，挡住几成；再从镜头往四面八方看，最近的东西离多远、占多大一片画面。"""
    import check as c
    S = c.world()[0]; C, E, L, I = path(1.0); f = lambda o, d: S.run(np.asarray(o, np.float32).copy(), np.asarray(d, np.float32).copy(), output=1); wide, bad = p.W / 2 / p.F, 0
    x, y = (q.ravel() for q in np.meshgrid(np.linspace(-1, 1, 48), np.linspace(-1, 1, 28))); ball = np.random.default_rng(1).normal(0, 1, (400, 3)); ball /= np.linalg.norm(ball, axis=1)[:, None]
    for i, (a, e, l) in enumerate(zip(C, E, L)):
        r = unit(np.cross(l, [0, 0, 1])); u = np.cross(r, l); q = (a + A(0, 0, .9) - e); z = q @ l; sx, sy = q @ r / z / wide, q @ u / z / wide * p.W / p.H; body = np.array([a + A(0, 0, h) + r * s for h in (.2, .55, .9, 1.25, 1.6) for s in (-.18, 0, .18)]) - e; n = np.linalg.norm(body, axis=1); h = f(np.tile(e, (15, 1)), body / n[:, None]); see = np.mean((h['geomID'] < 0) | (h['tfar'] > n - .15))
        h = f(np.tile(e, (400, 1)), ball); near = np.where(h['geomID'] < 0, 99, h['tfar']).min(); d = l + r * (x * wide)[:, None] + u * (y * wide * p.H / p.W)[:, None]; h = f(np.tile(e, (len(d), 1)), d / np.linalg.norm(d, axis=1)[:, None]); block = np.mean((h['geomID'] >= 0) & (h['tfar'] < .55 * n.mean()))
        go, turn = (np.linalg.norm(e - E[i - 1]), np.degrees(np.arccos(np.clip(l @ L[i - 1], -1, 1)))) if i else (0, 0)
        w = [] if i < OPEN[0] + 2 else [t for t, m in ((f'只露 {see:.0%}', see < .4), (f'人偏到 {sx:+.2f}', abs(sx) > .42), (f'人高低 {sy:+.2f}', abs(sy) > .7), (f'离东西 {near:.1f} 米', near < .5), (f'近处挡了 {block:.0%} 画面', block > .22), (f'镜头一米走了 {go:.1f} 米', go > 2.6), (f'一米转了 {turn:.0f} 度', turn > 16)) if m]; bad += bool(w)
        if w or i % 10 == 0: print(f'{i:4d} 米 {p.ROUTE[I[i]][0]}\t露 {see:.0%} 在 ({sx:+.2f}, {sy:+.2f}) 远 {n.mean():.1f}' + ('   ← ' + '；'.join(w) if w else ''))
    print('有毛病的', bad, '处，一共', len(C), '米')


if __name__ == '__main__' and sys.argv[1:2] == ['查']: check()
