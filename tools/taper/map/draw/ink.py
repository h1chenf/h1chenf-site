"""墨：一间一间先算好“这间还没走过的时候，它那片墨多久洇到周围每个地方”。

游戏里照没走过的房间取最小的那个（ui/map/ink.gdshader），跟整块一起算的一样，所以走到哪儿都不用现算。
python3 ink.py [v w k]，一张画十来秒，写进 WORK。
"""
import pickle
import sys
import time

from kit import *
from layout import *

# 淡墨的种子；一般洇多远、浮动多少；离房间多近就走慢；细处缩多少；拐角磨多圆
HOW = {"k": (88, (22, 40), 16, 1.0, 60), "v": (88, (22, 40), 16, 1.0, 60), "w": (188, (15, 26), 9, 0.8, 30)}


def bend(g, page, step=7.0):
    """房间的交界弯一弯，不走直线。几间用的是同一个弯法，接得上"""
    f, big = (0.5, 0.27) if page == "w" else (1.0, 1.0)
    rg = np.random.default_rng(5)
    wave = np.array([(rg.uniform(0.7, 1.3) * 2 * np.pi / (l * f), rg.uniform(0.7, 1.3) * 2 * np.pi / (l * f), *rg.uniform(0, 6.28, 4), a * big) for l, a in ((230, 13), (150, 10), (96, 7), (58, 4.5), (37, 3))])
    out = []
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        n = max(12, int(q.exterior.length / (step * f)))
        a = np.array([q.exterior.interpolate(i / n, normalized=True).coords[0] for i in range(n)])
        x, y = a[:, 0], a[:, 1]
        dx = sum(w[6] * np.sin(x * w[0] * 0.6 + y * w[1] + w[2]) * np.cos(y * w[1] * 0.3 + w[3]) for w in wave)
        dy = sum(w[6] * np.sin(y * w[0] * 0.6 + x * w[1] + w[4]) * np.cos(x * w[1] * 0.3 + w[5]) for w in wave)
        out.append(Polygon(np.column_stack([x + dx, y + dy])).buffer(0))
    return unary_union(out)


def fields(page):
    s = S(1.0)
    seed, far_, tight, f, r = HOW[page]
    always, rooms = PAGE[page]
    fast = speed(s.sh, 1.0, 2, 0.85, 3.2, 80 * f)
    kp = s.fill(unary_union(KEEP[page]).buffer(26 * f).buffer(-26 * f))
    slow = fast * np.where(kp > 0.5, 4.0, 1 + 3.0 * np.exp(-(s.edt(1 - kp) / tight)**2))
    reach = far_[0] + far_[1] * s.sm((260 * f, 260 * f), 5, 3)
    near = 125 if page == "w" else 300
    joined = lambda *g: unary_union([always, *g]).buffer(r).buffer(-r)      # 跟一直在的那一大块接上，拐角磨圆
    bent = {o: bend(g, page).buffer(6) for o, g in rooms.items()}
    src = {"S": always.buffer(-26 * f).buffer(26 * f)}
    for o in rooms:
        src[o] = joined(bent[o])
    for a, b in PAIR[page]:
        src[a + "+" + b] = joined(bent[a], bent[b])
    out = {}
    for o, g in src.items():
        around = box(-200, -100, 2300, 1400) if o == "S" else unary_union([bent[x] for x in o.split("+")]).buffer(near)
        T = soak(s.fill(g.intersection(around.envelope.buffer(60))), slow, 3)
        for who, p, wide in ARMS[page]:
            if who == o:
                T = np.minimum(T, soak(s.fill(LineString(p).buffer(wide)), fast * 1.7, 2))
        out[o] = np.sqrt(np.clip(nd.gaussian_filter(np.minimum(T, 4000.0), 0.7) / reach / 4, 0, 1)).astype(F)
    for o in out:                                                           # 跟一直在的那块一样的地方不存
        if o != "S":
            m = nd.gaussian_filter(s.fill(unary_union([bent[x] for x in o.split("+")]).buffer(near)), 20)
            out[o] = 1 - (1 - np.where(out[o] >= out["S"] - 0.004, 1.0, out[o])) * (m > 0.5)
    for a, b in PAIR[page]:                                                 # 只留拐角补的那一小块
        o = a + "+" + b
        out[o] = np.where(out[o] < np.minimum(np.minimum(out[a], out[b]), out["S"]) - 0.012, out[o], 1.0)
    mist = st(0.20, 0.80, smooth(s.sh, (520, 170), seed, 5, 0.58))
    wash = washes(s, WASH[page], 9, 21, speed(s.sh, 1.0, 4, 0.55, 3.0, 120), (120, 300), (0.08, 0.17))
    mist = np.clip(mist * 0.75 + wash * 0.62 + 0.02, 0, 1) * (1 + fib(s.sh, 1.0, 2) * 0.03)
    sd = 177 if page == "w" else 77
    far = np.clip(0.5 + s.sm((420, 190), sd, 4) * 0.9 + s.sm((150, 60), sd + 1, 3) * 0.2, 0, 1)
    return dict(a=out, mist=mist.astype(F), far=far.astype(F))


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    for page in sys.argv[1:] or "kvw":
        t = time.time()
        pickle.dump(fields(page), open(f"{WORK}/ink_{page}.pkl", "wb"))
        print("墨", page, round(time.time() - t, 1), "秒")
