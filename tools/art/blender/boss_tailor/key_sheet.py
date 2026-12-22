"""给用户把关的关键姿势图：每招一条长幅，同一块地、同一个比例，主角站在旁边比大小。

用法：key_sheet.py export 招名...（各招可以并行）；Godot 渲好以后 key_sheet.py compose 页号...。一条龙见 render_sheet.sh。"""

import json, math, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import paths

OUT = str(paths.OUT / "key")
PPM = 170
SS = 2
H_M = 4.15
FL = 0.46  # 每米像素、超采样、画幅高（米）、地面以下多少米
F1 = paths.FONT
# 每格：招, 时刻, 在长幅里的位置(米, 指胯的 x), 画幅宽(米), 主角[(姿势, 离她的胯多远, 朝左)], 说明, 反光('g'金/'r'红, 点在哪)
WM = 18.4
GAP = 0.15
ROWS = {
    "sanbu": dict(
        name="圆舞三步",
        tag=("三刀都能架", "g"),
        note="三拍一小节，两秒打完。第三刀架住，她会被弹开转出去，露出空门。",
        w=WM,
        cells=[
            (24, 2.15, 4.6, [], "预备：立起脚尖，两臂张开", ("g", "R")),
            (40, 5.35, 6.6, [("guard", 2.55, 1)], "一：大步踏进，右刃斜劈下来", None),
            (80, 10.1, 4.6, [], "二：转满一圈，左刃反手往上撩", None),
            (110, 13.1, 3.8, [], "起：双刃举过头", ("g", "L")),
            (121, 15.3, 5.0, [], "三：砸进深弓步", None),
        ],
    ),
    "huaxian": dict(
        name="踩线滑斩",
        tag=("能架，也能闪到她背后", "g"),
        note="一根银线先绷直，告诉你她要从哪条路过来。她整个人就是那根针。",
        w=WM,
        cells=[
            (38, 2.0, 3.9, [], "银线绷直，她单脚立上去（约 0.6 秒）", ("g", "R")),
            (56, 8.3, 8.8, [("dodge", 3.0, 1)], "放平了顺着线掠过六米", None),
            (89, 15.7, 4.6, [], "收势：人已经转过身来", None),
        ],
    ),
    "fangxian": dict(
        name="飞刃回线",
        tag=("去和回都能架", "g"),
        note="刃连着线飞出去，停在你背后打转；她一扯线，刃从背后回来。架住就把它打落。",
        w=WM,
        cells=[
            (32, 1.85, 4.2, [], "蓄：右刃抡到身后", ("g", "R")),
            (46, 4.55, 5.4, [], "掷：脱手", None),
            (78, 7.75, 13.6, [("ready", 2.7, 1)], "停：她捏着线等你", None),
            (107, 14.95, 6.6, [], "扯：刃从背后飞回来", None),
        ],
    ),
    "hejian": dict(
        name="合剪",
        tag=("红光，挡不住，要闪", "r"),
        note="两片在铆钉处交叉，张成一张大口。合空了以后尖扎在地里拔不出来，是一阶段最大的还手机会。",
        w=WM,
        cells=[
            (49, 2.3, 7.4, [("ready", 3.2, 1)], "张口：铆钉上红光一闪（约 0.9 秒）", ("r", "rivet")),
            (58, 8.9, 5.2, [], "合拢：一步扑出去", None),
            (80, 14.3, 5.0, [], "卡住：尖扎进地里，拔两下才拔出来", None),
        ],
    ),
    "yaowu": dict(
        name="邀舞",
        tag=("投技，挡不住，要闪开", "r"),
        note="松开双刃，刃自己吊在半空。被请到会挨这一剪，闪开了她就扑空。",
        w=12.6,
        cells=[
            (60, 2.75, 6.6, [("ready", 2.75, 1)], "行礼，伸手请你跳舞（约 1 秒）", None),
            (99, 8.6, 4.8, [], "踮着脚尖滑过来", None),
        ],
    ),
    "yaowu_zhong": dict(
        name="",
        tag=None,
        note="",
        w=5.65,
        cells=[(41, 1.95, 5.4, [("held", 1.02, 1)], "被请到：剪断你腕上的黑线，封一项能力", None)],
    ),
    "zhuanli": dict(
        name="转离",
        tag=("不伤人", "n"),
        note="",
        w=5.9,
        cells=[(23, 1.5, 3.8, [], "挨几下就转着抽身", None), (52, 3.7, 4.2, [], "落定：双刃交叉护身", None)],
    ),
    "beici": dict(
        name="背刺",
        tag=("能架", "g"),
        note="",
        w=6.2,
        cells=[(20, 1.5, 4.4, [], "回头看你一眼", ("g", "R")), (32, 4.75, 4.8, [], "不转身，从腋下往后扎", None)],
    ),
    "tiaokong": dict(
        name="挑空",
        tag=("能架", "g"),
        note="",
        w=6.0,
        cells=[(21, 1.8, 3.6, [], "沉下去", ("g", "R")), (31, 4.35, 4.8, [], "专挑跳起来的人", None)],
    ),
}
ROWS.update(
    {
        "jinjin": dict(
            name="剪尽",
            tag=("血过半，转阶段", "n"),
            note="她怕疼，把自己最后一根线也剪了，连刚才这一仗都忘了。",
            w=WM,
            cells=[
                (52, 2.1, 4.6, [], "跪下去，看着自己腕上最后一根线", None),
                (76, 6.3, 5.2, [], "剪断：眼神空了", ("w", "cut")),
                (156, 10.3, 4.6, [], "两片一铆，影子灌进去，长大一圈", ("w", "rivet")),
                (208, 15.1, 6.8, [("ready", 2.3, 1)], "又行了一次礼，像头一回见你", None),
            ],
        ),
        "hejian3": dict(
            name="圆舞合剪",
            tag=("前两下能架", "g", "第三下红光，要闪", "r"),
            note="还是三拍，但换成大剪，够得更远，第三拍是剪口合拢。",
            w=WM,
            cells=[
                (27, 2.35, 5.0, [], "起：大剪扛到肩后", ("g", "tip")),
                (40, 4.9, 6.2, [], "一：当大刀抡下来", None),
                (80, 8.35, 5.6, [], "二：转一圈，往上挑", None),
                (114, 11.75, 4.4, [], "张口，红光一闪", ("r", "rivet")),
                (126, 14.1, 8.6, [("dodge", 3.25, 1)], "三：扑上去合拢", None),
            ],
        ),
        "fangchui": dict(
            name="纺锤突刺",
            tag=("能架，也能闪到她背后", "g"),
            note="人和剪拧成一根纺锤，贴着绷直的线钻过来六米多。架住，她就打着转摔出去。",
            w=WM,
            cells=[
                (33, 1.75, 4.6, [], "沉下去，剪尖一亮（约 0.55 秒）", ("g", "tip")),
                (53, 6.9, 8.4, [("guard", 3.35, 1)], "钻：剪在前，人在后，一路转", None),
                (88, 14.2, 6.4, [], "滑停：回过身来，剪子甩在身后", None),
            ],
        ),
        "fenxian": dict(
            name="弹粉线、三裁",
            tag=("线到剪到，要闪", "r"),
            note="先弹三道粉线，再照弹的顺序一拍一剪。",
            w=11.7,
            cells=[
                (
                    83,
                    2.75,
                    16.0,
                    [("ready", 4.65, 1)],
                    "坐在半空的线上，指头弹三下，空中多出三道粉线；大剪自己顺着线裁过去",
                    ("r", (1.55 - 1.0, 3.55 + 0.85)),
                )
            ],
        ),
        "zhuicai": dict(
            name="坠裁",
            tag=("红光，要闪", "r"),
            note="",
            w=6.55,
            cells=[
                (53, 1.8, 6.0, [("dodge", 1.45, 0)], "踩着大剪，照粉线扎下来", None),
                (64, 5.0, 3.4, [], "扎进地里，拔半天", None),
            ],
        ),
        "zhan1": dict(name="站架　一阶段", tag=None, note="", w=3.7, cells=[(0, 1.75, 3.8, [], "双刃垂在两边", None)]),
        "zhan2": dict(
            name="站架　二阶段", tag=None, note="", w=4.6, cells=[(0, 3.0, 5.0, [], "拖着大剪，指间捏一根线", None)]
        ),
        "huaxing": dict(
            name="踩线滑行", tag=None, note="", w=5.0, cells=[(40, 2.8, 4.8, [], "平时不走路，踩着银线滑", None)]
        ),
        "jia": dict(
            name="被架开",
            tag=("0.3 秒", "n"),
            note="",
            w=4.65,
            cells=[(6, 1.6, 6.4, [("guard", 2.1, 1)], "能架的招都能接上这一下", None)],
        ),
        "tan": dict(
            name="瘫",
            tag=("失衡攒满，3 秒，随便打", "g"),
            note="",
            w=8.4,
            cells=[
                (24, 2.0, 4.6, [], "膝盖一软", None),
                (60, 5.6, 6.0, [("ready", 2.1, 1)], "撑着两片剪刃喘，头垂着", None),
            ],
        ),
        "bai": dict(
            name="落败",
            tag=("我的想法，等你定", "n"),
            note="她把剪断的线头捡起来，系回自己腕上。",
            w=9.85,
            cells=[(60, 3.6, 9.2, [("ready", 3.6, 1)], "大剪散成两片。她跪坐着，一圈一圈把线系回去", None)],
        ),
    }
)
MV = dict(zhan1="sanbu", zhan2="hejian3")
HM = dict(fenxian=6.1, zhuicai=6.1)
PAGES = [
    ("一阶段　双刃圆舞　1 / 3", [["sanbu"], ["huaxian"]]),
    ("一阶段　双刃圆舞　2 / 3", [["fangxian"], ["hejian"]]),
    ("一阶段　双刃圆舞　3 / 3", [["yaowu", "yaowu_zhong"], ["zhuanli", "beici", "tiaokong"]]),
    ("二阶段　一把大剪　1 / 2", [["jinjin"], ["hejian3"]]),
    ("二阶段　一把大剪　2 / 2", [["fangchui"], ["fenxian", "zhuicai"]]),
    ("平时、挨打、落败", [["zhan1", "zhan2", "huaxing", "jia"], ["tan", "bai"]]),
]


def export(names):
    from engine import Body, Rig
    from export_godot import base, cellfiles, meta
    from move_list import MOVES

    rig = Rig()
    b = Body(rig)
    d = f"{OUT}/{names[0]}"
    vid, h = base(rig, d)
    cs = []
    for nm in names:
        H_M = HM.get(nm, 4.15)
        m = MOVES[MV.get(nm, nm)](b)
        m.build()
        for k, c in enumerate(ROWS[nm]["cells"]):
            t, _, w, hs = c[:4]
            hp = m.frames[min(m.real(t), len(m.frames) - 1)]["h"][rig.i["hips"]]
            q = cellfiles(
                m,
                dict(
                    name=f"{nm}_{k}",
                    t=t,
                    w=int(w * PPM * SS) // 2 * 2,
                    h=int(H_M * PPM * SS) // 2 * 2,
                    ppm=PPM * SS,
                    cz=H_M / 2 - FL,
                    dx=0,
                    heroes=[(p, float(hp[0]) + x, bool(f)) for p, x, f in hs],
                ),
                vid,
                h,
                d,
            )
            st = m.frames[min(m.real(t), len(m.frames) - 1)]
            g = c[5]
            if g:
                if g[1] == "rivet":
                    p = st["blade"]["R"]["o"]
                elif g[1] == "tip":
                    bl = st["blade"]["R"]
                    p = bl["o"] + bl["M"][:, 1] * bl["s"] * 1.0
                elif g[1] == "cut":
                    w = st["wrist"]["L"]
                    p = np.array([w[0] + 0.02, 0, w[2] + 0.17])
                elif isinstance(g[1], tuple):
                    p = np.array([g[1][0], 0, g[1][1]])
                else:
                    bl = st["blade"][g[1]]
                    p = bl["o"] + bl["M"][:, 1] * (0.95 if g[1] != "rivet" else 0)
                q["gl"] = [g[0], float(p[0] - hp[0]), float(p[2])]
            q["hipx"] = float(hp[0])
            q["sec"] = m.real(t) / 60
            cs.append(q)
    meta(cs, d)
    json.dump(cs, open(d + "/info.json", "w"))


def font(s):
    return ImageFont.truetype(F1, int(s))


def backdrop(W, H, seed, H_M):
    """灯罩格栅的窗、蜡柱、雾；故意糊，只当底。四分之一大小画完放大。"""
    q = 4
    w, h = W // q, H // q
    k = PPM * SS / q
    gy = int((H_M - FL) * k)
    im = Image.new("RGB", (w, h))
    a = np.zeros((h, w, 3), np.float32)
    g = np.linspace(0, 1, gy)[:, None]
    a[:gy] = (np.array([84, 90, 100], np.float32) * (1 - g) + np.array([140, 146, 154], np.float32) * g)[:, None]
    im = Image.fromarray(a.astype(np.uint8))
    lit = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lit)
    step = 2.95 * k
    x = (seed % 3) * 0.7 * k - step * 0.6
    while x < w + step:
        ww = 0.80 * k
        top = gy - 3.75 * k
        bot = gy - 0.62 * k
        pts = []
        for s in np.linspace(0, 1, 16):
            pts.append((x - ww * (1 - s**1.9), gy - 2.55 * k - (gy - 2.55 * k - top) * s**0.75))
        for s in np.linspace(1, 0, 16):
            pts.append((x + ww * (1 - s**1.9), gy - 2.55 * k - (gy - 2.55 * k - top) * s**0.75))
        d.polygon([(x - ww, bot)] + pts + [(x + ww, bot)], fill=150)
        for u in (-0.5, 0, 0.5):
            d.line(
                [(x + ww * u, bot), (x + ww * u, gy - (2.9 if u else 3.6) * k)], fill=60, width=max(2, int(0.07 * k))
            )
        for z in (1.25, 1.95, 2.62):
            d.line([(x - ww, gy - z * k), (x + ww, gy - z * k)], fill=84, width=max(1, int(0.035 * k)))
        for u in (-0.25, 0.25, -0.72, 0.72):
            r = 0.17 * k
            cx, cy = x + ww * u, gy - 2.86 * k
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=70, width=2)
        x += step
    lit = lit.filter(ImageFilter.GaussianBlur(3.2))
    glow = lit.filter(ImageFilter.GaussianBlur(26))
    im = Image.composite(Image.new("RGB", (w, h), (188, 196, 206)), im, lit.point(lambda v: int(v * 0.62)))
    im = Image.composite(Image.new("RGB", (w, h), (176, 184, 196)), im, glow.point(lambda v: int(v * 0.42)))
    col = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(col)
    x = (seed % 3) * 0.7 * k - step * 0.6 - step / 2
    while x < w + step:
        r = 0.24 * k
        d.rectangle([x - r, 0, x + r, gy], fill=120)
        d.polygon([(x - r * 1.9, gy), (x - r, gy - 0.55 * k), (x + r, gy - 0.55 * k), (x + r * 1.9, gy)], fill=120)
        d.polygon([(x - r * 2.6, 0), (x - r, 0.7 * k), (x + r, 0.7 * k), (x + r * 2.6, 0)], fill=110)
        x += step
    im = Image.composite(
        Image.new("RGB", (w, h), (112, 114, 116)),
        im,
        col.filter(ImageFilter.GaussianBlur(3.5)).point(lambda v: int(v * 0.75)),
    )
    fog = np.zeros((h, w), np.float32)
    zz = (gy - np.arange(h)) / k
    fog[:] = (np.clip(1 - zz / 1.5, 0, 1) ** 1.6 * 120)[:, None]
    im = Image.composite(Image.new("RGB", (w, h), (158, 164, 172)), im, Image.fromarray(fog.astype(np.uint8)))
    # 地面：暗、有一点倒影
    fl = (
        im.crop((0, max(0, gy - (h - gy) * 4), w, gy))
        .resize((w, h - gy))
        .transpose(Image.FLIP_TOP_BOTTOM)
        .filter(ImageFilter.GaussianBlur(5))
    )
    f = np.asarray(fl).astype(np.float32)
    u = np.linspace(0, 1, h - gy)[:, None, None]
    f = f * (0.36 - 0.22 * u) + np.array([10, 11, 14]) * (1 - u * 0.3)
    im.paste(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)), (0, gy))
    return im.resize((W, H), Image.BICUBIC)


def star(im, x, y, c, r):
    n = int(r * 2.4)
    s = Image.new("L", (n * 2, n * 2), 0)
    d = ImageDraw.Draw(s)
    for a, l in ((0, 1.0), (90, 1.0), (45, 0.38), (135, 0.38)):
        dx, dy = math.cos(math.radians(a)) * r * l, math.sin(math.radians(a)) * r * l
        d.polygon(
            [(n + dx, n + dy), (n - dy * 0.05, n + dx * 0.05), (n - dx, n - dy), (n + dy * 0.05, n - dx * 0.05)],
            fill=255,
        )
    g = s.filter(ImageFilter.GaussianBlur(r * 0.05))
    h = Image.new("L", (n * 2, n * 2), 0)
    ImageDraw.Draw(h).ellipse([n - r * 0.34, n - r * 0.34, n + r * 0.34, n + r * 0.34], fill=200)
    h = h.filter(ImageFilter.GaussianBlur(r * 0.2))
    m = ImageChops.lighter(g, h)
    im.paste(Image.new("RGB", m.size, c), (int(x - n), int(y - n)), m)
    im.paste(
        Image.new("RGB", m.size, (255, 250, 235)),
        (int(x - n), int(y - n)),
        s.filter(ImageFilter.GaussianBlur(1)).point(lambda v: int(v * 0.75)),
    )


SEC = {}
GOLD = (255, 214, 112)
RED = (232, 84, 74)


def chalk(im, P):
    """弹出来的粉线：一道实、边上飞粉。"""
    a, b = np.array(P[0], float), np.array(P[1], float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    n = np.array([-d[1], d[0]])
    rg = np.random.default_rng(int(L))
    m = Image.new("L", im.size, 0)
    g = ImageDraw.Draw(m)
    g.line([tuple(a), tuple(b)], fill=210, width=5)
    for _ in range(int(L * 1.5)):
        t = rg.random() * L
        o = rg.normal() * 7
        p = a + d * t + n * o
        r = rg.random() * 2.2 + 0.6
        g.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=int(150 + 90 * rg.random()))
    m = m.filter(ImageFilter.GaussianBlur(1.3))
    w = m.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, int(v * 1.1)))
    wh = Image.new("RGB", im.size, (244, 243, 236))
    im.paste(wh, (0, 0), w.point(lambda v: v // 2))
    im.paste(wh, (0, 0), m)
    return im


def strip(nm, seed):
    H_M = HM.get(nm, 4.15)
    R = ROWS[nm]
    W = int(R["w"] * PPM * SS)
    H = int(H_M * PPM * SS) // 2 * 2
    im = backdrop(W, H, seed, H_M)
    info = json.load(open(f'{OUT}/{nm if os.path.isdir(OUT+"/"+nm) else "misc"}/info.json'))
    info = [q for q in info if q["boss"].rsplit("_", 1)[0] == nm]
    k = PPM * SS
    gy = (H_M - FL) * k
    for n_, q in enumerate(info):
        SEC[(nm, n_)] = q["sec"]
    # 线先画（在人后面）
    th = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(th)
    for q, c in zip(info, R["cells"]):
        for L in q["threads"]:
            pts = [((c[1] + p[0] - q["hipx"]) * k, gy - p[2] * k) for p in L]
            if nm == "huaxian" and q is not info[1]:
                continue
            d.line(pts, fill=235, width=3, joint="curve")
    im.paste(Image.new("RGB", (W, H), (226, 232, 240)), (0, 0), th)
    im.paste(
        Image.new("RGB", (W, H), (226, 232, 240)),
        (0, 0),
        th.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.8)),
    )
    for q, c in zip(info, R["cells"]):
        for L in q.get("chalk", []):
            im = chalk(im, [((c[1] + p[0] - q["hipx"]) * k, gy - p[2] * k) for p in L])
    for q, c in zip(info, R["cells"]):
        f = Image.open(q["out"]).convert("RGBA")
        x0 = int(c[1] * k - f.width / 2)
        a = f.split()[3]
        z = np.asarray(a).copy()
        z[int(gy) + 3 :] = 0
        a = Image.fromarray(z)  # 扎进地里的那截不画
        # 倒影
        r = f.transpose(Image.FLIP_TOP_BOTTOM)
        cut = int(FL * k)
        y = int(gy)
        rr = r.crop((0, cut, f.width, cut + int(FL * k)))
        ra = rr.split()[3].filter(ImageFilter.GaussianBlur(3))
        fade = Image.fromarray((np.linspace(0.42, 0.04, rr.height)[:, None] * np.ones(rr.width) * 255).astype(np.uint8))
        im.paste(rr.convert("RGB").filter(ImageFilter.GaussianBlur(2.5)), (x0, y), ImageChops.multiply(ra, fade))
        im.paste(f.convert("RGB"), (x0, 0), a)
        if q.get("gl"):
            g = q["gl"]
            star(
                im,
                (c[1] + g[1]) * k,
                gy - g[2] * k,
                dict(g=GOLD, r=RED, w=(226, 234, 246))[g[0]],
                dict(g=95, r=118, w=70)[g[0]],
            )
    if nm == "yaowu_zhong":
        d = ImageDraw.Draw(im)
        X = lambda p: ((R["cells"][0][1] + p[0]) * k, gy - p[1] * k)
        for L in INK:
            P = np.array(L, float)
            u = np.linspace(0, 1, len(P))
            from_ = np.linspace(0, 1, 60)
            q = np.stack([np.interp(from_, u, P[:, 0]), np.interp(from_, u, P[:, 1])], 1)
            ker = np.hanning(17)
            ker /= ker.sum()
            q = np.stack([np.convolve(np.pad(q[:, j], 8, mode="edge"), ker, mode="valid") for j in (0, 1)], 1)
            d.line([X(p) for p in q], fill=(12, 12, 16), width=6, joint="curve")
        star(im, *X(CUT), (255, 236, 196), 64)
    return im.resize((W // SS, H // SS), Image.LANCZOS)


INK = [
    [(0.84, 1.70), (0.80, 1.62), (0.77, 1.57)],
    [(0.74, 1.50), (0.67, 1.40), (0.60, 1.27), (0.66, 1.13), (0.56, 1.00), (0.60, 0.86), (0.52, 0.76)],
]
CUT = (0.755, 1.535)


def compose(pg):
    title, rows = PAGES[pg]
    W = int(WM * PPM)
    pad = 46
    cap = 104
    head = 104
    top = 120
    hh = [int(HM.get(r[0], 4.15) * PPM) for r in rows]
    HH = top + sum(head + h + cap + 34 for h in hh) + 20
    S = Image.new("RGB", (W + pad * 2, HH), (20, 21, 25))
    d = ImageDraw.Draw(S)
    d.text((pad, 34), "裁缝", font=font(60), fill=(232, 232, 228))
    d.text((pad + 150, 50), title, font=font(40), fill=(168, 172, 180))
    tt = "黑色小人是主角，同一个比例"
    d.text((W + pad - d.textlength(tt, font=font(34)), 56), tt, font=font(34), fill=(130, 134, 142))
    y = top
    for r, row in enumerate(rows):
        x = pad
        hS = hh[r]
        for nm in row:
            R = ROWS[nm]
            s = strip(nm, r * 2 + pg + row.index(nm))
            tx = x
            if R["name"]:
                d.text((x, y + 18), R["name"], font=font(56), fill=(236, 234, 228))
                tx = x + d.textlength(R["name"], font=font(56)) + 30
                for t, c in zip((R["tag"] or ())[::2], (R["tag"] or ())[1::2]):
                    d.text(
                        (tx, y + 34), t, font=font(36), fill={"g": GOLD, "r": (236, 104, 92), "n": (150, 156, 166)}[c]
                    )
                    tx += d.textlength(t, font=font(36)) + 36
                if R["note"]:
                    d.text((tx, y + 36), R["note"], font=font(33), fill=(176, 180, 188))
            S.paste(s, (x, y + head))
            for q, c in enumerate(R["cells"]):
                w = d.textlength(c[4], font=font(34))
                cx = x + c[1] * PPM
                cx = min(max(cx, x + w / 2 + 4), x + R["w"] * PPM - w / 2 - 4)
                d.text((cx - w / 2, y + head + hS + 14), c[4], font=font(34), fill=(206, 208, 212))
                tt = f"第 {SEC[(nm,q)]:.2f} 秒" if nm not in ("zhan1", "zhan2", "huaxing", "bai") else ""
                w2 = d.textlength(tt, font=font(26))
                d.text((cx - w2 / 2, y + head + hS + 60), tt, font=font(26), fill=(124, 128, 138))
            x += s.width + int(GAP * PPM)
        y += head + hS + cap + 34
    p = f"{OUT}/page{pg+1}.png"
    S.save(p)
    print(p, S.size)


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export(sys.argv[2:])
    else:
        for p in sys.argv[2:]:
            compose(int(p))
