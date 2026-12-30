"""两只脚下一步落在哪，一格一格算好，写给 taper/hero/soles.gd。

走在石阶上，腿要照真的石面重摆：得先知道这一步还有几格踩下去、踩在哪儿，才能一开始就往那一级上迈。
出 taper/hero/data/soles.bin.gz，跟 poses.bin.gz 一格对一格，一格四个小数（小端 float32）：
    右脚还有几格踩下去、踩在身前几米，左脚还有几格、几米
0 和负的 = 这会儿正踩着，还要再踩几格；NEVER = 看不到它什么时候踩。都照平地算，身前是正的，量的是脚掌（toe 那根骨头的头）。
pick_moves.py 写完动作自己会叫它，平时不用单跑。"""
import gzip
import json
from array import array
from pathlib import Path
from statistics import median

NEVER = 99
LOW = 0.014             # 脚跟、脚掌、脚尖哪一点离地不到这么高
STILL = 0.0075          # 一格在地上又挪不到这么远，就算踩着
APART = 0.04            # 踩着踩着挪开这么远，算另踩了一处
GO = {"walk": 1, "run": 2}          # 一段放完接哪儿（loco.json 的 after）：归走的接着走，归跑的接着跑，别的都当站住


def turn(q, v):
    x, y, z, w = q
    a, b, c = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * a + y * c - z * b, v[1] + w * b + z * a - x * c, v[2] + w * c + x * b - y * a)


def mul(p, q):
    a, b, c, d = p
    x, y, z, w = q
    return (d * x + a * w + b * z - c * y, d * y - a * z + b * w + c * x, d * z + a * y - b * x + c * w, d * w - a * x - b * y - c * z)


def feet(row, bones, parents, side):
    """这一格里踝骨、脚掌各在哪、朝哪。"""
    at, way, b, up = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), bones.index("toe_" + side), []
    while b >= 0:
        up.append(b)
        b = parents[b]
    for b in reversed(up):
        p = turn(way, row[b * 7:b * 7 + 3])
        ankle = (at, way)
        at, way = (at[0] + p[0], at[1] + p[1], at[2] + p[2]), mul(way, tuple(row[b * 7 + 3:b * 7 + 7]))
    return ankle, (at, way)


class Sole:
    """脚底三个点：跟、掌、尖。脚跟、脚尖在骨头的哪儿，照两脚放平站着的那一格量。"""

    def __init__(self, flat):
        (a, qa), (b, qb) = flat
        d = (b[0] - a[0], 0.0, b[2] - a[2])
        n = (d[0] ** 2 + d[2] ** 2) ** 0.5
        d = (d[0] / n, 0.0, d[2] / n)
        back = lambda q, v: turn((-q[0], -q[1], -q[2], q[3]), v)
        self.heel = back(qa, (-0.05 * d[0], -a[1], -0.05 * d[2]))
        self.ball = back(qa, (b[0] - a[0], -a[1], b[2] - a[2]))
        self.tip = back(qb, (0.08 * d[0], -b[1], 0.08 * d[2]))
        self.long = n + 0.05

    def points(self, pose):
        (a, qa), (b, qb) = pose
        put = lambda o, v: (o[0] + v[0], o[1] + v[1], o[2] + v[2])
        return put(a, turn(qa, self.heel)), put(a, turn(qa, self.ball)), put(b, turn(qb, self.tip))


def stances(sole, poses, x):
    """[从, 到, 脚掌踩在哪]，x = 每一格人走到哪。"""
    pts = [[(p[0] + x[t], p[1], p[2]) for p in sole.points(q)] for t, q in enumerate(poses)]
    n, on, spot = len(pts), [], []
    gone = lambda s, t, k: ((pts[s][k][0] - pts[t][k][0]) ** 2 + (pts[s][k][2] - pts[t][k][2]) ** 2) ** 0.5
    for t in range(n):
        near = [s for s in (t - 1, t + 1) if 0 <= s < n]
        on.append(any(pts[t][k][1] < LOW and (not near or min(gone(s, t, k) for s in near) < STILL) for k in range(3)))
        h, b = pts[t][0], pts[t][1]
        d = ((b[0] - h[0]) ** 2 + (b[2] - h[2]) ** 2) ** 0.5
        up = b[1] - h[1] > 0.01 * sole.long                       # 脚尖翘着、只有脚跟着地：放平了脚掌会在哪
        spot.append(h[0] + (b[0] - h[0]) / max(d, 1e-6) * sole.long if up else b[0])
    runs, t = [], 0
    while t < n:
        if on[t]:
            e = t
            while e + 1 < n and (on[e + 1] or (e + 2 < n and on[e + 2]) or (e + 3 < n and on[e + 3])):
                e += 1
            runs.append((t, e))
            t = e
        t += 1
    out = []
    for a, e in runs:
        while a <= e:
            b = a
            while b < e and abs(spot[b + 1] - median(spot[a:b + 1])) < APART:
                b += 1
            if b - a >= (2 if n > 8 else 1):
                out.append((a, b, median(spot[a:b + 1])))
            a = b + 1
    return out


def table(poses, floats, bones, parents, clips, loco):
    """poses = 整份动作数据（bytes），clips = moves.json 里的段。返回整份 bytes。"""
    d = array("f")
    d.frombytes(poses)
    total = len(d) // floats
    out = array("f", [NEVER, 0.0, NEVER, 0.0] * total)
    base = clips["loco"]["start"]
    row = lambda f: d[f * floats:f * floats + floats]
    names = [c[0] for c in loco["clips"]]
    stand = base + int(loco["clips"][names.index("idle")][1])
    sole = {s: Sole(feet(row(stand), bones, parents, s)) for s in "RL"}

    def label(at, x, loop):
        """一段里每一格：[右 (几格, 几米)，左 (几格, 几米)]，没有 = None。"""
        n = len(x)
        laps = 3 if loop else 1
        lap = x[-1] + (x[-1] - x[-2]) if loop and n > 1 else 0.0
        xs = [v + lap * k for k in range(laps) for v in x]
        got = []
        for s in "RL":
            one = [feet(row(at + t), bones, parents, s) for t in range(n)]
            seg = stances(sole[s], one * laps, xs)
            mine = []
            for t in range(n):
                u = t + (n if loop else 0)
                hit = next((q for q in seg if q[1] >= u), None)
                mine.append(None if hit is None else (hit[0] - u if hit[0] > u else u - hit[1], hit[2] - xs[u]))
            got.append(mine)
        return [list(p) for p in zip(*got)]

    # 走跑跳闪：一小段一小段算，放完接哪一段照表里的来
    adv, lab = loco["adv"], [None] * len(loco["adv"])
    for nm, a, n, loop, *_ in loco["clips"]:
        a, n = int(a), int(n)
        x, at = [], 0.0
        for k in range(n):
            at += adv[a + k] if k > 0 else 0.0
            x.append(at)
        lab[a:a + n] = label(base + a, x, bool(loop))
    for i, (nm, a, n, loop, kind, *_) in list(enumerate(loco["clips"])) * 2:              # 头一遍接的那段自己还没算完，再来一遍
        e = loco["after"][i][GO.get(kind, 0)]
        half = loco["after"][i][0] & 1
        if half:
            e = loco["after"][i][0]
        if loop or kind == "air":
            continue
        a, n, to, flip = int(a), int(n), e >> 1, e & 1            # 转到一半的，下一格画面左右一翻，左右脚对调
        for t in range(n - 1, -1, -1):
            for f in (0, 1):
                last = t == n - 1
                now, nxt = lab[a + t][f], lab[to][1 - f if flip else f] if last else lab[a + t + 1][f]
                go = adv[to] if last else adv[a + t + 1]
                if nxt is None:
                    continue
                if now is None or now[0] > 0 and now[0] > nxt[0] + 1:
                    x = (-1 if flip and last else 1) * (go + nxt[1])
                    lab[a + t][f] = (max(nxt[0], 0) + 1, x)
                elif now[0] <= 0 and nxt[0] <= 0 and (t < n - 1 or abs((-1 if flip else 1) * (go + nxt[1]) - now[1]) < APART):
                    lab[a + t][f] = (max(nxt[0] - 1, -NEVER), now[1])                    # 踩到这一段放完还没抬，接着数下一段的
    put = lambda f, two: [out.__setitem__(f * 4 + k * 2 + j, float(v)) for k, q in enumerate(two) if q is not None for j, v in enumerate(q)]
    for nm, c in clips.items():
        a, n = c["start"], c["n"]
        if nm in ("loco", "loco_back"):
            for t in range(n):
                put(a + t, lab[t])
        else:
            x = [float(v) for v in c.get("adv") or [0.0] * n]
            for t, two in enumerate(label(a, x, False)):
                put(a + t, [q if q is None or q[0] > 0 or q[0] > t - n + 1 else (-NEVER, q[1]) for q in two])         # 踩到这一招放完的，后头就站着了
    return out.tobytes()


def write(out: Path) -> None:
    """out = taper/hero/data：照那里头的动作重出一份。"""
    m = json.loads((out / "moves.json").read_text("utf-8"))
    loco = json.loads((out / "loco.json").read_text("utf-8"))
    body = table(gzip.decompress((out / "poses.bin.gz").read_bytes()), m["floats"], m["bones"], m["parents"], m["clips"], loco)
    (out / "soles.bin.gz").write_bytes(gzip.compress(body, 9, mtime=0))


if __name__ == "__main__":
    write(Path(__file__).resolve().parents[2] / "taper/hero/data")
