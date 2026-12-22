"""关键姿势图：把 moves.py、moves2.py 里的某几格摆进雨檐场地，一招一行，拼成一页一页给用户把关。要画哪些格写在 rows.py。

用法：sheet.py 格 行名[,行名…]           画这几行要用的格，存到 OUT/格/（行名是 ROWS 的键，行名:2 只画第 2 格，从 0 数）
      sheet.py 页 一阶段|二阶段 [1,2…]   把画好的格拼成页，存到 OUT/
要的图和字体不在仓库里（仓库是公开的），用环境变量指过来：BOSS2_ARENA 场地图，BOSS2_HERO 主角各动作的图集目录（带 hero.json），
BOSS2_FONT 字体（霞鹜文楷，开源），BOSS2_SHEET 输出目录。"""
from __future__ import annotations
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
import moves, moves2, view
from engine import Body, Rig, ry, rz
from ink import ink
from rows import PAGES, ROWS

ARENA = os.environ.get("BOSS2_ARENA", "/mnt/user-data/uploads/output--烛城/boss_arenas/boss2_pure_env/boss2_env_A_cantilever_pendulum_bridge_00001_.png")
HERO = os.environ.get("BOSS2_HERO", "/home/user/work/game_snap/oil/art/hero/")
OUT = os.environ.get("BOSS2_SHEET", "/home/user/work/b2/sheet/")
FONT = os.environ.get("BOSS2_FONT", "/home/user/work/b2/font/wenkai.ttf")
K, GY, X0 = 1536 / 26.8, 660.0, 768.0 - 0.733 * 1536 / 26.8  # 场地图：每米多少像素、台面在哪一行、两个滑轮正中间在哪一列

DIM = float(os.environ.get("BOSS2_DIM", "0.27"))  # 背景浅处压暗几成


class Scene:
    """一格画面：cx 画面中心在场地哪（米），zb 画面最底下离台面多高。"""

    def __init__(s, cx, W, H, ppm, zb):
        s.cx, s.W, s.H, s.ppm, s.zb = cx, W, H, ppm, zb
        w, h = W / ppm * K, H / ppm * K
        x, y1, pad = X0 + cx * K - w / 2, GY - zb * K, 400
        # 枪是骨白的，雾也是浅的，眯眼看枪会糊进去：浅处压到中灰，黑的主角和白的枪才都跳得出来；石台本来就暗，不动
        a = np.asarray(Image.open(ARENA).convert("RGB")).astype(np.float32)
        u = np.clip((a.max(-1, keepdims=True) / 255 - 0.42) / 0.36, 0, 1)
        a = a * (1 - DIM * u * u * (3 - 2 * u))
        a = Image.fromarray(np.pad(a.astype(np.uint8), ((pad, pad), (pad, pad), (0, 0)), mode="reflect"))
        s.im = a.resize((W, H), Image.LANCZOS, box=(x + pad, y1 - h + pad, x + w + pad, y1 + pad)).filter(ImageFilter.GaussianBlur(0.7)).convert("RGBA")
        s.top, s.under, s.over = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(3))

    def px(s, x, z):
        return s.W / 2 + (x - s.cx) * s.ppm, s.H - (z - s.zb) * s.ppm

    def boss(s, r, st, extra=(), flip=False, melt=0.0):
        at = dict(w=s.W, h=s.H, cx=-s.cx if flip else s.cx, cz=s.zb + s.H / 2 / s.ppm, ppm=s.ppm)
        if melt:  # 身子化成墨，枪和绳子还是实的
            im = Image.fromarray(ink(r, st, extra=extra, body=False, **at))
            if melt < 1:
                im.alpha_composite(Image.fromarray(washed(ink(r, {**st, "rope": [], "lance": {**st["lance"], "show": 0}}, **at), melt, s.ppm)))
        else:
            im = Image.fromarray(ink(r, st, extra=extra, **at))
        s.top.alpha_composite(im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im)

    def hero(s, anim, k, x, z=0.0, left=False):
        """主角那一帧的近黑剪影，跟 BOSS 同一个比例。"""
        m = json.load(open(HERO + "hero.json"))["anims"][anim]
        w, h, (ox, oy) = m["frame_w"], m["frame_h"], m["origin"]
        A = np.asarray(Image.open(HERO + anim + ".png").convert("RGBA")).astype(float)
        f = A[k // m["cols"] * h : (k // m["cols"] + 1) * h, k % m["cols"] * w : (k % m["cols"] + 1) * w]
        q = f[..., :3] / 127.5 - 1
        up = np.clip(q @ np.array([-0.35, 0.75, 0.55]), 0, 1)
        v = 9 + 16 * up ** 2
        im = Image.fromarray(np.stack([v * 0.95, v * 0.98, v * 1.06, f[..., 3]], -1).clip(0, 255).astype(np.uint8))
        if left:
            im, ox = im.transpose(Image.FLIP_LEFT_RIGHT), w - ox
        c = s.ppm / 205.714
        im = im.resize((round(w * c), round(h * c)), Image.LANCZOS)
        X, Y = s.px(x, z)
        L = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        L.paste(im, (round(X - ox * c), round(Y - oy * c)))
        s.top.alpha_composite(L)

    def path(s, P, col=(22, 24, 30), a=175, w=3, dash=(13, 10), head=True):
        """招怎么走：一条虚线，末端一个小箭头。P 是世界坐标的点。"""
        k, L, P = 3, Image.new("RGBA", (s.W * 3, s.H * 3), (0, 0, 0, 0)), np.asarray(P, float)
        if len(P) > 3:  # 一格一个点太疏，先顺成曲线
            t = np.arange(len(P))
            P = CubicSpline(t, P)(np.linspace(0, t[-1], len(P) * 8))
        d, q = ImageDraw.Draw(L), np.array([s.px(x, z) for x, z in P]) * 3
        g = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        f = lambda t: np.array([np.interp(t, g, q[:, 0]), np.interp(t, g, q[:, 1])])
        n = int(g[-1] / k / sum(dash)) + 1
        per = g[-1] / max(n - dash[1] / sum(dash), 1)
        for i in range(n):
            u = np.linspace(i * per, min(i * per + per * dash[0] / sum(dash), g[-1]), 8)
            d.line([tuple(f(t)) for t in u], fill=(*col, a), width=w * k, joint="curve")
        if head:
            e = f(g[-1])
            t = e - f(g[-1] - 9 * k)
            t /= np.linalg.norm(t) + 1e-9
            m = np.array([-t[1], t[0]])
            d.polygon([tuple(e + t * 15 * k), tuple(e + m * 8 * k), tuple(e - m * 8 * k)], fill=(*col, a))
        s.under.alpha_composite(L.resize((s.W, s.H), Image.LANCZOS))

    def spark(s, x, z, r=0.17):
        """金芒：很小一点，能架的招才有。"""
        X, Y = s.px(x, z)
        yy, xx = np.mgrid[: s.H, : s.W]
        dx, dy, R = xx - X, yy - Y, r * s.ppm
        ray = sum(np.exp(-np.abs(dx * np.cos(a) + dy * np.sin(a)) / (R * 0.05)) * np.exp(-(dx ** 2 + dy ** 2) / (R * l) ** 2) for a, l in ((0.5, 1.1), (1.9, 0.8), (2.6, 0.6)))
        I = np.clip(np.exp(-(dx ** 2 + dy ** 2) / (R * 0.22) ** 2) + ray * 0.8, 0, 1)
        A = np.zeros((s.H, s.W, 4), np.uint8)
        A[..., :3] = np.stack([np.full_like(I, 255), 206 + 34 * I, 112 + 100 * I], -1).clip(0, 255)
        A[..., 3] = (np.clip(I + np.exp(-(dx ** 2 + dy ** 2) / (R * 0.8) ** 2) * 0.35, 0, 1) * 255).astype(np.uint8)
        s.over.alpha_composite(Image.fromarray(A))

    def done(s, seed=3):
        """叠起来：湿台面上的倒影、脚下的影子、虚线、人、金芒、雨丝。"""
        y, a = round(s.px(0, 0)[1]), np.asarray(s.top).astype(float)
        n = min(s.H - y, round(0.62 * s.ppm))
        if n > 4:
            src = a[max(0, y - 2 * n) : y][::-1][::2][:n]
            R = np.zeros_like(a)
            R[y : y + len(src)] = src
            R[y : y + len(src), :, 3] *= np.linspace(0.42, 0, len(src))[:, None]
            s.im.alpha_composite(Image.fromarray(R.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)))
        foot = a[np.clip(y - round(0.5 * s.ppm), 0, s.H - 1) : max(y, 1), :, 3]
        low = nd.gaussian_filter1d(foot.max(0) / 255 if y < s.H else np.zeros(s.W), s.ppm * 0.12)  # 台面不在画面里就没有影子
        sh = low[None] * np.exp(-(((np.arange(s.H)[:, None] - y - 3) / (0.05 * s.ppm)) ** 2)) * 150
        S = np.zeros((s.H, s.W, 4), np.uint8)
        S[..., 3] = sh.clip(0, 255)
        for L in (Image.fromarray(S), s.under, s.top, s.over):
            s.im.alpha_composite(L)
        g, L = np.random.default_rng(seed), Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        for _ in range(int(s.W * s.H / 6500)):
            x, y0, l = g.uniform(0, s.W), g.uniform(-60, s.H), g.uniform(40, 120)
            d.line((x, y0, x - l * 0.05, y0 + l), fill=(214, 220, 228, int(g.uniform(10, 30))), width=1)
        s.im.alpha_composite(L)
        return s.im.convert("RGB")


def thorn(x, scale=0.95, turn=0, y=0.25):
    """地上的一簇蜡刺。底下那摊蜡从侧面看像个托盘，埋到台面底下去。"""
    V, F, U, n = view.prop("蜡刺", (x, y, -0.07 * scale), R=rz(turn), scale=scale)
    return V, F[V[F, 2].max(1) > 0], U, n


def feather(x, z, deg=-90.0, turn=0.0, scale=1.0, y=0.0):
    """一根飞羽：尖在 (x, z)，尖朝 deg 度（0 = 朝右，-90 = 朝下）；turn 绕自己的长轴转，露出多宽的羽面。"""
    return view.prop("飞羽", (x, y, z), R=ry(90 - deg) @ rz(turn), scale=scale)


def washed(im, k, ppm, seed=5):
    """雨把它淋成墨：身子被雨冲成一缕一缕竖的，每一缕往下淌，长短不一，边上晕开一点烟。k = 0..1 化了几成。"""
    g, (h, w) = np.random.default_rng(seed), im.shape[:2]

    def field(sy, sx):  # 一片糊开的噪声，按名次拉匀到 0..1
        q = nd.gaussian_filter(g.standard_normal((h, w)), (sy * ppm, sx * ppm), mode="wrap")
        return np.clip(0.5 + q / (q.std() * 3.4), 0, 1)

    a, col = im[..., 3].astype(float) / 255, im[..., :3].astype(float)
    body = a * np.clip((field(0.28, 0.022) * 0.6 + field(0.16, 0.12) * 0.4 - 0.22 - 0.34 * k) / 0.05, 0, 1)
    c = nd.gaussian_filter1d(g.random(w), 0.012 * ppm)
    c = np.clip(0.5 + (c - c.mean()) / (c.std() * 3.2), 0, 1)
    drip, run = body.copy(), np.maximum(ppm * k * (0.10 + 2.1 * c ** 3), 2.0)  # 每一列淌多长
    for y in range(1, h):
        drip[y] = np.maximum(body[y], drip[y - 1] - 1 / run)
    drip = np.clip(drip * 2.2, 0, 1) * 0.94
    yy, xx = np.mgrid[:h, :w].astype(float)
    sway = field(0.10, 0.14) - 0.5
    smoke = sum(nd.map_coordinates(nd.gaussian_filter(drip, 0.05 * ppm * u), [yy + 0.10 * ppm * u, xx + (0.35 + sway * 1.6) * ppm * 0.5 * u], order=1) for u in (0.6, 1.0, 1.5)) / 3
    m = body[..., None] * (1 - 0.45 * k)
    return np.dstack([col * m + np.array([13.0, 14.0, 17.0]) * (1 - m), np.maximum(drip, smoke * 0.5 * k) * 255]).clip(0, 255).astype(np.uint8)


def panels(names):
    r = Rig()
    b, cache = Body(r), {}
    os.makedirs(OUT + "格", exist_ok=True)
    for nm in names:
        t0, (nm, _, only) = time.time(), nm.partition(":")
        q = ROWS[nm]
        for i, p in enumerate(q["frames"]):
            if only and i != int(only):
                continue
            if p["move"] not in cache:
                m = {**moves.MOVES, **moves2.MOVES}[p["move"]](b)
                cache[p["move"]] = m, m.build()
            m, fr = cache[p["move"]]
            at = lambda t: fr[min(m.real(t), len(fr) - 1)]
            W, H, ppm, zb = p.get("size", q["size"])
            st, f, s = at(p["t"]), -1 if p.get("flip") else 1, Scene(p["cx"], W, H, ppm, zb)
            if "path" in p:
                w, t1, t2 = p["path"].split(":")
                s.path([((at(t)["tip"] if w == "tip" else at(t)["h"][r.i[w]]) * (f, 1, 1))[[0, 2]] for t in range(int(t1), int(t2) + 1)])
            props = [thorn(x * f, k, a) for x, k, a in p.get("thorns", [])] + [feather(x * f, z, a if f > 0 else 180 - a, *more) for x, z, a, *more in p.get("feathers", [])]
            for sd, a in p.get("held", []):  # 捏在手里的飞羽：羽根在拳心，尖朝 a 度
                o, u = st["fist"][sd], np.radians(a)
                props.append(feather(o[0] + 0.93 * np.cos(u), o[2] + 0.93 * np.sin(u), a, y=o[1] - 0.03))
            for line in p.get("lines", []):
                s.path(line)
            s.boss(r, st, extra=props, flip=f < 0, melt=p.get("melt", 0.0))
            if "hero" in p:
                s.hero(*p["hero"])
            if "spark" in p:
                v = st["lance"]["o"] + st["lance"]["M"][:, 1] * p["spark"]
                s.spark(v[0] * f, v[2])
            im = s.done(seed=i + 3)
            for x, z, w, a in p.get("label", []):
                ImageDraw.Draw(im).text(s.px(x, z), w, (24, 27, 33), font=font(32), anchor=a)
            im.save(f"{OUT}格/{nm}_{i}.png")
            p["sec"] = p.get("sec", m.real(p["t"]) / 60)
        print(nm, round(time.time() - t0, 1), "秒", flush=True)


def font(px):
    return ImageFont.truetype(FONT, px)


def lines(d, w, f, width):
    """一句说明放不下就在标点后面折成两行。"""
    if d.textlength(w, f) <= width:
        return [w]
    cut = [i + 1 for i, c in enumerate(w[:-1]) if c in "，。；："]
    k = min(cut or [len(w) // 2], key=lambda i: abs(i - len(w) / 2))
    return [w[:k], w[k:]]


def page(part, n, title, note):
    """第 n 页：标题，然后一行一招；一行里可以并排放两招。"""
    X, W, GAP, BG = 56, 2528, 16, (16, 17, 20)
    WHITE, GREY, DIM, GOLD = (236, 234, 228), (176, 178, 182), (120, 123, 128), (240, 202, 118)
    im = Image.new("RGB", (W + 2 * X, 6000), BG)
    d = ImageDraw.Draw(im)
    d.text((X, 92), title, WHITE, font=font(64), anchor="ls")
    x = X + d.textlength(title, font(64)) + 32
    d.text((x, 92), f"{part}关键姿势　{n} / {len(PAGES[part])}", GREY, font=font(36), anchor="ls")
    d.text((X + W, 92), note, DIM, font=font(30), anchor="rs")
    y = 118
    for row in PAGES[part][n - 1]:
        row = row if isinstance(row, tuple) else (row,)
        x0, y0, low = X, y, y
        for nm in row:
            q, y = ROWS[nm], y0 + 74
            d.text((x0, y), nm, WHITE, font=font(52), anchor="ls")
            x = x0 + d.textlength(nm, font(52)) + 26
            if q["tag"]:
                d.text((x, y), q["tag"], GOLD if "能架" in q["tag"] or nm.startswith("架住") else GREY, font=font(36), anchor="ls")
                x += d.textlength(q["tag"], font(36)) + 26
            d.text((x, y), q["say"], GREY, font=font(31), anchor="ls")
            y, x, tall = y + 24, x0, 0
            for i, p in enumerate(q["frames"]):
                g = Image.open(f"{OUT}格/{nm}_{i}.png")
                if x + g.width > X + W + 2:
                    x, y = x0, y + tall
                    tall = 0
                im.paste(g, (x, y))
                yy = y + g.height + 44
                if p["cap"]:
                    for w in lines(d, f"{p['act']}：{p['cap']}", font(33), g.width - 8):
                        d.text((x + g.width / 2, yy), w, WHITE, font=font(33), anchor="ms")
                        yy += 40
                    sec = p.get("sec", p["t"] / 60)
                    d.text((x + g.width / 2, yy), f"{'约' if 'sec' in p else '第'} {sec:.{1 if 'sec' in p else 2}f} 秒", DIM, font=font(26), anchor="ms")
                    yy += 22
                tall = max(tall, yy - y)
                x += g.width + GAP
            low = max(low, y + tall)
            x0 = x
        y = low + 8
    im = im.crop((0, 0, im.width, y + 26))
    f = f"{OUT}垂蜡檐羽_{part}_{n}.jpg"
    im.save(f, quality=92, subsampling=0)
    print(f, im.size)


if __name__ == "__main__":
    if sys.argv[1] == "格":
        panels(sys.argv[2].split(","))
    else:
        part = sys.argv[2]
        for n in [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(1, len(PAGES[part]) + 1):
            page(part, n, "垂蜡檐羽", "黑色小人是主角，同一个比例。画法是临时的，这次只看姿势")
