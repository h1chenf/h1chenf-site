"""数据和输出放哪。

模型、骨架、贴图这些大文件不进仓库，放在项目文件 art-tools/boss-tailor/ 里；
跑之前把它们拷到一个目录，用环境变量 TAILOR_DATA 指过去（默认 ~/.cache/taper_tailor）。
"""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("TAILOR_DATA", Path.home() / ".cache" / "taper_tailor"))
OUT = Path(os.environ.get("TAILOR_OUT", "/tmp/taper_tailor"))
FONT = os.environ.get("TAILOR_FONT", str(DATA / "LXGWWenKai-Regular.ttf"))
GODOT = os.environ.get("GODOT", "godot")
