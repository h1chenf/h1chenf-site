#!/usr/bin/env python3
"""跟 make.py 一样用，只多认一样：清单里的 least（单独滚在外头的小石头留到多小）。make.py 自己认了以后这份就不要了。"""
import runpy, sys
import lib

SETS = runpy.run_path(lib.os.path.join(lib.HERE, 'sets', 'ruins.py'))['SETS']
name = next((x for x in sys.argv[1:] if x.startswith('zc_')), None)
keep = min([p.get('least', 0.02) for p in SETS[name]['pieces']]) if name in SETS else 0.02
lib.biggest.__defaults__ = (keep,)
sys.argv[0] = lib.os.path.join(lib.HERE, 'make.py')
runpy.run_path(sys.argv[0], run_name='__main__')
