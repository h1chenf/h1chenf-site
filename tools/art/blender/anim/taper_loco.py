"""把旧版 loco.json 里“按什么键接到哪一格”的表搬给新工程：去掉烘图用的项，像素换成米。
    python3 tools/art/blender/anim/taper_loco.py
读 game/loco/loco.json，写 taper/hero/data/loco.json。第 k 格对应 poses 里 loco 那一段的第 k 格。"""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
M = 1.75 / 60.0
d = json.load(open(os.path.join(ROOT, "game/loco/loco.json"), encoding="utf-8"))
out = {
    "clips": d["clips"],                                   # [名字, 从第几格起, 几格, 循环?, 归哪类, 影穿落地是第几格]
    "adv": [round(a * M, 5) for a in d["adv"]],            # 这一格往前走几米
    "foot": [None if d["foot"][i] is None else round(d["foot"][i] * M, 4) for i in d["img"]],     # 踩着地的脚在身前几米，没有就是腾空
    **{k: d[k] for k in ("go", "after", "jump", "land", "dash", "turn", "sky")},
}
p = os.path.join(ROOT, "taper/hero/data/loco.json")
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print(p, os.path.getsize(p))
