"""全身的部件清单：名字 → 搭它的函数。搭好的存在 WK 目录的 cache/ 里，代码没改就不重搭。"""
import importlib, hashlib, os, pickle, re
from kit import orient
MAKE = {'头盔': ('helm', 'build'), '护颈': ('helm', 'gorget'), '胸甲': ('torso', 'cuirass'), '内衬': ('torso', 'under'), '腰带': ('torso', 'belt'), '胯甲': ('torso', 'tassets'), '腿': ('legs', 'build'), '胳膊': ('arms', 'build'), '头巾': ('cloth', 'cowl'), '褶布': ('cloth', 'mantle'), '胸花': ('cloth', 'brooches'), '前襟': ('cloth', 'tabard'), '胯布': ('cloth', 'skirt'), '披风': ('cloth', 'cape'), '大盾': ('shield', 'build'), '骑枪': ('lance', 'build')}
HERE = os.path.dirname(os.path.abspath(__file__)); WK = os.environ.get('WK', '/home/user/work/wk')
def _src(m, seen=None):
    """一个模块连同它引用的本目录模块的全部源码。"""
    seen = {} if seen is None else seen; p = f'{HERE}/{m}.py'
    if m not in seen and os.path.exists(p): seen[m] = open(p, encoding='utf8').read(); [_src(k, seen) for k in re.findall(r'^from (\w+) import', seen[m], re.M)]
    return seen
def get(names=None):
    o = {}
    for n in (names if names and names != ['全部'] else MAKE):
        m, f = MAKE[n]; h = hashlib.md5((open(__file__, encoding='utf8').read()+f+''.join(v for _, v in sorted(_src(m).items()))).encode()).hexdigest()[:16]; p = f'{WK}/cache/{m}_{f}_{h}.pkl'
        if not os.path.exists(p): os.makedirs(f'{WK}/cache', exist_ok=True); r = getattr(importlib.import_module(m), f)(); r = {k: ((orient(g) if t != 'glass' else g), t) for k, (g, t) in r.items()}; pickle.dump(r, open(p+f'.{os.getpid()}', 'wb')); os.replace(p+f'.{os.getpid()}', p)
        o.update(pickle.load(open(p, 'rb')))
    return o
