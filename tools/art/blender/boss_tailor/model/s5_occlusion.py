"""第 5 步：静止姿势下每个点被挡住多少（裙子里层、头发底下要暗）。"""

import numpy as np
import bpy  # noqa: F401  先装 bpy 才有 mathutils
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

d = np.load(DATA / "tailor_rig.npz")
P, F = d["P"], d["F"]
n = np.zeros_like(P)
fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
for k in range(3):
    np.add.at(n, F[:, k], fn)
n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
b = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(q) for q in f) for f in F])
rng = np.random.default_rng(1)
D = rng.normal(size=(20, 3))
D /= np.linalg.norm(D, axis=1, keepdims=True)
ao = np.zeros(len(P))
rc = b.ray_cast
for v in range(len(P)):
    p = P[v] + n[v] * 0.004
    h = 0.0
    w = 0.0
    s = D @ n[v]
    for k in range(20):
        q = D[k] if s[k] > 0 else -D[k]
        c = abs(s[k])
        if c < 0.12:
            continue
        w += c
        r = rc(Vector(p), Vector(q), 0.55)
        if r[0] is not None:
            h += c * (1 - r[3] / 0.55) ** 0.6
    ao[v] = 1 - h / max(w, 1e-6)
np.save(DATA / "ao.npy", ao.astype(np.float32))
print("遮挡", ao.min(), np.percentile(ao, [5, 25, 50, 75, 95]))
