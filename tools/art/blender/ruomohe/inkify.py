"""把 3D 渲染出来的墨剪影改成“毛笔画出来的”样子（12-18，濡墨鹤，原画 B1 的笔锋）。

3D 渲染的轮廓是几何边：处处等宽、干干净净；原画里每一笔都有：
  · 粗细起伏（下笔重、行笔轻），轮廓是抖的、有小缺口小毛刺；
  · 飞白：笔里墨少的地方，顺着笔走的方向露出一道道底色；
  · 淡墨：主笔旁边半透明的灰（复线、牵丝、洇开的边）；
  · 脚下的墨往下淌、往水里洇。
这里离线逐帧做（烘帧之后、打图集之前），游戏里的 shader 不用改。

做法（全部在帧的像素里算）：
  1. 有向距离场 sd（里正外负，像素）+ 每处笔画多粗（hw）。
  2. 笔走的方向：轮廓的结构张量（细长的腿、颈、喙、墨丝准）；看不出方向的地方（宽的身子）偏向竖直（墨往下垂）。
  3. 顺着笔向做线积分卷积（LIC）：白噪声 → 一道道顺笔的丝（飞白、复线）；低频噪声 → 沿笔慢慢变的“笔压”（粗细）。
  4. 新轮廓 = sd + 笔压起伏 + 细毛刺（细丝只许往外抖，不往里吃断）；里面按丝挖出飞白（靠边多、粗笔芯里少）；
     轮廓外：顺笔的细毛、拖笔淡墨（腿两侧、小腿和脚最多）、断续的复线、很淡的洇边；细墨丝沿丝时浓时淡；
     脚下贴地横着洇开的墨。
  5. 喙和头（关键点“喙尖—头”这条线 7.5 厘米内）照原画是实墨：不挖飞白、不拖淡墨，只轻轻抖边。
噪声钉在髋上（跟着身子走），粗细起伏每帧同一套；细毛刺和飞白在三套里轮换（12 fps 下像一帧一帧重画的，轻轻“活着”）。
"""
import numpy as np
import cv2
from scipy import ndimage as ndi

NOISE_N = 1024             # 噪声图边长（像素，平铺）

DEFAULT = dict(
    press=1.25,            # 笔压起伏：轮廓往外/往里最多挪几像素（粗笔满额，细丝按粗细打折）
    press_len=14,          # 笔压沿笔变化的长度（LIC 半长，像素）
    press_blob=4.0,        # 笔压噪声团大小（高斯 σ，像素）
    rough=0.55,            # 细毛刺幅度（像素）
    dry=0.80,              # 飞白最深挖掉多少（0..1）
    dry_cover=0.70,        # 干的笔画占多少（低频干湿的阈值）
    dry_len=22,            # 飞白丝的长度（LIC 半长）
    dry_width=1.0,         # 飞白丝的粗细（噪声放大倍数，1 = 一像素来宽）
    dry_thresh=0.74,       # 丝的阈值（越大越稀）
    fiber=0.85,            # 毛边：轮廓外顺笔的细毛最浓
    fiber_thresh=0.66,
    fiber_r=1.1,           # 毛伸出去多远（像素，指数衰减）
    wash=0.42,             # 拖笔淡墨：主笔两侧半透明的一道道灰（原画腿两边、脚下、身子侧面都有）
    wash_w=4.5,            # 拖笔淡墨往外铺多宽（像素）
    wash_cover=0.45,       # 多大比例的轮廓带拖笔淡墨
    wash_low=0.9,          # 离地多高以下（米）拖笔淡墨加重（小腿、脚）
    thin_fade=0.45,        # 细墨丝（半宽 < 1.6 像素）沿丝时浓时淡，最多淡掉多少
    halo=0.07,             # 外沿淡墨（洇边）最浓
    halo_r=2.2,            # 洇边宽（像素，指数衰减）
    ghost=0.34,            # 复线（主笔旁一道淡丝）最浓
    ghost_off=3.2,         # 复线离主笔多远（像素）
    ghost_cover=0.30,      # 多大比例的轮廓带复线
    foot_z=0.35,           # 离地多高以下算脚（米）：脚下洇得多、往下淌
    splash=0.85,           # 脚下贴地的墨：顺着地面横着洇开的一道道（不是一圈虚影）
    splash_r=0.22,         # 墨往两边洇多远（米）
    core_dark=0.55,        # 笔芯压暗（渲染明度往墨里收多少）
)


def _gauss(x, s):
    return cv2.GaussianBlur(x, (0, 0), s) if s > 0 else x


def _noise(seed, blur=0.0, up=1.0):
    rng = np.random.default_rng(seed)
    n = rng.random((NOISE_N, NOISE_N), dtype=np.float32)
    if up != 1.0:
        m = int(NOISE_N / up)
        n = cv2.resize(rng.random((m, m), dtype=np.float32), (NOISE_N, NOISE_N), interpolation=cv2.INTER_LINEAR)
    if blur > 0:
        n = ndi.gaussian_filter(n, blur, mode="wrap").astype(np.float32)
        n = (n - n.mean()) / (n.std() + 1e-6) * 0.18 + 0.5
    return n


_CACHE = {}


def noise(seed, blur=0.0, up=1.0):
    k = (seed, blur, up)
    if k not in _CACHE:
        _CACHE[k] = _noise(seed, blur, up)
    return _CACHE[k]


def _sample(img, xs, ys, wrap=False):
    if wrap:
        n = img.shape[0]
        return cv2.remap(img, np.mod(xs, n).astype(np.float32), np.mod(ys, n).astype(np.float32),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return cv2.remap(img, xs.astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def tangent_field(a):
    """笔走的方向（单位向量 tx, ty）和可信度 coh。"""
    ab = _gauss(a, 1.2)
    gx = cv2.Sobel(ab, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(ab, cv2.CV_32F, 0, 1, ksize=3)
    jxx, jyy, jxy = _gauss(gx * gx, 3.0), _gauss(gy * gy, 3.0), _gauss(gx * gy, 3.0)
    th = 0.5 * np.arctan2(2 * jxy, jxx - jyy)          # 梯度主方向 = 法线
    lam = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2)
    coh = lam / (jxx + jyy + 1e-6)
    tx, ty = -np.sin(th), np.cos(th)
    w = np.clip(coh * 1.6, 0.0, 1.0)
    tx = w * tx
    ty = w * ty + (1 - w) * np.where(ty >= 0, 1.0, -1.0)   # 看不出方向：竖直（墨往下垂）
    n = np.sqrt(tx * tx + ty * ty) + 1e-6
    return (tx / n).astype(np.float32), (ty / n).astype(np.float32), coh


def lic(tex, tx, ty, ox, oy, half, step=1.0):
    """顺着 (tx, ty) 对平铺噪声 tex 做线积分卷积。ox, oy：这块像素在噪声图里的起点（把噪声钉在身上）。"""
    H, W = tx.shape
    gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
    acc = _sample(tex, gx + ox, gy + oy, wrap=True)
    wsum = np.ones_like(acc)
    for sgn in (1.0, -1.0):
        px, py = gx.copy(), gy.copy()
        dx, dy = tx * sgn, ty * sgn
        for k in range(1, half + 1):
            ntx = _sample(tx, px, py)
            nty = _sample(ty, px, py)
            flip = np.where(ntx * dx + nty * dy < 0, -1.0, 1.0).astype(np.float32)
            dx, dy = ntx * flip, nty * flip
            px = px + dx * step
            py = py + dy * step
            wk = 0.5 + 0.5 * np.cos(np.pi * k / (half + 1))          # 两头轻
            acc += _sample(tex, px + ox, py + oy, wrap=True) * wk
            wsum += wk
    return acc / wsum


def _norm(x, mask):
    v = x[mask] if mask.any() else x.ravel()
    lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    return np.clip((x - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def _aniso(seed, xs, ys, sx=9.0, sy=0.8):
    """横着拉长的平铺噪声（地上洇开的墨）：横向长、竖向窄；xs, ys 是噪声图里的坐标。"""
    k = ("aniso", seed, sx, sy)
    if k not in _CACHE:
        n = ndi.gaussian_filter(noise(seed), (sy, sx), mode="wrap").astype(np.float32)
        _CACHE[k] = (n - n.mean()) / (n.std() + 1e-6) * 0.18 + 0.5
    return _sample(_CACHE[k], xs, ys, wrap=True)


def _seg_dist(xs, ys, p0, p1):
    vx, vy = p1[0] - p0[0], p1[1] - p0[1]
    t = np.clip(((xs - p0[0]) * vx + (ys - p0[1]) * vy) / max(vx * vx + vy * vy, 1e-6), 0.0, 1.0)
    return np.hypot(xs - (p0[0] + t * vx), ys - (p0[1] + t * vy))


def inkify(a, lum, anchor, ppm, ground_row, frame_i, p=None, seed=7, kp=None, dbg=None):
    """a, lum：H×W float32（覆盖率 0..1、渲染明度）。anchor：噪声钉的点（这一帧髋在像素里的位置）。
    ground_row：地面线在第几行（脚下洇墨用）。kp：这一帧关键点（像素，同一坐标系）：tip、head 用来认出喙和头——
    原画的喙是一笔实墨（只在下沿有一道湿光），头是一团实墨，这两处不挖飞白、不拖淡墨。
    dbg：给一个 dict 就把各层（飞白、毛边、淡墨、洇墨……）放进去，调参看图用。返回新的 (a, lum)。"""
    P = dict(DEFAULT)
    if p:
        P.update(p)
    H, W = a.shape
    pad = 10
    a0 = np.pad(a, pad)
    l0 = np.pad(lum, pad, mode="edge")
    ox, oy = NOISE_N / 2 - anchor[0] + pad * -1, NOISE_N / 2 - anchor[1] + pad * -1
    solid = a0 >= 0.5
    din = ndi.distance_transform_edt(solid).astype(np.float32)
    dout = ndi.distance_transform_edt(~solid).astype(np.float32)
    sd = np.where(solid, din - 0.5, 0.5 - dout)
    edge = (a0 > 0.0) & (a0 < 1.0) & (np.abs(sd) < 1.5)
    sd = np.where(edge, a0 - 0.5, sd).astype(np.float32)
    hw = ndi.maximum_filter(np.where(solid, din, 0.0), size=7).astype(np.float32)   # 这一笔大概多粗（半宽）
    hw = _gauss(hw, 2.0)
    tx, ty, coh = tangent_field(a0)
    near = dout < 14
    boil = frame_i % 3
    gy, gx = np.mgrid[0:a0.shape[0], 0:a0.shape[1]].astype(np.float32)
    gx -= pad
    gy -= pad

    # 喙和头：实墨（离“喙尖—头”这条线 7.5 厘米以内，再 3 厘米过渡）
    if kp is not None and "tip" in kp and "head" in kp:
        dbh = _seg_dist(gx, gy, kp["tip"], kp["head"])
        firm = np.clip(1.0 - (dbh - 0.075 * ppm) / (0.03 * ppm), 0.0, 1.0)
    else:
        firm = np.zeros_like(a0)
    loose = 1.0 - firm

    # 笔压：沿笔慢慢变的粗细
    press = lic(noise(seed, blur=P["press_blob"]), tx, ty, ox, oy, P["press_len"])
    press = _norm(press, near)
    rough = lic(noise(seed + 10 + boil, blur=0.7), tx, ty, ox, oy, 4)
    rough = _norm(rough, near)
    amp = np.clip(hw / 3.0, 0.3, 1.0) * (1.0 - 0.4 * firm)
    delta = P["press"] * (press - 0.5) * 2.0 + P["rough"] * (rough - 0.5) * 2.0
    delta = np.where(delta < 0, delta * np.clip(hw / 2.5, 0.25, 1.0), delta)     # 细丝只许抖、少往里吃，不然断光
    sd2 = sd + amp * delta
    cov = np.clip(sd2 + 0.5, 0.0, 1.0)

    # 飞白：笔是一束毛，墨少的地方毛和毛之间露底 → 顺笔一道道细的亮丝（1 像素来宽）；
    # 干湿沿笔慢慢变（低频），靠轮廓的毛更容易干
    fine = _norm(lic(noise(seed + 20 + boil, up=P["dry_width"]), tx, ty, ox, oy, P["dry_len"]), solid)
    wet = _norm(lic(noise(seed + 30, blur=9.0), tx, ty, ox, oy, 12), near)
    dryness = np.clip((wet - (1.0 - P["dry_cover"])) / 0.25, 0.0, 1.0)
    th = P["dry_thresh"] - 0.18 * dryness
    gap = np.clip((fine - th) / 0.10, 0.0, 1.0) * (0.35 + 0.65 * dryness)
    # 靠边的毛更干；粗笔（身子）芯里墨足，几乎不露白
    edge_w = 1.0 - 0.85 * np.clip((sd2 - 2.5) / 3.0, 0.0, 1.0) * np.clip((hw - 4.0) / 3.0, 0.0, 1.0)
    inside = np.clip((sd2 - 0.3) / 0.9, 0.0, 1.0)
    thick = np.clip((hw - 1.2) / 1.3, 0.0, 1.0)
    dry = P["dry"] * gap * edge_w * inside * thick * loose
    a_main = cov * (1.0 - dry)

    # 毛边：轮廓外 0–2.5 像素里顺笔伸出去的细毛（一根根，不是一圈糊边）
    fine2 = _norm(lic(noise(seed + 60 + boil, up=1.0), tx, ty, ox, oy, 10), near)
    out0 = np.maximum(-sd2, 0.0)
    fiber = P["fiber"] * np.clip((fine2 - P["fiber_thresh"]) / 0.10, 0.0, 1.0) * np.exp(-out0 / P["fiber_r"])
    fiber *= (sd2 < 0.6) * np.clip(hw / 1.5, 0.0, 1.0)
    a_main = np.maximum(a_main, fiber)

    # 细墨丝（身上垂的、头下的）：沿丝时浓时淡，像淡墨拖出来的
    thin = np.clip((1.6 - hw) / 0.6, 0.0, 1.0) * loose
    t_patch = _norm(lic(noise(seed + 70, blur=5.0), tx, ty, ox, oy, 10), near)
    a_main = a_main * (1.0 - P["thin_fade"] * thin * t_patch)

    # 外沿淡墨：洇边（贴着轮廓）+ 复线（隔几像素一道淡丝，断断续续）+ 拖笔淡墨（主笔两侧一道道半透明的灰）
    out = np.maximum(-sd2, 0.0)
    z = (ground_row - gy) / ppm
    foot = np.clip(1.0 - z / P["foot_z"], 0.0, 1.0) * (gy < ground_row + 2)
    low = np.clip(1.0 - z / P["wash_low"], 0.0, 1.0) * (gy < ground_row + 2)
    var = 0.35 + 0.65 * press
    halo = P["halo"] * var * np.exp(-out / P["halo_r"]) * (sd2 < 0.5) * loose
    # 脚下：贴地横着洇开的墨（一道道横丝，离脚越远越淡越碎）
    sp = _norm(_aniso(seed + 100 + boil, gx + pad + ox, gy + pad + oy), near | (foot > 0))
    on_ground = np.clip(1.0 - np.abs(gy - (ground_row - 2.0)) / 3.5, 0.0, 1.0)
    feet = ndi.grey_dilation(np.where(foot > 0.6, a0, 0.0), size=(1, 3))
    dfeet = ndi.distance_transform_edt(feet < 0.5).astype(np.float32) / ppm
    spread = np.exp(-dfeet / P["splash_r"])
    splash = P["splash"] * on_ground * np.clip((sp - (1.0 - 0.75 * spread)) / 0.12, 0.0, 1.0) * spread
    g_streak = _norm(lic(noise(seed + 40 + boil, up=1.3), tx, ty, ox, oy, 16), near)
    g_patch = _norm(lic(noise(seed + 50, blur=8.0), tx, ty, ox, oy, 12), near)
    g_on = np.clip((g_patch - (1.0 - P["ghost_cover"])) / 0.12, 0.0, 1.0)
    ghost = P["ghost"] * np.exp(-((out - P["ghost_off"]) ** 2) / (2 * 0.55 ** 2)) * g_on * np.clip((g_streak - 0.35) / 0.3, 0, 1)
    w_streak = _norm(lic(noise(seed + 80 + boil, up=1.6), tx, ty, ox, oy, 18), near)
    w_patch = _norm(lic(noise(seed + 90, blur=7.0), tx, ty, ox, oy, 14), near)
    w_on = np.clip((w_patch - (1.0 - P["wash_cover"] - 0.35 * low)) / 0.15, 0.0, 1.0)
    w_band = np.clip(1.0 - out / (P["wash_w"] * (1.0 + 0.8 * low)), 0.0, 1.0) ** 0.7
    wash = P["wash"] * (0.5 + 0.5 * low) * w_on * w_band * np.clip((w_streak - 0.42) / 0.16, 0.0, 1.0)
    hw_out = ndi.grey_dilation(hw, size=13)                  # 轮廓外也知道旁边那一笔多粗
    wash *= (sd2 < 0.6) * loose * np.clip(hw_out / 1.5, 0.0, 1.0)
    ghost *= loose
    a_new = np.maximum(a_main, np.maximum(np.maximum(halo, ghost), np.maximum(wash, splash)) * (a_main < 0.5))
    a_new = np.clip(a_new, 0.0, 1.0)
    if dbg is not None:
        dbg.update(wash=wash, splash=splash, halo=halo, ghost=ghost, dry=dry, fiber=fiber, w_on=w_on, low=low, foot=foot, firm=firm, sp=sp)

    # 明度：笔芯往墨里收，淡墨的地方用附近笔芯的明度
    core = ndi.grey_dilation(np.where(solid, l0, 0.0), size=5)
    lum2 = np.where(a0 > 0.5, l0 * (1.0 - P["core_dark"] * inside), core)
    lum2 = np.clip(lum2, 0.0, 1.0)
    return a_new[pad:-pad, pad:-pad].astype(np.float32), lum2[pad:-pad, pad:-pad].astype(np.float32)
