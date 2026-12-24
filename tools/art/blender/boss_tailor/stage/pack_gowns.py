"""把十四件裙子（减过面的）打成游戏能读的一包。

用法：pack_gowns.py 来处 去处
  来处  每件一个 g_<字母>.npz（V 顶点，颈口是原点；F 三角面；N 法线；mi 每面用第几种料；mats 料的名字；ao 每个点正反两面被挡住多少），layers.py 的 gowns 出的
  去处  写 gowns.json（每件从第几个点、第几个面开始）和 gowns.bin.gz（位置 3、法线 3、颜色 4 字节、反面遮挡 2，再接面表）
坐标照 Blender：x 右、y 往里、z 上；换成 Godot 的在 gown.gdshader 里做（裙摆怎么撑开也在那儿算，照原来的坐标好写）。
"""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

# 料: (明度 0–10, 偏色)。照戏台 look.py 的 MATS，同一把尺子
CLOTH = {
    "白布": (7.8, (1.04, 0.986, 0.975)),
    "灰布": (3.5, (0.99, 0.99, 1.03)),
    "黑布": (1.6, (0.98, 0.98, 1.05)),
    "人台": (6.6, (1.045, 0.988, 0.965)),
    "滚边": (2.2, (1, 1, 1)),
    "暗处": (0.9, (0.945, 0.972, 1.125)),
    "蜡": (6.5, (1.018, 0.992, 0.965)),
    "木": (3.9, (1.04, 1.0, 0.93)),
    "芯": (0.8, (1, 1, 1)),
}


def shade(name):
    """料的颜色，线性 0–1。"""
    value, hue = CLOTH[name]
    s = value / 10
    light = ((s + 0.055) / 1.055) ** 2.4 if s > 0.04045 else s / 12.92
    hue = np.array(hue, float)
    return np.clip(hue / (hue @ [0.2126, 0.7152, 0.0722]) * light, 0, 1)


def split(g):
    """一个点两边用的料不一样，就拆成两个点，颜色才不会串。"""
    F, mi = g["F"], g["mi"]
    key = F.astype(np.int64) * 64 + mi[:, None]
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    at, mat = uniq // 64, uniq % 64
    col = np.array([shade(str(n)) for n in g["mats"]])[mat]
    return g["V"][at], g["N"][at], col, g["ao"][at], inv.reshape(-1, 3)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    table, blob = {}, []
    points = tris = 0
    parts = {"pos": [], "nor": [], "back": [], "col": [], "idx": []}
    for f in sorted(src.glob("g_*.npz")):
        V, N, C, AO, F = split(np.load(f, allow_pickle=True))
        # 颜色存开过方的（暗处才有层次），第四格放正面遮挡；反面遮挡放 UV 的第一格
        rgba = np.concatenate([np.sqrt(C), AO[:, :1]], 1)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        table[f.stem[2:]] = [points, len(V), tris, len(F)]
        parts["pos"].append(V.astype("f4"))
        parts["nor"].append(N.astype("f4"))
        parts["back"].append(np.c_[AO[:, 1], np.zeros(len(V))].astype("f4"))
        parts["col"].append((np.clip(rgba, 0, 1) * 255 + 0.5).astype("u1"))
        parts["idx"].append(F.astype("i4"))
        points += len(V)
        tris += len(F)
    head = {"gowns": table, "parts": {}}
    at = 0
    for k, v in parts.items():
        b = np.concatenate(v).tobytes()
        head["parts"][k] = [at, len(b)]
        blob.append(b)
        at += len(b)
    out.mkdir(parents=True, exist_ok=True)
    (out / "gowns.json").write_text(json.dumps(head), encoding="utf-8")
    (out / "gowns.bin.gz").write_bytes(gzip.compress(b"".join(blob), 6, mtime=0))
    print(points, "个点", tris, "个面", (out / "gowns.bin.gz").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
