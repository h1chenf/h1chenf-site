"""把参考图上甲片的荆棘纹、裂纹描成一根根线：找暗的细脊 → 变成骨架线 → 修掉毛刺 → 平滑，带粗细和深浅。
  python lines.py      存 tex/lines.pkl，并出一张叠图 out/lines.png"""
import sys, pickle, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects
from parts import WK
import front
K = front.K; FN = f'{WK}/tex/lines.pkl'; REF = f'{WK}/ref/orig.png'
# 哪些件上描线：基名 → (要多明显才算一根, 最短多长)
WHERE = {'胸甲': (.055, 7), '护颈圈': (.06, 6), '领口弯边L': (.07, 7), '领口弯边R': (.07, 7), '胯甲L': (.05, 6), '胯甲R': (.05, 6), '腰牌': (.05, 5), '腰带上': (.06, 6), '腰带下': (.06, 6), '前襟': (.05, 7), '褶布': (.085, 9), '头盔': (.06, 7), '腿甲': (.055, 7), '胫甲': (.055, 7), '护膝边': (.06, 6), '护膝垫': (.06, 6), '大腿箍': (.06, 6), '小臂护圈': (.06, 6), '护手': (.06, 6), '胯布': (.09, 10), '披风': (.10, 14), '肩甲': (.07, 7), '骑枪': (.055, 7)}
KLO, KHI = .34, .62
def gray(I): return I@np.array([.30, .59, .11], np.float32)
def ridges(L):
    """每个像素：多像一根暗线、线有多粗（像素）、线朝哪。"""
    g = np.log(L+.06); g = g-cv2.GaussianBlur(g, (0, 0), 9*K); R = np.zeros_like(g); S = np.zeros_like(g); T = np.zeros_like(g)
    for s in (.6, .85, 1.2, 1.7, 2.3):
        a = cv2.GaussianBlur(g, (0, 0), s*K); xx = cv2.Sobel(a, cv2.CV_32F, 2, 0, ksize=3)/4*K*K; yy = cv2.Sobel(a, cv2.CV_32F, 0, 2, ksize=3)/4*K*K; xy = cv2.Sobel(a, cv2.CV_32F, 1, 1, ksize=3)/4*K*K; m, d = (xx+yy)/2, np.sqrt(((xx-yy)/2)**2+xy**2); l1, l2 = m+d, m-d; r = np.maximum(l1-1.1*np.abs(l2), 0)*s**1.7; k = r > R; R = np.where(k, r, R); S = np.where(k, s, S); T = np.where(k, .5*np.arctan2(2*xy, xx-yy)+np.pi/2, T)
    return R, S, T
def along(R, T, half=4.2, n=16):
    """顺着线的方向抹一抹：断断续续的一根连成一根，孤零零的噪点压下去。"""
    O = np.zeros_like(R); r = int(np.ceil(half*K)); yy, xx = np.mgrid[-r:r+1, -r:r+1].astype(np.float32)
    for i in range(n):
        a = np.pi*i/n; u, v = xx*np.cos(a)+yy*np.sin(a), -xx*np.sin(a)+yy*np.cos(a); k = np.exp(-(u/(half*K*.5))**2-(v/(.33*K))**2); k /= k.sum(); O = np.maximum(O, cv2.filter2D(R*np.maximum(np.cos(2*(T-a)), 0)**2, cv2.CV_32F, k))
    return O
def link(L, R, thr, reach=15.):
    """线头接线头：在响应图上找最省力的路，够明显就补上中间那段。"""
    from skimage.graph import route_through_array
    P = np.vstack([o['P'] for o in L]); own = np.repeat(np.arange(len(L)), [len(o['P']) for o in L]); part = np.array([o['part'] for o in L]); done = set(); add = []
    for i, o in enumerate(L):
        for e in (0, 1):
            if o['ends'][e] != 1: continue
            q, nx = (o['P'][0], o['P'][min(3, len(o['P'])-1)]) if e == 0 else (o['P'][-1], o['P'][max(-4, -len(o['P']))]); d = (q-nx)/max(np.linalg.norm(q-nx), 1e-9); v = P-q; l = np.linalg.norm(v, axis=1); ok = np.flatnonzero((l < reach) & (l > .3) & (own != i) & (part[own] == part[i]) & ((v@d) > .25*l))
            if not len(ok): continue
            best = None; x0, y0 = ((q-reach-3)*K).astype(int).clip(0); W = R[y0:y0+int(2*(reach+3)*K), x0:x0+int(2*(reach+3)*K)]; cost = 1/(.02+W/thr); src = tuple(((q*K).astype(int)-[x0, y0])[::-1].clip(0, np.array(W.shape)-1))
            for j in ok[np.argsort(l[ok])][::4][:8]:
                dst = tuple(((P[j]*K).astype(int)-[x0, y0])[::-1].clip(0, np.array(W.shape)-1)); p, c = route_through_array(cost, src, dst, fully_connected=True, geometric=True); c /= max(len(p), 1)
                if best is None or c < best[0]: best = (c, np.array(p), j)
            if best is None or best[0] > 1/(.02+.42) or len(best[1]) < 3 or (i, own[best[2]]) in done: continue
            p = smooth(best[1][:, ::-1]+[x0, y0], 1.1*K)[::2]; p = np.vstack([p, best[1][-1:, ::-1]+[x0, y0]]); w0, w1 = o['w'][0 if e == 0 else -1], L[own[best[2]]]['w'].mean(); n = len(p); done |= {(i, own[best[2]]), (own[best[2]], i)}; o['ends'] = (3, o['ends'][1]) if e == 0 else (o['ends'][0], 3); add.append(dict(part=o['part'], P=(p+.5)/K, w=np.linspace(w0, w1, n), r=np.full(n, thr), ends=(3, 3)))
    return L+add
def trace(m):
    """骨架图 → 一条条折线（像素坐标）。"""
    ys, xs = np.nonzero(m); idx = -np.ones(m.shape, np.int64); idx[ys, xs] = np.arange(len(ys)); h, w = m.shape; nb = []
    for dy, dx in ((-1, 0), (0, 1), (1, 0), (0, -1), (-1, -1), (-1, 1), (1, 1), (1, -1)):
        y, x = ys+dy, xs+dx; ok = (y >= 0) & (y < h) & (x >= 0) & (x < w); q = np.where(ok, idx[np.clip(y, 0, h-1), np.clip(x, 0, w-1)], -1)
        if dy and dx: s1, s2 = idx[ys, np.clip(xs+dx, 0, w-1)], idx[np.clip(ys+dy, 0, h-1), xs]; q = np.where((s1 >= 0) | (s2 >= 0), -1, q)      # 斜着的邻居要是能直着走到就不算
        nb.append(q)
    nb = np.stack(nb, 1); N = [row[row >= 0] for row in nb]; deg = np.array([len(r) for r in N]); used = set(); out = []
    def walk(a, b):
        p = [a, b]
        while deg[p[-1]] == 2: n = N[p[-1]]; c = n[0] if n[0] != p[-2] else n[1]; p.append(c); 
            # 走到岔口或线头为止
        return p
    for a in np.flatnonzero(deg != 2):
        for b in N[a]:
            if (a, b) in used: continue
            p = walk(a, b); used.add((a, b)); used.add((p[-1], p[-2])); out.append((np.stack([xs[p], ys[p]], 1), deg[a], deg[p[-1]]))
    return out
def smooth(P, s):
    P = P.astype(float)
    if len(P) < 5: return P
    Q = np.stack([ndi.gaussian_filter1d(np.r_[2*P[0, k]-P[1:int(4*s)+2, k][::-1], P[:, k], 2*P[-1, k]-P[-int(4*s)-2:-1, k][::-1]], s) for k in (0, 1)], 1); n = len(P[1:int(4*s)+2]); return Q[n:n+len(P)]
def main():
    I = np.asarray(Image.open(REF).convert('RGB'), np.float32)/255; L = cv2.resize(gray(I), (front.W*K, front.H*K), interpolation=cv2.INTER_CUBIC).clip(0, 1); ID, N, Z, E, names = front.load(); R, S, T = ridges(L); R = along(R, T); out = []; keep = np.zeros(ID.shape, bool); hi = np.zeros(ID.shape, bool)
    for k, n in enumerate(names):
        b = n.split('_')[0]; w = WHERE.get(n, WHERE.get(b))
        if w is None: continue
        r = (ID == k) & (E > 2.0); keep |= r & (R > w[0]*KLO); hi |= r & (R > w[0]*KHI)
    lb, c = ndi.label(keep, np.ones((3, 3))); ok = np.unique(lb[hi]); keep = np.isin(lb, ok[ok > 0]); keep = remove_small_objects(keep, max_size=16*K); sk = skeletonize(keep); 
    for it in range(3):      # 剪毛刺：一头是线头、又短的去掉，剪完再连
        P = trace(sk); cut = 0
        for p, da, db in P:
            if (da == 1) != (db == 1) and len(p) < (3.2+1.2*it)*K: q = p[1:-1] if len(p) > 2 else p[:0]; e = p[0] if da == 1 else p[-1]; sk[q[:, 1], q[:, 0]] = False; sk[e[1], e[0]] = False; cut += 1
        sk = skeletonize(sk)
        if not cut: break
    for p, da, db in trace(sk):
        k = int(np.bincount(np.maximum(ID[p[:, 1], p[:, 0]], 0)).argmax()); n = names[k]; w = WHERE.get(n, WHERE.get(n.split('_')[0]))
        if w is None or (len(p) < w[1]*K and da == 1 and db == 1) or len(p) < 4: continue
        r = R[p[:, 1], p[:, 0]]; s = S[p[:, 1], p[:, 0]]; q = smooth(p, 1.1*K); st = max(1, K*2//3); i = np.r_[np.arange(0, len(q)-1, st), len(q)-1]; out.append(dict(part=n, P=(q[i]+.5)/K, w=ndi.gaussian_filter1d(s, 2*K, mode='nearest')[i]*.62, r=ndi.gaussian_filter1d(r, 2*K, mode='nearest')[i], ends=(int(da), int(db))))
    out = link(tidy(out), R, .05); pickle.dump(out, open(FN, 'wb')); print(len(out), '根，总长', int(sum(np.linalg.norm(np.diff(o['P'], axis=0), axis=1).sum() for o in out)))
    from collections import Counter
    c = Counter(); [c.update({o['part']: int(np.linalg.norm(np.diff(o['P'], axis=0), axis=1).sum())}) for o in out]; print(c.most_common(40)); return out
def tidy(L):
    """去掉描错的：贴着轮廓走的（压边、影子）、正中那道棱、布上的褶子。"""
    ID, _, _, E, names = front.load(); gy, gx = np.gradient(cv2.GaussianBlur(E, (0, 0), 2*K)); out = []
    for o in L:
        P, n = o['P'], o['part']; b = n.split('_')[0]; x, y = (P[:, 0]*K-.5).round().astype(int), (P[:, 1]*K-.5).round().astype(int); d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); g = np.stack([gx[y, x], gy[y, x]], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9); along = np.abs((d*g).sum(1)) < .5; bad = (E[y, x] < 7) & along | (E[y, x] < 3.4); m = P.mean(0); L_ = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); st = np.linalg.norm(P[-1]-P[0])/max(L_, 1e-6)
        if b in ('胸甲', '腰牌', '前襟', '护颈圈', '头盔', '胫甲'): bad |= (np.abs(P[:, 0]-405.5) < (4.6 if b == '前襟' else 2.6)) & (np.abs(d[:, 1]) > .75)
        if b in ('披风', '胯布', '头巾') or b == '骑枪' and (m[1] > 205 or abs(m[0]-213.5) < 2.5) or b == '褶布' and (m[1] < 322 or (st > .96 and L_ > 14)) or b == '前襟' and (m[1] > 960 or (690 < m[1] < 790) or (st > .97 and abs(d[:, 1]).mean() > .93 and L_ > 16)): continue
        bad = ndi.binary_closing(np.pad(bad, 2), np.ones(5))[2:-2]; lb, c = ndi.label(~bad)
        for i in range(1, c+1):
            k = np.flatnonzero(lb == i)
            if len(k) > 2 and np.linalg.norm(np.diff(P[k], axis=0), axis=1).sum() > 4: out.append({**o, 'P': P[k], 'w': o['w'][k], 'r': o['r'][k], 'ends': (1 if k[0] else o['ends'][0], 1 if k[-1] < len(P)-1 else o['ends'][1])})
    return out
def barbs(P, w, r, gap=(4.5, 9.5), size=(2.8, 5.6)):
    """沿一根枝子长小刺，左一根右一根，尖朝前。返回 [(点, 半宽)]。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; o = []; t = r.uniform(1., gap[1]); sd = r.choice([-1, 1])
    while t < s[-1]-1.5:
        p = np.array([np.interp(t, s, P[:, k]) for k in (0, 1)]); q = np.array([np.interp(min(t+1., s[-1]), s, P[:, k]) for k in (0, 1)]); d = (q-p)/max(np.linalg.norm(q-p), 1e-9); W = np.interp(t, s, w); a = np.radians(r.uniform(38, 68))*sd; e = np.array([d[0]*np.cos(a)-d[1]*np.sin(a), d[0]*np.sin(a)+d[1]*np.cos(a)]); l = r.uniform(*size)*np.clip(W/1.1, .55, 1.25); m = p+e*l*.5+d*l*.06; o.append((np.array([p, m, p+e*l+d*l*.22]), np.array([W*.85, W*.42, .05]))); t += r.uniform(*gap)*(.7 if W > .9 else 1.1); sd = -sd if r.random() < .75 else sd
    return o
# 胯甲上那棵荆棘树：自动描不清楚，照图一笔笔点出来（右半边，左半边镜过去）。[(x, y, 半宽)…]
TREE = [[(303, 603, 1.9), (303, 592, 1.7), (302.5, 582, 1.4), (303, 572, .9), (301.5, 562, .3)],
        [(303, 600, 1.6), (305, 592, 1.5), (310, 585, 1.4), (317, 581.5, 1.3), (323, 584, 1.25), (327, 590, 1.1), (328.5, 596, .95), (331.5, 604, .75), (332, 613, .7), (334, 622, .75), (339, 631, .95)],
        [(304.5, 598, 1.3), (308, 590.5, 1.2), (314, 586.5, 1.1), (320, 587, 1.), (324.5, 592, .95), (325.5, 600, .9), (324, 610, .8), (320.5, 619, .7), (319, 628, .6), (323.5, 637, .65), (329, 645, .75), (330.5, 648, .7)],
        [(302, 590, 1.2), (297, 585.5, 1.), (292, 585, .95), (288, 591, .85), (284.5, 599, .7), (281, 609, .3)], [(293, 586, .9), (294.5, 576, .8), (293.8, 566, .6), (295.5, 555, .2)],
        [(305, 590, 1.), (308.5, 580, .9), (311, 571, .75), (314, 561.5, .5), (319, 554, .15)], [(302, 600, 1.3), (299, 611, 1.), (296, 621, .8), (293, 632, .65), (291, 645, .5), (289, 657, .2)],
        [(339, 631, 1.), (341.5, 640, .9), (345.5, 648, .7), (349, 653, .25)], [(339, 632, 1.), (334.5, 640, .85), (330.5, 647, .8), (327.5, 654.5, .6), (322, 658, .2)],
        [(342.5, 566, .7), (342, 576, .6), (344, 586, .7), (342.5, 598, .6), (343, 610, .7), (342, 621, .7), (340, 631, .9)], [(318, 507, .35), (322, 517, .7), (326.5, 528, .8), (331.5, 538.5, .8), (337, 549, .8), (341.5, 557.5, .8), (343, 566, .7)],
        [(323, 520, .55), (319.5, 529, .4), (316.5, 536, .12)], [(314, 537, .15), (307, 545, .5), (303, 551, .55), (300.5, 560, .15)], [(326.5, 530, .5), (328, 540, .35), (331, 549, .12)], [(309, 582, .6), (308, 573, .45), (306, 566, .1)], [(320, 586, .6), (320, 579, .4), (321, 574, .1)], [(326, 588, .5), (331, 586, .4), (335, 582, .1)]]
# 胸口正中、腰牌、前襟、护膝、小腿、鞋面：这些地方自动描出来像虫子，也照图点。写的是图上偏右（他左手）那半边，(镜轴 x2, 只留哪段自动描的, 笔画)
HAND = {'胸甲': (816, None, [
            [(409.5, 292, .25), (412, 300, .6), (416, 304.5, .7), (419.5, 311, .6), (423.5, 318, .2)], [(412, 300, .5), (411, 307, .5), (413, 313, .35), (417, 318, .1)], [(409, 320.5, .5), (417, 321.5, .75), (426, 322, .8), (436, 321, .75), (444, 319, .6), (450, 316, .3)],
            [(410, 324, .4), (414, 328, .75), (419, 330.8, .6), (424, 330.5, .15)], [(439, 321, .6), (432, 325.5, .65), (426, 330, .65), (421.5, 336, .7), (419, 343, .7), (417.5, 351, .7), (415, 359, .65), (414, 367, .6), (417, 374, .6), (419.5, 381, .2)],
            [(421.5, 336, .5), (425, 334.5, .55), (429, 336, .15)], [(419, 343, .5), (423, 340, .5), (428, 340.5, .1)], [(410, 330, .3), (411.5, 338, .6), (414, 345, .65), (412, 354, .7), (414, 362, .7), (411.5, 371, .7), (414.5, 379, .7), (412, 388, .7), (411, 396, .7), (413.5, 404, .75), (417, 412, .75), (420, 420, .8), (421, 428, .3)],
            [(414, 345, .5), (417, 341, .45), (418, 336, .1)], [(412, 354, .5), (409.5, 349, .4), (409, 344, .1)], [(414.5, 379, .5), (418, 383, .5), (419, 388, .15)], [(411, 396, .5), (409, 402, .45), (410, 409, .1)]]),
        '头盔_面甲': (816, None, [
            [(402, 108, .1), (397, 120, .45), (391, 132, .6), (386, 145, .65), (381, 158, .7), (377.5, 172, .75), (376.5, 186, .75), (378, 200, .7), (382, 215, .65), (387, 232, .55), (391, 248, .4), (394, 262, .1)], [(386, 145, .45), (382.5, 137, .4), (384.5, 127, .08)], [(391, 132, .4), (395, 137, .35), (396, 146, .08)], [(376.5, 186, .5), (381, 190, .4), (383, 198, .08)], [(382, 215, .5), (379, 224, .45), (381, 234, .08)], [(387, 232, .4), (392, 236, .3), (394, 244, .06)]]),
        '头盔_侧刺': (816, None, [[(376, 176, .6), (370, 173, .6), (363, 176, .45), (357, 181, .1)], [(376, 188, .6), (370, 189, .55), (365, 184, .4), (360, 185, .1)], [(370, 189, .4), (369, 196, .35), (365, 200, .08)]]),
        '腰牌': (812, (0, 0), [
            [(406, 544, .3), (408, 536, .9), (411, 528, 1.1), (414, 520, 1.), (416, 514, .7), (415.5, 508, .2)], [(406.3, 540, .3), (407, 531, .8), (408, 521, .9), (408.5, 512, .5), (407.5, 505, .1)], [(407, 542, .3), (412, 533.5, .9), (417, 527, 1.1), (422, 522, 1.05), (428, 519.5, .9), (434, 520, .6), (438, 523, .15)],
            [(417, 527, .8), (421, 528.5, .7), (423, 525.5, .5), (420.5, 523, .15)], [(408, 543, .4), (418, 539.5, .8), (428, 536, .9), (437, 531.5, .85), (445, 526.5, .5)], [(428, 536, .6), (426, 530, .6), (429, 525.5, .45), (433, 526, .1)], [(414, 520, .6), (418, 516, .55), (422, 514.5, .1)], [(437, 531.5, .5), (436, 526.5, .4), (439.5, 522, .1)]]),
        '前襟': (811, (640, 795), [
            [(446, 532, .5), (437, 538, .9), (429, 545, 1.), (421.5, 553, .95), (415.5, 561, .85), (411, 569, .6), (408.5, 577, .2)], [(443, 538, .5), (435, 547, .8), (430.5, 557, .8), (427, 565.5, .8), (422, 573.5, .75), (419, 581, .7), (415.5, 590, .65), (412, 599, .6), (408.5, 608, .5), (407, 616, .15)],
            [(414, 541, .5), (411.5, 551, .75), (409.5, 560, .75), (410.5, 569, .7), (412.5, 577, .65), (414, 585, .5), (416.5, 592, .1)], [(410.5, 569, .5), (408.5, 578, .55), (407.5, 588, .5), (408, 598, .4), (407, 607, .1)], [(427, 565.5, .5), (431.5, 566, .5), (433, 559, .35), (433.5, 552, .1)], [(419, 581, .4), (419.5, 591, .4), (421.5, 600, .35), (424, 608, .1)],
            [(429, 545, .5), (424.5, 542, .5), (421, 538, .15)], [(421.5, 553, .5), (425, 556.5, .55), (423.5, 561, .35), (419.5, 562, .1)], [(406.5, 632, .5), (408.5, 622, .55), (410.5, 614, .5), (414.5, 612, .12)], [(408.5, 622, .4), (412.5, 624, .4), (416.5, 629, .1)], [(415.5, 561, .4), (415, 567, .4), (418, 571, .1)],
            [(405.5, 800, .3), (407, 811, .7), (408, 820, .8), (406.5, 830, .8), (407.5, 840, .85), (406.3, 851, .9), (406.5, 862, .85), (406, 874, .8), (406.5, 886, .75), (406, 898, .65), (406.2, 910, .5), (405.8, 922, .15)], [(408, 820, .7), (412.5, 822, .5), (417, 820.5, .12)], [(408, 820, .5), (410.5, 814, .4), (410, 808, .1)],
            [(439, 817, .4), (433, 823, .7), (429, 830.5, .8), (426.5, 838, .8), (421.5, 844, .85), (415, 848.5, .9), (410, 853, .9), (406.8, 860, .5)], [(433, 823, .5), (437, 810.5, .4), (440, 802, .1)], [(429, 830.5, .45), (434, 831, .4), (438, 828, .1)], [(421.5, 844, .45), (425.5, 847, .4), (430, 846, .1)],
            [(421.5, 858, .15), (416.5, 863.5, .7), (411.5, 868.5, .8), (407, 875, .5)], [(424, 870, .1), (418.5, 875, .5), (412, 879.5, .65), (407, 886, .5)], [(420, 884, .12), (415.5, 889, .6), (410.5, 893, .7), (406.6, 899, .5)], [(416, 898, .12), (412.5, 902, .5), (409, 905.5, .55), (406.2, 911, .4)], [(416.5, 863.5, .4), (417.5, 868, .35), (421, 871, .08)]]),
        '护膝': (811, (0, 0), [
            [(311, 778, .1), (316, 784, .3), (320, 790.5, .4), (324.5, 797, .4), (329.5, 803.5, .35), (334, 812, .1)], [(309, 784, .1), (313, 790, .3), (311.5, 797, .28), (314, 804, .1)], [(306.5, 807, .1), (313, 805, .28), (317.5, 800.5, .28), (320, 790.5, .1)], [(313, 805, .25), (319.5, 810, .3), (324, 819, .1)], [(333, 822, .15), (326, 830, .4), (319.5, 839, .45), (314, 848.5, .4), (310.5, 858, .35), (308, 868, .1)],
            [(326, 830, .3), (330.5, 838, .35), (324.5, 849, .38), (318, 860, .35), (312.5, 869, .1)], [(319.5, 839, .25), (314, 834, .25), (309, 836, .08)], [(281, 827, .1), (286, 835.5, .38), (290.5, 846, .4), (296, 857, .38), (300, 869, .3), (302, 881, .1)], [(290.5, 846, .25), (287, 854, .28), (292, 865, .1)], [(291, 794, .1), (287, 804, .3), (283, 815, .1)]]),
        '胫甲': (811, (0, 0), [
            [(304.5, 899, .15), (309, 905, .5), (312, 911.5, .55), (310.5, 918, .5), (306.5, 925, .5), (305, 933, .4), (304, 943, .1)], [(325.5, 899, .15), (321, 907, .5), (317, 914, .55), (313, 920.5, .55), (309, 927, .5), (306, 935, .15)], [(313, 920.5, .4), (318, 921.5, .3), (321, 919, .08)],
            [(337.5, 911, .15), (333, 919.5, .5), (329, 926, .55), (326, 933, .55), (321, 941, .55), (316, 949, .5), (313, 957.5, .45), (310, 965, .35), (307, 973, .08)], [(329, 926, .38), (326, 919, .35), (327.5, 911, .08)], [(316, 949, .35), (319, 955, .3), (318, 963, .08)], [(297.5, 900, .1), (296, 911, .35), (298.5, 923, .4), (302, 935, .3), (303.5, 947, .08)], [(298.5, 923, .28), (294.5, 929, .25), (295, 938, .08)], [(308, 990, .08), (309.5, 1001, .28), (307.5, 1012, .08)]]),
        '鞋': (811, (0, 0), [
            [(275, 1111.5, .08), (281.5, 1113, .35), (287, 1112, .4), (293, 1117, .4), (296.5, 1123.5, .35), (295, 1129, .1)], [(287, 1112, .3), (284, 1108, .28), (279.5, 1108.5, .08)], [(302, 1106, .1), (304, 1113.5, .35), (301, 1120, .32), (296.5, 1123.5, .1)], [(273, 1124, .08), (280, 1128, .3), (288, 1127, .08)], [(303.5, 1069, .08), (301, 1077, .3), (303.5, 1085, .08)], [(301, 1077, .22), (296, 1080, .22), (293, 1086, .06)], [(304, 1034, .08), (309, 1044, .3), (315, 1054.5, .3), (318, 1062, .08)], [(309, 1044, .22), (306.5, 1052, .25), (309, 1059, .06)]])}
def strokes(L=None, seed=3):
    """描下来的线 → 要画的笔画：(粗枝, 细纹)。粗的凸起来带小刺，细的是裂纹。"""
    L = pickle.load(open(FN, 'rb')) if L is None else L; A, B = {}, {}; r = np.random.default_rng(seed)
    for o in L:
        P, w = o['P'], o['w'].copy(); n = len(P); t = np.linspace(0, 1, n); l = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); k = min(.5, 11/l)
        if l < 11 and o['ends'][0] == 1 and o['ends'][1] == 1: continue      # 孤零零一小截，像虫子，不要
        if o['ends'][0] == 1: w = w*np.interp(t, [0, k], [.06, 1])
        if o['ends'][1] == 1: w = w*np.interp(t, [1-k, 1], [1, .06])
        b = o['part']; w = w*(.55 if b.startswith('腿甲') else 1.); big = w.mean() > .62 or o['r'].mean() > .095 and not b.startswith('腿甲')
        if big: w = np.maximum(w*.92, .2); P, w = gnarl(P, w, r); A.setdefault(b, []).append((P, w)); A[b] += barbs(P, w, r)
        else: B.setdefault(b, []).append((P, np.minimum(w, .5)*.8))
    from scipy.interpolate import CubicSpline
    for k, (ax, keep, S) in {'胯甲': (811, (0, 0), TREE), **HAND}.items():
        if keep: ok = lambda q: all(keep[0] < y < keep[1] for y in q[0][:, 1]); [d.__setitem__(n, [q for q in v if ok(q)]) for d in (A, B) for n, v in d.items() if n.startswith(k)]
        for q in S:
            q = np.array(q, float); u = np.arange(len(q)); t = np.linspace(0, len(q)-1, 6*(len(q)-1)+1); c = CubicSpline(u, q, bc_type='natural')(t); w = np.maximum(np.interp(t, u, q[:, 2]), .05)
            for sd in (0, 1):
                P = np.stack([ax-c[:, 0] if sd else c[:, 0], c[:, 1]], 1)
                if q[:, 2].max() < .46: B.setdefault(k, []).append((P, w))
                else: A.setdefault(k, []).append((P, w)); A[k] += barbs(P, w, r, (3.5, 7.5) if k != '胯甲' else (4., 8.))
    return A, B
def gnarl(P, w, r):
    """枝子不是光溜溜的管子：走两步折一下，粗细也不匀。"""
    from noise import rough
    if len(P) < 4: return P, w
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if s[-1] < 6: return P, w
    Q = rough(P, .55*min(1, w.mean()/.7), .8, int(r.integers(1e6)), 5.); u = np.linspace(0, s[-1], len(Q)); n = int(s[-1]/3.1)+3
    return Q, np.interp(u, s, w)*(1+.16*np.interp(u/3.1, np.arange(n), r.normal(size=n)))
def grow(W, H, r, dens=.07, w0=1.25, up=-1., wrap=False):
    """在 W x H 的一块平面上长出一丛荆棘枝：从边上起，弯着往里伸，碰到别的枝就接上，围成一格一格。返回 (粗枝, 细纹)。"""
    G = 3.; occ = {}; big, thin = [], []; tot = 0.; want = dens*W*H; ins = lambda p: -2 < p[0] < W+2 and -2 < p[1] < H+2
    def near(p, me, d):
        c = (p//G).astype(int); k = int(np.ceil(d/G)); best = None
        for i in range(-k, k+1):
            for j in range(-k, k+1):
                for q, o in occ.get((c[0]+i, c[1]+j), ()):
                    if o in me: continue
                    l = np.hypot(*(q-p))
                    if l < d and (best is None or l < best[0]): best = (l, q)
        return best
    def stem(p, a, L, w, me, depth):
        nonlocal tot
        P = [np.array(p, float)]; k = r.normal(0, .02); st = 2.6; fk = r.uniform(10, 20); own = len(big)+len(thin)+1000*depth+int(r.integers(1e9)); mine = {own, *me}; forks = []; n = 0
        while n*st < L:
            k = .8*k+r.normal(0, .028); a += k+(r.normal(0, .22) if r.random() < .10 else 0); q = P[-1]+st*np.array([np.cos(a), np.sin(a)]); n += 1
            if not ins(q): break
            h = near(q, mine, 3.4) if n > 2 else None
            if h: P.append(h[1]); break
            P.append(q); fk -= st
            if fk < 0 and depth < 3: forks.append((q.copy(), a, L-n*st, n)); fk = r.uniform(11, 24)
        P = np.array(P)
        if len(P) < 4: return
        s = np.linspace(0, 1, len(P)); ww = w*(1-.62*s)*(1+.08*r.normal(size=len(P))); [occ.setdefault(tuple((q//G).astype(int)), []).append((q, own)) for q in P]; tot += st*len(P); (big if w > .45 else thin).append((P, ww))
        for q, b, l, n in forks:
            sd = r.choice([-1, 1]); l2 = max(l*r.uniform(.45, .9), r.uniform(14, 30)); stem(q, b+sd*np.radians(r.uniform(32, 62)), l2, w*(1-.62*n*st/L)*r.uniform(.55, .85), mine, depth+1)
    for _ in range(400):
        if tot > want: break
        e = r.random()*(2*W+2*H); p, a = ((e, 0.), np.pi/2) if e < W else (((e-W, H), -np.pi/2) if e < 2*W else (((0., e-2*W), 0.) if e < 2*W+H else ((W, e-2*W-H), np.pi))); stem(np.array(p, float), a+r.normal(0, .45), r.uniform(.5, 1.1)*max(40, min(W, H))*1.2, w0*r.uniform(.6, 1.1), set(), 0)
    b2 = []
    for P, w in big: P, w = gnarl(smooth(P, 1.), w*.85, r); b2 += [(P, w)]+barbs(P, w, r)
    return b2, [(smooth(P, 1.), np.minimum(w, .42)) for P, w in thin]
def relief(big, thin, shape, k, org=(0, 0)):
    """笔画 → 四张画布：凸多高（单位）、枝子盖了多少、裂纹和枝子根下的暗缝、枝子顶上那道棱。"""
    from noise import lines as seg, fbm
    H = np.zeros(shape, np.float32); M = np.zeros(shape, np.float32); C = np.zeros(shape, np.float32); R = np.zeros(shape, np.float32)
    if big:
        D, I, T = seg(big, shape, k, org, 5.); off = np.r_[0, np.cumsum([len(p) for p, _ in big])]; w = np.concatenate([np.broadcast_to(np.asarray(x, float), (len(p),)) for p, x in big]); i = off[np.maximum(I, 0)]+T; a = np.floor(i).astype(int); f = i-a; W = np.where(I >= 0, w[a]*(1-f)+w[np.minimum(a+1, len(w)-1)]*f, 1.).astype(np.float32); d = np.clip((D+W)/np.maximum(W, .05), 0, 1); H = np.where(I >= 0, (1-d**1.25)*W*1.25, 0).astype(np.float32); R = (np.clip((.42-d)/.42, 0, 1)*(I >= 0)).astype(np.float32); M = np.clip(.5-D*k, 0, 1)*(I >= 0); C = np.exp(-np.maximum(D, 0)/.75)*(D > -.4)*np.clip(W/.8, .2, 1)*(I >= 0)*.8
    if thin: D, I, T = seg(thin, shape, k, org, 3.); c = np.clip(.9-D*k*.9, 0, 1)*(I >= 0); C = np.maximum(C, c*.75); H = H-c*.35*(1-M)
    return H, M.astype(np.float32), C.astype(np.float32), R
def overlay(L, box, k, fn):
    I = Image.open(REF).convert('RGB').crop(box); a = np.asarray(I.resize(((box[2]-box[0])*k, (box[3]-box[1])*k), Image.LANCZOS)).copy(); b = a.copy()
    for o in L: q = ((o['P']-box[:2])*k*16).astype(np.int32); cv2.polylines(b, [q.reshape(-1, 1, 2)], False, (220, 30, 30) if o['r'].mean() > .09 else (30, 90, 220), max(1, int(round(o['w'].mean()*k*.8))), cv2.LINE_AA, 4)
    Image.fromarray(np.hstack([a, b])).save(fn)
if __name__ == '__main__':
    L = main() if 'only' not in sys.argv else pickle.load(open(FN, 'rb')); overlay(L, (300, 230, 510, 560), 5, f'{WK}/out/lines.png'); overlay(L, (290, 500, 530, 900), 4, f'{WK}/out/lines2.png'); A, B = strokes(L); H, M, C, _ = relief(sum(A.values(), []), sum(B.values(), []), (front.H*4, front.W*4), 4); gy, gx = np.gradient(H*4); n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); s = np.clip(n@np.array([.45, -.55, .70]), 0, 1)*.8+.25; v = (s*(1-.35*M)*(1-.6*C))[..., None]*np.array([.80, .80, .83]); Image.fromarray((np.clip(v[230*4:560*4, 300*4:510*4], 0, 1)*255).astype(np.uint8)).save(f'{WK}/out/relief.png'); Image.fromarray((np.clip(v[500*4:900*4, 290*4:530*4], 0, 1)*255).astype(np.uint8)).save(f'{WK}/out/relief2.png'); print({k: len(v) for k, v in A.items()})
