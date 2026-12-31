# -*- coding: utf-8 -*-
"""量游戏里现在的样子：外头几间的三角面（给底子当参考），和路边一米一个点的地有多高（画等高线、铺地形）。  python now.py 出.npz"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "world"))
import chapter1 as C, pack as K, props as Pp, rooms3d as W, terrain as T

tri = [np.asarray(a, float).reshape(-1, 3, 3) for a, _ in C.build().values()]; p, _, place = Pp.build()
tri.append(K.frame(p).reshape(-1, 3, 3)[np.isin(place[::3], [Pp.IDS[i] for i in ("V1", "V5", "V6", "V7", "K1", "K2")])])
(ox, on), u, w = W._o, np.array(W._u), np.array(W._w); x, z = np.meshgrid(np.arange(-60, 212, 1.0), np.arange(4, -61, -1.0))                  # 行 z，列 x
ground = np.asarray(T.ground(ox + x * u[0] - z * w[0], on + x * u[1] - z * w[1])).reshape(x.shape) - W.VIL
q = np.concatenate(tri).astype(np.float32); np.savez_compressed(sys.argv[1], q=q, ground=ground); print(len(q), "面")
