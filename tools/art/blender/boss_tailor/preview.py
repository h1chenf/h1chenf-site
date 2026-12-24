"""摆动作时看的灰模逐格图（只给自己看，不交付）。

用法：python preview.py 招名 t=0,20,40 cols=6 w=330 h=330 ppm=95 cz=1.45 o=图.png
      （r=0,120,6 按范围取格；v=0,0;90,0 多个视角；zoom=骨头名 跟着某根骨头放大）
"""

import json, math, sys
import numba as nb, numpy as np
from PIL import Image, ImageDraw, ImageFont


@nb.njit(cache=True)
def raster(X, Y, Zd, col, W, H):
    img = np.zeros((H, W, 3), np.uint8) + np.uint8(70)
    zb = np.full((H, W), -1e9)
    for f in range(X.shape[0]):
        x0, x1, x2 = X[f]
        y0, y1, y2 = Y[f]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9:
            continue
        for j in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
            for i in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                px, py = i + 0.5, j + 0.5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / a
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / a
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                d = w0 * Zd[f, 0] + w1 * Zd[f, 1] + w2 * Zd[f, 2]
                if d > zb[j, i]:
                    zb[j, i] = d
                    img[j, i] = col[f]
    return img


FT = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 15)
_c = {}


def mesh(rig):
    if "F" in _c:
        return _c["F"], _c["C"]
    n = len(rig.P)
    m = len(rig.SV)
    F = np.concatenate([rig.F] + [rig.SF + n + m * k for k in range(6)])
    C = np.clip(rig.FC * 0.9 + 0.26, 0, 1)
    g = np.full((len(rig.SF), 3), 0.80)
    g[:15000] = 0.52
    C = np.concatenate([C] + [g, g * [1.0, 0.97, 0.92]] * 3)
    _c["F"], _c["C"] = F, C
    return F, C


def verts(rig, st, props=()):
    V = [rig.skin(st["h"], st["R"])]
    for sd in "RL":
        b = st["blade"][sd]
        V.append(b["o"] + rig.SV * b["s"] @ b["M"].T if b["show"] else rig.SV * 0 - 50)
    n = 0
    for q in props:  # 飞着的、吊着的剪刃（最多四片）
        V.append(q[0] + rig.SV * (q[2] if len(q) > 2 else 1.0) @ q[1].T)
        n += 1
    V += [rig.SV * 0 - 50] * (4 - n)
    return np.concatenate(V)


def cell(rig, V, yaw, pitch, ppm, w, h, center, ground=True, lit=True):
    F, C = mesh(rig)
    a, p = math.radians(yaw - 90), math.radians(pitch)
    to = np.array([math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), math.sin(p)])
    r = np.array([-math.sin(a), math.cos(a), 0.0])
    u = np.cross(to, r)
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    l = r * -0.35 + u * 0.6 + to * 0.72
    sh = 0.42 + 0.58 * np.clip(np.abs(n @ to) * 0.35 + np.clip(n @ l, 0, 1) * 0.75, 0, 1)
    cc = np.clip(C * sh[:, None] * 255, 0, 255).astype(np.uint8)
    Q = T - center
    im = Image.fromarray(raster(Q @ r * ppm + w / 2, h * 0.5 - Q @ u * ppm, Q @ to, cc, w, h))
    g = ImageDraw.Draw(im)
    if ground and abs(pitch) < 1:
        y = h * 0.5 + center[2] * ppm
        g.line([(0, y), (w, y)], fill=(150, 150, 120))
        for k in np.arange(-8, 14, 0.5):
            x = (np.array([k, 0, 0]) - center) @ r * ppm + w / 2
            g.line([(x, y), (x, y + (9 if k == int(k) else 4))], fill=(230, 190, 110))
    return im


def sheet(mv, ts, out, views=((0, 0),), ppm=120, w=330, h=400, cols=6, cz=1.25, cx=None, real=False, zoom=None):
    rig = mv.r
    ims = []
    for t in ts:
        k = int(t) if real else min(mv.real(t), len(mv.frames) - 1)
        st = mv.frames[k]
        pr = mv.props(t) if mv.props else {}
        V = verts(rig, st, pr.get("blades", []))
        hp = st["h"][rig.i["hips"]]
        for yw, pt in views:
            c = np.array([hp[0] + (cx or 0), hp[1], cz]) if zoom is None else st["h"][rig.i[zoom]]
            im = cell(rig, V, yw, pt, ppm, w, h, c)
            g = ImageDraw.Draw(im)
            if abs(pt) < 1 and abs(yw) < 1:
                for L in pr.get("threads", []):
                    g.line(
                        [((p[0] - c[0]) * ppm + w / 2, h * 0.5 - (p[2] - c[2]) * ppm) for p in L],
                        fill=(235, 235, 240),
                        width=1,
                    )
                for L in pr.get("chalk", []):
                    g.line(
                        [((p[0] - c[0]) * ppm + w / 2, h * 0.5 - (p[2] - c[2]) * ppm) for p in L],
                        fill=(255, 240, 190),
                        width=2,
                    )
            hit = any(abs(t - q) < 0.01 for q in mv.hits)
            g.text(
                (5, 3),
                f"{t:g} #{k}" + (" 砍中" if hit else ""),
                font=FT,
                fill=(255, 210, 90) if not hit else (255, 110, 90),
            )
            ims.append(im)
    n = math.ceil(len(ims) / cols)
    s = Image.new("RGB", (cols * w, n * h), (20, 20, 22))
    for q, im in enumerate(ims):
        s.paste(im, (q % cols * w, q // cols * h))
    s.save(out)
    print(out, s.size)


def main():
    from engine import Body, Rig
    from move_list import MOVES

    a = dict(q.split("=") for q in sys.argv[2:])
    nm = sys.argv[1]
    m = MOVES[nm](Body(Rig()))
    m.build()
    print(json.dumps(m.check(), ensure_ascii=False))
    ts = (
        [float(v) for v in a["t"].split(",")]
        if "t" in a
        else list(np.arange(*[float(v) for v in a.get("r", "0,999,6").split(",")]))
    )
    ts = [t for t in ts if t < m.n]
    vw = [tuple(float(q) for q in v.split(",")) for v in a.get("v", "0,0").split(";")]
    sheet(
        m,
        ts,
        a.get("o", nm + ".png"),
        views=vw,
        ppm=float(a.get("ppm", 95)),
        w=int(a.get("w", 330)),
        h=int(a.get("h", 330)),
        cols=int(a.get("cols", 6)),
        cz=float(a.get("cz", 1.45)),
        zoom=a.get("zoom"),
        cx=float(a.get("cx", 0)),
    )


if __name__ == "__main__":
    main()
