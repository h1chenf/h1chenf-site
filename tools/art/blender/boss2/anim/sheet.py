"""关键姿势图：把 moves.py 里的某几格摆进雨檐场地，一招一行，拼成一页一页给用户把关。

用法：sheet.py 格 行名[,行名…]    画这几行要用的格，存到 OUT/格/（行名是 ROWS 的键，行名:2 只画第 2 格，从 0 数）
      sheet.py 页 [1,2…]          把画好的格拼成页，存到 OUT/
要的图和字体不在仓库里（仓库是公开的），用环境变量指过来：BOSS2_ARENA 场地图，BOSS2_HERO 主角各动作的图集目录（带 hero.json），
BOSS2_FONT 字体（霞鹜文楷，开源），BOSS2_SHEET 输出目录。"""
from __future__ import annotations
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
import moves, view
from engine import RING, TIP, Body, Rig, rz
from ink import ink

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

    def boss(s, r, st, extra=(), flip=False):
        im = Image.fromarray(ink(r, st, s.W, s.H, -s.cx if flip else s.cx, s.zb + s.H / 2 / s.ppm, s.ppm, extra=extra))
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
        low = nd.gaussian_filter1d(a[max(0, y - round(0.5 * s.ppm)) : y, :, 3].max(0) / 255, s.ppm * 0.12)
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


FREE, PARRY = "只能躲", "能架"


def P(move, t, cx, act, cap, **k):
    """一格：哪一招的第几 tick，画面中心在哪，一个字的动作，一句说明。
    hero 主角（动作, 第几帧, x, z, 朝左）；spark 金芒在枪杆哪一点（离握把几米）；path 虚线，"tip:起:止" = 那几个 tick 里枪尖走过的路；
    thorns 地上的蜡刺 [(x, 大小, 转角)]；flip 整个人左右翻过来；sec 不写就按 tick 算；size 单独改这一格的大小；label 写在画面里的字。"""
    return dict(move=move, t=t, cx=cx, act=act, cap=cap, **k)


# 一行 = 标题、标签、说明、每格多大（宽 高 每米像素 画面底），然后是几格
ROWS = {
    "站架": dict(tag="", size=(2528, 800, 95, -0.5), say="一根黑绳绕过两个滑轮，一头拴着枪尾的铁环，一头拴着它的后腰。枪往下坠，人就被提起来；人往下坠，枪就被提起来。",
               frames=[P("idle", 20, 0.7, "", "", hero=("idle", 0, 5.4, 0, True), label=[(-3.62, 5.1, "这头拴枪尾", "rm"), (3.05, 5.1, "这头拴后腰", "lm")])]),
    "一口气": dict(tag="五招连着打，约 5 秒", size=(620, 420, 52, -0.45), say="这一招收在哪儿，下一招就从哪儿起，中间不回去站好。",
                frames=[P("b1", 46, 0.0, "砸", "枪尖插进石台", hero=("dash", 2, 2.7, 0, False), sec=0.8),
                        P("b2", 26, 0.0, "提", "枪当锚，绳子把人拽过头顶", hero=("run", 2, 3.1, 0, True), sec=1.5),
                        P("b2", 43, 0.4, "踩", "鞋跟落下来", hero=("dash", 2, 0.75, 0, True), sec=1.8),
                        P("b3", 11, 1.9, "扯", "转身往后一倒，把枪拽出来", flip=True, hero=("run", 5, -1.9, 0, False), sec=2.1),
                        P("b3", 43, 0.0, "荡", "人吊上去，空枪荡过去", flip=True, hero=("dash", 1, -1.9, 0, False), sec=2.7),
                        P("b4", 40, 0.0, "铲", "松绳落地，贴地滑过来", flip=True, hero=("jump_top", 0, 1.0, 1.35, False), sec=3.4),
                        P("b4", 101, 0.0, "接", "枪荡回来，反手接住", flip=True, hero=("run", 2, -1.6, 0, False), sec=4.4),
                        P("b6", 33, 0.0, "抡", "接住就顺势抡过去", flip=True, hero=("parry", 2, -2.35, 0, False), sec=4.9)]),
    "坠枪砸台": dict(tag=FREE, size=(620, 640, 100, -0.55), say="1.5 到 4.5 米，挨一下掉两格。枪砸完就插在台上，后面直接接锚枪飞踏或铁环横抡。",
                 frames=[P("b1", 33, -1.95, "蓄", "提膝，枪抡到脑后，没有金芒", hero=("idle", 0, 0.65, 0, True)),
                         P("b1", 41, -0.9, "抡", "脚往前跺，人先折下来，枪慢半拍", hero=("dash", 0, 1.35, 0, False), path="tip:34:46"),
                         P("b1", 46, 0.05, "砸", "枪尖楔进石台，碰到就算", hero=("dash", 2, 2.45, 0, False)),
                         P("b1", 64, -0.78, "压", "单膝跪压在枪上，能砍它两三刀", hero=("attack1", 2, -3.3, 0, False), thorns=[(1.75, 0.95, 0)])]),
    "锚枪飞踏": dict(tag=FREE, size=(620, 700, 80, -0.75), say="5 米以内，挨一下掉一格。枪当锚，绳子一收，把它整个人提过主角头顶再踩下来，落地接扯绳放摆。",
                 frames=[P("b2", 14, 0.95, "拽", "枪插着不动，人被绳子拽离地", hero=("idle", 0, 2.9, 0, True)),
                         P("b2", 28, 1.1, "蜷", "吊到最高，两脚收起来", hero=("run", 2, 2.9, 0, True), path="hips:30:45"),
                         P("b2", 43, 1.1, "踩", "鞋跟先到，从它脚下钻过去", hero=("dash", 2, 0.75, 0, True)),
                         P("b2", 60, 2.0, "落", "落地就蹲住，绳头已经攥在手里", hero=("attack1", 2, 2.35, 0, False))]),
    "扯绳放摆": dict(tag="空枪能架", size=(832, 700, 80, -0.75), say="3 到 10 米，挨一下掉一格。它把枪从台上扯出来，绕着另一头的滑轮荡过去。架住这杆空枪，能把它从天上拽下来。",
                 frames=[P("b3", 11, -2.7, "扯", "整个人往后倒，把枪从石台里拽出来"),
                         P("b3", 30, -0.5, "挂", "枪往下坠，人被提到檐下，枪尖亮金芒", hero=("idle", 0, 3.7, 0, True), spark=TIP * 0.97, path="tip:31:44"),
                         P("b3", 43, -0.3, "荡", "空枪从半空扫下来，碰到就算", hero=("parry", 2, 3.95, 0, True))]),
    "钟摆回掠": dict(tag="铲只能躲，回来的枪能架", size=(620, 640, 100, -0.55), say="2 到 7 米，两下各掉一格。先贴地铲过来，荡出去的枪再从主角背后荡回来；它接住枪就能接铁环横抡。",
                 frames=[P("b4", 29, -3.6, "蜷", "松绳落地，缩成一团", hero=("idle", 0, -1.2, 0, True)),
                         P("b4", 40, -2.35, "铲", "鞋跟贴着地皮滑过来，跳过去", hero=("jump_top", 0, -1.25, 1.4, True)),
                         P("b4", 80, 0.5, "回", "枪从背后荡回来，枪尖亮金芒", hero=("parry", 2, 0.75, 0, False), spark=TIP * 0.97),
                         P("b4", 103, -1.4, "接", "反手接住，枪已经横在身后", hero=("run", 2, 0.95, 0, True))]),
    "接枪旋贯": dict(tag=PARRY, size=(832, 560, 110, -0.55), say="2.5 到 6 米，挨一下掉一格。够得最远的一招，扎完往回一抽，就能接坠枪砸台或铁环横抡。",
                 frames=[P("b5", 25, -1.1, "收", "坐到后腿上，枪收到肋下，枪尖亮金芒", hero=("idle", 0, 2.3, 0, True), spark=TIP * 0.97),
                         P("b5", 30, -1.1, "冲", "后脚蹬直，整个人压低射出去", hero=("parry", 0, 2.3, 0, True)),
                         P("b5", 36, -0.5, "贯", "人和枪拉成一条线，碰到就算", hero=("parry", 2, 2.95, 0, True))]),
    "铁环横抡": dict(tag=PARRY, size=(620, 640, 100, -0.55), say="3 米以内，挨一下掉一格。抡完枪正好扬到头侧，顺势一提膝就是坠枪砸台。",
                 frames=[P("b6", 25, -2.3, "蓄", "左脚盖到身前拧紧，枪拖在身后，枪尖亮金芒", hero=("idle", 0, 0.4, 0, True), spark=TIP * 0.97),
                         P("b6", 29, -1.55, "转", "尾环先甩过来，右腿跟着上步", hero=("parry", 0, 1.05, 0, True)),
                         P("b6", 35, -0.35, "抡", "枪身横扫，碰到就算", hero=("parry", 2, 2.05, 0, True)),
                         P("b6", 50, -0.35, "带", "人被枪带着转过去，后脚离地", hero=("dash", 1, 1.95, 0, True))]),
    "抛枪换砣": dict(tag=FREE, size=(620, 680, 76, -0.7), say="贴身 3 米以内，挨一下掉一格。它把枪往上一掀，枪掉下来的时候绳子把它往后拽，人和主角一下拉开 8 米。",
                 frames=[P("b7", 24, 0.1, "蹲", "枪压到腿边", size=(480, 680, 76, -0.7), hero=("attack1", 3, 1.75, 0, True)),
                         P("b7", 31, 0.1, "掀", "整杆枪脱手往上飞", size=(480, 680, 76, -0.7), hero=("dash", 1, 1.9, 0, False)),
                         P("b7", 44, -0.8, "退", "枪翻过来往下掉，人被绳子往后拽", size=(768, 680, 76, -0.7), hero=("dash", 2, 0.4, 0, True), path="tip:44:54"),
                         P("b7", 56, -2.2, "插", "枪扎在它刚才站的地方，溅起蜡刺", size=(752, 680, 70, -0.7), hero=("run", 2, 0.0, 0, True), thorns=[(2.2, 0.95, 40)])]),
    "架住空枪": dict(tag="把它从天上扯下来", size=(832, 700, 80, -0.75), say="只有扯绳放摆那一下有。枪被架飞，绳子空了一头，它挂不住，摔在主角跟前两步，趴 1.3 秒。",
                 frames=[P("yank", 5, -0.8, "崩", "枪被架飞，绳子一松", size=(832, 700, 75, -0.75), hero=("parry", 3, 3.7, 0, True)),
                         P("yank", 14, 0.0, "拽", "人被扯下来", hero=("run", 2, 3.6, 0, True), path="hips:15:29"),
                         P("yank", 44, 0.6, "趴", "半边身子拍在台上，随便砍", hero=("attack1", 2, 3.75, 0, True))]),
    "被架开": dict(tag="0.3 秒", size=(620, 560, 90, -0.55), say="架住带金芒的招就有。",
                frames=[P("parried", 3, 0.0, "磕", "枪被磕得往上弹", hero=("parry", 2, 2.75, 0, True)),
                        P("parried", 14, -0.95, "敞", "胳膊被枪带开，胸口露出来", hero=("attack1", 2, 0.65, 0, True))]),
    "瘫倒": dict(tag="失衡攒满，瘫 3 秒", size=(620, 560, 112, -0.55), say="这时候砍它多疼一半。",
               frames=[P("stagger", 46, 0.55, "垮", "跪在枪上，骨冠垂到胸口", hero=("attack3", 4, 1.55, 0, True)),
                       P("stagger", 205, 0.55, "起", "撑着膝盖慢慢站起来", hero=("idle", 0, 2.6, 0, True))]),
}
PAGES = [["站架", "一口气"], ["坠枪砸台", "锚枪飞踏"], ["扯绳放摆", "钟摆回掠"], ["接枪旋贯", "铁环横抡"], ["抛枪换砣", "架住空枪", ("被架开", "瘫倒")]]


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
                m = moves.MOVES[p["move"]](b)
                cache[p["move"]] = m, m.build()
            m, fr = cache[p["move"]]
            at = lambda t: fr[min(m.real(t), len(fr) - 1)]
            W, H, ppm, zb = p.get("size", q["size"])
            st, f, s = at(p["t"]), -1 if p.get("flip") else 1, Scene(p["cx"], W, H, ppm, zb)
            if "path" in p:
                w, t1, t2 = p["path"].split(":")
                s.path([((at(t)["tip"] if w == "tip" else at(t)["h"][r.i[w]]) * (f, 1, 1))[[0, 2]] for t in range(int(t1), int(t2) + 1)])
            s.boss(r, st, extra=[thorn(x * f, k, a) for x, k, a in p.get("thorns", [])], flip=f < 0)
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


def page(n, title, note):
    """第 n 页：标题，然后一行一招；一行里可以并排放两招。"""
    X, W, GAP, BG = 56, 2528, 16, (16, 17, 20)
    WHITE, GREY, DIM, GOLD = (236, 234, 228), (176, 178, 182), (120, 123, 128), (240, 202, 118)
    im = Image.new("RGB", (W + 2 * X, 6000), BG)
    d = ImageDraw.Draw(im)
    d.text((X, 92), title, WHITE, font=font(64), anchor="ls")
    x = X + d.textlength(title, font(64)) + 32
    d.text((x, 92), f"一阶段关键姿势　{n} / {len(PAGES)}", GREY, font=font(36), anchor="ls")
    d.text((X + W, 92), note, DIM, font=font(30), anchor="rs")
    y = 118
    for row in PAGES[n - 1]:
        row = row if isinstance(row, tuple) else (row,)
        x0, y0, low = X, y, y
        for nm in row:
            q, y = ROWS[nm], y0 + 74
            d.text((x0, y), nm, WHITE, font=font(52), anchor="ls")
            x = x0 + d.textlength(nm, font(52)) + 26
            if q["tag"]:
                d.text((x, y), q["tag"], GOLD if "能架" in q["tag"] or nm == "架住空枪" else GREY, font=font(36), anchor="ls")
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
                    sec = p.get("sec", moves.S and p["t"] / 60)
                    d.text((x + g.width / 2, yy), f"{'约' if 'sec' in p else '第'} {sec:.{1 if 'sec' in p else 2}f} 秒", DIM, font=font(26), anchor="ms")
                    yy += 22
                tall = max(tall, yy - y)
                x += g.width + GAP
            low = max(low, y + tall)
            x0 = x
        y = low + 8
    im = im.crop((0, 0, im.width, y + 26))
    f = f"{OUT}垂蜡檐羽_一阶段_{n}.jpg"
    im.save(f, quality=92, subsampling=0)
    print(f, im.size)


if __name__ == "__main__":
    if sys.argv[1] == "格":
        panels(sys.argv[2].split(","))
    else:
        for n in [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(1, len(PAGES) + 1):
            page(n, "垂蜡檐羽", "黑色小人是主角，同一个比例。画法是临时的，这次只看姿势")
