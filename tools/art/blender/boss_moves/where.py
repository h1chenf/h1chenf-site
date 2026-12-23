"""这个目录里的脚本去哪儿找东西、往哪儿写。都能用环境变量改。

    TAPER_BOARD    出图、出姿势、出样片的地方（默认 ~/taper_board/），里面会有 pose/ raw/ out/ film/
    TAPER_ASSETS   各 BOSS 的模型、骨架、贴图（默认 ~/taper_assets/），要放哪些看 README.md
    TAPER_ENGINES  各 BOSS 的动作引擎（默认就是上一层目录）。引擎分在几条分支上，没合并前用 git worktree 摆到一起再指过来
    TAPER_SHORE    用户给的那张白岸图（入火世界第五张），隐藏 BOSS 的底图
    TAPER_HALL     白蜡双拱大殿轻量版的 json，双影和骑士的场地
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _dir(name, default):
    return os.path.join(os.path.expanduser(os.environ.get(name, default)), "")


OUT = _dir("TAPER_BOARD", "~/taper_board")
DATA = _dir("TAPER_ASSETS", "~/taper_assets")
ENGINES = _dir("TAPER_ENGINES", os.path.dirname(HERE))
ANIM = ENGINES + "anim"                    # 主角：body3.py
TAILOR = ENGINES + "boss_tailor"           # 裁缝、双影：engine.py、moves_dance.py、moves_flow1.py
TWIN = ENGINES + "boss_twin"               # 双影：drape.py（布不会被腿戳穿）
EAVE = ENGINES + "boss2/anim"              # 垂蜡檐羽：engine.py，下面两个是它认的变量名
os.environ.setdefault("BOSS2_RIG", DATA + "eave/rig/rig.npz")
os.environ.setdefault("BOSS2_LANCE", DATA + "eave/pack/长枪.npz")
HIDDEN = ENGINES + "boss_hidden"           # 满壳的自己：rig.py、stage.py
SHORE = os.environ.get("TAPER_SHORE", DATA + "hidden/白岸.png")
HALL = os.environ.get("TAPER_HALL", DATA + "hall/白蜡双拱大殿_轻量.json")

for d in ("pose", "raw", "out", "film"):
    os.makedirs(OUT + d, exist_ok=True)
