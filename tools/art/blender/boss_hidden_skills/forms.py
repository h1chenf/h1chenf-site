"""后十个技能换的那些演法：掏空天海、一根线画人、刮痕、裁画面、分屏、小屋子、天上下来的针。都是在 kit 上头再加一层。"""
import json

from scipy.ndimage import gaussian_filter1d

from kit import *  # noqa: F401,F403
from kit import _tx  # noqa: F401

HZ = 395.                      # 白岸那张图里，海平线在第几行
BONE = (238, 232, 220)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))

# 身上的壳分六批，一批一批缝上去
SEW = {
    "臂": ("左护肩前", "左护肩后", "左上臂甲", "左上臂叠片", "左上臂缠壳", "左前臂甲上片", "左前臂甲下片", "左肘甲", "左手套壳", "左臂内火", "缝线_左护肩缝",
          "右上臂缠壳", "右前臂缠壳", "右手套壳", "右护肩", "右护肩下片", "右肘内火", "右肘缠壳"),
    "腿": ("右小腿缠壳", "左小腿缠壳", "右脚背缠壳", "左脚背缠壳", "右靴头壳", "左靴头壳", "右靴底", "左靴底", "右靴跟壳", "左靴跟壳"),
    "胸": ("右胸甲", "左胸甲", "右腰甲", "左腰甲", "斜襟", "背甲右", "背甲左", "腹甲", "围领", "颈缠带", "缝线_右肋缝", "缝线_左肋缝", "缝线_左腰缝"),
    "头": ("兜帽右", "兜帽后垂", "兜帽左", "面罩", "缝线_兜帽前缝", "缝线_帽檐缝_左", "缝线_帽檐缝_右", "缝线_后缝_兜帽"),
    "衣": ("右侧摆", "右内襟", "右前摆", "右里衬", "后摆右", "后摆左", "左侧摆", "左内襟", "左前摆", "左里衬", "缝线_左侧缝", "缝线_右侧缝"),
    "披": ("披风右", "披风左", "缝线_后缝_披风"),
}
LOOSE = ("右胸甲", "左胸甲", "左护肩前", "背甲右", "左上臂甲", "右护肩", "腹甲", "左前臂甲上片", "右腰甲", "背甲左", "左肘甲", "右前臂缠壳", "左腰甲", "兜帽左", "右小腿缠壳", "面罩", "左手套壳", "兜帽右", "左小腿缠壳", "左护肩后")


def wear(*have):
    """只穿这几批，别的都不在身上：给 hid 的 off 用。"""
    return tuple(q for g in SEW if g not in have for q in SEW[g])


def horizon(s):
    """海平线在画面第几行（先要 plate 过）。"""
    return (HZ - s.box[1]) / (s.box[3] - s.box[1]) * s.H


def ease(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ================================================================ 掏空天海
def void(w, h, top=(96, 96, 98), bot=(118, 115, 111), seed=2):
    """天和海没了分界，剩一片灰。"""
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.asarray(top, float) * (1 - y) + np.asarray(bot, float) * y
    a = np.repeat(a, w, 1) + 3.2 * noise((h, w), ((4, 6), (9, 14)), seed)[..., None] + np.random.default_rng(seed).normal(0, .8, (h, w, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def blend(a, b, m):
    """m = 1 的地方是 b。"""
    return Image.composite(b.convert("RGB"), a.convert("RGB"), Image.fromarray(np.clip(np.asarray(m, float) * 255, 0, 255).astype(np.uint8), "L"))


def gov(s, name, bg, mirror=.22, back=None):
    """不要地面：人直接叠在 bg 上，脚下只有一点倒影。"""
    s.lit()
    s.out(name)
    c = Comp(bg)
    if back:
        back(c)
    if mirror:
        flipw(c, name, s.gy, mirror)
    return c


def glowline(c, P, w=3.4, a=1., col=(255, 244, 222)):
    """抽出来的海平线：一根亮线，边上一圈暖晕。"""
    c.line(P, w * 1.6 * Q, (255, 214, 150), .55 * a, (1, 1), glow=9 * Q, taper=False)
    return c.line(P, w * Q, col, a, (1, 1), taper=False)


# ================================================================ 一根线画出来的
def crane(clip="strike", k=6):
    """濡墨鹤的一帧（旧试玩版里的那套图），RGBA。"""
    d = os.path.join(REPO, "game", "oil", "art", "crane", "")
    f = json.load(open(d + "crane_anim.json"))["clips"][clip]["frames"][k]
    x, y, w, h = f["r"]
    return Image.open(d + clip + ".png").convert("RGBA").crop((x, y, x + w, y + h))


def trace(im, sigma=1.6, lo=26, hi=74, inner=26, outer=60, cut=110, fat=0):
    """把一张透明底的图描成线：外轮廓加里头的边，回一串像素折线。cut 多实才算有，fat 先描粗几个像素（给鹤那种细骨头用）。"""
    a = np.asarray(im.convert("RGBA"))
    al = (a[..., 3] > cut).astype(np.uint8)
    if fat:
        k = max(2, int(round(fat * Q)))
        al = cv2.morphologyEx(cv2.dilate(al, np.ones((k, k), np.uint8)), cv2.MORPH_CLOSE, np.ones((k * 2 + 1,) * 2, np.uint8))
    out = []
    for q in cv2.findContours(al, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        q = q[:, 0].astype(float)
        if len(q) > outer * Q:
            out.append(np.vstack([q, q[:3]]))
    g = cv2.GaussianBlur(cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY), (0, 0), 1.1 * Q)
    e = cv2.Canny(g, lo, hi) * cv2.erode(al, np.ones((int(5 * Q) | 1,) * 2, np.uint8))
    for q in cv2.findContours(cv2.dilate(e, np.ones((2, 2), np.uint8)), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
        q = q[:len(q) // 2 + 1, 0].astype(float)
        if len(q) > inner * Q * 2:
            out.append(q)
    return [gaussian_filter1d(q, sigma * Q * 1.4, axis=0, mode="nearest")[::max(1, int(2 * Q))] for q in out]


def order(L, start):
    """排成一笔：从 start 起，下一段总接最近的那头。"""
    L, p, o = list(L), np.asarray(start, float), []
    while L:
        d = [(min(np.linalg.norm(q[0] - p), np.linalg.norm(q[-1] - p)), i) for i, q in enumerate(L)]
        i = min(d)[1]
        q = L.pop(i)
        q = q if np.linalg.norm(q[0] - p) <= np.linalg.norm(q[-1] - p) else q[::-1]
        o.append(q)
        p = q[-1]
    return o


def pen(c, L, w=2.6, col=INK, a=1., join=.45, seed=5, edge=(206, 200, 190), glow=0.):
    """一根线画过去：每段粗细不一，段和段之间牵着更细的线。"""
    g = np.random.default_rng(seed)
    q = 2
    m, m2 = Image.new("L", (c.W * q, c.H * q), 0), Image.new("L", (c.W * q, c.H * q), 0)
    d, d2 = ImageDraw.Draw(m), ImageDraw.Draw(m2)
    for i, P in enumerate(L):
        n = len(P)
        if n < 2:
            continue
        v = w * (.72 + .5 * np.interp(np.arange(n), np.linspace(0, n, max(3, n // 24)), g.random(max(3, n // 24))))
        for j in range(n - 1):
            d.line([tuple(P[j] * q), tuple(P[j + 1] * q)], fill=int(255 * a), width=max(1, round(v[j] * Q * q)))
        d2.line([tuple(x * q - np.array([0, w * .42 * Q * q])) for x in P], fill=int(120 * a), width=max(1, round(.8 * Q * q)))
        if join and i + 1 < len(L):
            A, B_ = P[-1], L[i + 1][0]
            if np.linalg.norm(A - B_) < 190 * Q:
                d.line([tuple(x * q) for x in arc(A, B_, g.normal(0, .12) * np.linalg.norm(A - B_), 14)], fill=int(255 * a * join), width=max(1, round(.9 * Q * q)))
    m, m2 = m.resize((c.W, c.H), Image.BOX), m2.resize((c.W, c.H), Image.BOX)
    if glow:
        mask(c, m.filter(ImageFilter.GaussianBlur(glow * Q)).point(lambda x: min(255, int(x * 1.5))), (255, 222, 170))
    mask(c, m, col)
    return mask(c, m2, edge) if edge else c


def tangle(o, r, n=5, seed=3, long=260):
    """散了的线头：一团松松的圈。o 在哪（像素），r 多大。"""
    g = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        t = np.linspace(0, g.uniform(1.5, 3.5) * 2 * np.pi, long)
        k = r * g.uniform(.35, 1.) * (1 - .3 * np.sin(t * g.uniform(.2, .5)))
        x = np.asarray(o, float) + g.normal(0, r * .35, 2) + np.stack([np.linspace(-1, 1, long) * r * g.normal(0, .8), np.linspace(-1, 1, long) * r * g.normal(0, .5)], 1)
        out.append(x + np.stack([np.cos(t + g.uniform(0, 6)) * k, np.sin(t * g.uniform(.8, 1.2)) * k * .72], 1))
    return out


def bead(c, p, r=9, col=(255, 248, 230)):
    """线头、剑尖上一小点亮。不画成星：星只给能架住的那一下。"""
    p, r = np.asarray(p, float), r * Q
    L = Image.new("L", (W, H), 0)
    ImageDraw.Draw(L).ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    mask(c, L.filter(ImageFilter.GaussianBlur(r * 1.6)), (255, 222, 170), .85)
    return mask(c, L.resize((W // 2, H // 2), Image.BOX).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(r * .35)), col)


# ================================================================ 刮痕
def scratch(im, seed=4, ink=(9, 9, 11), chalk=(240, 236, 226), gain=1.25, reach=13, base=28., gamma=.85):
    """黑底上拿针刮出来的画：im 越亮的地方刮得越密，刮痕顺着形体走。base 没有形体的地方往哪边斜（度）。"""
    g = np.random.default_rng(seed)
    L = np.asarray(im.convert("L")).astype(np.float32) / 255
    h, w = L.shape
    B_ = cv2.GaussianBlur(L, (0, 0), 2.2 * Q)
    gx, gy = cv2.Sobel(B_, cv2.CV_32F, 1, 0), cv2.Sobel(B_, cv2.CV_32F, 0, 1)
    k = (0, 0)
    a, b, d = (cv2.GaussianBlur(v, k, 5 * Q) for v in (gx * gx, gx * gy, gy * gy))
    th = .5 * np.arctan2(2 * b, a - d) + np.pi / 2                       # 顺着边走的方向
    s0 = np.sqrt((a - d) ** 2 + 4 * b * b)
    f = np.clip(s0 / (np.percentile(s0, 90) + 1e-9) * 3, 0, 1)
    b0 = np.radians(base)
    x, y = np.cos(2 * th) * f + np.cos(2 * b0) * (1 - f), np.sin(2 * th) * f + np.sin(2 * b0) * (1 - f)
    th = .5 * np.arctan2(y, x)
    dx, dy = np.cos(th).astype(np.float32), np.sin(th).astype(np.float32)
    n = cv2.GaussianBlur(g.random((h, w)).astype(np.float32), (0, 0), .75 * Q + .15)
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    acc, step = n.copy(), Q * 1.1
    for sg in (-1, 1):
        px_, py_ = X.copy(), Y.copy()
        for _ in range(reach):
            u, v = cv2.remap(dx, px_, py_, cv2.INTER_NEAREST), cv2.remap(dy, px_, py_, cv2.INTER_NEAREST)
            px_, py_ = px_ + sg * u * step, py_ + sg * v * step
            acc += cv2.remap(n, px_, py_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r = np.argsort(np.argsort(acc[::2, ::2].ravel())).reshape(acc[::2, ::2].shape).astype(np.float32)
    r = cv2.resize(r / r.max(), (w, h), interpolation=cv2.INTER_LINEAR)
    v = np.clip(L * gain, 0, 1) ** gamma
    m = np.clip((v - r) / .10 + .5, 0, 1) * (.55 + .45 * v)
    o = np.asarray(ink, np.float32) * (1 - m[..., None]) + np.asarray(chalk, np.float32) * m[..., None]
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), "RGB")


# ================================================================ 裁画面
def side(w, h, a, b):
    """a→b 这条线的左手边（画面里往上的那边）离线多少像素，正的在上头。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    return (X - a[0]) * d[1] - (Y - a[1]) * d[0]


def cut(im, a, b, up, dn, ink=(7, 7, 9)):
    """沿 a→b 把画面裁开：上半往 up 挪，下半往 dn 挪（像素），中间露出黑底。"""
    im = im.convert("RGB")
    w, h = im.size
    o = Image.new("RGB", (w, h), ink)
    m = side(w, h, a, b)
    for v, s_ in ((up, 1), (dn, -1)):
        A = Image.fromarray(np.clip(m * s_ * 255 + 128, 0, 255).astype(np.uint8), "L")
        L_ = Image.new("L", (w, h), 0)
        L_.paste(A, (int(v[0]), int(v[1])))
        I = Image.new("RGB", (w, h), ink)
        I.paste(im, (int(v[0]), int(v[1])))
        o.paste(I, (0, 0), L_)
    return o


def stitches(c, a, b, n=22, w=26, seed=3, col=INK, lw=3.4):
    """横七竖八把两半缝回去的线脚。"""
    g = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    p = np.array([-d[1], d[0]])
    for k in range(n):
        x = a + (b - a) * (k + .5) / n
        u, v = d * g.uniform(5, 14) * Q, p * w * Q * g.uniform(.75, 1.2) / 2
        for s_ in (1, -1) if k % 2 else (1,):
            c.line([x - u * s_ - v, x + u * s_ + v], lw * Q, col, 1., (1, 1), taper=False)
            c.line([x - u * s_ - v - [0, Q], x + u * s_ + v - [0, Q]], .8 * Q, (190, 188, 184), .5, (1, 1), taper=False)
            for e in (x - u * s_ - v, x + u * s_ + v):
                L = Image.new("L", c.im.size, 0)
                ImageDraw.Draw(L).ellipse([e[0] - 3 * Q, e[1] - 3 * Q, e[0] + 3 * Q, e[1] + 3 * Q], fill=230)
                mask(c, L, INK)
    return c


def quake(im, deg, k=None):
    """整个画面歪过去。"""
    w, h = im.size
    a = np.radians(abs(deg))
    k = k or np.cos(a) + w / h * np.sin(a) + .01
    q = im.convert("RGB").resize((int(w * k), int(h * k)), Image.LANCZOS).rotate(deg, Image.BICUBIC)
    x, y = (q.width - w) // 2, (q.height - h) // 2
    return q.crop((x, y, x + w, y + h))


def grade(im, mul=(1, 1, 1), add=(0, 0, 0), sat=1.):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    if sat != 1:
        g = a.mean(-1, keepdims=True)
        a = g + (a - g) * sat
    return Image.fromarray(np.clip(a * np.asarray(mul) + np.asarray(add), 0, 255).astype(np.uint8), "RGB")


def rain(c, n=260, seed=3, slant=.16, a=.42, col=(206, 218, 230)):
    g = np.random.default_rng(seed)
    segs = []
    for _ in range(n):
        p, l = g.uniform((-.1 * c.W, -.1 * c.H), (1.1 * c.W, c.H)), g.uniform(26, 92) * Q
        segs.append((np.array([p, p + [-slant * l * .5, l * .5], p + [-slant * l, l]]), g.uniform(.8, 1.7) * Q, a * g.uniform(.3, 1)))
    return hair(c, segs, col)


# ================================================================ 天上下来的针
def needle(s, tip, th=90., L=12.5, r=.40, eye=(10.6, 1.7, .40), y=0., seed=6):
    """一根几十米里露出来的石头针：针尖在 tip = (x, z)，针身朝 th 度伸出去。回针眼的位置。"""
    n, m = 260, 60
    z = np.linspace(0, L, n)
    pr = r * np.interp(z / L, [0, .015, .10, .34, .78, .90, .975, 1.], [.02, .10, .34, .74, 1., 1.16, .92, .12])
    a = np.linspace(0, 2 * np.pi, m) + np.pi / 2
    N1 = noise((n, m), ((3, 7), (7, 15), (18, 34)), seed)
    N1[:, -1] = N1[:, 0]
    ez, eh, ew = eye
    fat = 1 + .28 * np.exp(-((z - ez) / (eh * .62)) ** 2)
    X, Y = (pr * fat)[:, None] * np.cos(a) * (1 + .09 * N1), pr[:, None] * .7 * np.sin(a) * (1 + .09 * N1)
    V = np.stack([X, Y, np.repeat(z[:, None], m, 1)], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    q = ((V[:, 2] - ez) / (eh / 2)) ** 2 + (V[:, 0] / (ew / 2)) ** 2
    F = F[~(q[F] < 1).all(1)]
    t = np.linspace(0, 2 * np.pi, 48)                         # 针眼的内壁
    E = np.array([[ew / 2 * np.cos(u) * 1.04, v, ez + eh / 2 * np.sin(u) * 1.02] for v in (-.30, .30) for u in t])
    k = np.arange(47)
    F = np.vstack([F, np.stack([k, k + 1, k + 49, k + 48], 1) + len(V)])
    uv = np.vstack([np.stack([np.repeat((a / 6.28)[None], n, 0) * 6.28 * r, np.repeat(z[:, None], m, 1)], -1).reshape(-1, 2), np.zeros((len(E), 2))])
    V = np.vstack([V, E])
    A = np.radians(90 - th)
    M = np.array([[np.cos(A), 0, np.sin(A)], [0, 1, 0], [-np.sin(A), 0, np.cos(A)]])
    pos = lambda P: np.asarray(P, float) @ M.T + [tip[0], y, tip[1]]
    s.add("石针", pos(V), F, stone(s), uv)
    return pos([0, 0, ez])


# ================================================================ 假屋：修锁铺（照定下来的关键图：左排门板、纸条、钥匙板、工作台、凳子、窄窗）
def box(s, lo, hi, m, name="盒"):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return s.add(name, V, F, m, smooth=False)


def earth(s, k, col, scale, bump, rough=.9, streak=(1., 1., 1.)):
    if k not in s.m:
        m = s.mat(k, col=col, rough=rough, spec=.2)
        T, L = m.node_tree, m.node_tree.links.new
        g = T.nodes.new("ShaderNodeNewGeometry")
        p = T.nodes.new("ShaderNodeMapping")
        p.inputs["Scale"].default_value = streak
        t = T.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = scale, 8.
        r = T.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = .30, (*[v * .55 for v in col], 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .70, (*[min(1, v * 1.25) for v in col], 1)
        b = T.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .5, bump
        q = T.nodes["Principled BSDF"]
        L(g.outputs["Position"], p.inputs["Vector"])
        L(p.outputs[0], t.inputs["Vector"])
        L(t.outputs["Fac"], r.inputs[0])
        L(r.outputs[0], q.inputs["Base Color"])
        L(t.outputs["Fac"], b.inputs["Height"])
        L(b.outputs[0], q.inputs["Normal"])
    return s.m[k]


class Room:
    """x0 左墙、x1 右墙（窄窗开在右墙上，侧着看是墙上一道口子），h 多高，d 后墙多深。"""

    def __init__(r, s, x0=-4.0, x1=3.0, h=3.0, d=1.7, front=-2.3, bench=-1.9, lamp=(0., -1.0, 2.05), swing=14., power=330., win=(.72, 2.30), sky=1.):
        r.s, r.x0, r.x1, r.h, r.d, r.win = s, x0, x1, h, d, win
        wall = earth(s, "土墙", (.33, .255, .175), 1.6, .03)
        wood = earth(s, "木头", (.085, .055, .038), 6., .01, .6, (1., 1., .18))
        plank = earth(s, "横木", (.075, .050, .036), 6., .01, .6, (.18, 1., 1.))
        slab = earth(s, "地面", (.115, .092, .072), 2.6, .02, .75)
        brass = s.mat("黄铜", col=(.55, .36, .12), rough=.32, metal=.95)
        paper = s.mat("纸", col=(.62, .56, .44), rough=.9)
        dark = s.mat("暗处", col=(.012, .010, .009), rough=.9)
        t = .16
        box(s, (x0 - t, d, -.02), (x1 + t, d + t, h), wall)
        box(s, (x0 - t, front, -.16), (x1 + t, d, 0.), slab)
        for k in range(int((x1 - x0) / 1.15) + 2):                      # 石板缝
            box(s, (x0 + 1.15 * k + .3, front - .002, -.16), (x0 + 1.15 * k + .312, d, .003), dark)
        box(s, (x0 - t, front, 0.), (x0, d, h), wall)
        z0, z1 = win
        box(s, (x1, front, 0.), (x1 + t, d, z0), wall)                  # 右墙：下半、上半、窗口两边
        box(s, (x1, front, z1), (x1 + t, d, h), wall)
        box(s, (x1, .55, z0), (x1 + t, d, z1), wall)
        for a in ((z0 - .07, z0 + .02), (z1 - .02, z1 + .08)):
            box(s, (x1 - .07, front, a[0]), (x1 + t + .10, .62, a[1]), plank)
        box(s, (x1 - .05, .50, z0), (x1 + t + .05, .62, z1), wood)
        box(s, (x0 - t, front, h), (x1 + t, d + t, h + .13), plank)       # 屋顶梁
        for k in range(int((x1 - x0) / .82) + 1):
            box(s, (x0 + .25 + .82 * k, front, h - .13), (x0 + .37 + .82 * k, d, h), wood)
        x = x0 + .35                                                      # 排门板
        for k in range(6):
            box(s, (x + .235 * k, d - .07 - .012 * (k % 2), .02), (x + .235 * k + .225, d, 2.12), wood)
        box(s, (x - .08, d - .13, 2.12), (x + 1.49, d, 2.24), plank)
        box(s, (x - .12, d - .17, 1.02), (x + 1.53, d - .08, 1.12), plank)
        for i, (px_, pz) in enumerate(((x + 1.78, 1.78), (x + 1.98, 1.62), (x + 1.80, 1.50))):       # 纸条
            box(s, (px_, d - .012, pz), (px_ + .16, d, pz + .20), paper)
        b = bench                                                          # 工作台、钥匙板
        box(s, (b + .10, d - .035, 1.38), (b + 1.25, d, 2.02), wood)
        g = np.random.default_rng(3)
        for k in range(11):
            u, v = b + .22 + .165 * (k % 6), 1.80 - .30 * (k // 6)
            l = g.uniform(.09, .15)
            box(s, (u, d - .06, v - l), (u + .018, d - .045, v), brass)
        box(s, (b, d - .72, .70), (b + 2.0, d - .06, .77), plank)
        for u in (b + .08, b + 1.84):
            box(s, (u, d - .66, 0), (u + .08, d - .58, .70), wood)
            box(s, (u, d - .16, 0), (u + .08, d - .08, .70), wood)
        box(s, (b + .16, d - .64, .24), (b + 1.86, d - .60, .30), plank)
        box(s, (b + 1.10, d - .52, .77), (b + 1.34, d - .40, .92), brass)     # 拆开一半的铜锁
        a = np.linspace(0, np.pi, 14)
        V = np.array([[b + 1.22 + (.085 + w) * np.cos(q), y, .92 + (.12 + w) * np.sin(q)] for y in (d - .48, d - .45) for w in (0, .025) for q in a])
        i = np.arange(13)
        s.add("锁梁", V, np.vstack([np.stack([i, i + 1, i + 15, i + 14], 1), np.stack([i + 28, i + 29, i + 43, i + 42], 1)[:, ::-1]]), brass)
        x = r.stool = b + 2.32                                            # 空凳子
        box(s, (x, d - .62, .44), (x + .44, d - .24, .49), plank)
        for u in (x + .03, x + .36):
            for v in (d - .58, d - .32):
                box(s, (u, v, 0), (u + .05, v + .05, .44), wood)
        r.lamp = None
        if lamp:                                                           # 梁上吊下来的油灯，晃着
            o = np.array([lamp[0], lamp[1], h - .02])
            l = h - lamp[2]
            q = np.radians(swing)
            e = o + l * np.array([np.sin(q), 0, -np.cos(q)])
            rope(s, [o, o * .5 + e * .5, e], .008, 2.)
            V = np.array([[.075 * np.cos(u) * k, .075 * np.sin(u) * k, z] for z, k in ((-.10, .35), (-.07, 1.), (-.02, 1.1), (0, .7)) for u in np.linspace(0, 6.283, 13)[:12]])
            j = np.arange(48).reshape(4, 12)
            s.add("灯盏", V + e, np.stack([j[:-1], np.roll(j, -1, 1)[:-1], np.roll(j, -1, 1)[1:], j[1:]], -1).reshape(-1, 4), brass)
            S.point(tuple(e + [0, 0, .07]), power, .035, (1., .60, .28))
            r.lamp = e + [0, 0, .06]
        S.area((x1 + 1.9, -.7, 2.5), (x1 - .5, -.4, .9), 130 * sky, 1.0, (.55, .72, 1.))
        S.area(((x0 + x1) / 2, -8, 2.6), ((x0 + x1) / 2, 0, 1.3), 95, 3., (1., .80, .60))
        S.world((.40, .34, .30), .05)

    def edges(r):
        """屋子的棱：给线和火沿着走。回世界坐标的折线。"""
        x0, x1, h, d = r.x0, r.x1, r.h, r.d
        f = -.3
        z0, z1 = r.win
        return {"梁": [(x0, f, h + .06), (x1 + .16, f, h + .06)], "后梁": [(x0, d, h - .06), (x1, d, h - .06)], "地": [(x0, d, 0), (x1, d, 0)], "左": [(x0, f, 0), (x0, f, h)],
                "右上": [(x1 + .08, f, z1), (x1 + .08, f, h)], "右下": [(x1 + .08, f, 0), (x1 + .08, f, z0)], "后角": [(x1, d, 0), (x1, d, h)], "左角": [(x0, d, 0), (x0, d, h)]}


CAT = [(0, 0), (.02, .16), (-.02, .28), (.02, .40), (.10, .47), (.10, .56), (.135, .665), (.175, .60), (.235, .60), (.275, .67), (.30, .565), (.31, .50), (.27, .42), (.29, .33), (.36, .22), (.38, .10), (.38, .02),
       (.52, .015), (.66, .05), (.74, .13), (.78, .13), (.72, .02), (.58, -.03), (.38, -.02)]


def catshade(c, s, x, z, y, size=1., a=.6, blur=3.5):
    """墙上那只猫的影子（猫不在）。"""
    P = np.array(CAT)
    from scipy.interpolate import splev, splprep
    k, _ = splprep(np.vstack([P, P[:1]]).T, s=.0006, per=True)
    q = np.stack(splev(np.linspace(0, 1, 200), k), 1) * size
    L = Image.new("L", c.im.size, 0)
    ImageDraw.Draw(L).polygon([tuple(v) for v in s.px(np.stack([x + q[:, 0], np.full(200, y), z + q[:, 1]], 1))], fill=int(255 * a))
    return mask(c, L.filter(ImageFilter.GaussianBlur(blur * Q)), (20, 13, 9))


# ================================================================ 剪影
def sil(name=None, im=None, flip=False, cut=90, fat=0):
    """渲好的图（或一张 RGBA）压成剪影，裁到贴边，回 L 图。fat 描粗几个像素。"""
    a = (im or Image.open(B + "raw/" + name + ".png")).convert("RGBA").getchannel("A").point(lambda v: 255 if v > cut else 0)
    if fat:
        a = a.filter(ImageFilter.MaxFilter(int(fat) | 1))
    a = a.crop(a.getbbox())
    return a.transpose(Image.FLIP_LEFT_RIGHT) if flip else a


def put(size, a, at, h, anchor=(.5, 1.), rot=0., blur=0., squash=1.):
    """剪影缩到 h 像素高，摆到画面上，回整张 L 图。"""
    w = max(1, int(a.width * h / a.height * squash))
    q = a.resize((w, max(1, int(h))), Image.LANCZOS)
    if rot:
        q = q.rotate(rot, Image.BICUBIC, expand=True)
    L = Image.new("L", size, 0)
    L.paste(q, (int(at[0] - q.width * anchor[0]), int(at[1] - q.height * anchor[1])))
    return L.filter(ImageFilter.GaussianBlur(blur)) if blur else L
