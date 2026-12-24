"""招谱（skills5.py）的灰模短片：给人看大概动作、先点头用的，不是成品画面。

  python score_film.py cuzhu hero 出片.mp4          # 主角打（原速两遍，再 1/3 慢放一遍）
  python score_film.py cuzhu tailor 出片.mp4        # 裁缝打同一招，快慢按 BOSS 的来（起手看得清，出手一样快）

挨打的人会跟着反应（reacts.py）。多段一起跑，最后用 ffmpeg 接起来。
"""
from __future__ import annotations

import argparse
import math
import subprocess

import numba as nb
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import hero_palette as PAL
from reacts import react
from skills5 import MOVES, perform

W, H, SS = 1920, 1080, 2
GROUND = 0.84
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
SAY = dict(cuzhu="低踹膝盖，转身后蹬，旋风腿踢头，落地一刀斜劈", zouzhen="扎腿、扎胸、扎喉咙，抽回来憋住，整个人扑出去一记，横着豁开",
           fuxian="后仰贴地滑过去砍脚腕，绕到背后撩起来，再转一圈斩脖子", pankou="顶一肘，刀搭在腰上绕到背后，蹲下去一条腿扫倒，跪着压一刀",
           tiaodeng="飞膝撞胸口，两脚踩着对方往后翻，翻的时候一刀挑开")
NAME = dict(hero="主角打", tailor="裁缝打（BOSS）")


@nb.njit(cache=True)
def raster(P, D, col, x0, y0, img, zb):
    H_, W_ = zb.shape
    for f in range(P.shape[0]):
        ax, ay, bx, by, cx, cy = P[f, 0, 0] - x0, P[f, 0, 1] - y0, P[f, 1, 0] - x0, P[f, 1, 1] - y0, P[f, 2, 0] - x0, P[f, 2, 1] - y0
        a = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(a) < 1e-9:
            continue
        for j in range(max(0, int(min(ay, by, cy))), min(H_ - 1, int(max(ay, by, cy)) + 1) + 1):
            for i in range(max(0, int(min(ax, bx, cx))), min(W_ - 1, int(max(ax, bx, cx)) + 1) + 1):
                px, py = i + 0.5, j + 0.5
                w0 = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / a
                w1 = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / a
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                d = w0 * D[f, 0] + w1 * D[f, 1] + w2 * D[f, 2]
                if d > zb[j, i]:
                    zb[j, i] = d
                    img[j, i, 0], img[j, i, 1], img[j, i, 2], img[j, i, 3] = col[f, 0], col[f, 1], col[f, 2], 255


SKY = np.array([PAL.SKY_DIR[0], -PAL.SKY_DIR[2], PAL.SKY_DIR[1]], float)
SKY /= np.linalg.norm(SKY)


def face_light(V, F):
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n *= np.where(n[:, 1] > 0, -1.0, 1.0)[:, None]          # 都翻到朝镜头这边
    return n @ SKY


def paint(s, pale=False):
    """回一个函数：给这一格的顶点，出每个面的颜色。主角三档、裁缝四档平色；pale = 灰假人。"""
    F, C = s.mesh()
    if s.who == "hero" and not pale:
        inv = {v: k for k, v in s.r.mid.items()}
        lut = np.zeros((max(inv) + 1, 3, 3))
        for k, n in inv.items():
            lut[k] = np.array(PAL.RAMPS[n]) * 255
        return F, lambda V: lut[C, np.digitize(face_light(V, F), PAL.BANDS)].astype(np.uint8)
    if s.who == "hero":
        lut = np.array([(178, 181, 187), (203, 206, 211), (224, 226, 230)], np.uint8)
        F = F[:len(s.r.T)]
        return F, lambda V: lut[np.digitize(face_light(V, F), PAL.BANDS)]
    lut = (np.array([(0.055, 0.060, 0.075), (0.150, 0.165, 0.205), (0.390, 0.415, 0.465), (0.780, 0.795, 0.815)]) * 255).astype(np.uint8)
    lum = (C / 255.0) @ np.array([0.3, 0.55, 0.15])
    return F, lambda V: lut[np.digitize(np.maximum(lum - 0.22, 0) * (0.62 + 0.62 * np.clip(face_light(V, F) * 0.5 + 0.5, 0, 1)), (0.10, 0.26, 0.52))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move", choices=list(MOVES))
    ap.add_argument("who")
    ap.add_argument("out")
    ap.add_argument("--still", default="", help="只出这几个招谱 tick 的静图")
    a = ap.parse_args()
    s = perform(a.move, a.who)
    v = react(a.move, s)
    n = min(len(s.m.frames), s.m.real(84))
    VS = [s.verts(k) for k in range(n)]
    VV = [v.verts(k) for k in range(n)]
    F, colS = paint(s)
    G, colV = paint(v, pale=a.who == "hero")
    show = [q[(q[:, 2] > -1)] for q in VS]
    lo = min(min(q[:, 0].min() for q in show), min(q[:, 0].min() for q in VV)) - 0.25
    hi = max(max(q[:, 0].max() for q in show), max(q[:, 0].max() for q in VV)) + 0.25
    top = max(q[:, 2].max() for q in show)
    ppm = min(W / (hi - lo), (GROUND * H - 150) / top, 300.0)
    cx = (lo + hi) / 2
    k_ = ppm * SS
    bg = np.empty((H, W, 3), np.uint8)
    bg[:] = np.linspace(166, 146, H).astype(np.uint8)[:, None, None]
    gy = int(GROUND * H)
    bg[gy:] = np.linspace(98, 84, H - gy).astype(np.uint8)[:, None, None]
    im = Image.fromarray(bg)
    d = ImageDraw.Draw(im)
    big, small = ImageFont.truetype(FONT, 58), ImageFont.truetype(FONT, 30)
    d.text((60, 44), MOVES[a.move][2], font=big, fill=(24, 25, 28))
    d.text((210, 66), SAY[a.move], font=small, fill=(44, 46, 52))
    d.text((60, 122), NAME[a.who], font=small, fill=(44, 46, 52))
    base = {}
    for q in ("原速", "1/3 慢放"):
        z = im.copy()
        ImageDraw.Draw(z).text((60, H - 76), q, font=small, fill=(225, 226, 228))
        base[q] = np.asarray(z)
    zb = np.empty((H * SS, W * SS), np.float32)
    buf = np.zeros((H * SS, W * SS, 4), np.uint8)

    def frame(k, bg):
        P = []
        for V, T, col in ((VV[k], G, colV), (VS[k], F, colS)):
            Q = np.stack([(V[:, 0] - cx) * k_ + W * SS / 2, gy * SS - V[:, 2] * k_], 1)
            P.append((Q[T], (-V[:, 1])[T], col(V)))
        allp = np.concatenate([p[0].reshape(-1, 2) for p in P])
        allp = allp[allp[:, 1] < H * SS * 2]
        x0, y0 = (max(0, int(q)) // SS * SS - SS * 2 for q in allp.min(0))
        x1, y1 = (int(q) // SS * SS + SS * 3 for q in allp.max(0))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W * SS, x1), min(H * SS, y1)
        z, b = zb[y0:y1, x0:x1], buf[y0:y1, x0:x1]
        z[:] = -1e9
        b[:] = 0
        for Q, D, C in P:
            raster(Q, D, C, x0, y0, b, z)
        c = b.reshape((y1 - y0) // SS, SS, (x1 - x0) // SS, SS, 4).astype(np.uint16)
        al = c[..., 3:4]
        rgb = ((c[..., :3] * (al > 0)).sum((1, 3)))
        w = al.sum((1, 3)) // 255
        out = bg.copy()
        r = out[y0 // SS:y1 // SS, x0 // SS:x1 // SS]
        r[:] = ((rgb + r.astype(np.uint16) * (SS * SS - w)) // (SS * SS)).astype(np.uint8)
        return out

    if a.still:
        for t in a.still.split(","):
            Image.fromarray(frame(s.m.real(float(t)), base["原速"])).save(a.out.replace(".mp4", f"_{t}.png"))
        return
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "2", a.out], stdin=subprocess.PIPE)
    m = s.m.real(68)
    fast = [frame(k, base["原速"]).tobytes() for k in range(n)]
    for _ in range(2):
        for q in fast:
            ff.stdin.write(q)
        for _ in range(16):
            ff.stdin.write(fast[-1])
    lab = base["1/3 慢放"][H - 80:H - 30, 50:260].copy()
    for k in range(m):
        q = np.frombuffer(fast[k], np.uint8).reshape(H, W, 3).copy()
        q[H - 80:H - 30, 50:260] = lab
        q = q.tobytes()
        for _ in range(3):
            ff.stdin.write(q)
    for _ in range(20):
        ff.stdin.write(q)
    ff.stdin.close()
    ff.wait()
    print(a.out, n, "格", f"{ppm:.0f} 像素/米")


if __name__ == "__main__":
    main()
