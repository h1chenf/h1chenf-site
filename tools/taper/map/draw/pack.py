"""把纸、墨、影子打成游戏里用的几张图和一张表，写进 taper/ui/map/（python3 pack.py，或者跟一个别的夹子）。

paper.webp    白蜡纸，1920 × 1080
noise.webp    边上毛一点用的噪声，首尾接得上
things.png    影子和名字拼成的一张图：灰是多浓，透明是盖住多少
ink_页号.webp  一页九格（1280 × 720）：前七格是哪间的墨多久洇到这儿（layout.py 的 SLOT），后两格是淡墨的深浅、离得多远
pics.json     每样在拼图上的哪儿、在画上的哪儿；每页哪一格是谁
"""
import pickle
import sys

import layout as LY
from kit import *

OUT = sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/../../../../taper/ui/map"
SMALL = (1280, 720)
WIDE, GAP = 2048, 6
os.makedirs(OUT, exist_ok=True)
byte = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
small = lambda a: np.asarray(Image.fromarray(a.astype(F)).resize(SMALL, Image.BOX))
save = lambda a, n: Image.fromarray(a).save(f"{OUT}/{n}.webp", lossless=True, quality=100, method=6)


def tile(size, sc, seed):
    r = np.random.default_rng(seed)
    z = np.zeros((size, size), F)
    for i in range(4):
        g = nd.gaussian_filter(r.standard_normal((size, size)).astype(F), sc / 2**i, mode="wrap")
        z += g / g.std() * 0.55**i
    return np.clip(0.5 + (z - z.mean()) / z.std() * 0.19, 0, 1)


s = S(1.0)
info = {"pages": {}, "pics": {}}
Image.fromarray(byte(paper(s))).save(f"{OUT}/paper.webp", quality=93, method=6)
save(byte(np.stack([tile(256, 20, 1), tile(256, 20, 2), tile(256, 7, 3)], -1)), "noise")

for page in "vwk":
    f = pickle.load(open(f"{WORK}/ink_{page}.pkl", "rb"))
    slots = LY.SLOT[page]
    ch = [small(f["a"][sl[0]] if len(sl) == 1 else np.where(s.ux < sl[2], f["a"][sl[0]], f["a"][sl[1]])) for sl in slots]
    for sl in slots:                                                        # 合用一格的两间，墨不能伸过分界
        if len(sl) == 3:
            over = min(float(f["a"][sl[0]][s.ux >= sl[2]].min()), float(f["a"][sl[1]][s.ux < sl[2]].min()))
            if over < 0.5:
                print(f"注意：{page} 页 {sl[0]}、{sl[1]} 合用一格，墨伸过了 {sl[2]}（{over:.2f}），换个分法")
    ramp = np.zeros(s.sh, F)
    for i, (side, at, w, big, bit) in enumerate(LY.EDGE[page]):
        v = {"r": at - s.ux, "t": s.uy - at, "b": at - s.uy}[side]
        ramp = np.maximum(ramp, 1 - st(0, w, v + big * s.sm((380, 300) if side == "r" else (300, 240), 91 + i, 3) * 2 + bit * s.sm((300, 110), 71 + i, 3) * 2))
    ch += [np.ones(SMALL[::-1], F)] * (7 - len(ch)) + [small(f["mist"]), small(np.clip((((f["far"] - 0.5) * 466 + ramp * 760) + 233) / 1226, 0, 1))]
    for i in range(3):
        a = byte(np.stack(ch[i * 3:i * 3 + 3], -1))
        if a.min() < 255:                                                   # 整张都空着的不存，map.gd 用一张白的顶上
            save(a, f"ink_{page}{i}")
    info["pages"][page] = {"split": [sl[2] if len(sl) == 3 else 0 for sl in slots] + [0] * (7 - len(slots)), "who": [list(sl[:2]) for sl in slots], "box": LY.BOX[page]}

P = pickle.load(open(f"{WORK}/things.pkl", "rb"))
items = sorted(((g + "/" + n, d) for g in ("v", "k", "wv", "wk", "names") for n, d in P[g].items()), key=lambda t: -t[1]["img"].shape[0])
x = y = h = 0
put = []
for n, d in items:                                                          # 从高到矮，一排一排放
    H, W = d["img"].shape[:2]
    if x + W + GAP > WIDE:
        x, y, h = 0, y + h + GAP, 0
    put.append((n, d, x, y))
    x, h = x + W + GAP, max(h, H)
A = np.zeros((int(np.ceil((y + h) / 4) * 4), WIDE, 2), F)
A[..., 0] = 0.05
for n, d, x, y in put:
    H, W = d["img"].shape[:2]
    A[y:y + H, x:x + W] = d["img"]
    info["pics"][n] = {"at": [x, y, W, H], "box": [round(v, 2) for v in d["box"]]}
Image.fromarray(byte(A), "LA").save(f"{OUT}/things.png", optimize=True)
json.dump(info, open(f"{OUT}/pics.json", "w"), ensure_ascii=False, indent="\t")
print("拼图", A.shape[1], "×", A.shape[0], "，一共", sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT) if f.endswith(("webp", "png", "json"))) // 1024, "KB")
