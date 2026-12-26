"""套色、淡彩两种画法共用的：边抹圆了的块、每块是什么东西、哪些边要描、太阳或月亮照得到哪儿、月亮画在哪儿。"""
from common import *
LEAF, POOL, SKY = 250, 251, 255


class Parts:
    def __init__(p, S):
        raw = np.where(S.of('叶', '花', '蕊'), 0, S.id.astype(np.int64) * 256 + S.kind); raw[S.pool] = -S.pool_id[S.pool] - 1; raw[~S.hit & ~S.pool] = -9_000_000          # 叶子和花不分块，整片算一样
        C = keep('套色_块', lambda: smooth(raw, 1.6), np.int64); C = mend(C, S, np.minimum.reduce([S.far] + [np.roll(S.far, s, a) for s in (-3, 3) for a in (0, 1)])); p.C = C; p.kind = np.where(C > 0, C & 255, np.where(C == 0, LEAF, np.where(C == -9_000_000, SKY, POOL))).astype(np.int32); p.piece = np.where(C > 0, C >> 8, 0)
        p.mat = np.array([n.split('_')[0] for n in S.names] + [''] * (256 - len(S.names))); p.mat[LEAF], p.mat[POOL], p.mat[SKY] = '叶', '水', '天'; p.names = S.names; p.S = S
        p.sky, p.pool, p.leaf = p.kind == SKY, p.kind == POOL, p.kind == LEAF; p.near = np.minimum.reduce([S.far] + [np.roll(S.far, s, a) for s in (-3, 3) for a in (0, 1)])
    def M(p, *m): return np.isin(p.kind, [i for i in range(256) if p.mat[i] in m])          # 按料挑
    def N(p, *k): return np.isin(p.kind, [i for i in range(len(p.names)) if any(q in p.names[i] for q in k)])          # 按名字挑
    def sun(p, least=.115, key='日', speck=900):          # speck：照到的地方小于这么多像素就不算（夜里从瓦缝漏下来的一小块月光）
        """太阳（夜里是月亮，key='月'）照得到的地方，边是整的：瓦顶整片算，碎的小块并掉。"""
        S = p.S; sun = S.light[key].mean(-1); lit0 = (sun > least).astype(np.float32); roof = p.M('瓦'); soft = lambda m, s: blur(lit0 * m, s) / np.maximum(blur(m.astype(np.float32), s), 1e-3)
        lit = np.where(roof, soft(roof, 36), blur(lit0, 5)) > .5; n_, lab, st, _ = cv2.connectedComponentsWithStats((~lit).astype(np.uint8), connectivity=4); lit |= (st[:, 4] < 900)[lab]; n_, lab, st, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8), connectivity=4); lit &= ~(st[:, 4] < speck)[lab]; return lit
    def edges(p):
        """要描的边，分五种：东西和东西之间的、一样东西里块和块之间的（加上折角）、瓦和瓦之间的、石板之间的、水边。远过 30 米的不描。"""
        S = p.S; M = p.M; Ek = border(p.kind); Ec = border(p.C) & ~Ek; t = S.n; crease = np.zeros((H, W), bool)
        a = ((t[:, 1:] * t[:, :-1]).sum(-1) < .80) & (S.id[:, 1:] == S.id[:, :-1]) & S.hit[:, 1:]; crease[:, 1:] |= a; a = ((t[1:] * t[:-1]).sum(-1) < .80) & (S.id[1:] == S.id[:-1]) & S.hit[1:]; crease[1:] |= a; crease &= ~S.pool
        fat = lambda m: cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; both = lambda m: cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; leafd, poold = fat(p.leaf), fat(p.pool); farE = p.near > 30; tile, road = M('瓦'), M('路')
        thick = Ek & ~leafd & ~farE & ~poold; thin = ((Ec & ~both(tile) & ~both(road) & ~both(M('布'))) | (crease & ~M('瓦', '叶', '路', '衣', '裤', '巾', '布', '麻', '皮', '发'))) & ~leafd & ~farE & ~poold & ~p.leaf
        return dict(粗=tidy(thick), 细=tidy(thin), 瓦=Ec & both(tile) & ~farE, 路=Ec & both(road) & ~farE, 水=border(np.where(p.pool, 1, 0)) & ~farE)


def moon_at():
    """月亮画在哪儿：街的文件夹里 月.json 记的是 1920×1080 里的（横、竖、半径），这里换成 4K 的。"""
    import json
    x, y, r = json.load(open(f'{layers.WORK}/月.json')); return 2 * x, 2 * y, 2 * r
def mend(C, S, near, least=150):
    """模型叠在一起的地方会漏出指甲盖大的碎块（布搭在车上那几处）：近处不到 least 个像素的碎块并给旁边最大的邻居。扣子、灯芯、字、链子这些本来就小的不动。"""
    from skimage.measure import label
    from scipy import ndimage as nd
    lab = label(C, connectivity=1, background=-1); n = np.bincount(lab.ravel()); kind = np.where(C > 0, C & 255, 255); keepk = np.array([any(k in q for k in ('扣子', '灯芯', '字_', '链', '发_', '皮_', '灯', '_眼', '睫')) for q in S.names] + [False] * (256 - len(S.names)))
    small = (n[lab] < least) & (near < 15) & ~keepk[kind] & (C != 0)
    if not small.any(): return C
    i = nd.distance_transform_edt(small, return_distances=False, return_indices=True); return C[i[0], i[1]]
def tidy(mask, least=46):          # 碎渣一样的小圈不描
    n_, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8); return mask & (st[:, 4] >= least)[lab]
def stroke(mask, w): return ss(.75, -.75, away(mask) - w)          # 沿着 mask 描一道，半边宽 w 个像素
def folds(S):
    """衣服的褶：从起伏里挑最深的几道。"""
    form = 1 - np.clip(S.n @ np.float32((-.52, -.50, .69)), 0, 1); val = blur(form, 3) - blur(form, 15); soft = S.of('衣', '裤', '巾') & ~S.pool; fold = ss(.045, .075, val) * soft * ss(2.2, 4.5, away(~soft)); return ss(.35, .65, blur(fold.astype(np.float32), 1.6))
