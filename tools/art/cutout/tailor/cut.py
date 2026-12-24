"""把用户的裁缝戏台图从近到远一层层拆开：先描准每样东西的边，再把它背后被挡住的那一圈补上。停在图上那个镜头，几层叠回去和原图一样；镜头往两边挪，露出来的是补的。
用法：cut.py          存 WORK/层.npz（每层：颜色、透明、在图上哪一块），四核上两分钟"""
import os, sys, time
if __name__ == '__main__': os.environ['OMP_NUM_THREADS'] = '1'          # 四样东西同时补，各占一个核
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import multiprocessing as mp
import cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy import ndimage as ni
from cutout import *
import plan as p
from shapes import BIG, CORD, HANG, FAR, GAPS
S = Sheet(p.W, p.H, p.SCALE, p.MARGIN); k = p.SCALE
ORDER = ('厅', '地', *FAR, '后幕左', '后幕右', '裙E', '裙D', '裙C', '裙B', '盒', '白幕左', '白幕右', '裙A', '黑幕左', '黑幕右', '台口左', '台口右', '板')          # 从远到近
RIM = dict(厅=50, 地=30); TOP = 607; ROW = np.arange(S.H)[:, None] + .5
G = {}
WINDOWS = [[(615, 185), (730, 185), (730, 600), (615, 600)], [(505, 225), (537, 225), (537, 490), (505, 490)], [(807, 225), (839, 225), (839, 490), (807, 490)]]
to_lin = lambda x: np.where(x < .04045, x / 12.92, ((np.maximum(x, 0) + .055) / 1.055) ** 2.4)
to_srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def under(P): return ROW > np.interp(S.x(), P[:, 0], P[:, 1])[None] * k          # 这条线以下
def rim(P, near, r): return P & near & (ni.distance_transform_edt(~(P & ~near)) < r * k)          # 被前头挡住、镜头一挪会露出来的那一圈


def strands(a, zone):
    """线、碎布条：比左右都亮的细东西。"""
    q = g(a); o = ni.gaussian_filter(cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((1, 27), np.uint8)), 1); return zone & (q - o > .022)


def spokes(a, zone):
    """轮子的豁口里看得见后厅，那儿是一片匀的灰：和它差得多的才是辐条。"""
    q = g(a); return zone & (np.abs(q - np.median(q[zone])) > .03) if zone.any() else zone


def plug(m, most=900):
    """中间漏掉的小洞填上。"""
    n, lab, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), connectivity=4); hole = st[:, 4] < most; hole[0] = False; return m | hole[lab]


def masks(a):
    """从近到远描边。返回每样东西抠实的那块、连边上的线一共占哪、前头挡住它的是哪些、所有东西一共占哪、墙上要抹掉的线。"""
    near = np.zeros((S.H, S.W), bool); wipe = near.copy(); board = np.broadcast_to(ROW >= p.EDGE * k, near.shape); far = {n: S.poly(q) for n, (q, _) in FAR.items()}; solid, wide, front = {}, {}, {}
    for n in reversed(ORDER[2:-1]):
        front[n] = near.copy()
        if n in BIG:
            P = S.poly(BIG[n]) & ~board; hid = rim(P, near, 26); seen = P & ~near; b = np.where((near & ~seen)[..., None], a[seen].mean(0), a) if hid.any() else a; f = snap(b, seen | hid, 7, 5, never=board) & ~near | hid; w = grow(f, 4) | S.lines(CORD.get(n, []), 3)
        else:
            q = HANG[n] if n in HANG else dict(body=FAR[n][0], lines=FAR[n][1]); P = S.poly(q['body']); gaps = S.poly(*q.get('gaps', [])); f = snap(a, P, 5 if n in HANG else 3, 4, never=gaps); f = (f | S.poly(*q.get('sure', []))) & ~near; w = grow(f, 5 if n in HANG else 4) & ~thin(gaps, 4) | grow(strands(a, S.poly(*q.get('edge', [])) | S.lines(q.get('lines', []), q.get('thick', 7))), 3) | grow(spokes(a, gaps), 3) | S.poly(*q.get('glow', []), *q.get('dark', []))
            if n in HANG:
                for m in FAR: w &= ~far[m] | P          # 后头那几条小裙子不归前头的管
            w = plug(w) & ~near
        solid[n], wide[n] = f, w; gone = S.lines(HANG.get(n, {}).get('wipe', []), 5) & ~near; near = near | w | gone; wipe |= gone
    return solid, wide, front, near, wipe


def mirror(a, hole, ok):
    """后厅左右对称：补的地方先照镜子，明暗跟着这边四周走。"""
    W = p.W * k; m = p.MARGIN * k; x = np.arange(S.W) - m; off = np.abs(x - W / 2); dx = np.interp(off, [0, 130, 240, 270], [4, 4, 0, 0]); dy = np.interp(off, [0, 130, 240, 270], [0, 0, 4, 4]); X, Y = np.meshgrid((W - 1 - x + dx + m).astype(np.float32), np.arange(S.H, dtype=np.float32)); Y = Y + np.where(x > W / 2, dy, -dy).astype(np.float32); X = np.where(x > W / 2, X, W - 1 - x + dx + m).astype(np.float32)
    get = lambda q, i=cv2.INTER_LINEAR: cv2.remap(q, X, Y, i, borderValue=0); good = get(ok.astype(np.uint8), cv2.INTER_NEAREST) > 0; M = get(a); w = good.astype(np.float32); blur = lambda q: cv2.GaussianBlur(q, (0, 0), 14); low = blur(M * w[..., None]) / np.maximum(blur(w), 1e-3)[..., None]; base = pull(a, ok); base = cv2.GaussianBlur(base, (0, 0), 7); return np.where((hole & good)[..., None], np.clip(base + (M - low), 0, 1), a), hole & good


def hall(a, near, solid):
    """后厅：左右对称的地方照镜子，八音盒背后是一团雾，顺着接过来。返回 (补了一半的, 哪些是后厅, 还要补哪些, 能当样子的)。"""
    up = ~under(p.WALL - (0, .5)); big = np.zeros_like(near)
    for q in BIG: big |= solid[q]
    P = up & ~(ni.distance_transform_edt(big) > RIM['厅'] * k); hole = P & grow(near, 2); ok = cv2.morphologyEx((up & ~grow(near, 3)).astype(np.uint8), cv2.MORPH_OPEN, K(5)) > 0; fog = hole & S.poly([(590, -4), (775, -4), (775, 190), (590, 190)]); b = smooth(a, fog, ok, 9, .8); b, done = mirror(b, hole & ~fog, ok); return b, P, hole & ~fog & ~done, (ok | done | fog) & P


def dust(a, where):
    """后厅墙上零星的亮点子：是裙子边上掉的碎屑，留在墙上不跟着裙子走。压到和四周一样亮。"""
    q = g(a); o = cv2.morphologyEx(q, cv2.MORPH_OPEN, K(7)); n, lab, st, _ = cv2.connectedComponentsWithStats(grow((q - o > .045) & where, 1).astype(np.uint8)); bad = (st[:, 3] < 46) & (st[:, 2] < 16) & (st[:, 4] > 6); bad[0] = False; w = ni.gaussian_filter(grow(bad[lab], 2).astype(np.float32), 1) * where; return a * (1 - w + w * (o / np.maximum(q, .02)) ** 2)[..., None]


def cover(n, want, B, solid, wide):
    """一层在每个点上盖住几成。幕布：抠实的，加上边上刚好够叠出原图的那么一点。挂着的：边上比背后亮的才算它的，黑纱那一块暗的也算。"""
    edge = soft(solid); al = np.maximum(np.clip(least(want, B) * 1.01, 0, 1) * wide, edge)
    if n not in BIG: al = np.where((g(want) > g(B) + .004) | S.poly(*HANG.get(n, {}).get('dark', [])) | (edge > .3), al, edge)
    return np.where(al < .012, 0, al)


def job(n):
    """补一层背后。返回 (哪一层, 从第几列到第几列, 补好的)。"""
    a, near, solid, front = G['a'], G['near'], G['solid'], G['front']
    if n[0] == '厅':
        b, P, rest, ok = G['厅']; m = S.W // 2; c = slice(0, m + 160) if n[1] == '左' else slice(m - 160, S.W); half = np.zeros_like(rest); half[:, :m] = True; half = half if n[1] == '左' else ~half; return n[0], (0, m) if n[1] == '左' else (m, S.W), patch(b[:, c], (rest & half)[:, c], ok[:, c], 60, levels=4, reach=160, steps=120)[:, slice(0, m) if n[1] == '左' else slice(160, None)]
    if n == '地':
        P = G['地']; b = a.copy(); s = np.s_[int(600 * k):int((p.EDGE + 3) * k)]; b[s] = patch(a[s], (grow(P & near, 2) & under(p.WALL))[s], (P & ~grow(near, 3))[s], 5, levels=3, reach=500, steps=120); return n, (0, S.W), b
    near = front[n]; hid = grow(solid[n], 8) & near; x = np.nonzero(solid[n].any(0))[0]; c = slice(max(x.min() - 60, 0), x.max() + 60); return n, (c.start, min(c.stop, S.W)), patch(a[:, c], hid[:, c], (thin(solid[n], 4) & ~grow(near, 3))[:, c], 80, levels=3)


def streaks(b, ok):
    """台面上竖着的一道道是倒影，不是石头的花：拿出来单放一张，镜头挪的时候照倒影走，不跟着石头斜。ok：哪些是台面。返回 (去了倒影的, 倒影有几倍亮，取了对数)。中间那几条砖缝本来就竖，不动。"""
    s = np.s_[TOP * k:int(p.EDGE * k)]; w = ok[s].astype(np.float32)[..., None]; q = np.log(np.maximum(to_lin(b[s]), 1e-3)); tall = lambda x: ni.gaussian_filter1d(x, 11 * k, axis=0, mode='constant'); flat = lambda x: ni.gaussian_filter1d(x, 75 * k, axis=1, mode='nearest'); n = tall(w); up = tall(q * w) / np.maximum(n, 1e-4); m = np.clip(n * 6, 0, 1); wide = flat(up * m) / np.maximum(flat(m), 1e-4); z = (up - wide) * m * ss(95, 150, np.abs(S.x() - p.W / 2))[None, :, None]; o = np.zeros_like(b); o[s] = z; o[s.stop:] = z[-1]; return to_srgb(to_lin(b) / np.exp(o)).clip(0, 1), o


def thread(n, C, al, front):
    """吊线在图上有一截被幕布盖住，镜头一挪就断了头：照着两头接着画。颜色和幕布差不多，停在图上看不出来。"""
    L = HANG.get(n, {}).get('draw', [])
    if not L: return C, al
    m = np.zeros((S.H, S.W), np.uint8)
    for q in L: cv2.polylines(m, [np.round([((u + p.MARGIN) * k * 16, v * k * 16) for u, v in q]).astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    t = m.astype(np.float32) / 255 * .28; t = np.where(al > t, 0, t); al = np.maximum(al, t); return np.where((t > 0)[..., None], (.70, .71, .76), C), al


def main():
    t = time.time(); im = cv2.imread(p.REF)[..., ::-1].astype(np.float32) / 255; a = cv2.copyMakeBorder(im, 0, 0, p.MARGIN * k, p.MARGIN * k, cv2.BORDER_REFLECT); solid, wide, front, near, wipe = masks(a); print('边描好', round(time.time() - t, 1), flush=True)
    G.update(a=a, solid=solid, front=front, near=near); G['厅'] = hall(a, near, solid); floor = under(p.WALL) & (ROW < (p.EDGE + 3) * k); G['地'] = floor & (~near | rim(floor, near, RIM['地'])); solid['厅'], solid['地'] = G['厅'][1], G['地']; print('后厅照好镜子', round(time.time() - t, 1), flush=True); tex = {}
    with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex:
        for n, (x0, x1), b in ex.map(job, ['厅左', '厅右', *[n for n in BIG if (solid[n] & front[n]).any()], '地']): tex.setdefault(n, a.copy())[:, x0:x1] = b
    bits = solid['厅'] & grow(near, 24) & (ROW > 40 * k) & (ROW < 575 * k) & ~S.poly(*WINDOWS); tex['厅'] = dust(tex['厅'], bits); seen = wipe | S.poly(*GAPS)
    for n in ORDER[2:-1]: seen |= cover(n, a, tex['厅'], solid[n], wide[n]) > 0
    veil = S.poly(*[P for q in HANG.values() for P in q.get('dark', [])])          # 黑纱那几块的边上不用留空，留了是一道亮线
    tex['厅'] = dust(np.where(cv2.morphologyEx((solid['厅'] & ~seen & ~grow(seen & ~veil, 1)).astype(np.uint8), cv2.MORPH_OPEN, K(8))[..., None] > 0, a, tex['厅']), bits); print('背后补好', round(time.time() - t, 1), flush=True)          # 其实看得见后厅的点，还用原图的
    o = {}; comp = np.where((ROW < 1)[..., None] | solid['厅'][..., None], tex['厅'], tex['地']); o['厅'], o['厅_框'] = crop(S, tex['厅'], np.where(ROW < 612 * k, 1.0, soft(solid['厅'])) * (ROW < 620 * k)); skin, glow = streaks(tex['地'], floor); o['地'], o['地_框'] = crop(S, skin, soft(under(p.WALL)) * (ROW < (p.EDGE + 3) * k)); o['影'] = (np.clip(glow[TOP * k:int(p.EDGE * k)] / 2 + .5, 0, 1) * 255 + .5).astype(np.uint8)
    for n in ORDER[2:-1]:          # 从远到近叠回去，顺手算每一层的透明和颜色
        f = front[n]; want = np.where(f[..., None], tex.get(n, comp), a); al = np.where(f & ~solid[n], 0, cover(n, want, comp, solid[n], wide[n])); C = colour(want, comp, al); comp = over(comp, C, al); C, al = thread(n, C, al, f); o[n], o[n + '_框'] = crop(S, C, al)
    o['板'], o['板_框'] = crop(S, a, (ROW >= p.EDGE * k).astype(np.float32) * np.ones((1, S.W), np.float32)); np.savez(f'{p.WORK}/层.npz', **o); e = np.abs(comp - a)[:int(p.EDGE * k), p.MARGIN * k:-p.MARGIN * k]; print('叠回去和原图差', round(float(e.mean() * 255), 3), '差过 12 的有', round(float((e.max(-1) * 255 > 12).mean() * 100), 2), '%', round(time.time() - t, 1))
    if '看' in sys.argv: np.savez(f'{p.WORK}/中.npz', a=(a * 255).astype(np.uint8), hall=(tex['厅'] * 255).clip(0, 255).astype(np.uint8), floor=(tex['地'] * 255).clip(0, 255).astype(np.uint8), comp=(comp * 255).clip(0, 255).astype(np.uint8), near=near, **{'s_' + n: q for n, q in solid.items() if n in front}, **{'w_' + n: q for n, q in wide.items()})


if __name__ == '__main__': main()
