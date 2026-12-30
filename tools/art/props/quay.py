"""几截码头共用的截面：桩、扁担梁、顺梁、横铺的半圆木。人走的面 y = 0，水在 -0.60；顺梁在 z = ±0.72、y = -0.172，粗 0.075，哪两截对上都接得住。"""
from rig import *

WATER = -0.60
OLD = dict(oil=0.05, soak=1.0, crack=1.6, relief=0.0030)


def pile(k, x, z, top, r, lx, lz, e, deep=-3.0, **kw):
    """桩：往哪边歪 lx、lz（每米），水面那一圈泡细了"""
    y = np.array([deep, deep * 0.45 - 0.35, WATER - 0.10, WATER + 0.06, WATER + 0.28, (WATER + 0.28 + top) / 2, top])
    y = y[y <= top + 1e-6] if top > WATER + 0.30 else np.r_[y[:3], WATER + 0.02, top]
    a, bow = y - WATER, k.rng.uniform(-0.03, 0.03, 2)
    p = np.stack([x + lx * a + bow[0] * np.sin(a * 1.6), y, z + lz * a + bow[1] * np.sin(a * 1.9)], 1)
    f = np.interp(y, [-3.0, -1.2, WATER - 0.10, WATER + 0.05, WATER + 0.25, 1.2], [1.12, 1.06, 0.93, 0.86, 0.99, 0.90])
    return k.log(p, list(r * f), ends=(hid(), e), cols=kw.pop('cols', 15), wander=kw.pop('wander', 0.012), tol=kw.pop('tol', 0.007), deep=0.18, face=[0.0, 0, 1.0], **{**OLD, **kw})


def bear(k, x, z0, z1, r, y=-0.318, tilt=0.0, ends=None, **kw):
    """扁担梁：横着架在桩上，两头伸出来"""
    q = k.rng.uniform(-0.035, 0.035, 2)
    return k.log([[x + q[0], y + tilt, z0], [x, y, 0], [x + q[1], y - tilt, z1]], [r * 0.94, r, r * 1.04], ends=ends or (sawn(), sawn(slu=k.rng.uniform(-0.2, 0.2), bev=0.006)), cols=15, wander=0.008, tol=0.007, cap=(0.4, 1.7), under=0.5, **{**OLD, **kw})


def run(k, p, r, e, **kw):
    """顺梁"""
    return k.log(p, r, ends=e, cols=kw.pop('cols', 10), wander=0.008, tol=kw.pop('tol', 0.005), **{**OLD, **kw})


def slat(k, c, r, z0, z1, y=0.0, e=None, skew=(0, 0), nails=(0.70, -0.76), roll=0.0, **kw):
    """铺面的一根半圆木，平面朝上"""
    rng, flat = k.rng, k.rng.uniform(0.008, 0.022)
    y = y - flat
    q = k.half([[c + skew[0], y + rng.uniform(-0.005, 0.005), z0], [c, y + rng.uniform(-0.006, 0.004), (z0 + z1) / 2], [c + skew[1], y + rng.uniform(-0.007, 0.005), z1]], [roll, 1, rng.uniform(-0.02, 0.02)], [r * rng.uniform(0.93, 1.04), r, r * rng.uniform(0.95, 1.05)], flat,
               ends=(sawn(), e or sawn(slu=rng.uniform(-0.18, 0.18), slv=rng.uniform(-0.15, 0.15), bev=0.006)), cols=10, tol=0.007, cap=(0.4, 1.8), under=0.30, round=0.008, chip=0.012, **{**OLD, 'tone': rng.uniform(0.80, 1.18), **kw})
    for z in nails:
        s = q['L'] * (z - z0) / (z1 - z0)
        if 0.1 < s < q['L'] - 0.05:
            if rng.random() < 0.6: k.nail(q, s, rng.uniform(-0.02, 0.02), r=0.0085, up=0.002, run=0.05, rust=1.0)
            else: k.feat(q, HOLE, s, rng.uniform(-0.02, 0.02), 1, 0, 0.009, 0); k.feat(q, RUST, s, 0, 1, 0.05, 0.014, 0.8)
    if rng.random() < 0.5: k.feat(q, KNOT, rng.uniform(0.3, q['L'] - 0.2), rng.uniform(-0.4, 0.4) * r, 1, 0, rng.uniform(0.012, 0.020), 0)
    if rng.random() < 0.45: k.feat(q, SPLIT, q['L'] - 0.02, rng.uniform(-0.03, 0.03), 1, rng.uniform(0.25, 0.7), 0.006, 0.020)
    return q


def deck(k, x0, x1, how={}, near=1.02):
    """一根挨一根铺过去，粗细、长短、高低都不一样。how[第几根] = 参数或 None（不铺）。返回 [(木头, 中心 x, 半宽)]"""
    rng, out, x, i = k.rng, [], x0, 0
    while True:
        r = rng.choice([0.060, 0.072, 0.080, 0.088, 0.098, 0.108]) + rng.uniform(-0.004, 0.004)
        w = np.sqrt(r * r - 0.012 ** 2)
        c = x + w
        if c + w > x1 + 0.03: break
        q = how.get(i, {})
        z0, z1 = -1.10 + rng.uniform(-0.10, 0.08), near + rng.choice([-0.10, -0.05, 0.0, 0.03, 0.07, 0.12]) + rng.uniform(-0.02, 0.02)
        sk = rng.uniform(-0.030, 0.030, 2)
        out.append((None if q is None else slat(k, c, r, q.get('z0', z0), min(z1, q['max']) if 'max' in q else q.get('z1', z1), y=rng.uniform(-0.010, 0.008), e=q.get('e'), skew=sk), c, w))
        x = c + w + rng.uniform(0.004, 0.018); i += 1
    return out
