"""只把烘好的 tailor.json 里 fight 那一块（数值、每一幕的表和旋钮）换成现在 fight_table.py 里的。

动作、伤害框那些要 bake_game.py 重烘（要 bpy）；fight 只是一张表，改了旋钮、份量、句子，用这个换就行，几秒钟。
    python3 refit_fight.py 某处/tailor.json
try.sh 拼试打副本的时候会自己跑一遍，所以试打用的永远是仓库里现在这张表。
"""

import json
import sys

from fight_table import FIGHT


def main(path):
    J = json.load(open(path, encoding="utf-8"))
    J["fight"] = FIGHT
    json.dump(J, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("换好 fight：", path)


if __name__ == "__main__":
    main(sys.argv[1])
