"""残亭油画房间 · 石面接光用的结构图：把 3D 结构（亭子、石台、石堆）的朝向和纵深写成一张图，和近层画对齐。

输入：oil_live 跑 `godot --path tools/art/godot/oil_live --rendering-driver opengl3 -- --shader --geo 目录` 出的
  法线_游戏镜头.png（RGB = 镜头空间法线 * 0.5 + 0.5）、纵深_游戏镜头.png（R、G = 40–120 米的高低 8 位）。
  两张都是游戏镜头（不推近、不平移）1920x1080 取景，和画布（near.png）同一个取景，只是分辨率不同；游戏里按 UV 取。
输出：geo.png（1920x1080 RGBA）：RGB = 法线 * 0.5 + 0.5，A = (纵深 - 40) / 30（0 = 没有结构）。

处理：多重采样会把边上的法线、纵深和黑底混在一起，边上一圈用里面最近的值补；
法线轻轻糊 1.5 像素（只留石块大面和倒角，不留模型上的碎面），再归一化。
地面的石板缝补平：模型的地面是一块块石板，板缝里露出朝旁边的小面；画上的地面是一整片湿石面，没有这些缝，
  贴着地的光（残烛）一照，缝就成了一个个黑楔子。所以把地面（离地 0.3 米以内朝上的面）中间不到 14 像素宽的缝当成地面：朝向取旁边地面的，
  纵深按旁边地面的高度从这一行的视线算回去。
画和结构对得上：近层画的透明边和结构遮罩交并比 0.96，石块缝基本落在模型的石块缝上（12-17 量过）。
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

CAM_H, CAM_PITCH = 9.846, 6.0                 # 游戏镜头的高度（米）和俯角（度），和 oil_room.gd / scene.json 一致
TAN_Y = 18.8 / (2.0 * 60.0) * 1080.0 / 1920.0  # 半个画面高的正切
SEAM = 15                  # 补多宽的缝（像素，奇数）
FLOOR_TOP = 0.3            # 只补离地这么高以内的（米）：屋顶瓦缝、墙头不动

D0, D1 = 40.0, 120.0       # 纵深图的量程（和 geo_capture.gdshader 一致）
A0, A1 = 40.0, 70.0        # 写进 A 的量程：0.12 米一档


def fill_edges(val, valid, steps=4):
    """valid 以外、但在结构里的像素，用旁边 valid 的值补（一圈一圈往外扩）"""
    val = val.copy()
    valid = valid.copy()
    for _ in range(steps):
        acc = np.zeros_like(val)
        cnt = np.zeros(valid.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v = np.roll(np.roll(valid, dy, 0), dx, 1)
                acc += np.roll(np.roll(val, dy, 0), dx, 1) * v[..., None]
                cnt += v
        grow = (~valid) & (cnt > 0)
        val[grow] = acc[grow] / cnt[grow][:, None]
        valid = valid | grow
    return val, valid


def box_mean(val, w, size):
    """按权重 w 的方框平均（积分图），val 是 HxW 或 HxWxC"""
    r = size // 2
    v = val * (w[..., None] if val.ndim == 3 else w)

    def box(x):
        pad = [(r + 1, r), (r + 1, r)] + [(0, 0)] * (x.ndim - 2)
        c = np.pad(x, pad).cumsum(0).cumsum(1)
        return c[size:, size:] - c[:-size, size:] - c[size:, :-size] + c[:-size, :-size]

    sw = np.maximum(box(w), 1e-6)
    return box(v) / (sw[..., None] if val.ndim == 3 else sw)


def flatten_floor_seams(nrm, dep, inside):
    """朝上的面中间的窄缝补成地面，返回新的法线、纵深和补了多少像素"""
    h = nrm.shape[0]
    up = (nrm[..., 1] > 0.6) & inside
    im = Image.fromarray((up * 255).astype(np.uint8))
    closed = np.asarray(im.filter(ImageFilter.MaxFilter(SEAM)).filter(ImageFilter.MinFilter(SEAM))) > 127
    fill = closed & ~up & inside
    if not fill.any():
        return nrm, dep, 0
    w = up.astype(np.float32)
    n_avg = box_mean(nrm, w, SEAM * 2 + 1)
    # 地面高度：视线上纵深 d 处的高度 = CAM_H + d * (cos * t - sin)，t = 这一行的正切
    t = (1.0 - (np.arange(h, dtype=np.float32) + 0.5) / h * 2.0) * TAN_Y
    k = (np.cos(np.radians(CAM_PITCH)) * t - np.sin(np.radians(CAM_PITCH)))[:, None]
    height = CAM_H + dep * k
    h_avg = box_mean(height, w, SEAM * 2 + 1)
    d_new = (h_avg - CAM_H) / np.minimum(k, -1e-3)
    ok = fill & (k < -1e-3) & (np.abs(d_new - dep) < 1.5) & (h_avg < FLOOR_TOP)      # 只动地面上、离原来不远的
    nrm = nrm.copy()
    dep = dep.copy()
    nrm[ok] = n_avg[ok]
    dep[ok] = d_new[ok]
    return nrm, dep, int(ok.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geo", required=True, help="oil_live --geo 出的目录")
    ap.add_argument("--out", required=True, help="geo.png 输出路径")
    a = ap.parse_args()
    g = Path(a.geo)
    n8 = np.asarray(Image.open(g / "法线_游戏镜头.png").convert("RGB")).astype(np.float32)
    d8 = np.asarray(Image.open(g / "纵深_游戏镜头.png").convert("RGB")).astype(np.float32)
    inside = n8.sum(2) > 0
    core = np.asarray(Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))) > 127
    nrm = n8 / 255.0 * 2.0 - 1.0
    dep = D0 + (d8[..., 0] + d8[..., 1] / 255.0) / 255.0 * (D1 - D0)
    both = np.concatenate([nrm, dep[..., None]], 2)
    both, ok = fill_edges(both, core)
    nrm, dep = both[..., :3], both[..., 3]
    nrm, dep, seams = flatten_floor_seams(nrm, dep, inside)
    # 轻糊法线（可分离高斯，numpy 自己做：PIL 的模糊不收浮点图）
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        nrm = sum(np.roll(nrm, i - 4, axis) * w for i, w in enumerate(k))
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-4)
    nrm[~inside] = [0.0, 0.0, 1.0]
    rgb = np.clip((nrm * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    a8 = np.where(inside, np.clip((dep - A0) / (A1 - A0) * 254 + 1.5, 1, 255), 0).astype(np.uint8)
    out = np.dstack([rgb, a8])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(a.out)
    print("geo: 结构占 %.1f%%，纵深 %.1f–%.1f 米，地面缝补了 %d 像素" % (inside.mean() * 100, dep[inside].min(), dep[inside].max(), seams))


if __name__ == "__main__":
    main()
