#!/usr/bin/env python3
"""跟 make.py 一样用，只换一处：烘贴图用 bake_near（大件网格粗，得往里往外都找，还得找得远）。cave_make.py zc_mouth_split [--size …]
清单里每件可以写 reach（米，默认 0.09）：真的石头面离网格最远能差多少。"""
import os, runpy, sys
import lib

HERE = os.path.dirname(os.path.abspath(__file__))
first = lib.Shape.__init__


def near(self, name, build=True):
    first(self, name, build)
    if hasattr(self.L, 'bake_near'):
        f = self.L.bake_near
        f.argtypes = self.L.bake.argtypes
        self.L.bake = f


lib.Shape.__init__ = near
sets = {}
for p in sorted(os.listdir(os.path.join(HERE, 'sets'))):
    if p.endswith('.py'):
        sets.update(runpy.run_path(os.path.join(HERE, 'sets', p))['SETS'])
want = sets.get(sys.argv[1] if len(sys.argv) > 1 else '', {})
reach = max([q.get('reach', 0.09) for q in want.get('pieces', [{}])])
lib.bake.__defaults__ = (reach,) + lib.bake.__defaults__[1:]
sys.path.insert(0, HERE)
runpy.run_path(os.path.join(HERE, 'make.py'), run_name='__main__')
