"""量一块石头左右两边的外形，抽稀成一串点，贴进 taper/ui/sweep.gd 的 ROCKS：换房间时横着扫过去的那块黑石头。

用法：python3 tools/taper/film/outline.py <模型.glb> <左右转几度> <从多高起，米> <到多高，米> [抽稀到差多少，一屏高算 1，默认 0.014]
量的是这一段高度里最靠外的边，拉到一屏那么高：[离最外头那一点多远, 离屏幕顶多远]。头一串是左边，后一串是右边。
那段高度要整段都有石头；挑的时候看两样：边要斜、要有棱有角，不能是一条竖线；别挑像人脸侧面的。要 numpy。
"""
import json, struct, sys
import numpy as np

KIND = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1", 5122: "<i2", 5120: "i1"}


def triangles(path):
    """整个模型的三角面，几个三角 × 3 个点 × xyz，米。"""
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    j, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def read(i):
        a = j["accessors"][i]
        v, t, k = j["bufferViews"][a["bufferView"]], np.dtype(KIND[a["componentType"]]), {"SCALAR": 1, "VEC3": 3}[a["type"]]
        at, wide = v.get("byteOffset", 0) + a.get("byteOffset", 0), t.itemsize * k
        step = v.get("byteStride", 0) or wide
        rows = np.frombuffer(blob, "u1", step * (a["count"] - 1) + wide, at)
        rows = np.lib.stride_tricks.as_strided(rows, (a["count"], wide), (step, 1)).copy()
        x = rows.view(t).reshape(-1, k).astype(float)
        return x / np.iinfo(t).max if a.get("normalized") else x

    out = []

    def walk(i, m):
        node = j["nodes"][i]
        here = np.eye(4)
        if "matrix" in node:
            here = np.array(node["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = node.get("rotation", (0, 0, 0, 1))
            here[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            here[:3, :3] *= np.array(node.get("scale", (1, 1, 1)))
            here[:3, 3] = node.get("translation", (0, 0, 0))
        m = m @ here
        for p in j["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            v = read(p["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]
            ix = read(p["indices"]).astype(int).ravel() if "indices" in p else np.arange(len(v))
            out.append(v[ix.reshape(-1, 3)])
        for c in node.get("children", []):
            walk(c, m)

    for r in j["scenes"][j.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return np.concatenate(out)


def side(tri, turn, right, low, high, n=400):
    """从上到下 n 道横线，每道最靠外的一点离最外头多远。"""
    a = np.deg2rad(turn)
    x, y = tri[..., 0] * np.cos(a) + tri[..., 2] * np.sin(a), tri[..., 1] - tri[..., 1].min()
    x = -x if right else x
    rows, out = np.linspace(high, low, n), np.full(n, np.inf)
    for p, q in ((0, 1), (1, 2), (2, 0)):
        yp, yq, xp, xq = y[:, p], y[:, q], x[:, p], x[:, q]
        for i, h in enumerate(rows):
            on = (np.minimum(yp, yq) <= h) & (np.maximum(yp, yq) > h)
            if on.any():
                out[i] = min(out[i], (xp[on] + (h - yp[on]) / (yq[on] - yp[on]) * (xq[on] - xp[on])).min())
    if not np.isfinite(out).all():
        sys.exit("这一段高度里有的地方没有石头，换一段。整块高 %.2f 米" % y.max())
    return np.stack([(out - out.min()) / (high - low), (high - rows) / (high - low)], 1)


def thin(p, slack):
    d = p[-1] - p[0]
    off = np.abs(d[0] * (p - p[0])[:, 1] - d[1] * (p - p[0])[:, 0]) / max(np.hypot(*d), 1e-9)
    i = int(off.argmax())
    if off[i] <= slack or not 0 < i < len(p) - 1:
        return p[[0, -1]]
    return np.vstack([thin(p[:i + 1], slack)[:-1], thin(p[i:], slack)])


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    t, slack = triangles(sys.argv[1]), float(sys.argv[5]) if len(sys.argv) > 5 else 0.014
    for right in (False, True):
        p = thin(side(t, float(sys.argv[2]), right, float(sys.argv[3]), float(sys.argv[4])), slack)
        print("[%s]," % ", ".join("Vector2(%.2f, %.2f)" % (a, b) for a, b in p))
