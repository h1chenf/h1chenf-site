"""精灵打光预览（纯 numpy，不依赖 Blender）：模拟游戏里"离灯远 / 靠近灯"两种状态。

规则（12-16 用户定）：主角不是平涂纯黑。
  离灯远 = 更冷的深墨色，但身体仍然够暗；
  靠近灯 = 实心，朝灯那一侧有一条 1px 的暖轮廓光，边缘是硬的；
  不用墨洇边（那是洇影的画法）。
Godot 里的对应做法：Sprite2D 用 CanvasTexture（diffuse = hero_color，normal = hero_normal），
场景里的 PointLight2D 自然会给出朝灯面的受光；1px 暖轮廓光用一个很短的 canvas_item shader 做
（轮廓像素 + 法线朝灯）。这里的函数就是那个 shader 的参考实现。
"""
from __future__ import annotations

import numpy as np

import hero_palette as PAL


def lit(color, normal, lamp_dir=None, lamp_strength=0.0, far=1.0, rim=True):
    """color/normal: (H,W,4) uint8。lamp_dir: 画面空间里灯相对角色的方向 (x 右, y 上)，None = 没有灯。
    far: 0–1，离灯多远（1 = 完全在暗处，整体偏冷）。返回 (H,W,4) uint8。"""
    a = color[..., 3] > 0
    c = color[..., :3].astype(float) / 255.0
    n = normal[..., :3].astype(float) / 255.0 * 2.0 - 1.0
    cold = np.array(PAL.FAR_TINT)
    out = c * (cold * far + (1.0 - far))
    if lamp_dir is not None and lamp_strength > 0:
        L = np.array([lamp_dir[0], lamp_dir[1], 0.45], float)
        L /= np.linalg.norm(L)
        d = np.clip(n @ L, 0.0, 1.0)
        step = np.where(d > 0.62, 1.0, np.where(d > 0.25, 0.45, 0.0))      # 两档硬边，不要渐变
        warm = np.array(PAL.LAMP_WARM)
        out = out + c * warm * step[..., None] * lamp_strength * 2.2
        if rim:
            # 轮廓像素：朝灯方向的邻格是空的
            dx = 1 if lamp_dir[0] > 0.3 else (-1 if lamp_dir[0] < -0.3 else 0)
            dy = -1 if lamp_dir[1] > 0.3 else (1 if lamp_dir[1] < -0.3 else 0)
            pa = np.pad(a, 1)
            H, W = a.shape
            edge = np.zeros_like(a)
            if dx:
                edge |= a & ~pa[1:H + 1, 1 + dx:W + 1 + dx]
            if dy:
                edge |= a & ~pa[1 + dy:H + 1 + dy, 1:W + 1]
            l2 = np.array([lamp_dir[0], lamp_dir[1]], float)
            l2 /= max(np.linalg.norm(l2), 1e-6)
            facing = (n[..., 0] * l2[0] + n[..., 1] * l2[1]) > 0.15
            r = edge & facing
            out[r] = np.array(PAL.RIM_WARM) * min(1.0, 0.55 + lamp_strength * 0.5)
    res = np.zeros_like(color)
    res[..., :3] = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    res[..., 3] = color[..., 3]
    return res
