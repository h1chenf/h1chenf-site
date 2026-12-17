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
    d = cl.fill_holes(far - struct + 128.0, ~hole) - 128.0
    adj = np.clip(struct + lowpass(d, 16, 2.0), 0, 255)
    w = soft(hole, 6)[..., None]
    out = far * (1 - w) + adj * w
    save(out, Path(a.out) / "far_in.png")
    save(np.asarray(Image.fromarray(out.astype(np.uint8)).resize((SW, SH), Image.LANCZOS)), Path(a.out) / "F_远景去残影.png")
    Image.fromarray((hole * 255).astype(np.uint8)).save(Path(a.out) / "far_hole.png")
    print("far_in: 洞占", round(float(hole.mean()) * 100, 1), "%")


def far_out(a):
    """Qwen 重画的远景（1920x1088 或 1920x1080）→ 只取洞里，低频对齐到 far.png 看得见的地方"""
    painted = Path(a.painted)
    far = load_rgb(painted / "far.png")
    H, W = far.shape[:2]
    hole = np.asarray(Image.open(Path(a.work) / "far_hole.png")) > 127
    q = Image.open(a.qwen).convert("RGB")
    if q.size[1] == 1088:                 # Qwen 1920x1088 对 1920x1080 的输入是上下各多 4 行
        q = q.crop((0, 4, 1920, 1084))
    q = load_rgb_img(q, (W, H))
    d = cl.fill_holes(far - q + 128.0, ~cl.grow(hole, 24)) - 128.0
    q = q + lowpass(d, 16, 2.0)
    w = soft(hole, 10)[..., None]
    out = far * (1 - w) + q * w
    save(out, Path(a.out))
    print("far_clean ->", a.out)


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


def cut(a):
    """Qwen 画回来的接画窗口 → 近层卡片（只留新的一半 + 交叠带）"""
    q = Image.open(a.qwen).convert("RGB")
    if q.size[1] == 1088:
        q = q.crop((0, 4, 1920, 1084))
    paint = load_rgb_img(q, (SW, SH))
    if a.qwen_in:
        # Qwen 每次都会把整张重画，明暗整体会飘：按已经画好的那一半（上下文）把低频拉回输入图
        src = load_rgb(a.qwen_in)
        col = np.arange(SW)[None, :]
        xw = a.cam_x + (col - SW / 2) / MPX
        old = np.broadcast_to((xw < a.edge_m - 0.3) if a.side > 0 else (xw > a.edge_m + 0.3), (SH, SW))
        d = cl.fill_holes(src - paint + 128.0, old) - 128.0
        paint = paint + lowpass(d, 24, 3.0)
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
    bg_v = cl.value(np.clip(cl.fill_holes(paint, sure_far), 0, 255))
    a_out = np.clip((a.v_far - v) / (a.v_far - a.v_near), 0, 1)
    a_in = np.clip((bg_v - a.in_gap - v) / 0.8, 0, 1)
    alpha = np.where(near3d, a_in, a_out)
    alpha = np.where(sure_near, 1.0, np.where(sure_far, 0.0, alpha)).astype(np.float32)
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255.0
    need = np.max(np.where(paint < far, (far - paint) / np.maximum(far, 1.0), (paint - far) / np.maximum(255.0 - far, 1.0)), axis=-1)
    alpha = np.where((alpha < 0.15) & (need < 0.15), 0.0, np.maximum(alpha, np.minimum(need + 0.01, 1.0) * (alpha > 0.02)))
    # 只留新的一半 + 往已画那边多留 overlap 米，交叠带里透明度从 0 渐到 1
    col = np.arange(SW)[None, :].astype(np.float32)
    xw = a.cam_x + (col - SW / 2) / MPX
    s = a.side
    ramp = np.clip((xw - (a.edge_m - s * a.overlap)) * s / a.overlap, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    alpha = alpha * np.broadcast_to(ramp, alpha.shape)
    al = alpha[..., None]
    near_rgb = np.clip((paint - (1 - al) * far) / np.maximum(al, 1e-3), 0, 255)
    near_rgb = np.where(al > 0.02, near_rgb, cl.fill_holes(near_rgb, alpha > 0.6))
    keep = np.where(np.broadcast_to(ramp, alpha.shape)[0] > 0)[0]
    c0, c1 = int(keep.min()), int(keep.max()) + 1
    rgba = np.dstack([near_rgb, alpha * 255.0])[:, c0:c1]
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(a.out)
    x0 = a.cam_x + (c0 - SW / 2) / MPX
    x1 = a.cam_x + (c1 - SW / 2) / MPX
    meta = {"file": Path(a.out).name, "cam_x": a.cam_x, "box": [c0, 0, c1, SH], "x0": round(x0, 4), "x1": round(x1, 4)}
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def cut_asset(a):
    """单件（验证 2 的石堆）：Qwen 在整屏里画好的那张，按 3D 遮罩里的黄色（石堆）抠出来，脚下多留一条渐隐的带
    （画上的接触阴影和苔藓在这条带里，抠完还贴着地）。出 RGBA 和它在窗口图上的框。"""
    q = Image.open(a.qwen).convert("RGB")
    if q.size[1] == 1088:
        q = q.crop((0, 4, 1920, 1084))
    paint = load_rgb_img(q, (SW, SH))
    m = np.asarray(Image.open(a.mask).convert("RGB")).astype(np.float32) / 255.0
    obj = (m[..., 0] > 0.5) & (m[..., 1] > 0.5) & (m[..., 2] < 0.5)
    al = soft(cl.grow(obj, 4), 1.5)
    # 脚：每一列遮罩最下面那个像素往下 foot 像素，透明度从 1 渐到 0
    ys = np.arange(SH)[:, None]
    has = obj.any(0)
    bot = np.where(has, SH - 1 - np.argmax(obj[::-1], 0), -1)
    t = (ys - bot[None, :]) / float(a.foot)
    foot = np.where(has[None, :] & (t > 0) & (t < 1), (1 - t) ** 1.5, 0.0)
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
    p.add_argument("--far-pad", type=float, default=0.01)
    p.add_argument("--far-shift-px-per-m", type=float, default=SW / (VIEW_W * (Z0 + 9000.0) / cl.CAM_DIST), help="远景板随镜头平移在屏上挪多少像素/米（立在 Z0+9000 米处约 0.68）")
    p.add_argument("--band", type=int, default=14)
    p.add_argument("--in-gap", type=float, default=0.45)
    p.add_argument("--v-near", type=float, default=2.3)
    p.add_argument("--v-far", type=float, default=3.5)
    p = sub.add_parser("cut-asset")
    for k in ("--qwen", "--mask", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--cam-x", type=float, required=True)
    p.add_argument("--depth-y", type=float, required=True, help="单件立在哪个纵深（世界 y）")
    p.add_argument("--foot", type=int, default=16, help="脚下多留多少像素渐隐的带")
    a = ap.parse_args()
    {"far-in": far_in, "far-out": far_out, "window": window, "cut": cut, "cut-asset": cut_asset}[a.cmd](a)


if __name__ == "__main__":
    main()
