"""倒扎下来的白针：一层叠一层往下垂的蜡和雪花石膏，每一片肩头圆、梢头尖，像冰瀑冻住。越往下越细，最后一截光溜溜的尖。
每一片都贴着锥面长，梢头慢慢离开锥面，所以两边有一根根戳出来的尖。
用法：needle.py [快]     存 WORK/针.npz；写“快”就只出粗的，看形"""
import sys, time, numpy as np
import plan as p, kit as k, sdfkit as sk
from kit import A, ss, noise1
R = k.rng(7)
CORE, BODY = .60, .84                                   # 里头的芯、一片片的身子各到外轮廓的几成；剩下的留给戳出来的冰尖


def path(th, z0, L, out, sway, seed, n=17, sink=.56):
    """一片的走向：从锥面里头长出来，顺着锥面往下，梢头离开锥面 out 米。"""
    u = np.linspace(0, 1, n); z = z0 - L * u; r = p.needle(z) * (sink + (BODY - sink) * ss(0, .62, u)) + out * u ** 1.8; t = th + sway * noise1(u * 1.7 + 3.1, seed) / np.maximum(r, .3); return np.c_[p.axis(z) + r * np.cos(t), p.NY + r * np.sin(t), z], np.c_[-np.sin(t), np.cos(t), 0 * t], u
def fat(u): return np.interp(u, [0, .05, .13, .26, .45, .65, .82, .93, 1], [.45, .80, .98, 1.0, .86, .60, .34, .16, .02])


def flake(f, th, z0, L, a, out, seed, sway=None, ridges=2, kk=2, flat=.78, lump=.24):
    """一片：一条往下淌的厚舌头，肩头圆、梢头尖，身上一节一节鼓着；再贴一两道棱，像后来又淌下来的一股。a 半宽（米）。"""
    n = int(np.clip(L / (a * .30), 17, 60)); P, S, u = path(th, z0, L, out, a * .7 if sway is None else sway, seed, n); q = k.rng(seed); w = a * fat(u) * (1 + lump * noise1(u * L / (a * 1.25), seed + 5) + .5 * lump * noise1(u * L / (a * .5), seed + 6)); w = np.maximum(w, np.interp(P[:, 2], [2, 7], [.004, .034]));          # 梢头别细过一格，不然会断成一粒粒浮着的
    f.chain(P * 100, w * 88, np.maximum(w * 100 * flat, .3), side=S, k=kk)
    N = np.cross(S, k.unit(np.gradient(P, axis=0))); N *= np.sign((N * np.c_[P[:, :2] - [p.NX, p.NY], 0 * u]).sum(1, keepdims=True))
    for j in range(ridges):
        lo, hi = q.uniform(0, .30), q.uniform(.62, 1.0); m = int(np.clip(L * (hi - lo) / (a * .26), 9, 44)); v = np.linspace(lo, hi, m); t = (v - lo) / (hi - lo); I = lambda X: np.stack([np.interp(v, u, X[:, c]) for c in range(3)], 1); W = np.interp(v, u, w); s = (j + .5) / ridges * 2 - 1; off = np.clip(s * .62 + q.uniform(-.25, .25) + q.uniform(-.5, .5) * (t - .5) + .22 * noise1(v * 3.7 + s, seed + 11 + j), -.95, .95)
        r = W * q.uniform(.34, .56) * np.interp(t, [0, .06, .2, .6, .85, 1], [.30, .80, 1, .85, .46, .08]) * (1 + 1.3 * lump * noise1(v * L / (a * .8), seed + 31 + j * 7)); f.chain((I(P) + I(S) * (off * W)[:, None] + I(N) * (W * flat * np.sqrt(1 - off ** 2) * .80 + r * .15)[:, None]) * 100, np.maximum(r * 100, .3), k=max(.8, 1.1 * a / .6))


def field():
    f = sk.Field(); z = np.r_[np.linspace(.012, 6, 40), np.linspace(6.4, 30, 50)]; c = p.needle(z) * np.interp(z, [0, 3.5, 7, 60], [.97, .90, CORE, CORE]); z = np.r_[p.TIP - .01, z]; c = np.r_[.004, c]; f.chain(np.c_[p.axis(z), 0 * z + p.NY, z] * 100, c * 100, k=6)
    z0, i = 28.5, 0          # 再往上在画面外头
    while z0 > 5.0:
        r = p.needle(z0); e = min(r, 4.6); L = 2.1 + 1.05 * e; gap = .30 + .20 * e; n = max(4, int(round(2 * np.pi * r * .92 / gap))); ph = i * 2.399
        for j in range(n):
            th = ph + (j + R.uniform(-.32, .32)) * 2 * np.pi / n; back = np.sin(th) > .80          # 正背面镜头永远看不见，不做
            if back: R.random(4); continue
            zz = z0 + R.uniform(-.45, .45) * L * .38; big = 1.5 if r > 1.6 and R.random() < .18 else 1.0; flake(f, th, zz, L * R.uniform(.60, 1.35), gap * R.uniform(.40, .64) * big, r * (.02 + .13 * R.random() ** 2.5 + .09 * (big > 1)) + .02, 1000 + i * 100 + j, kk=np.interp(r, [.6, 3, 6], [1.0, 1.8, 2.6]), ridges=1 if r < 1.6 else 2, lump=np.interp(r, [.9, 3], [.05, .17]))
        z0 -= L * .36; i += 1
    # 正中那一大片：图上从 (671,54) 垂到 (668,345)
    flake(f, -np.pi / 2 - .02, 19.8, 11.9, 1.05, .30, 5, sway=.30, ridges=3, kk=1.6, flat=.85, lump=.16)
    for j, (x, y) in enumerate(p.SPIKES):                # 两边戳出来的尖，照图上的位置：光溜溜的长冰凌
        q = p.at(x, y, p.NY); r = abs(q[0] - p.NX); th = np.arctan2(R.uniform(-.45, .1), np.sign(q[0] - p.NX)); L = 1.9 + .85 * r; flake(f, th, q[2] + L, L, .09 + .050 * r, r / max(np.cos(np.arctan2(np.sin(th), abs(np.cos(th)))), .5) - p.needle(q[2]) * BODY, 4000 + j, ridges=1, kk=1.6, flat=.95, lump=.07)
    for j, (x, y, top) in enumerate(p.BIG):
        q = p.at(x, y, p.NY); r = abs(q[0] - p.NX); th = 0 if q[0] > p.NX else np.pi; flake(f, th - R.uniform(-.1, .25), top, top - q[2], .46, r - p.needle(q[2]) * BODY, 4100 + j, ridges=2, kk=2, flat=.9, lump=.08)
    for j in range(60):                                  # 檐口底下零碎的小冰凌
        z0 = 9 + 14 * R.random() ** 1.2; th = R.uniform(-np.pi * 1.10, .10 * np.pi); r = p.needle(z0); L = R.uniform(.7, 1.6) * (1 + .12 * r); flake(f, th, z0, L, R.uniform(.07, .13) * (1 + .15 * r), R.uniform(.03, .10) * r ** .5, 6000 + j, sway=.02, ridges=0, kk=1.6, flat=.95, lump=.1)
    return f


def build(h=(4, 2.2), keep=(260000, 60000), cut=((7.0, 25.5), (-.02, 7.06))):
    f = field(); out = []; t = time.time()
    for (z0, z1), hh, n in zip(cut, h, keep):
        w = p.needle(z1) * 1.25 + 1.2; w = min(w, 21); V, Q = f.mesh(h=hh, lo=A(p.NX - w, p.NY - w, z0) * 100, hi=A(p.NX + w, p.NY + w, z1) * 100); V = V / 100.; V = V + k.normals(V, np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])) * ((.040 * k.fbm(V * [2.2, 2.2, 1.1], 3, 4) + .055 * (.30 - np.abs(k.fbm(V * [2.3, 2.3, .42] + 7, 8, 2)) * 2) + .022 * (.30 - np.abs(k.fbm(V * [5.6, 5.6, 1.0] + 3, 18, 2)) * 2)) * ss(1.5, 8, V[:, 2]))[:, None]; F = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); c = V[F].mean(1); r = p.needle(c[:, 2]); F = F[c[:, 1] - p.NY < .80 * r + .05]; N = k.normals(V, F); l = k.lumps(V, F); F = F[l == np.bincount(l).argmax()] if z0 > 5 else F[(k.volumes(V, F, l) > 0)[l]]; a, b, i = k.slim(V, F, n);          # 肚子里的空泡不要
        print('针', (z0, z1), len(F), '→', len(b), round(time.time() - t, 1), 's', flush=True); out.append((a, b, N[i]))
    V = np.vstack([o[0] for o in out]); at = np.cumsum([0] + [len(o[0]) for o in out]); F = np.vstack([o[1] + a for o, a in zip(out, at)]); l = k.lumps(V, F); F = F[np.bincount(l)[l] > 60]; return V, F, np.ones(len(V)), np.vstack([o[2] for o in out])


if __name__ == '__main__': k.save(f'{p.WORK}/针.npz', {'白针': build(h=(7, 4)) if '快' in sys.argv else build()})
