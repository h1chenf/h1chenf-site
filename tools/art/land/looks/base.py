"""落到现有场景上的两种画法共用的：取拆好的层、模型上的料归成哪几类、边抹圆了的版面、哪些边要描、哪儿算暗、灯够得着哪儿。
噪声、抹边、描线这些小工具直接用街那边的（street/looks/common.py）。那条街是凑近了看的，这里是游戏的镜头：东西小、零碎多，
所以描线不再一块一块描，改成“前后错开的地方才描”（深度断开），零碎的小件不描。"""
import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); LAND = os.path.dirname(HERE); sys.path[:0] = [LAND]
import cam, layers          # noqa: E402  先占住这两个名字：街那边的 common.py 也 import cam、layers，让它拿到这里的
sys.path[1:1] = [os.path.join(LAND, '..', 'street', 'looks')]
import common          # noqa: E402
from common import ss, mix, rgb, blur, noise, per, lift, relabel, smooth, border, away, strokes, flat, draw, bend, say, W, H          # noqa: E402,F401
SKY = 255
# 模型上的料 → 画的时候当哪一类。村子的料名是 kit.py、village.py 里的；戏台的件名本来就是“料_东西”
ROLE = dict(村={'tile': '瓦', 'wood': '木', 'wood-old': '旧木', 'plank': '板', 'deck': '桥板', 'stone': '石', 'stone-dark': '坎', 'path': '路', 'path-v': '路', 'puddle': '水', 'water': '瀑', 'moss': '苔', 'leaf': '叶',
                'bamboo-g': '竹', 'paper': '纸', 'paper-lit': '纸', 'glow': '亮', 'dark-in': '屋里', 'plaster': '土', 'indigo': '靛', 'indigo-pale': '淡靛', 'hemp': '麻', 'hemp-pale': '淡麻', 'white-cloth': '白布', 'straw': '草',
                'npc-dark': '发', 'skin': '皮', 'brass': '铜', 'iron': '铁', 'steel': '钢', 'leather': '革', 'chili': '椒', 'corn': '苞', 'wax': '蜡', 'thread-taut': '线', 'thread': '线', '墨': '黑'},
            台={'墨': '黑', '黑': '绒'})          # 戏台上“黑”是黑丝绒的幕，这边“黑”留给全黑的主角，幕改叫“绒”


class Scene:
    """取好的数，全是 4K。deep：比人走的那条线往画面里多少米（人身上是 0，天是一万）。"""
    def __init__(s, where, shot):
        s.where, s.shot = where, shot; s.dir = f'{layers.WORK}/{where}/{shot}'; cam.again(f'{s.dir}/镜头.json'); A = np.load(f'{s.dir}/形.npz'); L = np.load(f'{s.dir}/光.npz'); role = ROLE[where]
        s.raw = [str(n) for n in A['名']]; s.names = [role.get(n.split('_')[0], n.split('_')[0]) + '_' + n.split('_', 1)[1] for n in s.raw]; s.mat = np.array([n.split('_')[0] for n in s.names])
        s.hit = A['有']; s.id = A['块'].astype(np.int32); s.kind = np.where(s.hit, A['样'], SKY).astype(np.int32); s.tone = A['深浅']; s.n = A['朝'].astype(np.float32); s.p = A['在']; s.t = A['顺'].astype(np.float32); s.uv = A['量']
        q = s.p - np.float32(cam.EYE); s.far = np.where(s.hit, np.linalg.norm(q, axis=-1), 1e4).astype(np.float32); s.depth = np.where(s.hit, q @ np.float32(cam.FWD), 1e4).astype(np.float32); s.deep = np.where(s.hit, s.p[..., 1] - cam.AT[1], 1e4).astype(np.float32)
        s.light = {k: lift(L[k].astype(np.float32), s.id)[..., 0] for k in L.files}; s.ppm = cam.H / cam.VIEW; common.OUT = f'{s.dir}/画'; say('取好了', len(s.names), '样')
    def of(s, *mats): return s.hit & np.isin(s.kind, [i for i, m in enumerate(s.mat) if m in mats])
    def named(s, *keys): return s.hit & np.isin(s.kind, [i for i, n in enumerate(s.names) if any(k in n for k in keys)])


class Parts:
    """边抹圆了的版面。K：每个像素算哪一样东西（边是圆的）；piece：模型上的哪一块（没抹，只拿来让一块一块深浅不一样）。"""
    def __init__(p, S):
        p.S = S; p.K = common.keep('版面', lambda: smooth(S.kind, 1.6), np.int32); p.piece = S.id; p.mat = np.array(list(S.mat) + [''] * (256 - len(S.mat))); p.mat[SKY] = '天'; p.names = S.names; p.sky = p.K == SKY
        p.near = np.minimum.reduce([S.depth] + [np.roll(S.depth, s, a) for s in (-3, 3) for a in (0, 1)])
    def M(p, *m): return np.isin(p.K, [i for i in range(256) if p.mat[i] in m])          # 按类挑
    def N(p, *k): return np.isin(p.K, [i for i in range(len(p.names)) if any(q in p.names[i] for q in k)])          # 按名字挑
    def edges(p, loose=('叶', '苔', '竹', '草'), plain=('瓦', '坎', '路', '石', '地'), cloth=('白', '绒', '布', '体'), big=.55, small=.10):
        """要描的边。粗：前后错开半米以上的（一样东西的外轮廓）；细：错开一点的、两样东西挨着的、同一块上的折角；
        瓦、路：一片片瓦、一块块石板之间的缝，另外拿去淡淡地带。loose 里的（叶、苔这些）不描；plain 里的不描块和块之间的缝；
        cloth 里的（幕、裙子）只描外轮廓，褶子不一道道描，交给暗的那一版。"""
        S = p.S; K = p.K; fat = lambda m, k=5: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0; thin_ = lambda m: cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        def off(a, b, c, d):          # 挨着的两个像素，各自那一点离对方那个面多远（米）。平着看过去的地面、屋面上相邻两点前后差得多，但还在一个面上，不算错开
            q = S.p[c] - S.p[a]; return np.where(S.hit[a] & S.hit[c], np.maximum(np.abs((S.n[a] * q).sum(-1)), np.abs((S.n[c] * q).sum(-1))), np.where(S.hit[a] | S.hit[c], 1e3, 0)).astype(np.float32)
        sx = off(np.s_[:, :-1], None, np.s_[:, 1:], None); sy = off(np.s_[:-1], None, np.s_[1:], None)
        def step(lo, hi=1e9):
            e = np.zeros((H, W), bool); e[:, 1:] |= (sx > lo) & (sx <= hi); e[1:] |= (sy > lo) & (sy <= hi); return e
        loose_ = fat(p.M(*loose)); Ek = border(K) & ~loose_; n = S.n; crease = np.zeros((H, W), bool)
        a = ((n[:, 1:] * n[:, :-1]).sum(-1) < .55) & (S.id[:, 1:] == S.id[:, :-1]) & S.hit[:, 1:]; crease[:, 1:] |= a; a = ((n[1:] * n[:-1]).sum(-1) < .55) & (S.id[1:] == S.id[:-1]) & S.hit[1:]; crease[1:] |= a
        Ep = border(S.id); pl = thin_(p.M(*plain)); cl = thin_(p.M(*cloth)); thick = step(big) & ~loose_; thin = ((step(small, big) & ~cl) | Ek | (crease & ~pl & ~cl)) & ~loose_ & ~thick
        return dict(粗=tidy(thick, 60), 细=tidy(thin, 40), 瓦=Ep & thin_(p.M('瓦')) & ~step(small), 路=Ep & thin_(p.M('路', '桥板')) & ~step(small), 坎=Ep & thin_(p.M('坎', '石')) & ~step(small))


def tidy(mask, least=46):          # 碎渣一样的小圈不描
    n_, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8); return mask & (st[:, 4] >= least)[lab]
def stroke(mask, w): return ss(.75, -.75, away(mask) - w)          # 沿着 mask 描一道，半边宽 w 个像素
def whole(lit0, least=900, speck=900, s=5):
    """亮的地方收成整的：边抹一下，指甲盖大的暗点、亮点并掉。"""
    lit = blur(lit0.astype(np.float32), s) > .5; n_, lab, st, _ = cv2.connectedComponentsWithStats((~lit).astype(np.uint8), connectivity=4); lit |= (st[:, 4] < least)[lab]; n_, lab, st, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8), connectivity=4); return lit & ~(st[:, 4] < speck)[lab]
def front(S, k=5):
    """每个像素跟前最靠外的那样东西往里退了多少米。一道边两边各是一样东西，线算在靠外的那样头上：照这个数定线的浓淡，
    不然东西左边、上边的线浓，右边、下边的线落在后头的墙上就淡了。"""
    return cv2.erode(np.minimum(S.deep, 1e3).astype(np.float32), np.ones((k, k), np.uint8))
def glow(S, k=7.0, s=26):
    """灯够得着的地方，0 到 1：离灯越近越满。"""
    return (1 - np.exp(-blur(S.light['灯'], s) / k)).astype(np.float32)
def save(img, name): common.save(img, name)
