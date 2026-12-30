#!/usr/bin/env python3
"""踢下来的梯子（zc_ladder_drop）怎么掉：ropeways_fall.py 出图夹
出一份 zc_ladder_drop_怎么掉.json：一秒六十格，一格一个位置加一个朝向，给 _b 那一块用（_c 那根绷直的绳跟着它一起走）。sway/ladder_drop.gd 照着放。
照着真的掉法算的：杈是支点，脚那头重，先慢后快往下栽；斜过三十来度，梯子开始顺着杈往下滑，脚砸到下头的路上，弹一下，再落稳。"""
import json, os, sys
from ropeways_third import *

G, FPS = 9.81, 60
LONG, MID, HEAD = 5.50, 2.62, 1.90                                      # 梯子多长；重心、杈各离梯子头多远
CR = np.array([.02, .62, -.42])


def turn(pose):
    P, T, A, B = frame(CR, pose['T'], pose['A'])
    return np.stack([T, A, B], 1)


def slerp(R0, R1):
    """从一个朝向匀着转到另一个：返回 s（0 到 1）那一刻的朝向"""
    D = R1 @ R0.T
    a = np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1))
    x = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * np.sin(a))
    K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return lambda s: (np.eye(3) + np.sin(a * s) * K + (1 - np.cos(a * s)) * K @ K) @ R0


R0, R1 = turn(UP_), turn(DOWN_)
AT = slerp(R0, R1)
PITCH = np.array([np.arcsin(np.clip(AT(s)[1, 0], -1, 1)) for s in np.linspace(0, 1, 401)])   # 脚那头往哪儿翘，随 s 一路往下


def sim(rub, dt=1 / 960):
    """rub = 杈上多涩。返回每一步的（翘多少，滑了多远）"""
    th, om, sl, v, out = PITCH[0], 0.0, 0.0, 0.0, []
    while len(out) < 960 * 3:
        d = MID - (HEAD - sl)
        om -= G * d * np.cos(th) / (LONG ** 2 / 12 + d * d) * dt * .92           # 八分留给绳子、杈上的磨
        th += om * dt
        pull = G * (-np.sin(th) - rub * np.cos(th)) + d * om * om * .35
        v = max(0.0, v + pull * dt)
        sl += v * dt
        out.append((th, sl))
        if sl >= DOWN_['slip'] or th < PITCH[-1] - .5:
            break
    return np.array(out)


def fall():
    lo, hi = 0.0, 1.5                                                   # 涩到刚好：脚落地的那一刻，斜的正好也到了
    for _ in range(40):
        m = (lo + hi) / 2
        q = sim(m)
        lo, hi = (m, hi) if q[-1, 0] > PITCH[-1] and q[-1, 1] >= DOWN_['slip'] else (lo, m)
    q = sim((lo + hi) / 2)
    n = int(np.ceil(len(q) / 960 * FPS))
    k = np.linspace(0, len(q) - 1, n + 1)
    th, sl = np.interp(k, np.arange(len(q)), q[:, 0]), np.interp(k, np.arange(len(q)), q[:, 1])
    s = np.interp(-th, -PITCH, np.linspace(0, 1, len(PITCH)))
    s[-1], sl[-1] = 1.0, DOWN_['slip']
    # 落地：脚弹起来五公分，再弹一公分半；梯子头在杈上磕一下，跟着歪一点又回来
    t = np.arange(1, 23) / FPS
    hop = np.where(t < .20, .052 * np.sin(np.pi * t / .20), .014 * np.sin(np.pi * np.clip((t - .20) / .11, 0, 1)))
    s = np.concatenate([s, 1 - .020 * np.sin(np.pi * np.clip(t / .20, 0, 1)) - .005 * np.sin(np.pi * np.clip((t - .20) / .11, 0, 1))]); sl = np.concatenate([sl, DOWN_['slip'] - hop])
    o = []
    B0 = R0
    for a, b in zip(s, sl):
        R = AT(float(a))
        M = R @ B0.T                                                    # 从收着的样子转过来多少
        # 收着的时候料上一点 = CR + R0·(t-HEAD, s, n+.075)；掉到这一格 = CR + R·(t-HEAD+滑, s, n+.075)
        o.append((M, CR + R[:, 0] * b - M @ CR))
    return o, n


def quat(M):
    w = np.sqrt(max(0, 1 + M[0, 0] + M[1, 1] + M[2, 2])) / 2
    x, y, z = [np.sqrt(max(0, 1 + 2 * M[i, i] - np.trace(M))) / 2 for i in range(3)]
    return [float(np.copysign(x, M[2, 1] - M[1, 2])), float(np.copysign(y, M[0, 2] - M[2, 0])), float(np.copysign(z, M[1, 0] - M[0, 1])), float(w)]


if __name__ == '__main__':
    o, hit = fall()
    d = dict(set='zc_ladder_drop', fps=FPS, hit=hit,
             note='_b 收着的时候 = 第 0 格（不动不转）。at = 挪多少（米），turn = 转多少（四元数 x y z w），都是绕这一套的原点。_c 跟着 _b 走，到 hit 那一格藏起来，_d 现出来。hit = 脚砸到路上的那一格，出声、溅水、镜头颤一下都放在这儿',
             at=[[round(float(x), 5) for x in p] for _, p in o], turn=[[round(x, 6) for x in quat(M)] for M, _ in o])
    p = os.path.join(sys.argv[1], 'zc_ladder_drop_怎么掉.json')
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    print('一共 %d 格，%.2f 秒；第 %d 格脚落地（%.2f 秒）' % (len(o), len(o) / FPS, hit, hit / FPS))
    feet = [CR + turn(UP_) @ np.array([LONG - HEAD, s, .075]) for s in (-.30, .30)]
    head = CR + turn(UP_) @ np.array([-HEAD, 0, .075])
    for i in list(range(0, hit, 8)) + [hit, len(o) - 1]:
        M, a = o[i]
        print('  %3d 格　脚 %s　头 %s' % (i, ' '.join('%.2f,%.2f,%.2f' % tuple(M @ f + a) for f in feet), '%.2f,%.2f,%.2f' % tuple(M @ head + a)))
