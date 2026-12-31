#!/usr/bin/env python3
"""给吊桥、栈道配他走的那条线，打出来的几行贴进 taper/rooms/film/walks.gd。模型改了、添了新件再跑一遍。

用法（在仓库根目录，要 numpy、scipy）:
    python3 tools/taper/film/walks.py                          资产库里 吊桥和栈道 那张表的，全配一遍（不到一分钟）
    python3 tools/taper/film/walks.py zc_sling12 zc_gallery_up1    只配这几件
    …… --lib <文件夹>                                         那张表换个地方拿

资产库里的 line 是从模型上量的，半米一个弯，不能直接铺成碰撞：太短的截绊脚；两头都比旁边低的坡（往下兜着的桥正是这样），
outdoors.gd 的 ground() 不给它搭，人会漏下去。这儿照它配一条拐弯少的，守这几样：
    一截至少 1 米；坡要么正好平，要么至少一百比二；每一截坡至少有一头是往上拱的。
差几公分不要紧：带骨架的（吊桥、浮桥），sway.gd 把他的样子贴到真的板上。两头的路没人补，差一公分当五公分算。
"""
import argparse, json, os, sys
from multiprocessing import Pool

import numpy as np
from scipy.optimize import differential_evolution

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import take

TABLE = '吊桥和栈道_走的线和插进崖里的地方.json'
HALF = 0.175                                                 # 半个身子宽，跟 taper/hero/nums.gd 的 BODY 一样
LONG, SLANT, FLAT = 1.0, 0.02, 0.035                         # 一截至少多长；坡至少多陡；高低差不到这么多就当平的
BANK = {'zc_sling12': 6.0, 'zc_sling8': 4.0, 'zc_sling16': 8.0}                    # 桥自己的头一块板在崖沿里头，崖沿在哪
ENDS = {'zc_gallery_up1': 1, 'zc_gallery_up2': 2, 'zc_gallery_dn1': -1, 'zc_gallery_dn2': -2}      # 右头比左头高多少
SHAPES = ('0/0/0', '0//0', '0/0//0', '0//0/0', '0///0', '0/0/0/0')                 # 0 = 平的一截，/ = 坡


def wrong(v):
    """不合规矩的程度，0 = 合规矩。"""
    long = np.diff(v[:, 0])
    s = np.diff(v[:, 1]) / np.maximum(long, 1e-3)
    out = np.maximum(LONG - long, 0).sum() * 10
    for i, k in enumerate(s):
        if abs(k) > 1e-9:
            hump = max(s[i - 1] - k if i else -1, k - s[i + 1] if i < len(s) - 1 else -1)
            out += max(SLANT - abs(k), 0) * 50 + max(SLANT - hump, 0) * 50
        out += i > 0 and abs(k - s[i - 1]) < SLANT
    return out


def body(v, x):
    """照这条线铺，人真走出来多高：碰撞照 outdoors.gd 的 _under_feet 让开半个身子，身子是个方块，底下哪儿碰着算哪儿。"""
    c = [v[0]]
    for i in range(1, len(v) - 1):
        a, b = np.sign(v[i, 1] - v[i - 1, 1]) * HALF, np.sign(v[i + 1, 1] - v[i, 1]) * HALF
        c.append(v[i] + (a or b, 0))
        if a < 0 < b:
            c.append(v[i] + (b, 0))
    c = np.array(c + [v[-1]])
    y = np.maximum(*(np.interp(x + d, c[:, 0], c[:, 1]) for d in (-HALF, HALF)))
    for q in c[1:-1]:
        y = np.where(np.abs(x - q[0]) <= HALF, np.maximum(y, q[1]), y)
    return y


def bend(shape, x, p, rise):
    """x 前几个是拐角在哪，后几个是中间那些拐角多高。"""
    n = len(shape)
    end = shape.rindex('/')
    lv, ys = list(x[n - 1:]), [0.0]
    for i in range(n - 1):
        ys.append(ys[-1] if shape[i] == '0' else rise if i == end else lv.pop(0))
    return np.column_stack([np.concatenate([p[:1, 0], np.sort(x[:n - 1]), p[-1:, 0]]), ys + ys[-1:]])


def fit(job):
    """[件名, 量的那份] → [件名, 最多差多少, 几个点]。平的给空的。"""
    name, had = job
    p, (lo, hi), rise = np.array(had['line']), had['deck'], ENDS.get(name, 0)
    if name in BANK:                                         # 板到崖沿之间是空的，那两头量不准，不要
        p, lo, hi = p[(p[:, 0] >= lo) & (p[:, 0] <= hi)], -BANK[name], BANK[name]
    out = np.array([3.0, 2.0, 1.0, 0.6, 0.3, 0.15])
    p = np.concatenate([np.column_stack([lo - out, 0 * out]), p, np.column_stack([hi + out[::-1], 0 * out + rise])])
    if not rise and np.abs(p[:, 1]).max() <= FLAT:
        return name, np.abs(p[:, 1]).max(), []
    heavy = np.where((p[:, 0] < lo) | (p[:, 0] > hi), 5.0, 1.0) if name in BANK else 1.0
    best = None
    for shape in SHAPES if not rise else ('0/0',):
        def cost(x):
            v = bend(shape, x, p, rise)
            return np.max(np.abs(body(v, p[:, 0]) - p[:, 1]) * heavy) + wrong(v)
        box = [(p[0, 0] + 1.5, p[-1, 0] - 1.5)] * (len(shape) - 1) + [(p[:, 1].min() - 0.05, p[:, 1].max() + 0.05)] * (shape.count('/') - 1)
        x = np.round(differential_evolution(cost, box, seed=3, tol=1e-7, maxiter=350, popsize=18, polish=False).x, 2)
        if best is None or cost(x) < best[0] - (0.005 if len(shape) <= 5 else 0.012):              # 多拐一个弯，得真差得少才值
            best = cost(x), bend(shape, x, p, rise)[1:-1]
    return name, *best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--lib', action='append')
    a = ap.parse_args()
    src = take.find((a.lib or []) + take.LIBS, '清单', TABLE)
    if src is None:
        raise SystemExit('没找到 ' + TABLE)
    with open(src, encoding='utf-8') as f:
        jobs = [(n, v) for n, v in json.load(f).items() if 'line' in v and not n.startswith('zc_shaft') and (not a.names or n in a.names)]
    with Pool() as pool:
        for name, off, line in pool.imap(fit, jobs):
            if len(line):
                print('\t"%s": [%s],          # 最多差 %.0f 厘米' % (name, ', '.join('Vector2(%.2f, %.2f)' % tuple(q + 0.0) for q in line), off * 100), flush=True)
            else:
                print('\t# %s 是平的，最多差 %.0f 厘米' % (name, off * 100), flush=True)


if __name__ == '__main__':
    main()
