"""新主角（等用户看过、点了头才算数，现在按 B 换着比）：取出跟老主角不一样的那些，写进 taper/hero/data/new/。

    python3 tools/taper/new_hero.py <动捕_12-30/照脊背_12-30/新身子/出> <绑好骨头的/hero_新_第N版.glb>

  hero.glb      模型，自己带贴图
  back.json     刀背在哪（carry）；手伸到背后够刀的那四段各多少格，那时候刀顺着自己往上蹿多少（slide）
  back.bin.gz   那四段的格子，照 back.json 里的次序一段接一段，排法跟 poses.bin.gz 一样

骨架、走跑、别的招，两个人用的是同一份，不存第二遍。两个文件夹都在项目共享文件夹 art-tools/ 底下。
用户点了头：用动捕师的 换上新身子.py 把新的顶上去，这个文件、data/new/、hero/look.gd 和 B 键一起拿掉。
"""
import gzip
import json
import shutil
import sys
from pathlib import Path

CLIPS = ["pi_back", "guard_back", "draw", "sheathe"]


def main() -> None:
    src, glb = Path(sys.argv[1]), Path(sys.argv[2])
    game = Path(__file__).resolve().parents[2] / "taper/hero/data"
    now = json.loads((game / "moves.json").read_text("utf-8"))
    new = json.loads((src / "moves.json").read_text("utf-8"))
    assert (now["bones"], now["parents"], now["floats"]) == (new["bones"], new["parents"], new["floats"]), "骨架不一样"
    size = now["floats"] * 4                  # 一格几个字节
    own = gzip.decompress((src / "poses.bin.gz").read_bytes())
    frames, clips = b"", []
    for id in CLIPS:
        a, b = now["clips"][id], new["clips"].get(id + "_new") or new["clips"][id]
        assert (a["n"], a.get("grab"), a.get("drop")) == (b["n"], b.get("grab"), b.get("drop")), f"{id} 的节奏跟游戏里的对不上了，要照新位置重算"
        frames += own[b["start"] * size:(b["start"] + b["n"]) * size]
        clips.append({"id": id, "n": b["n"], "slide": b["slide"]})
    out = game / "new"
    out.mkdir(exist_ok=True)
    (out / "back.json").write_text(json.dumps({"carry": new["carry"], "clips": clips}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (out / "back.bin.gz").write_bytes(gzip.compress(frames, 9, mtime=0))
    shutil.copyfile(glb, out / "hero.glb")
    print(clips, len(frames) // size, "格")


if __name__ == "__main__":
    main()
