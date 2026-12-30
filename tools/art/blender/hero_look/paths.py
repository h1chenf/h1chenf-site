"""东西都在哪：换台机器只改环境变量，脚本里不写死路径。"""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
sys.path[:0] = [p for p in (str(HERE), str(HERE.parent/'boss_twin')) if p not in sys.path]      # boss_twin：建模、出素模图的那套工具
HERO = ROOT/'taper/hero/data'                                                                  # 骨架和做好的动作
WORK = Path(os.environ.get('HERO_WORK', HERE/'_out')); WORK.mkdir(parents=True, exist_ok=True)  # 算出来的都放这儿，不进仓库
MH = Path(os.environ.get('MH_DATA', WORK/'anny/anny/data/mpfb2'))                              # MakeHuman 的数据，见 README
STAND = os.environ.get('HERO_STAND', str(WORK/'站定_背刀.bin'))                                  # 动捕师的放松站
WALK = os.environ.get('HERO_WALK', str(WORK/'走_背刀_右手少摆.bin'))                             # 动捕师的走，右手少摆
RUN = os.environ.get('HERO_RUN', str(WORK/'跑_背刀.bin'))                                        # 动捕师的跑，身子是正的
