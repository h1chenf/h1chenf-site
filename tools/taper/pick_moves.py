"""从动作总包里挑出用户定下的那些招，写进 taper/hero/data/。

总包新旧两版都有，游戏里只留挑中的那一版，段名里也不再带 _old、_new。走跑的那张表（loco.json）一起抄过来，脚落在哪（soles.py）、第几格响什么（cues.py）那两张表一起重算。
改主意换哪一版、总包重打过，都是改下面几张表再跑一遍：

    python3 tools/taper/pick_moves.py <总包的“导进引擎”文件夹>

总包在项目共享文件夹 art-tools/hero-blade-moves/重排总包_12-25/导进引擎/，怎么重打看里面的说明.md。
"""
import gzip
import json
import shutil
import sys
from pathlib import Path

import cues
import soles

NEW = ["pi", "liao", "ci", "pijie", "liaojie", "cijie",             # 平砍三个；带 jie 的是接在前一个后面的那一版
       "pi_back",                                                   # 刀还背在背上就按了平砍：手过右肩拔出来直接劈
       "jinghong", "jingyun", "chuanlin", "lueying", "huima", "tayun",
       "chansi", "fanyao", "chuanzhen", "huifeng", "yishan", "feisuo", "huizhen"]
OLD = ["duanyue", "liebei"]
BASE = ["guard", "guard_back", "guard_took", "guard_stay",          # 架刀：刀在手里、刀还背着、架住了往后滑（裸影）、架住了脚下不动（后三段壳）
        "draw", "sheathe",                                          # 没人催的时候拔出来、收回去，只用右胳膊
        "vault", "vault_back",                                      # 翻窗：刀在手里、刀在背上
        "lamp", "wake",                                             # 伸手点灯；碎了以后单膝着地醒来，站起来
        "up_out", "up_in", "down_out", "down_in",                   # 上下石阶换房间：转过身走进去，从那头走上来侧过身
        "parry_break", "hurt", "hurt_on",                           # 架被打崩、从前头挨打往后退、从后头挨打往前栽
        "hurt_air", "hurt_on_air",                                  # 后两样在半空里的
        "loco", "loco_back"]                                        # 不分新旧；loco_back 是空着手走跑跳闪的那一套


def main() -> None:
    src = Path(sys.argv[1])
    out = Path(__file__).resolve().parents[2] / "taper/hero/data"
    names = {f"{m}_new": m for m in NEW} | {f"{m}_old": m for m in OLD} | {b: b for b in BASE}
    table = json.loads((src / "moves.json").read_text("utf-8"))
    poses = gzip.decompress((src / "poses.bin.gz").read_bytes())
    row = table["floats"] * 4
    clips, body = {}, bytearray()
    for old, c in table["clips"].items():
        if old not in names:
            continue
        a, n = c["start"], c["n"]
        move = c.get("move", names[old])
        c = {k: v for k, v in c.items() if k not in ("move", "ver")}
        c["start"] = len(body) // row
        if move != names[old]:
            c["as"] = move                          # 是哪一招的另一版：算次数、说名字都按那一招
        for k in ("next", "next_air"):
            if k in c:
                c[k] = c[k] | {x: names[c[k][x]] for x in ("clip", "late") if x in c[k]}
        if "enter" in c:                            # 从哪几招能接进来：没挑进游戏的那几招不写
            c["enter"] = {names[f"{m}_new"]: v for m, v in c["enter"].items() if f"{m}_new" in names}
            if not c["enter"]:
                del c["enter"]
        clips[names[old]] = c
        body += poses[a * row:(a + n) * row]
    lost = set(names) - set(table["clips"])
    assert not lost, f"总包里没有：{lost}"
    head = {k: table[k] for k in ("fps", "floats", "bones", "parents", "blade", "carry")} | {"frames": len(body) // row}
    say = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    lines = [f'"{k}":{say(v)}' for k, v in head.items()]
    lines.append('"clips":{\n' + ",\n".join(f' "{k}":{say(v)}' for k, v in clips.items()) + "\n}")
    (out / "moves.json").write_text("{\n" + ",\n".join(lines) + "\n}\n", "utf-8")
    (out / "poses.bin.gz").write_bytes(gzip.compress(bytes(body), 9, mtime=0))
    shutil.copyfile(src / "hero.glb", out / "hero.glb")
    if (src / "loco.json").exists():                # 只换了模型的那种包里没有，走跑的表照旧
        shutil.copyfile(src / "loco.json", out / "loco.json")
    soles.write(out)                                # 两只脚下一步落在哪，跟着动作一起重算
    cues.write(out)                                 # 第几格响什么也是，要用刚算好的落脚
    print(f"{len(clips)} 段，{head['frames']} 格")


if __name__ == "__main__":
    main()
