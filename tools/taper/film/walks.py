#!/usr/bin/env python3
"""资产库里路、石阶、过沟的、吊桥、栈道，一件一件配出他走哪条线、脚底下真的石头在哪，写进 taper/rooms/film/walks.json，房间用 lay() 铺（film_room.gd）。
模型改了、添了新件，先请做它的那条串把资产库 清单/ 里量的线更新了，再跑一遍这个。

用法（在仓库根目录，要 numpy、scipy）:
    python3 tools/taper/film/walks.py                          两张表里的全配一遍（一分钟）
    python3 tools/taper/film/walks.py zc_sling12 zc_step_rock    只重配这几件，别的留着
    …… --lib <文件夹>                                         那两张表换个地方拿

一件写两样，都没有的（{}）就是平的，照原点那么高走：
  line  他这个人走的线，铺成碰撞。量的线一级一级的、半米一个弯，直接铺会绊脚、会漏，所以配一条拐弯少的，守这几样：
        一截至少 1 米；坡要么正好平，要么至少一百比二；每一截坡至少有一头是往上拱的。
        石阶、坡：挨着石头最高的那几个尖走，跟第一章的石阶一个走法（outdoors.gd），脚才够得着每一级，刀和抬着的脚才让得开石棱。
        平路上小小的起伏、吊桥：走当中，高低差不到 3.5 公分的就当平的，不写。
  tops  一截一截真的石面：[左边, 右边, 左头多高, 右头多高]，脚照它踩（hero/soles.gd）。只有石阶、坡、踏脚石这种踩得出高低的、跟他走的线差得多的才写。
  jump  当中断开、得跳过去的，不是一条线走得过去的，lay() 不收。
"""
import argparse, json, os, sys
from multiprocessing import Pool

import numpy as np
from scipy.optimize import differential_evolution

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import take

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../taper/rooms/film/walks.json')
ROPES, WAYS = '吊桥和栈道_走的线和插进崖里的地方.json', '路和桥_走的线.json'
HALF = 0.175                                                 # 半个身子宽，跟 taper/hero/nums.gd 的 BODY 一样
LONG, SLANT, FLAT = 1.0, 0.02, 0.035                         # 一截至少多长；坡至少多陡；高低差不到这么多就当平的
STEP = 0.02
RISE, TILT, EDGE = 0.08, 0.12, 0.04                          # 立面、陡坡高过这么多，脚就得照真的石面踩；一块一块的石头，边上让开这么多
OFF = 0.06                                                   # 平路上石头跟他走的线差过这么多，脚也得照真的石面踩
STEEP = 0.75                                                 # 坡再陡，人看着像贴着墙往上滑
BANK = {'zc_sling12': 6.0, 'zc_sling8': 4.0, 'zc_sling16': 8.0}                    # 桥自己的头一块板在崖沿里头，崖沿在哪
SWAY = ('zc_sling', 'zc_gallery_hang')                       # 会晃的，样子是 sway.gd 贴到板上的，脚不用另找
JUMP = ('zc_hop_crag', 'zc_pier_stub', 'zc_beam_snap', 'zc_slab_end', 'zc_slab_lip')                    # 当中断开要跳的、路到这儿没了的：不是一条线走得过去的
PAIRS = {'zc_step_ledge': ('zc_step_ledge_up', 'zc_step_ledge_low', 4.0)}                                # 分成两件出的一段石阶：上半截的原点就是整段的，下半截往右这么远


def wrong(v):
    """不合规矩的程度，0 = 合规矩。"""
    long = np.diff(v[:, 0])
    s = np.diff(v[:, 1]) / np.maximum(long, 1e-3)
    out = np.maximum(LONG - long, 0).sum() * 10
    for i, k in enumerate(s):
        out += max(abs(k) - STEEP, 0) * 5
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
    """shape 里 0 = 平的一截，/ = 坡。x 前几个是拐角在哪，后几个是中间那些拐角多高。"""
    n = len(shape)
    end = shape.rindex('/')
    lv, ys = list(x[n - 1:]), [0.0]
    for i in range(n - 1):
        ys.append(ys[-1] if shape[i] == '0' else rise if i == end else lv.pop(0))
    return np.column_stack([np.concatenate([p[:1, 0], np.sort(x[:n - 1]), p[-1:, 0]]), ys + ys[-1:]])


def cut(p, lam=1.5e-4, steep=0.7, wide=0.12):
    """量的一条折线切成几截石面，截跟截之间高低差开的就是立面。一截一条直线，多切一刀得真准得多才值。"""
    xs = np.arange(p[0, 0], p[-1, 0] + 1e-6, STEP)
    y, n = np.interp(xs, p[:, 0], p[:, 1]), len(xs)
    X, Y, XX, XY, YY = (np.concatenate([[0], np.cumsum(v)]) for v in (xs, y, xs * xs, xs * y, y * y))

    def fit(i, j):
        m = j - i
        mx, my = (X[j] - X[i]) / m, (Y[j] - Y[i]) / m
        xx, xy, yy = XX[j] - XX[i] - m * mx * mx, XY[j] - XY[i] - m * mx * my, YY[j] - YY[i] - m * my * my
        b = np.clip(np.where(xx > 1e-9, xy / np.maximum(xx, 1e-9), 0), -steep, steep)
        return mx, my, b, np.maximum(yy - 2 * b * xy + b * b * xx, 0) * STEP
    k = max(round(wide / STEP), 1)
    best, prev = np.full(n + 1, np.inf), np.zeros(n + 1, int)
    best[0] = 0
    for j in range(k, n + 1):
        i = np.arange(0, j - k + 1)
        c = best[i] + fit(i, np.full_like(i, j))[3] + lam
        prev[j] = i[c.argmin()]
        best[j] = c.min()
    at = [n]
    while at[-1] > 0:
        at.append(prev[at[-1]])
    out = []
    for i, j in zip(at[::-1], at[-2::-1]):
        mx, my, b, _ = fit(i, j)
        l, r = xs[i] - (STEP / 2 if i else 0), xs[j - 1] + (STEP / 2 if j < n else 0)
        out.append([l, r, my + b * (l - mx), my + b * (r - mx)])
    return out


def surface(parts, rise):
    """[石面, 踩不踩得出高低]。两头跟路接着的那截拉平到路面那么高。"""
    tops = [t for p in parts for t in cut(p)]
    if len(parts) > 1:                                       # 一块一块隔开的（踏脚石、空着缝的木板）：边上斜下水的不算能踩的，一块上分成两截的并回去
        out = []
        for t in tops:
            if abs(t[3] - t[2]) > 0.35 * (t[1] - t[0]) + 0.01:
                continue
            if out and t[0] - out[-1][1] < 0.03 and abs(t[2] - out[-1][3]) < RISE:
                out[-1] = [out[-1][0], t[1], out[-1][2], t[3]]
            else:
                out.append(t)
        tops = [[a + EDGE, b - EDGE, c, d] for a, b, c, d in out]
    for i, level in (0, 0.0), (-1, rise):
        if max(abs(tops[i][2] - level), abs(tops[i][3] - level)) < 0.035:
            tops[i][2:] = level, level
    tops = np.round(tops, 2) + 0.0
    step = [abs(b[2] - a[3]) for a, b in zip(tops, tops[1:])]
    slope = [abs(t[3] - t[2]) for t in tops if abs(t[3] - t[2]) > TILT * (t[1] - t[0])]
    return tops, len(parts) > 1 or max(step + slope + [0]) >= RISE


def top(tops, x):
    """x 那儿石头多高；一块一块当中空着的不知道，给 nan。"""
    y = np.full_like(x, np.nan)
    for l, r, a, b in tops:
        k = (x >= l) & (x <= r)
        y[k] = a + (b - a) * (x[k] - l) / (r - l)
    return y


def fit(job):
    """[件名, 量的那份] → [件名, 线, 石面, 人比石头最多高多少、低多少]。"""
    name, had = job
    parts, (lo, hi), rise = [np.array(q, float) for q in had['parts']], had['deck'], had['rise']
    tops, rough = surface(parts, rise) if had['fine'] else ([], False)
    if name in BANK:                                         # 板到崖沿之间是空的，那两头量不准，不要；两头的路没人补，差一公分当五公分算
        lo, hi = -BANK[name], BANK[name]
    if had['fine']:
        xs = np.arange(lo - 1.0, hi + 1.0, STEP)
        ys = top(tops, xs) if rough else np.interp(xs, *parts[0].T)
    else:                                                    # 会晃的，表里半米量一处，就照那几处
        q = parts[0][(parts[0][:, 0] >= lo) & (parts[0][:, 0] <= hi)]
        far = np.array([3.0, 2.0, 1.0, 0.6, 0.3, 0.15])
        xs, ys = np.concatenate([lo - far, q[:, 0], hi + far[::-1]]), np.concatenate([0 * far, q[:, 1], 0 * far])
    ys = np.where(xs < lo, 0.0, np.where(xs > hi, rise, ys))
    xs, ys = xs[~np.isnan(ys)], ys[~np.isnan(ys)]
    ends = np.array([[lo - 3.0, 0.0], [hi + 3.0, rise]])
    # 三样走法。shapes 试哪几种拐法，in_ 头尾往这一件里头收多少，worth 比一条直的至少准多少才肯拐，more 再多拐一个弯至少再准多少
    if rough:                                                # 石阶、坡：挨着最高的那几个尖走；石头太不齐的，人比石头高二十公分脚就够不着了，宁可让尖露出来一点
        def miss(v):
            d = body(v, xs) - ys
            up, low = np.maximum(d, 0), np.maximum(-d, 0)
            return up.mean() + 5 * low.mean() + 10 * max(up.max() - 0.2, 0) ** 2 + 10 * max(low.max() - 0.03, 0) ** 2
        shapes = ('0/0', '0//0', '0/0/0') if rise else ('0//0', '0/0/0', '0/0//0', '0//0/0')
        in_, worth, more = 0.0, 0.03, lambda n: 0.015
    elif had['fine']:                                        # 平路上的小起伏：走当中。一截挨一截地铺，起伏收在自己这一截里头，不伸到隔壁去
        miss = lambda v: np.max(np.abs(body(v, xs) - ys))
        shapes = '0//0', '0/0//0', '0//0/0', '0///0', '0/0/0/0'
        in_, worth, more = 0.05, 0.015, lambda n: 0.005 if n < 4 else 0.012
    else:                                                    # 会晃的桥：走当中
        heavy = np.where((xs < lo) | (xs > hi), 5.0, 1.0) if name in BANK else 1.0
        miss = lambda v: np.max(np.abs(body(v, xs) - ys) * heavy)
        shapes = '0/0/0', '0//0', '0/0//0', '0//0/0', '0///0', '0/0/0/0'
        in_, worth, more = -1.5, 0.0, lambda n: 0.005 if n < 4 else 0.012
    best = np.inf if rise else miss(ends) - worth, [], ends
    if len(parts) > 1 and not rise or not rough and not rise and miss(ends) <= FLAT:
        shapes = ()
    for shape in shapes:
        n = len(shape) - 1
        cost = lambda x: miss(bend(shape, x, ends, rise)) + wrong(bend(shape, x, ends, rise))
        box = [(lo + in_, hi - in_)] * n + [(ys.min() - 0.05, ys.max() + 0.12)] * (shape.count('/') - 1)
        far = {'tol': 1e-3, 'maxiter': 150, 'popsize': 10} if had['fine'] else {'tol': 1e-7, 'maxiter': 350, 'popsize': 18}
        x = np.round(differential_evolution(cost, box, seed=3, polish=False, **far).x, 2)
        if cost(x) < best[0] - (more(n) if len(best[1]) else 0):
            best = cost(x), bend(shape, x, ends, rise)[1:-1], bend(shape, x, ends, rise)
    d = body(best[2], xs) - ys
    rough = rough or had['fine'] and np.abs(d).max() > OFF
    return name, np.round(best[1], 2) + 0.0, tops if rough else [], d.max(), -d.min()


def read(libs):
    """两张表并成一样的写法。"""
    jobs = {}
    for table in (ROPES, WAYS):
        src = take.find(libs, '清单', table)
        if src is None:
            raise SystemExit('没找到 ' + table)
        with open(src, encoding='utf-8') as f:
            for n, v in json.load(f).items():
                if table == ROPES and 'line' in v and not n.startswith('zc_shaft'):
                    q = {'parts': [v['line']], 'deck': v['deck'], 'fine': not n.startswith(SWAY)}
                    if 'steps' in v:                         # 一级一级的木板，另量过每一块
                        q['parts'] = [[[l, y], [r, y]] for l, r, y in v['steps']]
                elif table == WAYS:
                    q = {'parts': v, 'deck': [round(v[0][0][0]), round(v[-1][-1][0])], 'fine': True}
                else:
                    continue
                r = v['line'][-1][1] if table == ROPES else v[-1][-1][1] - v[0][0][1]
                q['rise'] = 0.0 if abs(r) < 0.45 else float(round(r)) if abs(r - round(r)) < 0.3 and table == ROPES or abs(r - round(r)) < 0.07 else round(r, 1)
                jobs[n] = q
    for n, (a, b, by) in PAIRS.items():
        a, b = jobs.pop(a), jobs.pop(b)
        line = a['parts'][0] + [[x + by, y] for x, y in b['parts'][0] if x + by > a['parts'][0][-1][0]]
        jobs[n] = {'parts': [line], 'deck': [a['deck'][0], b['deck'][1] + by], 'fine': True, 'rise': round(line[-1][1] - line[0][1], 1)}
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--lib', action='append')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    jobs = read((a.lib or []) + take.LIBS)
    had = {}
    if a.names:
        with open(a.out, encoding='utf-8') as f:
            had = json.load(f)
        jobs = {n: jobs[n] for n in a.names}
    had.update({n: {'jump': True} for n in jobs if n in JUMP})
    with Pool() as pool:
        for name, line, tops, over, under in pool.imap_unordered(fit, [q for q in jobs.items() if q[0] not in JUMP]):
            had[name] = {k: np.asarray(v).tolist() for k, v in (('line', line), ('tops', tops)) if len(v)}
            print('%-20s %-60s 石面 %2d 截，人比石头最高 %2.0f 公分，最低 %2.0f' % (
                name, '平的' if not len(line) else ' '.join('(%.2f, %.2f)' % tuple(q) for q in line), len(tops), over * 100, under * 100), flush=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join('"%s": %s' % (n, json.dumps(had[n])) for n in sorted(had)) + '\n}\n')


if __name__ == '__main__':
    main()
