"""裙子的吊线。图上是一把四五根银丝，又亮又匀，带一点紫，搭成细管子怎么调都不像。拿图减掉擦干净的后墙，剩下的就是线，一件一条带子，加在后头的颜色上；吊钩上的星光也在里头。
带子上头钉死，跟着裙子升降、晃；裙子转，线不转。"""
import numpy as np, cv2, scipy.ndimage as ni
import plan as p, dress
A = lambda *v: np.array(v, float)
HALF, SC, WIDE = 16.0, 2, 64          # 一条带子半边多宽（图上的像素）；一个像素存两个点；存成多宽
# (线两边在图上的位置 [(第几行, 最左一根, 最右一根)…], 从第几行到第几行看得见, 画到第几行, 看不见的那截留几成亮)。看不见：让幕布挡着，或者压在花窗上
FAN = {
    '裙A': ([(0, 466, 494), (50, 468.7, 491.5), (100, 468.5, 487.5), (134, 467, 484.2), (158, 466.5, 481.8), (182, 467, 479.8), (206, 467, 477.2), (212, 469.5, 476.6), (218, 471.5, 475.8), (228, 471.5, 474.5), (244, 471.5, 474.5)], (168, 243), 243, .8),
    '裙B': ([(0, 577.5, 595.5), (50, 578.5, 594), (97, 580, 593.5), (130, 581, 593), (168, 581.5, 590.5), (200, 583, 589.5), (240, 584, 588), (300, 584.5, 588.5)], (0, 300), 300, 1),
    '裙C': ([(0, 756.5, 783), (60, 758, 781.5), (110, 757.6, 778), (150, 757.6, 776), (200, 762, 773), (240, 763.5, 771.5), (265, 765, 769.5), (326, 765, 769.5)], (0, 326), 326, 1),
    '裙D': ([(0, 916, 936), (252, 922.5, 931.5), (285, 923, 930), (300, 924.5, 928.5), (326, 925.5, 930.5)], (258, 326), 326, 1),
    '裙E': ([(0, 335, 349), (345, 336.5, 345), (370, 337, 341.5), (388, 337, 341.5)], (352, 388), 388, 1),
    '裙3': ([(0, 516.5, 533), (180, 517.5, 533.5), (300, 525, 533), (384, 527, 532)], (0, 214), 383, .45),
    '裙6': ([(0, 811.5, 825.5), (60, 812.5, 825), (120, 817, 825.5), (180, 818, 826), (342, 824.5, 829)], (0, 214), 341, .45),
    '裙7': ([(0, 857.5, 867), (128, 855.5, 863.5), (180, 855, 863.5), (250, 853.5, 861.5), (320, 851, 861), (380, 849, 859), (430, 848.5, 858), (465, 848.5, 853)], (132, 464), 464, .8),
    '裙1': ([(0, 390.5, 393.5), (534, 390.5, 393.5)], (528, 534), 534, .2), '裙2': ([(0, 433, 442), (466, 434.5, 440.5), (482, 434.5, 438.5)], (466, 482), 482, .3), '裙4': ([(0, 639.7, 643), (466, 639.7, 643)], (458, 466), 466, .2),
    '裙5': ([(0, 711.5, 715), (479, 711.5, 715)], (468, 479), 479, .3), '裙8': ([(0, 908.5, 913), (564, 908.5, 913)], (552, 564), 564, .3), '裙9': ([(0, 947.5, 952), (566, 947.5, 952)], (554, 566), 566, .3),
}
far = lambda n: dress.SPEC[n[-1]]['far'] if n[-1] in dress.SPEC else dress.SMALL[n][2]
def sides(n, v): T = A(*FAN[n][0]); L, R = np.interp(v, T[:, 0], T[:, 1]), np.interp(v, T[:, 0], T[:, 2]); return (L + R) / 2, (R - L) / 2          # 当中在第几列、半边多宽


def sheets():
    """每件一条带子：{名: (点, 面, 取图的哪儿, 跟着裙子走几成)}。"""
    o = {}; size = A(WIDE * len(FAN), 2 * max(q[2] for q in FAN.values()))
    for i, (n, (_, _, end, _)) in enumerate(FAN.items()):
        v = np.linspace(0, end, 25); c, _ = sides(n, v); u = c[:, None] + A(-HALF, HALF); V = p.at(u, v[:, None], far(n)); top = 26.0; w = np.clip((top - V[..., 2]) / (top - V[-1, 0, 2]), 0, 1); uv = np.stack([(i * WIDE + (u - c[:, None] + HALF) * SC) / size[0], np.broadcast_to(v[:, None] * SC / size[1], u.shape)], -1)
        k = np.arange(len(v) - 1)[:, None] * 2 + A(0, 1, 2, 1, 3, 2).astype(int); o[n] = (V.reshape(-1, 3), k.reshape(-1, 3), uv.reshape(-1, 2), w.ravel())
    return o


def paint(P, H, box, hide):
    """P：图；H：擦干净的后墙；都是 box 那一块，0–255 的显示值。hide：让音乐盒、幕布挡住的地方。返回每件一条、横着排开的一张。"""
    D = np.where(hide[..., None], 0, np.clip(P.astype(np.float32) - H, 0, 255)); thin = D - ni.grey_opening(D, size=(1, 13, 1)); shut = ni.binary_dilation(hide, iterations=2).astype(np.float32); x = (np.arange(WIDE) + .5) / SC - HALF; o = np.zeros((2 * max(q[2] for q in FAN.values()), WIDE * len(FAN), 3), np.float32)
    for i, (n, (_, (a, b), end, dim)) in enumerate(FAN.items()):
        v = (np.arange(2 * end) + .5) / SC; c, h = sides(n, v); take = lambda S, u: cv2.remap(S, ((u - box[0]) * SC - .5).astype(np.float32), np.broadcast_to(((v[:, None] - box[1]) * SC - .5), u.shape).astype(np.float32), cv2.INTER_LINEAR)
        S = take(thin, c[:, None] + x); gone = take(shut, c[:, None] + x) > .02
        for j in np.nonzero(gone.any(0) & ~gone.all(0))[0]: g = gone[:, j]; S[g, j] = np.stack([np.interp(np.nonzero(g)[0], np.nonzero(~g)[0], ni.uniform_filter1d(S[~g, j, k], 9)) for k in range(3)], -1)          # 让音乐盒、幕布挡了一截的，上下接起来
        S = np.where(S.max(2, keepdims=True) > 100, S, ni.grey_opening(S, size=(11, 1, 1))) * np.clip(h[:, None] + 2.5 - np.abs(x), 0, 1)[..., None]          # 横着、斜着的是墙上的纹，不是线
        see = (v >= a) & (v <= b); near = np.clip(np.arange(len(v)), *(np.nonzero(see)[0][[0, -1]] + np.minimum(12, see.sum() // 3) * A(1, -1).astype(int))); flat = cv2.blur(S, (1, 21))          # 看不见的一截，照最近看得见的一段续：线往上散开多少，图也横着拉开多少，拉粗了的再收细
        for j in np.nonzero(~see)[0]: q = near[j]; at = (x * h[q] / h[j] + HALF) * SC - .5; T = np.maximum(np.stack([np.interp(at, np.arange(WIDE), flat[q, :, k]) for k in range(3)], -1), 0); top = np.maximum(ni.maximum_filter1d(T, 9, axis=0), 1e-3); S[j] = top * (T / top) ** max(h[j] / h[q], 1) ** 2 * (1 + (dim - 1) * np.clip(np.abs(v[j] - v[q]) / 40, 0, 1))
        if n in dress.STAR: s = dress.STAR[n]; k = np.exp(-(np.hypot(x, v[:, None] - s[1]) / (9 * s[2] ** .5)) ** 4)[..., None]; S = S * (1 - k) + take(D, c[:, None] + x) * k          # 星光连散开的那一圈都要
        o[:len(v), i * WIDE:(i + 1) * WIDE] = S * np.clip((end - v) / 2, 0, 1)[:, None, None] * np.clip((HALF - np.abs(x)) / 2, 0, 1)[:, None]
    return (o + .5).clip(0, 255).astype(np.uint8)
