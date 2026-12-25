"""几个脚本共用：镜头怎么摆、料子归哪一类、几何通道怎么读。"""
import json
import numpy as np

W, H = 1920, 1080
WIDTH, DIST, EYE, HZ = 18.67, 16.0, 1.055, (569 - 6) / 756.0          # 人走的线上一屏多宽；镜头离那条线多远、多高；地平线在画面的几成
F = DIST * W / WIDTH                                                   # 焦距（像素）
KIND = {"黑幕": 1, "灰幕": 1, "黑布": 1, "白幕": 2, "白布": 2, "灰布": 2, "花边": 2, "人台": 2, "蜡": 2, "窗纸": 3, "光": 3, "大理石": 4, "石缝": 4}
LINE = ("线", "拉绳", "黑索")
CLOTH = ("黑幕", "白幕", "灰幕", "白布", "灰布", "黑布")


def geo(path, x):
    """x：镜头左右站在哪。返回 P（世界坐标，Blender 的）、N、料子、哪一件、深度。"""
    d = np.load(f"{path}/geo_{x:g}.npz")
    z = d["z"]
    X, Y = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    P = np.stack([(X - W / 2) / F * z + x, z - DIST, (HZ * H - Y) / F * z + EYE], -1).astype(np.float32)
    return P, d["N"].astype(np.float32), d["key"] % 256, d["key"] // 256, z


def names(path):
    j = json.load(open(f"{path}/names.json"))
    return {n: i for i, n in enumerate(j["mats"], 1)}, {n: i for i, n in enumerate(j["objs"], 1)}


def project(P, x):
    """世界 → 画面（1920×1080 的像素）和深度"""
    z = P[..., 1] + DIST
    return (P[..., 0] - x) / z * F + W / 2, HZ * H - (P[..., 2] - EYE) / z * F, z


to_gd = lambda P: np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)     # Blender → Godot
