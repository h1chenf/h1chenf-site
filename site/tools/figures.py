"""把游戏里的主角模型渲成剪影条，给网页用：站着、跑、收刀那一下，和塔壁上往上爬的影子。

用法：python3 site/tools/figures.py            （要装 numpy pillow，改了模型或动作才用跑）
读   taper/hero/data/{hero.glb, poses.bin.gz, moves.json, loco.json}
写   site/static/images/hero-*.webp、folk.webp
"""
import gzip
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "taper/hero/data"
OUT = ROOT / "site/static/images"
SS = 4                                             # 先画大四倍再缩，边才顺


def load_glb(path):
    raw = path.read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    j, blob = json.loads(raw[20:20 + n]), raw[20 + n + 8:]
    kind = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
    wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        d = np.dtype(kind[a["componentType"]])
        w = wide[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = v.get("byteStride", 0) or d.itemsize * w
        out = np.ndarray((a["count"], w), d, blob, o, (step, d.itemsize)).astype(np.float64 if d.kind == "f" else np.int64)
        return out / 255 if a.get("normalized") and d == np.uint8 else out / 65535 if a.get("normalized") and d == np.dtype("<u2") else out

    return j, acc


def quat(q):
    x, y, z, w = (np.asarray(q, float) / np.linalg.norm(q))
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Hero:
    def __init__(self):
        j, acc = load_glb(DATA / "hero.glb")
        self.info = json.loads((DATA / "moves.json").read_text(encoding="utf-8"))
        self.poses = np.frombuffer(gzip.decompress((DATA / "poses.bin.gz").read_bytes()), "<f4").reshape(-1, self.info["floats"])
        skin = j["skins"][0]
        self.names = [j["nodes"][i]["name"] for i in skin["joints"]]
        self.inv = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.parts = {}
        for m in j["meshes"]:
            V, J, W, F, D, base = [], [], [], [], [[], []], 0
            for p in m["primitives"]:
                a = p["attributes"]
                v = acc(a["POSITION"])
                V.append(v); J.append(acc(a["JOINTS_0"])); W.append(acc(a["WEIGHTS_0"]))
                for k in range(2):
                    D[k].append(acc(p["targets"][k]["POSITION"]) if p.get("targets") else np.zeros_like(v))
                F.append(acc(p["indices"]).reshape(-1, 3) + base)
                base += len(v)
            self.parts[m["name"]] = [np.concatenate(x) for x in (V, J, W, F)] + [np.concatenate(D[0]), np.concatenate(D[1])]

    def world(self, frame):
        """这一格每根骨头在世界里的 4×4"""
        row = self.poses[frame]
        out = {}
        for i, (name, parent) in enumerate(zip(self.info["bones"], self.info["parents"])):
            m = np.eye(4)
            m[:3, :3] = quat(row[i * 7 + 3:i * 7 + 7])
            m[:3, 3] = row[i * 7:i * 7 + 3]
            out[name] = m if parent < 0 else out[self.info["bones"][parent]] @ m
        return out, row[-2:]

    def mesh(self, bones, morph=(0, 0), parts=("m_body", "m_hands", "m_sword")):
        M = np.stack([bones[n] for n in self.names]) @ self.inv
        for p in parts:
            V, J, W, F, d0, d1 = self.parts[p]
            v = V + d0 * morph[0] + d1 * morph[1]
            h = np.concatenate([v, np.ones((len(v), 1))], 1)
            yield np.einsum("nk,nkij,nj->ni", W, M[J], h)[:, :3], F


def draw(tris, w, h, scale, ox, oy):
    """tris：[(顶点, 面)…]，正交投到 xy 平面；(ox, oy) 是原点落在哪个像素"""
    im = Image.new("L", (w * SS, h * SS))
    g = ImageDraw.Draw(im)
    for v, f in tris:
        p = np.stack([(ox + v[:, 0] * scale) * SS, (oy - v[:, 1] * scale) * SS], 1)
        for a, b, c in f:
            g.polygon([tuple(p[a]), tuple(p[b]), tuple(p[c])], fill=255)
    return im.resize((w, h), Image.BOX)


def turn(a, b):
    """把方向 a 转到方向 b 的最短旋转"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c + 1e-9)


def spin(deg, axis=2):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    m = np.eye(3)
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


def ease(t):
    return t * t * (3 - 2 * t)


def climbing(hero, t, hem=1.0, broad=1.0, slim=0.74):
    """贴着墙往上爬的一格，t 从 0 到 1 一轮。右手和左脚一起，左手和右脚一起。"""
    front = np.eye(4)
    front[:3, :3] = spin(-90, 1)                   # 模型本来朝右站，先转成脸朝墙
    bind = {n: front @ np.linalg.inv(m) for n, m in zip(hero.names, hero.inv)}
    at = {n: m[:3, 3] for n, m in bind.items()}
    out = {}

    def put(names, rot, frm, to):                  # 绕 frm 转，再把 frm 挪到 to
        for n in names:
            m = np.eye(4)
            m[:3, :3] = rot @ bind[n][:3, :3]
            m[:3, 3] = to + rot @ (at[n] - frm)
            out[n] = m

    wave = math.sin(t * 2 * math.pi)
    hips = at["hips"] + np.array([0.035 * wave, 0.0, 0.0])
    low, high = spin(5 * wave), spin(-6 * wave) @ spin(9, 0)
    put(["root", "hips"], low, at["hips"], hips)
    put(["spine"], spin(1.5 * wave), at["spine"], out["hips"][:3, 3] + low @ (at["spine"] - at["hips"]))
    put(["chest"], high, at["chest"], out["spine"][:3, 3] + spin(1.5 * wave) @ (at["chest"] - at["spine"]))
    chest = out["chest"][:3, 3]
    neck = chest + high @ (at["neck"] - at["chest"])
    look = spin(-3 * wave) @ spin(-24, 0)          # 仰着头
    put(["neck", "head"], look, at["neck"], neck)

    def limb(joints, start, goal, pole, tail):
        a, b, c = (at[n] for n in joints)
        l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
        d = goal - start
        far = min(np.linalg.norm(d), (l1 + l2) * 0.992)
        d = d / np.linalg.norm(d)
        x = (l1 * l1 - l2 * l2 + far * far) / (2 * far)
        side = pole - d * (pole @ d)
        mid = start + d * x + side / np.linalg.norm(side) * math.sqrt(max(0, l1 * l1 - x * x))
        end = start + d * far
        r1, r2 = turn(b - a, mid - start), turn(c - b, end - mid)
        put([joints[0]], r1, a, start)
        put([joints[1]], r2, b, mid)
        put([joints[2]] + tail, r2, c, end)
        return r1

    for s, tag, off in ((-1, "R", 0.0), (1, "L", 0.5)):
        for arm in (True, False):
            u = (t + off + (0 if arm else 0.5)) % 1
            hold = 0.62
            k = 1 - u / hold if u < hold else ease((u - hold) / (1 - hold))      # 1 够到最高，0 落到最低
            free = 0 if u < hold else math.sin((u - hold) / (1 - hold) * math.pi)
            if arm:
                r = high @ spin(s * (4 + 20 * k))
                put(["shoulder_" + tag], r, at["shoulder_" + tag], chest + high @ (at["shoulder_" + tag] - at["chest"]))
                start = out["shoulder_" + tag][:3, 3] + r @ (at["uarm_" + tag] - at["shoulder_" + tag])
                goal = start + np.array([s * (0.07 + 0.13 * (1 - k) + 0.12 * free), -0.26 + 0.78 * k, 0.16 - 0.1 * free])
                limb(["uarm_" + tag, "farm_" + tag, "hand_" + tag], start, goal, np.array([s * 1.0, -0.55, -0.35]), ["sword"] if tag == "R" else [])
            else:
                start = out["hips"][:3, 3] + low @ (at["thigh_" + tag] - at["hips"])
                goal = start + np.array([s * (0.06 + 0.20 * k + 0.05 * free), -0.76 + 0.46 * k, 0.10 - 0.08 * free])
                r = limb(["thigh_" + tag, "shin_" + tag, "foot_" + tag], start, goal, np.array([s * 1.0, 0.25, 0.75]), ["toe_" + tag])
                part = turn(np.array([0, -1.0, 0]), 0.62 * np.array([0, -1.0, 0]) + 0.38 * (r @ np.array([0, -1.0, 0])))
                put([f"skirt_{tag}1", f"skirt_{tag}2"], part, at[f"skirt_{tag}1"], out["hips"][:3, 3] + low @ (at[f"skirt_{tag}1"] - at["hips"]))
    for n in "FB":
        put([f"skirt_{n}1", f"skirt_{n}2"], spin(3 * wave), at[f"skirt_{n}1"], out["hips"][:3, 3] + low @ (at[f"skirt_{n}1"] - at["hips"]))
    for n in "FBRL":                               # 衣摆放长一点，各人不一样
        top, m = out[f"skirt_{n}1"][:3, 3], out[f"skirt_{n}2"]
        m[:3, 3] = top + (m[:3, 3] - top) * hem
        m[:3, :3] = m[:3, :3] @ np.diag([1, hem, 1])
        for k in (f"skirt_{n}1", f"skirt_{n}2"):      # 往里收一收，别像舞裙
            out[k][:3] = np.diag([slim, 1, 1]) @ out[k][:3]
    for m in out.values():
        m[:3] = np.diag([broad, 1, 1]) @ m[:3]
    return out


def grid(cells, cols, path, grey=False, quality=70):
    """排成几行几列存一张。grey：白影子黑底（给 WebGL 当贴图）；不然是黑影子透明底（给网页直接放）"""
    w, h = cells[0].size
    a = Image.new("L", (w * cols, h * math.ceil(len(cells) / cols)))
    for i, c in enumerate(cells):
        a.paste(c, (w * (i % cols), h * (i // cols)))
    im = a.convert("RGB") if grey else Image.merge("LA", (Image.new("L", a.size, 0), a)).convert("RGBA")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=quality, alpha_quality=quality, method=6)
    print(f"{path.name}  {len(cells)} 格，每格 {w}×{h}，共 {im.size[0]}×{im.size[1]}，{path.stat().st_size / 1024:.0f} KB")


def main():
    hero = Hero()
    loco = hero.info["clips"]["loco"]["start"]

    def shot(frame, *box):
        b, m = hero.world(frame)
        return draw(list(hero.mesh(b, m)), *box)

    # 首页崖边站着的他：160 格的站姿里每 5 格取一张，1 米 = 128 像素
    grid([shot(loco + 89 + i * 5, 160, 232, 128, 34, 228) for i in range(32)], 8, OUT / "hero-idle.webp", grey=True)
    # 实机画面那一排底下跟着跑的他：36 格一圈，每 2 格取一张
    grid([shot(loco + 53 + i * 2, 224, 200, 108, 150, 194) for i in range(18)], 18, OUT / "hero-run.webp")
    grid([shot(loco + 89 + i * 10, 224, 200, 108, 150, 194) for i in range(16)], 16, OUT / "hero-stand.webp")
    # 塔壁上往上爬的影子：三个人（一个是读网页的你），一轮 12 格；影子拉长一些
    cells = []
    for hem, broad in ((0.8, 0.92), (1.3, 0.8), (0.95, 1.0)):
        for i in range(12):
            tris = [(v * np.array([1, 1.24, 1]), f) for v, f in hero.mesh(climbing(hero, i / 12, hem, broad), parts=("m_body", "m_hands"))]
            cells.append(draw(tris, 128, 224, 79, 64, 202))
    grid(cells, 12, OUT / "folk.webp", grey=True)


if __name__ == "__main__":
    main()
