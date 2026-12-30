"""MakeHuman 底子（CC0，从 anny 包里取的 mpfb2 数据）：base.obj 加形变，转成 x 朝前、y 朝他左手、z 朝上，米。"""
import gzip, os, numpy as np, functools
from paths import MH
D = str(MH)+'/'
def _obj():
    V = []; F = {}; g = None
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(a) for a in l.split()[1:4]])
        elif l.startswith('g '): g = l.split()[1]; F.setdefault(g, [])
        elif l.startswith('f '): F[g].append([int(a.split('/')[0])-1 for a in l.split()[1:]])
    return np.array(V), F
V0, GROUPS = _obj()
@functools.lru_cache(None)
def tgt(p):
    f = D+'targets/'+p+'.target.gz'; i = []; d = []
    for l in gzip.open(f, 'rt'):
        s = l.split()
        if len(s) == 4 and not l.startswith('#'): i.append(int(s[0])); d.append([float(a) for a in s[1:]])
    return np.array(i, int), np.array(d).reshape(-1, 3)
def make(w):
    V = V0.copy()
    for k, a in w.items():
        if abs(a) < 1e-6: continue
        i, d = tgt(k); np.add.at(V, i, d*a)
    return V
def macro(muscle=.7, weight=.4, asian=.85, height=.55, prop=.8, age=.5):
    """muscle, weight 0..1（.5 是平均）"""
    def split(x, names):
        a, b, c = names
        return {a: max(0, 1-2*x), b: 1-abs(2*x-1), c: max(0, 2*x-1)}
    M = split(muscle, ('minmuscle', 'averagemuscle', 'maxmuscle')); W = split(weight, ('minweight', 'averageweight', 'maxweight')); w = {}
    yo = 1-max(0, (age-.5)*2); ol = 1-yo; w['macrodetails/asian-male-young'] = asian*yo; w['macrodetails/caucasian-male-young'] = (1-asian)*yo
    if ol: w['macrodetails/asian-male-old'] = asian*ol; w['macrodetails/caucasian-male-old'] = (1-asian)*ol
    for a, x in M.items():
        for b, y in W.items():
            for ag, z in (('young', yo), ('old', ol)):
                if x*y*z <= 0: continue
                w[f'macrodetails/universal-male-{ag}-{a}-{b}'] = x*y*z
                h = f'macrodetails/height/male-{ag}-{a}-{b}-'+('maxheight' if height > .5 else 'minheight'); w[h] = abs(height-.5)*2*x*y*z
                p = f'macrodetails/proportions/male-{ag}-{a}-{b}-'+('idealproportions' if prop > .5 else 'uncommonproportions'); w[p] = abs(prop-.5)*2*x*y*z
    return w
def world(V):
    """分米、y 朝上、脸朝 +z → 米、x 朝前、y 朝左、z 朝上。原模型右手在 -x。"""
    return np.c_[V[:, 2], V[:, 0], V[:, 1]]*.1
BODY = np.array(GROUPS['body'])
def joint(V, n): return V[np.unique(GROUPS['joint-'+n])].mean(0)
