"""鼠标指针：一根针，针尖朝左上，针尖就是点的那一下；针眼在尾巴上。写 taper/ui/menu/needle.png，128 见方，游戏里照屏幕的缩放缩到三十几个点（taper/ui/pointer.gd）。
针身是亮灰的，外头一圈暗边，白蜡纸上、黑里都看得清；不用纯白。跑法见 menu.sh。"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[3] / "taper/ui/menu/needle.png"
N, K = 128, 6                                  # 图多大；画大几倍再缩
TIP = np.array([6.0, 6.0])                     # 针尖在哪儿，跟 pointer.gd 的 TIP 是一回事
LEAN, LONG = np.deg2rad(35.0), 116.0           # 针身从竖直往右歪多少；多长
HALF = 7.0                                     # 最宽的地方半边多宽
EYE, EYE_LONG, EYE_AT = 2.5, 11.0, 99.0        # 针眼半边多宽、半截多长、离针尖多远
RIM = 4.0                                      # 暗边多宽，到针尖上收细


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


m = N * K
y, x = (np.mgrid[0:m, 0:m] + .5) / K
down = np.array([np.sin(LEAN), np.cos(LEAN)])
side = np.array([np.cos(LEAN), -np.sin(LEAN)])
v = (x - TIP[0]) * down[0] + (y - TIP[1]) * down[1]           # 从针尖往尾巴走了多远
u = (x - TIP[0]) * side[0] + (y - TIP[1]) * side[1]           # 离针心横着多远


def body(grow):
    """针身，往外胖 grow。"""
    t = np.clip(v / LONG, 0, 1)
    w = HALF * np.clip(t / .60, 0, 1) ** .72                    # 从针尖起一路匀匀地粗起来，不是鼓肚子
    tail = LONG - HALF
    d = np.where(v < 0, np.hypot(u, v), np.where(v > tail, np.hypot(u, v - tail) - HALF, np.abs(u) - w))
    return np.clip((grow * (.45 + .55 * ease(.0, .35, t)) - d) * K * .5 + .5, 0, 1)


hole = np.sqrt((u / EYE) ** 2 + (np.clip(np.abs(v - EYE_AT) - (EYE_LONG - EYE), 0, None) / EYE) ** 2)
hole = np.clip((1 - hole) * EYE * K * .5 + .5, 0, 1)
flesh = body(0) * (1 - hole)
rim = np.clip(body(RIM), 0, 1) * .88
lit = .80 - .20 * ease(-.2, 1.0, u / HALF) + .05 * ease(.0, .9, -u / HALF)       # 左边亮一点，右边暗一点，是圆的不是片
a = np.maximum(flesh, rim)
c = flesh * lit + (1 - flesh) * .055
a, c = [gaussian_filter(q, K * .35) for q in (a, c * a)]
a, c = [q.reshape(N, K, N, K).mean((1, 3)) for q in (a, c)]
g = c / np.maximum(a, 1e-4)
rgb = (np.clip(np.stack([g * .99, g, g * 1.0, a], -1), 0, 1) * 255 + .5).astype(np.uint8)
Image.fromarray(rgb, "RGBA").save(OUT, optimize=True)
print("写好了", OUT, "最亮", int(rgb[..., :3][rgb[..., 3] > 200].max()))
