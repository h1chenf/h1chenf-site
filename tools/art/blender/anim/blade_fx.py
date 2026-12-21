"""判定帧的刀光：按这一拍的姿势算出刀尖扫过的弧，画成一缕由细到宽、由淡到亮的月牙。

    from blade_fx import trail_layers
    under, over = trail_layers(R, pose, spec, ppm, size, origin)

under / over 是两张 RGBA（float，0–255，未预乘）：弧线里离镜头远的那半在人后面，近的那半盖在人前面。
spec（写在 moves_blade.MOVES 每招的 fx 里）：
  mode="plane"   竖着抡的刀（撩、挑、劈）：刀尖绕握刀肩在画面里转 sweep 度到现在的位置。
                 sweep > 0 = 从上往前往下劈下来，sweep < 0 = 从下往上撩上去。
  mode="round"   横着扫的刀：刀尖绕握刀肩水平转 sweep 度。sweep > 0 = 正手，从身后经镜头这一侧扫到
                 身前；sweep < 0 = 反手，从身前经镜头这一侧抽到身后。rise = 起点比终点高多少度。
  mode="thrust"  刺：刀身上一圈气环 + 两道细线。
  width          月牙最宽处占半径的多少（默认 0.11）；ink=True 外缘带一道墨；splash=True 刀尖砸地溅墨。
颜色用 08 规范色板：刀光素白 vfx_blade_edge，墨用主角剪影的墨色。
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

WHITE = (224, 222, 209)      # 08 色板 vfx_blade_edge (0.88, 0.87, 0.82)
INK = (30, 32, 36)
N = 56


def _geo(R, pose):
    P = R.poser
    b = R.spec.bones
    mats = P.solve(pose)
    S = mats[b["uarm_n"]].translation.copy()
    sw = mats[b["sword"]]
    d = sw.to_3x3().col[1].normalized()
    return P, S, sw.translation.copy(), d


def trail_layers(R, pose, spec, ppm, size, origin, ss=3):
    w, h = size
    P, S, hilt, bd = _geo(R, pose)
    fwd, up, right = P.fwd, P.up, P.right
    tip = hilt + bd * R.blade_len
    layers = [Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0)) for _ in range(2)]
    draws = [ImageDraw.Draw(im) for im in layers]

    def px(v, drop=0.0):
        return ((origin[0] + v.dot(fwd) * ppm) * ss, (origin[1] - (v.dot(up) - drop) * ppm) * ss)

    mode = spec.get("mode", "plane")
    if mode == "thrust":
        d0, d1 = draws
        n = up - bd * up.dot(bd)
        n = n.normalized()
        c = hilt + bd * R.blade_len * 0.60
        rx, ry = 0.045 * ppm * ss, 0.21 * ppm * ss
        cx, cy = px(c)
        ang = math.degrees(math.atan2(bd.dot(up), bd.dot(fwd)))
        ring = Image.new("RGBA", layers[1].size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=WHITE + (240,), width=max(2, int(0.018 * ppm * ss)))
        ring = ring.rotate(ang, center=(cx, cy), resample=Image.BICUBIC)
        layers[1] = Image.alpha_composite(layers[1], ring)
        d1 = ImageDraw.Draw(layers[1])
        for off, a0, a1, al in ((0.055, -0.75, 0.50, 170), (-0.05, -0.45, 0.82, 140)):
            p0, p1 = px(hilt + bd * R.blade_len * a0 + n * off), px(hilt + bd * R.blade_len * a1 + n * off)
            d1.line([p0, p1], fill=WHITE + (al,), width=max(1, int(0.010 * ppm * ss)))
        for a in (-26, 0, 26):                       # 刀尖一点炸开的短线
            r = math.radians(a)
            v = (bd * math.cos(r) + n * math.sin(r)) * 0.20
            d1.line([px(tip + v * 0.25), px(tip + v)], fill=WHITE + (230,), width=max(1, int(0.012 * ppm * ss)))
    else:
        v = tip - S
        r = v.length
        fx, uy, rz = v.dot(fwd), v.dot(up), v.dot(right)
        sweep = math.radians(spec.get("sweep", 120.0))
        wmax = spec.get("width", 0.11)
        outer, depth = [], []
        for i in range(N + 1):
            t = i / N
            if mode == "round":
                yaw = math.atan2(rz, fx) + sweep * (1 - t)
                el = math.asin(max(-1, min(1, uy / r))) + math.radians(spec.get("rise", 0.0)) * (1 - t)
                d = (fwd * math.cos(yaw) + right * math.sin(yaw)) * math.cos(el) + up * math.sin(el)
            else:
                rr = math.hypot(fx, uy)
                a = math.atan2(uy, fx) + sweep * (1 - t)
                d = (fwd * math.cos(a) + up * math.sin(a)) * (rr / r) + right * (rz / r)
            near = d.dot(right)
            drop = 0.20 * r * near if mode == "round" else 0.0     # 镜头略高：近处的弧画得略低，平扫才张得开
            outer.append(px(S + d * r, drop))
            depth.append(near)
        # 月牙：沿弧线的法线方向往圆心那边加厚。竖抡的刀由细到宽、宽的那头贴着刀身；
        # 横扫的弧在画面里是一条扁线，做成两头尖的柳叶形。
        cx, cy = px(S)
        inner = []
        for i in range(N + 1):
            t = i / N
            x0, y0 = outer[max(0, i - 1)]
            x1, y1 = outer[min(N, i + 1)]
            nx, ny = -(y1 - y0), (x1 - x0)
            nl = math.hypot(nx, ny) or 1.0
            nx, ny = nx / nl, ny / nl
            ox_, oy_ = outer[i]
            if mode == "round":
                if ny < 0:                                   # 柳叶一律往下加厚（镜头在上方，看到的是弧的上表面）
                    nx, ny = -nx, -ny
                th = wmax * r * 1.5 * (t ** 1.1) * ((1 - t) ** 0.45)
            else:
                if (cx - ox_) * nx + (cy - oy_) * ny < 0:
                    nx, ny = -nx, -ny
                th = wmax * r * (t ** 1.6)
            inner.append((ox_ + nx * th * ppm * ss, oy_ + ny * th * ppm * ss))
        for i in range(N):
            t = (i + 0.5) / N
            al = int(235 * (t ** 1.7))
            if al < 4:
                continue
            k = 1 if (depth[i] + depth[i + 1]) * 0.5 > -0.12 else 0
            draws[k].polygon([outer[i], outer[i + 1], inner[i + 1], inner[i]], fill=WHITE + (al,))
            if spec.get("ink"):
                ia = int(150 * (1 - abs(t - 0.6) * 1.7)) if abs(t - 0.6) < 0.58 else 0
                draws[k].line([outer[i], outer[i + 1]], fill=INK + (max(0, ia),),
                              width=max(2, int(0.012 * ppm * ss * (0.4 + t))))
        if spec.get("splash"):
            # 砸地：贴着地面往两边溅开的墨点，夹几星素白
            rng = np.random.RandomState(7)
            base = hilt + bd * (R.blade_len - pose.get("stab", 0.0) - 0.02)
            for k in range(16):
                a = math.radians(rng.choice([rng.uniform(8, 50), rng.uniform(125, 172)]))
                ln = rng.uniform(0.10, 0.42)
                v0 = (fwd * math.cos(a) + up * math.sin(a))
                x, y = px(base + v0 * ln)
                rad = 0.011 * ppm * ss * rng.uniform(0.5, 1.5)
                col = (WHITE + (220,)) if k % 4 == 0 else (INK + (215,))
                draws[1].ellipse([x - rad * 1.6, y - rad, x + rad * 1.6, y + rad], fill=col)
            for a in (24, 150):
                r_ = math.radians(a)
                v0 = (fwd * math.cos(r_) + up * math.sin(r_))
                draws[1].line([px(base + v0 * 0.04), px(base + v0 * 0.30)], fill=INK + (190,),
                              width=max(2, int(0.012 * ppm * ss)))
    out = []
    for im in layers:
        arr = np.asarray(im, np.float32)
        a = arr[..., 3:4]
        prem = np.concatenate([arr[..., :3] * a / 255.0, a], axis=-1)
        prem = prem.reshape(h, ss, w, ss, 4).mean(axis=(1, 3))
        out.append(prem)                              # 预乘后的 RGBA
    return out[0], out[1]


def wake_ribbons(R, pose, spec, n=32, floor=None):
    """这一刀扫过的那片空间，给游戏里的“空间波动”刀痕用（12-17 用户：刀痕不要白光，要透明的、让空间轻微波动的效果）。

    返回几条带子，每条 {"prof", "t0", "pts"}：
      pts   一串 [外缘 x, 外缘 y, 内缘 x, 内缘 y, 强弱]，单位米，x 往前、y 往上，相对根节点；
            顺着刀走的方向排：第一行 = 这一刀最早扫到的地方，最后一行 = 刀现在的位置。
      prof  带子的样子：0 = 立着抡的弧（外缘 = 刀尖那一侧最强），1 = 刺（正中最强），2 = 贴地往外荡的那一圈（内缘最强），
            3 = 横扫（外缘最强；起头那一段在身后，游戏里前半画得弱、越到刀跟前越清楚）。
      t0    比出刀晚多少秒才开始（砸地那一圈在刀落地之后）。
    floor 踩地的帧给地面高度（米，一般 0）：弧线低于地面的那一段压到地面上并淡掉（刀没有从地底下过）。
    形状和 trail_layers 用的是同一套（moves_blade.MOVES 每招的 fx）：外缘 = 刀尖绕握刀肩走的弧，内缘 = 护手走的弧。
    """
    P, S, hilt, bd = _geo(R, pose)
    fwd, up, right = P.fwd, P.up, P.right
    tip = hilt + bd * R.blade_len

    def xy(v, drop=0.0):
        return v.dot(fwd), v.dot(up) - drop

    mode = spec.get("mode", "plane")
    out = []
    if mode == "thrust":
        nrm = (up - bd * up.dot(bd)).normalized()
        pts = []
        for i in range(n + 1):
            t = i / n
            c = hilt + bd * R.blade_len * (-1.15 + t * 2.40)      # 从手后面（冲过来的那一段）到刀尖前面一点
            hw = 0.09 + 0.22 * math.sin(math.pi * t ** 1.25)      # 中段最宽约 0.3 米：太窄的话缩到像素房间只剩两三个像素，看不出来
            xo, yo = xy(c + nrm * hw)
            xi, yi = xy(c - nrm * hw)
            pts.append([xo, yo, xi, yi, 1.0])
        out.append({"prof": 1, "t0": 0.0, "pts": pts})
        return out

    v = tip - S
    r = v.length
    rin = min(max((hilt - S).length, 0.30 * r), 0.62 * r)
    fx, uy, rz = v.dot(fwd), v.dot(up), v.dot(right)
    sweep = math.radians(spec.get("sweep", 120.0))
    pts = []
    for i in range(n + 1):
        t = i / n
        if mode == "round":
            yaw = math.atan2(rz, fx) + sweep * (1 - t)
            el = math.asin(max(-1, min(1, uy / r))) + math.radians(spec.get("rise", 0.0)) * (1 - t)
            d = (fwd * math.cos(yaw) + right * math.sin(yaw)) * math.cos(el) + up * math.sin(el)
        else:
            rr = math.hypot(fx, uy)
            a = math.atan2(uy, fx) + sweep * (1 - t)
            d = (fwd * math.cos(a) + up * math.sin(a)) * (rr / r) + right * (rz / r)
        near = d.dot(right)
        k = 0.30 * near if mode == "round" else 0.0               # 镜头略高，近处的弧画得略低（比 trail_layers 的 0.20 再立起来一点：横扫从侧面看太薄）
        xo, yo = xy(S + d * r, k * r)
        xi, yi = xy(S + d * rin, k * rin)
        w = 1.0
        if mode == "round":                                        # 绕到身子后面的那一段淡掉（那里隔着人）
            w = min(1.0, max(0.0, (near + 0.60) / 0.55))
        if floor is not None and yo < floor:
            w *= max(0.0, 1.0 - (floor - yo) / 0.12)
        pts.append([xo, yo, xi, yi, w])
    out.append({"prof": 3 if mode == "round" else 0, "t0": 0.0, "pts": pts})
    if spec.get("splash"):
        # 砸地：从刀尖入地的那一点贴着地面往两边荡开
        base = hilt + bd * (R.blade_len - pose.get("stab", 0.0) - 0.02)
        bx, by = xy(base)
        for side in (1.0, -1.0):
            pts = []
            for i in range(n // 2 + 1):
                t = i / (n // 2)
                x = bx + side * (0.06 + 1.20 * t)
                pts.append([x, by + 0.07 + 0.36 * (1 - t) ** 0.7, x, by - 0.03, 1.0])
            out.append({"prof": 2, "t0": 0.035, "pts": pts})
    if floor is not None:
        for rb in out:
            for q in rb["pts"]:
                q[1] = max(q[1], floor)
                q[3] = max(q[3], floor)
    return out


def over(dst: np.ndarray, layer: np.ndarray) -> np.ndarray:
    """把 trail_layers 的一层（预乘 RGBA）盖到 RGB 图上。"""
    a = layer[..., 3:4] / 255.0
    return dst * (1 - a) + layer[..., :3]
