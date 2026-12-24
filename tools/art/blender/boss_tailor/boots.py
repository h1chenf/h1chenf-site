"""高跟靴：脚踝和靴筒能弯多少；弯到头了，脚自己离地。

用户 12-22：“一定要注意她的脚踝和靴子的表现，目前她非常容易出现断脚踝的情况（脚踝活动处弯曲不自然，必要时脚可以不贴地）”。

她穿的是硬筒细高跟，静止时脚背已经朝下 67 度，差不多是绷直的。小腿和靴子之间只剩一点点能动：
    往前压 17 度：再压就提跟，站到前脚掌上，再多就立到鞋尖上
    往后绷 20 度：再绷脚就折到小腿后面去了。腾空时到此为止；踩着的时候改成细跟点地、鞋尖翘起来
    往两边歪 10 度：再歪就翻到鞋边上
    拧 12 度：再拧就踩在前脚掌上转过去（膝盖先跟着脚尖走，一般用不到）
前一半随便动，后一半越动越紧，所以不会一下子卡住。
每一格弯多少定下来以后，再前后几格揉匀（SOFT）：离地时先提跟、脚尖最后走，落地时脚尖先点、跟再放下，不会一格弹过去。

做法：招式里写的是“脚想摆成什么样”（平踩、提跟、绷脚），这里照小腿现在的朝向把它收回到弯得到的范围里，
再按收过的样子重新踩到地上（鞋底最低的那一点贴地，前脚掌或者细跟钉在原地）。脚一动，小腿跟着动，所以来回算几遍。
"""

import math

import numpy as np

from taper_math import X, Z, between, rot, ry, rz, slerp_m, smooth, unit

SIDE = {"R": -1.0, "L": 1.0}
#            随便动  最多
FWD = (9.0, 17.0)
BACK = (11.0, 20.0)
TILT = (5.0, 10.0)
TWIST = (6.0, 12.0)
SOFT = 1.9  # 脚踝前后揉几个 tick
BALL = 34.0  # 提跟先在前脚掌上折，折到这么多度再往鞋尖上立
# 鞋底的轮廓，相对前脚掌中心：往前、往外、高（米）
HEEL = ((-0.164, -0.015, 0.0), (-0.153, -0.026, 0.0), (-0.153, -0.004, 0.0), (-0.142, -0.015, 0.0))
SOLE = ((-0.055, -0.051, 0.0), (-0.055, 0.064, 0.0))
TOE = (
    (0.0, -0.044, 0.0),
    (0.0, 0.058, 0.0),
    (0.045, -0.030, 0.0),
    (0.045, 0.048, 0.0),
    (0.110, 0.006, 0.0),
    (0.110, 0.027, 0.0),
)


def soft(v, lim):
    """lim = (随便动, 最多)：过了前一个数越来越紧，永远到不了后一个数以外。"""
    a, b = lim
    u = abs(v)
    return v if u <= a else math.copysign(a + (b - a) * math.tanh((u - a) / (b - a)), v)


def _deg(y, x):
    return math.degrees(math.atan2(y, x))


class Boots:
    def __init__(self, rig):
        self.r = rig
        self.k = {}
        for sd, sg in SIDE.items():
            H, i, g = rig.H, rig.i, rig.geom[sd]
            a0 = unit(H[i["shin_" + sd]] - H[i["foot_" + sd]])
            m = lambda P: np.array([(p[0], p[1] * sg, p[2]) for p in P])
            self.k[sd] = dict(
                a0=a0,
                rest=(_deg(a0[0], a0[2]), _deg(a0[1] * sg, math.hypot(a0[0], a0[2]))),
                ank=g["ank"],
                heel=g["heel"],
                toe=g["toe"],
                joint=np.array([0.0, 0.0, g["ballz"]]),
                foot=np.concatenate([m(HEEL), m(SOLE)]),
                tip=m(TOE),
            )

    # ---- 小腿和靴子之间的三个角（度，静止 = 0）：前压 / 往外歪 / 拧
    def split(self, sd, Rs, Rf):
        k = self.k[sd]
        a0 = k["a0"]
        s = Rf.T @ Rs @ a0
        d = _deg(s[0], s[2]) - k["rest"][0]
        e = _deg(s[1] * SIDE[sd], math.hypot(s[0], s[2])) - k["rest"][1]
        T = between(a0, s).T @ Rf.T @ Rs
        u = unit(X - a0 * a0[0])
        v = T @ u
        return (d + 180) % 360 - 180, e, _deg(v @ np.cross(a0, u), v @ u)

    def join(self, sd, Rs, d, e, w):
        k = self.k[sd]
        a, b = math.radians(d + k["rest"][0]), math.radians(e + k["rest"][1])
        s = np.array([math.cos(b) * math.sin(a), SIDE[sd] * math.sin(b), math.cos(b) * math.cos(a)])
        return Rs @ (between(k["a0"], s) @ rot(k["a0"], w)).T

    def limit(self, sd, Rs, want):
        d, e, w = self.split(sd, Rs, want)
        return self.join(sd, Rs, soft(d, FWD if d > 0 else BACK), soft(e, TILT), soft(w, TWIST))

    # ---- 踩在地上：靴子朝向定了，脚踝该在哪、鞋头朝哪
    def stand(self, sd, Rf, at, yaw, z):
        """at = 前脚掌钉在地上哪一点，yaw = 原来踩下去时脚尖朝哪，z = 鞋底离地多高。"""
        k = self.k[sd]
        f = Rf @ X
        q = math.degrees(math.asin(np.clip(-f[2], -1.0, 1.0)))
        Rz = rz(_deg(f[1], f[0]))
        toe = Rf if q <= BALL else Rz @ ry(q - BALL) @ ry(-q) @ Rz.T @ Rf
        if 0 < q <= BALL:
            toe = Rz @ ry(-q) @ Rz.T @ Rf
        j = k["joint"]
        ball = np.array([at[0], at[1], 0.0])
        if q > BALL:  # 立到鞋尖上：钉住的是鞋尖
            ball = ball + Rz @ (k["toe"] - ry(q - BALL) @ k["toe"])
        h = smooth(-q / 6.0)
        if h > 0:  # 细跟点地：钉住的是跟
            ball = ball + (rz(yaw) @ k["heel"] - Rf @ k["heel"]) * h
        J = ball + toe @ j
        A = J + Rf @ (k["ank"] - j)
        low = min((A + (k["foot"] - k["ank"]) @ Rf.T)[:, 2].min(), (J + (k["tip"] - j) @ toe.T)[:, 2].min())
        A = A + Z * (z - low)
        return A, toe

    def lowest(self, sd, A, Rf, toe):
        k = self.k[sd]
        J = A + Rf @ (k["joint"] - k["ank"])
        return min((A + (k["foot"] - k["ank"]) @ Rf.T)[:, 2].min(), (J + (k["tip"] - k["joint"]) @ toe.T)[:, 2].min())

    def fit(self, sd, H, pole, want, place, shin, bend=None):
        """want = 招式想要的靴子朝向；place(朝向) → 脚踝、鞋头；shin(胯, 脚踝, 膝盖朝哪) → 小腿朝向。
        bend = 脚踝三个角已经定好了（第二遍，前后揉匀过的），照着摆。"""
        Rf, last, go = want, 1e9, 0.75
        for it in range(40):
            A, toe = place(Rf)
            Rs = shin(sd, H, A, pole)
            new = self.limit(sd, Rs, want) if bend is None else self.join(sd, Rs, *bend)
            gap = math.degrees(math.acos(np.clip((np.trace(new.T @ Rf) - 1) / 2, -1, 1)))
            if gap > last * 0.8:  # 蹲得很低时脚一动小腿就跟着大动，步子迈小一点才收得住
                go = max(go * 0.6, 0.08)
            Rf, last = slerp_m(Rf, new, go), gap
            if gap < 0.05:
                break
        A, toe = place(Rf)
        return A, Rf, toe

    @staticmethod
    def even(a):
        """一串脚踝角度（每格一行）前后揉匀。"""
        r = int(math.ceil(SOFT * 3))
        w = np.exp(-0.5 * (np.arange(-r, r + 1) / SOFT) ** 2)
        w /= w.sum()
        return np.stack([np.convolve(np.pad(a[:, j], r, mode="edge"), w, mode="valid") for j in range(a.shape[1])], 1)
