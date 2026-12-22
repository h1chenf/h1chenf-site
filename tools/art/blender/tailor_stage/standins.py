"""两个比大小用的人：主角 1.75 米，裁缝 2.62 米。只为看比例，不进交付。"""
import kit as k
from kit import M, A

def person(x, height, y=0.0, skirt=False):
    """一个比大小用的人。"""
    s = height / 1.75; F = k.sk.Field(); limb = lambda P, r, r2=None: F.chain(A(*P) * 100, r, r2, side=(1, 0, 0), k=3)
    F.ellipsoid((0, 0, 163), (8, 9.5, 11.5), side=(1, 0, 0), k=2); limb([(0, .01, 1.50), (0, 0, 1.40), (0, 0, 1.20), (0, 0, 1.02), (0, 0, .90)], A(5, 17, 14.5, 12.5, 15), A(5, 10, 10, 9, 10))
    for q in (-1, 1): limb([(q * .08, 0, .90), (q * .10, 0, .48), (q * .11, 0, .06)], A(8.5, 6, 4.5)); limb([(q * .19, 0, 1.41), (q * .24, 0, 1.12), (q * .25, -.05, .84)], A(5, 4, 3.2))
    if skirt: limb([(0, 0, 1.02), (0, 0, .7), (0, 0, .35), (0, 0, .04)], A(12, 19, 27, 33), A(9, 15, 21, 26))
    V, Q = F.mesh(h=2.2); return M().add(V / 100 * s + A(x, y, 0), Q)


def parts():
    """{名字: (网格, 材质)}。材质的深浅在 preview.py。"""
    return {'主角': (person(-3.0, 1.75), '主角'), '裁缝': (person(2.4, 2.62, skirt=True), '裁缝')}


if __name__ == '__main__':
    for n, (m, _) in parts().items(): V = m.arrays()[0]; print(n, len(V), '点', V.min(0).round(2), V.max(0).round(2))
