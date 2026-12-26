"""交图前的五样检查。Python 用 tools/art/.venv/bin/python，房间写中文名（要先出过一遍 room.py，存下 光.pkl）。

check.py 缝 房 [米 …]          石头里漏光的细缝：四周都是近处的石头，当中一小块却看到很远
check.py 点 房 米 x y [x y …]   1920×1080 的画面上这个点打中哪一坨、在哪、朝哪。米写 图，就是用户那张图的镜头
check.py 反 房 [米 …]          朝里翻了的面：镜头先碰到它的背面，游戏里不画，后头的东西又被它挡着扔掉了，就成了洞
check.py 人 房 米 [米 …]        人和身后差几格（0–10，docs/08 要 2 格）。每一两米量一次，隔远了会漏掉最差的地方
check.py 规范 图.png …          docs/08 第 7.4 节能量的几条：极亮占多少、安静的地方占多少、亮处连不连成大块
"""
import json, os, pickle, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); GODOT = os.path.join(HERE, '..', 'godot', 'underground')
ROOMS = {'空壳静海': ('SEA_WORK', 'shell_sea'), '空壳静海新': ('SEA_WORK', 'shell_sea'), '雨巷': ('LANE_WORK', 'rain_lane'), '蜡根石阶': ('ROOT_WORK', 'root_stair'), '针尖栈道': ('RING_WORK', 'needle_ring'), '蜡根桥': ('BRIDGE_WORK', 'root_bridge'), '针尖黑湖': ('LAKE_WORK', 'needle_lake'), '云上风廊': ('WIND_WORK', 'wind_gallery'), '裁缝戏台': ('TAILOR_WORK', 'tailor_stage')}
STONE = '崖岸滩石洞门塔街阶地柱壁深'          # 名字以这些字开头的是石头


class Room:
    """一间搭好的房：能打光线，知道镜头走到第几米时在哪。"""

    def __init__(s, name):
        env, folder = ROOMS[name]; os.environ.setdefault(env, os.path.expanduser('~/work/underground/' + name)); sys.path[:0] = [os.path.join(HERE, folder), HERE]
        import light, room
        s.info = json.load(open(os.path.join(room.STAGE, name + '.json'), encoding='utf8')); w = pickle.load(open(room.WARMED, 'rb')); parts = {q['名']: (q['V'], q['F']) for q in w['P']} if isinstance(w, dict) else w[0]; s.names = list(parts); V, F, O, n = [], [], [], 0
        for i, k in enumerate(s.names): v, f = parts[k][:2]; V.append(v); F.append(np.asarray(f) + n); O.append(np.full(len(f), i)); n += len(v)
        s.V, s.F, s.O = np.vstack(V), np.vstack(F), np.concatenate(O); s.scene = light.scene([(s.V, s.F)])[0]

    def rays(s, metre, x, y):
        """画面上的点（−1..1，上下按宽度算）→ 镜头在哪、光线朝哪（Z 朝上）。"""
        back = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1); w = s.info['way']
        if metre is None: c = s.info['cams']['图']; at, to, up, lens, shift = np.array(c['at']), np.array(c['ahead']), -np.array(c['down']), c['lens'], c.get('shift', [0, 0])
        else:
            def on(a): a = np.array(a, float); a = a.reshape(-1, a.shape[-1] if a.ndim > 1 else 1); u = np.clip(metre / w['step'], 0, len(a) - 1.001); i = int(u); return a[i] * (1 - (u - i)) + a[i + 1] * (u - i)
            at, to, up, lens, shift = on(w['eye']), on(w['look']), np.array([0, 1.0, 0]), float(on(w['lenses'])[0]) if 'lenses' in w else w['lens'], w.get('shift', [0, 0])
        to = to / np.linalg.norm(to); r = np.cross(to, up); r /= np.linalg.norm(r); u = np.cross(r, to); d = back(to + ((x / 2 + shift[0]) / lens)[..., None] * r + ((y / 2 + shift[1]) / lens)[..., None] * u).reshape(-1, 3)
        return back(at), d / np.linalg.norm(d, axis=1, keepdims=True)

    def long(s): return (len(s.info['way']['eye']) - 1) * s.info['way']['step']


def slits(name, metres):
    s = Room(name); H, W = 360, 640; x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, (1 - (np.arange(H) + .5) / H * 2) * 9 / 16); stone = [i for i, n in enumerate(s.names) if n[0] in STONE]
    for metre in metres or [*np.arange(0, s.long(), 2.0), s.long() - .01]:
        o, d = s.rays(metre, x, y); h = s.scene.run(np.repeat(o[None], len(d), 0).astype('f4'), d.astype('f4'), output=1); hit = h['primID'] >= 0; far = np.where(hit, h['tfar'], 999.0).reshape(H, W); what = np.where(hit, s.O[np.maximum(h['primID'], 0)], -1).reshape(H, W)
        near = nd.median_filter(far, size=9); lab, _ = nd.label((far > 2.2 * near) & (far - near > 8)); out = []
        for j, box in enumerate(nd.find_objects(lab), 1):
            m = lab[box] == j; a = int(m.sum()); big = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in box); ring = lab[big] != j; t = far[big][ring]
            if a <= 120 and np.isin(what[big][ring], stone).mean() > .97 and t.max() < 1.6 * np.median(t) + 4: out.append((a, box[1].start * 3, box[0].start * 3, s.names[int(np.median(what[big][ring]))]))
        for a, u, v, n in sorted(out, reverse=True)[:6]: print(f'{metre:5.1f} 米  ({u}, {v}) 一带，{n} 上漏了 {a} 个点')


def flipped(name, metres):
    s = Room(name); H, W = 360, 640; x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, (1 - (np.arange(H) + .5) / H * 2) * 9 / 16); t = s.V[s.F]; N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); bad, all_, where = np.zeros(len(s.names)), np.zeros(len(s.names)), {}
    for metre in [None, *(metres or np.arange(0, s.long(), 4.0))]:
        o, d = s.rays(metre, x, y); h = s.scene.run(np.repeat(o[None], len(d), 0).astype('f4'), d.astype('f4'), output=1); i = h['primID'].astype(np.int64); ok = i >= 0; b = np.zeros(len(d), bool); b[ok] = (N[i[ok]] * d[ok]).sum(1) > 0; part = s.O[np.maximum(i, 0)]; bad += np.bincount(part[b], minlength=len(bad)); all_ += np.bincount(part[ok], minlength=len(bad))
        for j in np.unique(part[b]):
            m = np.nonzero(b & (part == j))[0]
            if len(m) > where.get(j, (0,))[0]: where[j] = (len(m), '图' if metre is None else f'{metre:.0f} 米', int(np.median(m % W)) * 3, int(np.median(m // W)) * 3)
    for j in np.argsort(-bad):
        if bad[j] > 40: print(f'{s.names[j]}  {100 * bad[j] / all_[j]:.1f}% 是背面，最多的一处在', *where[j][1:])


def pick(name, metre, points):
    s = Room(name); p = np.array(points, float).reshape(-1, 2); o, d = s.rays(metre, p[:, 0] / 960 - 1, (1 - p[:, 1] / 540) * 9 / 16)
    for q, e in zip(p, d):
        a, gone = o.copy(), 0.0
        for layer in range(3):          # 打穿了接着看后头两层
            i = int(np.atleast_1d(s.scene.run(a[None].astype('f4'), e[None].astype('f4'), query='INTERSECT'))[0])
            if i < 0: print(q, layer, '空'); break
            t = s.V[s.F[i]]; n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); b = a + e * ((t[0] - a) @ n / (e @ n)); gone += np.linalg.norm(b - a); print(q, layer, s.names[s.O[i]], f'离镜头 {gone:.2f}', '在', b.round(2), '朝', n.round(2), '' if n @ e < 0 else '（背面）'); a = b + e * .004


def shoot(name, shots, *more):
    """拍几张，不等它拍完。"""
    return subprocess.Popen(['xvfb-run', '-a', '-s', '-screen 0 1344x768x24', os.path.join('..', '..', 'bin', 'godot'), '--path', '.', '--resolution', '1344x768', '--', '--room', name, *more, '--shots', ';'.join(f'{f}={m}' for f, m in shots)], cwd=GODOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def hero(name, metres):
    grey = lambda f: np.asarray(Image.open(f).convert('RGB')).astype(np.float32) @ np.array([.299, .587, .114], np.float32) / 25.5
    with tempfile.TemporaryDirectory() as tmp:
        [run.wait() for run in (shoot(name, [(f'{tmp}/{m}.png', m) for m in metres]), shoot(name, [(f'{tmp}/{m}n.png', m) for m in metres], '--nohero'))]          # 有人的、没人的同时拍
        for m in metres:
            a, b = grey(f'{tmp}/{m}.png'), grey(f'{tmp}/{m}n.png'); lab, n = nd.label(nd.binary_closing(nd.binary_opening(b - a > .30), iterations=2)); found = [(-int((lab[q] == i).sum()), i, q) for i, q in enumerate(nd.find_objects(lab), 1) if q[0].stop - q[0].start > 40 and (lab[q] == i).sum() > 500 and np.median(a[q][lab[q] == i]) < 1.0]
            if not found: print(m, '没找到人'); continue
            _, i, q = min(found, key=lambda f: f[2][0].start if name in ('空壳静海', '空壳静海新', '针尖黑湖', '雨巷') else f[0]); man = lab == i; upper = man.copy(); upper[(q[0].start * 2 + q[0].stop) // 3:] = False; ring = nd.binary_dilation(upper, iterations=18) & ~nd.binary_dilation(man, iterations=3)          # 静海、黑湖的水里有倒影，也会被抠出来，取高的那个；别处取最大的那块
            body = np.median(a[upper]); print(f'{m} 米  人 {body:.2f}  上身后头 {b[ring].mean():.2f}  差 {b[ring].mean() - body:.2f}')          # 人只量上身：连着脚下的影子、水里的倒影一起平均，会把差数压低半格到一格半


def rules(files):
    for f in files:
        i = Image.open(f).convert('RGB').resize((1344, 768), Image.LANCZOS); luma = np.array([.2126, .7152, .0722]) / 25.5; v = np.asarray(i) @ luma; flat = np.sqrt(np.maximum(nd.uniform_filter(v * v, 24) - nd.uniform_filter(v, 24) ** 2, 0)); s = np.asarray(i.resize((336, 192), Image.LANCZOS)) @ luma; on = s > max(np.median(s), 1.6); lab, n = nd.label(on); size = np.sort(nd.sum(on, lab, range(1, n + 1)))[::-1] if n else np.zeros(1)
        print(f'{os.path.basename(f)}  极亮 {100 * (v > 8.8).mean():.2f}%（上限 3–5）  安静 {100 * (flat < .35).mean():.0f}%（要 50）  只留黑白两色时最大四块占亮处 {100 * size[:4].sum() / max(on.sum(), 1):.0f}%')


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    do, *rest = sys.argv[1:]
    if do == '缝': slits(rest[0], [float(m) for m in rest[1:]])
    elif do == '反': flipped(rest[0], [float(m) for m in rest[1:]])
    elif do == '点': pick(rest[0], None if rest[1] == '图' else float(rest[1]), rest[2:])
    elif do == '人' and rest[1:]: hero(rest[0], rest[1:])
    elif do == '规范': rules(rest)
    else: sys.exit(__doc__)
