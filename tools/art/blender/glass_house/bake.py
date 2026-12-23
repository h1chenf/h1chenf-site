"""把各个模块攒出来的网格存成文件，出图和打包时直接读。攒网格和 Blender 不放在一个进程里：三角剖分库和 bpy 同时在，会随机崩。
用法：bake.py [模块 ...]      不给名字就只重做改过的，四个一起跑"""
import importlib, os, pickle, subprocess, sys, time
import plan as p, kit as k
MODULES = ('house', 'terrace', 'garden', 'fountain', 'melt', 'hang', 'outside', 'air')
have = lambda: [n for n in MODULES if os.path.exists(f'{p.HERE}/{n}.py')]
file = lambda n: f'{k.WORK}/{n}.pkl'


def stale(n):
    """自己、尺寸表、或它用到的别的模块改过，就要重做。"""
    src = open(f'{p.HERE}/{n}.py').read(); dep = [f'{p.HERE}/{m}.py' for m in (*MODULES, 'plan', 'lily', 'carve', 'drape') if m in (n, 'plan') or (m == 'lily' and n in ('garden', 'melt', 'hang')) or f'import {m}' in src or f'from {m} ' in src or f', {m}' in src]
    return not os.path.exists(file(n)) or os.path.getmtime(file(n)) < max(os.path.getmtime(d) for d in dep if os.path.exists(d))


def refresh(names=None):
    todo = [n for n in (names or have()) if names or stale(n)]; run = [(n, subprocess.Popen([sys.executable, __file__, '做', n], env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})) for n in todo]
    bad = [n for n, q in run if q.wait()]
    if bad: raise SystemExit('没做出来：' + ' '.join(bad))


def load(only=None):
    refresh(); P = {}
    for n in have():
        if not only or n in only: P.update(pickle.load(open(file(n), 'rb')))
    return P


if __name__ == '__main__':
    if sys.argv[1:2] == ['做']:
        t = time.time(); n = sys.argv[2]; P = importlib.import_module(n).parts(); tri = sum((2 * sum(len(q) for q in m.Q) + sum(len(q) for q in m.T)) * len(q.at or [0]) for q in P.values() for m, _ in q.meshes); tmp = f'{file(n)}.{os.getpid()}'; pickle.dump(P, open(tmp, 'wb'), 4); os.replace(tmp, file(n)); print(n, len(P), '件', tri, '三角面', round(time.time() - t, 1), 's', flush=True)
    else: refresh(sys.argv[1:] or None)
