"""从动作总包里挑出用户定下的那些招，写进 taper/hero/data/。

总包新旧两版都有，游戏里只留挑中的那一版，段名里也不再带 _old、_new。
改主意换哪一版、总包重打过，都是改下面几张表再跑一遍：

    python3 tools/taper/pick_moves.py <总包的“导进引擎”文件夹>

总包在项目共享文件夹 art-tools/hero-blade-moves/重排总包_12-25/导进引擎/，怎么重打看里面的说明.md。
"""
import gzip
import json
import shutil
import sys
from pathlib import Path

NEW = ["duanshui", "nilin", "jinghong", "jingyun", "chuanlin", "lueying", "huima", "tayun",
       "chansi", "fanyao", "chuanzhen", "huifeng", "yishan", "feisuo", "huizhen"]
OLD = ["duanyue", "liebei"]
OTHER = {"zhezhu_jie": "zhezhu"}                    # 折竹是锁过的旧版，前几格换成从新版逆鳞接过来
BASE = ["parry", "parry_break", "hurt", "loco"]     # 不分新旧
TITLE = {"zhezhu": "折竹"}


def main() -> None:
    src = Path(sys.argv[1])
    out = Path(__file__).resolve().parents[2] / "taper/hero/data"
    names = {f"{m}_new": m for m in NEW} | {f"{m}_old": m for m in OLD} | OTHER | {b: b for b in BASE}
    table = json.loads((src / "moves.json").read_text("utf-8"))
    poses = gzip.decompress((src / "poses.bin.gz").read_bytes())
    row = table["floats"] * 4
    clips, body = {}, bytearray()
    for old, c in table["clips"].items():
        if old not in names:
            continue
        a, n = c["start"], c["n"]
        c = {k: v for k, v in c.items() if k not in ("move", "ver")}
        c["start"] = len(body) // row
        c["title"] = TITLE.get(names[old], c["title"])
        for k in ("next", "next_air"):
            if k in c:
                c[k] = c[k] | {"clip": names[c[k]["clip"]]}
        clips[names[old]] = c
        body += poses[a * row:(a + n) * row]
    lost = set(names) - set(table["clips"])
    assert not lost, f"总包里没有：{lost}"
    head = {k: table[k] for k in ("fps", "floats", "bones", "parents", "blade")} | {"frames": len(body) // row}
    say = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    lines = [f'"{k}":{say(v)}' for k, v in head.items()]
    lines.append('"clips":{\n' + ",\n".join(f' "{k}":{say(v)}' for k, v in clips.items()) + "\n}")
    (out / "moves.json").write_text("{\n" + ",\n".join(lines) + "\n}\n", "utf-8")
    (out / "poses.bin.gz").write_bytes(gzip.compress(bytes(body), 9, mtime=0))
    shutil.copyfile(src / "hero.glb", out / "hero.glb")
    print(f"{len(clips)} 段，{head['frames']} 格")


if __name__ == "__main__":
    main()
