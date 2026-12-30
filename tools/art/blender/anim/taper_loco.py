"""走、跑、停、转身、影穿、起跳落地：“按什么键接到哪一格”的表，写给新工程。

    python tools/art/blender/anim/taper_loco.py [存到哪，默认 taper/hero/data/loco.json]
直接从 loco_lib.py 那一套算（和 game/loco/loco.json 同一套规则，那份是旧试玩版的，不再跟着改）。第 k 格对应 poses 里 loco 那一段的第 k 格，
所以改了 loco*.py，这张表和动作数据要一起重出（动作数据在总包 导进引擎/，见那里的 说明.md）。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_loco as BL                                          # noqa: E402
import loco_lib as LL                                           # noqa: E402

M = BL.LL.PX                                                    # 一像素几米


def table(L):
    d, _ = BL.tables(L)
    foot = []
    for nm, k in L.ids:
        c = L.clips[nm]
        f = BL.anchor(c.sts[k], 0.0 if c.loop else c.root[k] * M)
        foot.append(None if f is None else round(f * M, 4) + 0.0)
    return {
        "clips": d["clips"],                                    # [名字, 从第几格起, 几格, 循环?, 归哪类, 影穿落地是第几格]
        "adv": [round(a * M, 5) + 0.0 for a in d["adv"]],       # 这一格往前走几米
        "foot": foot,                                           # 踩着地的脚在身前几米，没有就是腾空
        **{k: d[k] for k in ("go", "after", "jump", "land", "dash", "turn", "sky")},
    }


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(HERE, "../../../../taper/hero/data/loco.json"))
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(table(LL.Lib.cached()), f, ensure_ascii=False, separators=(",", ":"))
    print(p, os.path.getsize(p))
