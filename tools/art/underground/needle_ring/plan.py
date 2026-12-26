"""针尖栈道：镜头、路、各样东西的尺寸和位置都在这儿。“图”是用户 12-23 发来的那张 1344×768，从高处往下看的。
坐标：白针的中轴是原点，X 右，Y 往图里头，Z 上，水面 Z=0，单位米。
镜头从图上反推：竖着的石柱都收到画面底下 (732, 1640) 那一点，焦距取 700 像素，往下看 29 度，离水 42 米。
路是绕着白针的一个圈，离针四十来米，人从图的左上角走出来，一直走到右下角。人往前走，白针总在他左手边。
用法：plan.py                 印主要尺寸
      plan.py 描 出图.jpg      把路、岸线、石柱的位置画成线叠到图上，看对不对得上（图放在 WORK/ref.png）"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, os.path.join(HERE, '..'))      # kit、light、pack 在上一层，几间共用
WORK = os.environ.get('RING_WORK', '/home/user/work/ring'); os.makedirs(WORK, exist_ok=True)
REF = f'{WORK}/ref.png'
STAGE = os.environ.get('STAGE', os.path.join(HERE, '..', '..', 'godot', 'underground', 'stage')); os.makedirs(STAGE, exist_ok=True)
A = lambda *a: np.array(a, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------- 镜头 ----------
W, H, F = 1344, 768, 700.0
NADIR = A(60, 1256)                           # 竖线的灭点，从画面正中数
CAM = A(-12.80, -61.35, 42.0)


def _axes():
    n = unit(A(*NADIR / F, 1)); y = unit(A(0, 0, 1) - n * n[2]); return np.stack([np.cross(n, y), y, -n])


ROT = _axes()                                 # 三行：世界的 X、Y、Z 在镜头里（右、下、前）是什么方向
def px(P):
    """世界里的点 → 图上的像素。"""
    c = (np.asarray(P, float) - CAM) @ ROT; return np.stack([W / 2 + F * c[..., 0] / c[..., 2], H / 2 + F * c[..., 1] / c[..., 2]], -1)
def depth(P): return (np.asarray(P, float) - CAM) @ ROT[:, 2]
def ray(u, v): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); return np.stack([(u - W / 2) / F, (v - H / 2) / F, np.ones(u.shape)], -1) @ ROT.T
def on(u, v, z=0.0): d = ray(u, v); return CAM + d * ((np.asarray(z, float) - CAM[2]) / d[..., 2])[..., None]        # 图上的一点落在高 z 的水平面上是哪儿


# ---------- 路 ----------
HALF = 1.42                                   # 路的半宽，连两边栏杆
RAIL = .84                                    # 栏杆多高
FLOOR = 22.4                                  # 平台多高
# 中线：从山里出来，绕过一块石头，一段浅台阶下到接着石拱门的平台，再往后是架在石柱上的桥，最后绕到右边那块大石头后头
KNOTS = np.array([(-60.0, 37.0), (-54.0, 37.0), (-49.6, 32.5), (-47.6, 24.0), (-46.2, 13.0), (-42.6, 1.0), (-39.2, -9.0), (-37.0, -17.0), (-33.4, -23.2), (-27.4, -29.6), (-21.8, -35.0), (-16.6, -39.2), (-10.8, -43.3), (-4.6, -47.0), (1.8, -50.2), (8.6, -52.6), (15.6, -53.6)])
FALL = [(0, 27.5), (15, 27.1), (56.5, FLOOR), (67.5, FLOOR), (131, 19.2)]          # 走到第几米、路面多高
STAIR, TREAD = (15.0, 56.5), 1.0375            # 浅台阶从第几米到第几米；一级有多深（一级高十来厘米）


def spline(K, n=40):
    """过这些点的光滑线（按弦长取参数的三次样条）。"""
    from scipy.interpolate import CubicSpline
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(K, axis=0), axis=1)))]; return CubicSpline(t, K)(np.linspace(0, t[-1], n * (len(K) - 1) + 1))
def even(P, step):
    """沿线每隔差不多 step 米取一点。返回 (点, 走了几米)。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.linspace(0, s[-1], round(s[-1] / step) + 1); return np.stack([np.interp(e, s, P[:, i]) for i in range(P.shape[1])], -1), e
_C, _S = even(spline(KNOTS), .05); LONG = _S[-1]
_z = np.interp(_S, *np.array(FALL).T); _w = np.exp(-(np.arange(-40, 41) / 16) ** 2 / 2); _C = np.c_[_C, np.convolve(np.pad(_z, 40, 'edge'), _w / _w.sum(), 'valid')]          # 坡度变的地方抹顺一点
_T = unit(np.gradient(_C[:, :2], axis=0))
def at(s, side=0.0, up=0.0):
    """沿路第 s 米、往湖那边偏 side 米、比路面高 up 米的地方。"""
    s, side, up = np.broadcast_arrays(np.asarray(s, float), np.asarray(side, float), np.asarray(up, float)); C = np.stack([np.interp(s, _S, _C[:, i]) for i in range(3)], -1); T = along(s); return C + np.stack([-T[..., 1] * side, T[..., 0] * side, up], -1)
def along(s): return unit(np.stack([np.interp(s, _S, _T[:, i]) for i in range(2)], -1))
def where(x, y): return _S[np.argmin(np.hypot(_C[:, 0] - x, _C[:, 1] - y))]
def tread(s):
    """台阶那段，踏面比斜着的路面高多少。别的地方是 0。"""
    s = np.asarray(s, float); i = np.floor((s - STAIR[0]) / TREAD); m = STAIR[0] + (i + .5) * TREAD; on_ = (s >= STAIR[0]) & (s < STAIR[1]); return np.where(on_, np.interp(m, _S, _C[:, 2]) - np.interp(s, _S, _C[:, 2]), 0.0)
def ground(s): """人脚踩的高度。"""; return np.interp(s, _S, _C[:, 2]) + tread(s)


# ---------- 平台和石拱门（往里上去就是蜡根暗道） ----------
ARCH = dict(half=1.62, spring=4.9, crown=6.75, deep=9.0)          # 门洞半宽、从多高起拱、拱顶多高、往里多深
_a, _b = A(-48.05, -17.93), A(-44.97, -15.89)          # 门洞两脚
ARCH_MID, ARCH_T = (_a + _b) / 2, unit(_b - _a); ARCH_N = A(ARCH_T[1], -ARCH_T[0])          # 门洞正中、沿墙的方向、朝外的方向
TERRACE = np.array([(-50.6, -16.2), (-50.2, -18.6), (-46.6, -20.4), (-41.4, -23.2), (-37.6, -20.4), (-35.5, -18.2), (-36.6, -14.6), (-38.3, -11.0), (-40.45, -10.95), (-43.8, -11.6), (-45.0, -15.8), (-48.1, -18.0)])          # 平台的边，俯视；最后两点是拱门的两脚


# ---------- 岸线（图上量的，落在水面上） ----------
SHORE = [(540, 640), (500, 600), (470, 560), (480, 520), (462, 450), (452, 420), (455, 370), (490, 335), (530, 310), (560, 295), (585, 265), (575, 240), (550, 212), (560, 207), (620, 200), (690, 190), (715, 172), (740, 160), (790, 150), (860, 150), (900, 160), (925, 172), (940, 190), (975, 215), (1000, 250), (985, 280), (985, 310), (1010, 340), (1040, 375), (1065, 410), (1090, 435), (1130, 452), (1165, 470)]


if __name__ == '__main__':
    r = np.hypot(_C[:, 0], _C[:, 1]); print('镜头', CAM, '往下看 %.1f 度' % np.degrees(np.arcsin(ROT[2, 2] * -1)), '路长 %.1f 米' % LONG, '离针 %.1f 到 %.1f 米' % (r.min(), r.max()), '落差 %.1f 米' % (_C[0, 2] - _C[-1, 2]))
    if sys.argv[1:2] == ['描']:
        from PIL import Image, ImageDraw
        a = np.asarray(Image.open(REF).convert('RGB')).astype(np.float32) / 255; im = Image.fromarray((255 * a ** .55).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(im)
        def line(P, c, w=2): P = np.asarray(P, float); U, Z = px(P) * 2, depth(P); [d.line([*U[i], *U[i + 1]], fill=c, width=w) for i in range(len(P) - 1) if Z[i] > 1 and Z[i + 1] > 1]
        s = np.linspace(0, LONG, 400)
        for e, c in ((HALF, (90, 200, 255)), (-HALF, (255, 120, 90))): line(at(s, e), c); line(at(s, e, RAIL), c, 1)
        for q in np.arange(0, LONG, 5): line([at(q, -HALF), at(q, HALF)], (255, 220, 80), 1); d.text(tuple(px(at(q)) * 2), f'{q:.0f}', fill=(255, 240, 120))
        line([(0, 0, 1), (0, 0, 60)], (255, 255, 255), 1); im.save(sys.argv[2], quality=90)
