"""油画生产线 · 验证 1：给残亭左右两屏准备 Qwen 的输入，画回来以后切成近层卡片。

三件事（子命令）：
  far-in   远景板去残影的输入。残亭的远景板（far.png）在亭子背后那块是 Qwen“只留远景”补的，留着檐口和格栅的淡影；
           只有一屏时镜头只挪 0.6 米看不见，三屏卷动时它在天上一直露着。做法：远景板上被近层盖住的地方换成 3D 远山的结构图
           （低频明暗对齐到四周看得见的画），送 Qwen 在整张里重画，回来只取盖住的那块。
           出 far_in.png（画布大小，Godot 画层模式先拿它当远景板，好出接画用的上下文）和 F_远景去残影.png（1920x1080，送 Qwen）。
  window   接画窗口：镜头平移半屏（±9.4 米），一半是已经画好的（Godot 画层模式出的“画层”），另一半是新屏的 3D 结构图
           （只换近处，红色遮罩以内；远景照旧用远景板），送 Qwen 照着画好的那一半往外接。
  far-out  Qwen 画回来的远景：只取盖住的那块，低频对齐，拼回完整的远景板 far_clean.png。
  cut      Qwen 画回来的接画窗口：只取新的那一半（多留 1 米和中间那屏交叠、羽化），按遮罩切成近层卡片（带透明），
           颜色按“叠在远景板上 = Qwen 的画”解出来（和 cut_layers.py 同一个办法）。

坐标：近层卡片都立在活动层的纵深上（沿视线 Z0≈59.7 米），1920 屏在那里宽 18.71 米（游戏镜头的 18.8 米是在 60 米处量的）。
     镜头在 cam_x 时屏幕第 c 列对应卡片上的 x = cam_x + (c - 960) / MPX。
"""
import argparse
import json
import sys
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import cut_layers as cl

SW, SH = 1920, 1080
VIEW_W = 18.8                           # 游戏镜头宽：这是在离镜头 60 米（镜头到 y=0）处量的
Z0 = (cl.PLAY_Y + cl.CAM_DIST) * math.cos(cl.PITCH) + cl.CAM_Z * math.sin(cl.PITCH)   # 活动层沿视线离镜头多远（近层卡片立在这里）
MPX = SW / (VIEW_W * Z0 / cl.CAM_DIST)  # 近层卡片上每米多少像素（1920 屏），≈102.6
EDGE = VIEW_W * Z0 / cl.CAM_DIST / 2    # 残亭那张近层卡片画到 x = ±9.355 米


def load_rgb(p, size=None):
    im = Image.open(p).convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float32)


def fill(img, valid):
    """和 cut_layers.fill_holes 一样（逐级缩小求平均、再放大回填），只是一直缩到 1x1：
    洞占半张图时，原来的做法在最粗一级还有空格，会把 0 填进洞里"""
    img = img.astype(np.float32)
    levels = [(img, valid.astype(np.float32))]
    while max(levels[-1][0].shape[:2]) > 1:
        a, w = levels[-1]
        h2, w2 = (a.shape[0] + 1) // 2, (a.shape[1] + 1) // 2
        ap = np.zeros((h2 * 2, w2 * 2, 3), np.float32)
        wp = np.zeros((h2 * 2, w2 * 2), np.float32)
        ap[:a.shape[0], :a.shape[1]] = a * w[..., None]
        wp[:a.shape[0], :a.shape[1]] = w
        s_ = ap.reshape(h2, 2, w2, 2, 3).sum((1, 3))
        ws = wp.reshape(h2, 2, w2, 2).sum((1, 3))
        levels.append((s_ / np.maximum(ws, 1e-6)[..., None], (ws > 0).astype(np.float32)))
    cur = levels[-1][0]
    for a, w in reversed(levels[:-1]):
        up = np.asarray(Image.fromarray(np.clip(cur, 0, 255).astype(np.uint8)).resize((a.shape[1], a.shape[0]), Image.BILINEAR)).astype(np.float32)
        cur = np.where(w[..., None] > 0, a, up)
    return cur


def lowpass(a, k=16, blur=3.0):
    """大块明暗：缩小 k 倍、模糊、放回来（a 可以带负数，先 +128 存）"""
    h, w = a.shape[:2]
    im = Image.fromarray(np.clip(a + 128.0, 0, 255).astype(np.uint8))
    return np.asarray(im.resize((max(w // k, 2), max(h // k, 2)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur))
                      .resize((w, h), Image.BILINEAR)).astype(np.float32) - 128.0


def soft(mask, r):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def save(a, p):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").save(p)


def far_in(a):
    painted = Path(a.painted)
    far = load_rgb(painted / "far.png")
    H, W = far.shape[:2]
    near_a = np.asarray(Image.open(painted / "near.png"))[..., 3].astype(np.float32) / 255.0
    hole = cl.grow(near_a > 0.02, 16)
    struct = load_rgb(a.far_struct, (W, H))
    # 结构图的大块明暗往四周看得见的画上靠（只动低频）：差值在洞外是真的，洞里用四周的差值抹平填上
    d = fill(far - struct + 128.0, ~hole) - 128.0
    adj = np.clip(struct + lowpass(d, 16, 2.0), 0, 255)
    w = soft(hole, 6)[..., None]
    out = far * (1 - w) + adj * w
    save(out, Path(a.out) / "far_in.png")
    save(np.asarray(Image.fromarray(out.astype(np.uint8)).resize((SW, SH), Image.LANCZOS)), Path(a.out) / "F_远景去残影.png")
    Image.fromarray((hole * 255).astype(np.uint8)).save(Path(a.out) / "far_hole.png")
    print("far_in: 洞占", round(float(hole.mean()) * 100, 1), "%")


def far_out(a):
    """Qwen 重画的远景（1920x1088 或 1920x1080）→ 盖住的那块用它，看得见的那块保留原来的远景板。
    Qwen 会把整张的明暗整体抬高（这一张亮了约 28/255）：按“看得见的地方”逐行求它和原画的差（只取离洞远一点的像素，
    洞边上原画里还留着亭子残影的暗边），沿行平滑后整张减掉——只按行改，不在洞里按洞边插值（那样会把残影的暗带又带回来）。"""
    painted = Path(a.painted)
    far = load_rgb(painted / "far.png")
    H, W = far.shape[:2]
    hole = np.asarray(Image.open(Path(a.work) / "far_hole.png")) > 127
    q = Image.open(a.qwen).convert("RGB")
    if q.size[1] == 1088:                 # Qwen 1920x1088 对 1920x1080 的输入是上下各多 4 行
        q = q.crop((0, 4, 1920, 1084))
    q = load_rgb_img(q, (W, H))
    ref = ~cl.grow(hole, 48)
    diff = q - far
    rows = np.full((H, 3), np.nan, np.float32)
    for y in range(H):
        m = ref[y]
        if m.sum() > 50:
            rows[y] = np.median(diff[y, m], axis=0)
    ok = ~np.isnan(rows[:, 0])
    ys = np.arange(H)
    for c in range(3):
        rows[:, c] = np.interp(ys, ys[ok], rows[ok, c])
    k = 61
    ker = np.ones(k, np.float32) / k
    rows = np.stack([np.convolve(np.pad(rows[:, c], k // 2, mode="edge"), ker, mode="valid") for c in range(3)], 1)
    q = q - rows[:, None, :]
    # 洞往外多吃一圈、宽羽化：原画在檐口下面那一条本来就偏暗（B1 檐下的阴影），留着的话三屏卷动时是天上一道直边的暗带
    w = soft(cl.grow(hole, a.grow), a.feather)[..., None]
    out = far * (1 - w) + q * w
    if a.patch:
        # 点名的几处小亮点（Qwen 自己加的灯）用周围的颜色抹平
        for t in a.patch.split(";"):
            x, y, r = [int(v) for v in t.split(",")]
            m = np.zeros((H, W), bool)
            yy, xx = np.ogrid[:H, :W]
            m[(xx - x) ** 2 + (yy - y) ** 2 < r * r] = True
            filled = fill(out, ~m)
            ww = soft(m, r * 0.3)[..., None]
            out = out * (1 - ww) + filled * ww
    save(out, Path(a.out))
    print("far_clean ->", a.out, "| 逐行改了", np.round(rows.mean(0), 1), "/255")


def load_qwen(path, flip=False):
    """Qwen 出的图换回 1920x1080 输入的画幅。ComfyUI 把输入按“盖满目标尺寸再居中裁”缩放（1920x1088 = 上下各多 4 行，
    1664x928 = 缩 0.867 再上下各裁 4 行），这里反过来：缩回去、居中放，裁掉的边行用最近的行补。
    flip：送去的是左右翻过的窗口（左屏照右屏的摆法画），画回来再翻回去。"""
    q = Image.open(path).convert("RGB")
    w, h = q.size
    s = max(w / SW, h / SH)
    nw, nh = w / s, h / s
    q = q.resize((int(round(nw)), int(round(nh))), Image.LANCZOS)
    a = np.asarray(q).astype(np.float32)
    out = np.zeros((SH, SW, 3), np.float32)
    x0, y0 = (SW - a.shape[1]) // 2, (SH - a.shape[0]) // 2
    out[max(y0, 0):y0 + a.shape[0], max(x0, 0):x0 + a.shape[1]] = a[max(-y0, 0):SH - y0, max(-x0, 0):SW - x0]
    if y0 > 0:
        out[:y0] = out[y0]
        out[y0 + a.shape[0]:] = out[y0 + a.shape[0] - 1]
    if x0 > 0:
        out[:, :x0] = out[:, x0:x0 + 1]
        out[:, x0 + a.shape[1]:] = out[:, x0 + a.shape[1] - 1:x0 + a.shape[1]]
    return out[:, ::-1].copy() if flip else out


def follow_check(paint, mask, cam_x, edge_m, side, src=None):
    """自动筛废图：新画那半边，画上的“深色实体”（明度低于远景）和 3D 遮罩的近处对不对得上。
    返回 交并比 和 画出遮罩外的面积占比（画得比结构高/挪了位）。只是筛子，最后看图。"""
    m = np.asarray(Image.open(mask).convert("RGB")).astype(np.float32) / 255.0
    near3d = (m[..., 0] > 0.5) & (m[..., 2] < 0.5)
    col = np.arange(SW)[None, :]
    xw = cam_x + (col - SW / 2) / MPX
    new = np.broadcast_to((xw > edge_m + 0.5) if side > 0 else (xw < edge_m - 0.5), (SH, SW)).copy()
    new[880:] = False                                  # 地面线以下（地面、挡墙）不比，只比墙头、石堆这些立着的
    far3d = (m[..., 2] > 0.5) & (m[..., 0] < 0.5)       # 遮罩蓝的是远山：远山本来就暗，不算“画出界”
    new &= ~cl.grow(far3d & ~near3d, -6)
    if src is not None:                                # 送去的窗口图里本来就暗、又不在近处的（远景板上画的山），也不算
        new &= ~cl.grow((cl.value(src) < 3.0) & ~near3d, 6)
    solid = cl.value(paint) < 3.0
    a, b = solid & new, near3d & new
    iou = float((a & b).sum() / max((a | b).sum(), 1))
    out_of = float((a & ~cl.grow(near3d, 12)).sum() / max(b.sum(), 1))
    return round(iou, 3), round(out_of, 3)


def load_rgb_img(im, size):
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float32)


def window(a):
    """接画窗口：side=+1 往右接（新的一半在右边），-1 往左接。edge_m：已经画好的近层画到哪个 x 为止。"""
    ctx = load_rgb(a.ctx)
    struct = load_rgb(a.struct)
    m = np.asarray(Image.open(a.mask).convert("RGB")).astype(np.float32) / 255.0
    red = (m[..., 0] > 0.5) & (m[..., 2] < 0.5)
    col = np.arange(SW)[None, :]
    xw = a.cam_x + (col - SW / 2) / MPX                       # 每一列在活动层上的 x
    e = a.edge_m - a.side * 3.0 / MPX                         # 已画近层的最后两三列是半透明的（贴图过滤），一起换掉
    new = (xw > e) if a.side > 0 else (xw < e)
    new = np.broadcast_to(new, (SH, SW))
    take = red & new
    # 结构图里近处那些东西和雾的交界本来就带一圈过渡：遮罩往外放 2 像素、边上软一点
    w = soft(cl.grow(take, 4) & new, 1.2)[..., None]
    out = ctx * (1 - w) + struct * w
    save(out, a.out)
    print("window", a.out, "新的一半里近处占", round(float(take.sum()) / max(float(new.sum()), 1) * 100, 1), "%")


def top_by_paint(paint, near3d, alpha, a, far=None):
    """地面线以上（墙头、石堆）按画切、不按 3D 遮罩切：Qwen 画的墙头常常比结构低一截或高一点，按遮罩+明度切会在墙头
    留下一个个透明的“窗洞”和斑点。这里在遮罩外扩 grow 像素的范围里取“画上是暗的实体”，去掉零碎小块、补上被围住的小洞，
    边缘略软。地面线以下照旧按遮罩（湿地面亮也是地面）。要 scipy。"""
    from scipy import ndimage as ndi
    vb = cl.value(np.asarray(Image.fromarray(paint.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32))
    top = np.zeros(near3d.shape, bool)
    top[:a.value_rows] = True
    zone = cl.grow(near3d, a.paint_grow) & top
    if far is not None and a.far_same > 0:
        # 画上和远景板几乎一样的（以 0.95 起点重画时 Qwen 基本照抄送去的远景）：那是远景板自己的山，留在远景板上，
        # 不往近层卡片上拉——拉上来镜头一挪就和远景板错开，石堆/墙头上冒出一圈山的残边（12-17 石堆 A 版）。
        # 3D 遮罩里面也一样：遮罩比画上的墙/石堆高出来的那截，画的是后面的山，不是实体。墙身偶尔和远景一样暗的小块，
        # 后面“补被围住的小洞”会补回来。
        d = np.abs(paint - far).max(-1)
        d = ndi.gaussian_filter(d, 1.5)
        zone &= ~(d < a.far_same)
    # 双阈值：够暗（墙身）的当种子，稍亮的（墙头苔、受光边）只在种子旁 10 像素内才算——雾里的远山也不太亮，单阈值会把它们一片片带进来
    seeds = (vb < a.v_seed) & zone
    solid = ndi.binary_dilation(seeds, iterations=10, mask=(vb < a.v_far - 0.2) & zone) | seeds
    solid = ndi.binary_opening(solid, iterations=2)
    lab, n = ndi.label(solid)
    if n:
        size = ndi.sum(solid, lab, np.arange(1, n + 1))
        solid &= np.isin(lab, 1 + np.where(size >= 600)[0])
    holes = ndi.binary_fill_holes(solid) & ~solid
    lab, n = ndi.label(holes)
    if n:
        size = ndi.sum(holes, lab, np.arange(1, n + 1))
        solid |= np.isin(lab, 1 + np.where(size < 2500)[0])
    a_top = np.clip(ndi.gaussian_filter(solid.astype(np.float32), 1.0) * 1.15, 0, 1)
    # 和地面线以下的切法在 24 行里过渡
    w = np.clip((np.arange(near3d.shape[0]) - (a.value_rows - 24)) / 24.0, 0, 1)[:, None]
    return (a_top * (1 - w) + alpha * w).astype(np.float32)


def fill_ground_holes(rgb, alpha, row0, max_px=2500):
    """地面线附近的小透明洞补实：结构图里地上有个小亮块（标记、积水高光）时，Qwen 照着画成亮斑，按遮罩+明度切会在
    湿地面上留一个方的“窗洞”，平移时透出后面的远景板（12-17 左一屏水边那块）。只补 row0 行以下、四周被实体围住、
    小于 max_px 的洞；颜色用四周实体的颜色补。要 scipy。返回 (rgb, alpha, 补了多少像素)。"""
    from scipy import ndimage as ndi
    solid = alpha > 0.25
    zone = np.zeros_like(solid)
    zone[row0:] = True
    holes = ndi.binary_fill_holes(solid) & ~solid & zone
    lab, n = ndi.label(holes)
    if not n:
        return rgb, alpha, 0
    size = ndi.sum(holes, lab, np.arange(1, n + 1))
    holes = np.isin(lab, 1 + np.where(size < max_px)[0])
    if not holes.any():
        return rgb, alpha, 0
    # 洞边一圈常是半透明的湿地面（透着雾），补成不透明会是一块黑补丁：透明度和颜色都按四周（预乘）补，叠上去和四周一样亮
    h2 = cl.grow(holes, 4)                     # cl.grow 按 4 像素一档
    ring = cl.grow(holes, 16) & ~h2 & solid
    al3 = np.repeat(alpha[..., None] * 255.0, 3, -1)   # fill 中间过 uint8，透明度要按 0–255 给
    a_f = fill(al3, ring)[..., 0] / 255.0
    pm_f = fill(rgb * alpha[..., None], ring)
    rgb = np.where(h2[..., None], pm_f / np.maximum(a_f, 1e-3)[..., None], rgb)
    alpha = np.where(h2, np.maximum(alpha, a_f), alpha)
    return np.clip(rgb, 0, 255), alpha.astype(np.float32), int(holes.sum())


def cut(a):
    """Qwen 画回来的接画窗口 → 近层卡片（只留新的一半 + 交叠带）"""
    paint = load_qwen(a.qwen, a.flip)
    iou, out_of = follow_check(paint, a.mask, a.cam_x, a.edge_m, a.side, load_rgb(a.qwen_in) if a.qwen_in else None)
    print(f"跟结构：交并比 {iou}，画出遮罩外 {out_of}", file=sys.stderr)
    if a.qwen_in:
        # Qwen 每次都会把整张重画，明暗整体会飘：按已经画好的那一半（上下文）把低频拉回输入图
        src = load_rgb(a.qwen_in)
        col = np.arange(SW)[None, :]
        xw = a.cam_x + (col - SW / 2) / MPX
        old = np.broadcast_to((xw < a.edge_m - 0.3) if a.side > 0 else (xw > a.edge_m + 0.3), (SH, SW))
        d = fill(src - paint + 128.0, old) - 128.0
        paint = np.clip(paint + lowpass(d, 24, 3.0), 0, 255)
    far = load_rgb(a.far)                                      # 远景板（画布大小），按镜头位置取这一屏看得见的那块
    fh, fw = far.shape[:2]
    pad = float(a.far_pad)
    far = load_rgb_img(Image.fromarray(far.astype(np.uint8)), (int(round(SW * (1 + 2 * pad))), int(round(SH * (1 + 2 * pad)))))
    ox = int(round(SW * pad)) + int(round(a.cam_x * a.far_shift_px_per_m))
    oy = int(round(SH * pad))
    far = far[oy:oy + SH, ox:ox + SW]
    m = np.asarray(Image.open(a.mask).convert("RGB")).astype(np.float32) / 255.0
    near3d = (m[..., 0] > 0.5) & (m[..., 2] < 0.5)
    v = cl.value(paint)
    band = a.band
    sure_near, sure_far = cl.grow(near3d, -band), ~cl.grow(near3d, band)
    bg_v = cl.value(np.clip(fill(paint, sure_far), 0, 255))
    a_out = np.clip((a.v_far - v) / (a.v_far - a.v_near), 0, 1)
    a_in = np.clip((bg_v - a.in_gap - v) / 0.8, 0, 1)
    alpha = np.where(near3d, a_in, a_out)
    # 地面线以上（墙、石堆）：遮罩里面也按明度判——Qwen 画的墙头比 3D 低、或者在遮罩里画成了天，那几块就该透明
    # （不然近层上会带着一块块天色，平移时像贴上去的补丁）。地面线以下有湿反光，亮也是地面，照遮罩。
    trust = sure_near.copy()
    trust[:a.value_rows] = (cl.grow(near3d, -48) & (v < a.v_far))[:a.value_rows]
    alpha = np.where(trust, 1.0, np.where(sure_far, 0.0, alpha)).astype(np.float32)
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255.0
    need = np.max(np.where(paint < far, (far - paint) / np.maximum(far, 1.0), (paint - far) / np.maximum(255.0 - far, 1.0)), axis=-1)
    alpha = np.where((alpha < 0.15) & (need < 0.15), 0.0, np.maximum(alpha, np.minimum(need + 0.01, 1.0) * (alpha > 0.02)))
    if a.cut_by == "paint":
        # 墙头以上按画切，而且不再按“和远景板差多少”抬透明度——Qwen 自己画的远山和远景板对不上，抬了就把它的远山糊在近层上
        alpha = top_by_paint(paint, near3d, alpha, a, far)
    # 只留新的一半 + 往已画那边多留 overlap 米，交叠带里透明度从 0 渐到 1
    col = np.arange(SW)[None, :].astype(np.float32)
    xw = a.cam_x + (col - SW / 2) / MPX
    s = a.side
    ramp = np.clip((xw - (a.edge_m - s * a.overlap)) * s / a.overlap, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    # 近层颜色按“没乘渐变的透明度”解（叠在远景板上 = 画）；渐变只乘在最后的透明度上——交叠带后面垫的是
    # 中间那屏的近层，不是远景板，按乘过渐变的透明度去解会把颜色解成黑的（接缝处一道黑竖条）
    al = alpha[..., None]
    near_rgb = np.clip((paint - (1 - al) * far) / np.maximum(al, 1e-3), 0, 255)
    near_rgb = np.where(al > 0.02, near_rgb, fill(near_rgb, alpha > 0.6))
    near_rgb, alpha, n_fill = fill_ground_holes(near_rgb, alpha, a.value_rows - 24)
    if n_fill:
        print(f"地面小洞补实 {n_fill} 像素", file=sys.stderr)
    alpha = alpha * np.broadcast_to(ramp, alpha.shape)
    keep = np.where(np.broadcast_to(ramp, alpha.shape)[0] > 0)[0]
    c0, c1 = int(keep.min()), int(keep.max()) + 1
    rgba = np.dstack([near_rgb, alpha * 255.0])[:, c0:c1]
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(a.out)
    x0 = a.cam_x + (c0 - SW / 2) / MPX
    x1 = a.cam_x + (c1 - SW / 2) / MPX
    meta = {"file": Path(a.out).name, "cam_x": a.cam_x, "box": [c0, 0, c1, SH], "x0": round(x0, 4), "x1": round(x1, 4),
            "edge_m": a.edge_m, "side": a.side, "overlap": a.overlap}
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def cut_asset(a):
    """单件（验证 2 的石堆）：Qwen 在整屏里画好的那张，按 3D 遮罩里的黄色（石堆）抠出来，脚下多留一条渐隐的带
    （画上的接触阴影和苔藓在这条带里，抠完还贴着地）。出 RGBA 和它在窗口图上的框。"""
    paint = load_qwen(a.qwen, a.flip)
    m = np.asarray(Image.open(a.mask).convert("RGB")).astype(np.float32) / 255.0
    obj = (m[..., 0] > 0.5) & (m[..., 1] > 0.5) & (m[..., 2] < 0.5)
    al = soft(cl.grow(obj, 4), 1.5)
    # 脚：每一列遮罩最下面那个像素往下 foot 像素，透明度从 1 渐到 0
    ys = np.arange(SH)[:, None]
    has = obj.any(0)
    bot = np.where(has, SH - 1 - np.argmax(obj[::-1], 0), -1)
    t = (ys - bot[None, :]) / float(a.foot)
    foot = np.where(has[None, :] & (t > 0) & (t < 1), (1 - np.clip(t, 0, 1)) ** 1.5, 0.0)
    # 脚这条带往左右也化开一点（石堆边上的苔和阴影）
    foot = np.asarray(Image.fromarray((np.clip(foot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
    al = np.maximum(al, foot * 0.9)
    ys_, xs_ = np.where(al > 0.01)
    pad = 6
    box = [max(int(xs_.min()) - pad, 0), max(int(ys_.min()) - pad, 0), min(int(xs_.max()) + pad + 1, SW), min(int(ys_.max()) + pad + 1, SH)]
    rgba = np.dstack([paint, al * 255.0])[box[1]:box[3], box[0]:box[2]]
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(a.out)
    meta = {"file": Path(a.out).name, "cam_x": a.cam_x, "box": box, "depth_y": a.depth_y, "kind": "pile"}
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def fill_holes_card(a):
    """已经切好的卡片补地面小洞（cut 里也会做；这是给 cut 加这一步之前切的卡片补的）。直接改 *_raw.png，再跑 seam-fix。"""
    img = np.asarray(Image.open(a.card).convert("RGBA")).astype(np.float32)
    rgb, al, n = fill_ground_holes(img[..., :3], img[..., 3] / 255.0, a.row0)
    print(f"{Path(a.card).name}: 补了 {n} 像素")
    if n:
        Image.fromarray(np.clip(np.dstack([rgb, al * 255.0]), 0, 255).astype(np.uint8), "RGBA").save(a.card)


def ground_strip(a):
    """地面条：把残亭那张近层最下面一条（石台前沿 + 挡墙）铺满三屏。中间那段原样（残亭这屏一个像素不变），
    往两边接的是它中间一段的复制，每接一次和前一段交叠 overlap 像素渐变过去。各屏各画的挡墙纹理不一样，
    放在一条线上接缝很扎眼；挡墙本来就是平铺的东西，用同一条最省事也最统一（生产线里“地面 = 平铺条”那一条）。"""
    near = np.asarray(Image.open(a.near).convert("RGBA")).astype(np.float32)
    CH_, CW_ = near.shape[:2]
    k = CW_ / SW                                   # 画布像素 / 1920 屏像素
    r0 = int(round(a.top_row * k))
    S = near[r0:, :, :3]
    h = S.shape[0]
    ppm = MPX * k                                  # 画布上每米多少像素
    x0, x1 = a.x0, a.x1
    W = int(round((x1 - x0) * ppm))
    out = np.zeros((h, W, 3), np.float32)
    wsum = np.zeros((h, W), np.float32)
    c_center = int(round((-EDGE - x0) * ppm))      # 中间那段放在哪
    seg = S[:, a.margin:CW_ - a.margin]            # 拿来复制的那段（去掉两头各 margin 像素）
    ov = a.overlap

    def put(img, c, ramp_l, ramp_r):
        w_ = img.shape[1]
        wt = np.ones(w_, np.float32)
        if ramp_l:
            wt[:ov] = np.linspace(0, 1, ov)
        if ramp_r:
            wt[-ov:] = np.linspace(1, 0, ov)
        lo, hi = max(c, 0), min(c + w_, W)
        if hi <= lo:
            return
        out[:, lo:hi] += img[:, lo - c:hi - c] * wt[None, lo - c:hi - c, None]
        wsum[:, lo:hi] += wt[None, lo - c:hi - c]

    put(S, c_center, True, True)
    # 往右接
    c = c_center + CW_ - ov
    while c < W:
        put(seg, c, True, True)
        c += seg.shape[1] - ov
    # 往左接
    c = c_center + ov - seg.shape[1]
    while c + seg.shape[1] > 0:
        put(seg, c, True, True)
        c -= seg.shape[1] - ov
    rgb = out / np.maximum(wsum, 1e-6)[..., None]
    # 中间那段：残亭本来的像素（交叠带只在两头）
    cc0, cc1 = c_center + ov, c_center + CW_ - ov
    rgb[:, cc0:cc1] = S[:, ov:CW_ - ov]
    al = np.ones((h, W), np.float32)
    f = int(round(a.feather * k))
    al[:f] = np.linspace(0, 1, f)[:, None]
    rgba = np.dstack([rgb, al * 255.0])
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(a.out)
    sx0 = SW / 2 + x0 * MPX
    sx1 = SW / 2 + x1 * MPX
    meta = {"file": Path(a.out).name, "cam_x": 0.0, "box": [round(sx0, 2), a.top_row, round(sx1, 2), SH], "kind": "ground"}
    print(json.dumps(meta, ensure_ascii=False))


def check(a):
    """一批窗口图先过筛：每张算“跟结构”的交并比和画出遮罩外的面积，交并比 < 0.75 或出界 > 0.25 的标废。"""
    rows = []
    for q in a.qwen:
        iou, out_of = follow_check(load_qwen(q, a.flip), a.mask, a.cam_x, a.edge_m, a.side, load_rgb(a.qwen_in) if a.qwen_in else None)
        rows.append({"图": Path(q).name, "交并比": iou, "画出遮罩外": out_of, "过筛": iou >= 0.75 and out_of <= 0.25})
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    return rows


def seam_fix(a):
    """接缝处让底下那张卡跟着上面那张一起渐变：上面的卡（后接的屏）在交叠带里透明度 = 自己的 α × 渐变 r，
    底下的卡（中间屏或前一张）原样不透明的话，上面那张画成天的地方，底下的墙会一直实到它的边上、在屏边齐刷刷断掉。
    所以底下那张在交叠带里乘 (1 - r·(1 - α上))：两张都是墙 → 正常交叉渐变、不漏远景；上面是天、底下是墙 → 墙渐渐淡掉。
    原图备份成 *_raw.png（已有就从备份重做，可以反复跑）。"""
    painted = Path(a.layers).parent
    L = json.load(open(a.layers, encoding="utf-8"))
    cards = [c for c in L.get("near_cards", []) if c.get("kind", "") == "" and "edge_m" in c]
    k = float(L["canvas"][0]) / SW

    def raw(name):
        src, bak = painted / name, painted / (Path(name).stem + "_raw.png")
        if not bak.exists():
            Image.open(src).save(bak)
        return np.asarray(Image.open(bak).convert("RGBA")).astype(np.float32)

    unders = {"near.png": {"cam_x": 0.0, "box": [0, 0, SW, SH], "scale": k}}
    for c in cards:
        unders[c["file"]] = {"cam_x": float(c["cam_x"]), "box": c["box"], "scale": 1.0}
    out = {n: raw(n) for n in unders}
    for ov in cards:
        o = raw(ov["file"])
        oc0 = ov["box"][0]
        s, e, w = int(ov["side"]), float(ov["edge_m"]), float(ov["overlap"])
        # 底下是哪张：交叠带中点落在谁的框里
        xm = e - s * w / 2
        for name, u in unders.items():
            if name == ov["file"]:
                continue
            ux0 = u["cam_x"] + (u["box"][0] - SW / 2) / MPX
            ux1 = u["cam_x"] + (u["box"][2] - SW / 2) / MPX
            if not (ux0 <= xm <= ux1):
                continue
            img = out[name]
            hh, ww = img.shape[:2]
            cols = np.arange(ww, dtype=np.float32) / u["scale"] + u["box"][0]        # 底下这张的屏幕列（它自己的镜头）
            xw = u["cam_x"] + (cols - SW / 2) / MPX
            r = np.clip((xw - (e - s * w)) * s / w, 0, 1)
            r = r * r * (3 - 2 * r)
            oc = np.round((xw - ov["cam_x"]) * MPX + SW / 2 - oc0).astype(int)        # 同一世界 x 在上面那张里的列
            ok = (r > 0) & (oc >= 0) & (oc < o.shape[1])
            rows = np.clip((np.arange(hh) / u["scale"]).astype(int), 0, o.shape[0] - 1)
            a_o = np.zeros((hh, ww), np.float32)
            a_o[:, ok] = o[rows][:, oc[ok], 3] / 255.0
            a_s = np.where(r[None, :] > 0.02, np.clip(a_o / np.maximum(r[None, :], 1e-3), 0, 1), 1.0)
            img[..., 3] *= 1 - r[None, :] * (1 - a_s)
            print(f"{name} 被 {ov['file']} 的交叠带改了 {int(ok.sum())} 列")
    for name, img in out.items():
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(painted / name)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("far-in")
    p.add_argument("--painted", required=True, help="残亭的画层目录（far.png、near.png）")
    p.add_argument("--far-struct", required=True, help="Godot --structure 出的 远景结构_游戏镜头.png")
    p.add_argument("--out", required=True)
    p = sub.add_parser("far-out")
    p.add_argument("--painted", required=True)
    p.add_argument("--work", required=True, help="far-in 的输出目录（要里面的 far_hole.png）")
    p.add_argument("--qwen", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--patch", default="", help="抹掉的小亮点：x,y,半径;x,y,半径（画布坐标）")
    p.add_argument("--grow", type=int, default=28)
    p.add_argument("--feather", type=float, default=40.0)
    p = sub.add_parser("window")
    for k in ("--ctx", "--struct", "--mask", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--cam-x", type=float, required=True)
    p.add_argument("--edge-m", type=float, required=True, help="已经画好的近层画到哪个 x（残亭那张是 ±9.355）")
    p.add_argument("--side", type=int, required=True)
    p = sub.add_parser("cut")
    for k in ("--qwen", "--mask", "--far", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--qwen-in", help="送去的那张输入图（拿已画好的那一半对齐低频）")
    p.add_argument("--cam-x", type=float, required=True)
    p.add_argument("--edge-m", type=float, required=True)
    p.add_argument("--side", type=int, required=True)
    p.add_argument("--overlap", type=float, default=1.0)
    p.add_argument("--flip", action="store_true", help="送去的窗口是左右翻过的，画回来翻回去")
    p.add_argument("--far-pad", type=float, default=0.01)
    p.add_argument("--far-shift-px-per-m", type=float, default=SW / (VIEW_W * (Z0 + 9000.0) / cl.CAM_DIST), help="远景板随镜头平移在屏上挪多少像素/米（立在 Z0+9000 米处约 0.68）")
    p.add_argument("--band", type=int, default=14)
    p.add_argument("--value-rows", type=int, default=880, help="这一行以上（地面线以上）遮罩里面也按明度判透明")
    p.add_argument("--in-gap", type=float, default=0.45)
    p.add_argument("--v-near", type=float, default=2.3)
    p.add_argument("--v-far", type=float, default=3.5)
    p.add_argument("--cut-by", choices=["paint", "mask"], default="paint", help="地面线以上按画切（默认）还是按 3D 遮罩+明度切（旧）")
    p.add_argument("--paint-grow", type=int, default=24, help="按画切时，画出遮罩外多少像素以内的墙头还算")
    p.add_argument("--v-seed", type=float, default=2.5, help="按画切时，明度低于它的一定是实体")
    p.add_argument("--far-same", type=float, default=12.0, help="按画切时，遮罩外和远景板差不到这么多（0–255）的当远景，不上近层；0 关掉")
    p = sub.add_parser("cut-asset")
    for k in ("--qwen", "--mask", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--cam-x", type=float, required=True)
    p.add_argument("--depth-y", type=float, required=True, help="单件立在哪个纵深（世界 y）")
    p.add_argument("--foot", type=int, default=16, help="脚下多留多少像素渐隐的带")
    p.add_argument("--flip", action="store_true")
    p = sub.add_parser("fill-holes")
    p.add_argument("--card", required=True, help="近层卡片（改 *_raw.png）")
    p.add_argument("--row0", type=int, default=856, help="这一行以下才补（默认 地面线 880 − 24）")
    p = sub.add_parser("seam-fix")
    p.add_argument("--layers", required=True, help="画层目录里的 layers.json（near_cards 要带 edge_m/side/overlap）")
    p = sub.add_parser("check")
    p.add_argument("--qwen", nargs="+", required=True)
    p.add_argument("--qwen-in", help="送去的窗口图（里面远景板上本来就暗的山不算出界）")
    p.add_argument("--mask", required=True)
    p.add_argument("--cam-x", type=float, required=True)
    p.add_argument("--edge-m", type=float, required=True)
    p.add_argument("--side", type=int, required=True)
    p.add_argument("--flip", action="store_true")
    p = sub.add_parser("ground-strip")
    p.add_argument("--near", required=True, help="残亭的 near.png（画布大小）")
    p.add_argument("--out", required=True)
    p.add_argument("--top-row", type=int, default=906, help="从 1080 屏的第几行往下算地面条（石台前沿上面一点）")
    p.add_argument("--feather", type=int, default=16, help="上沿羽化多少行（1080 屏）")
    p.add_argument("--x0", type=float, default=-28.2)
    p.add_argument("--x1", type=float, default=28.2)
    p.add_argument("--margin", type=int, default=240, help="复制段两头各去掉多少画布像素")
    p.add_argument("--overlap", type=int, default=360, help="相邻两段交叠多少画布像素")
    a = ap.parse_args()
    {"ground-strip": ground_strip, "far-in": far_in, "far-out": far_out, "window": window, "cut": cut, "cut-asset": cut_asset, "check": check, "seam-fix": seam_fix, "fill-holes": fill_holes_card}[a.cmd](a)


if __name__ == "__main__":
    main()
