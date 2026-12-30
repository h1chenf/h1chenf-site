#!/usr/bin/env python3
"""船、码头、木桩、系船的东西：一件一个文件，这里挨个出成品。
  make.py --list                       有哪些
  make.py ribs [--size 1024] [--fine 1] [--rays 10]      出一件（后头三个是草稿用的，不写就是成品）
  make.py all                          全部重出，十来分钟
  make.py ribs --look [--view 3.2] [--at x,y,z] [--turns 0,50]      只看一眼灰的，十几秒，图在 /tmp/taper-props/ribs.png
出 <out>/models/<套>.glb 和 <out>/tex/<套>_alb.jpg、_nor.png、_arm.jpg，跟 ../make.py 出的一样。系船的石头走石头那一套：../make.py zc_moor_stone。"""
import argparse, glob, importlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from lib import OUT

NAMES = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, '*.py')) if os.path.basename(p) not in ('__init__.py', 'make.py'))

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('name', nargs='?', default='all'); a.add_argument('--list', action='store_true'); a.add_argument('--out', default=os.path.join(OUT, 'kit'))
    a.add_argument('--size', type=int); a.add_argument('--fine', type=int, default=2); a.add_argument('--rays', type=int, default=24)
    a.add_argument('--look', action='store_true'); a.add_argument('--view', type=float, default=3.2); a.add_argument('--at', default='0,0.4,0'); a.add_argument('--turns', default='0,50'); a.add_argument('--tilt', type=float, default=0.06)
    o = a.parse_args()
    if o.list:
        for n in NAMES:
            m = importlib.import_module('boats.' + n); print('%-12s %4d　%s' % (n, m.SIZE, m.__doc__.split('\n')[0]))
        raise SystemExit
    for n in NAMES if o.name == 'all' else o.name.split(','):
        if n not in NAMES:
            raise SystemExit('没有这一件：%s。有的是：%s' % (n, '、'.join(NAMES)))
        m = importlib.import_module('boats.' + n)
        if o.look:
            k = m.make().build(); f = os.path.join(OUT, n + '.png')
            k.peek(f, at=[float(x) for x in o.at.split(',')], view=o.view, turns=[float(x) for x in o.turns.split(',')], w=1280, h=720, tilt=o.tilt); print(f)
        else:
            m.make().make(o.size or m.SIZE, o.fine, o.rays, o.out)
