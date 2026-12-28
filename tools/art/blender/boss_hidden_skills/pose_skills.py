"""二十个技能的分镜要用的新姿势，接在 boss_moves 的两本姿势册后面（同一种存法，boards 里照名字拿）。

    python pose_skills.py            # 全摆一遍，四个进程；存进 pose/hidden.npz、pose/hero.npz
    python pose_skills.py 掌 扫腿    # 只重摆这几个
    python pose_skills.py --sheet    # 只把摆好的拼成一张看

BOSS 的写在 X 里，主角的写在 Y 里。写法照 boss_moves/pose_hidden.py，多认三样：
  wind=(x, y, z)   布往哪边飘（米每二次方秒，重力是 9.8）
  curl=0..1        左手手指弯多少（1 是攥紧）
  freeR=(…)        右手也空着（配 rw=0），写法和 free 一样
  at=(腕, 指尖, 掌心)   左手直接写在世界里的哪儿（米，人站在原点、朝 x），比照胸口写准
  hold=(x, y, z)   握剑的手离胯多远（世界方向），代替 grip
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.environ.get("TAPER_MOVES", os.path.join(HERE, "..", "boss_moves"))]
import where  # noqa: E402

os.environ.setdefault("TAPER_ANIM", where.ANIM)
os.environ.setdefault("HB_RIG", where.DATA + "hidden/绑骨.npz")
os.environ.setdefault("HB_PACK", where.DATA + "hidden")
sys.path[:0] = [where.HIDDEN, where.ANIM, where.HERE]
import stage as HS  # noqa: E402    boss_hidden 里那个；boss_moves 也有个 stage，所以要抢在 pose_hero 前头
import pose_hero as PH  # noqa: E402
from score import wheel  # noqa: E402

A = PH.A
X, Y = {}, {}


def add(book, name, R, L, /, blade=None, free=None, freeR=None, wind=None, curl=None, at=None, hold=None, **k):
    book[name] = (R, L, blade, free, freeR, wind, curl, at, hold, k)


FIST = ((.22, .22, -.16), (.8, -.2, .3), (0, -.5, -.8))           # 左拳收在肋前
DOWN = ((-.10, .32, -.34), (-.35, .2, -.9), (0, -1, 0))           # 左手甩在后腰斜下方

# ---------------------------------------------------------------- 满壳的自己
# 1 拖火
add(X, "拖跑", (.46, -.10, 0), A(-44, 4, 66, 40), yaw=-22, lean=36, pel=(.08, 0, .70), torso=(12, 0, -24), look=(0, 0, 1),
    hold=(-.36, -.34, .02), th=219, n=wheel(10), lw=0, free=((.34, .20, -.24), (.8, -.2, -.3), (0, -.5, -.8)), wind=(-15, 0, 2))
add(X, "高撩", (.46, -.12, -6), (-.46, .14, 36), yaw=34, lean=8, pel=(.10, 0, .74), torso=(-10, 0, 26), look=(0, 10, 1),
    grip=(.46, .00, .22), th=66, n=wheel(-12), lw=0, free=DOWN, wind=(-6, 0, 4))
add(X, "扑斩", A(-34, 6, 44, 50), A(62, 8, 92, 40), yaw=-20, lean=34, pel=(0, 0, 1.0), torso=(12, 0, -20), look=(0, -8, 1),
    grip=(.14, -.30, .24), th=146, n=wheel(14), lw=1, wind=(-16, 0, 4))
# 2 等剑落
add(X, "抛剑", (-.34, -.14, -34), (.28, .12, -4), yaw=-24, lean=6, pel=(-.04, 0, .82), torso=(-6, 0, -10), look=(0, 0, 1), rw=0, lw=0,
    grip=(.1, -.3, .3), th=90, n=wheel(), freeR=((.14, -.26, .46), (.2, -.1, 1), (1, 0, .1)), free=FIST, wind=(0, 0, 3))
add(X, "掌", (-.58, -.14, -34), (.46, .10, 0), yaw=-42, lean=24, pel=(.10, 0, .68), torso=(8, 0, -20), look=(0, 0, 1), rw=0, lw=0,
    grip=(-.1, -.3, -.3), th=200, n=wheel(), at=((.94, -.04, 1.20), (-.1, 0, 1), (1, 0, .1)), curl=.1, freeR=((-.10, -.30, -.26), (-.4, -.1, -.9), (0, 1, 0)), wind=(-10, 0, 1))
add(X, "肘", (.46, -.10, -4), (-.42, .14, 34), yaw=42, lean=22, pel=(.12, 0, .68), torso=(8, 0, 22), look=(0, 0, 1), rw=0, lw=0,
    grip=(-.1, -.3, -.3), th=200, n=wheel(), freeR=((.20, -.02, .10), (-.7, .6, .2), (0, 0, -1)), free=DOWN, wind=(-8, 0, 1))
add(X, "膝撞", A(98, 2, 118, 30), (-.10, .10, 14), yaw=22, lean=-6, pel=(.10, 0, .93), torso=(16, 0, 10), look=(0, -6, 1), rw=0, lw=0,
    grip=(-.1, -.3, -.3), th=200, n=wheel(), freeR=((.34, -.20, -.12), (.6, .3, -.7), (0, .5, -.8)), free=((.36, .16, -.10), (.6, -.3, -.7), (0, -.5, -.8)), wind=(-9, 0, 2))
add(X, "接剑", (-.40, -.14, -34), (.32, .12, -4), yaw=-30, lean=14, pel=(-.06, 0, .74), torso=(2, 0, -22), look=(0, 0, 1),
    grip=(.02, -.26, .26), th=112, n=wheel(12), lw=0, free=FIST, wind=(-3, 0, 0))
add(X, "劈到底", (.50, -.12, -6), (-.52, .14, 36), yaw=24, lean=44, pel=(.12, 0, .58), torso=(20, 0, 14), look=(0, 0, 1),
    grip=(.48, .02, -.28), th=-34, n=wheel(8), lw=1, wind=(-9, 0, 8))
# 3 攥刀
add(X, "攥", (-.54, -.14, -36), (.38, .12, -4), yaw=-50, lean=20, pel=(-.06, 0, .69), torso=(8, 0, -20), look=(0, 0, 1),
    grip=(-.20, -.32, -.22), th=212, n=wheel(12), lw=0, at=((.60, .05, .90), (.10, -.93, -.35), (0, .30, -.95)), curl=.9, wind=(-4, 0, 0))
add(X, "拖人", (.40, -.10, 0), A(-46, 4, 62, 40), yaw=-30, lean=50, pel=(.04, 0, .64), torso=(18, 0, -18), look=(0, 6, 1),
    grip=(-.30, -.32, -.18), th=196, n=wheel(14), lw=0, at=((.92, -.10, .42), (.6, 0, -.8), (.75, 0, -.66)), curl=.7, wind=(-17, 0, 1))
add(X, "甩出去", (-.46, -.14, -30), (.44, .12, 0), yaw=-20, lean=12, pel=(.02, 0, .74), torso=(-6, 0, -6), look=(0, 14, 1),
    grip=(-.26, -.34, -.20), th=206, n=wheel(12), lw=0, at=((.70, -.02, 1.60), (.75, 0, .66), (.6, 0, -.8)), curl=.2, wind=(-6, 0, 3))
# 4 滚环 / 5 抽环成鞭
add(X, "踹", A(96, 2, 14, 24), (-.06, .10, 34), yaw=30, lean=-24, pel=(-.06, 0, .90), torso=(10, 0, 6), look=(0, 0, 1),
    grip=(-.12, -.34, -.22), th=212, n=wheel(14), lw=0, free=((.18, .30, -.04), (.6, .4, .5), (.3, 0, -1)), wind=(-6, 0, 1))
add(X, "低扫鞭", (-.60, -.14, -30), (.42, .12, 0), yaw=-34, lean=34, pel=(-.04, 0, .56), torso=(18, 0, -18), look=(0, 0, 1),
    grip=(-.26, -.32, -.20), th=206, n=wheel(14), lw=0, at=((.82, -.10, .62), (1, 0, -.25), (0, .3, -1)), curl=.9, wind=(-9, 0, 1))
add(X, "扬鞭", (-.34, -.14, -36), (.30, .12, -4), yaw=-52, lean=2, pel=(-.06, 0, .80), torso=(-6, 0, -20), look=(0, 0, 1),
    grip=(.02, -.34, -.34), th=-64, n=wheel(8), lw=0, at=((-.30, -.10, 1.92), (-.5, 0, .86), (-.86, 0, -.5)), curl=.9, wind=(4, 0, 1))
# 6 倒影三落
add(X, "倒扎", A(-12, 6, 26, 60), A(16, 8, 66, 60), yaw=0, flip=158, lean=0, pel=(0, 0, 3.2), torso=(-10, 0, 0), look=(0, 0, .2),
    grip=(.16, -.05, .40), th=-80, n=wheel(4), lw=1, wind=(0, 0, 22))
add(X, "扎地", (-.42, -.14, -20), (.30, .12, -6), yaw=-20, lean=28, pel=(-.08, 0, .48), torso=(18, 0, 0), look=(0, 0, 1),
    hold=(.44, -.08, .42), th=-74, n=wheel(4), lw=1, wind=(0, 0, 14))
add(X, "起跳", (-.10, -.12, -10), (.22, .12, 0), yaw=-14, lean=40, pel=(-.06, 0, .46), torso=(20, 0, 0), look=(0, 30, 1),
    grip=(-.28, -.32, -.16), th=204, n=wheel(12), lw=0, free=((.18, .30, -.34), (.3, .2, -.9), (0, -1, 0)), wind=(0, 0, -6))
# 7 短打（反手剑：rev=180，剑身贴着小臂）
add(X, "剑首", (.46, -.10, -2), (-.44, .14, 34), yaw=36, lean=22, pel=(.12, 0, .70), torso=(8, 0, 18), look=(0, 0, 1),
    hold=(.70, -.12, .46), th=190, n=wheel(10), rev=180, lw=0, free=FIST, wind=(-8, 0, 1))
add(X, "扫腿", (.90, -.06, 8), (-.12, .16, 40), yaw=10, lean=34, pel=(-.10, 0, .40), torso=(20, 0, -10), look=(0, 0, 1),
    grip=(-.10, -.34, -.10), th=26, n=wheel(20), rev=180, lw=0, free=((.10, .32, -.34), (.3, .4, -.9), (0, -1, 0)), wind=(-10, 0, 3))
add(X, "反手撩", (.48, -.12, -6), (-.46, .14, 36), yaw=30, lean=10, pel=(.10, 0, .74), torso=(-8, 0, 28), look=(0, 6, 1),
    hold=(.52, -.12, .66), th=38, n=wheel(-10), rev=180, lw=0, free=DOWN, wind=(-6, 0, 5))
# 8 抛披风
add(X, "甩披风", (-.44, -.14, -30), (.40, .12, 0), yaw=8, lean=12, pel=(.02, 0, .76), torso=(4, 0, 22), look=(0, 0, 1),
    grip=(-.22, -.34, -.24), th=208, n=wheel(12), lw=0, free=((.46, -.02, .22), (.8, -.5, .3), (.2, -.6, -.7)), curl=.3, wind=(-3, 0, 1))
# 9 倒柱
add(X, "横断", (.44, -.12, -6), (-.50, .14, 40), yaw=46, lean=24, pel=(.10, 0, .66), torso=(10, 0, 34), look=(0, 4, 1),
    grip=(.36, .26, .02), th=8, n=wheel(30), lw=1, wind=(-5, 0, 2))
# 10 抡火
add(X, "拖抡", (.36, -.12, -4), (-.42, .14, 36), yaw=-40, lean=30, pel=(.02, 0, .70), torso=(10, 0, -34), look=(0, 0, 1),
    hold=(-.46, -.30, .12), th=212, n=wheel(8), lw=0, free=((.32, .22, -.18), (.8, -.2, -.2), (0, -.5, -.8)), wind=(0, 0, 4))
add(X, "抡顶", (.30, -.12, -4), (-.40, .14, 34), yaw=-26, lean=16, pel=(.0, 0, .76), torso=(0, 0, -24), look=(0, 0, 1),
    grip=(.02, -.24, .28), th=112, n=wheel(8), lw=1, wind=(-4, 0, 3))
add(X, "抡前", (.50, -.12, -4), (-.46, .14, 36), yaw=20, lean=30, pel=(.10, 0, .66), torso=(10, 0, 14), look=(0, 0, 1),
    grip=(.48, .00, .04), th=24, n=wheel(8), lw=1, wind=(-10, 0, 3))
# 后十个
add(X, "捏线", (-.30, -.14, -30), (.26, .12, 0), yaw=-30, lean=2, pel=(-.02, 0, .86), torso=(-2, 0, -14), look=(0, 4, 1),
    grip=(.02, -.34, -.38), th=-60, n=wheel(8), lw=0, at=((.58, -.06, 1.50), (.95, -.1, .15), (0, -.8, -.6)), curl=.62)
add(X, "抡线", (-.50, -.14, -34), (.40, .12, 0), yaw=-26, lean=22, pel=(.02, 0, .68), torso=(10, 0, -8), look=(0, 0, 1),
    grip=(-.18, -.34, -.24), th=208, n=wheel(12), lw=0, at=((.80, -.08, .92), (1, 0, -.2), (0, -.4, -.9)), curl=.8, wind=(-6, 0, 1))
add(X, "画", (-.26, -.14, -30), (.26, .12, 0), yaw=20, lean=6, pel=(.02, 0, .84), torso=(0, 0, 18), look=(0, 8, 1),
    grip=(.44, -.02, .16), th=34, n=wheel(10), lw=0, free=((.02, .32, -.36), (.1, .1, -1), (0, -1, 0)))
add(X, "倒走", (-.60, -.14, -30), (.12, .12, 0), yaw=30, lean=-6, pel=(-.18, 0, .78), torso=(-4, 0, 20), look=(0, 0, 1),
    grip=(.44, .04, .18), th=48, n=wheel(-10), lw=0, free=((.30, .30, -.10), (.7, .4, .3), (0, 0, -1)), wind=(9, 0, 1))
add(X, "坐灯", (-.16, -.13, -10), (.16, .13, 10), yaw=-20, lean=0, pel=(0, 0, .895), torso=(0, 0, 0), look=(0, -8, 1),
    grip=(.06, -.32, -.42), th=-72, n=wheel(8), lw=0, at=((.16, .06, 2.02), (.1, 0, 1), (.9, 0, 0)), wind=(3, 0, 2))
add(X, "短刺", (.40, -.10, 0), (-.40, .14, 34), yaw=34, lean=16, pel=(.08, 0, .74), torso=(8, 0, 20), look=(0, 0, 1),
    grip=(.42, -.06, .00), th=8, n=wheel(6), lw=0, free=FIST)

# ---------------------------------------------------------------- 主角
add(Y, "跃", A(-22, 8, 62, 50), A(66, 8, 78, 40), yaw=-18, lean=30, pel=(0, 0, 1.0), torso=(14, 0, -10), look=(0, -20, 1),
    grip=(-.14, -.32, -.18), th=204, n=wheel(16), lw=0, free=((.34, .24, -.16), (.7, .2, -.5), (0, -.6, -.8)))
add(Y, "跃斩", A(-38, 6, 50, 50), A(58, 8, 84, 40), yaw=24, lean=36, pel=(0, 0, 1.0), torso=(12, 0, 18), look=(0, -12, 1),
    grip=(.48, .02, .00), th=-8, n=wheel(8), lw=1)
add(Y, "扑窗", A(-10, 6, 34, 60), A(8, 8, 60, 60), yaw=0, flip=74, lean=0, pel=(0, 0, 1.0), torso=(4, 0, 0), look=(0, 0, .4),
    grip=(-.20, -.30, -.30), th=188, n=wheel(16), lw=0, free=((.20, .16, .52), (.1, 0, 1), (.9, 0, 0)))
add(Y, "甩飞", A(34, 14, 40, 30), A(8, 14, 66, 30), yaw=-10, lean=0, flip=-38, pel=(0, 0, 1.0), torso=(-16, 0, 8), look=(0, 20, 1),
    grip=(.24, -.36, .10), th=62, n=wheel(16), lw=0, free=((.36, .34, .22), (.6, .5, .5), (0, 0, -1)))
add(Y, "上冲", (.46, -.10, 0), A(-42, 4, 68, 40), yaw=-26, lean=38, pel=(.08, 0, .76), torso=(12, 0, -26), look=(0, 8, 1),
    grip=(-.26, -.30, -.10), th=172, n=wheel(16), lw=0, free=((.34, .20, -.20), (.8, -.2, .2), (0, -.4, -1)))
add(Y, "看水", (-.24, -.12, -30), (.18, .12, -4), yaw=-30, lean=14, pel=(-.02, 0, .84), torso=(10, 0, 0), look=(0, -34, 1),
    grip=(.10, -.28, -.36), th=-34, n=wheel(10), lw=0, free=((.18, .24, -.30), (.4, .1, -.9), (0, -1, 0)))
add(Y, "侧让", (-.10, -.18, -60), (.06, .16, -50), yaw=-66, lean=-6, pel=(-.02, 0, .84), torso=(-8, 0, 0), look=(0, 0, 1),
    grip=(.06, -.30, -.30), th=230, n=wheel(20), lw=0, free=((.18, .24, -.10), (.5, .2, .6), (0, 0, -1)))


def pose_hidden(s, name):
    R, L, blade, free, freeR, wind, curl, at, hold, k = X[name]
    kl, ka, B = s.kleg, s.karm, s.B
    m = s.m = s.make(name, 9)
    d = dict(lean=0, roll=0, flip=0, torso=(0, 0, 0), look=(0, 0, 1), lw=0, rw=1, neck=0)
    d.update(k)
    d["pel"], d["grip"] = tuple(s.ppel(d["pel"])), tuple(np.array(d.get("grip", (.3, -.2, -.2))) * ka)
    for sd, q in (("R", R), ("L", L)):
        if isinstance(q, dict):
            m.feet[sd] = B.Feet(0, s.fy(-.1 if sd == "R" else .1), 0).air(400, 0)
            m.feet[sd].t = 400
            m.feet[sd].segs[0]["t0"] = -400.
            d["leg" + sd] = q["leg"]
        else:
            m.feet[sd] = B.Feet(q[0] * kl, s.fy(q[1]), q[2]).plant(400)
    m.key(0, **d)
    for sd, f in (("L", free), ("R", freeR)):
        if f:
            m.hand_free(sd, [(0, tuple(np.array(f[0]) * ka), *f[1:])])
    if at:
        m.hand_free("L", [(0, (.3, .2, -.2), (1, 0, 0), (0, 0, -1))])
        m.hand_world("L", [(0, *at)], [(0, 1.)])
    if hold:
        m.hands_at(0, *hold)
    if blade:
        m.hand_blade("L", [(0, 1.)], s=blade * 1.05)
    airborne(m, d, R, L, B.Curve)
    if curl is not None:
        ctl = m.control

        def control(*a, **q):
            c = ctl(*a, **q)
            c["curl_L"] = curl
            return c
        m.control = control
    Drape = B.Skirt
    if wind is not None:
        class Windy(Drape):
            def __init__(z, *a, **q):
                super().__init__(*a, **q)
                z.wind[:] = wind
        B.Skirt = Windy
    try:
        return m.build()[-1]
    finally:
        B.Skirt = Drape


def airborne(m, d, R, L, Curve):
    """悬着的腿直接按写的角度摆，不要起落时的过渡。"""
    if not any(isinstance(q, dict) for q in (R, L)):
        return

    def cur():
        for sd in "RL":
            for sg in m.feet[sd].segs:
                if sg["kind"] == "air":
                    m.airc[(sd, sg["t0"])] = Curve([(0, d["leg" + sd])])
    m._air_curves = cur


def run_hidden(names):
    HS.join()
    s = HS.HiddenStage("x", 9)
    r, i = s.r, s.r.i
    for n in names:
        st = pose_hidden(s, n)
        V, S = r.skin(st)
        W, H = r.ring(st), st["head"]
        p = np.array([st["G"], st["wrist"]["R"], st["wrist"]["L"], st["G"] + st["d"] * r.blade_tip, H[i["head"]], H[i["hips"]], H[i["chest"]], W.mean(0)], "f4")
        np.savez(part("hidden", n), V=V.astype("f4"), S=S.astype("f4"), W=W.astype("f4"), H=H.astype("f4"), R=st["Rw"].astype("f4"), p=p)
    rest = np.stack([np.array([0, -1., 0]), np.array([0, 0, 1.])])          # 剑单独放：剑身朝 +x，宽面朝镜头
    D = np.array([1., 0, 0])
    SR = np.stack([D, rest[1], np.cross(D, rest[1])], 1) @ r.sB0.T
    np.savez(part("hidden", "_剑"), V=((r.SV - r.s0) @ SR.T).astype("f4"), tip=r.blade_tip)


def run_hero(names):
    r = PH.Rig3()
    b = PH.Body(r)
    for n in names:
        R, L, blade, free, freeR, _, _, _, _, k = Y[n]
        PH.P[n] = (R, L, blade, free, freeR, k)
        m, st = PH.pose(b, n)
        V, S = r.skin(st, st["c"]["fist"])
        H, i = st["head"], r.i
        p = np.array([st["G"] - st["d"] * .195, st["wrist"]["R"], st["wrist"]["L"], st["G"] + st["d"] * r.blade_tip, H[i["head"]], H[i["hips"]], st["G"]], "f4")
        np.savez(part("hero", n), V=V.astype("f4"), S=S.astype("f4"), p=p)


def part(who, name):
    d = where.OUT + "pose/" + who + "_skills/"
    os.makedirs(d, exist_ok=True)
    return d + name + ".npz"


def merge():
    for who, book in (("hidden", X), ("hero", Y)):
        f = where.OUT + f"pose/{who}.npz"
        out = dict(np.load(f))
        for n in book:
            if os.path.exists(part(who, n)):
                out.update({f"{n}_{k}": v for k, v in np.load(part(who, n)).items()})
        if who == "hidden":
            q = np.load(part(who, "_剑"))
            out["剑_V"], out["剑_长"] = q["V"], q["tip"]
        np.savez(f, **out)


def sheet():
    from flat import sheet as paste, view
    d, h = dict(np.load(where.OUT + "pose/hidden.npz")), dict(np.load(where.OUT + "pose/hero.npz"))
    col = np.repeat(np.array([.16 if q in ("黑影身子", "战裤") else .74 for q in d["pieces"]])[d["I"]][:, None], 3, 1)
    a = [view([(d[n + "_V"], d["T"], col), (d[n + "_S"], d["ST"], np.array([[.9, .8, .5]])), (d[n + "_W"], d["RT"], np.array([[.3, .3, .34]]))], 380, 320, 105, -1.7, -.2, note=n) for n in X if n + "_V" in d]
    shade = {8: .45, 6: .5, 9: .12, 5: .3, 4: .24}
    hc = np.repeat(np.array([shade.get(q, .2) for q in h["I"]])[:, None], 3, 1)
    b = [view([(h[n + "_V"], h["T"], hc), (h[n + "_S"], h["ST"], np.array([[.85, .87, .9]]))], 380, 320, 105, -1.7, -.2, note="主角 " + n) for n in Y if n + "_V" in h]
    print(paste(a + b, 6, where.OUT + "pose/skills.jpg"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--hidden"]:
        run_hidden(args[1:])
    elif args[:1] == ["--hero"]:
        run_hero(args[1:])
    elif args[:1] == ["--sheet"]:
        sheet()
    else:
        want = args or [*X, *Y]
        jobs = [["--hidden", *q] for q in ([n for n in want if n in X][k::4] for k in range(4)) if q]
        jobs += [["--hero", *q] for q in [[n for n in want if n in Y]] if q]
        ps = [subprocess.Popen([sys.executable, __file__, *j], env={**os.environ, "NUMBA_NUM_THREADS": "1"}) for j in jobs]
        bad = [p.args for p in ps if p.wait()]
        assert not bad, bad
        merge()
        sheet()
